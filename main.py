from itertools import count
from threading import Lock
from typing import Annotated, Optional

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field

app = FastAPI(title="KR4 API")

# ═══════════════════════════════════════════════════════════════════════
# Задание 11.1 / 11.2 — CRUD пользователей (in-memory)
# ═══════════════════════════════════════════════════════════════════════
db: dict[int, dict] = {}
_id_seq = count(start=1)
_id_lock = Lock()


def next_user_id() -> int:
    with _id_lock:
        return next(_id_seq)


def reset_db():
    """Только для тестов — сбрасывает состояние БД."""
    global _id_seq
    db.clear()
    _id_seq = count(start=1)


class UserIn(BaseModel):
    username: str
    age: int


class UserOut(BaseModel):
    id: int
    username: str
    age: int


@app.post("/users", response_model=UserOut, status_code=201)
def create_user(user: UserIn):
    user_id = next_user_id()
    db[user_id] = user.model_dump()
    return {"id": user_id, **db[user_id]}


@app.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int):
    if user_id not in db:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user_id, **db[user_id]}


@app.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int):
    if db.pop(user_id, None) is None:
        raise HTTPException(status_code=404, detail="User not found")
    return Response(status_code=204)


# ═══════════════════════════════════════════════════════════════════════
# Задание 10.1 — Пользовательские исключения
# ═══════════════════════════════════════════════════════════════════════
class ItemNotFoundError(Exception):
    def __init__(self, item_id: int):
        self.item_id = item_id


class InvalidInputError(Exception):
    def __init__(self, message: str):
        self.message = message


class ErrorResponse(BaseModel):
    error_code: int
    message: str


@app.exception_handler(ItemNotFoundError)
async def item_not_found_handler(request: Request, exc: ItemNotFoundError):
    print(f"[ERROR] ItemNotFoundError: item_id={exc.item_id}")
    return JSONResponse(
        status_code=404,
        content={"error_code": 404, "message": f"Item with id={exc.item_id} not found"},
    )


@app.exception_handler(InvalidInputError)
async def invalid_input_handler(request: Request, exc: InvalidInputError):
    print(f"[ERROR] InvalidInputError: {exc.message}")
    return JSONResponse(
        status_code=400,
        content={"error_code": 400, "message": exc.message},
    )


items_store: dict[int, dict] = {
    1: {"id": 1, "name": "Widget",  "price": 9.99},
    2: {"id": 2, "name": "Gadget",  "price": 19.99},
}


class ItemCreate(BaseModel):
    name: str
    price: float


@app.get("/items/{item_id}", responses={404: {"model": ErrorResponse}})
async def get_item(item_id: int):
    if item_id not in items_store:
        raise ItemNotFoundError(item_id)
    return items_store[item_id]


@app.post("/items", status_code=201, responses={400: {"model": ErrorResponse}})
async def create_item(item: ItemCreate):
    if item.price <= 0:
        raise InvalidInputError("Price must be a positive number")
    new_id = max(items_store.keys(), default=0) + 1
    items_store[new_id] = {"id": new_id, "name": item.name, "price": item.price}
    return items_store[new_id]


# ═══════════════════════════════════════════════════════════════════════
# Задание 10.2 — Валидация пользователя + кастомный обработчик ошибок
# ═══════════════════════════════════════════════════════════════════════
class UserValidation(BaseModel):
    username: str
    age:      Annotated[int, Field(gt=18)]
    email:    EmailStr
    password: Annotated[str, Field(min_length=8, max_length=16)]
    phone:    Optional[str] = "Unknown"


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    print(f"[ERROR] ValidationError: {exc.errors()}")
    errors = [
        {
            "field": ".".join(str(x) for x in e["loc"][1:]) if len(e["loc"]) > 1 else "unknown",
            "message": e["msg"],
        }
        for e in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"error_code": 422, "message": "Validation failed", "details": errors},
    )


@app.post("/validate_user")
async def validate_user(user: UserValidation):
    return {"message": f"User '{user.username}' is valid!", "user": user.model_dump()}
