"""add currency to clients, projects, campaigns and employees

Revision ID: 3b7e1c5a9d42
Revises: 016f6679189b
Create Date: 2026-12-27 12:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '3b7e1c5a9d42'
down_revision: str | Sequence[str] | None = '016f6679189b'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES = ('clients', 'projects', 'campaigns', 'employees')


def upgrade() -> None:
    """Upgrade schema. Existing amounts were all entered in US dollars."""
    for table in TABLES:
        op.add_column(
            table,
            sa.Column('currency', sa.String(length=3), server_default='USD', nullable=False),
        )


def downgrade() -> None:
    """Downgrade schema."""
    for table in reversed(TABLES):
        op.drop_column(table, 'currency')
