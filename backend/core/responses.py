from typing import Any


def ok(data: Any = None, message: str = "success") -> dict:
    return {"code": 200, "message": message, "data": data}


def fail(message: str, code: int = 400) -> dict:
    return {"code": code, "message": message, "data": None}
