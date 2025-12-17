#!/usr/bin/env python3
"""
Test script for database connectivity
"""
import asyncio
import sys
import os

# Add the parent directory to the path so we can import modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from neon_client import neon_client

async def test_db_connection():
    """Test database connection by executing a simple query"""
    try:
        print("Testing database connection...")
        await neon_client.connect()
        print("✓ Connected to database successfully")

        # Execute a simple query
        result = await neon_client.execute_query("SELECT 1 as test")
        print(f"✓ Query executed successfully, result: {result}")

        await neon_client.disconnect()
        print("✓ Disconnected from database")

        return True
    except Exception as e:
        print(f"✗ Error testing database connection: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_db_connection())
    if not success:
        sys.exit(1)
    print("✓ Database connection test passed")