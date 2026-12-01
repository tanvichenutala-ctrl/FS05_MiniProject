import os

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    pass


def database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite:///./fs02.db")


def _async_url(url: str) -> str:
    if url.startswith("sqlite:///") and not url.startswith("sqlite+aiosqlite:///"):
        return url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


def sync_database_url(url: str) -> str:
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def make_engine(url: str | None = None):
    actual_url = sync_database_url(url or database_url())
    kwargs = {"check_same_thread": False} if actual_url.startswith("sqlite") else {}
    if actual_url in {"sqlite://", "sqlite:///:memory:"}:
        return create_engine(actual_url, connect_args=kwargs, poolclass=StaticPool, pool_pre_ping=True)
    return create_engine(actual_url, connect_args=kwargs, pool_pre_ping=True)


def make_async_engine(url: str | None = None):
    actual_url = _async_url(url or database_url())
    kwargs = {"check_same_thread": False} if actual_url.startswith("sqlite+") else {}
    if actual_url in {"sqlite+aiosqlite://", "sqlite+aiosqlite:///:memory:"}:
        return create_async_engine(actual_url, connect_args=kwargs, poolclass=StaticPool, pool_pre_ping=True)
    return create_async_engine(actual_url, connect_args=kwargs, pool_pre_ping=True)


engine = make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
async_engine = make_async_engine()
AsyncSessionLocal = async_sessionmaker(bind=async_engine, class_=AsyncSession, autoflush=False, expire_on_commit=False)


def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


async def get_async_session():
    async with AsyncSessionLocal() as session:
        yield session
