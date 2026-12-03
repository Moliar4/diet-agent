from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    email = Column(String(120), nullable=True)
    gender = Column(String(10), nullable=True)
    age = Column(Integer, nullable=True)
    height_cm = Column(Float, nullable=True)
    weight_kg = Column(Float, nullable=True)
    target_weight_kg = Column(Float, nullable=True)
    goal_type = Column(String(20), nullable=True)  # lose/maintain/gain_muscle/gain_weight
    training_intensity = Column(String(20), nullable=True)  # low/medium/high，仅增肌
    # 典型一周的活动水平：sedentary/light/moderate/high
    activity_level = Column(String(20), nullable=True, default="light")
    # 目标达成日期（ISO 字符串，避免 SQLite/MySQL 日期类型差异）
    target_date = Column(String(10), nullable=True)
    # 上次更新体重时间，用于“数据已过期”提示
    last_weight_update = Column(DateTime, nullable=True)
    # 所在城市（注册时选择）：用于天气 API 采集，融合进运动建议
    city = Column(String(50), nullable=True)
    health_goals = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    health_reports = relationship(
        "HealthReport", back_populates="user", cascade="all, delete-orphan"
    )
    taste_preference = relationship(
        "TastePreference", back_populates="user", uselist=False,
        cascade="all, delete-orphan",
    )
    meal_plans = relationship(
        "MealPlan", back_populates="user", cascade="all, delete-orphan"
    )
    weight_logs = relationship(
        "WeightLog", back_populates="user", cascade="all, delete-orphan"
    )

    @property
    def bmi(self):
        if not self.height_cm or not self.weight_kg:
            return None
        height_m = self.height_cm / 100
        return round(self.weight_kg / (height_m * height_m), 1)


class HealthReport(Base):
    __tablename__ = "health_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    report_name = Column(String(100), nullable=False, default="体检报告")
    fasting_glucose = Column(Float, nullable=True)
    postprandial_glucose = Column(Float, nullable=True)
    total_cholesterol = Column(Float, nullable=True)
    triglycerides = Column(Float, nullable=True)
    hdl_cholesterol = Column(Float, nullable=True)
    ldl_cholesterol = Column(Float, nullable=True)
    systolic_bp = Column(Integer, nullable=True)
    diastolic_bp = Column(Integer, nullable=True)
    uric_acid = Column(Float, nullable=True)
    creatinine = Column(Float, nullable=True)
    bun = Column(Float, nullable=True)
    alt = Column(Float, nullable=True)
    ast = Column(Float, nullable=True)
    hemoglobin = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="health_reports")


class TastePreference(Base):
    __tablename__ = "taste_preferences"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    preferred_flavors = Column(JSON, nullable=True)
    disliked_foods = Column(JSON, nullable=True)
    preferred_cuisines = Column(JSON, nullable=True)
    allergies = Column(JSON, nullable=True)
    cooking_time_limit = Column(Integer, default=60)
    difficulty_preference = Column(String(20), default="medium")
    budget_level = Column(String(20), default="medium")
    meal_count = Column(Integer, default=3)
    knee_injury = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="taste_preference")


class MealPlan(Base):
    __tablename__ = "meal_plans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False)
    health_summary = Column(JSON, nullable=True)
    nutrition_goals = Column(JSON, nullable=True)
    plan_data = Column(JSON, nullable=False)
    shopping_list = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="meal_plans")


class NutritionKnowledge(Base):
    __tablename__ = "nutrition_knowledge"

    id = Column(Integer, primary_key=True, autoincrement=True)
    category = Column(String(50), nullable=False)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    tags = Column(JSON, nullable=True)
    source = Column(String(200), nullable=True)
    embedding_id = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ExerciseLog(Base):
    __tablename__ = "exercise_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    exercise_id = Column(Integer, nullable=False)
    name = Column(String(50), nullable=False)
    duration = Column(String(50), nullable=False)
    calories_burn = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class WeightLog(Base):
    """体重历史：用于两周趋势判断，而不是只看一个当前值。"""

    __tablename__ = "weight_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    weight_kg = Column(Float, nullable=False)
    source = Column(String(20), nullable=True, default="manual")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="weight_logs")


class FoodPortion(Base):
    """具象化分量映射库。

    将常见食物的「视觉单位」（一拳头、一掌心、一捧等）与克重、卡路里对应起来，
    让 Agent 输出的食谱不再写「米饭 150g」，而是输出「一拳头大小的米饭（约150g）」。

    核心字段：
    - food_name:     食物名称（如「米饭」「鸡胸肉」）
    - visual_unit:   视觉单位描述（如「拳头」「掌心」「捧」「碗」）
    - unit_label:    完整的具象化描述（如「一拳头米饭」「一个掌心鸡胸肉」）
    - gram_weight:   该视觉单位对应的克重
    - calories:      该克重对应的大卡
    - category:      食物分类（主食/蛋白质/蔬菜/水果/其他）
    - icon:          前端展示用的图标标识
    """
    __tablename__ = "food_portions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    food_name = Column(String(50), nullable=False, index=True)
    visual_unit = Column(String(20), nullable=False)
    unit_label = Column(String(100), nullable=False)
    gram_weight = Column(Float, nullable=False)
    calories = Column(Float, nullable=False)
    protein = Column(Float, nullable=True)
    carbs = Column(Float, nullable=True)
    fat = Column(Float, nullable=True)
    category = Column(String(20), nullable=False, default="其他")
    icon = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
