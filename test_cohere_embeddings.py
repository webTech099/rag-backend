#!/usr/bin/env python3
"""
Test script to verify Cohere embeddings are working properly
"""
import asyncio
from embeddings import embedding_service

async def test_cohere_embeddings():
    print("Testing Cohere embeddings...")

    # Test single embedding
    text = "This is a test sentence for embedding."
    embedding = await embedding_service.create_embedding(text)
    print(f"Single embedding length: {len(embedding)}")
    print(f"First 5 values: {embedding[:5]}")

    # Test batch embedding
    texts = ["First sentence", "Second sentence", "Third sentence"]
    embeddings = await embedding_service.create_embeddings(texts)
    print(f"Batch embeddings count: {len(embeddings)}")
    print(f"Each embedding length: {len(embeddings[0]) if embeddings else 0}")

    # Verify dimensions are 1024 (Cohere's embed-english-v3.0)
    if embedding and len(embedding) == 1024:
        print("✅ Embedding dimensions are correct (1024)")
    else:
        print(f"❌ Embedding dimensions are incorrect: {len(embedding) if embedding else 0}")

    print("Test completed!")

if __name__ == "__main__":
    asyncio.run(test_cohere_embeddings())