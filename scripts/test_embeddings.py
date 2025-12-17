#!/usr/bin/env python3
"""
Test script for embeddings functionality
"""
import asyncio
import sys
import os

# Add the parent directory to the path so we can import modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from embeddings import embedding_service

async def test_embeddings():
    """Test embedding functionality with a small text"""
    try:
        print("Testing embeddings functionality...")

        # Test single embedding
        text = "This is a test sentence for embedding."
        embedding = await embedding_service.create_embedding(text)

        print(f"✓ Embedding created successfully")
        print(f"✓ Embedding length: {len(embedding)}")
        print(f"✓ First 5 values: {embedding[:5]}")

        # Test multiple embeddings
        texts = ["First test sentence.", "Second test sentence.", "Third test sentence."]
        embeddings = await embedding_service.create_embeddings(texts)

        print(f"✓ Multiple embeddings created successfully")
        print(f"✓ Number of embeddings: {len(embeddings)}")
        print(f"✓ Length of first embedding: {len(embeddings[0]) if embeddings else 0}")

        return True
    except Exception as e:
        print(f"✗ Error testing embeddings: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_embeddings())
    if not success:
        sys.exit(1)
    print("✓ Embeddings test passed")