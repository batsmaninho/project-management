"""sous-éléments, jalons, charge et planning (specs 011, 012, 013)

Revision ID: 0002
Revises: 0001
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("items", sa.Column("parent_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_items_parent", "items", "items", ["parent_id"], ["id"], ondelete="CASCADE")
    op.create_index("ix_items_parent_id", "items", ["parent_id"])
    op.add_column(
        "items", sa.Column("is_milestone", sa.Boolean(), nullable=False, server_default=sa.false())
    )

    # DEP-03 : la colonne « Échéance » devient une « Chronologie » (début = fin = échéance)
    op.execute("""
        UPDATE items i
        SET "values" = jsonb_set(i."values", ARRAY[c.id::text],
            jsonb_build_object('start', i."values"->>(c.id::text), 'end', i."values"->>(c.id::text)))
        FROM board_columns c
        WHERE c.board_id = i.board_id AND c.type = 'date' AND c.title = 'Échéance'
          AND i."values" ? (c.id::text)
    """)
    op.execute("""
        UPDATE board_columns SET type = 'timeline', title = 'Chronologie', width = 200
        WHERE type = 'date' AND title = 'Échéance'
    """)

    # CHG-02, DEP-20 : colonnes de charge et de dépendances pour les projets existants
    for title, type_, settings, width in [
        ("Charge prévue", "number", '{"role": "load_planned", "unit": "j"}', 120),
        ("Charge consommée", "number", '{"role": "load_spent", "unit": "j"}', 140),
        ("Dépend de", "dependency", "{}", 180),
    ]:
        op.execute(sa.text("""
            INSERT INTO board_columns (board_id, title, type, settings, position, width)
            SELECT b.id, :title, :type, CAST(:settings AS jsonb),
                   COALESCE((SELECT MAX(position) FROM board_columns WHERE board_id = b.id), 0) + 1, :width
            FROM boards b
            WHERE NOT EXISTS (
                SELECT 1 FROM board_columns c WHERE c.board_id = b.id AND c.type = :type
                  AND (:type = 'dependency' OR c.settings->>'role' = CAST(:settings AS jsonb)->>'role'))
        """).bindparams(title=title, type=type_, settings=settings, width=width))


def downgrade() -> None:
    op.execute("DELETE FROM board_columns WHERE type = 'dependency' OR settings ? 'role'")
    op.execute("""
        UPDATE items i
        SET "values" = jsonb_set(i."values", ARRAY[c.id::text], to_jsonb(i."values"->(c.id::text)->>'end'))
        FROM board_columns c
        WHERE c.board_id = i.board_id AND c.type = 'timeline' AND i."values" ? (c.id::text)
    """)
    op.execute("UPDATE board_columns SET type = 'date', title = 'Échéance' WHERE type = 'timeline'")
    op.drop_column("items", "is_milestone")
    op.drop_index("ix_items_parent_id", table_name="items")
    op.drop_constraint("fk_items_parent", "items", type_="foreignkey")
    op.drop_column("items", "parent_id")
