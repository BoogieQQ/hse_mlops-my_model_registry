import os
import shutil
import uuid
from pathlib import Path
from datetime import datetime
from config import settings
from repositories import ModelRepository, VersionRepository, AuditRepository
from models import ModelStatus

class FileStorage:
    def __init__(self, base_path=settings.STORAGE_PATH):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    async def save(self, file_content, model_id, version):
        model_dir = self.base_path / model_id
        model_dir.mkdir(exist_ok=True)
        
        file_path = model_dir / f"model_{version}.bin"
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        return str(file_path)
    
    def get_size(self, file_content):
        return len(file_content)

class ModelService:
    def __init__(self):
        self.model_repo = ModelRepository()
        self.version_repo = VersionRepository()
        self.audit_repo = AuditRepository()
        self.storage = FileStorage()
    
    async def create_model(self, model_data, user):
        data = model_data.dict()
        data['created_by'] = user
        
        model = await self.model_repo.create(data)
        await self.audit_repo.log(user, "CREATE", "model", model['id'])
        
        return model
    
    async def create_version(self, model_id, file, metadata, user):
        content = await file.read()
        size = self.storage.get_size(content)
        
        # TODO: добавить проверку на невозможность добавления модели той же версии
        version_str = metadata.version or f"v{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        file_path = await self.storage.save(content, model_id, version_str)
        
        version_data = {
            'model_id': model_id,
            'version': version_str,
            's3_path': file_path,  # TODO:  перехать на s3
            'framework': metadata.framework.value,
            'dataset': metadata.dataset,
            'metrics': metadata.metrics,
            'config': metadata.config,
            'created_by': user,
            'size_bytes': size
        }
        
        version = await self.version_repo.create(version_data)
        
        # TODO: прикрутить kafka
        # TODO: прикртить логирование метрик в click house в зависимости от успешности работы воркера
        await self.version_repo.update_status(version['id'], ModelStatus.active)
        
        await self.audit_repo.log(user, "UPLOAD", "version", version['id'])
        
        return version
    
    async def list_models(self, limit, offset):
        models = await self.model_repo.list(limit, offset)
        total = await self.model_repo.count()
        return {"total": total, "items": models}
    
    async def get_model_versions(self, model_id):
        return await self.version_repo.get_by_model(model_id)