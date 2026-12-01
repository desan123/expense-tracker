import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["SECRET_KEY"] = "test-secret-key-test-secret-key-1234"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c


def auth(client, email="a@example.com"):
    r = client.post("/api/v1/auth/register", json={"email": email, "password": "password123"})
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_auth_flow(client):
    auth(client)
    assert client.post("/api/v1/auth/register", json={"email": "A@example.com", "password": "password123"}).status_code == 409
    assert client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "wrongpass1"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "password123"}).status_code == 200
    assert client.get("/api/v1/expenses").status_code == 401


def test_expenses_and_summary(client):
    h = auth(client)
    cat = client.post("/api/v1/categories", json={"name": "Food"}, headers=h).json()
    for amount, day, cid in [(1000, "2026-11-01", cat["id"]), (500, "2026-11-01", None), (2500, "2026-11-15", cat["id"]), (999, "2026-12-01", None)]:
        r = client.post("/api/v1/expenses", json={"amount": amount, "expense_date": day, "category_id": cid}, headers=h)
        assert r.status_code == 201

    assert len(client.get("/api/v1/expenses?date=2026-11-01", headers=h).json()) == 2
    assert len(client.get("/api/v1/expenses?month=2026-11", headers=h).json()) == 3

    d = client.get("/api/v1/summary/daily?date=2026-11-01", headers=h).json()
    assert d == {"date": "2026-11-01", "total": 1500, "count": 2}

    client.put("/api/v1/budgets/2026-11", json={"amount": 10000}, headers=h)
    m = client.get("/api/v1/summary/monthly?month=2026-11", headers=h).json()
    assert m["total"] == 4000 and m["count"] == 3
    assert m["budget"] == 10000 and m["remaining"] == 6000
    assert {c["category"]: c["total"] for c in m["by_category"]} == {"Food": 3500, "Uncategorized": 500}
    assert [x["total"] for x in m["by_day"]] == [1500, 2500]

    # December rolls over correctly
    assert client.get("/api/v1/summary/monthly?month=2026-12", headers=h).json()["total"] == 999


def test_update_delete_and_isolation(client):
    h1, h2 = auth(client, "a@example.com"), auth(client, "b@example.com")
    e = client.post("/api/v1/expenses", json={"amount": 100, "expense_date": "2026-11-02"}, headers=h1).json()

    assert client.get(f"/api/v1/expenses/{e['id']}", headers=h2).status_code == 404
    assert client.delete(f"/api/v1/expenses/{e['id']}", headers=h2).status_code == 404

    r = client.put(f"/api/v1/expenses/{e['id']}", json={"amount": 250, "expense_date": "2026-11-03"}, headers=h1)
    assert r.status_code == 200 and r.json()["amount"] == 250
    assert client.delete(f"/api/v1/expenses/{e['id']}", headers=h1).status_code == 204
    assert client.get(f"/api/v1/expenses/{e['id']}", headers=h1).status_code == 404


def test_validation(client):
    h = auth(client)
    assert client.post("/api/v1/expenses", json={"amount": -5, "expense_date": "2026-11-02"}, headers=h).status_code == 422
    assert client.post("/api/v1/expenses", json={"amount": 5, "expense_date": "2026-11-02", "category_id": 999}, headers=h).status_code == 422
    assert client.get("/api/v1/summary/monthly?month=2026-13", headers=h).status_code == 422
