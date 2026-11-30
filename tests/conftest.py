import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import backend.app.models  # noqa: F401  (registers every model on Base)
from backend.app.database.base import Base


@pytest.fixture
def sqlite_db():
    """An isolated, empty in-memory database with the full schema.

    For tests that need known fixture data (or a known-empty dataset)
    without touching the shared development PostgreSQL database.
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()

    try:
        yield session
    finally:
        session.close()
        engine.dispose()
