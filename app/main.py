import logging
from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.daily_insight import router as daily_insight_router
from app.core.logger import get_logger
from app.api.v1.endpoints.postpartum_tip import router as postpartum_tip_router
from app.api.v1.endpoints.product_recommendation import router as pregnancy_products_router
from app.api.v1.endpoints.pregnancy_food import router as pregnancy_food_router
from app.core.config import settings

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

app.include_router(chat_router)
app.include_router(daily_insight_router)
app.include_router(postpartum_tip_router)
app.include_router(pregnancy_products_router)
app.include_router(pregnancy_food_router)
