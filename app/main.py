import logging
from fastapi import FastAPI
from contextlib import asynccontextmanager

from app.core.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up the application.")
    yield
    logger.info("Shutting down the application.")

app = FastAPI(
    title=settings.PROJECT_NAME,    
    description=settings.PROJECT_DESCRIPTION,
    version=settings.PROJECT_VERSION,
    root_path=settings.ROOT_PATH,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)


@app.get("/")
async def read_root():
    logger.info("Root endpoint accessed.")
    return {"message": "Welcome to the LookUp API!"}
