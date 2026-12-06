"""Store accepted producer nonces through the signature validity window."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "producer_nonces",
        sa.Column("key_id", sa.String(80), primary_key=True),
        sa.Column("nonce", sa.String(80), primary_key=True),
        sa.Column("expires", sa.Integer()),
    )
    op.create_index("ix_producer_nonces_expires", "producer_nonces", ["expires"])


def downgrade():
    op.drop_index("ix_producer_nonces_expires", table_name="producer_nonces")
    op.drop_table("producer_nonces")
