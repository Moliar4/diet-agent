"""运动预设与热量估算。

预设只维护一份：Consult 页的推荐、食谱详情页的运动回补、打卡接口都从这里取，
避免前后端各写一套数值。
"""

from typing import Dict, List

# kcal_per_unit 来自原有「时长 + 消耗」数据的反推：
#   慢跑 200/30、开合跳 180/100、快走 150/40、游泳 220/30、上肢训练 120/20。
EXERCISE_PRESETS: List[Dict[str, object]] = [
    {
        "id": 1,
        "name": "慢跑",
        "unit": "分钟",
        "base_amount": 30,
        "min_amount": 10,
        "max_amount": 90,
        "step": 5,
        "kcal_per_unit": 6.67,
        "note": "",
        "high_impact": True,
    },
    {
        "id": 2,
        "name": "开合跳",
        "unit": "个",
        "base_amount": 100,
        "min_amount": 20,
        "max_amount": 300,
        "step": 20,
        "kcal_per_unit": 1.8,
        "note": "",
        "high_impact": True,
    },
    {
        "id": 3,
        "name": "快走",
        "unit": "分钟",
        "base_amount": 40,
        "min_amount": 10,
        "max_amount": 120,
        "step": 5,
        "kcal_per_unit": 3.75,
        "note": "",
        "high_impact": False,
    },
    {
        "id": 4,
        "name": "游泳",
        "unit": "分钟",
        "base_amount": 30,
        "min_amount": 10,
        "max_amount": 60,
        "step": 5,
        "kcal_per_unit": 7.33,
        "note": "",
        "high_impact": False,
    },
    {
        "id": 5,
        "name": "上肢训练",
        "unit": "分钟",
        "base_amount": 20,
        "min_amount": 10,
        "max_amount": 60,
        "step": 5,
        "kcal_per_unit": 6.0,
        "note": "约 3 组 × 15 个",
        "high_impact": False,
    },
    {
        "id": 6,
        "name": "拉伸运动",
        "unit": "分钟",
        "base_amount": 10,
        "min_amount": 5,
        "max_amount": 40,
        "step": 5,
        "kcal_per_unit": 3.0,
        "note": "每个动作保持 15-30 秒",
        "high_impact": False,
    },
]

EXERCISE_BY_ID: Dict[int, Dict[str, object]] = {
    int(preset["id"]): preset for preset in EXERCISE_PRESETS
}


def burn_for(preset: Dict[str, object], amount: float) -> int:
    """按数量估算消耗，使用半入取整，与前端 Math.round 保持一致。"""
    value = max(
        float(preset.get("min_amount") or 0),
        min(float(preset.get("max_amount") or 0), float(amount or 0)),
    )
    burn = value * float(preset.get("kcal_per_unit") or 0)
    return max(1, int(burn + 0.5))


def duration_for(preset: Dict[str, object], amount: float) -> str:
    return f"{int(round(float(amount or 0)))}{preset.get('unit') or ''}"
