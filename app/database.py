import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"

class Database:
    def __init__(self):
        self.pool = None

    async def connect(self):
        self.pool = await asyncpg.create_pool(DATABASE_URL)

    async def disconnect(self):
        if self.pool:
            await self.pool.close()

    async def fetch(self, query, *args):
        async with self.pool.acquire() as conn:
            return await conn.fetch(query, *args)

    async def fetchrow(self, query, *args):
        async with self.pool.acquire() as conn:
            return await conn.fetchrow(query, *args)

    async def execute(self, query, *args):
        async with self.pool.acquire() as conn:
            return await conn.execute(query, *args)

db = Database()

async def init_db():
    await db.connect()

    await db.execute("""
        CREATE TABLE IF NOT EXISTS models (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            name VARCHAR(200) NOT NULL,
            description TEXT,
            task VARCHAR(50),
            owner VARCHAR(100),
            created_at TIMESTAMP DEFAULT NOW(),
            updated_at TIMESTAMP DEFAULT NOW()
        );
        
        CREATE TABLE IF NOT EXISTS model_versions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            model_id UUID REFERENCES models(id),
            version VARCHAR(50),
            s3_path TEXT,
            framework VARCHAR(50),
            dataset VARCHAR(200),
            metrics JSONB,
            config JSONB,
            status VARCHAR(20) DEFAULT 'uploading',
            created_at TIMESTAMP DEFAULT NOW(),
            created_by VARCHAR(100),
            size_bytes BIGINT
        );
        
        CREATE TABLE IF NOT EXISTS audit_log (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id VARCHAR(100),
            action VARCHAR(50),
            entity_type VARCHAR(50),
            entity_id UUID,
            old_value JSONB,
            new_value JSONB,
            timestamp TIMESTAMP DEFAULT NOW()
        );
    """)