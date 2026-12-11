"""colonne chronologie intitulée « Début → Fin » (DEP-06)

Revision ID: 0003
Revises: 0002
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0003"
down_revision: Union[str, Sequence[str], None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("UPDATE board_columns SET title = 'Début → Fin' WHERE type = 'timeline' AND title = 'Chronologie'")


def downgrade() -> None:
    op.execute("UPDATE board_columns SET title = 'Chronologie' WHERE type = 'timeline' AND title = 'Début → Fin'")
