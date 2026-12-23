"""add promo_codes table and ref/promo fields to bookings

Revision ID: b7c8d9e0f1a2
Revises: a1b2c3d4e5f6
Create Date: 2026-12-22 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'b7c8d9e0f1a2'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'promo_codes',
        sa.Column('code', sa.String(length=40), nullable=False),
        sa.Column('discount_percent', sa.Numeric(precision=5, scale=2), nullable=False, server_default='0'),
        sa.Column('partner', sa.String(length=100), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_promo_codes_code'), 'promo_codes', ['code'], unique=True)
    op.create_index(op.f('ix_promo_codes_id'), 'promo_codes', ['id'], unique=False)

    op.add_column('bookings', sa.Column('ref_code', sa.String(length=64), nullable=True))
    op.add_column('bookings', sa.Column('promo_code', sa.String(length=40), nullable=True))
    op.add_column('bookings', sa.Column('discount_percent', sa.Numeric(precision=5, scale=2), nullable=True))
    op.add_column('bookings', sa.Column('discount_amount', sa.Numeric(precision=10, scale=2), nullable=True))
    op.create_index(op.f('ix_bookings_ref_code'), 'bookings', ['ref_code'], unique=False)
    op.create_index(op.f('ix_bookings_promo_code'), 'bookings', ['promo_code'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_bookings_promo_code'), table_name='bookings')
    op.drop_index(op.f('ix_bookings_ref_code'), table_name='bookings')
    op.drop_column('bookings', 'discount_amount')
    op.drop_column('bookings', 'discount_percent')
    op.drop_column('bookings', 'promo_code')
    op.drop_column('bookings', 'ref_code')
    op.drop_index(op.f('ix_promo_codes_id'), table_name='promo_codes')
    op.drop_index(op.f('ix_promo_codes_code'), table_name='promo_codes')
    op.drop_table('promo_codes')
