# import asyncpg
# import asyncio
# from typing import Optional
# from config import settings

# class NeonClient:
#     def __init__(self):
#         self.pool: Optional[asyncpg.Pool] = None
#         self._lock = asyncio.Lock()  # Prevent duplicate pools

#     async def connect(self):
#         """Create a connection pool to Neon Postgres database with safe reconnection"""
#         async with self._lock:
#             if self.pool is not None:
#                 print("Connection pool already exists")
#                 return

#             try:
#                 self.pool = await asyncpg.create_pool(
#                     dsn=settings.NEON_DATABASE_URL,
#                     min_size=1,
#                     max_size=10,
#                     command_timeout=60,
#                     # Add connection parameters for better reliability
#                     server_settings={
#                         "application_name": "RAG Backend",
#                         "tcp_user_timeout": "60000",  # 60 seconds
#                     }
#                 )
#                 print("Connected to Neon Postgres database")
#             except Exception as e:
#                 print(f"Error connecting to Neon database: {e}")
#                 raise

#     async def disconnect(self):
#         """Close the connection pool safely"""
#         async with self._lock:
#             if self.pool:
#                 await self.pool.close()
#                 self.pool = None
#                 print("Disconnected from Neon Postgres database")

#     async def fetch(self, query: str, *args):
#         """Execute a fetch query against the database"""
#         if not self.pool:
#             raise Exception("Database not connected - call connect() first")

#         try:
#             async with self.pool.acquire() as connection:
#                 return await connection.fetch(query, *args)
#         except asyncpg.PostgreSQLError as e:
#             print(f"PostgreSQL error in fetch: {e}")
#             raise
#         except Exception as e:
#             print(f"Error in fetch: {e}")
#             raise

#     async def fetchrow(self, query: str, *args):
#         """Execute a fetchrow query against the database"""
#         if not self.pool:
#             raise Exception("Database not connected - call connect() first")

#         try:
#             async with self.pool.acquire() as connection:
#                 return await connection.fetchrow(query, *args)
#         except asyncpg.PostgreSQLError as e:
#             print(f"PostgreSQL error in fetchrow: {e}")
#             raise
#         except Exception as e:
#             print(f"Error in fetchrow: {e}")
#             raise

#     async def execute(self, command: str, *args):
#         """Execute a command against the database"""
#         if not self.pool:
#             raise Exception("Database not connected - call connect() first")

#         try:
#             async with self.pool.acquire() as connection:
#                 return await connection.execute(command, *args)
#         except asyncpg.PostgreSQLError as e:
#             print(f"PostgreSQL error in execute: {e}")
#             raise
#         except Exception as e:
#             print(f"Error in execute: {e}")
#             raise

# # Create a global instance
# neon_client = NeonClient()
import asyncpg
import asyncio
import ssl
from typing import Optional
from config import settings


class NeonClient:
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
        self._lock = asyncio.Lock()

    async def connect(self):
        """Create a secure connection pool to Neon Postgres"""
        async with self._lock:
            if self.pool is not None:
                print("Connection pool already exists")
                return

            try:
                ssl_ctx = ssl.create_default_context()

                self.pool = await asyncpg.create_pool(
                    dsn=settings.DATABASE_URL,   # ✅ USE THIS
                    ssl=ssl_ctx,                 # ✅ FORCE SSL
                    min_size=1,
                    max_size=10,
                    command_timeout=60,
                    server_settings={
                        "application_name": "RAG Backend"
                    }
                )

                print("Connected to Neon Postgres database")

            except Exception as e:
                print(f"Error connecting to Neon database: {e}")
                raise

    async def disconnect(self):
        async with self._lock:
            if self.pool:
                await self.pool.close()
                self.pool = None
                print("Disconnected from Neon Postgres database")

    async def fetch(self, query: str, *args):
        if not self.pool:
            raise RuntimeError("Database not connected")

        async with self.pool.acquire() as connection:
            return await connection.fetch(query, *args)

    async def fetchrow(self, query: str, *args):
        if not self.pool:
            raise RuntimeError("Database not connected")

        async with self.pool.acquire() as connection:
            return await connection.fetchrow(query, *args)

    async def execute(self, command: str, *args):
        if not self.pool:
            raise RuntimeError("Database not connected")

        async with self.pool.acquire() as connection:
            return await connection.execute(command, *args)


neon_client = NeonClient()
