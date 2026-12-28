"""모바일키"""
import sqlalchemy as sa
from alembic import op
revision, down_revision = "0004", "0003"
def upgrade():
    if sa.inspect(op.get_bind()).has_table("mobile_keys"): return
    op.create_table("mobile_keys",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("reservation_id", sa.Integer, sa.ForeignKey("reservations.id"), nullable=False, unique=True),
        sa.Column("token_hash", sa.String, nullable=False, unique=True),
        sa.Column("revoked", sa.Boolean, nullable=False), sa.Column("fails", sa.Integer, nullable=False))
