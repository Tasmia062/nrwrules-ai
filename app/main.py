from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.daily_insight import router as daily_insight_router
from app.core.logger import get_logger
from app.api.v1.endpoints.postpartum_tip import router as postpartum_tip_router
from app.api.v1.endpoints.product_recommendation import router as pregnancy_products_router
from app.api.v1.endpoints.pregnancy_food import router as pregnancy_food_router
from app.core.config import settings
from app.db.database import init_db

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up the application.")
    try:
        await init_db()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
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

app.include_router(chat_router, tags=["MamaBot"])
app.include_router(daily_insight_router)
app.include_router(postpartum_tip_router)
app.include_router(pregnancy_products_router)
app.include_router(pregnancy_food_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error. Please contact support."}
    )
