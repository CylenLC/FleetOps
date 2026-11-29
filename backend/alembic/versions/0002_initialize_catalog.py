"""Initialize the company settings and built-in expense catalog."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = depends_on = None

CATEGORIES = (
    ("fuel", "加油费"), ("repair", "维修费"), ("maintenance", "保养费"),
    ("tires", "轮胎费"), ("toll", "过路费"), ("parking", "停车费"),
    ("handling", "装卸费"), ("travel", "食宿费"), ("insurance", "保险费"),
    ("salary", "司机工资"), ("wash", "洗车费"), ("other", "其他费用"),
)


def upgrade():
    connection = op.get_bind()
    connection.execute(sa.text(
        "INSERT OR IGNORE INTO expense_categories (code, name, active) VALUES (:code, :name, 1)"
    ), [{"code": code, "name": name} for code, name in CATEGORIES])
    connection.execute(sa.text(
        "INSERT OR IGNORE INTO settings (id, name, phone, address) VALUES (1, :name, '', '')"
    ), {"name": "智慧车队"})


def downgrade():
    # Keep configured values and foreign-key-linked categories on downgrade.
    pass
