import cohere
import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import List
from config import settings

class EmbeddingService:
    def __init__(self, model: str = "embed-english-v3.0"):
        self.model = model
        self.client = cohere.Client(api_key=settings.COHERE_API_KEY)
        self.executor = ThreadPoolExecutor(max_workers=4)

    async def create_embedding(self, text: str) -> List[float]:
        """Create embedding for a single text"""
        loop = asyncio.get_event_loop()
        try:
            # Run the sync cohere client in a thread pool to avoid blocking
            response = await loop.run_in_executor(
                self.executor,
                lambda: self.client.embed(
                    texts=[text],
                    model=self.model,
                    input_type="search_document"
                )
            )
            return response.embeddings[0]
        except Exception as e:
            print(f"Error creating embedding: {e}")
            return []

    async def create_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Create embeddings for multiple texts"""
        loop = asyncio.get_event_loop()
        try:
            # Run the sync cohere client in a thread pool to avoid blocking
            response = await loop.run_in_executor(
                self.executor,
                lambda: self.client.embed(
                    texts=texts,
                    model=self.model,
                    input_type="search_document"
                )
            )
            return response.embeddings
        except Exception as e:
            print(f"Error creating embeddings: {e}")
            # Fallback to individual embeddings if batch fails
            embeddings = []
            for text in texts:
                embedding = await self.create_embedding(text)
                embeddings.append(embedding)
            return embeddings

# Create a global instance
embedding_service = EmbeddingService()