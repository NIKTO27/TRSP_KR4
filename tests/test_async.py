"""
Задание 11.2 — асинхронные unit-тесты:
pytest-asyncio + httpx.AsyncClient + ASGITransport + Faker.
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from faker import Faker

import main
from main import app

fake = Faker()


@pytest.fixture(autouse=True)
def reset_state():
    """Изоляция состояния между тестами."""
    main.reset_db()
    yield
    main.reset_db()


@pytest.fixture
def user_data():
    return {
        "username": fake.user_name(),
        "age": fake.random_int(min=1, max=90),
    }


# ── Вспомогательная функция ────────────────────────────────────────────
def make_client():
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


# ── Тесты POST /users ─────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_user_201(user_data):
    async with make_client() as ac:
        resp = await ac.post("/users", json=user_data)
    assert resp.status_code == 201
    body = resp.json()
    assert body["username"] == user_data["username"]
    assert body["age"] == user_data["age"]
    assert "id" in body


@pytest.mark.asyncio
async def test_create_user_response_structure(user_data):
    async with make_client() as ac:
        resp = await ac.post("/users", json=user_data)
    assert set(resp.json().keys()) == {"id", "username", "age"}


# ── Тесты GET /users/{id} ─────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_existing_user_200(user_data):
    async with make_client() as ac:
        user_id = (await ac.post("/users", json=user_data)).json()["id"]
        resp = await ac.get(f"/users/{user_id}")
    assert resp.status_code == 200
    assert resp.json()["username"] == user_data["username"]


@pytest.mark.asyncio
async def test_get_nonexistent_user_404():
    async with make_client() as ac:
        resp = await ac.get("/users/99999")
    assert resp.status_code == 404


# ── Тесты DELETE /users/{id} ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_delete_existing_user_204(user_data):
    async with make_client() as ac:
        user_id = (await ac.post("/users", json=user_data)).json()["id"]
        resp = await ac.delete(f"/users/{user_id}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_delete_nonexistent_user_404():
    async with make_client() as ac:
        resp = await ac.delete("/users/99999")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_twice_second_returns_404(user_data):
    """Повторное удаление того же пользователя → 404."""
    async with make_client() as ac:
        user_id = (await ac.post("/users", json=user_data)).json()["id"]
        await ac.delete(f"/users/{user_id}")
        resp = await ac.delete(f"/users/{user_id}")
    assert resp.status_code == 404


# ── Граничные случаи ──────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_after_delete_returns_404(user_data):
    async with make_client() as ac:
        user_id = (await ac.post("/users", json=user_data)).json()["id"]
        await ac.delete(f"/users/{user_id}")
        resp = await ac.get(f"/users/{user_id}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_multiple_users_have_unique_ids():
    async with make_client() as ac:
        ids = [
            (await ac.post("/users", json={"username": fake.user_name(), "age": 20})).json()["id"]
            for _ in range(5)
        ]
    assert len(set(ids)) == 5
