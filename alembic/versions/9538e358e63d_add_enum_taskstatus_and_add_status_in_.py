"""add Enum TaskStatus and add status in Task model

Revision ID: 9538e358e63d
Revises: c5c9c571bc9e
Create Date: 2026-10-25 20:23:25.019462

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9538e358e63d'
down_revision: Union[str, Sequence[str], None] = 'c5c9c571bc9e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    task_status = sa.Enum('TODO', 'IN_PROGRESS', 'COMPLETED', 'CANCELED', name='task_status')

    task_status.create(op.get_bind(), checkfirst=True)


    op.alter_column('tasks', 'status',
               existing_type=sa.VARCHAR(),
               type_=task_status,
               existing_nullable=False,
               postgresql_using="status::task_status")
    # ### end Alembic commands ###



def downgrade() -> None:
    op.alter_column(
        "tasks",
        "status",
        existing_type=sa.Enum(
            "TODO",
            "IN_PROGRESS",
            "COMPLETED",
            "CANCELED",
            name="task_status",
        ),
        type_=sa.VARCHAR(),
        existing_nullable=False,
        postgresql_using="status::varchar",
    )

    sa.Enum(
        "TODO",
        "IN_PROGRESS",
        "COMPLETED",
        "CANCELED",
        name="task_status",
    ).drop(op.get_bind(), checkfirst=True)