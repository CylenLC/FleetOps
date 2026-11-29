from datetime import date
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter
from sqlalchemy import or_, select

from ..config import now, today
from ..models import Assignment, Category, CompanySettings, Customer, Driver, User, Vehicle
from ..schemas import AssignmentInput, CategoryInput, CompanyInput, CustomerInput, DriverCreate, DriverInput, ResetPassword, VehicleInput
from ..security import Current, Owner, driver_for, hasher
from .shared import DB, Limit, Page, Search, audit, dump, fail, lookup, page

router = APIRouter(tags=["车辆与档案"])

def active_assignment(db, *, driver_id=None, vehicle_id=None):
    stmt = select(Assignment).where(Assignment.ended_on.is_(None))
    if driver_id is not None:
        stmt = stmt.where(Assignment.driver_id == driver_id)
    if vehicle_id is not None:
        stmt = stmt.where(Assignment.vehicle_id == vehicle_id)
    return db.scalar(stmt)


def authorized_on(db, driver_id: int, vehicle_id: int, day: date):
    return db.scalar(select(Assignment.id).where(
        Assignment.driver_id == driver_id, Assignment.vehicle_id == vehicle_id,
        Assignment.started_on <= day, or_(Assignment.ended_on.is_(None), Assignment.ended_on >= day),
    ).limit(1)) is not None


def driver_name(db, driver_id):
    return db.scalar(select(User.name).join(Driver, Driver.user_id == User.id).where(Driver.id == driver_id))


def vehicle_data(db, vehicle):
    current = active_assignment(db, vehicle_id=vehicle.id)
    return {**dump(vehicle), "driver_id": current.driver_id if current else None,
            "driver_name": driver_name(db, current.driver_id) if current else None}


def driver_data(db, driver):
    account = lookup(db, User, driver.user_id)
    current = active_assignment(db, driver_id=driver.id)
    return {**dump(driver), "name": account.name, "username": account.username, "active": account.active,
            "vehicle": dump(db.get(Vehicle, current.vehicle_id)) if current else None}


def close_assignment(db, user, assignment):
    if assignment:
        assignment.ended_on = today()
        assignment.ended_at = now()
        audit(db, user, "end_assignment", assignment)
        db.flush()


def persist(db, user, row, action, values=None):
    for key, value in (values or {}).items():
        setattr(row, key, value)
    db.add(row)
    db.flush()
    audit(db, user, action, row)
    db.commit()
    return row


@router.get("/vehicles")
def vehicles(db: DB, _user: Owner, q: Search = "", status: Literal["active", "repair", "inactive"] | None = None,
             page_number: Page = 1, limit: Limit = 20):
    stmt = select(Vehicle).order_by(Vehicle.plate, Vehicle.id)
    if q:
        stmt = stmt.where(Vehicle.plate.contains(q.upper(), autoescape=True))
    if status:
        stmt = stmt.where(Vehicle.status == status)
    return page(db, stmt, page_number, limit, lambda row: vehicle_data(db, row))


@router.post("/vehicles", status_code=201)
def create_vehicle(body: VehicleInput, db: DB, user: Owner):
    return vehicle_data(db, persist(db, user, Vehicle(**body.model_dump()), "create_vehicle"))


@router.get("/vehicles/{id}")
def get_vehicle(id: int, db: DB, _user: Owner):
    return vehicle_data(db, lookup(db, Vehicle, id))


@router.put("/vehicles/{id}")
def update_vehicle(id: int, body: VehicleInput, db: DB, user: Owner):
    row = lookup(db, Vehicle, id)
    if body.status == "inactive":
        close_assignment(db, user, active_assignment(db, vehicle_id=id))
    return vehicle_data(db, persist(db, user, row, "update_vehicle", body.model_dump()))


@router.get("/vehicles/{id}/assignments")
def assignments(id: int, db: DB, _user: Owner, page_number: Page = 1, limit: Limit = 20):
    lookup(db, Vehicle, id)
    stmt = select(Assignment).where(Assignment.vehicle_id == id).order_by(Assignment.id.desc())
    return page(db, stmt, page_number, limit,
                lambda row: {**dump(row), "driver_name": driver_name(db, row.driver_id)})


@router.get("/drivers")
def drivers(db: DB, _user: Owner, q: Search = "", active: bool | None = None,
            page_number: Page = 1, limit: Limit = 20):
    stmt = select(Driver).join(User, User.id == Driver.user_id).order_by(Driver.id.desc())
    if q:
        stmt = stmt.where(or_(User.name.contains(q, autoescape=True), User.username.contains(q, autoescape=True),
                              Driver.phone.contains(q, autoescape=True)))
    if active is not None:
        stmt = stmt.where(User.active == active)
    return page(db, stmt, page_number, limit, lambda row: driver_data(db, row))


@router.post("/drivers", status_code=201)
def create_driver(body: DriverCreate, db: DB, user: Owner):
    values = body.model_dump(exclude={"username", "password", "name", "active"})
    account = User(username=body.username, password_hash=hasher.hash(body.password), role="driver",
                   name=body.name, active=body.active)
    db.add(account)
    db.flush()
    return driver_data(db, persist(db, user, Driver(user_id=account.id, **values), "create_driver"))


@router.get("/drivers/{id}")
def get_driver(id: int, db: DB, _user: Owner):
    return driver_data(db, lookup(db, Driver, id))


@router.get("/drivers/{id}/assignments")
def driver_assignments(id: int, db: DB, _user: Owner, page_number: Page = 1, limit: Limit = 20):
    lookup(db, Driver, id)
    stmt = select(Assignment).where(Assignment.driver_id == id).order_by(Assignment.id.desc())
    return page(db, stmt, page_number, limit,
                lambda row: {**dump(row), "plate": db.get(Vehicle, row.vehicle_id).plate})


@router.put("/drivers/{id}")
def update_driver(id: int, body: DriverInput, db: DB, user: Owner):
    row = lookup(db, Driver, id)
    account = lookup(db, User, row.user_id)
    if account.active != body.active:
        account.token_version += 1
    account.name, account.active = body.name, body.active
    if not body.active:
        close_assignment(db, user, active_assignment(db, driver_id=id))
    return driver_data(db, persist(db, user, row, "update_driver",
                                   body.model_dump(exclude={"name", "active"})))


@router.post("/drivers/{id}/reset-password")
def reset_password(id: int, body: ResetPassword, db: DB, user: Owner):
    row = lookup(db, Driver, id)
    account = lookup(db, User, row.user_id)
    account.password_hash = hasher.hash(body.password)
    account.token_version += 1
    account.wechat_openid = None
    audit(db, user, "reset_driver_password", row)
    db.commit()
    return {"ok": True}


@router.put("/drivers/{id}/assignment")
def assign(id: int, body: AssignmentInput, db: DB, user: Owner):
    row = lookup(db, Driver, id)
    current = active_assignment(db, driver_id=id)
    if body.vehicle_id is None:
        close_assignment(db, user, current)
        db.commit()
        return driver_data(db, row)
    vehicle = lookup(db, Vehicle, body.vehicle_id)
    if not lookup(db, User, row.user_id).active or vehicle.status == "inactive":
        fail(409, "inactive_assignment", "已停用司机或停运车辆不能分配")
    occupied = active_assignment(db, vehicle_id=vehicle.id)
    if occupied and occupied.driver_id != id:
        fail(409, "vehicle_assigned", "这辆车已有司机，请先解除原分配")
    if not occupied:
        close_assignment(db, user, current)
        persist(db, user, Assignment(vehicle_id=vehicle.id, driver_id=id, started_on=today(),
                                     operator_id=user.id), "assign_vehicle")
    return driver_data(db, row)


@router.get("/driver/vehicle")
def current_vehicle(db: DB, user: Current):
    driver = driver_for(db, user)
    current = active_assignment(db, driver_id=driver.id)
    return {"vehicle": dump(db.get(Vehicle, current.vehicle_id)) if current else None}


@router.get("/driver/vehicles")
def driver_vehicles(db: DB, user: Current, day: date | None = None):
    driver = driver_for(db, user)
    day = day or today()
    stmt = (select(Vehicle).join(Assignment).where(
        Assignment.driver_id == driver.id, Assignment.started_on <= day,
        or_(Assignment.ended_on.is_(None), Assignment.ended_on >= day),
    ).distinct().order_by(Vehicle.plate))
    current = active_assignment(db, driver_id=driver.id)
    return {"items": [dump(row) for row in db.scalars(stmt).all()],
            "current_vehicle_id": current.vehicle_id if current else None}


@router.get("/customers")
def customers(db: DB, _user: Owner, q: Search = "", active: bool | None = None,
              page_number: Page = 1, limit: Limit = 20):
    stmt = select(Customer).order_by(Customer.id.desc())
    if q:
        stmt = stmt.where(Customer.name.contains(q, autoescape=True))
    if active is not None:
        stmt = stmt.where(Customer.active == active)
    return page(db, stmt, page_number, limit)


@router.post("/customers", status_code=201)
def create_customer(body: CustomerInput, db: DB, user: Owner):
    return dump(persist(db, user, Customer(**body.model_dump()), "create_customer"))


@router.get("/customers/{id}")
def customer_detail(id: int, db: DB, _user: Owner):
    return dump(lookup(db, Customer, id))


@router.put("/customers/{id}")
def update_customer(id: int, body: CustomerInput, db: DB, user: Owner):
    return dump(persist(db, user, lookup(db, Customer, id), "update_customer", body.model_dump()))


@router.get("/categories")
def categories(db: DB, user: Current, active: bool | None = None, q: Search = "", code: Search = "",
               page_number: Page = 1, limit: Limit = 50):
    stmt = select(Category).order_by(Category.id)
    if active is not None:
        stmt = stmt.where(Category.active == active)
    if q:
        stmt = stmt.where(Category.name.contains(q, autoescape=True))
    if code:
        stmt = stmt.where(Category.code == code)
    return page(db, stmt, page_number, limit)


@router.post("/categories", status_code=201)
def create_category(body: CategoryInput, db: DB, user: Owner):
    return dump(persist(db, user, Category(code=f"custom_{uuid4().hex}", **body.model_dump()), "create_category"))


@router.get("/categories/{id}")
def category_detail(id: int, db: DB, _user: Current):
    return dump(lookup(db, Category, id))


@router.put("/categories/{id}")
def update_category(id: int, body: CategoryInput, db: DB, user: Owner):
    return dump(persist(db, user, lookup(db, Category, id), "update_category", body.model_dump()))


@router.get("/settings/company")
def company(db: DB, _user: Owner):
    return dump(db.get(CompanySettings, 1))


@router.put("/settings/company")
def change_company(body: CompanyInput, db: DB, user: Owner):
    row = db.get(CompanySettings, 1) or CompanySettings(id=1)
    return dump(persist(db, user, row, "update_company", body.model_dump()))
