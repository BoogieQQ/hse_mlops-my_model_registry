import uuid
import json
from typing import Optional, List
from database import db

class ModelRepository():
    def __init__(self):
        super().__init__()
    
    async def create(self, data):
        query = """
            INSERT INTO models (id, name, description, task, owner, created_by)
            VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING *
        """
        model_id = str(uuid.uuid4())
        row = await db.fetchrow(query, model_id, data['name'], data['description'], 
                                data['task'], data['owner'], data.get('created_by'))
        return dict(row) if row else None
    
    async def get_by_id(self, model_id):
        # TODO: прикрутить редис
        query = "SELECT * FROM models WHERE id = $1"
        row = await db.fetchrow(query, model_id)
        return dict(row) if row else None
    
    async def list(self, limit=100, offset=0):
        # TODO: прикрутить редис
        query = "SELECT * FROM models ORDER BY created_at DESC LIMIT $1 OFFSET $2"
        rows = await db.fetch(query, limit, offset)
        return [dict(r) for r in rows]
    
    async def count(self):
        # TODO: прикрутить редис
        row = await db.fetchrow("SELECT COUNT(*) as count FROM models")
        return row['count']

class VersionRepository():
    def __init__(self):
        super().__init__()
    
    async def create(self, data):
        query = """
            INSERT INTO model_versions 
            (id, model_id, version, s3_path, framework, dataset, metrics, config, status, created_by, size_bytes)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING *
        """
        version_id = str(uuid.uuid4())
        row = await db.fetchrow(
            query, version_id, data['model_id'], data['version'], data['s3_path'],
            data['framework'], data['dataset'], json.dumps(data.get('metrics', {})),
            json.dumps(data.get('config', {})), data.get('status', 'uploading'),
            data['created_by'], data['size_bytes']
        )
        return dict(row) if row else None
    
    async def get_by_model(self, model_id):
        # TODO: прикрутить редис
        query = "SELECT * FROM model_versions WHERE model_id = $1 ORDER BY created_at DESC"
        rows = await db.fetch(query, model_id)
        return [dict(r) for r in rows]
    
    async def update_status(self, version_id, status):
        query = "UPDATE model_versions SET status = $1 WHERE id = $2 RETURNING *"
        row = await db.fetchrow(query, status, version_id)
        return dict(row) if row else None

class AuditRepository():
    def __init__(self):
        super().__init__()
    
    async def log(self, user_id, action, entity_type, entity_id, old_value=None, new_value=None):
        query = """
            INSERT INTO audit_log (id, user_id, action, entity_type, entity_id, old_value, new_value)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
        """
        await db.execute(query, str(uuid.uuid4()), user_id, action, entity_type, 
                        entity_id, json.dumps(old_value) if old_value else None,
                        json.dumps(new_value) if new_value else None)