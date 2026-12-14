"""add ai_model and ai_suggestion_accepted to complaints

Revision ID: 31b27e4ae2fc
Revises: f936b740fa30
Create Date: 2026-10-24 19:30:55.465667

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '31b27e4ae2fc'
down_revision: Union[str, Sequence[str], None] = 'f936b740fa30'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('complaints', sa.Column('ai_model', sa.String(length=100), nullable=True))
    op.add_column('complaints', sa.Column('ai_suggestion_accepted', sa.Boolean(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('complaints', 'ai_suggestion_accepted')
    op.drop_column('complaints', 'ai_model')

