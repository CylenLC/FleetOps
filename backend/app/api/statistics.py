from dataclasses import replace
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter
from sqlalchemy import exists, func, select

from ..config import today
from ..models import Expense, Reimbursement, Vehicle
from ..security import Current, Owner, driver_for
from ..stats import Scope, dashboard, driver_totals, totals
from .expenses import expense_view, visible_to_driver
from .fleet import active_assignment
from .shared import DB, dump, fail, lookup

router = APIRouter(tags=["经营统计"])


@router.get("/stats/dashboard")
def owner_dashboard(db: DB, _user: Owner, period: Literal["today", "week", "month", "year", "custom", "all"] = "month",
                    start: date | None = None, end: date | None = None, vehicle_id: int | None = None,
                    driver_id: int | None = None, category_id: int | None = None):
    day = today()
    periods = {"today": day, "week": day - timedelta(days=day.weekday()),
               "month": day.replace(day=1), "year": day.replace(month=1, day=1)}
    if period in periods:
        start, end = periods[period], day
    elif period == "custom":
        if not start or not end or start > end or (end - start).days > 3660:
            fail(422, "invalid_range", "请选择有效日期范围，最长十年")
    else:
        start = end = None
    if vehicle_id:
        lookup(db, Vehicle, vehicle_id)
    scope = Scope(start, end, vehicle_id, driver_id, category_id)
    day_total = totals(db, replace(scope, start=day, end=day))
    month_total = totals(db, replace(scope, start=day.replace(day=1), end=day))
    return {**dashboard(db, scope), "today_income_fen": day_total["income_fen"],
            "month_income_fen": month_total["income_fen"], "month_expense_fen": month_total["expense_fen"],
            "month_balance_fen": month_total["balance_fen"]}


@router.get("/stats/driver")
def driver_dashboard(db: DB, user: Current):
    driver = driver_for(db, user)
    assignment = active_assignment(db, driver_id=driver.id)
    recent = db.scalars(select(Expense).where(visible_to_driver(db, user))
                        .order_by(Expense.occurred_on.desc(), Expense.id.desc()).limit(5)).all()
    return {**driver_totals(db, driver.id), "vehicle": dump(db.get(Vehicle, assignment.vehicle_id)) if assignment else None,
            "recent": [expense_view(db, row) for row in recent]}


@router.get("/stats/reimbursements")
def pending_by_driver(db: DB, _user: Owner):
    paid = exists().where(Reimbursement.expense_id == Expense.id, Reimbursement.reversed_on.is_(None))
    from .fleet import driver_name
    grouped = db.execute(select(Expense.driver_id, func.sum(Expense.amount_fen), func.count())
                         .where(Expense.status == "approved", Expense.payment == "driver", ~paid)
                         .group_by(Expense.driver_id).order_by(func.sum(Expense.amount_fen).desc())).all()
    return {"items": [{"driver_id": id, "driver_name": driver_name(db, id), "amount_fen": amount, "count": count}
                      for id, amount, count in grouped]}
