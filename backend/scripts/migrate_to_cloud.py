"""云端数据库迁移脚本（同学 B 执行）。

用途：
1. 测试云端 MySQL 连接是否正常
2. 在云端数据库上自动建表（等同于运行 init.sql）
3. 灌入种子数据（营养知识库 + 具象化分量映射 + demo 用户）
4. 验证业务数据可成功写入云端

前置条件：
- 同学 D 已在云服务器上通过 docker-compose 拉起 MySQL
- 已在 backend/.env 中配置 DATABASE_URL 指向云端 MySQL
- 已安装 pymysql: pip install pymysql cryptography

使用方法：
    python -m backend.scripts.migrate_to_cloud

如果连接失败，请检查：
1. 安全组是否开放 3306 端口
2. DATABASE_URL 中的账号密码是否正确
3. 云服务器防火墙是否放行
"""

import sys
from pathlib import Path

# 确保能导入 backend 包
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.core.config import settings
from backend.core.database import Base, SessionLocal, engine
from backend.core.models import (
    FoodPortion,
    HealthReport,
    IotState,
    MealPlan,
    NutritionKnowledge,
    TastePreference,
    User,
)
from backend.core.security import hash_password
from backend.knowledge_base.init_data import KNOWLEDGE_DOCS
from backend.knowledge_base.portion_data import FOOD_PORTIONS


def check_connection():
    """测试数据库连接。"""
    print(f"当前 DATABASE_URL: {settings.DATABASE_URL}")
    if settings.DATABASE_URL.startswith("sqlite"):
        print("⚠️  当前仍使用 SQLite，未切换到云端 MySQL！")
        print("   请在 backend/.env 中修改 DATABASE_URL 为云端 MySQL 地址。")
        return False

    print("正在测试数据库连接...")
    try:
        from sqlalchemy import text
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            print(f"✅ 数据库连接成功！返回值: {result.fetchone()[0]}")
            return True
    except Exception as exc:
        print(f"❌ 数据库连接失败: {exc}")
        print("\n排查建议：")
        print("  1. 检查安全组是否开放 3306 端口")
        print("  2. 检查 DATABASE_URL 中的账号密码")
        print("  3. 检查云服务器防火墙")
        return False


def create_tables():
    """在云端数据库上建表。"""
    print("\n正在创建数据表...")
    try:
        Base.metadata.create_all(bind=engine)
        # 列出所有创建的表
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"✅ 建表成功！共 {len(tables)} 张表：")
        for table in tables:
            print(f"   - {table}")
        return True
    except Exception as exc:
        print(f"❌ 建表失败: {exc}")
        return False


def seed_data():
    """灌入种子数据。"""
    print("\n正在灌入种子数据...")
    db = SessionLocal()
    try:
        # 营养知识库
        if db.query(NutritionKnowledge).count() == 0:
            for doc in KNOWLEDGE_DOCS:
                db.add(NutritionKnowledge(
                    category=doc["category"],
                    title=doc["title"],
                    content=doc["content"],
                    tags=doc["tags"],
                    source="内置营养知识库",
                ))
            db.commit()
            print(f"✅ 营养知识库：灌入 {len(KNOWLEDGE_DOCS)} 条")
        else:
            print("   营养知识库已有数据，跳过")

        # 具象化分量映射
        if db.query(FoodPortion).count() == 0:
            for item in FOOD_PORTIONS:
                db.add(FoodPortion(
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
                ))
            db.commit()
            print(f"✅ 具象化分量映射：灌入 {len(FOOD_PORTIONS)} 条")
        else:
            print("   分量映射已有数据，跳过")

        # Demo 用户
        if db.query(User).filter(User.username == "demo").count() == 0:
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
                total_cholesterol=5.6,
                triglycerides=1.9,
                systolic_bp=138,
                diastolic_bp=88,
                uric_acid=445,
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
            print("✅ Demo 用户：创建成功（demo / demo123）")
        else:
            print("   Demo 用户已存在，跳过")

    except Exception as exc:
        print(f"❌ 种子数据灌入失败: {exc}")
        db.rollback()
        return False
    finally:
        db.close()
    return True


def verify():
    """验证业务数据可成功写入和读取。"""
    print("\n正在验证数据读写...")
    db = SessionLocal()
    try:
        user_count = db.query(User).count()
        knowledge_count = db.query(NutritionKnowledge).count()
        portion_count = db.query(FoodPortion).count()
        print(f"✅ 验证成功！")
        print(f"   用户数:     {user_count}")
        print(f"   营养知识:   {knowledge_count} 条")
        print(f"   分量映射:   {portion_count} 条")
        return True
    except Exception as exc:
        print(f"❌ 验证失败: {exc}")
        return False
    finally:
        db.close()


def main():
    print("=" * 60)
    print("  AI 营养师 Agent - 云端数据库迁移工具")
    print("=" * 60)

    if not check_connection():
        sys.exit(1)

    if not create_tables():
        sys.exit(1)

    if not seed_data():
        sys.exit(1)

    if not verify():
        sys.exit(1)

    print("\n" + "=" * 60)
    print("  🎉 云端数据库迁移完成！")
    print("=" * 60)
    print("\n下一步：")
    print("  1. 同学 C 需修改 Agent 代码中的 ChromaDB 连接配置")
    print("     （在 .env 中设置 CHROMA_HOST 和 CHROMA_PORT）")
    print("  2. 重新跑一次知识库灌入脚本：python -m agent.knowledge_base.build_index")
    print("  3. 启动后端验证：uvicorn backend.main:app --reload")


if __name__ == "__main__":
    main()
