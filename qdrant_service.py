import uuid
from qdrant_client import QdrantClient
from qdrant_client.http import models
from typing import List, Dict, Any
from config import settings

class QdrantService:
    def __init__(self):
        # Initialize Qdrant client
        if settings.QDRANT_API_KEY:
            self.client = QdrantClient(
                host=settings.QDRANT_HOST,
                port=settings.QDRANT_PORT,
                api_key=settings.QDRANT_API_KEY
            )
        else:
            self.client = QdrantClient(
                host=settings.QDRANT_HOST,
                port=settings.QDRANT_PORT
            )

    def ensure_collection(self, collection_name: str, vector_size: int = 1024):
        """Ensure collection exists with proper configuration for Cohere embeddings (1024-dim)"""
        try:
            # Check if collection exists
            collections = self.client.get_collections()
            collection_exists = any(col.name == collection_name for col in collections.collections)

            if not collection_exists:
                self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=models.VectorParams(
                        size=vector_size,
                        distance=models.Distance.COSINE
                    )
                )
                print(f"Collection '{collection_name}' created successfully with {vector_size}-dimension vectors")
            else:
                print(f"Collection '{collection_name}' already exists")
        except Exception as e:
            print(f"Error ensuring collection '{collection_name}': {e}")
            raise

    def upsert_documents(self, collection_name: str, texts: List[str], payloads: List[Dict]):
        """Upsert documents with UUID IDs into the collection"""
        # Ensure collection exists before upserting
        self.ensure_collection(collection_name)

        points = []
        for i, (text, payload) in enumerate(zip(texts, payloads)):
            point_id = str(uuid.uuid4())  # Use UUID string as ID
            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=text,  # This should be the embedding vector, not text
                    payload=payload
                )
            )

        self.client.upsert(
            collection_name=collection_name,
            points=points
        )

    def upsert_vectors(self, collection_name: str, vectors: List[List[float]], payloads: List[Dict]):
        """Upsert vectors into the collection with UUID IDs"""
        # Ensure collection exists before upserting
        self.ensure_collection(collection_name)

        points = []
        for vector, payload in zip(vectors, payloads):
            point_id = str(uuid.uuid4())  # Use UUID string as ID
            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload
                )
            )

        self.client.upsert(
            collection_name=collection_name,
            points=points
        )

    def search_vectors(self, collection_name: str, query_vector: List[float], limit: int = 10):
        """Search for similar vectors in the collection"""
        # Ensure collection exists before searching
        self.ensure_collection(collection_name)

        results = self.client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=limit
        )
        return results

    def delete_collection(self, collection_name: str):
        """Delete a collection"""
        try:
            self.client.delete_collection(collection_name)
            print(f"Collection '{collection_name}' deleted successfully")
        except Exception as e:
            print(f"Error deleting collection '{collection_name}': {e}")

# Create a global instance
qdrant_service = QdrantService()