# 多源异构数据采集清单

> 本文档梳理项目的数据采集通道、各源的结构特征与融合点，供项目报告与答辩直接引用。

## 一、数据源总览（5 种异构数据源）

| # | 数据源 | 数据类型 | 采集方式 | 入库路径 |
|---|--------|----------|----------|----------|
| 1 | 体检报告照片/PDF | **图像（非结构化）** | 用户上传 → PaddleOCR / 视觉大模型（glm-4v-flash）双通路抽取 14 项指标 | `health_reports` 表 |
| 2 | AI 咨询对话 | **文本（非结构化）** | 用户自由对话 → 从中抽取饮食偏好与健康诉求 | `chat` 记录 + `taste_preferences` |
| 3 | 用户资料表单 | **结构化** | 前端表单录入（身高体重/健康目标/口味勾选） | `users` / `taste_preferences` |
| 4 | 体重与运动日志 | **时序** | 按时间累积的多次记录，看趋势、算变化 | `users.target_weight_kg` / `exercise_logs` |
| 5 | 和风天气 API | **实时 API（半结构化 JSON）** | 服务端定时拉取实时天气 → 融合为运动建议 | 无需落库，实时透出 |
| 6 | 《中国食物成分表》数据集 | **批量数据集（CSV）** | 公开营养资料整理为 `backend/data/food_composition.csv` → 幂等脚本批量导入 | `food_portions` 表 |

> 另：内置营养知识库（八大菜系低脂做法、运动 MET 当量表、慢病饮食宜忌等 63 条 RAG 语料）系人工调研整理公开菜谱/营养资料构建，随代码发布、启动时自动入库，作为检索类知识源。

## 二、融合点（"融合合理"的证据）

| 融合场景 | 参与的数据源 | 融合逻辑 |
|----------|--------------|----------|
| **AI 周食谱生成** | ①图像抽取的体检指标 + ③表单资料(BMI/目标) + ②对话口味偏好 + 知识库 RAG | 多源约束共同作用：健康指标限定食材范围，口味偏好过滤菜系，知识库提供低脂做法与具象化份量 |
| **运动建议**（`GET /api/weather/sports-advice`） | ⑤实时天气 + 知识库运动 MET 数据 | 降水/大风/高低温 → 决定推荐户外项目（快走/骑行）还是室内项目（力量/有氧操） |
| **每日复盘** | ④体重时序 + ④运动日志 + ③健康目标 | 对照目标体重计算差值，结合运动消耗给出评价 |
| **份量具象化** | ⑥成分数据集 + 种子分量库 | 「一掌心三文鱼 ≈ 100g ≈ 139 kcal」由数据集的每 100g 成分按视觉单位换算得出 |

## 三、关键实现位置

| 通道 | 代码位置 | 对外接口 |
|------|----------|----------|
| 图像采集 | `backend/core/ocr_service.py`、`backend/core/ocr_client.py` | `POST /api/health/upload` |
| API 采集 | `backend/core/weather_service.py`、`backend/routers/weather.py` | `GET /api/weather/sports-advice` |
| 数据集采集 | `backend/data/food_composition.csv` + `backend/scripts/import_food_composition.py` | 脚本幂等导入，`GET /api/portions` 可查 |
| 知识库采集 | `backend/knowledge_base/*`（菜系/运动/疾病/营养/分量五模块） | RAG 检索 + `nutrition_knowledge` 表 |

## 四、数据集采集使用说明

```bash
# 本机或服务器容器内执行（幂等，可重复跑）
python backend/scripts/import_food_composition.py
# 服务器容器内：
docker exec diet-backend python backend/scripts/import_food_composition.py
```

- 数据口径：《中国食物成分表（第 6 版）》公开资料整理，每 100g 可食部成分 → 按视觉单位换算克重与营养值
- 幂等策略：按 food_name 去重跳过，不覆盖人工维护的种子数据；重复执行无副作用
- 导入后 `food_portions` 由 45 条种子扩充至 100+ 条，份量引擎与 `/api/portions` 即时生效

## 五、天气 API 配置

1. https://dev.qweather.com 免费注册 → 控制台创建 Key
2. 配置环境变量（本机 `backend/.env` / 服务器 `/opt/diet-agent/.env`）：

```bash
WEATHER_API_KEY=你的和风Key
WEATHER_LOCATION=116.41,39.92   # 经度,纬度，默认北京
```

3. 未配置 Key 时接口返回 `available=false` 与原因说明，前端可据此隐藏天气卡片，不影响其他功能
