from datetime import date
from typing import Literal

from fastapi import APIRouter
from sqlalchemy import func, select

from ..config import today
from ..models import Customer, Expense, Income, Receipt, Reimbursement, Vehicle
from ..schemas import IncomeInput, PaymentInput, PaymentReversal, ReceiptInput
from ..security import Current, Owner, driver_for
from .attachments import linked_attachments, metadata, set_attachments
from .expenses import active_reimbursement, approval, expense_view
from .fleet import authorized_on, driver_name
from .shared import DB, Key, Limit, Page, Search, audit, dump, fail, lookup, operation, page

router = APIRouter(tags=["运输收入、收款与报销"])


def paid_fen(db, income_id):
    return db.scalar(select(func.coalesce(func.sum(Receipt.amount_fen), 0)).where(Receipt.income_id == income_id))


def income_view(db, row):
    total = row.base_fen + row.extra_fen
    paid = paid_fen(db, row.id)
    return {**dump(row), "total_fen": total, "received_fen": paid, "outstanding_fen": total - paid,
            "receipt_status": "paid" if paid == total else ("partial" if paid else "unpaid"),
            "plate": db.get(Vehicle, row.vehicle_id).plate,
            "customer_name": db.get(Customer, row.customer_id).name,
            "driver_name": driver_name(db, row.driver_id)}


@router.get("/incomes")
def incomes(db: DB, _user: Owner, vehicle_id: int | None = None, customer_id: int | None = None,
            driver_id: int | None = None, start: date | None = None, end: date | None = None, q: Search = "",
            status: Literal["unpaid", "partial", "paid", "outstanding"] | None = None, page_number: Page = 1, limit: Limit = 20):
    if start and end and start > end:
        fail(422, "invalid_range", "开始日期不能晚于结束日期")
    stmt = select(Income).order_by(Income.trip_date.desc(), Income.id.desc())
    for column, value in ((Income.vehicle_id, vehicle_id), (Income.customer_id, customer_id),
                          (Income.driver_id, driver_id)):
        if value is not None:
            stmt = stmt.where(column == value)
    if q:
        stmt = stmt.join(Customer).where(Customer.name.contains(q, autoescape=True) |
                                         Income.reference.contains(q, autoescape=True))
    if start:
        stmt = stmt.where(Income.trip_date >= start)
    if end:
        stmt = stmt.where(Income.trip_date <= end)
    if status:
        paid = (select(func.coalesce(func.sum(Receipt.amount_fen), 0)).where(Receipt.income_id == Income.id)
                .correlate(Income).scalar_subquery())
        total = Income.base_fen + Income.extra_fen
        conditions = {"unpaid": paid == 0, "partial": (paid > 0) & (paid < total),
                      "paid": paid == total, "outstanding": paid < total}
        stmt = stmt.where(conditions[status])
    return page(db, stmt, page_number, limit, lambda row: income_view(db, row))


@router.post("/incomes", status_code=201)
def create_income(body: IncomeInput, db: DB, user: Owner, key: Key):
    def run():
        lookup(db, Vehicle, body.vehicle_id)
        if not lookup(db, Customer, body.customer_id).active:
            fail(409, "customer_inactive", "该客户已停用")
        if body.trip_date > today():
            fail(422, "future_date", "运输日期不能晚于今天")
        if body.driver_id and not authorized_on(db, body.driver_id, body.vehicle_id, body.trip_date):
            fail(422, "driver_not_assigned", "运输当日司机未绑定该车辆")
        row = Income(**body.model_dump(exclude={"attachment_ids"}), created_by=user.id)
        db.add(row)
        db.flush()
        set_attachments(db, user, row, body.attachment_ids)
        audit(db, user, "confirm_income", row, {"total_fen": row.base_fen + row.extra_fen})
        return {"id": row.id}

    return operation(db, user, "income:create", key, body, run)


@router.get("/incomes/{id}")
def income_detail(id: int, db: DB, _user: Owner):
    row = lookup(db, Income, id)
    receipts = db.scalars(select(Receipt).where(Receipt.income_id == id)
                          .order_by(Receipt.paid_on.desc(), Receipt.id.desc())).all()
    return {**income_view(db, row), "receipts": [dump(receipt) for receipt in receipts],
            "attachments": [metadata(a) for a in linked_attachments(db, row)]}


@router.post("/incomes/{id}/receipts", status_code=201)
def receive(id: int, body: ReceiptInput, db: DB, user: Owner, key: Key):
    def run():
        income = lookup(db, Income, id)
        if body.paid_on > today():
            fail(422, "invalid_payment_date", "收款日期不能晚于今天")
        if db.scalar(select(Receipt.id).where(Receipt.income_id == id, Receipt.reference == body.reference)):
            fail(409, "duplicate_receipt", "该运输业务已有相同收款凭据编号")
        if paid_fen(db, id) + body.amount_fen > income.base_fen + income.extra_fen:
            fail(409, "over_receipt", "累计收款不能超过运输应收金额")
        row = Receipt(income_id=id, operator_id=user.id, **body.model_dump())
        db.add(row)
        db.flush()
        audit(db, user, "confirm_receipt", row, {"amount_fen": row.amount_fen, "income_id": id})
        return {"id": row.id, "income_id": id}

    return operation(db, user, f"income:{id}:receipt", key, body, run)


@router.get("/reimbursements")
def reimbursements(db: DB, user: Current, driver_id: int | None = None,
                   start: date | None = None, end: date | None = None, page_number: Page = 1, limit: Limit = 20):
    if start and end and start > end:
        fail(422, "invalid_range", "开始日期不能晚于结束日期")
    if user.role == "driver":
        driver_id = driver_for(db, user).id
    stmt = select(Reimbursement).join(Expense).order_by(Reimbursement.paid_on.desc(), Reimbursement.id.desc())
    if driver_id is not None:
        stmt = stmt.where(Expense.driver_id == driver_id)
    if start:
        stmt = stmt.where(Reimbursement.paid_on >= start)
    if end:
        stmt = stmt.where(Reimbursement.paid_on <= end)

    def serialize(row):
        expense = db.get(Expense, row.expense_id)
        detail = expense_view(db, expense)
        return {**dump(row), "plate": detail["plate"], "driver_name": detail["driver_name"],
                "category_name": detail["category_name"], "expense_reference": expense.reference}

    return page(db, stmt, page_number, limit, serialize)


@router.post("/expenses/{id}/reimbursements", status_code=201)
def reimburse(id: int, body: PaymentInput, db: DB, user: Owner, key: Key):
    def run():
        expense = lookup(db, Expense, id)
        if expense.status != "approved" or expense.payment != "driver":
            fail(409, "not_reimbursable", "仅已审核通过的司机垫付费用可报销")
        if active_reimbursement(db, id):
            fail(409, "already_reimbursed", "该费用已确认报销")
        if not expense.occurred_on <= body.paid_on <= today():
            fail(422, "invalid_payment_date", "报销日期须介于费用发生日与今天之间")
        row = Reimbursement(expense_id=id, amount_fen=expense.amount_fen, operator_id=user.id, **body.model_dump())
        db.add(row)
        db.flush()
        approval(db, user, expense, "reimburse", body.note)
        audit(db, user, "confirm_reimbursement", row, {"amount_fen": row.amount_fen, "expense_id": id})
        return {"id": row.id, "expense_id": id}

    return operation(db, user, f"expense:{id}:reimburse", key, body, run)


@router.post("/reimbursements/{id}/reverse")
def reverse_reimbursement(id: int, body: PaymentReversal, db: DB, user: Owner, key: Key):
    def run():
        row = lookup(db, Reimbursement, id)
        if row.reversed_on:
            fail(409, "already_reversed", "该报销付款已更正")
        if not row.paid_on <= body.reversed_on <= today():
            fail(422, "invalid_payment_date", "更正日期须介于原付款日期与今天之间")
        row.reversed_on = body.reversed_on
        row.reversed_by = user.id
        row.reversal_note = body.reason
        expense = lookup(db, Expense, row.expense_id)
        approval(db, user, expense, "reverse_payment", body.reason)
        audit(db, user, "reverse_reimbursement", row, {"amount_fen": row.amount_fen, "expense_id": expense.id,
                                                       "reason": body.reason})
        return {"id": row.id, "expense_id": expense.id}

    return operation(db, user, f"reimbursement:{id}:reverse", key, body, run)
