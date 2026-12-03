from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

from .core import models  # noqa: F401  确保建表时注册所有模型
from .core.config import settings
from .core.database import Base, SessionLocal, engine
from .core.models import (
    FoodPortion,
    HealthReport,
    MealPlan,
    NutritionKnowledge,
    TastePreference,
    User,
)
from .core.plan_generator import generate_plan
from .core.responses import fail, ok
from .core.security import hash_password
from .knowledge_base.init_data import KNOWLEDGE_DOCS
from .knowledge_base.portion_data import FOOD_PORTIONS
from .routers import agent, auth, chat, health, meal_plan, portions, preferences, users, weather


def _seed_knowledge(db: Session) -> None:
    """按标题幂等写入知识库，并在内容变化时同步更新。

    - 新条目：存量库启动即补齐（分量/营养表/运动/菜系/疾病宜忌）
    - 老条目：标题不变但正文被修正过（比如量词从「一拳头米饭」改成「一小碗米饭」），
      按内容比对后覆盖，避免库里留着旧文案
    """
    existing = {row.title: row for row in db.query(NutritionKnowledge).all()}
    changed = 0
    for doc in KNOWLEDGE_DOCS:
        row = existing.get(doc["title"])
        if row is None:
            db.add(
                NutritionKnowledge(
                    category=doc["category"],
                    title=doc["title"],
                    content=doc["content"],
                    tags=doc["tags"],
                    source="内置营养知识库",
                )
            )
            changed += 1
            continue
        if (
            row.category != doc["category"]
            or row.content != doc["content"]
            or list(row.tags or []) != list(doc["tags"])
        ):
            row.category = doc["category"]
            row.content = doc["content"]
            row.tags = doc["tags"]
            changed += 1
    if changed:
        db.commit()


def _seed_food_portions(db: Session) -> None:
    """初始化/更新具象化分量映射库。

    按食物名幂等 upsert：老库已有 30 条时，改过的数值（如燕麦片、豆腐）和新增的
    食物（鸡腿、鲈鱼等）也能补进去，不需要手工删表重灌。
    """
    existing = {item.food_name: item for item in db.query(FoodPortion).all()}
    changed = 0
    for item in FOOD_PORTIONS:
        record = existing.get(item["food_name"])
        if record is None:
            db.add(
                FoodPortion(
                    food_name=item["food_name"],
                    visual_unit=item["visual_unit"],
                    unit_label=item["unit_label"],
                    gram_weight=item["gram_weight"],
                    calories=item["calories"],
                    protein=item.get("protein"),
                    carbs=item.get("carbs"),
                    fat=item.get("fat"),
                    category=item["category"],
                    icon=item.get("icon"),
                )
            )
            changed += 1
            continue
        # 已有则同步字段，保证代码里的数据是唯一真值
        record.visual_unit = item["visual_unit"]
        record.unit_label = item["unit_label"]
        record.gram_weight = item["gram_weight"]
        record.calories = item["calories"]
        record.protein = item.get("protein")
        record.carbs = item.get("carbs")
        record.fat = item.get("fat")
        record.category = item["category"]
        record.icon = item.get("icon")
        changed += 1
    if changed:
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
    _seed_food_portions(db)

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
        target_weight_kg=58,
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
    db.add_all([report, pref])
    db.commit()
    db.refresh(report)
    db.refresh(pref)

    _save_plan(db, user, report, pref, "AI 智能周食谱")
    _save_plan(db, user, report, pref, "轻盈控糖周计划（示例）")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _migrate_sqlite_schema()
    db = SessionLocal()
    try:
        _seed_demo(db)
    finally:
        db.close()
    yield


def _migrate_sqlite_schema() -> None:
    """SQLite 没有自动加列：老库启动时补齐新增字段，不删数据。"""
    if not settings.DATABASE_URL.startswith("sqlite"):
        return
    columns = {
        "goal_type": "VARCHAR(20)",
        "training_intensity": "VARCHAR(20)",
        "activity_level": "VARCHAR(20) DEFAULT 'light'",
        "target_date": "VARCHAR(10)",
        "last_weight_update": "DATETIME",
    }
    with engine.begin() as conn:
        existing = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(users)")}
        for name, ddl in columns.items():
            if name not in existing:
                conn.exec_driver_sql(f"ALTER TABLE users ADD COLUMN {name} {ddl}")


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
    portions.router,
    agent.router,
    chat.router,
    weather.router,
):
    app.include_router(router)


@app.get("/api/ping")
def ping():
    return ok({"status": "ok"})


# ============================================================
# 前端页面托管（必须放在所有 API 路由注册之后）
# ============================================================
FRONTEND_DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"

# 归后端处理的前缀：这些路径找不到时保持 404，不回退成页面
BACKEND_PATH_PREFIXES = ("api/", "docs", "redoc", "openapi.json", "assets/")


def _should_serve_frontend() -> bool:
    """SERVE_FRONTEND：auto（默认）/ true / false。

    auto：存在 frontend/dist（执行过 npm run build）就托管前端页面；
          否则保持原来的行为，根路径返回 JSON。
    """
    mode = settings.SERVE_FRONTEND.strip().lower()
    if mode == "true":
        return True
    if mode == "false":
        return False
    return FRONTEND_DIST.is_dir()


if _should_serve_frontend():
    if not FRONTEND_DIST.is_dir():
        raise RuntimeError(
            f"SERVE_FRONTEND=true 但目录不存在：{FRONTEND_DIST}。"
            "请先在 frontend 目录执行 npm run build。"
        )

    dist_root = FRONTEND_DIST.resolve()
    index_html = dist_root / "index.html"

    def _find_static_file(relative: str) -> Optional[Path]:
        """只在 dist 目录内查找真实文件，拒绝目录穿越；找不到返回 None。"""
        candidate = (FRONTEND_DIST / relative).resolve()
        if candidate != dist_root and dist_root not in candidate.parents:
            return None
        return candidate if candidate.is_file() else None

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str, response: Response):
        # 先找真实文件：dist 里的 JS / CSS / 图片原样返回
        file = _find_static_file(full_path)
        if file:
            # 带 hash 的资源内容永不变，可长缓存；index.html 等入口必须每次回源校验，
            # 否则浏览器会用缓存的旧 index.html 去加载旧 bundle，新版本部署不生效
            if full_path.startswith("assets/"):
                response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
            else:
                response.headers["Cache-Control"] = "no-cache"
            return FileResponse(file, headers=dict(response.headers))
        # 找不到真实文件：接口、文档、带哈希名的静态资源保持 404，
        # 不能回退成 HTML（否则浏览器会把页面当成 JS 去解析）
        if full_path.startswith(BACKEND_PATH_PREFIXES):
            raise HTTPException(status_code=404, detail="请求的资源不存在")
        # 前端用的是 history 路由：/dashboard、/meal-plans/1 这类子路径
        # 没有对应的磁盘文件，统一回退到 index.html，由前端路由接管
        return FileResponse(index_html, headers={"Cache-Control": "no-cache"})

else:
    # 没有打包过前端（或显式关闭）时，保持根路径返回 JSON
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
