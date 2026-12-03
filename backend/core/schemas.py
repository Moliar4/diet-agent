from typing import Optional

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    password: str = Field(min_length=6, max_length=100)
    email: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=1, le=120)
    height_cm: Optional[float] = Field(default=None, ge=50, le=250)
    weight_kg: Optional[float] = Field(default=None, ge=20, le=300)
    target_weight_kg: Optional[float] = Field(default=None, ge=20, le=300)
    goal_type: Optional[str] = Field(default=None, pattern="^(lose|maintain|gain_muscle|gain_weight)$")
    training_intensity: Optional[str] = Field(default=None, pattern="^(low|medium|high)$")
    activity_level: Optional[str] = Field(default=None, pattern="^(sedentary|light|moderate|high)$")
    target_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    city: Optional[str] = Field(default=None, max_length=50, description="所在城市，用于天气融合")
    health_goals: Optional[list[str]] = None


class UserUpdate(BaseModel):
    email: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=1, le=120)
    height_cm: Optional[float] = Field(default=None, ge=50, le=250)
    weight_kg: Optional[float] = Field(default=None, ge=20, le=300)
    target_weight_kg: Optional[float] = Field(default=None, ge=20, le=300)
    goal_type: Optional[str] = Field(default=None, pattern="^(lose|maintain|gain_muscle|gain_weight)$")
    training_intensity: Optional[str] = Field(default=None, pattern="^(low|medium|high)$")
    activity_level: Optional[str] = Field(default=None, pattern="^(sedentary|light|moderate|high)$")
    target_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    city: Optional[str] = Field(default=None, max_length=50, description="所在城市，用于天气融合")
    health_goals: Optional[list[str]] = None


class LoginIn(BaseModel):
    username: str
    password: str


class TargetPreviewIn(BaseModel):
    """注册页实时试算，不写库。"""

    gender: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=1, le=120)
    height_cm: Optional[float] = Field(default=None, ge=50, le=250)
    weight_kg: Optional[float] = Field(default=None, ge=20, le=300)
    target_weight_kg: Optional[float] = Field(default=None, ge=20, le=300)
    goal_type: Optional[str] = Field(default="lose", pattern="^(lose|maintain|gain_muscle|gain_weight)$")
    training_intensity: Optional[str] = Field(default="medium", pattern="^(low|medium|high)$")
    activity_level: Optional[str] = Field(default="light", pattern="^(sedentary|light|moderate|high)$")
    target_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class HealthReportIn(BaseModel):
    report_name: str = "体检报告"
    fasting_glucose: Optional[float] = None
    postprandial_glucose: Optional[float] = None
    total_cholesterol: Optional[float] = None
    triglycerides: Optional[float] = None
    hdl_cholesterol: Optional[float] = None
    ldl_cholesterol: Optional[float] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    uric_acid: Optional[float] = None
    creatinine: Optional[float] = None
    bun: Optional[float] = None
    alt: Optional[float] = None
    ast: Optional[float] = None
    hemoglobin: Optional[float] = None
    notes: Optional[str] = None


class SimpleHealthReportIn(BaseModel):
    """兼容现有前端体征库表单。"""

    blood_glucose: Optional[float] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    uric_acid: Optional[float] = None
    cholesterol: Optional[float] = None
    goals: Optional[str] = None


class PreferencesIn(BaseModel):
    preferred_flavors: Optional[list[str]] = None
    disliked_foods: Optional[list[str]] = None
    preferred_cuisines: Optional[list[str]] = None
    allergies: Optional[list[str]] = None
    cooking_time_limit: Optional[int] = Field(default=None, ge=10, le=300)
    difficulty_preference: Optional[str] = None
    budget_level: Optional[str] = None
    meal_count: Optional[int] = Field(default=None, ge=1, le=5)
    knee_injury: Optional[bool] = None

    # 兼容现有前端的命名
    cuisines: Optional[list[str]] = None
    flavors: Optional[list[str]] = None


class MealPlanGenerateIn(BaseModel):
    plan_name: Optional[str] = None


class AgentChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    context: Optional[dict] = None


class ExerciseLogIn(BaseModel):
    exercise_id: int
    duration: str = Field(min_length=1, max_length=50)
    name: Optional[str] = Field(default=None, max_length=50)
    calories_burn: Optional[int] = Field(default=None, ge=0, le=5000)
