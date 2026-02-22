from pydantic import BaseModel, Field
from typing import Optional, Dict, List
from uuid import UUID 
from enum import Enum
import datetime

class TaskType(str, Enum):
    classification = "classification"
    regression = "regression"

class FrameworkType(str, Enum):
    pytorch = "pytorch"
    tensorflow = "tensorflow"
    sklearn = "sklearn"
    catboost = "catboost"
    lightgbm = "lightgbm"

class ModelStatus(str, Enum):
    active = "active"
    archived = "archived"
    uploading = "uploading"
    validating = "validating"

class ModelCreate(BaseModel):
    name: str
    description: str
    task: TaskType
    owner: str

class ModelResponse(BaseModel):
    id: UUID
    name: str
    description: str
    task: TaskType
    owner: str
    created_at: datetime.datetime

class VersionMetadata(BaseModel):
    version: Optional[str] = None
    dataset: str
    metrics: Dict = {}
    framework: FrameworkType
    config: Dict = {}

class VersionResponse(BaseModel):
    version_id: UUID
    model_id: UUID
    version: str
    dataset: str
    metrics: Dict
    framework: FrameworkType
    status: ModelStatus
    created_at: datetime.datetime
    size_bytes: int