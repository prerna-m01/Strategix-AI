from backend.app.database.base import Base


def test_user_table_exists():
    assert "users" in Base.metadata.tables