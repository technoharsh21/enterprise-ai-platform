
"""add users and knowledge ownership

Revision ID: 0b03070b68bc
Revises: f2723a6151f9
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0b03070b68bc'
down_revision: Union[str, Sequence[str], None] = 'f2723a6151f9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create users table first.
    op.create_table(
        'users',
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index(
        op.f('ix_users_email'),
        'users',
        ['email'],
        unique=True
    )

    op.create_index(
        op.f('ix_users_id'),
        'users',
        ['id'],
        unique=False
    )

    # 2. Delete old Knowledge records.
    op.execute("DELETE FROM knowledge")

    # 3. Add mandatory ownership column.
    op.add_column(
        'knowledge',
        sa.Column('owner_id', sa.Integer(), nullable=False)
    )

    # 4. Add index and named foreign key.
    op.create_index(
        op.f('ix_knowledge_owner_id'),
        'knowledge',
        ['owner_id'],
        unique=False
    )

    op.create_foreign_key(
        'fk_knowledge_owner_id_users',
        'knowledge',
        'users',
        ['owner_id'],
        ['id'],
        ondelete='CASCADE'
    )


def downgrade() -> None:
    op.drop_constraint(
        'fk_knowledge_owner_id_users',
        'knowledge',
        type_='foreignkey'
    )

    op.drop_index(
        op.f('ix_knowledge_owner_id'),
        table_name='knowledge'
    )

    op.drop_column('knowledge', 'owner_id')

    op.drop_index(op.f('ix_users_id'), table_name='users')
    op.drop_index(op.f('ix_users_email'), table_name='users')

    op.drop_table('users')
