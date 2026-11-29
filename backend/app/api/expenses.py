from datetime import date
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter
from sqlalchemy import exists, select

from ..config import today
from ..expense_details import validate_details
from ..models import Approval, Category, Driver, Expense, Reimbursement, User, Vehicle
from ..schemas import Decision, ExpenseEdit, ExpenseInput, Reversal, Revision
from ..security import Current, Owner, driver_for
from .attachments import linked_attachments, metadata, set_attachments
from .fleet import active_assignment, authorized_on, driver_name
from .shared import DB, Key, Limit, Page, audit, dump, fail, lookup, operation, page

router = APIRouter(tags=["车辆费用与审批"])
ExpenseStatus = Literal["draft", "pending", "approved", "rejected", "revoked"]
ReimbursementStatus = Literal["none", "pending", "paid"]


def active_reimbursement(db, expense_id):
    return db.scalar(select(Reimbursement).where(
        Reimbursement.expense_id == expense_id, Reimbursement.reversed_on.is_(None)
    ))


def visible_to_driver(db, user):
    return (Expense.driver_id == driver_for(db, user).id) & (
        (Expense.created_by == user.id) | Expense.status.in_(["approved", "revoked"])
    )


def expense_for(db, user, id):
    row = lookup(db, Expense, id)
    if user.role != "owner" and not db.scalar(select(Expense.id).where(Expense.id == id, visible_to_driver(db, user))):
        fail(404, "not_found", "记录不存在")
    return row


def status_for(row, paid):
    if row.status != "approved" or row.payment != "driver":
        return "none"
    return "paid" if paid else "pending"


def expense_view(db, row):
    category = db.get(Category, row.category_id)
    return {**dump(row), "plate": db.get(Vehicle, row.vehicle_id).plate,
            "category_name": category.name, "category_code": category.code,
            "driver_name": driver_name(db, row.driver_id),
            "reimbursement_status": status_for(row, active_reimbursement(db, row.id))}


def approval(db, user, row, action, note=""):
    db.add(Approval(expense_id=row.id, operator_id=user.id, revision=row.revision,
                    action=action, note=note))
    audit(db, user, action, row, {"revision": row.revision, "note": note})


def authorize_expense(db, user, vehicle_id, occurred_on, previous=None):
    if occurred_on > today():
        fail(422, "future_date", "费用发生日期不能晚于今天")
    lookup(db, Vehicle, vehicle_id)
    if user.role == "driver":
        driver = driver_for(db, user)
        if not active_assignment(db, driver_id=driver.id):
            fail(409, "no_vehicle", "当前没有绑定车辆，请联系老板分配")
        if not authorized_on(db, driver.id, vehicle_id, occurred_on):
            fail(403, "vehicle_not_authorized", "该日期无权为所选车辆登记费用")
        if previous and previous.status == "rejected" and previous.vehicle_id != vehicle_id:
            fail(409, "vehicle_locked", "重新提交时须保留原费用车辆")
        return driver.id
    return None


def prepare(db, user, body, previous=None):
    driver_id = authorize_expense(db, user, body.vehicle_id, body.occurred_on, previous)
    if user.role == "driver" and body.driver_id not in {None, driver_id}:
        fail(403, "driver_not_authorized", "只能为本人登记费用")
    if user.role == "owner" and body.driver_id:
        lookup(db, Driver, body.driver_id)
        driver_id = body.driver_id
    if body.payment == "driver" and not driver_id:
        fail(422, "driver_required", "个人垫付费用须关联司机")
    category = lookup(db, Category, body.category_id)
    if not category.active and (not previous or previous.category_id != category.id or body.submit):
        fail(409, "category_inactive", "该费用分类已停用")
    try:
        details = validate_details(category.code, body.details)
    except ValueError as exc:
        fail(422, "invalid_details", str(exc))
    return {**body.model_dump(exclude={"attachment_ids", "submit", "driver_id", "details", "revision", "corrects_id"}),
            "driver_id": driver_id, "details": details}


def submitted_status(user):
    return "approved" if user.role == "owner" else "pending"


def record_submission(db, user, row):
    approval(db, user, row, "owner_confirm" if user.role == "owner" else "submit")


def check_revision(row, revision):
    if row.revision != revision:
        fail(409, "stale_revision", "该费用已更新，请刷新后重试")


def check_draft(row, user):
    if row.status not in {"draft", "rejected"}:
        fail(409, "invalid_status", "仅草稿或被驳回费用可以修改")
    if row.created_by != user.id:
        fail(403, "forbidden", "仅费用录入人可以修改或重新提交")


@router.get("/expenses")
def expenses(db: DB, user: Current, status: ExpenseStatus | None = None,
             reimbursement: ReimbursementStatus | None = None, vehicle_id: int | None = None,
             driver_id: int | None = None, category_id: int | None = None,
             category_group: Literal["other"] | None = None, start: date | None = None, end: date | None = None, page_number: Page = 1, limit: Limit = 20):
    if start and end and start > end:
        fail(422, "invalid_range", "开始日期不能晚于结束日期")
    stmt = select(Expense).order_by(Expense.occurred_on.desc(), Expense.id.desc())
    if user.role == "driver":
        stmt = stmt.where(visible_to_driver(db, user))
    for col, value in ((Expense.status, status), (Expense.vehicle_id, vehicle_id),
                       (Expense.driver_id, driver_id), (Expense.category_id, category_id)):
        if value is not None:
            stmt = stmt.where(col == value)
    if category_group == "other":
        stmt = stmt.join(Category).where(Category.code.notin_(["fuel", "repair", "maintenance"]))
    if start:
        stmt = stmt.where(Expense.occurred_on >= start)
    if end:
        stmt = stmt.where(Expense.occurred_on <= end)
    paid = exists().where(Reimbursement.expense_id == Expense.id, Reimbursement.reversed_on.is_(None))
    eligible = (Expense.status == "approved") & (Expense.payment == "driver")
    if reimbursement == "pending":
        stmt = stmt.where(eligible, ~paid)
    elif reimbursement == "paid":
        stmt = stmt.where(eligible, paid)
    elif reimbursement == "none":
        stmt = stmt.where(~eligible)
    return page(db, stmt, page_number, limit, lambda e: expense_view(db, e))


@router.get("/expenses/{id}")
def expense_detail(id: int, db: DB, user: Current):
    row = expense_for(db, user, id)
    history = db.execute(select(Approval, User.name).join(User, User.id == Approval.operator_id)
                         .where(Approval.expense_id == id).order_by(Approval.id)).all()
    paid = active_reimbursement(db, id)
    corrected_by = db.scalar(select(Expense.id).where(Expense.corrects_id == id)) if user.role == "owner" else None
    return {**expense_view(db, row), "corrected_by_id": corrected_by, "attachments": [metadata(a) for a in linked_attachments(db, row)],
            "approvals": [{**dump(entry), "operator_name": name} for entry, name in history],
            "reimbursement": dump(paid)}


@router.post("/expenses", status_code=201)
def create_expense(body: ExpenseInput, db: DB, user: Current, key: Key):
    def run():
        if body.corrects_id:
            if user.role != "owner":
                fail(403, "forbidden", "仅老板可更正撤销费用")
            prior = lookup(db, Expense, body.corrects_id)
            if prior.status != "revoked" or prior.vehicle_id != body.vehicle_id:
                fail(409, "invalid_correction", "更正须对应同一车辆的一笔撤销费用")
        row = Expense(**prepare(db, user, body), reference=f"EX-{uuid4().hex.upper()[:16]}",
                      status=submitted_status(user) if body.submit else "draft",
                      created_by=user.id, corrects_id=body.corrects_id)
        db.add(row)
        db.flush()
        set_attachments(db, user, row, body.attachment_ids)
        if body.submit:
            record_submission(db, user, row)
        else:
            audit(db, user, "create_expense_draft", row)
        return {"id": row.id, "status": row.status, "revision": row.revision}

    return operation(db, user, "expense:create", key, body, run)


@router.put("/expenses/{id}")
def edit_expense(id: int, body: ExpenseEdit, db: DB, user: Current, key: Key):
    def run():
        row = expense_for(db, user, id)
        check_draft(row, user)
        check_revision(row, body.revision)
        if body.corrects_id != row.corrects_id:
            fail(409, "invalid_correction", "不能修改原更正关系")
        for field, value in prepare(db, user, body, row).items():
            setattr(row, field, value)
        set_attachments(db, user, row, body.attachment_ids)
        row.revision += 1
        if body.submit:
            row.status = submitted_status(user)
            record_submission(db, user, row)
        else:
            audit(db, user, "edit_expense", row, {"revision": row.revision})
        return {"id": id, "status": row.status, "revision": row.revision}

    return operation(db, user, f"expense:{id}:edit", key, body, run)


@router.post("/expenses/{id}/submit")
def submit(id: int, body: Revision, db: DB, user: Current, key: Key):
    def run():
        row = expense_for(db, user, id)
        check_draft(row, user)
        check_revision(row, body.revision)
        authorize_expense(db, user, row.vehicle_id, row.occurred_on)
        if not lookup(db, Category, row.category_id).active:
            fail(409, "category_inactive", "该费用分类已停用，请更换")
        row.revision += 1
        row.status = submitted_status(user)
        record_submission(db, user, row)
        return {"id": id, "status": row.status, "revision": row.revision}

    return operation(db, user, f"expense:{id}:submit", key, body, run)


@router.post("/expenses/{id}/decision")
def decide(id: int, body: Decision, db: DB, user: Owner, key: Key):
    def run():
        row = lookup(db, Expense, id)
        check_revision(row, body.revision)
        if row.status != "pending":
            fail(409, "invalid_status", "该费用不在待审核状态")
        row.status = "approved" if body.action == "approve" else "rejected"
        row.revision += 1
        approval(db, user, row, body.action, body.note)
        return {"id": id, "status": row.status, "revision": row.revision}

    return operation(db, user, f"expense:{id}:decision", key, body, run)


@router.post("/expenses/{id}/revoke")
def revoke(id: int, body: Reversal, db: DB, user: Owner, key: Key):
    def run():
        row = lookup(db, Expense, id)
        if row.status != "approved":
            fail(409, "invalid_status", "仅已确认的费用可以撤销")
        if active_reimbursement(db, id):
            fail(409, "payment_exists", "请先完成对应报销付款更正")
        row.status = "revoked"
        row.revision += 1
        approval(db, user, row, "revoke", body.reason)
        return {"id": id, "status": row.status, "revision": row.revision}

    return operation(db, user, f"expense:{id}:revoke", key, body, run)
