"""initial schema

Revision ID: 525217f51fc7
Revises: 
Create Date: 2026-12-24 15:20:43.393960

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '525217f51fc7'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade():

    op.create_table(
        "chat_sessions",
        sa.Column(
            "id",
            sa.String(36),
            primary_key=True
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False
        )
    )

    op.create_table(
        "chat_messages",
        sa.Column(
            "id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True
        ),
        sa.Column(
            "session_id",
            sa.String(36),
            sa.ForeignKey(
                "chat_sessions.id",
                ondelete="CASCADE"
            ),
            nullable=False
        ),
        sa.Column(
            "question",
            sa.Text(),
            nullable=False
        ),
        sa.Column(
            "answer",
            sa.Text(),
            nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False
        )
    )

    op.create_index(
        "ix_chat_messages_session_id",
        "chat_messages",
        ["session_id"]
    )


def downgrade():

    op.drop_index(
        "ix_chat_messages_session_id",
        table_name="chat_messages"
    )

    op.drop_table("chat_messages")

    op.drop_table("chat_sessions")
