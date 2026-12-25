"""add user roles

Revision ID: 16bd28723be6
Revises: 8cc141dfa1e4
Create Date: 2026-12-25 15:08:50.695147

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '16bd28723be6'
down_revision: Union[str, Sequence[str], None] = '8cc141dfa1e4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():

    op.add_column(
        "users",
        sa.Column(
            "role",
            sa.String(length=20),
            server_default="employee",
            nullable=False
        )
    )

    op.create_check_constraint(
        "ck_users_role",
        "users",
        "role IN ('admin', 'employee')"
    )


def downgrade():

    op.drop_constraint(
        "ck_users_role",
        "users",
        type_="check"
    )

    op.drop_column(
        "users",
        "role"
    )
