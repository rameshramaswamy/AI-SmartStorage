# Neo4j Driver Connection
from neo4j import GraphDatabase
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class GraphService:
    _instance = None

    def __init__(self):
        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI, 
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )

    def close(self):
        self.driver.close()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = GraphService()
        return cls._instance

    def ingest_file_entities(self, user_id: str, file_id: str, filename: str, entities: list):
        """
        Creates nodes and relationships:
        (User)-[:UPLOADED]->(File)
        (File)-[:MENTIONS]->(Entity)
        """
        query = """
        MERGE (u:User {id: $user_id})
        MERGE (f:File {id: $file_id})
        ON CREATE SET f.filename = $filename, f.created_at = datetime()
        
        MERGE (u)-[:UPLOADED]->(f)
        
        FOREACH (ent IN $entities |
            MERGE (e:Entity {name: ent.text})
            ON CREATE SET e.type = ent.label
            MERGE (f)-[:MENTIONS]->(e)
        )
        """
        try:
            with self.driver.session() as session:
                session.run(query, user_id=str(user_id), file_id=str(file_id), filename=filename, entities=entities)
            logger.info(f"🕸️  Graph Updated for File {file_id}")
        except Exception as e:
            logger.error(f"Graph Ingestion Failed: {e}")

    def get_visualization_data(self, project_id: str = None):
        """
        Returns data for frontend graph visualization library (Force Graph).
        """
        # Simple query to get User -> File -> Entity
        query = """
        MATCH (u:User)-[r1]->(f:File)-[r2]->(e:Entity)
        RETURN u, r1, f, r2, e LIMIT 100
        """
        nodes = {}
        links = []

        with self.driver.session() as session:
            result = session.run(query)
            for record in result:
                # Process User
                u = record['u']
                nodes[u.element_id] = {"id": u.element_id, "label": "User", "name": u.get('id')} # simplified
                
                # Process File
                f = record['f']
                nodes[f.element_id] = {"id": f.element_id, "label": "File", "name": f.get('filename')}
                
                # Process Entity
                e = record['e']
                nodes[e.element_id] = {"id": e.element_id, "label": e.get('type'), "name": e.get('name')}
                
                # Links
                links.append({"source": u.element_id, "target": f.element_id, "label": "UPLOADED"})
                links.append({"source": f.element_id, "target": e.element_id, "label": "MENTIONS"})

        return {
            "nodes": list(nodes.values()),
            "links": links
        }

graph_service = GraphService()