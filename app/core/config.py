from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str 
    PROJECT_DESCRIPTION: str 
    PROJECT_VERSION: str = "0.1.0"
    ROOT_PATH: str = "/api/v1"

    LOG_LEVEL: str = "INFO"
    LOG_DIRECTORY: str = "logs"
    LOG_FILE: str = "app.log"

    LOG_FILE_MAX_BYTES: int = 10 * 1024 * 1024  # 10MB
    LOG_FILE_BACKUP_COUNT: int = 3
    LOG_FILE_ENCODING: str = "utf-8"

    GEMINI_API_KEY: str
    AZURE_OPENAI_API_KEY: str
    AZURE_OPENAI_ENDPOINT: str
    AZURE_OPENAI_API_VERSION: str = "2024-12-01-preview"

    AZURE_CHAT_DEPLOYMENT: str
    AZURE_EMBEDDING_DEPLOYMENT: str
    #MONGODB_URI: str
    #MONGODB_DB: str
    #MONGODB_COLLECTION: str
    DATABASE_URL: str
    LANGGRAPH_CHECKPOINT_NS: str = "langgraph_checkpoints"
    POSTGRES_USER: str 
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432


    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
