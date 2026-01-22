from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
from pathlib import Path
from app.core.config import settings
from app.core.logger import get_logger


logger = get_logger(__name__)  
DATABASE_URL = settings.DATABASE_URL  # e.g. postgresql+asyncpg://user:pass@localhost/db

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
)

AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

async def init_db():
    """Initializes the database with tables from memory.sql"""
    sql_path = Path(__file__).parent.parent / "models" / "memory.sql"

    if sql_path.exists():
        with open(sql_path, "r") as f:
            sql_script = f.read()
            # Split by ; to handle multiple statements if driver doesn't support executing script at once
            statements = [s.strip() for s in sql_script.split(";") if s.strip()]

            async with engine.begin() as conn:
                print("Executing database initialization script...")
                for statement in statements:
                    await conn.execute(text(statement))
            logger.info("Database initialization script executed successfully.")
