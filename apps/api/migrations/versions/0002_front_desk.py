"""객실 유형, 예약 메모, 직원 이름. 이후 변경은 새 파일에 명시적으로 작성"""
import sqlalchemy as sa
from alembic import op
revision, down_revision = "0002", "0001"
def upgrade():
    have = lambda t: {c["name"] for c in sa.inspect(op.get_bind()).get_columns(t)}
    for table, col in [("rooms", sa.Column("type_id", sa.Integer)), ("users", sa.Column("name", sa.String)),
                       ("reservations", sa.Column("note", sa.String, nullable=False, server_default=""))]:
        if col.name not in have(table): op.add_column(table, col)
