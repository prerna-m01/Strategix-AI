import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import backend.app.models  # noqa: F401  (registers every model on Base)
from backend.app.database.base import Base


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
    from backend.app.config.settings import settings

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
def ensure_api_test_user():
    """Creates the API test account in the configured database if it
    does not exist yet, so the suite also passes on a fresh, empty
    database (CI). An existing account is never modified. If the
    database is unreachable this does nothing; tests that need it fail
    on their own with a clear error."""
    import secrets

    from sqlalchemy.exc import OperationalError

    from backend.app.auth.hashing import hash_password
    from backend.app.database.session import SessionLocal
    from backend.app.models.user import User

    try:
        db = SessionLocal()
        try:
            if not db.query(User).filter(User.email == API_TEST_USER_EMAIL).first():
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
        finally:
            db.close()
    except OperationalError:
        pass
    yield
