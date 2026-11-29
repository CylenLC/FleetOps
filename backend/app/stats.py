from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import case, func, literal, select

from .config import today
from .models import Category, Expense, Income, Receipt, Reimbursement, Vehicle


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


def totals(db, scope):
    income_amount = Income.base_fen + Income.extra_fen
    income_fen = db.scalar(select(func.coalesce(func.sum(income_amount), 0)).where(*scope.income()))
    expense_row = db.execute(select(
        func.coalesce(func.sum(case((Expense.status == "approved", Expense.amount_fen), else_=0)), 0),
        func.coalesce(func.sum(case((Expense.status == "pending", 1), else_=0)), 0),
    ).where(*scope.expenses())).one()
    expense_fen, pending_count = expense_row
    received_for_trips = db.scalar(select(func.coalesce(func.sum(Receipt.amount_fen), 0))
                                  .join(Income).where(*scope.income()))
    advances = select(Expense.id, Expense.amount_fen, Expense.driver_id).where(
        *scope.expenses(), Expense.status == "approved", Expense.payment == "driver"
    ).subquery()
    pending = select(advances.c.amount_fen, advances.c.driver_id).outerjoin(
        Reimbursement, (Reimbursement.expense_id == advances.c.id) & Reimbursement.reversed_on.is_(None)
    ).where(Reimbursement.id.is_(None)).subquery()
    pending_fen = db.scalar(select(func.coalesce(func.sum(pending.c.amount_fen), 0)))
    received_flow = db.scalar(select(func.coalesce(func.sum(Receipt.amount_fen), 0)).join(Income)
                              .where(*scope.dimensions(Income), *scope.dates(Receipt.paid_on)))
    paid_out = db.scalar(select(func.coalesce(func.sum(Reimbursement.amount_fen), 0)).join(Expense)
                         .where(*scope.dimensions(Expense), *scope.dates(Reimbursement.paid_on)))
    reversed_out = db.scalar(select(func.coalesce(func.sum(Reimbursement.amount_fen), 0)).join(Expense)
                             .where(*scope.dimensions(Expense), Reimbursement.reversed_on.is_not(None),
                                    *scope.dates(Reimbursement.reversed_on)))
    return {"income_fen": income_fen, "expense_fen": expense_fen, "balance_fen": income_fen - expense_fen,
            "outstanding_fen": income_fen - received_for_trips, "received_fen": received_flow,
            "pending_reimbursement_fen": pending_fen, "reimbursed_fen": paid_out - reversed_out,
            "pending_expenses": pending_count}


def dashboard(db, scope):
    summary = totals(db, scope)
    income_amount = Income.base_fen + Income.extra_fen
    approved = [*scope.expenses(), Expense.status == "approved"]
    daily = bool(scope.start and scope.end and (scope.end - scope.start).days <= 45)
    pattern = "%Y-%m-%d" if daily else "%Y-%m"
    incoming = grouped(db, scope.income(), income_amount, func.strftime(pattern, Income.trip_date))
    outgoing = grouped(db, approved, Expense.amount_fen, func.strftime(pattern, Expense.occurred_on))
    labels = set(incoming) | set(outgoing)
    if daily:
        labels.update((scope.start + timedelta(days=i)).isoformat()
                      for i in range((scope.end - scope.start).days + 1))
    elif scope.start and scope.end:
        first, last = scope.start.year * 12 + scope.start.month - 1, scope.end.year * 12 + scope.end.month - 1
        labels.update(f"{x // 12:04d}-{x % 12 + 1:02d}" for x in range(first, last + 1))
    trend = [{"date": key, "income_fen": incoming.get(key, 0), "expense_fen": outgoing.get(key, 0)}
             for key in sorted(labels)]
    income_vehicle = grouped(db, scope.income(), income_amount, Income.vehicle_id)
    expense_vehicle = grouped(db, approved, Expense.amount_fen, Expense.vehicle_id)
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
        rankings.append({"vehicle_id": row.id, "plate": row.plate, "income_fen": income,
                         "expense_fen": expense, "balance_fen": income - expense})
    rankings.sort(key=lambda v: (-v["balance_fen"], v["plate"]))
    categories = db.execute(select(Category.id, Category.name, func.sum(Expense.amount_fen))
                            .join(Expense).where(*approved).group_by(Category.id, Category.name)
                            .order_by(func.sum(Expense.amount_fen).desc(), Category.id)).all()
    return {**summary, "start": scope.start, "end": scope.end, "trend": trend, "rankings": rankings,
            "vehicle_count": len(vehicles), "running_vehicle_count": sum(v.status == "active" for v in vehicles),
            "categories": [{"id": id, "name": name, "amount_fen": value} for id, name, value in categories]}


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
