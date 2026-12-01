from datetime import timedelta
from io import BytesIO
from pathlib import Path
from secrets import token_urlsafe

from PIL import Image, ImageDraw
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings, today
from .db import make_engine
from .models import Approval, Assignment, Attachment, Category, CompanySettings, Customer, Driver, Expense, Income, Receipt, Reimbursement, User, Vehicle
from .security import hasher
from .storage import LocalStorageService

DEMO_OWNER = "demo-owner"
DEMO_OWNER_PASSWORD = "FleetOps-Demo-2026!"
DEMO_DRIVER_PASSWORD = "FleetOps-Driver-2026!"


def demo_settings(root: Path) -> Settings:
    return Settings(environment="development", db_path=root / "db/fleetops.db",
                    upload_path=root / "uploads", jwt_secret=token_urlsafe(44))


def proof(storage, label):
    image = Image.new("RGB", (480, 340), "#e8efe8")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((72, 25, 408, 315), radius=12, fill="white")
    draw.text((95, 47), "FLEETOPS  /  SAMPLE RECEIPT", fill="#205841")
    draw.line((95, 78, 385, 78), fill="#93a798", width=2)
    draw.text((95, 112), label, fill="#25483a")
    draw.text((95, 151), "TEST ONLY - NO PAYMENT VALUE", fill="#475e52")
    draw.line((95, 202, 385, 202), fill="#b8c9bd", width=2)
    draw.text((95, 251), "Local demonstration data", fill="#475e52")
    stream = BytesIO()
    image.save(stream, format="PNG")
    stream.seek(0)
    return storage.save_image("expenses", stream)


def seed(settings, engine):
    day = today()
    storage = LocalStorageService(settings.upload_path)
    written = []
    with Session(engine) as db:
        db.connection().exec_driver_sql("BEGIN IMMEDIATE")
        if db.scalar(select(User.id).where(User.username == DEMO_OWNER)):
            return False
        if db.scalar(select(User.id).limit(1)) or db.scalar(select(Vehicle.id).limit(1)):
            raise ValueError("Demo database already contains non-demo business data")
        owner = User(username=DEMO_OWNER, name="陈景明", role="owner", password_hash=hasher.hash(DEMO_OWNER_PASSWORD))
        db.add(owner)
        db.get(CompanySettings, 1).name = "新程物流（演示）"
        db.flush()
        category = {row.code: row.id for row in db.scalars(select(Category)).all()}
        fleet = [
            ("沪B·62816", "解放", "J6P", "牵引车", "赵海涛", "华东供应链"),
            ("苏E·91367", "东风", "天龙 KL", "厢式货车", "周志勇", "联运建材"),
            ("浙A·27395", "重汽", "豪沃 TX", "牵引车", "王建国", "嘉禾食品"),
            ("皖A·50728", "福田", "欧曼 EST", "平板货车", "刘文彬", "鼎盛汽配"),
            ("沪D·30169", "陕汽", "德龙 X5000", "厢式货车", "张晓峰", "远达冷链"),
        ]
        password = hasher.hash(DEMO_DRIVER_PASSWORD)
        try:
            for i, (plate, brand, model, kind, name, customer) in enumerate(fleet, start=1):
                account = User(username=f"demo-driver{i}", name=name, role="driver", password_hash=password)
                vehicle = Vehicle(plate=plate, brand=brand, model=model, kind=kind, capacity_kg=18000 + i * 1000,
                                  initial_km=1200, current_km=85000 + i * 2800,
                                  purchased_on=day - timedelta(days=500 + i * 24),
                                  status="repair" if i == 5 else "active")
                customer = Customer(name=customer, phone=f"1381111222{i}")
                db.add_all([account, vehicle, customer])
                db.flush()
                driver = Driver(user_id=account.id, phone=f"1391111222{i}", hired_on=day - timedelta(days=300))
                db.add(driver)
                db.flush()
                db.add(Assignment(driver_id=driver.id, vehicle_id=vehicle.id,
                                  started_on=day - timedelta(days=180), operator_id=owner.id))
                for offset in (0, 31, 63):
                    for trip in range(3 if offset == 0 else 1):
                        occurred = max(day.replace(day=1), day - timedelta(days=i * 2 + trip * 3)) if not offset else day - timedelta(days=offset + i)
                        amount = 326000 + i * 87400 + trip * 128500
                        income = Income(reference=f"DEMO-TR-{i}-{offset}-{trip}", vehicle_id=vehicle.id,
                                        driver_id=driver.id, customer_id=customer.id, trip_date=occurred,
                                        origin="上海", destination=["昆山", "杭州", "南京", "合肥", "嘉兴"][i - 1],
                                        base_fen=amount, extra_fen=32000, created_by=owner.id)
                        db.add(income)
                        db.flush()
                        paid = (0, (amount + 32000) // 2, amount + 32000)[(i + trip + offset) % 3]
                        if paid:
                            db.add(Receipt(income_id=income.id, amount_fen=paid, paid_on=occurred, method="银行转账",
                                           reference=f"DEMO-PAY-{i}-{offset}-{trip}", operator_id=owner.id))
                samples = [("fuel", 86400 + i * 13700, "driver", "approved"),
                           ("repair", 91000 + i * 29000, "company", "approved"),
                           ("toll", 18400 + i * 2500, "etc", "approved"),
                           ("parking", 5600 + i * 1000, "driver", "approved"),
                           ("maintenance", 62000 + i * 12000, "fuel_card", "rejected")]
                for j, (code, amount, payment, status) in enumerate(samples):
                    occurred = max(day.replace(day=1), day - timedelta(days=i + j * 3))
                    expense = Expense(reference=f"DEMO-EX-{i}-{j}", vehicle_id=vehicle.id, driver_id=driver.id,
                                      category_id=category[code], amount_fen=amount, occurred_on=occurred,
                                      payment=payment, created_by=account.id, status=status,
                                      revision=2 if status != "pending" else 1,
                                      details={"liters": "120", "price_per_liter": "7.2", "station": "样例服务区"} if code == "fuel" else {},
                                      note="演示记录")
                    db.add(expense)
                    db.flush()
                    db.add(Approval(expense_id=expense.id, operator_id=account.id, action="submit", revision=1))
                    if status in {"approved", "rejected"}:
                        db.add(Approval(expense_id=expense.id, operator_id=owner.id,
                                        action="approve" if status == "approved" else "reject", revision=2,
                                        note="请补充保养项目和凭证" if status == "rejected" else ""))
                    if code == "fuel" and i % 2 == 0:
                        db.add(Reimbursement(expense_id=expense.id, amount_fen=amount, paid_on=occurred,
                                             method="银行转账", operator_id=owner.id, note="演示报销"))
                    if i <= 2 and j in {0, 3, 4}:
                        aid, path, media, size = proof(storage, f"{expense.reference}  CNY {amount // 100}.{amount % 100:02}")
                        written.append(path)
                        db.add(Attachment(id=aid, owner_id=account.id, expense_id=expense.id, path=path,
                                          kind="expenses", media_type=media, size_bytes=size))
            db.commit()
        except Exception:
            for path in written:
                storage.delete(path)
            raise
    return True
