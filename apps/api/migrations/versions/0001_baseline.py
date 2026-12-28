"""기존 테이블 기준점: 없는 테이블만 생성"""
from alembic import context, op
revision, down_revision = "0001", None
def upgrade():
    context.config.attributes["metadata"].create_all(op.get_bind())
