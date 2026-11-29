from datetime import timedelta
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import now, today
from app.db import make_engine
from app.expense_details import validate_details
from app.main import create_app
from app.maintenance import backup, cleanup_uploads, restore
from app.models import Attachment
from app.storage import InvalidImage, LocalStorageService
from test_business import categories, change, image_upload, setup

P = "/api/v1"


def test_image_and_category_validation_units(tmp_path):
    storage = LocalStorageService(tmp_path / "uploads")
    for path in ("../password", str(tmp_path / "uploads/expenses/a.png")):
        with pytest.raises(ValueError, match="Invalid attachment path"):
            storage.resolve(path)
    with pytest.raises(InvalidImage):
        storage.save_image("expenses", BytesIO(b"invalid"))
    assert validate_details("fuel", {"liters": "120", "price_per_liter": "7.2"}) == {
        "liters": "120", "price_per_liter": "7.2"
    }
    with pytest.raises(ValueError):
        validate_details("tires", {"quantity": -2})
    with pytest.raises(ValueError):
        validate_details("maintenance", {"mileage": 1000, "next_mileage": 999})


def create_persisted_business(owner, client):
    vehicle, driver, auth, customer = setup(client, owner)
    proof = image_upload(client, auth)
    on = today().isoformat()
    expense = change(client, "POST", "/expenses", auth, {
        "vehicle_id": vehicle, "category_id": categories(client, auth)["fuel"], "amount_fen": 86400,
        "payment": "driver", "occurred_on": on, "submit": True, "attachment_ids": [proof],
    }, 201)["id"]
    change(client, "POST", f"/expenses/{expense}/decision", owner, {"action": "approve", "revision": 1})
    change(client, "POST", f"/expenses/{expense}/reimbursements", owner, {"paid_on": on, "method": "现金"}, 201)
    income = change(client, "POST", "/incomes", owner, {
        "reference": "persist", "vehicle_id": vehicle, "driver_id": driver, "customer_id": customer,
        "trip_date": on, "base_fen": 500000,
    }, 201)["id"]
    change(client, "POST", f"/incomes/{income}/receipts", owner, {
        "amount_fen": 300000, "paid_on": on, "method": "现金", "reference": "persist-receipt",
    }, 201)
    return vehicle, auth, proof, expense


def test_restart_and_backup_restore(settings, tmp_path):
    from conftest import OWNER_PASSWORD, login

    with TestClient(create_app(settings)) as client:
        owner = login(client, "owner", OWNER_PASSWORD)
        vehicle, auth, proof, expense = create_persisted_business(owner, client)
        expected = client.get(P + "/stats/dashboard", headers=owner).json()
        original_image = client.get(P + f"/attachments/{proof}", headers=auth).content
        archive = backup(settings, tmp_path / "backup.zip")
    root = restore(archive, tmp_path / "recovered")
    recovery = settings.model_copy(update={"db_path": root / "db/fleetops.db", "upload_path": root / "uploads"})

    for config in (settings, recovery):
        with TestClient(create_app(config)) as client:
            assert client.get(P + "/driver/vehicle", headers=auth).json()["vehicle"]["id"] == vehicle
            assert client.get(P + f"/attachments/{proof}", headers=auth).content == original_image
            row = client.get(P + f"/expenses/{expense}", headers=owner).json()
            assert row["status"] == "approved"
            assert row["reimbursement"]["amount_fen"] == 86400
            assert client.get(P + "/stats/dashboard", headers=owner).json() == expected
    assert expected["balance_fen"] == 413600
    with pytest.raises(ValueError, match="already exists"):
        restore(archive, root)

    tampered = tmp_path / "tampered.zip"
    with ZipFile(archive) as original, ZipFile(tampered, "w") as copy:
        for name in original.namelist():
            copy.writestr(name, original.read(name) + (b"x" if name.startswith("uploads/") else b""))
    with pytest.raises(ValueError, match="checksum mismatch"):
        restore(tampered, tmp_path / "tampered-recovery")
    assert not (tmp_path / "tampered-recovery").exists()


def test_orphan_cleanup_and_body_limit(client, owner, settings):
    _, _, auth, _ = setup(client, owner)
    proof = image_upload(client, auth)
    engine = make_engine(settings.db_path)
    with Session(engine) as db:
        entry = db.scalar(select(Attachment).where(Attachment.id == proof))
        entry.created_at = now() - timedelta(days=2)
        path = settings.upload_path / entry.path
        db.commit()
    engine.dispose()
    import os
    old = path.stat().st_mtime - 172800
    os.utime(path, (old, old))
    assert cleanup_uploads(settings) == {"staged_rows": 1, "files": 1}
    assert not path.exists()
    assert client.get(P + f"/attachments/{proof}", headers=auth).status_code == 404
    response = client.post(P + "/auth/login", content=b"x" * (256 * 1024 + 1))
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "body_too_large"


def test_running_service_restart_with_restored_snapshot(settings, tmp_path):
    import os
    import socket
    import subprocess
    import sys
    import time
    from contextlib import contextmanager

    import httpx

    from conftest import OWNER_PASSWORD, login

    @contextmanager
    def serve(config):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        env = {
            **os.environ,
            "FLEETOPS_ENVIRONMENT": "test",
            "FLEETOPS_DB_PATH": str(config.db_path),
            "FLEETOPS_UPLOAD_PATH": str(config.upload_path),
            "FLEETOPS_JWT_SECRET": config.jwt_secret.get_secret_value(),
        }
        command = [sys.executable, "-m", "uvicorn", "app.main:create_app", "--factory",
                   "--port", str(port), "--no-access-log", "--log-level", "warning"]
        with subprocess.Popen(command, env=env) as process, httpx.Client(
            base_url=f"http://127.0.0.1:{port}", timeout=1, trust_env=False,
        ) as http:
            try:
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline and process.poll() is None:
                    try:
                        if http.get(P + "/health").status_code == 200:
                            break
                    except httpx.ConnectError:
                        pass
                    time.sleep(0.05)
                else:
                    pytest.fail("Local Uvicorn subprocess failed to start")
                yield http
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=5)

    with serve(settings) as http:
        owner = login(http, "owner", OWNER_PASSWORD)
        vehicle, driver, proof, expense = create_persisted_business(owner, http)
        archive = backup(settings, tmp_path / "service.zip")
        totals = http.get(P + "/stats/dashboard", headers=owner).json()
    recovered = restore(archive, tmp_path / "restored-service")
    copy = settings.model_copy(update={"db_path": recovered / "db/fleetops.db", "upload_path": recovered / "uploads"})
    for config in (settings, copy):
        with serve(config) as http:
            assert http.get(P + "/stats/dashboard", headers=owner).json() == totals
            assert http.get(P + "/driver/vehicle", headers=driver).json()["vehicle"]["id"] == vehicle
            assert http.get(P + f"/attachments/{proof}", headers=driver).content.startswith(b"\x89PNG")
            assert http.get(P + f"/expenses/{expense}", headers=driver).json()["reimbursement_status"] == "paid"


def test_demo_isolated_idempotent_and_rejected_in_production(tmp_path):
    from sqlalchemy import func

    from app.cli import migrate
    from app.config import Settings
    from app.demo import demo_settings, seed
    from app.models import Customer, Vehicle

    demo = demo_settings(tmp_path / "demo")
    engine = make_engine(demo.db_path)
    migrate(engine)
    assert seed(demo, engine) is True
    assert seed(demo, engine) is False
    with Session(engine) as db:
        assert db.scalar(select(func.count(Vehicle.id))) == 5
        assert db.scalar(select(func.count(Customer.id))) == 5
        assert db.scalar(select(func.count(Attachment.id))) > 0
    engine.dispose()
    production = Settings(environment="production", db_path=demo.db_path,
                          upload_path=demo.upload_path, jwt_secret=demo.jwt_secret, cors_origins=[])
    with pytest.raises(RuntimeError, match="Demo database cannot run in production"):
        with TestClient(create_app(production)):
            pytest.fail("Demo server started as production")
