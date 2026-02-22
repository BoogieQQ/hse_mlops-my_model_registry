from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends, Query
from typing import Optional
import json

from models import ModelCreate, ModelResponse, VersionMetadata, VersionResponse
from services import ModelService

router = APIRouter()

async def get_current_user():
    return "borisov_im"

@router.post("/models", response_model=ModelResponse, status_code=201)
async def create_model(
    model_data: ModelCreate,
    user: str = Depends(get_current_user)
):
    service = ModelService()
    model = await service.create_model(model_data, user)
    return ModelResponse(**model)

@router.post("/models/{model_id}/versions", status_code=201)
async def upload_version(
    model_id: str,
    file: UploadFile = File(...),
    metadata: str = Form(...),
    user: str = Depends(get_current_user)
):
    try:
        metadata_obj = VersionMetadata(**json.loads(metadata))
    except json.JSONDecodeError:
        raise HTTPException(400, "Inelemlid JSON in metadata")
    
    service = ModelService()
    
    model = await service.model_repo.get_by_id(model_id)
    if not model:
        raise HTTPException(404, "Model not found")
    
    version = await service.create_version(model_id, file, metadata_obj, user)
    
    return {
        "version_id": version['id'],
        "model_id": model_id,
        "version": version['version'],
        "status": version['status']
    }

@router.get("/models")
async def list_models(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    service = ModelService()
    return await service.list_models(limit, offset)

@router.get("/models/{model_id}/versions")
async def list_versions(model_id: str):
    service = ModelService()
    
    model = await service.model_repo.get_by_id(model_id)
    if not model:
        raise HTTPException(404, "Model not found")
    
    versions = await service.get_model_versions(model_id)
    
    return {
        "model_id": model_id,
        "versions": [
            {
                "version_id": elem['id'],
                "version": elem['version'],
                "created_at": elem['created_at'],
                "framework": elem['framework'],
                "dataset": elem['dataset'],
                "metrics": elem['metrics'],
                "status": elem['status'],
                "size_bytes": elem['size_bytes']
            }
            for elem in versions
        ]
    }

@router.get("/versions/{version_id}/download")
async def download_version(version_id: str):
    service = ModelService()
    
    # TODO: redicrect на s3
    return {"url": f"/api/v1/files/{version_id}", "expires_in": 3600}