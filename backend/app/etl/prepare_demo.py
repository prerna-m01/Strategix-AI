"""Prepares a demo deployment at startup (run by scripts/start.sh).

    python -m backend.app.etl.prepare_demo

Does nothing unless DEMO_SEED=true. Then:
1. Loads datasets/raw/*.csv (the fictional Corvane Group dataset) when
   the database has no companies yet. Never touches existing data.
2. Creates the demo login from DEMO_USER_EMAIL / DEMO_USER_PASSWORD as a
   read-only "Viewer" (can browse and ask, cannot change records), if it
   does not exist yet. An existing account is left as it is.
"""

from sqlalchemy import func

from backend.app.auth.dependencies import READ_ONLY_ROLE
from backend.app.auth.hashing import hash_password
from backend.app.config.settings import settings
from backend.app.core.logger import logger
from backend.app.database.session import SessionLocal
from backend.app.etl.orchestrator import run_etl_pipeline
from backend.app.models.company import Company
from backend.app.models.user import User


def prepare_demo(db) -> dict:
    report = {"data_loaded": False, "demo_user_created": False}

    if db.query(func.count(Company.id)).scalar() == 0:
        results = run_etl_pipeline(db)
        report["data_loaded"] = True
        report["rows"] = results
        logger.info("Demo data loaded: %s", results)

    email, password = settings.DEMO_USER_EMAIL, settings.DEMO_USER_PASSWORD
    if email and password and not db.query(User).filter(User.email == email).first():
        db.add(
            User(
                full_name="Demo Viewer",
                email=email,
                hashed_password=hash_password(password),
                is_active=True,
                role=READ_ONLY_ROLE,
            )
        )
        db.commit()
        report["demo_user_created"] = True
        logger.info("Demo login created for %s (read-only)", email)

    return report


def main() -> None:
    if not settings.DEMO_SEED:
        print("DEMO_SEED is off; nothing to prepare.")
        return
    db = SessionLocal()
    try:
        print(prepare_demo(db))
    finally:
        db.close()


if __name__ == "__main__":
    main()
