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
    categories = sa.table("expense_categories", sa.column("code"), sa.column("name"), sa.column("active"))
    op.bulk_insert(categories, [{"code": code, "name": name, "active": True} for code, name in CATEGORIES])
    company = sa.table("settings", sa.column("id"), sa.column("name"), sa.column("phone"), sa.column("address"))
    op.bulk_insert(company, [{"id": 1, "name": "智慧车队", "phone": "", "address": ""}])


def downgrade():
    # Keep configured values and foreign-key-linked categories on downgrade.
    pass
