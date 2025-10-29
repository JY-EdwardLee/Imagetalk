"""fix: GOOGLE to google

Revision ID: d94962a7f192
Revises: 172a3d3c66c1
Create Date: 2025-10-28 11:03:16.218024

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd94962a7f192'
down_revision: Union[str, Sequence[str], None] = '172a3d3c66c1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # ENUM 타입을 대문자에서 소문자로 변경
    op.execute("""
        ALTER TABLE users 
        MODIFY COLUMN social_provider 
        ENUM('google', 'kakao', 'naver') NOT NULL
    """)


def downgrade() -> None:
    """Downgrade schema."""
    # ENUM 타입을 소문자에서 대문자로 되돌리기
    op.execute("""
        ALTER TABLE users 
        MODIFY COLUMN social_provider 
        ENUM('GOOGLE', 'KAKAO', 'NAVER') NOT NULL
    """)
