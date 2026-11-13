from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from .core import models  # noqa: F401  确保建表时注册所有模型
from .core.config import settings
from .core.database import Base, SessionLocal, engine
from .core.models import (
    HealthReport,
    IotState,
    MealPlan,
    NutritionKnowledge,
    TastePreference,
    User,
)
from .core.plan_generator import generate_plan
from .core.responses import fail, ok
from .core.security import hash_password
from .knowledge_base.init_data import KNOWLEDGE_DOCS
from .routers import agent, auth, chat, health, iot, meal_plan, preferences, users


def _seed_knowledge(db: Session) -> None:
    if db.query(NutritionKnowledge).count():
        return
    for doc in KNOWLEDGE_DOCS:
        db.add(
            NutritionKnowledge(
                category=doc["category"],
                title=doc["title"],
                content=doc["content"],
                tags=doc["tags"],
                source="内置营养知识库",
            )
        )
    db.commit()


def _save_plan(db: Session, user: User, report, pref, title: str) -> None:
    data = generate_plan(user, report, pref, title)
    db.add(
        MealPlan(
            user_id=user.id,
            title=data["title"],
            health_summary=data["health_summary"],
            nutrition_goals=data["nutrition_goals"],
            plan_data={"days": data["days"]},
            shopping_list=data["shopping_list"],
        )
    )
    db.commit()


def _seed_demo(db: Session) -> None:
    _seed_knowledge(db)

    if db.query(User).filter(User.username == "demo").first():
        return

    user = User(
        username="demo",
        password_hash=hash_password("demo123"),
        email="demo@example.com",
        gender="女",
        age=29,
        height_cm=165,
        weight_kg=62,
        health_goals=["减脂", "控糖"],
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    report = HealthReport(
        user_id=user.id,
        report_name="2026 年度体检",
        fasting_glucose=6.3,
        postprandial_glucose=8.6,
        total_cholesterol=5.6,
        triglycerides=1.9,
        hdl_cholesterol=1.3,
        ldl_cholesterol=3.6,
        systolic_bp=138,
        diastolic_bp=88,
        uric_acid=445,
        creatinine=72,
        bun=5.1,
        alt=26,
        ast=24,
        hemoglobin=128,
        notes="空腹血糖、尿酸和胆固醇略高，建议清淡饮食并复查。",
    )
    pref = TastePreference(
        user_id=user.id,
        preferred_flavors=["微辣", "清淡"],
        preferred_cuisines=["川菜", "粤菜"],
        allergies=["花生"],
        disliked_foods=["香菜"],
        cooking_time_limit=45,
        difficulty_preference="easy",
        budget_level="medium",
        meal_count=3,
        knee_injury=True,
    )
    iot_state = IotState(
        user_id=user.id,
        weight=62,
        steps=8500,
        last_sync_time="2026-11-13 08:00:00",
    )
    db.add_all([report, pref, iot_state])
    db.commit()
    db.refresh(report)
    db.refresh(pref)

    _save_plan(db, user, report, pref, "AI 智能周食谱")
    _save_plan(db, user, report, pref, "轻盈控糖周计划（示例）")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        _seed_demo(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="融合体检体征与多模态偏好的智能饮食规划助手",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=fail(str(exc.detail), exc.status_code),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=fail("参数校验失败，请检查输入", 422),
    )


for router in (
    auth.router,
    users.router,
    health.router,
    health.legacy_router,
    preferences.router,
    preferences.legacy_router,
    meal_plan.router,
    meal_plan.legacy_router,
    agent.router,
    chat.router,
    iot.router,
):
    app.include_router(router)


@app.get("/")
def root():
    return ok(
        {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "demo_account": {"username": "demo", "password": "demo123"},
        }
    )


@app.get("/api/ping")
def ping():
    return ok({"status": "ok"})
