import base64
import hashlib
import hmac
import time
from typing import Optional

from fastapi import Header, HTTPException, status

from .config import settings

TOKEN_TTL_SECONDS = 7 * 24 * 3600


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _sign(payload: str) -> str:
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:32]


def create_token(user_id: int) -> str:
    payload = f"{user_id}:{int(time.time())}"
    encoded = base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii")
    return f"{encoded}.{_sign(encoded)}"


def decode_token(token: str) -> Optional[int]:
    try:
        encoded, signature = token.split(".", 1)
        if not hmac.compare_digest(signature, _sign(encoded)):
            return None
        payload = base64.urlsafe_b64decode(encoded.encode("ascii")).decode("utf-8")
        user_id, issued_at = payload.split(":", 1)
        if time.time() - int(issued_at) > TOKEN_TTL_SECONDS:
            return None
        return int(user_id)
    except (ValueError, TypeError):
        return None


def get_current_user_id(authorization: Optional[str] = Header(default=None)) -> int:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="请先登录",
        )
    user_id = decode_token(authorization.removeprefix("Bearer ").strip())
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录状态已失效，请重新登录",
        )
    return user_id


def require_self(user_id: int, current_user_id: int) -> None:
    if user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权访问其他用户的数据",
        )
