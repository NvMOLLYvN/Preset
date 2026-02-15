from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
import os
from pathlib import Path

# Database URL - using SQLite for simplicity (can switch to PostgreSQL)
# For PostgreSQL: DATABASE_URL = "postgresql+asyncpg://user:password@localhost/restaurant_db"
ROOT_DIR = Path(__file__).parent.parent
DATABASE_URL = f"sqlite+aiosqlite:///{ROOT_DIR}/restaurant.db"

# Create async engine
engine = create_async_engine(
    DATABASE_URL,
    echo=True,
    future=True
)

# Create async session factory
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Base class for models
class Base(DeclarativeBase):
    pass

# Dependency to get DB session
async def get_db():
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()

# Initialize database
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
