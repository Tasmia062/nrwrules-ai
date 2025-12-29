import logging
import sys
from pathlib import Path
from app.core.config import settings


def setup_logging():
    Path(settings.LOG_DIRECTORY).mkdir(exist_ok=True)
    
    # Configure root logger
    logging.basicConfig(
        level=settings.LOG_LEVEL,
        format='%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[
            # Console handler
            logging.StreamHandler(sys.stdout),

            # File handler with rotation
            logging.handlers.RotatingFileHandler(
                Path(settings.LOG_DIRECTORY) / Path(settings.LOG_FILE),
                maxBytes=10*1024*1024,  # 10MB
                backupCount=3,
                encoding='utf-8'
            )
        ]
    )

def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


setup_logging()