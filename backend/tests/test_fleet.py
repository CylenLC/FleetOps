from conftest import login

P = "/api/v1"
DRIVER_PASSWORD = "fleet-driver-testing"


def create_vehicle(client, owner, plate):
    result = client.post(P + "/vehicles", headers=owner, json={"plate": plate})
    assert result.status_code == 201, result.text
    return result.json()["id"]


def create_driver(client, owner, username, vehicle=None):
    result = client.post(P + "/drivers", headers=owner, json={
        "username": username, "password": DRIVER_PASSWORD, "name": username, "phone": "13800000000"
    })
    assert result.status_code == 201, result.text
    id = result.json()["id"]
    if vehicle:
        assigned = client.put(f"{P}/drivers/{id}/assignment", headers=owner, json={"vehicle_id": vehicle})
        assert assigned.status_code == 200, assigned.text
    return id, login(client, username, DRIVER_PASSWORD)


def test_create_switch_and_deactivate(client, owner):
    a = create_vehicle(client, owner, "沪A12345")
    b = create_vehicle(client, owner, "沪A23456")
    driver, session = create_driver(client, owner, "driver-a", a)
    other, _ = create_driver(client, owner, "driver-b", b)
    assert client.get(P + "/driver/vehicle", headers=session).json()["vehicle"]["plate"] == "沪A12345"
    assert client.put(f"{P}/drivers/{driver}/assignment", headers=owner, json={"vehicle_id": b}).status_code == 409
    assert client.put(f"{P}/drivers/{other}/assignment", headers=owner, json={}).status_code == 200
    assert client.put(f"{P}/drivers/{driver}/assignment", headers=owner, json={"vehicle_id": b}).status_code == 200
    assert client.get(P + "/driver/vehicle", headers=session).json()["vehicle"]["id"] == b
    assert client.get(f"{P}/vehicles/{a}/assignments", headers=owner).json()["items"][0]["ended_on"]
    assert client.put(f"{P}/vehicles/{b}", headers=session, json={"plate": "沪A00000"}).status_code == 403
    assert client.put(f"{P}/drivers/{driver}", headers=owner, json={
        "name": "司机 A", "phone": "13800000000", "active": False,
    }).status_code == 200
    assert client.get(P + "/driver/vehicle", headers=session).status_code == 401
    assert client.get(f"{P}/vehicles/{b}", headers=owner).json()["driver_id"] is None
