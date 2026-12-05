from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://cjn_admin:cjn_secure_password@localhost:5432/cjn_agent_db"
    SYNC_DATABASE_URL: str = "postgresql://cjn_admin:cjn_secure_password@localhost:5432/cjn_agent_db"
    GEMINI_API_KEY: str = ""

    class Config:
        env_file = ".env"

settings = Settings()