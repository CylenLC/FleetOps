"""Return outstanding reviews to editable drafts without booking historical costs."""
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = depends_on = None


def upgrade():
    op.execute("UPDATE expenses SET status='draft', revision=revision+1, updated_at=CURRENT_TIMESTAMP WHERE status='pending'")


def downgrade():
    # Preserve drafts that may have been edited since the upgrade.
    pass
