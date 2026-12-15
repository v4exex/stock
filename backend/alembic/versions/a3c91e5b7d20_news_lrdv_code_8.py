"""news_titles.news_lrdv_code 길이 4 → 8 (81001007 같은 8자리 값이 있다)

Revision ID: a3c91e5b7d20
Revises: 7f68d4a51e74
Create Date: 2026-12-15 12:50:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a3c91e5b7d20'
down_revision: Union[str, Sequence[str], None] = '7f68d4a51e74'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
  op.alter_column('news_titles', 'news_lrdv_code', existing_type=sa.String(length=4), type_=sa.String(length=8), existing_nullable=True,
                  existing_comment='뉴스 대구분 코드 (H1 등)')


def downgrade() -> None:
  op.alter_column('news_titles', 'news_lrdv_code', existing_type=sa.String(length=8), type_=sa.String(length=4), existing_nullable=True,
                  existing_comment='뉴스 대구분 코드 (H1 등)')
