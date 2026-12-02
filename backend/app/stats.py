from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import case, func, literal, select

from .config import today
from .models import Category, Expense, Income, Receipt, Reimbursement, Vehicle
from .report_periods import DAY, bucket_start, next_bucket


@dataclass(frozen=True)
class Scope:
    start: date | None = None
    end: date | None = None
    vehicle_id: int | None = None
    driver_id: int | None = None
    category_id: int | None = None

    def dimensions(self, model):
        clauses = []
        if self.vehicle_id is not None:
            clauses.append(model.vehicle_id == self.vehicle_id)
        if self.driver_id is not None:
            clauses.append(model.driver_id == self.driver_id)
        if model is Expense and self.category_id is not None:
            clauses.append(model.category_id == self.category_id)
        return clauses

    def dates(self, col):
        clauses = []
        if self.start:
            clauses.append(col >= self.start)
        if self.end:
            clauses.append(col <= self.end)
        return clauses

    def income(self):
        return [*self.dimensions(Income), *self.dates(Income.trip_date)]

    def expenses(self):
        return [*self.dimensions(Expense), *self.dates(Expense.occurred_on)]


def grouped(db, conditions, amount, group):
    return dict(db.execute(select(group, func.sum(amount)).where(*conditions).group_by(group)).all())


def balance_rate(income, expense):
    if not income:
        return None
    return int((Decimal(income - expense) * 10_000 / income).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def received_by_trip(db, scope):
    return db.scalar(select(func.coalesce(func.sum(Receipt.amount_fen), 0)).join(Income).where(*scope.income()))


def pending_reimbursement(db, scope):
    paid = select(Reimbursement.id).where(
        Reimbursement.expense_id == Expense.id, Reimbursement.reversed_on.is_(None)
    ).exists()
    return db.scalar(select(func.coalesce(func.sum(Expense.amount_fen), 0)).where(
        *scope.expenses(), Expense.status == "approved", Expense.payment == "driver", ~paid
    ))


def operating_totals(db, scope):
    income = db.scalar(select(func.coalesce(func.sum(Income.base_fen + Income.extra_fen), 0)).where(*scope.income()))
    expense = db.scalar(select(func.coalesce(func.sum(Expense.amount_fen), 0)).where(
        *scope.expenses(), Expense.status == "approved"
    ))
    return {"income_fen": income, "expense_fen": expense, "balance_fen": income - expense,
            "balance_rate_bps": balance_rate(income, expense)}


def totals(db, scope):
    operating = operating_totals(db, scope)
    pending_count = db.scalar(select(func.count()).select_from(Expense).where(*scope.expenses(), Expense.status == "pending"))
    received_flow = db.scalar(select(func.coalesce(func.sum(Receipt.amount_fen), 0)).join(Income)
                              .where(*scope.dimensions(Income), *scope.dates(Receipt.paid_on)))
    paid_out = db.scalar(select(func.coalesce(func.sum(Reimbursement.amount_fen), 0)).join(Expense)
                         .where(*scope.dimensions(Expense), *scope.dates(Reimbursement.paid_on)))
    reversed_out = db.scalar(select(func.coalesce(func.sum(Reimbursement.amount_fen), 0)).join(Expense)
                             .where(*scope.dimensions(Expense), Reimbursement.reversed_on.is_not(None),
                                    *scope.dates(Reimbursement.reversed_on)))
    return {**operating, "outstanding_fen": operating["income_fen"] - received_by_trip(db, scope),
            "received_fen": received_flow, "pending_reimbursement_fen": pending_reimbursement(db, scope),
            "reimbursed_fen": paid_out - reversed_out, "pending_expenses": pending_count}


def trend_for(db, scope, approved):
    length = (scope.end - scope.start).days + 1 if scope.start and scope.end else None
    grain = "day" if length and length <= 45 else "week" if length and length <= 112 else "month"

    def key(column):
        if grain == "week":
            return func.date(column, "-6 days", "weekday 1")
        return func.strftime("%Y-%m-%d" if grain == "day" else "%Y-%m-01", column)

    incoming = grouped(db, scope.income(), Income.base_fen + Income.extra_fen, key(Income.trip_date))
    outgoing = grouped(db, approved, Expense.amount_fen, key(Expense.occurred_on))
    keys = set(incoming) | set(outgoing)
    if not keys:
        return grain, []
    start = scope.start or date.fromisoformat(min(keys))
    end = scope.end or next_bucket(date.fromisoformat(max(keys)), grain) - DAY
    cursor = bucket_start(start, grain)
    trend = []
    while cursor <= end:
        following = next_bucket(cursor, grain)
        bucket = cursor.isoformat()
        income, expense = incoming.get(bucket, 0), outgoing.get(bucket, 0)
        trend.append({
            "date": bucket[:7] if grain == "month" else bucket,
            "start": max(start, cursor), "end": min(end, following - DAY),
            "income_fen": income, "expense_fen": expense, "balance_fen": income - expense,
        })
        cursor = following
    return grain, trend


def dashboard(db, scope, previous=None, *, overview=False):
    summary = totals(db, scope)
    approved = [*scope.expenses(), Expense.status == "approved"]
    grain, trend = trend_for(db, scope, approved)
    comparison = None
    if previous:
        previous_start, previous_end = previous
        comparison = {"start": previous_start, "end": previous_end, **operating_totals(
            db, replace(scope, start=previous_start, end=previous_end)
        )}
    result = {**summary, "start": scope.start, "end": scope.end, "trend": trend,
              "grain": grain, "comparison": comparison}
    if overview:
        all_time = Scope()
        income = db.scalar(select(func.coalesce(func.sum(Income.base_fen + Income.extra_fen), 0)))
        return {**result, "backlog": {"outstanding_fen": income - received_by_trip(db, all_time),
                                     "pending_reimbursement_fen": pending_reimbursement(db, all_time)}}

    income_vehicle = grouped(db, scope.income(), Income.base_fen + Income.extra_fen, Income.vehicle_id)
    expense_vehicle = grouped(db, approved, Expense.amount_fen, Expense.vehicle_id)
    receipts = dict(db.execute(select(Income.vehicle_id, func.sum(Receipt.amount_fen)).select_from(Receipt)
                               .join(Income).where(*scope.income()).group_by(Income.vehicle_id)).all())
    vehicles_stmt = select(Vehicle)
    if scope.vehicle_id is not None:
        vehicles_stmt = vehicles_stmt.where(Vehicle.id == scope.vehicle_id)
    if scope.driver_id is not None or scope.category_id is not None:
        vehicles_stmt = vehicles_stmt.where(Vehicle.id.in_(set(income_vehicle) | set(expense_vehicle)))
    vehicles = db.scalars(vehicles_stmt).all()
    rankings = []
    for row in vehicles:
        income = income_vehicle.get(row.id, 0)
        expense = expense_vehicle.get(row.id, 0)
        rankings.append({
            "vehicle_id": row.id, "plate": row.plate, "brand": row.brand, "model": row.model, "status": row.status,
            "income_fen": income, "expense_fen": expense, "balance_fen": income - expense,
            "balance_rate_bps": balance_rate(income, expense), "outstanding_fen": income - receipts.get(row.id, 0),
            "has_activity": row.id in income_vehicle or row.id in expense_vehicle,
        })
    rankings.sort(key=lambda v: (-v["balance_fen"], v["plate"]))
    categories = db.execute(select(Category.id, Category.name, Category.code, func.sum(Expense.amount_fen))
                            .join(Expense).where(*approved).group_by(Category.id, Category.name, Category.code)
                            .order_by(func.sum(Expense.amount_fen).desc(), Category.id)).all()
    return {**result, "rankings": rankings, "vehicle_count": len(vehicles),
            "running_vehicle_count": sum(v.status == "active" for v in vehicles),
            "categories": [{"id": id, "name": name, "code": code, "amount_fen": value,
                            "share_bps": int((Decimal(value) * 10_000 / summary["expense_fen"]).quantize(
                                Decimal(1), rounding=ROUND_HALF_UP))}
                           for id, name, code, value in categories]}


def driver_totals(db, driver_id):
    day = today()
    active_amount = case((Expense.status.in_(["pending", "approved"]), Expense.amount_fen), else_=literal(0))
    submitted = db.scalar(select(func.coalesce(func.sum(active_amount), 0)).where(
        Expense.driver_id == driver_id, Expense.occurred_on >= day.replace(day=1), Expense.occurred_on <= day
    ))
    advances, waiting = db.execute(select(
        func.coalesce(func.sum(active_amount), 0),
        func.coalesce(func.sum(case((Expense.status == "pending", Expense.amount_fen), else_=0)), 0),
    ).where(Expense.driver_id == driver_id, Expense.payment == "driver")).one()
    scope = Scope(driver_id=driver_id)
    total = totals(db, scope)
    return {"month_submitted_fen": submitted, "advance_fen": advances,
            "pending_approval_fen": waiting, "pending_expenses": total["pending_expenses"],
            "pending_reimbursement_fen": total["pending_reimbursement_fen"], "reimbursed_fen": total["reimbursed_fen"]}
