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


    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
