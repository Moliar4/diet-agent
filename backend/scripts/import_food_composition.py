"""批量数据集采集：《中国食物成分表》整理数据 → food_portions 表。

数据来源
--------
backend/data/food_composition.csv —— 依据《中国食物成分表（第 6 版）》（中国疾控中心
营养与健康所编著）公开资料整理的常见食物成分数据，每 100g 可食部的能量/蛋白/碳水/脂肪。
这是项目「多源异构数据采集」中的**批量数据集采集**通道：与用户上传（图像）、
表单录入（结构化）、对话抽取（文本）、日志累积（时序）并列的第五种数据源。

导入逻辑
--------
- 逐行把「每 100g 成分」换算成「视觉单位份量」的克重与营养值，
  与 portion_data.py 的种子数据同一套口径（food_portions 表字段一一对应）。
- 幂等：已存在的 food_name 跳过，可重复执行；不会覆盖人工维护的种子数据。
- 数据源文件在 backend/data/ 下，随镜像一起构建，服务器上可直接执行：
    docker exec diet-backend python backend/scripts/import_food_composition.py
"""

import csv
import sys
from pathlib import Path
from typing import Optional

# 让脚本既能在本机（python backend/scripts/...）也能在容器内（python backend/scripts/...）运行
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.core.database import SessionLocal  # noqa: E402
from backend.core.models import FoodPortion  # noqa: E402

CSV_PATH = Path(__file__).resolve().parents[1] / "data" / "food_composition.csv"

# unit_label 拼接规则，与 portion_data.py 里既有种子数据的表述风格保持一致
_LABEL_BY_UNIT = {
    "拳头": "一拳头大小的{name}",
    "掌心": "一掌心大小的{name}",
    "捧": "一捧{name}",
    "把": "一小把{name}",
    "块": "一块{name}",
    "个": "一个{name}",
    "片": "一片{name}",
    "根": "一根{name}",
    "碗": "一小碗{name}",
    "杯": "一杯{name}",
    "勺": "一勺{name}",
}


def _to_float(value: str) -> Optional[float]:
    if value is None or str(value).strip() == "":
        return None
    return float(value)


def _round(value: Optional[float]) -> Optional[float]:
    return None if value is None else round(value, 1)


def main() -> None:
    if not CSV_PATH.exists():
        print(f"[skip] 未找到数据文件：{CSV_PATH}")
        sys.exit(1)

    with SessionLocal() as db:
        existing = {name for (name,) in db.query(FoodPortion.food_name).all()}

        added, skipped, bad = 0, 0, 0
        with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                name = row["food_name"].strip()
                if not name:
                    continue
                if name in existing:
                    skipped += 1
                    continue
                try:
                    unit = row["visual_unit"].strip()
                    weight = float(row["gram_weight"])
                    per100_energy = float(row["energy_kcal_per100g"])
                    per100_protein = _to_float(row.get("protein_g"))
                    per100_carbs = _to_float(row.get("carbohydrate_g"))
                    per100_fat = _to_float(row.get("fat_g"))
                    ratio = weight / 100.0
                    db.add(
                        FoodPortion(
                            food_name=name,
                            visual_unit=unit,
                            unit_label=_LABEL_BY_UNIT.get(unit, "一份{name}").format(name=name),
                            gram_weight=weight,
                            calories=round(per100_energy * ratio, 1),
                            protein=_round(per100_protein * ratio if per100_protein is not None else None),
                            carbs=_round(per100_carbs * ratio if per100_carbs is not None else None),
                            fat=_round(per100_fat * ratio if per100_fat is not None else None),
                            category=row["category"].strip() or "其他",
                            icon=row.get("icon", "").strip() or None,
                        )
                    )
                    added += 1
                except (KeyError, ValueError) as exc:
                    bad += 1
                    print(f"[bad ] {name}: {exc}")

        db.commit()

    print(f"[done] 数据集导入完成：新增 {added} 条，跳过(已存在) {skipped} 条，异常 {bad} 条")
    print(f"       数据源：{CSV_PATH.name}（《中国食物成分表（第6版）》公开资料整理）")


if __name__ == "__main__":
    main()
