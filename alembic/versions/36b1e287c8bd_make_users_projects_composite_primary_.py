"""make users_projects composite primary key

Revision ID: 36b1e287c8bd
Revises: df75c2c46f82
Create Date: 2026-11-26 00:23:14.412996

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '36b1e287c8bd'
down_revision: Union[str, Sequence[str], None] = 'df75c2c46f82'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "users_projects_pkey",
        "users_projects",
        type_="primary"
    )
    op.create_primary_key(
        "users_projects_pkey",
        "users_projects",
        ["user_id", "project_id"]
    )


def downgrade() -> None:
    op.drop_constraint(
        "users_projects_pkey",
        "users_projects",
        type_="primary"
    )
    op.create_primary_key(
        "users_projects_pkey",
        "users_projects",
        ["user_id"]
    )