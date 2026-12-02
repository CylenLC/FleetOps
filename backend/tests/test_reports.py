from datetime import date, timedelta

from app.config import today
from app.report_periods import report_dates
from app.stats import balance_rate
from test_business import categories, change, setup
from test_fleet import P, create_vehicle


def test_comparable_calendar_and_custom_ranges():
    assert report_dates("month", date(2026, 2, 28)) == (
        date(2026, 2, 1), date(2026, 2, 28), (date(2026, 1, 1), date(2026, 1, 28))
    )
    assert report_dates("month", date(2024, 3, 30))[2] == (date(2024, 1, 31), date(2024, 2, 29))
    assert report_dates("last_month", date(2024, 3, 5))[2] == (date(2024, 1, 1), date(2024, 1, 31))
    assert report_dates("quarter", date(2026, 4, 10))[2] == (date(2026, 1, 1), date(2026, 1, 10))
    assert report_dates("year", date(2024, 2, 29))[2] == (date(2023, 1, 1), date(2023, 3, 1))
    assert balance_rate(0, 100_000_000_000) is None
    assert balance_rate(1, 100_000_000_000) == -999_999_999_990_000
    assert report_dates("custom", date(2026, 2, 10), date(2026, 1, 30), date(2026, 2, 2))[2] == (
        date(2026, 1, 26), date(2026, 1, 29)
    )


def test_report_reconciles_rankings_trend_and_books(client, owner):
    vehicle, driver, _, customer = setup(client, owner)
    cost_only = create_vehicle(client, owner, "沪B90233")
    settled = create_vehicle(client, owner, "沪B90234")
    idle = create_vehicle(client, owner, "沪B90235")
    day = today()
    start = day - timedelta(days=54)
    ids = categories(client, owner)

    def add_income(car, amount, reference, on):
        return change(client, "POST", "/incomes", owner, {
            "reference": reference, "vehicle_id": car, "customer_id": customer,
            "trip_date": on.isoformat(), "base_fen": amount,
        }, 201)["id"]

    def add_expense(car, category, amount, on, advance=False, submit=True):
        return change(client, "POST", "/expenses", owner, {
            "vehicle_id": car, "driver_id": driver if advance else None, "category_id": ids[category],
            "occurred_on": on.isoformat(), "amount_fen": amount, "payment": "driver" if advance else "company",
            "submit": submit,
        }, 201)["id"]

    trip = add_income(vehicle, 60000, "report-partial", start)
    add_income(settled, 12000, "report-zero-balance", day)
    add_income(vehicle, 7000, "report-previous", start - timedelta(days=1))
    for amount in (10000, 20000):
        change(client, "POST", f"/incomes/{trip}/receipts", owner, {
            "amount_fen": amount, "paid_on": day.isoformat(), "reference": f"report-{amount}", "method": "现金",
        }, 201)
    expense = add_expense(vehicle, "parking", 5000, start, advance=True)
    add_expense(cost_only, "toll", 3000, day)
    add_expense(settled, "fuel", 12000, day)
    add_expense(idle, "parking", 1000, day, submit=False)
    query = {"period": "custom", "start": start.isoformat(), "end": day.isoformat()}

    def report(**params):
        response = client.get(P + "/stats/dashboard", params={**query, **params}, headers=owner)
        assert response.status_code == 200, response.text
        return response.json()

    result = report()
    assert result["grain"] == "week"
    assert result["trend"][0]["start"] == start.isoformat()
    assert result["trend"][-1]["end"] == day.isoformat()
    for key in ("income_fen", "expense_fen", "balance_fen"):
        assert sum(item[key] for item in result["trend"]) == result[key]
        assert sum(item[key] for item in result["rankings"]) == result[key]
    assert (result["income_fen"], result["expense_fen"], result["balance_fen"]) == (72000, 20000, 52000)
    assert (result["outstanding_fen"], result["pending_reimbursement_fen"], result["received_fen"]) == (42000, 5000, 30000)
    assert result["comparison"]["income_fen"] == 7000
    assert sum(item["share_bps"] for item in result["categories"]) == 10_000
    assert {item["code"] for item in result["categories"]} == {"parking", "toll", "fuel"}
    rows = {item["vehicle_id"]: item for item in result["rankings"]}
    assert rows[vehicle]["outstanding_fen"] == 30000
    assert rows[cost_only]["balance_fen"] == -3000 and rows[cost_only]["balance_rate_bps"] is None
    assert rows[settled]["has_activity"] and rows[settled]["balance_rate_bps"] == 0
    assert not rows[idle]["has_activity"]
    assert report(view="overview")["backlog"]["outstanding_fen"] == 49000

    parking = client.get(P + "/expenses", params={
        "start": query["start"], "end": query["end"], "category_id": ids["parking"], "status": "approved",
    }, headers=owner).json()
    assert sum(item["amount_fen"] for item in parking["items"]) == 5000
    change(client, "POST", f"/expenses/{expense}/reimbursements", owner, {
        "paid_on": day.isoformat(), "method": "现金",
    }, 201)
    scoped = report(vehicle_id=vehicle)
    assert (scoped["income_fen"], scoped["expense_fen"], scoped["pending_reimbursement_fen"]) == (60000, 5000, 0)
    assert scoped["reimbursed_fen"] == 5000

    empty = report(start=(start - timedelta(days=90)).isoformat(), end=(start - timedelta(days=80)).isoformat())
    assert empty["trend"] == [] and empty["categories"] == [] and empty["balance_rate_bps"] is None
    assert all(not item["has_activity"] for item in empty["rankings"])
    annual = report(start=(day - timedelta(days=160)).isoformat())
    assert annual["grain"] == "month"
    assert all(len(item["date"]) == 7 for item in annual["trend"])

