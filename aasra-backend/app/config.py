import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Local-only fallback. Production deployments must set a unique environment secret.
    SECRET_KEY: str = "local-development-only-change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    
    # DB settings
    DATABASE_URL: str = ""
    USE_SQLITE: bool = True
    SQLITE_URL: str = "sqlite:///./aasra.db"
    
    # Storage
    UPLOAD_DIR: str = "uploads/"
    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_STORAGE_BUCKET: str = "case-documents"

    # Comma-separated browser origins allowed to call the API.
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip().rstrip("/") for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

def get_settings() -> Settings:
    return Settings()
