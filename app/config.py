from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    POSTGRES_HOST: str = "localhost"     
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "model_registry"
    
    STORAGE_PATH: str = "./data/models"
    
    DEBUG: bool = False
    SECRET_KEY: str = "dev-secret-key"      # TODO: добавить получение ключа из vault
    
    class Config:
        env_file = ".env" 
        env_file_encoding = "utf-8"

settings = Settings()