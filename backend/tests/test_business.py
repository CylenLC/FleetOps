from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import BytesIO
from uuid import uuid4

from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import today
from app.db import make_engine
from app.models import Assignment
from test_fleet import P, create_driver, create_vehicle


def change(client, verb, endpoint, headers, body, expected=200, key=None):
    result = client.request(verb, P + endpoint, headers={
        **headers, "Idempotency-Key": key or uuid4().hex,
    }, json=body)
    assert result.status_code == expected, result.text
    return result.json()


def categories(client, headers):
    return {x["code"]: x["id"] for x in client.get(P + "/categories", headers=headers).json()["items"]}


def image_upload(client, headers):
    image = BytesIO()
    Image.new("RGB", (48, 32), (21, 90, 65)).save(image, "PNG")
    response = client.post(P + "/attachments/expenses", headers=headers,
                           files={"file": ("test-proof.png", image.getvalue(), "image/png")})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def setup(client, owner):
    vehicle = create_vehicle(client, owner, "沪B90218")
    driver, auth = create_driver(client, owner, "driver-a", vehicle)
    customer = change(client, "POST", "/customers", owner, {"name": "测试货运客户"}, 201)["id"]
    return vehicle, driver, auth, customer


def test_expected_settlement_and_business_total(client, owner):
    vehicle, driver, auth, customer = setup(client, owner)
    ids = categories(client, auth)
    day = today().isoformat()

    def expense(code, amount, payment, details, files=()):
        key = uuid4().hex
        body = {"vehicle_id": vehicle, "category_id": ids[code], "amount_fen": amount,
                "payment": payment, "occurred_on": day, "details": details, "submit": True,
                "attachment_ids": list(files)}
        item = change(client, "POST", "/expenses", auth, body, 201, key)
        assert item["status"] == "pending"
        assert change(client, "POST", "/expenses", auth, body, 201, key)["replayed"]
        assert change(client, "POST", "/expenses", auth, {**body, "amount_fen": 1}, 409, key)["error"]["code"] == "idempotency_conflict"
        endpoint = f"/expenses/{item['id']}/decision"
        decision = {"action": "approve", "revision": item["revision"]}
        decision_key = uuid4().hex
        change(client, "POST", endpoint, owner, decision, key=decision_key)
        assert change(client, "POST", endpoint, owner, decision, key=decision_key)["replayed"]
        change(client, "POST", endpoint, owner, decision, 409)
        return item["id"]

    proof = image_upload(client, auth)
    fuel = expense("fuel", 86400, "driver", {"liters": "120", "price_per_liter": "7.2"}, [proof])
    data = client.get(P + f"/expenses/{fuel}", headers=auth).json()
    assert data["attachments"][0]["id"] == proof
    assert data["details"]["liters"] == "120"
    assert client.get(P + f"/attachments/{proof}", headers=owner).content.startswith(b"\x89PNG")
    assert client.get(P + "/stats/driver", headers=auth).json()["pending_reimbursement_fen"] == 86400
    assert client.get(P + "/stats/reimbursements", headers=owner).json()["items"][0]["amount_fen"] == 86400
    expense("repair", 120000, "company", {"item": "更换制动片"})
    income = change(client, "POST", "/incomes", owner, {
        "reference": "TR-5000", "vehicle_id": vehicle, "driver_id": driver, "customer_id": customer,
        "trip_date": day, "base_fen": 500000,
    }, 201)["id"]
    summary = client.get(P + f"/stats/dashboard?vehicle_id={vehicle}", headers=owner).json()
    assert (summary["income_fen"], summary["expense_fen"], summary["balance_fen"]) == (500000, 206400, 293600)
    receipt = {"amount_fen": 300000, "paid_on": day, "method": "银行", "reference": "bank-1"}
    change(client, "POST", f"/incomes/{income}/receipts", owner, receipt, 201)
    change(client, "POST", f"/incomes/{income}/receipts", owner, receipt, 409)
    data = client.get(P + f"/incomes/{income}", headers=owner).json()
    assert (data["received_fen"], data["outstanding_fen"], data["receipt_status"]) == (300000, 200000, "partial")
    change(client, "POST", f"/incomes/{income}/receipts", owner,
           {**receipt, "amount_fen": 200000, "reference": "bank-2"}, 201)
    assert client.get(P + f"/incomes/{income}", headers=owner).json()["receipt_status"] == "paid"
    payment = {"paid_on": day, "method": "银行"}
    payment_id = change(client, "POST", f"/expenses/{fuel}/reimbursements", owner, payment, 201)["id"]
    change(client, "POST", f"/expenses/{fuel}/reimbursements", owner, payment, 409)
    change(client, "POST", f"/expenses/{fuel}/revoke", owner, {"reason": "录错"}, 409)
    driver_stats = client.get(P + "/stats/driver", headers=auth).json()
    assert driver_stats["pending_reimbursement_fen"] == 0
    assert driver_stats["reimbursed_fen"] == 86400
    summary = client.get(P + "/stats/dashboard", headers=owner).json()
    assert (summary["income_fen"], summary["expense_fen"], summary["balance_fen"]) == (500000, 206400, 293600)
    assert (summary["received_fen"], summary["reimbursed_fen"], summary["outstanding_fen"]) == (500000, 86400, 0)
    change(client, "POST", f"/reimbursements/{payment_id}/reverse", owner, {"reason": "收回误付款", "reversed_on": day})
    change(client, "POST", f"/expenses/{fuel}/revoke", owner, {"reason": "录错"})
    assert client.get(P + "/stats/dashboard", headers=owner).json()["expense_fen"] == 120000
    corrected = change(client, "POST", "/expenses", owner, {
        "vehicle_id": vehicle, "driver_id": driver, "category_id": ids["fuel"], "amount_fen": 86400,
        "payment": "company", "occurred_on": day, "submit": True, "corrects_id": fuel,
    }, 201)["id"]
    assert client.get(P + f"/expenses/{corrected}", headers=auth).json()["corrects_id"] == fuel


def test_rejection_isolation_switch_and_invalid_inputs(client, owner, settings):
    vehicle, driver, auth, _ = setup(client, owner)
    other_vehicle = create_vehicle(client, owner, "沪B90219")
    other_driver, other = create_driver(client, owner, "driver-b", other_vehicle)
    day = today().isoformat()
    proof = image_upload(client, auth)
    body = {"vehicle_id": vehicle, "category_id": categories(client, auth)["parking"], "amount_fen": 4500,
            "payment": "driver", "occurred_on": day, "submit": True, "attachment_ids": [proof]}
    change(client, "POST", "/expenses", auth, {**body, "vehicle_id": other_vehicle}, 403)
    change(client, "POST", "/expenses", auth, {**body, "occurred_on": (today() - timedelta(days=1)).isoformat()}, 403)
    change(client, "POST", "/expenses", auth, {**body, "amount_fen": 1.5}, 422)
    change(client, "POST", "/expenses", auth, {**body, "details": {"mileage": 100}}, 422)
    invalid = client.post(P + "/attachments/expenses", headers=auth, files={"file": ("fake.png", b"not an image", "image/png")})
    assert invalid.status_code == 422
    item = change(client, "POST", "/expenses", auth, body, 201)
    endpoint = f"/expenses/{item['id']}"
    assert client.get(P + endpoint, headers=other).status_code == 404
    assert client.get(P + f"/attachments/{proof}", headers=other).status_code == 404
    assert client.get(P + "/stats/dashboard", headers=other).status_code == 403
    change(client, "POST", endpoint + "/decision", other, {"revision": 1, "action": "approve"}, 403)
    change(client, "POST", endpoint + "/reimbursements", other, {"method": "现金", "paid_on": day}, 403)
    change(client, "POST", endpoint + "/decision", owner, {"revision": 1, "action": "reject"}, 422)
    change(client, "POST", endpoint + "/decision", owner, {"revision": 1, "action": "reject", "note": "补充停车地点"})
    change(client, "PUT", f"/drivers/{other_driver}/assignment", owner, {"vehicle_id": None})
    change(client, "PUT", f"/drivers/{driver}/assignment", owner, {"vehicle_id": other_vehicle})
    change(client, "PUT", endpoint, auth, {**body, "revision": 2, "vehicle_id": other_vehicle}, 409)
    change(client, "PUT", endpoint, auth, {**body, "revision": 2, "note": "北门停车场"})
    change(client, "POST", endpoint + "/decision", owner, {"revision": 3, "action": "approve"})
    change(client, "POST", endpoint + "/reimbursements", owner, {"method": "现金", "paid_on": day}, 201)
    assert client.get(P + f"/reimbursements?driver_id={driver}", headers=other).json()["total"] == 0
    item = client.get(P + endpoint, headers=auth).json()
    assert item["vehicle_id"] == vehicle
    assert [record["action"] for record in item["approvals"]] == ["submit", "reject", "submit", "approve", "reimburse"]
    assert item["approvals"][1]["note"] == "补充停车地点"
    assert client.get(P + "/driver/vehicle", headers=auth).json()["vehicle"]["id"] == other_vehicle
    engine = make_engine(settings.db_path)
    with Session(engine) as db:
        rows = db.scalars(select(Assignment).where(Assignment.driver_id == driver)).all()
        assert len(rows) == 2
        assert sum(row.ended_on is None for row in rows) == 1
        assert db.connection().exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        assert db.connection().exec_driver_sql("PRAGMA journal_mode").scalar() == "wal"
    engine.dispose()


def test_concurrent_receipts_do_not_overpay(client, owner):
    vehicle, _, _, customer = setup(client, owner)
    day = today().isoformat()
    income = change(client, "POST", "/incomes", owner, {
        "reference": "concurrent-trip", "vehicle_id": vehicle, "customer_id": customer,
        "trip_date": day, "base_fen": 500000,
    }, 201)["id"]

    def collect(ref):
        return client.post(P + f"/incomes/{income}/receipts",
                           headers={**owner, "Idempotency-Key": uuid4().hex},
                           json={"paid_on": day, "amount_fen": 300000, "reference": ref, "method": "现金"})

    with ThreadPoolExecutor(2) as workers:
        responses = list(workers.map(collect, ["bank-a", "bank-b"]))
    assert sorted(response.status_code for response in responses) == [201, 409]
    row = client.get(P + f"/incomes/{income}", headers=owner).json()
    assert (row["received_fen"], len(row["receipts"])) == (300000, 1)


def test_cash_flow_period_uses_payment_dates(client, owner):
    vehicle, driver, _, customer = setup(client, owner)
    before = (today() - timedelta(days=1)).isoformat()
    day = today().isoformat()
    income = change(client, "POST", "/incomes", owner, {
        "reference": "historical-trip", "vehicle_id": vehicle, "customer_id": customer,
        "trip_date": before, "base_fen": 500000,
    }, 201)["id"]
    proof = image_upload(client, owner)
    change(client, "POST", "/expenses", owner, {
        "vehicle_id": vehicle, "driver_id": driver, "category_id": categories(client, owner)["fuel"],
        "amount_fen": 86400, "payment": "driver", "occurred_on": before, "submit": True,
        "attachment_ids": [proof],
    }, 201)
    expense = client.get(P + "/expenses", headers=owner).json()["items"][0]["id"]
    change(client, "POST", f"/incomes/{income}/receipts", owner, {
        "paid_on": day, "amount_fen": 300000, "reference": "bank-1", "method": "银行",
    }, 201)
    change(client, "POST", f"/expenses/{expense}/reimbursements", owner, {"paid_on": day, "method": "银行"}, 201)
    result = client.get(P + "/stats/dashboard?period=today", headers=owner).json()
    assert (result["income_fen"], result["expense_fen"], result["received_fen"], result["reimbursed_fen"]) == (0, 0, 300000, 86400)
    previous = client.get(P + f"/stats/dashboard?period=custom&start={before}&end={before}", headers=owner).json()
    assert (previous["income_fen"], previous["expense_fen"], previous["received_fen"], previous["reimbursed_fen"]) == (500000, 86400, 0, 0)
    assert previous["outstanding_fen"] == 200000
    assert previous["pending_reimbursement_fen"] == 0
    assert client.get(P + "/incomes?status=outstanding", headers=owner).json()["total"] == 1


def test_draft_attachments_and_submission_transition(client, owner):
    vehicle, _, auth, _ = setup(client, owner)
    first = image_upload(client, auth)
    second = image_upload(client, auth)
    body = {"vehicle_id": vehicle, "category_id": categories(client, auth)["fuel"], "amount_fen": 86400,
            "payment": "driver", "occurred_on": today().isoformat(), "attachment_ids": [first]}
    item = change(client, "POST", "/expenses", auth, body, 201)
    assert item["status"] == "draft"
    endpoint = f"/expenses/{item['id']}"
    assert client.delete(P + f"/attachments/{first}", headers=auth).status_code == 409
    assert client.get(P + "/stats/dashboard", headers=owner).json()["expense_fen"] == 0
    detail = change(client, "PUT", endpoint, auth, {**body, "revision": 1, "attachment_ids": [second]})
    assert client.get(P + endpoint, headers=auth).json()["attachments"][0]["id"] == second
    assert client.delete(P + f"/attachments/{first}", headers=auth).status_code == 200
    key = uuid4().hex
    confirmed = change(client, "POST", endpoint + "/submit", auth, {"revision": detail["revision"]}, key=key)
    assert confirmed["status"] == "pending"
    assert change(client, "POST", endpoint + "/submit", auth, {"revision": detail["revision"]}, key=key)["replayed"]
    assert client.get(P + "/stats/dashboard", headers=owner).json()["expense_fen"] == 0
