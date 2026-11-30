"""具象化分量映射 API 路由。

提供：
- GET  /api/portions              查询全部分量映射（可按分类筛选）
- GET  /api/portions/units        查询视觉单位说明
- GET  /api/portions/{food_name}  查询指定食物的视觉单位映射
- POST /api/portions/calculate    根据食物名+系数计算克重和卡路里
- POST /api/portions/dish         从菜名提取食材并生成具象化描述
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.portion_engine import (
    calculate_portion,
    generate_dish_portions,
    get_all_portions,
    get_portion_by_food,
    parse_visual_coefficient,
)
from ..core.responses import ok

from ..knowledge_base.portion_data import VISUAL_UNITS

router = APIRouter(prefix="/api/portions", tags=["分量映射"])


class PortionCalculateIn(BaseModel):
    food_name: str = Field(..., description="食物名称，如「米饭」「鸡胸肉」")
    coefficient: float = Field(default=1.0, ge=0.1, le=10, description="份量系数，1.0=一标准单位，0.5=半份，2.0=两份")
    visual_text: Optional[str] = Field(default=None, description="可选：从文本中解析系数，如「半拳米饭」")


class DishPortionIn(BaseModel):
    dish_name: str = Field(..., description="菜名，如「番茄牛腩 + 杂粮饭」")


@router.get("")
def list_portions(
    category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """查询全部分量映射，可按分类筛选（主食/蛋白质/蔬菜/水果/其他）。"""
    portions = get_all_portions(db, category)
    return ok(
        [
            {
                "id": p.id,
                "food_name": p.food_name,
                "visual_unit": p.visual_unit,
                "unit_label": p.unit_label,
                "gram_weight": p.gram_weight,
                "calories": p.calories,
                "protein": p.protein,
                "carbs": p.carbs,
                "fat": p.fat,
                "category": p.category,
                "icon": p.icon,
            }
            for p in portions
        ],
        f"查询到 {len(portions)} 条分量映射",
    )


@router.get("/units")
def list_visual_units():
    """查询视觉单位说明，供前端展示引导。"""
    return ok(
        [
            {"unit": unit, "description": desc}
            for unit, desc in VISUAL_UNITS.items()
        ],
        "视觉单位说明",
    )


@router.get("/{food_name}")
def get_portion(
    food_name: str,
    db: Session = Depends(get_db),
):
    """查询指定食物的视觉单位映射。"""
    portion = get_portion_by_food(db, food_name)
    if not portion:
        raise HTTPException(status_code=404, detail=f"未找到食物「{food_name}」的分量映射")
    return ok(
        {
            "id": portion.id,
            "food_name": portion.food_name,
            "visual_unit": portion.visual_unit,
            "unit_label": portion.unit_label,
            "gram_weight": portion.gram_weight,
            "calories": portion.calories,
            "protein": portion.protein,
            "carbs": portion.carbs,
            "fat": portion.fat,
            "category": portion.category,
            "icon": portion.icon,
        },
        "查询成功",
    )


@router.post("/calculate")
def calc_portion(
    payload: PortionCalculateIn,
    db: Session = Depends(get_db),
):
    """根据食物名和系数计算实际克重和卡路里。

    支持传入 visual_text 自动解析系数（如「半拳米饭」「两掌心鸡胸肉」）。
    """
    coefficient = payload.coefficient
    if payload.visual_text:
        parsed = parse_visual_coefficient(payload.visual_text)
        if parsed != 1.0:
            coefficient = parsed

    result = calculate_portion(payload.food_name, coefficient, db)
    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"未找到食物「{payload.food_name}」的分量映射，请检查名称或联系管理员补充",
        )
    return ok(result, "计算成功")


@router.post("/dish")
def dish_portions(
    payload: DishPortionIn,
    db: Session = Depends(get_db),
):
    """从菜名中提取食材，并生成每个食材的具象化分量描述。

    前端在食谱展示页调用此接口，即可把「番茄牛腩 + 杂粮饭」
    拆解为「一拳头大小的番茄」「一个掌心大小的牛腩」「一拳头大小的杂粮饭」。
    """
    portions = generate_dish_portions(payload.dish_name, db)
    if not portions:
        return ok(
            {
                "dish_name": payload.dish_name,
                "ingredients": [],
                "hint": "未匹配到已知食材的分量映射，该菜品可能使用的是复合食材",
            },
            "解析完成",
        )
    return ok(
        {
            "dish_name": payload.dish_name,
            "ingredients": portions,
            "total_calories": round(sum(p.get("calories", 0) for p in portions), 1),
        },
        f"匹配到 {len(portions)} 种食材的具象化描述",
    )
