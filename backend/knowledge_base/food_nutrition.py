"""基础食物营养与常见菜品热量知识库。

数据来源与口径
--------------
1. 食材：以《中国食物成分表（标准版第 6 版）》每 100g 可食部数值为主，
   熟食按「熟重」计（米饭、面条等），生鲜按「可食部」计。
2. 菜品：中式家常菜与外卖的油盐差异极大，**只给区间不给点值**（同一道宫保鸡丁
   不同店能差 2 倍），区间来自多份公开营养估算的并集，用于「量级判断」而不是精确记账。
3. 准则类数字（盐 < 5g/d、油 25–30g/d）依据《中国居民膳食指南（2022）》。

使用方式
--------
``food_docs()`` 会把这里的数据压成若干条 RAG 知识，供 ``init_data.KNOWLEDGE_DOCS``
合并；问答里提到「米饭多少热量」「外卖点什么」时会被关键词检索命中。
"""

from typing import Any, Dict, List

import re

# 每 100g 可食部：kcal, 蛋白 g, 碳水 g, 脂肪 g
# purine: 高 / 中 / 低（用于痛风人群，高 = 每 100g 嘌呤 > 150mg 量级）
FOODS: List[Dict[str, Any]] = [
    # ---- 主食（熟重为主）----
    {"name": "米饭", "cat": "主食", "kcal": 116, "protein": 2.6, "carbs": 25.9, "fat": 0.3,
     "purine": "低", "note": "一小碗约 150g ≈ 174 kcal"},
    {"name": "糙米饭", "cat": "主食", "kcal": 111, "protein": 2.6, "carbs": 23.0, "fat": 0.9,
     "purine": "低", "note": "同样一碗比白米饭更耐饿，升糖更平缓"},
    {"name": "杂粮饭", "cat": "主食", "kcal": 112, "protein": 3.2, "carbs": 23.0, "fat": 0.8,
     "purine": "低", "note": "建议占主食的 1/3–1/2"},
    {"name": "白馒头", "cat": "主食", "kcal": 223, "protein": 7.0, "carbs": 47.0, "fat": 1.1,
     "purine": "低", "note": "一个约 100g，热量接近两小碗米饭"},
    {"name": "全麦面包", "cat": "主食", "kcal": 246, "protein": 9.0, "carbs": 43.0, "fat": 4.2,
     "purine": "低", "note": "看配料表第一位是否为全麦粉"},
    {"name": "面条（熟）", "cat": "主食", "kcal": 109, "protein": 3.9, "carbs": 22.0, "fat": 0.4,
     "purine": "低", "note": "一碗约 250g"},
    {"name": "荞麦面（熟）", "cat": "主食", "kcal": 118, "protein": 4.5, "carbs": 24.0, "fat": 0.5,
     "purine": "低", "note": "升糖比白面条平缓"},
    {"name": "燕麦片（干）", "cat": "主食", "kcal": 377, "protein": 15.0, "carbs": 61.0, "fat": 7.0,
     "purine": "中", "note": "一次 30–40g 即够，别按生米体积估"},
    {"name": "玉米（鲜）", "cat": "主食", "kcal": 112, "protein": 4.0, "carbs": 22.8, "fat": 1.2,
     "purine": "低", "note": "一根中等大小约 200g（含芯）"},
    {"name": "红薯", "cat": "主食", "kcal": 86, "protein": 1.6, "carbs": 20.0, "fat": 0.2,
     "purine": "低", "note": "蒸煮优先，别做成拔丝"},
    {"name": "紫薯", "cat": "主食", "kcal": 82, "protein": 1.9, "carbs": 18.0, "fat": 0.3,
     "purine": "低", "note": ""},
    {"name": "土豆", "cat": "主食", "kcal": 76, "protein": 2.0, "carbs": 17.0, "fat": 0.1,
     "purine": "低", "note": "当主食算，别再配一碗米饭"},
    {"name": "白粥", "cat": "主食", "kcal": 46, "protein": 1.1, "carbs": 9.9, "fat": 0.2,
     "purine": "低", "note": "升糖快，控糖人群配鸡蛋和蔬菜一起吃"},
    {"name": "猪肉白菜饺", "cat": "主食", "kcal": 240, "protein": 9.0, "carbs": 28.0, "fat": 10.0,
     "purine": "中", "note": "10 个约 250g ≈ 600 kcal"},
    {"name": "肉包", "cat": "主食", "kcal": 227, "protein": 8.0, "carbs": 30.0, "fat": 8.0,
     "purine": "中", "note": "一个约 120g"},

    # ---- 蛋白质 ----
    {"name": "鸡胸肉", "cat": "蛋白质", "kcal": 133, "protein": 19.4, "carbs": 2.5, "fat": 5.0,
     "purine": "中", "note": "掌心大小约 100g"},
    {"name": "鸡腿肉", "cat": "蛋白质", "kcal": 181, "protein": 16.0, "carbs": 0.0, "fat": 13.0,
     "purine": "中", "note": "去皮能减掉约 1/3 的脂肪"},
    {"name": "瘦猪肉", "cat": "蛋白质", "kcal": 143, "protein": 20.3, "carbs": 1.5, "fat": 6.2,
     "purine": "中", "note": "里脊最瘦"},
    {"name": "牛肉（瘦）", "cat": "蛋白质", "kcal": 106, "protein": 20.2, "carbs": 1.2, "fat": 2.3,
     "purine": "中", "note": "牛腩肥，热量接近瘦肉 3 倍"},
    {"name": "牛腩", "cat": "蛋白质", "kcal": 332, "protein": 17.0, "carbs": 0.0, "fat": 29.0,
     "purine": "中", "note": "炖煮后撇去浮油能显著降热量"},
    {"name": "鸡蛋", "cat": "蛋白质", "kcal": 144, "protein": 13.3, "carbs": 2.8, "fat": 8.8,
     "purine": "低", "note": "一个约 50g ≈ 72 kcal；蛋黄不必因胆固醇完全戒掉"},
    {"name": "草鱼", "cat": "蛋白质", "kcal": 113, "protein": 16.6, "carbs": 0.0, "fat": 5.2,
     "purine": "中", "note": ""},
    {"name": "鲈鱼", "cat": "蛋白质", "kcal": 105, "protein": 18.6, "carbs": 0.0, "fat": 3.4,
     "purine": "中", "note": "清蒸最省油"},
    {"name": "龙利鱼", "cat": "蛋白质", "kcal": 90, "protein": 17.0, "carbs": 0.0, "fat": 2.0,
     "purine": "中", "note": "几乎无刺，适合老人孩子"},
    {"name": "三文鱼", "cat": "蛋白质", "kcal": 180, "protein": 20.0, "carbs": 0.0, "fat": 11.0,
     "purine": "中", "note": "富含 omega-3，但热量不低，一次 100g 足够"},
    {"name": "虾", "cat": "蛋白质", "kcal": 93, "protein": 18.6, "carbs": 2.8, "fat": 0.8,
     "purine": "高", "note": "痛风急性期避免"},
    {"name": "豆腐（北）", "cat": "蛋白质", "kcal": 116, "protein": 12.2, "carbs": 2.0, "fat": 6.5,
     "purine": "中", "note": "一块约 150g"},
    {"name": "豆浆（无糖）", "cat": "蛋白质", "kcal": 31, "protein": 3.0, "carbs": 1.2, "fat": 1.6,
     "purine": "中", "note": "一杯 250ml ≈ 78 kcal"},
    {"name": "牛奶", "cat": "蛋白质", "kcal": 54, "protein": 3.0, "carbs": 3.4, "fat": 3.2,
     "purine": "低", "note": "一杯 250ml ≈ 135 kcal；乳糖不耐选无乳糖或酸奶"},
    {"name": "无糖酸奶", "cat": "蛋白质", "kcal": 72, "protein": 2.5, "carbs": 9.3, "fat": 2.7,
     "purine": "低", "note": "风味酸奶含糖量常翻倍"},
    {"name": "奶酪", "cat": "蛋白质", "kcal": 328, "protein": 25.7, "carbs": 3.5, "fat": 23.5,
     "purine": "低", "note": "高钙高脂，一次 20g 以内"},

    # ---- 蔬菜 ----
    {"name": "西兰花", "cat": "蔬菜", "kcal": 36, "protein": 4.1, "carbs": 4.3, "fat": 0.6,
     "purine": "中", "note": "焯水后白灼或蒜蓉，避免过油"},
    {"name": "菠菜", "cat": "蔬菜", "kcal": 24, "protein": 2.6, "carbs": 2.8, "fat": 0.3,
     "purine": "中", "note": "焯水去草酸，肾结石人群别大量生吃"},
    {"name": "生菜", "cat": "蔬菜", "kcal": 15, "protein": 1.3, "carbs": 2.0, "fat": 0.3,
     "purine": "低", "note": ""},
    {"name": "油麦菜", "cat": "蔬菜", "kcal": 15, "protein": 1.4, "carbs": 2.1, "fat": 0.4,
     "purine": "低", "note": ""},
    {"name": "青菜", "cat": "蔬菜", "kcal": 15, "protein": 1.5, "carbs": 2.4, "fat": 0.3,
     "purine": "低", "note": "一捧约 100g"},
    {"name": "番茄", "cat": "蔬菜", "kcal": 20, "protein": 0.9, "carbs": 4.0, "fat": 0.2,
     "purine": "低", "note": ""},
    {"name": "黄瓜", "cat": "蔬菜", "kcal": 16, "protein": 0.8, "carbs": 2.9, "fat": 0.2,
     "purine": "低", "note": "凉拌少放麻酱"},
    {"name": "冬瓜", "cat": "蔬菜", "kcal": 12, "protein": 0.4, "carbs": 2.6, "fat": 0.2,
     "purine": "低", "note": "利水，适合高血压水肿人群"},
    {"name": "茄子", "cat": "蔬菜", "kcal": 23, "protein": 1.1, "carbs": 4.9, "fat": 0.2,
     "purine": "低", "note": "极吸油，蒸着吃比烧着吃少一半热量"},
    {"name": "青椒", "cat": "蔬菜", "kcal": 22, "protein": 1.0, "carbs": 5.4, "fat": 0.2,
     "purine": "低", "note": ""},
    {"name": "胡萝卜", "cat": "蔬菜", "kcal": 39, "protein": 1.0, "carbs": 8.8, "fat": 0.2,
     "purine": "低", "note": ""},
    {"name": "香菇", "cat": "蔬菜", "kcal": 26, "protein": 2.2, "carbs": 5.2, "fat": 0.3,
     "purine": "中", "note": "干菇嘌呤高，泡发后弃汤"},
    {"name": "木耳（泡发）", "cat": "蔬菜", "kcal": 27, "protein": 1.5, "carbs": 6.0, "fat": 0.2,
     "purine": "中", "note": ""},
    {"name": "海带（泡发）", "cat": "蔬菜", "kcal": 13, "protein": 1.2, "carbs": 2.1, "fat": 0.1,
     "purine": "中", "note": "富碘，甲亢人群限制"},
    {"name": "豆芽", "cat": "蔬菜", "kcal": 18, "protein": 2.1, "carbs": 2.9, "fat": 0.1,
     "purine": "中", "note": ""},
    {"name": "莲藕", "cat": "蔬菜", "kcal": 73, "protein": 1.9, "carbs": 16.4, "fat": 0.2,
     "purine": "低", "note": "碳水偏高，当主食算"},
    {"name": "南瓜", "cat": "蔬菜", "kcal": 23, "protein": 0.7, "carbs": 5.3, "fat": 0.1,
     "purine": "低", "note": "升糖不低，控糖人群别当蔬菜敞开吃"},

    # ---- 水果 ----
    {"name": "苹果", "cat": "水果", "kcal": 53, "protein": 0.2, "carbs": 13.5, "fat": 0.2,
     "purine": "低", "note": "一个拳头大小约 200g ≈ 106 kcal"},
    {"name": "香蕉", "cat": "水果", "kcal": 93, "protein": 1.4, "carbs": 22.0, "fat": 0.2,
     "purine": "低", "note": ""},
    {"name": "蓝莓", "cat": "水果", "kcal": 57, "protein": 0.7, "carbs": 14.5, "fat": 0.3,
     "purine": "低", "note": "一捧约 100g"},
    {"name": "橙子", "cat": "水果", "kcal": 48, "protein": 0.8, "carbs": 11.1, "fat": 0.2,
     "purine": "低", "note": "吃果肉比喝果汁好"},
    {"name": "葡萄", "cat": "水果", "kcal": 44, "protein": 0.5, "carbs": 10.3, "fat": 0.2,
     "purine": "低", "note": "一次一小串约 150g"},
    {"name": "西瓜", "cat": "水果", "kcal": 31, "protein": 0.6, "carbs": 7.9, "fat": 0.1,
     "purine": "低", "note": "升糖不低，一次 200–300g"},
    {"name": "猕猴桃", "cat": "水果", "kcal": 61, "protein": 1.1, "carbs": 14.5, "fat": 0.5,
     "purine": "低", "note": "维 C 高"},
    {"name": "草莓", "cat": "水果", "kcal": 32, "protein": 0.7, "carbs": 7.1, "fat": 0.3,
     "purine": "低", "note": ""},

    # ---- 坚果与油脂 ----
    {"name": "核桃", "cat": "坚果", "kcal": 646, "protein": 14.9, "carbs": 19.1, "fat": 58.8,
     "purine": "低", "note": "一天 2–3 个"},
    {"name": "花生", "cat": "坚果", "kcal": 574, "protein": 24.8, "carbs": 21.7, "fat": 44.3,
     "purine": "中", "note": "一小把约 15g ≈ 86 kcal"},
    {"name": "杏仁", "cat": "坚果", "kcal": 578, "protein": 21.2, "carbs": 21.7, "fat": 49.9,
     "purine": "中", "note": ""},
    {"name": "橄榄油", "cat": "油脂", "kcal": 899, "protein": 0.0, "carbs": 0.0, "fat": 99.9,
     "purine": "低", "note": "一汤匙 10g ≈ 90 kcal，凉拌优先"},
    {"name": "花生油", "cat": "油脂", "kcal": 899, "protein": 0.0, "carbs": 0.0, "fat": 99.9,
     "purine": "低", "note": "全家一天 25–30g 是上限"},
    {"name": "芝麻酱", "cat": "油脂", "kcal": 618, "protein": 19.2, "carbs": 22.7, "fat": 52.7,
     "purine": "中", "note": "拌菜一勺就够，别当「蔬菜蘸料」敞开用"},

    # ---- 饮料与零食 ----
    {"name": "可乐", "cat": "饮料", "kcal": 43, "protein": 0.0, "carbs": 10.8, "fat": 0.0,
     "purine": "低", "note": "每 100ml；一瓶 500ml ≈ 215 kcal"},
    {"name": "珍珠奶茶（全糖）", "cat": "饮料", "kcal": 72, "protein": 0.6, "carbs": 13.0, "fat": 2.0,
     "purine": "低", "note": "每 100ml；一杯 500ml ≈ 360 kcal，选无糖+去小料"},
    {"name": "啤酒", "cat": "饮料", "kcal": 32, "protein": 0.3, "carbs": 2.5, "fat": 0.0,
     "purine": "高", "note": "每 100ml；痛风人群不建议"},
    {"name": "薯片", "cat": "零食", "kcal": 548, "protein": 6.0, "carbs": 50.0, "fat": 35.0,
     "purine": "低", "note": "一小包 50g ≈ 274 kcal"},
    {"name": "黑巧克力（70%）", "cat": "零食", "kcal": 586, "protein": 7.8, "carbs": 45.0, "fat": 42.0,
     "purine": "低", "note": "一次 10g 解馋即可"},
    {"name": "蛋糕", "cat": "零食", "kcal": 347, "protein": 5.0, "carbs": 50.0, "fat": 14.0,
     "purine": "低", "note": "含反式脂肪风险，看配料表避开人造奶油"},
]

# 常见中餐 / 外卖：每份（含米饭的按整份算），热量给区间，oil 为油盐水平
# kcal: (下限, 上限)；protein/carbs/fat 取区间中值附近，用于量级参考
DISHES: List[Dict[str, Any]] = [
    # ---- 家常菜 ----
    {"name": "宫保鸡丁", "cat": "家常菜", "kcal": (350, 480), "serving": "一份约 250g",
     "protein": 28, "carbs": 18, "fat": 24, "oil": "中油", "purine": "中",
     "light": "鸡丁滑水代替滑油，花生减半，用干辣椒+花椒提味"},
    {"name": "鱼香肉丝", "cat": "家常菜", "kcal": (380, 520), "serving": "一份约 250g",
     "protein": 22, "carbs": 25, "fat": 26, "oil": "中油", "purine": "中",
     "light": "少糖少油版：木耳笋丝加倍、糖减半，肉丝用里脊"},
    {"name": "红烧肉", "cat": "家常菜", "kcal": (500, 700), "serving": "一份约 200g",
     "protein": 24, "carbs": 15, "fat": 50, "oil": "重油", "purine": "中",
     "light": "换成梅花肉先焯水，冰糖减半，配一份白灼菜"},
    {"name": "回锅肉", "cat": "家常菜", "kcal": (450, 620), "serving": "一份约 220g",
     "protein": 22, "carbs": 12, "fat": 44, "oil": "重油", "purine": "中",
     "light": "二刀肉改成里脊+少量五花，蒜苗多放，不用甜面酱加糖"},
    {"name": "麻婆豆腐", "cat": "家常菜", "kcal": (300, 420), "serving": "一份约 300g",
     "protein": 18, "carbs": 14, "fat": 24, "oil": "中油", "purine": "中",
     "light": "少油版：豆腐先焯水，用花椒粉+豆瓣酱提味，不加肉末"},
    {"name": "水煮鱼", "cat": "家常菜", "kcal": (600, 900), "serving": "一份约 400g",
     "protein": 40, "carbs": 12, "fat": 55, "oil": "重油", "purine": "中",
     "light": "油量是主要问题；改成酸汤或清汤煮，最后一勺热油减到 10g"},
    {"name": "酸菜鱼", "cat": "家常菜", "kcal": (500, 800), "serving": "一份约 400g",
     "protein": 38, "carbs": 14, "fat": 42, "oil": "重油", "purine": "中",
     "light": "酸菜本身很咸，汤别喝；鱼片用龙利鱼降成本也降嘌呤"},
    {"name": "番茄炒蛋", "cat": "家常菜", "kcal": (250, 350), "serving": "一份约 250g",
     "protein": 14, "carbs": 12, "fat": 20, "oil": "中油", "purine": "低",
     "light": "两个蛋一勺油，番茄出汁后少加水"},
    {"name": "地三鲜", "cat": "家常菜", "kcal": (400, 550), "serving": "一份约 300g",
     "protein": 8, "carbs": 35, "fat": 30, "oil": "重油", "purine": "低",
     "light": "茄子土豆先蒸再炒，能省一半油"},
    {"name": "干煸豆角", "cat": "家常菜", "kcal": (300, 420), "serving": "一份约 250g",
     "protein": 10, "carbs": 18, "fat": 28, "oil": "重油", "purine": "中",
     "light": "豆角先焯水再干煸，用 5g 油分次淋"},
    {"name": "清炒时蔬", "cat": "家常菜", "kcal": (80, 160), "serving": "一份约 250g",
     "protein": 4, "carbs": 8, "fat": 10, "oil": "低油", "purine": "低",
     "light": "蒜蓉+5g 油，起锅前放盐"},
    {"name": "蒜蓉西兰花", "cat": "家常菜", "kcal": (90, 150), "serving": "一份约 250g",
     "protein": 8, "carbs": 10, "fat": 6, "oil": "低油", "purine": "中",
     "light": "焯水 90 秒再过冷水，颜色脆度都好"},
    {"name": "白灼虾", "cat": "家常菜", "kcal": (120, 180), "serving": "一份约 150g",
     "protein": 26, "carbs": 2, "fat": 2, "oil": "低油", "purine": "高",
     "light": "蘸料用姜末+醋，不用油碟；痛风急性期不吃"},
    {"name": "清蒸鲈鱼", "cat": "家常菜", "kcal": (180, 260), "serving": "一条约 300g",
     "protein": 34, "carbs": 2, "fat": 9, "oil": "低油", "purine": "中",
     "light": "蒸 8 分钟，豉油淋 1 勺即可"},
    {"name": "可乐鸡翅", "cat": "家常菜", "kcal": (400, 550), "serving": "一份约 250g",
     "protein": 24, "carbs": 30, "fat": 26, "oil": "中油", "purine": "中",
     "light": "可乐换无糖可乐+代糖，或少糖版收汁"},
    {"name": "糖醋里脊", "cat": "家常菜", "kcal": (500, 700), "serving": "一份约 250g",
     "protein": 22, "carbs": 45, "fat": 30, "oil": "重油", "purine": "中",
     "light": "挂糊油炸是主要热量来源，改空气炸锅+少糖酱汁"},
    {"name": "凉拌黄瓜", "cat": "家常菜", "kcal": (60, 110), "serving": "一份约 200g",
     "protein": 2, "carbs": 6, "fat": 6, "oil": "低油", "purine": "低",
     "light": "用醋、蒜、少许香油，不用麻酱"},
    {"name": "紫菜蛋花汤", "cat": "汤", "kcal": (60, 100), "serving": "一碗约 300ml",
     "protein": 6, "carbs": 4, "fat": 4, "oil": "低油", "purine": "中",
     "light": "不放味精，盐 1g 以内"},
    {"name": "冬瓜排骨汤", "cat": "汤", "kcal": (200, 300), "serving": "一碗约 350ml",
     "protein": 14, "carbs": 6, "fat": 16, "oil": "中油", "purine": "中",
     "light": "排骨先焯水撇油，喝汤吃肉别连油花一起喝"},

    # ---- 外卖 / 快餐（含主食整份）----
    {"name": "黄焖鸡米饭", "cat": "外卖", "kcal": (700, 900), "serving": "一份约 550g",
     "protein": 35, "carbs": 80, "fat": 32, "oil": "重油", "purine": "中",
     "light": "米饭吃一半，汤汁别浇饭；加一份青菜"},
    {"name": "兰州拉面", "cat": "外卖", "kcal": (500, 700), "serving": "一碗约 600g",
     "protein": 24, "carbs": 85, "fat": 14, "oil": "中油", "purine": "中",
     "light": "少喝汤（钠高），加牛肉不加面，配一份凉拌菜"},
    {"name": "麻辣烫（骨汤）", "cat": "外卖", "kcal": (400, 700), "serving": "一份约 600g",
     "protein": 20, "carbs": 40, "fat": 30, "oil": "重油", "purine": "高",
     "light": "选清汤、多菜少丸子，麻酱碟换醋碟；丸子是加工肉，少点"},
    {"name": "酸辣粉", "cat": "外卖", "kcal": (400, 600), "serving": "一碗约 500g",
     "protein": 10, "carbs": 70, "fat": 22, "oil": "重油", "purine": "中",
     "light": "红薯粉本身升糖快，加卤蛋和青菜平衡"},
    {"name": "螺蛳粉", "cat": "外卖", "kcal": (500, 700), "serving": "一碗约 550g",
     "protein": 16, "carbs": 80, "fat": 26, "oil": "重油", "purine": "中",
     "light": "汤别喝完（钠极高），米粉吃七分"},
    {"name": "煎饼果子", "cat": "外卖", "kcal": (400, 500), "serving": "一套约 250g",
     "protein": 14, "carbs": 45, "fat": 22, "oil": "中油", "purine": "低",
     "light": "不要薄脆、酱减半，加一个蛋"},
    {"name": "肉夹馍", "cat": "外卖", "kcal": (450, 600), "serving": "一个约 200g",
     "protein": 20, "carbs": 45, "fat": 28, "oil": "重油", "purine": "中",
     "light": "选瘦腊汁肉，馍吃一半配凉皮中的黄瓜丝"},
    {"name": "蛋炒饭", "cat": "外卖", "kcal": (600, 800), "serving": "一份约 400g",
     "protein": 16, "carbs": 85, "fat": 26, "oil": "重油", "purine": "低",
     "light": "少油版：隔夜饭+2 个蛋+蔬菜丁，油 10g 以内"},
    {"name": "盖浇饭（肉菜）", "cat": "外卖", "kcal": (700, 1000), "serving": "一份约 550g",
     "protein": 30, "carbs": 90, "fat": 35, "oil": "重油", "purine": "中",
     "light": "菜饭分开装，米饭吃 2/3，浇头挑肉不浇汁"},
    {"name": "轻食沙拉（无酱）", "cat": "外卖", "kcal": (200, 300), "serving": "一份约 350g",
     "protein": 20, "carbs": 15, "fat": 10, "oil": "低油", "purine": "低",
     "light": "酱料单独给，油醋汁 1 勺；千岛/沙拉酱热量翻倍"},
    {"name": "汉堡（牛肉）", "cat": "外卖", "kcal": (500, 700), "serving": "一个约 220g",
     "protein": 25, "carbs": 45, "fat": 32, "oil": "重油", "purine": "中",
     "light": "去掉一半酱，薯条换沙拉"},
    {"name": "炸鸡（2 块）", "cat": "外卖", "kcal": (600, 800), "serving": "一份约 250g",
     "protein": 35, "carbs": 35, "fat": 45, "oil": "重油", "purine": "中",
     "light": "去皮能减 30% 脂肪；配无糖饮料"},
    {"name": "披萨（2 片）", "cat": "外卖", "kcal": (500, 600), "serving": "2 片约 200g",
     "protein": 22, "carbs": 60, "fat": 24, "oil": "重油", "purine": "中",
     "light": "选薄底、多加蔬菜，避开培根和双倍芝士"},
    {"name": "寿司（8 贯）", "cat": "外卖", "kcal": (400, 500), "serving": "8 贯约 240g",
     "protein": 20, "carbs": 65, "fat": 8, "oil": "低油", "purine": "中",
     "light": "酱油蘸一点点，别喝味噌汤里的钠"},
    {"name": "食堂两菜一饭", "cat": "外卖", "kcal": (700, 900), "serving": "一份约 600g",
     "protein": 28, "carbs": 95, "fat": 28, "oil": "中油", "purine": "中",
     "light": "一荤两素、米饭一拳头；素菜选白灼或清炒，避开红烧和干锅"},

    # ---- 家常荤菜（补充）----
    {"name": "红烧排骨", "cat": "家常菜", "kcal": (450, 600), "serving": "一份约 250g",
     "protein": 24, "carbs": 18, "fat": 40, "oil": "重油", "purine": "中",
     "light": "排骨焯水后炖，冰糖减半；汤汁别浇饭"},
    {"name": "糖醋排骨", "cat": "家常菜", "kcal": (520, 680), "serving": "一份约 250g",
     "protein": 22, "carbs": 40, "fat": 36, "oil": "重油", "purine": "中",
     "light": "先炸后烧是热量大头，改空气炸+代糖醋汁"},
    {"name": "清蒸鱼（家常）", "cat": "家常菜", "kcal": (160, 240), "serving": "一条约 350g",
     "protein": 32, "carbs": 2, "fat": 8, "oil": "低油", "purine": "中",
     "light": "倒掉蒸出的腥水，豉油 1 勺，热油 5g"},
    {"name": "红烧鱼", "cat": "家常菜", "kcal": (280, 380), "serving": "一条约 350g",
     "protein": 30, "carbs": 10, "fat": 16, "oil": "中油", "purine": "中",
     "light": "鱼先煎后烧，少糖少油，收汁不勾厚芡"},
    {"name": "水煮肉片", "cat": "家常菜", "kcal": (550, 800), "serving": "一份约 350g",
     "protein": 30, "carbs": 14, "fat": 50, "oil": "重油", "purine": "中",
     "light": "最后那勺热油是主要热量，改 10g 辣椒油+高汤"},
    {"name": "鱼香茄子", "cat": "家常菜", "kcal": (350, 480), "serving": "一份约 300g",
     "protein": 6, "carbs": 28, "fat": 28, "oil": "重油", "purine": "低",
     "light": "茄子先蒸后炒，能省一半油；糖减半"},
    {"name": "京酱肉丝", "cat": "家常菜", "kcal": (380, 500), "serving": "一份约 250g",
     "protein": 22, "carbs": 30, "fat": 24, "oil": "中油", "purine": "中",
     "light": "用豆腐皮代替部分薄饼，甜面酱减半"},
    {"name": "青椒肉丝", "cat": "家常菜", "kcal": (280, 380), "serving": "一份约 250g",
     "protein": 20, "carbs": 10, "fat": 22, "oil": "中油", "purine": "中",
     "light": "里脊切丝上浆滑水，8g 油快炒"},
    {"name": "辣椒炒肉", "cat": "家常菜", "kcal": (380, 520), "serving": "一份约 250g",
     "protein": 20, "carbs": 8, "fat": 32, "oil": "重油", "purine": "中",
     "light": "五花换前腿瘦，辣椒先干煸出香"},
    {"name": "木须肉", "cat": "家常菜", "kcal": (300, 400), "serving": "一份约 300g",
     "protein": 20, "carbs": 14, "fat": 22, "oil": "中油", "purine": "中",
     "light": "木耳黄花菜多放，鸡蛋 2 个封顶"},
    {"name": "红烧鸡块", "cat": "家常菜", "kcal": (380, 520), "serving": "一份约 300g",
     "protein": 30, "carbs": 12, "fat": 28, "oil": "中油", "purine": "中",
     "light": "去皮鸡腿，啤酒代替糖色，收汁少油"},
    {"name": "香菇滑鸡", "cat": "家常菜", "kcal": (320, 420), "serving": "一份约 300g",
     "protein": 28, "carbs": 10, "fat": 20, "oil": "中油", "purine": "中",
     "light": "鸡腿去皮，香菇提鲜，蒸代替炒"},
    {"name": "蒸蛋羹", "cat": "家常菜", "kcal": (120, 180), "serving": "一碗约 200g",
     "protein": 12, "carbs": 2, "fat": 8, "oil": "低油", "purine": "低",
     "light": "蛋液:水=1:1.5，盖保鲜膜蒸 10 分钟"},
    {"name": "番茄炖牛腩", "cat": "家常菜", "kcal": (400, 550), "serving": "一份约 350g",
     "protein": 26, "carbs": 14, "fat": 30, "oil": "中油", "purine": "中",
     "light": "牛腩焯水撇油，番茄出沙，炖好后冷藏撇浮油"},
    {"name": "萝卜炖羊肉", "cat": "家常菜", "kcal": (380, 500), "serving": "一份约 350g",
     "protein": 28, "carbs": 10, "fat": 26, "oil": "中油", "purine": "中",
     "light": "选羊腿肉，撇浮油，白萝卜吸油"},

    # ---- 家常素菜（补充）----
    {"name": "醋溜土豆丝", "cat": "家常菜", "kcal": (180, 260), "serving": "一份约 250g",
     "protein": 4, "carbs": 32, "fat": 10, "oil": "中油", "purine": "低",
     "light": "土豆丝泡水去淀粉，快炒少油；当主食算"},
    {"name": "干锅花菜", "cat": "家常菜", "kcal": (280, 400), "serving": "一份约 300g",
     "protein": 8, "carbs": 16, "fat": 24, "oil": "重油", "purine": "中",
     "light": "花菜焯水后干锅炒，五花肉换腊肉少量提味"},
    {"name": "手撕包菜", "cat": "家常菜", "kcal": (150, 240), "serving": "一份约 300g",
     "protein": 4, "carbs": 12, "fat": 14, "oil": "中油", "purine": "低",
     "light": "包菜手撕更入味，8g 油大火爆炒"},
    {"name": "蒜蓉空心菜", "cat": "家常菜", "kcal": (90, 150), "serving": "一份约 300g",
     "protein": 6, "carbs": 8, "fat": 8, "oil": "低油", "purine": "中",
     "light": "梗叶分开下锅，全程大火 90 秒"},
    {"name": "上汤娃娃菜", "cat": "家常菜", "kcal": (90, 140), "serving": "一份约 300g",
     "protein": 5, "carbs": 8, "fat": 6, "oil": "低油", "purine": "中",
     "light": "高汤+皮蛋丁淋上，不油炒"},
    {"name": "红烧茄子", "cat": "家常菜", "kcal": (350, 500), "serving": "一份约 300g",
     "protein": 5, "carbs": 30, "fat": 30, "oil": "重油", "purine": "低",
     "light": "茄子蒸 8 分钟再烧，能省一半油"},
    {"name": "虎皮青椒", "cat": "家常菜", "kcal": (150, 230), "serving": "一份约 250g",
     "protein": 3, "carbs": 12, "fat": 14, "oil": "中油", "purine": "低",
     "light": "干锅煸出虎皮，少油版用 6g 油"},
    {"name": "凉拌木耳", "cat": "凉菜", "kcal": (70, 120), "serving": "一份约 200g",
     "protein": 3, "carbs": 8, "fat": 5, "oil": "低油", "purine": "中",
     "light": "醋+蒜+少许香油，不泼热油"},
    {"name": "清炒藕片", "cat": "家常菜", "kcal": (140, 200), "serving": "一份约 250g",
     "protein": 3, "carbs": 26, "fat": 6, "oil": "低油", "purine": "低",
     "light": "藕片焯水后快炒，当主食算碳水"},
    {"name": "炝炒圆白菜", "cat": "家常菜", "kcal": (100, 160), "serving": "一份约 300g",
     "protein": 4, "carbs": 10, "fat": 8, "oil": "低油", "purine": "低",
     "light": "干辣椒+蒜片炝锅，6g 油"},

    # ---- 汤（补充）----
    {"name": "冬瓜丸子汤", "cat": "汤", "kcal": (180, 260), "serving": "一碗约 350ml",
     "protein": 14, "carbs": 8, "fat": 12, "oil": "低油", "purine": "中",
     "light": "肉丸用瘦肉末手工做，丸子少放淀粉"},
    {"name": "玉米排骨汤", "cat": "汤", "kcal": (220, 320), "serving": "一碗约 350ml",
     "protein": 16, "carbs": 14, "fat": 14, "oil": "中油", "purine": "中",
     "light": "冷藏撇油；玉米当主食算"},
    {"name": "酸辣汤", "cat": "汤", "kcal": (100, 160), "serving": "一碗约 300ml",
     "protein": 6, "carbs": 12, "fat": 5, "oil": "低油", "purine": "中",
     "light": "醋和胡椒提味，勾薄芡"},
    {"name": "菌菇汤", "cat": "汤", "kcal": (80, 130), "serving": "一碗约 300ml",
     "protein": 5, "carbs": 8, "fat": 4, "oil": "低油", "purine": "中",
     "light": "多种菌菇+姜片，不加浓汤宝"},
    {"name": "丝瓜蛋汤", "cat": "汤", "kcal": (90, 140), "serving": "一碗约 300ml",
     "protein": 7, "carbs": 5, "fat": 6, "oil": "低油", "purine": "低",
     "light": "丝瓜最后下锅，蛋液淋成蛋花"},

    # ---- 外卖（补充）----
    {"name": "麻辣香锅", "cat": "外卖", "kcal": (800, 1200), "serving": "一份约 600g",
     "protein": 30, "carbs": 60, "fat": 70, "oil": "重油", "purine": "高",
     "light": "选清汤或少油底料，多菜少丸子，不配米饭"},
    {"name": "腊味煲仔饭", "cat": "外卖", "kcal": (800, 1000), "serving": "一份约 550g",
     "protein": 28, "carbs": 95, "fat": 36, "oil": "重油", "purine": "中",
     "light": "腊味减半、吃饭焦不吃油，配一份青菜"},
    {"name": "石锅拌饭", "cat": "外卖", "kcal": (600, 800), "serving": "一份约 550g",
     "protein": 20, "carbs": 90, "fat": 22, "oil": "中油", "purine": "中",
     "light": "酱减半，多蔬菜，鸡蛋选水煮"},
    {"name": "咖喱鸡饭", "cat": "外卖", "kcal": (700, 900), "serving": "一份约 600g",
     "protein": 26, "carbs": 95, "fat": 26, "oil": "中油", "purine": "中",
     "light": "咖喱块含油含盐，用咖喱粉+少量椰浆"},
    {"name": "照烧鸡腿饭", "cat": "外卖", "kcal": (700, 950), "serving": "一份约 550g",
     "protein": 30, "carbs": 90, "fat": 28, "oil": "中油", "purine": "中",
     "light": "鸡腿去皮，照烧汁减半，饭少 1/3"},
    {"name": "卤肉饭", "cat": "外卖", "kcal": (750, 950), "serving": "一份约 500g",
     "protein": 25, "carbs": 90, "fat": 40, "oil": "重油", "purine": "中",
     "light": "卤肉选瘦，汁别全浇；加卤蛋和青菜"},
    {"name": "重庆小面", "cat": "外卖", "kcal": (500, 700), "serving": "一碗约 500g",
     "protein": 15, "carbs": 75, "fat": 28, "oil": "重油", "purine": "中",
     "light": "少辣油、加青菜和鸡蛋，汤别喝完"},
    {"name": "热干面", "cat": "外卖", "kcal": (550, 750), "serving": "一碗约 400g",
     "protein": 16, "carbs": 80, "fat": 30, "oil": "重油", "purine": "中",
     "light": "芝麻酱减半，加一份卤蛋和青菜"},
    {"name": "过桥米线", "cat": "外卖", "kcal": (600, 850), "serving": "一份约 700g",
     "protein": 25, "carbs": 90, "fat": 28, "oil": "中油", "purine": "中",
     "light": "汤上面的油花别喝，米线吃 2/3"},
    {"name": "鸡公煲", "cat": "外卖", "kcal": (700, 1000), "serving": "一份约 700g",
     "protein": 35, "carbs": 50, "fat": 50, "oil": "重油", "purine": "中",
     "light": "不泡饭、不喝汤，多要一份青菜"},
    {"name": "烤肉饭", "cat": "外卖", "kcal": (750, 950), "serving": "一份约 550g",
     "protein": 30, "carbs": 85, "fat": 35, "oil": "中油", "purine": "中",
     "light": "选瘦牛肉或鸡胸，酱少放，饭减 1/3"},
    {"name": "轻食鸡胸碗", "cat": "外卖", "kcal": (350, 480), "serving": "一份约 450g",
     "protein": 32, "carbs": 35, "fat": 12, "oil": "低油", "purine": "中",
     "light": "酱汁另装，糙米替代白米，蔬菜过半"},
    {"name": "砂锅粥（海鲜）", "cat": "外卖", "kcal": (350, 500), "serving": "一份约 500g",
     "protein": 18, "carbs": 70, "fat": 6, "oil": "低油", "purine": "高",
     "light": "粥升糖快，痛风人群避开海鲜款"},
    {"name": "火锅（清汤，一人份）", "cat": "外卖", "kcal": (600, 900), "serving": "一人份",
     "protein": 35, "carbs": 45, "fat": 45, "oil": "重油", "purine": "高",
     "light": "清汤锅+醋碟，多涮菜少涮丸，不喝汤"},

    # ---- 早餐 ----
    {"name": "豆浆油条", "cat": "早餐", "kcal": (400, 550), "serving": "一套",
     "protein": 10, "carbs": 55, "fat": 22, "oil": "重油", "purine": "中",
     "light": "油条换全麦馒头或鸡蛋，豆浆无糖"},
    {"name": "小笼包（8 个）", "cat": "早餐", "kcal": (400, 550), "serving": "8 个约 240g",
     "protein": 16, "carbs": 45, "fat": 20, "oil": "中油", "purine": "中",
     "light": "配一份蔬菜或豆浆，别配甜豆浆"},
    {"name": "白粥咸菜", "cat": "早餐", "kcal": (150, 220), "serving": "一套",
     "protein": 4, "carbs": 35, "fat": 1, "oil": "低油", "purine": "低",
     "light": "加一个鸡蛋和一份青菜，咸菜减量；控糖人群换杂粮粥"},
    {"name": "鸡蛋灌饼", "cat": "早餐", "kcal": (450, 600), "serving": "一个约 220g",
     "protein": 16, "carbs": 50, "fat": 28, "oil": "重油", "purine": "低",
     "light": "少刷酱、不加火腿肠，配无糖豆浆"},
    {"name": "肠粉", "cat": "早餐", "kcal": (250, 350), "serving": "一份约 250g",
     "protein": 12, "carbs": 40, "fat": 6, "oil": "低油", "purine": "中",
     "light": "选蛋肠或牛肉肠，酱油少淋"},
    {"name": "糯米鸡", "cat": "早餐", "kcal": (350, 450), "serving": "一个约 200g",
     "protein": 12, "carbs": 55, "fat": 12, "oil": "中油", "purine": "中",
     "light": "糯米难消化，胃不好的人少吃"},
    {"name": "茶叶蛋（2 个）", "cat": "早餐", "kcal": (140, 160), "serving": "2 个约 100g",
     "protein": 13, "carbs": 2, "fat": 10, "oil": "低油", "purine": "低",
     "light": "优质蛋白，比火腿肠好"},
    {"name": "燕麦牛奶碗", "cat": "早餐", "kcal": (300, 380), "serving": "一碗约 350g",
     "protein": 14, "carbs": 45, "fat": 9, "oil": "低油", "purine": "中",
     "light": "燕麦 40g+牛奶 250ml+莓果，不加糖"},
    {"name": "全麦三明治", "cat": "早餐", "kcal": (300, 400), "serving": "一个约 200g",
     "protein": 18, "carbs": 35, "fat": 12, "oil": "低油", "purine": "中",
     "light": "不加沙拉酱，用鸡蛋+生菜+番茄"},

    # ---- 凉菜 ----
    {"name": "皮蛋豆腐", "cat": "凉菜", "kcal": (180, 250), "serving": "一份约 250g",
     "protein": 14, "carbs": 6, "fat": 12, "oil": "低油", "purine": "中",
     "light": "皮蛋 1 个足够，酱油少放"},
    {"name": "夫妻肺片", "cat": "凉菜", "kcal": (350, 480), "serving": "一份约 200g",
     "protein": 20, "carbs": 8, "fat": 30, "oil": "重油", "purine": "高",
     "light": "红油减半，痛风人群避免（内脏）"},
    {"name": "口水鸡（凉菜）", "cat": "凉菜", "kcal": (300, 400), "serving": "一份约 250g",
     "protein": 26, "carbs": 8, "fat": 22, "oil": "中油", "purine": "中",
     "light": "去皮，红油用鸡汤冲开"},
    {"name": "凉拌三丝", "cat": "凉菜", "kcal": (90, 140), "serving": "一份约 250g",
     "protein": 4, "carbs": 12, "fat": 5, "oil": "低油", "purine": "低",
     "light": "粉丝减半，用醋和蒜提味"},
    {"name": "卤牛肉", "cat": "凉菜", "kcal": (180, 240), "serving": "一份约 100g",
     "protein": 26, "carbs": 3, "fat": 8, "oil": "低油", "purine": "中",
     "light": "选牛腱，卤汁含盐，切薄片配蔬菜"},
    {"name": "拍黄瓜", "cat": "凉菜", "kcal": (60, 100), "serving": "一份约 200g",
     "protein": 2, "carbs": 5, "fat": 5, "oil": "低油", "purine": "低",
     "light": "蒜+醋+3g 香油，不放麻酱"},

    # ---- 甜品 ----
    {"name": "双皮奶", "cat": "甜品", "kcal": (250, 350), "serving": "一碗约 200g",
     "protein": 8, "carbs": 30, "fat": 14, "oil": "低油", "purine": "低",
     "light": "糖减半，用代糖；偶尔吃一次"},
    {"name": "杨枝甘露", "cat": "甜品", "kcal": (300, 420), "serving": "一碗约 250g",
     "protein": 4, "carbs": 55, "fat": 12, "oil": "低油", "purine": "低",
     "light": "椰浆换牛奶，西柚多放"},
    {"name": "芋圆甜品", "cat": "甜品", "kcal": (300, 450), "serving": "一碗约 300g",
     "protein": 3, "carbs": 70, "fat": 8, "oil": "低油", "purine": "低",
     "light": "芋圆是淀粉+糖，一周一次"},
    {"name": "豆沙包", "cat": "甜品", "kcal": (230, 280), "serving": "一个约 90g",
     "protein": 6, "carbs": 45, "fat": 4, "oil": "低油", "purine": "低",
     "light": "当主食算，配无糖豆浆"},
    {"name": "蛋挞", "cat": "甜品", "kcal": (200, 260), "serving": "一个约 60g",
     "protein": 4, "carbs": 22, "fat": 14, "oil": "中油", "purine": "低",
     "light": "挞皮是起酥油，一次一个封顶"},
]

# 每日基准（《中国居民膳食指南（2022）》）
DAILY_LIMITS = {
    "salt_g": 5,
    "oil_g": "25–30",
    "added_sugar_g": 50,
    "added_sugar_ideal_g": 25,
    "vegetables_g": "300–500",
    "fruit_g": "200–350",
    "whole_grain_g": "50–150",
}


def _name_tag(name: str) -> str:
    """「小笼包（8 个）」→「小笼包」，否则用户问「小笼包热量」匹配不上标签。"""
    cleaned = re.sub(r"[（(].*?[)）]", "", name or "").strip()
    return cleaned or (name or "")


def _food_line(food: Dict[str, Any]) -> str:
    note = f"（{food['note']}）" if food.get("note") else ""
    return (
        f"{food['name']} 每 100g 约 {food['kcal']} kcal、"
        f"蛋白 {food['protein']}g、碳水 {food['carbs']}g、脂肪 {food['fat']}g{note}"
    )


def _dish_line(dish: Dict[str, Any]) -> str:
    low, high = dish["kcal"]
    return (
        f"{dish['name']}（{dish['serving']}）约 {low}–{high} kcal，"
        f"蛋白约 {dish['protein']}g、碳水约 {dish['carbs']}g、脂肪约 {dish['fat']}g，"
        f"{dish['oil']}；减脂做法：{dish['light']}"
    )


def food_docs() -> List[Dict[str, Any]]:
    """把食材与菜品压成 RAG 知识条目。"""
    docs: List[Dict[str, Any]] = []

    groups = {
        "主食": ["热量", "卡路里", "碳水", "米饭", "面条", "主食", "粥", "馒头", "燕麦", "玉米", "红薯"],
        "蛋白质": ["热量", "蛋白质", "鸡胸", "鸡蛋", "牛肉", "鱼", "虾", "豆腐", "牛奶", "嘌呤", "增肌"],
        "蔬菜": ["热量", "蔬菜", "膳食纤维", "西兰花", "菠菜", "冬瓜", "茄子", "嘌呤"],
        "水果": ["热量", "水果", "糖分", "苹果", "香蕉", "蓝莓", "控糖"],
        "坚果": ["热量", "坚果", "脂肪", "核桃", "花生", "油"],
        "油脂": ["油", "脂肪", "热量", "烹调油", "橄榄油", "控油"],
        "饮料": ["饮料", "糖", "热量", "奶茶", "可乐", "啤酒", "嘌呤"],
        "零食": ["零食", "热量", "糖", "薯片", "巧克力", "蛋糕"],
    }
    for cat, tags in groups.items():
        items = [f for f in FOODS if f["cat"] == cat]
        if not items:
            continue
        docs.append(
            {
                "category": "食物营养",
                "title": f"常见{cat}营养表（每 100g）",
                "content": "；".join(_food_line(f) for f in items) + "。",
                "tags": tags + [_name_tag(f["name"]) for f in items],
            }
        )

    # 菜品按类分条；单条超过 CHUNK 条就拆成多条，避免一条知识过长挤占 prompt
    chunk_size = 14
    for cat, tags in {
        "家常菜": ["家常菜", "热量", "做法", "少油", "下饭", "热量多少", "炒菜"],
        "汤": ["汤", "热量", "盐", "嘌呤", "做法", "喝汤"],
        "外卖": ["外卖", "点餐", "热量", "便当", "快餐", "减脂", "热量多少", "点什么"],
        "早餐": ["早餐", "早点", "热量", "豆浆", "包子"],
        "凉菜": ["凉菜", "凉拌", "热量", "下酒", "开胃"],
        "甜品": ["甜品", "糖", "热量", "奶茶", "蛋糕", "解馋"],
    }.items():
        items = [d for d in DISHES if d["cat"] == cat]
        if not items:
            continue
        total = (len(items) + chunk_size - 1) // chunk_size
        for index in range(total):
            chunk = items[index * chunk_size:(index + 1) * chunk_size]
            suffix = f"（{index + 1}/{total}）" if total > 1 else ""
            docs.append(
                {
                    "category": "菜品热量",
                    "title": f"常见{cat}热量区间与减脂做法{suffix}",
                    "content": "；".join(_dish_line(d) for d in chunk) + "。",
                    "tags": tags + [_name_tag(d["name"]) for d in chunk],
                }
            )

    docs.append(
        {
            "category": "膳食准则",
            "title": "每日油盐糖与蔬果推荐量（膳食指南 2022）",
            "content": (
                "成年人每天食盐不超过 5g、烹调油 25–30g、添加糖不超过 50g（最好 25g 以下）；"
                "蔬菜 300–500g（深色蔬菜占一半以上）、水果 200–350g、全谷物和杂豆 50–150g。"
                "外卖一餐的钠常常就超过全天上限，点餐时优先少油少盐的蒸煮白灼类。"
            ),
            "tags": ["盐", "油", "糖", "每日", "推荐量", "膳食指南", "上限", "钠"],
        }
    )
    return docs
