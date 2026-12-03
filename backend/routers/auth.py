from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from ..core.database import get_db
from ..core.models import User
from ..core.responses import ok
from ..core.schemas import LoginIn, UserCreate
from ..core.security import create_token, hash_password

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/register")
def register(payload: UserCreate, db: Session = Depends(get_db)):
    exists = db.query(User).filter(User.username == payload.username).first()
    if exists:
        raise HTTPException(status_code=400, detail="用户名已存在")

    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        email=payload.email,
        gender=payload.gender,
        age=payload.age,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        target_weight_kg=payload.target_weight_kg,
        goal_type=payload.goal_type or "lose",
        training_intensity=payload.training_intensity or "medium",
        activity_level=payload.activity_level or "light",
        target_date=payload.target_date,
        last_weight_update=datetime.utcnow() if payload.weight_kg else None,
        city=payload.city,
        health_goals=payload.health_goals or [],
    )
    db.add(user)
    db.commit()
    return ok(None, "注册成功，请登录")


@router.post("/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or user.password_hash != hash_password(payload.password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    return ok(
        {
            "token": create_token(user.id),
            "user_id": user.id,
            "username": user.username,
        },
        "登录成功",
    )
