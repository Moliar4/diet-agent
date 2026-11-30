"""运动消耗当量表与关节影响标签。

口径
----
能量消耗用 MET（代谢当量）估算，取值参考 2011 Compendium of Physical Activities：

    每小时消耗(kcal) ≈ MET × 体重(kg)
    半小时消耗(kcal) ≈ MET × 体重(kg) / 2

表里的 kcal 数值按 **60kg 成年人** 计算，体重不同按比例缩放即可（80kg 约 ×1.33）。
MET 在不同版本间有出入（跳绳 10–12.3 都有），所以给的是量级，不是精确值。

关节影响：knee 表示对膝关节的冲击强度（高/中/低），腰、肩同理，
用来回答「膝盖不好能做什么」「跳绳伤不伤膝盖」这类问题。
"""

from typing import Any, Dict, List

EXERCISES: List[Dict[str, Any]] = [
    # name, met, knee, waist, shoulder, kind, note
    {"name": "散步（3–4 km/h）", "met": 2.8, "knee": "低", "waist": "低", "kind": "有氧",
     "note": "饭后 15–20 分钟最实用，几乎人人可做"},
    {"name": "快走（5.5–6 km/h）", "met": 4.3, "knee": "低", "waist": "低", "kind": "有氧",
     "note": "大体重和膝伤人群的首选有氧"},
    {"name": "慢跑（8 km/h）", "met": 8.3, "knee": "高", "waist": "中", "kind": "有氧",
     "note": "落地冲击约为体重的 2–3 倍，膝伤或体重过大先从快走开始"},
    {"name": "跳绳（中速 100–120 次/分）", "met": 11.8, "knee": "高", "waist": "低", "kind": "有氧",
     "note": "效率高但冲击大；软底鞋+前脚掌落地，膝伤人群不推荐"},
    {"name": "游泳（自由泳 中等）", "met": 8.3, "knee": "低", "waist": "低", "shoulder": "中",
     "kind": "有氧", "note": "关节最友好的高消耗项目，肩周炎注意划水幅度"},
    {"name": "游泳（蛙泳 休闲）", "met": 5.3, "knee": "低", "waist": "低", "shoulder": "中",
     "kind": "有氧", "note": "蛙泳蹬腿对膝内侧有剪切力，膝伤者改自由泳"},
    {"name": "骑行（16–19 km/h）", "met": 8.0, "knee": "低", "waist": "低", "kind": "有氧",
     "note": "坐垫高度要够，膝盖伸直时微屈约 15°"},
    {"name": "椭圆机", "met": 5.0, "knee": "低", "waist": "低", "kind": "有氧",
     "note": "无落地冲击，适合膝伤恢复期"},
    {"name": "动感单车", "met": 6.8, "knee": "中", "waist": "低", "kind": "有氧",
     "note": "阻力别调太高，踏频 80–90 更护膝"},
    {"name": "有氧操 / 跳操", "met": 6.5, "knee": "中", "waist": "低", "kind": "有氧",
     "note": "跳跃动作多的课程冲击偏大"},
    {"name": "HIIT（高强度间歇）", "met": 8.0, "knee": "高", "waist": "中", "kind": "有氧",
     "note": "含大量跳跃，膝伤和心血管风险人群慎选"},
    {"name": "爬楼梯", "met": 8.8, "knee": "高", "waist": "低", "kind": "有氧",
     "note": "下楼对膝盖压力最大，可只上不下"},
    {"name": "登山 / 爬坡", "met": 6.0, "knee": "高", "waist": "低", "kind": "有氧",
     "note": "下山用登山杖可减 20%–30% 膝关节负荷"},
    {"name": "广场舞", "met": 4.5, "knee": "中", "waist": "低", "kind": "有氧",
     "note": "避免连续旋转和深蹲动作"},
    {"name": "羽毛球", "met": 5.5, "knee": "高", "waist": "中", "shoulder": "中", "kind": "球类",
     "note": "急停变向伤膝踝，热身和护踝很重要"},
    {"name": "乒乓球", "met": 4.0, "knee": "中", "waist": "中", "kind": "球类",
     "note": "强度适中，适合中老年"},
    {"name": "篮球", "met": 6.5, "knee": "高", "waist": "中", "shoulder": "中", "kind": "球类",
     "note": "跳跃落地是主要受伤环节"},
    {"name": "足球", "met": 7.0, "knee": "高", "waist": "中", "kind": "球类",
     "note": ""},
    {"name": "网球", "met": 7.3, "knee": "中", "waist": "中", "shoulder": "中", "kind": "球类",
     "note": ""},
    {"name": "力量训练（中等，器械）", "met": 3.5, "knee": "低", "waist": "中", "shoulder": "低",
     "kind": "力量", "note": "消耗不算高，但保肌肉、提高基础代谢，减脂期必做"},
    {"name": "深蹲", "met": 5.0, "knee": "中", "waist": "中", "kind": "力量",
     "note": "膝盖别内扣，下蹲到大腿接近平行即可"},
    {"name": "俯卧撑", "met": 3.8, "knee": "低", "waist": "低", "shoulder": "中", "kind": "力量",
     "note": "手腕不适可用握把或跪姿"},
    {"name": "平板支撑", "met": 3.8, "knee": "低", "waist": "中", "kind": "力量",
     "note": "腰塌是最常见错误，宁短勿塌"},
    {"name": "开合跳", "met": 8.0, "knee": "高", "waist": "低", "kind": "自重",
     "note": "落地屈膝缓冲，楼下邻居不友好"},
    {"name": "波比跳", "met": 10.0, "knee": "高", "waist": "中", "shoulder": "中", "kind": "自重",
     "note": "全身参与、消耗极高，膝伤和腰伤不做"},
    {"name": "瑜伽（哈他）", "met": 2.5, "knee": "低", "waist": "低", "kind": "柔韧",
     "note": "改善柔韧与压力，消耗不高"},
    {"name": "普拉提", "met": 3.0, "knee": "低", "waist": "中", "kind": "柔韧",
     "note": "核心训练，腰伤需专业指导"},
    {"name": "太极 / 八段锦", "met": 3.0, "knee": "低", "waist": "低", "kind": "柔韧",
     "note": "久坐人群和老年人的性价比之选"},
    {"name": "家务（拖地、擦窗）", "met": 3.5, "knee": "低", "waist": "低", "kind": "日常",
     "note": "别小看，累计 1 小时相当于快走 40 分钟"},
]

# 参考体重（用于表内 kcal 值）
REFERENCE_WEIGHT_KG = 60


def _kcal(met: float, minutes: int, weight: float = REFERENCE_WEIGHT_KG) -> int:
    return int(round(met * weight * minutes / 60))


def _line(ex: Dict[str, Any]) -> str:
    hour = _kcal(ex["met"], 60)
    half = _kcal(ex["met"], 30)
    note = f"，{ex['note']}" if ex.get("note") else ""
    return (
        f"{ex['name']} MET {ex['met']}：60kg 成人每小时约 {hour} kcal、半小时约 {half} kcal；"
        f"膝关节冲击{ex['knee']}{note}"
    )


def exercise_docs() -> List[Dict[str, Any]]:
    docs: List[Dict[str, Any]] = []

    docs.append(
        {
            "category": "运动消耗",
            "title": "运动消耗估算方法与换算公式",
            "content": (
                "用 MET（代谢当量）估算：每小时消耗(kcal) ≈ MET × 体重(kg)，半小时取一半。"
                "1 MET 相当于静坐时的能量消耗。60kg 成人快走(4.3 MET)每小时约 258 kcal，"
                "慢跑(8.3 MET)约 498 kcal，跳绳(11.8 MET)约 708 kcal。"
                "体重 80kg 时按 80/60 放大。手环上的数字通常高估 10%–30%，"
                "运动消耗不建议按 100% 吃回来，作为偶尔超标的缓冲更合理。"
            ),
            "tags": ["运动", "消耗", "卡路里", "MET", "怎么算", "热量", "步数"],
        }
    )

    for kind, tags in {
        "有氧": ["有氧", "跑步", "游泳", "骑行", "跳绳", "消耗", "运动", "减脂"],
        "球类": ["球类", "羽毛球", "篮球", "乒乓球", "运动", "消耗"],
        "力量": ["力量", "增肌", "深蹲", "俯卧撑", "平板支撑", "基础代谢"],
        "自重": ["自重", "开合跳", "波比跳", "HIIT", "消耗", "居家"],
        "柔韧": ["瑜伽", "普拉提", "太极", "八段锦", "柔韧", "放松"],
        "日常": ["家务", "日常活动", "消耗"],
    }.items():
        items = [e for e in EXERCISES if e["kind"] == kind]
        if not items:
            continue
        docs.append(
            {
                "category": "运动消耗",
                "title": f"{kind}类运动消耗与关节影响",
                "content": "；".join(_line(e) for e in items) + "。",
                "tags": tags + [e["name"] for e in items],
            }
        )

    docs.append(
        {
            "category": "运动消耗",
            "title": "膝盖不好 / 大体重人群怎么选运动",
            "content": (
                "膝伤或体重较大时，优先膝关节冲击「低」的项目：游泳、椭圆机、骑行、"
                "快走、上肢训练、太极。避免冲击「高」的项目：跳绳、慢跑、波比跳、开合跳、"
                "爬楼梯（尤其下楼）、登山下山。游泳里蛙泳蹬腿对膝内侧有剪切力，膝伤者改自由泳；"
                "骑行注意坐垫高度，踩到最低点时膝盖微屈约 15°。"
                "膝伤不是不能动，而是把「跳跃冲击」换成「无冲击有氧 + 力量训练」："
                "快走 30 分钟 + 靠墙静蹲 3 组，比硬跑更护膝也更可持续。"
            ),
            "tags": ["膝伤", "膝盖", "膝盖不好", "关节", "大体重", "运动选择",
                     "低冲击", "保护", "做什么运动", "什么运动"],
        }
    )
    return docs
