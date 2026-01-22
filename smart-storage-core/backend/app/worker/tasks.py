import asyncio
from celery import chain
from app.worker.celery_app import celery_app, PredictTask
from app.services.ocr.service import ocr_service
from app.services.vector.store import vector_store_manager
from app.services.storage import storage_service
from app.db.session import AsyncSessionLocal
from app.db.models import File, FileStatus, Vault
from sqlalchemy import select
import logging
import io
import hashlib
from sqlalchemy import select, and_
from app.services.graph.connector import GraphService
from app.services.graph.extractor import entity_extractor

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, base=PredictTask, name="run_graph_task", autoretry_for=(Exception,), retry_backoff=True)
def run_graph_task(self, prev_result):
    """
    Step 3: Graph Population (Runs after or parallel to Vector)
    """
    if not prev_result or prev_result.get("status") != "success": return

    file_id = prev_result["file_id"]
    text_key = prev_result["text_s3_key"]
    
    # We need to run this inside an async loop
    async def logic():
        async with AsyncSessionLocal() as db:
             # Fetch Metadata
            result = await db.execute(select(File).where(File.id == file_id))
            file_record = result.scalars().first()
            if not file_record: return

            try:
                # 1. Fetch Text
                response = storage_service.client.get_object(storage_service.bucket_name, text_key)
                text_content = response.read().decode('utf-8')
                response.close()
                response.release_conn()

                # 2. Extract Entities (LLM)
                logger.info(f"🔍 Extracting Entities for {file_record.filename}...")
                entities = await entity_extractor.extract(text_content)
                
                # 3. Ingest to Neo4j
                # Note: GraphService uses blocking Bolt driver, safe to call here directly or wrap in executor
                gs = GraphService.get_instance()
                gs.ingest_file_entities(
                    user_id=str(file_record.uploader_id),
                    file_id=str(file_record.id),
                    filename=file_record.filename,
                    entities=entities
                )
                
            except Exception as e:
                logger.error(f"Graph Task Failed: {e}")
                # We don't fail the whole pipeline if Graph fails, just log it.

    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(logic())

# Update Orchestrator to include Graph Task
@celery_app.task(bind=True, name="process_file_upload")
def pipeline_orchestrator(self, file_id: str):
    # OCR -> (Vector | Graph)
    # We can run Vector and Graph in parallel using Celery Group, or chain them.
    # Simple Chain for now: OCR -> Vector -> Graph
    from celery import chain
    workflow = chain(
        run_ocr_task.s(file_id),
        run_vector_task.s(),
        run_graph_task.s()
    )
    workflow.apply_async()

# --- STEP 1: OCR ---
@celery_app.task(bind=True, base=PredictTask, name="run_ocr_task", autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def run_ocr_task(self, file_id: str):
    logger.info(f"Step 1: OCR for {file_id}")
    
    # We return a dict to be passed to the next task in the chain
    result_payload = {"file_id": file_id, "status": "failed"}

    async def logic():
        async with AsyncSessionLocal() as db:
            # Fetch File
            result = await db.execute(select(File).where(File.id == file_id))
            file_record = result.scalars().first()
            if not file_record: return None

            # Update Status
            file_record.status = FileStatus.PROCESSING
            await db.commit()

            try:
                # Download
                response = storage_service.client.get_object(
                    storage_service.bucket_name, file_record.s3_key
                )
                file_bytes = response.read()
                response.close()
                response.release_conn()
                file_hash = hashlib.sha256(file_bytes).hexdigest()

                # 2. --- OPTIMIZATION: CALCULATE HASH ---
                file_hash = hashlib.sha256(file_bytes).hexdigest()
                
                # Check for duplicates in the SAME Vault/Project to allow reuse
                # (We don't share across projects for security privacy, unless it's Global Vault)
                stmt = select(File).where(
                    and_(
                        File.content_hash == file_hash,
                        File.vault_id == file_record.vault_id,
                        File.status == FileStatus.FINISHED,
                        File.id != file_id
                    )
                )
                existing_file = (await db.execute(stmt)).scalars().first()

                if existing_file and existing_file.meta_data:
                    logger.info(f"♻️ Duplicate found (ID: {existing_file.id}). Cloning metadata...")
                    
                    # 3. Clone Metadata & Skip AI Processing
                    file_record.content_hash = file_hash
                    file_record.meta_data = existing_file.meta_data
                    file_record.status = FileStatus.FINISHED # Jump straight to finish? 
                    # Actually, we still need to index it if the Vector Store is per-file.
                    # But since our Vector Store is per-Project, and it's the same Vault,
                    # the vectors are already in the Project Index!
                    
                    # So we can effectively skip EVERYTHING.
                    file_record.status = FileStatus.FINISHED
                    await db.commit()
                    
                    return {
                        "file_id": file_id,
                        "status": "skipped_duplicate" # Signal next task to skip
                    }

                # 4. If Unique: Proceed
                file_record.content_hash = file_hash
                await db.commit() # Save hash early


                # Run OCR
                ocr_data = ocr_service.process_document(file_bytes, file_record.mime_type)
                
                # --- OPTIMIZATION: SAVE TEXT TO MINIO ---
                # Instead of returning text, we save it to a temp path
                text_key = f"intermediate/{file_id}/extracted.txt"
                text_bytes = ocr_data["text_content"].encode('utf-8')
                
                storage_service.client.put_object(
                    storage_service.bucket_name,
                    text_key,
                    io.BytesIO(text_bytes),
                    len(text_bytes),
                    content_type="text/plain"
                )
                
                # Update Metadata
                meta = file_record.meta_data or {}
                meta.update({
                    "ocr_confidence": ocr_data["ocr_confidence"],
                    "page_count": ocr_data["page_count"],
                    "engine": ocr_data["source_engine"],
                    "text_key": text_key # Save reference
                })
                file_record.meta_data = meta
                await db.commit()
                
                # Payload is now lightweight
                return {
                    "file_id": file_id,
                    "text_s3_key": text_key, # Pass Key, not Content
                    "status": "success"
                }

            except Exception as e:
                logger.error(f"OCR Error: {e}")
                file_record.status = FileStatus.FAILED
                await db.commit()
                raise e # Trigger Retry

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop.run_until_complete(logic())


# --- STEP 2: VECTORIZATION ---
@celery_app.task(bind=True, base=PredictTask, name="run_vector_task", autoretry_for=(Exception,), retry_backoff=True)
def run_vector_task(self, prev_result):
    """
    Receives output from run_ocr_task
    """
    if not prev_result or prev_result.get("status") != "success":
        logger.error("Skipping Vector task due to OCR failure")
        return

    file_id = prev_result["file_id"]
    text_key = prev_result["text_s3_key"]
    
    logger.info(f"Step 2: Vectorizing {file_id} (Length: {len(text_key)})")

    async def logic():
        async with AsyncSessionLocal() as db:
            # Need Project ID
            result = await db.execute(select(File).where(File.id == file_id))
            file_record = result.scalars().first()
            
            # Join Logic to get Project ID
            vault_res = await db.execute(select(Vault).where(Vault.id == file_record.vault_id))
            vault = vault_res.scalars().first()
            project_id = str(vault.project_id)

            try:

                logger.info(f"Fetching extracted text from: {text_key}")
                response = storage_service.client.get_object(
                    storage_service.bucket_name, text_key
                )
                text_content = response.read().decode('utf-8')
                response.close()
                response.release_conn()

                # Add to Index (Handles Locking Internally)
                meta = {
                    "file_id": str(file_id),
                    "filename": file_record.filename
                }
                
                vector_store_manager.add_document(
                    project_id=project_id,
                    text=text_content,
                    metadata=meta
                )

                # Final Status Update
                file_record.status = FileStatus.FINISHED
                await db.commit()
                logger.info(f"✅ Pipeline Successfully Finished for {file_id}")

            except Exception as e:
                logger.error(f"Vector Error: {e}")
                # We don't mark as FAILED immediately, we let Celery retry.
                # Only if max retries hit, it stays stuck or needs manual intervention.
                raise e

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(logic())