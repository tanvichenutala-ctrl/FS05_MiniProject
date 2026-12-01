import asyncio

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.database import Base, make_engine, get_async_session, get_session
from app.main import app
from app import models  # noqa: F401


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-that-is-long-enough-123456")
    monkeypatch.setenv("FS09_EMBEDDING_PROVIDER", "mock")
    database_file = tmp_path / "tests.sqlite3"
    sync_url = f"sqlite:///{database_file.as_posix()}"
    async_url = f"sqlite+aiosqlite:///{database_file.as_posix()}"
    engine = make_engine(sync_url)
    async_engine = create_async_engine(
        async_url,
        connect_args={"check_same_thread": False},
        poolclass=NullPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    TestingAsyncSession = async_sessionmaker(bind=async_engine, class_=AsyncSession, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)
    app.state.testing_session_factory = TestingSession

    def override_session():
        with TestingSession() as session:
            yield session

    async def override_async_session():
        async with TestingAsyncSession() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_async_session] = override_async_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    del app.state.testing_session_factory
    Base.metadata.drop_all(engine)
    engine.dispose()
    asyncio.run(async_engine.dispose())
