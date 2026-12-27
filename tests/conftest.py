import secrets

import pytest
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool, StaticPool

import backend.app.models  # noqa: F401  (registers every model on Base)
from backend.app.config.settings import settings
from backend.app.database.base import Base

# The suite never uses the configured (development) database. Each run
# gets its own database on the same server, so runs can also overlap.
# This must happen before anything imports backend.app.database.session,
# which creates its engine from settings.DATABASE_URL on import.
_CONFIGURED_URL = make_url(settings.DATABASE_URL)
_TEST_DATABASE = f"strategix_test_{secrets.token_hex(6)}"
settings.DATABASE_URL = _CONFIGURED_URL.set(database=_TEST_DATABASE).render_as_string(
    hide_password=False
)


@pytest.fixture(autouse=True)
def reset_rate_limits():
    """Each test starts with empty login and AI question counters."""
    from backend.app.api import ai, auth

    limiters = (
        auth.failed_logins_per_account,
        auth.failed_logins_per_ip,
        ai.questions_per_minute,
        ai.questions_per_day,
    )
    for limiter in limiters:
        limiter.clear()
    yield
    for limiter in limiters:
        limiter.clear()


@pytest.fixture(autouse=True)
def keyword_search_only(monkeypatch):
    """Tests never download the embedding model: semantic search is off
    unless a test passes its own (fake) embedder explicitly."""
    monkeypatch.setattr(settings, "SEMANTIC_SEARCH_ENABLED", False)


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


# Account that the PostgreSQL-backed API tests sign their tokens for
# (see e.g. tests/test_analytics_api.py::_auth_headers).
API_TEST_USER_EMAIL = "admin@strategix.ai"


@pytest.fixture(scope="session", autouse=True)
def postgres_test_database():
    """Creates this run's empty PostgreSQL database with the full schema
    and the API test account, and drops it afterwards. If the server is
    unreachable this does nothing; tests that need PostgreSQL then fail
    on their own with a clear error, and the rest still run."""
    from backend.app.auth.hashing import hash_password
    from backend.app.database.session import SessionLocal, engine
    from backend.app.models.user import User

    server = create_engine(_CONFIGURED_URL, isolation_level="AUTOCOMMIT", poolclass=NullPool)
    try:
        with server.connect() as connection:
            connection.execute(text(f'CREATE DATABASE "{_TEST_DATABASE}"'))
    except OperationalError:
        yield
        return

    try:
        Base.metadata.create_all(engine)
        with SessionLocal() as db:
            db.add(
                User(
                    full_name="API Test Admin",
                    email=API_TEST_USER_EMAIL,
                    hashed_password=hash_password(secrets.token_urlsafe(24)),
                    is_active=True,
                    role="Admin",
                )
            )
            db.commit()
        yield
    finally:
        engine.dispose()
        with server.connect() as connection:
            connection.execute(text(f'DROP DATABASE "{_TEST_DATABASE}" WITH (FORCE)'))
