"""
Задание 11.1 — синхронные unit-тесты через pytest + TestClient.
"""
import pytest
from fastapi.testclient import TestClient

import main
from main import app, db

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_state():
    """Сбрасываем хранилище перед каждым тестом."""
    main.reset_db()
    yield
    main.reset_db()


# ── /users ────────────────────────────────────────────────────────────

def test_create_user_returns_201():
    resp = client.post("/users", json={"username": "alice", "age": 25})
    assert resp.status_code == 201
    data = resp.json()
    assert data["username"] == "alice"
    assert data["age"] == 25
    assert "id" in data


def test_get_existing_user_returns_200():
    user_id = client.post("/users", json={"username": "bob", "age": 30}).json()["id"]
    resp = client.get(f"/users/{user_id}")
    assert resp.status_code == 200
    assert resp.json()["username"] == "bob"


def test_get_nonexistent_user_returns_404():
    resp = client.get("/users/99999")
    assert resp.status_code == 404


def test_delete_existing_user_returns_204():
    user_id = client.post("/users", json={"username": "carol", "age": 22}).json()["id"]
    resp = client.delete(f"/users/{user_id}")
    assert resp.status_code == 204


def test_delete_nonexistent_user_returns_404():
    resp = client.delete("/users/99999")
    assert resp.status_code == 404


def test_delete_then_get_returns_404():
    user_id = client.post("/users", json={"username": "dave", "age": 28}).json()["id"]
    client.delete(f"/users/{user_id}")
    resp = client.get(f"/users/{user_id}")
    assert resp.status_code == 404


def test_create_multiple_users_have_unique_ids():
    id1 = client.post("/users", json={"username": "u1", "age": 20}).json()["id"]
    id2 = client.post("/users", json={"username": "u2", "age": 21}).json()["id"]
    assert id1 != id2


# ── /items (задание 10.1) ─────────────────────────────────────────────

def test_get_existing_item():
    resp = client.get("/items/1")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Widget"


def test_get_nonexistent_item_raises_custom_404():
    resp = client.get("/items/9999")
    assert resp.status_code == 404
    assert "error_code" in resp.json()


def test_create_item_with_invalid_price_raises_400():
    resp = client.post("/items", json={"name": "Bad", "price": -5.0})
    assert resp.status_code == 400
    assert resp.json()["error_code"] == 400


# ── /validate_user (задание 10.2) ─────────────────────────────────────

def test_validate_user_success():
    resp = client.post("/validate_user", json={
        "username": "john",
        "age": 25,
        "email": "john@example.com",
        "password": "securepass",
    })
    assert resp.status_code == 200


def test_validate_user_underage_returns_422():
    resp = client.post("/validate_user", json={
        "username": "kid",
        "age": 15,
        "email": "kid@example.com",
        "password": "securepass",
    })
    assert resp.status_code == 422


def test_validate_user_bad_email_returns_422():
    resp = client.post("/validate_user", json={
        "username": "john",
        "age": 25,
        "email": "not-an-email",
        "password": "securepass",
    })
    assert resp.status_code == 422


def test_validate_user_short_password_returns_422():
    resp = client.post("/validate_user", json={
        "username": "john",
        "age": 25,
        "email": "john@example.com",
        "password": "short",
    })
    assert resp.status_code == 422
