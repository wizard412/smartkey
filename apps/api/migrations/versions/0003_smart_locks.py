"""스마트락"""
import sqlalchemy as sa
from alembic import op
revision, down_revision = "0003", "0002"
def upgrade():
    if sa.inspect(op.get_bind()).has_table("smart_locks"): return
    op.create_table("smart_locks",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("device_id", sa.String, nullable=False, unique=True),
        sa.Column("owner_id", sa.Integer, sa.ForeignKey("owners.id"), nullable=False),
        sa.Column("room_id", sa.Integer, sa.ForeignKey("rooms.id"), nullable=False, unique=True),
        sa.Column("battery", sa.Integer), sa.Column("last_seen", sa.String),
        sa.Column("online", sa.Boolean, nullable=False))
