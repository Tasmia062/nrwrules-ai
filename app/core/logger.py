import logging
import sys
import json
from pathlib import Path
from logging.handlers import RotatingFileHandler
from app.core.config import settings

class JsonFormatter(logging.Formatter):
    """
    Formatter that outputs JSON strings after parsing the LogRecord.
    """
    def __init__(self, fmt_dict: dict = None, time_format: str = "%Y-%m-%dT%H:%M:%S"):
        super().__init__()
        self.fmt_dict = fmt_dict if fmt_dict is not None else {
            "timestamp": "asctime",
            "level": "levelname",
            "name": "name",
            "message": "message",
            "file": "filename",
            "line": "lineno"
        }
        self.default_time_format = time_format
        self.datefmt = time_format

    def format(self, record):
        record.message = record.getMessage()
        if self.usesTime():
            record.asctime = self.formatTime(record, self.datefmt)

        log_record = {
            k: record.__dict__.get(v, v)
            for k, v in self.fmt_dict.items()
        }
        
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)
            
        return json.dumps(log_record, default=str)

def setup_logging():
    """
    Configure the root logger with:
    1. Console handler (Standard Text)
    2. File handler (JSON Lines)
    """
    log_dir = Path(settings.LOG_DIRECTORY)
    log_dir.mkdir(exist_ok=True)
    
    root_logger = logging.getLogger()
    root_logger.setLevel(settings.LOG_LEVEL)
    
    # Remove existing handlers to avoid duplication
    if root_logger.hasHandlers():
        root_logger.handlers.clear()

    # --- Console Handler (Human Readable) ---
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(settings.LOG_LEVEL)
    console_formatter = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)

    # --- File Handler (JSON for easy parsing) ---
    file_path = log_dir / settings.LOG_FILE
    file_handler = RotatingFileHandler(
        file_path,
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(settings.LOG_LEVEL)
    
    json_formatter = JsonFormatter(
        fmt_dict={
            "timestamp": "asctime",
            "level": "levelname",
            "logger": "name",
            "message": "message",
            "module": "module",
            "function": "funcName",
            "line": "lineno"
        }
    )
    file_handler.setFormatter(json_formatter)
    root_logger.addHandler(file_handler)
    
    # Log startup
    logging.info(f"Logging initialized. Writing to {file_path}")

def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)

# Initialize logging on import (or can be called explicitly in main)
setup_logging()