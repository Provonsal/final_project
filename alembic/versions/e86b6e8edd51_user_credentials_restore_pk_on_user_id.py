"""user_credentials: restore PK on user_id

Revision ID: e86b6e8edd51
Revises: 20241201_0001_seed_managers
Create Date: 2026-12-01 23:28:57.013055

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e86b6e8edd51'
down_revision: Union[str, Sequence[str], None] = 'd6786f51f7c2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_primary_key(
        "user_credentials_pkey", "user_credentials", ["user_id"]
    )


def downgrade() -> None:
    op.drop_constraint(
        "user_credentials_pkey", "user_credentials", type_="primary"
    )
