import os
import pickle
import logging
from typing import Dict, Tuple, Any

import faiss
from langchain_community.vectorstores import FAISS
from langchain_community.docstore.in_memory import InMemoryDocstore
from langchain_experimental.text_splitter import SemanticChunker
from rank_bm25 import BM25Okapi
from tenacity import retry, stop_after_attempt, wait_exponential

from app.services.vector.embeddings import EmbeddingService
from app.services.storage import storage_service
from app.services.lock_manager import lock_manager
from app.core.config import settings

logger = logging.getLogger(__name__)

class VectorStoreManager:
    def __init__(self):
        self.embeddings = EmbeddingService.get_instance()
        self.tmp_dir = "/tmp/vectors"
        os.makedirs(self.tmp_dir, exist_ok=True)

    def _get_paths(self, project_id: str) -> Dict[str, str]:
        """Define local and remote paths for the hybrid index components"""
        base_name = f"project_{project_id}"
        return {
            "local_index": f"{self.tmp_dir}/{base_name}.faiss",
            "local_pkl": f"{self.tmp_dir}/{base_name}.pkl",
            "local_bm25": f"{self.tmp_dir}/{base_name}.bm25",
            "s3_prefix": f"vectors/{project_id}"
        }

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _download_file_safe(self, bucket: str, object_name: str, file_path: str):
        """Helper to download with retries"""
        try:
            storage_service.client.fget_object(bucket, object_name, file_path)
            return True
        except Exception:
            return False

    def load_index(self, project_id: str) -> FAISS:
        """
        Loads FAISS index from MinIO. Creates new HNSW index if missing.
        """
        paths = self._get_paths(project_id)
        
        # Attempt Download
        has_index = self._download_file_safe(
            storage_service.bucket_name, 
            f"{paths['s3_prefix']}/index.faiss", 
            paths['local_index']
        )
        self._download_file_safe(
            storage_service.bucket_name, 
            f"{paths['s3_prefix']}/index.pkl", 
            paths['local_pkl']
        )

        if has_index:
            try:
                # Load existing index
                return FAISS.load_local(
                    folder_path=self.tmp_dir,
                    embeddings=self.embeddings,
                    index_name=f"project_{project_id}",
                    allow_dangerous_deserialization=True
                )
            except Exception as e:
                logger.error(f"Failed to load index for {project_id}, creating new: {e}")

        # Create New HNSW Index (Optimized for Speed)
        logger.info(f"Initializing new HNSW Index for {project_id}")
        sample_embedding = self.embeddings.embed_query("init")
        dim = len(sample_embedding)
        
        # HNSW configuration
        index = faiss.IndexHNSWFlat(dim, 32) # M=32
        index.hnsw.efConstruction = 64
        
        return FAISS(
            embedding_function=self.embeddings,
            index=index,
            docstore=InMemoryDocstore({}),
            index_to_docstore_id={}
        )

    def load_hybrid_index(self, project_id: str) -> Tuple[FAISS, Any]:
        """Loads both FAISS and BM25 indexes"""
        vector_store = self.load_index(project_id)
        paths = self._get_paths(project_id)
        
        bm25 = None
        if self._download_file_safe(
            storage_service.bucket_name, 
            f"{paths['s3_prefix']}/index.bm25", 
            paths['local_bm25']
        ):
            try:
                with open(paths['local_bm25'], "rb") as f:
                    bm25 = pickle.load(f)
            except Exception as e:
                logger.warning(f"Corrupt BM25 index for {project_id}: {e}")
        
        return vector_store, bm25

    def save_hybrid_index(self, vector_store: FAISS, bm25: Any, project_id: str):
        """Saves both indexes to Local Disk then MinIO"""
        paths = self._get_paths(project_id)
        
        # 1. Save FAISS
        vector_store.save_local(self.tmp_dir, index_name=f"project_{project_id}")
        
        # 2. Save BM25
        with open(paths['local_bm25'], "wb") as f:
            pickle.dump(bm25, f)
            
        # 3. Upload to MinIO
        for key, local_path in [
            (f"{paths['s3_prefix']}/index.faiss", paths['local_index']),
            (f"{paths['s3_prefix']}/index.pkl", paths['local_pkl']),
            (f"{paths['s3_prefix']}/index.bm25", paths['local_bm25'])
        ]:
            storage_service.client.fput_object(
                storage_service.bucket_name, key, local_path
            )
        logger.info(f"✅ Saved Hybrid Index for Project {project_id}")

    def add_document(self, project_id: str, text: str, metadata: Dict):
        """
        Updates the index with new text.
        Includes Semantic Chunking and Distributed Locking.
        """
        if not text.strip(): return

        # 1. Semantic Chunking (CPU Bound - do before lock)
        # Splits text based on meaning changes rather than arbitrary counts
        splitter = SemanticChunker(
            self.embeddings, 
            breakpoint_threshold_type="percentile"
        )
        chunks = splitter.create_documents([text], metadatas=[metadata])
        logger.info(f"Generated {len(chunks)} semantic chunks for {project_id}")

        # 2. Distributed Lock (Critical Section)
        # Ensures only one worker updates the index files at a time
        try:
            with lock_manager.acquire_lock(f"vector_index:{project_id}", timeout=120):
                
                # Load
                vector_store, _ = self.load_hybrid_index(project_id)
                
                # Update FAISS
                vector_store.add_documents(chunks)
                
                # Rebuild BM25 (Keyword Index)
                # We fetch all docs currently in the store to rebuild the keyword corpus
                all_docs = list(vector_store.docstore._dict.values())
                if all_docs:
                    tokenized_corpus = [d.page_content.split() for d in all_docs]
                    bm25 = BM25Okapi(tokenized_corpus)
                else:
                    bm25 = None
                
                # Save
                self.save_hybrid_index(vector_store, bm25, project_id)
                
        except Exception as e:
            logger.error(f"❌ Index update failed for Project {project_id}: {e}")
            raise e

vector_store_manager = VectorStoreManager()