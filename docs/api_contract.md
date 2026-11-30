```markdown
# API 接口契约文档 (v1.0)

## 1. 全局规范
*   **基础路径**：`/api`
*   **数据格式**：请求和响应均为 `application/json`（上传文件除外）。
*   **统一响应结构**：
    ```json
    {
      "code": 200,          // 状态码：200成功，400参数错误，401未授权，500服务器异常
      "message": "success", // 提示信息
      "data": {}            // 实际返回的数据（对象或数组）
    }
    ```
*   **认证方式**：需要登录的接口必须在 Header 中携带 `Authorization: Bearer <token>`。

---

## 2. 认证模块 (Auth)

### 2.1 用户注册
*   **路径**：`POST /api/auth/register`
*   **请求体**：
    ```json
    {
      "username": "testuser",
      "password": "password123",
      "email": "test@example.com"
    }
    ```
*   **响应体**：`data` 为 null，提示注册成功。

### 2.2 用户登录
*   **路径**：`POST /api/auth/login`
*   **请求体**：
    ```json
    {
      "username": "testuser",
      "password": "password123"
    }
    ```
*   **响应体**：
    ```json
    {
      "code": 200,
      "message": "登录成功",
      "data": {
        "token": "eyJhbGciOiJIUz...",
        "user_id": 1
      }
    }
    ```

---

## 3. 用户画像模块 (User Profile)

### 3.1 上传/更新体检指标
*   **路径**：`POST /api/user/health-report`
*   **说明**：前端通过表单直接填写指标提交；也可先调用 3.2 上传报告自动识别，用户核对后再调用本接口保存。五项指标均为**选填**，报告中未包含的项可以留空（传 `null`），留空项不保存数值；`goals` 为必填。
*   **请求体**：
    ```json
    {
      "blood_glucose": 5.8,      // 血糖 (mmol/L)，选填，可为 null
      "systolic_bp": 130,        // 收缩压 (mmHg)，选填，可为 null
      "diastolic_bp": 85,        // 舒张压 (mmHg)，选填，可为 null
      "uric_acid": 420,          // 尿酸 (μmol/L)，选填，可为 null
      "cholesterol": 5.2,        // 胆固醇 (mmol/L)，选填，可为 null
      "goals": "减脂"            // 健康目标，必填
    }
    ```
*   **响应体**：`data` 为 null，提示保存成功。

### 3.2 上传体检报告并识别指标
*   **路径**：`POST /api/user/health-report/upload`
*   **请求格式**：`multipart/form-data`
*   **请求参数**：
    *   `file`: 报告文件 (File)，支持 JPG / PNG / WEBP / PDF 检验单，单个文件不超过 10MB
*   **说明**：后端对有文字层的 PDF 先抽取文字解析；对图片和扫描版 PDF（逐页渲染）调用视觉模型（`VISION_MODEL`，复用 `LLM_API_KEY`），按固定 JSON 提取指标并做范围校验，返回结构化指标；前端仅负责回填表单，用户核对后再调用 3.1 保存。仅支持血常规 / 生化 / 尿常规检验单，CT、核磁、B 超影像无法识别。
*   **响应体**：
    ```json
    {
      "code": 200,
      "message": "报告识别完成",
      "data": {
        "report_id": 12,
        "file_name": "2026体检报告.pdf",
        "file_type": "pdf",
        "extracted": {
          "blood_glucose": 6.1,
          "systolic_bp": 138,
          "diastolic_bp": 88,
          "uric_acid": 445,
          "cholesterol": 5.6
        },
        "recognized_fields": ["血糖", "收缩压", "舒张压", "尿酸", "总胆固醇"],
        "summary": "已从 PDF 中识别 5 项指标，请核对后保存"
      }
    }
    ```
*   **识别失败**：`code=400`，`message` 为“未检测到常规检验单指标，请确认上传的是血常规 / 生化 / 尿常规检验单（CT、核磁、B 超影像无法识别）”，前端提示用户重新上传或手动填写。

### 3.3 设置口味偏好与禁忌
*   **路径**：`POST /api/user/preferences`
*   **请求体**：
    ```json
    {
      "cuisines": ["川菜", "粤菜"],       // 偏好菜系
      "flavors": ["微辣", "清淡"],        // 口味偏好
      "allergies": ["花生", "海鲜"],      // 过敏/忌口
      "knee_injury": true                // 身体禁忌（用于过滤运动）
    }
    ```
*   **响应体**：`data` 为 null，提示保存成功。

### 3.4 更新体重资料
*   **路径**：`PUT /api/users/{user_id}`
*   **说明**：今日概览的「当前体重 / 目标体重」手动保存；仅更新传入字段，未传字段保持不变，用户只能修改自己的资料。
*   **请求头**：`Authorization: Bearer <token>`
*   **请求体**：
    ```json
    {
      "weight_kg": 62.0,          // 当前体重 (kg)，选填
      "target_weight_kg": 58.0    // 目标体重 (kg)，选填
    }
    ```
*   **响应体**：
    ```json
    {
      "code": 200,
      "message": "资料已更新",
      "data": {
        "id": 1,
        "username": "demo",
        "weight_kg": 62.0,
        "target_weight_kg": 58.0,
        "bmi": 22.8
      }
    }
    ```
*   **获取资料**：`GET /api/users/{user_id}` 返回同样的用户结构，包含 `weight_kg`、`target_weight_kg` 和 `bmi`。

---

## 4. 智能计划模块 (Plan)

### 4.1 生成个性化周计划
*   **路径**：`POST /api/plan/generate`
*   **说明**：前端点击“生成计划”触发，后端调用 LangGraph Agent。
*   **请求体**：无（后端自动从数据库读取该用户的体征和偏好）。
*   **响应体**：
    ```json
    {
      "code": 200,
      "message": "计划生成成功",
      "data": {
        "plan_id": 101,
        "week_start": "2023-10-23",
        "summary": "本周目标热量1400kcal/天，高蛋白低GI...",
        "days": [
          {
            "day": "周一",
            "meals": [
              {
                "meal_type": "午餐",
                "dish_name": "少油版麻婆豆腐",
                "calories": 450,
                "protein": 25,
                "carbs": 30,
                "fat": 20
              }
            ]
          }
        ]
      }
    }
    ```

### 4.2 获取最新计划
*   **路径**：`GET /api/plan/latest`
*   **响应体**：同上。

---

## 5. 多模态对话与运动推荐模块 (Chat & Action) 🔥核心

> 前端已将本模块与 AI 营养师合并到同一个 `/consult` 页面：纯文字走 `/api/agent/chat`，带图片走 `/api/chat/analyze`。配置 `VISION_MODEL` 后，菜名识别和 `agent_reply` 都会复用同一个 `LLM_API_KEY`；未配置视觉模型时回退到内置菜品规则。

### 5.1 拍照对话与营养分析
*   **路径**：`POST /api/chat/analyze`
*   **请求格式**：`multipart/form-data` (因为包含图片)
*   **请求参数**：
    *   `image`: 图片文件 (File)
    *   `text`: 用户吐槽文本 (String, 如 "这菜好油啊")
    *   `portion_factor`: 份量系数 (Float, 前端弹窗让用户选：0.6/1.0/1.4)
*   **响应体**：
    ```json
    {
      "code": 200,
      "message": "分析完成",
      "data": {
        "recognized_dish": "红烧肉",          // 视觉识别出的菜名
        "base_calories": 500,                 // 基准热量
        "final_calories": 575,                // 结合系数和文本调整后的最终热量
        "macros": {
          "protein": 15,
          "carbs": 10,
          "fat": 45
        },
        "is_over_budget": true,               // 是否超出今日计划热量
        "agent_reply": "这顿红烧肉热量较高，且脂肪超标。今天剩余热量额度已不足哦。",
        "exercise_recommendations": [         // 超标时触发的等价运动选项
          {
            "id": 1,
            "name": "慢跑",
            "duration": "30分钟",
            "calories_burn": 200
          },
          {
            "id": 2,
            "name": "开合跳",
            "duration": "100个",
            "calories_burn": 200
          }
        ]
      }
    }
    ```

### 5.2 用户选择运动方案（打卡）
*   **路径**：`POST /api/chat/exercise-log`
*   **说明**：用户在界面上点击了推荐的某个运动卡片。
*   **请求体**：
    ```json
    {
      "exercise_id": 1,
      "duration": "45分钟",
      "name": "慢跑",
      "calories_burn": 300
    }
    ```
    `name` 与 `calories_burn` 可选；不传时后端按 `exercise_id` 使用预设值。
*   **响应体**：`data` 为 null。提示打卡成功，已计入今日复盘。

### 5.3 获取运动预设
*   **路径**：`GET /api/chat/exercises`
*   **说明**：食谱详情页的运动回补区使用；返回可调单位、默认数量和每单位消耗。
*   **响应体**：
    ```json
    {
      "code": 200,
      "message": "success",
      "data": [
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
          "high_impact": true
        }
      ]
    }
    ```

---

## 6. 10.pdf 复现接口（FastAPI）

以下接口与第 3–5 节的兼容接口并存，后端实现位于 `backend/routers/`，统一返回 `{ code, message, data }`。

### 6.1 用户与体征

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/users/` | 创建用户 |
| GET | `/api/users/{user_id}` | 获取用户资料（含 BMI） |
| PUT | `/api/users/{user_id}` | 更新用户资料 |
| POST | `/api/health/{user_id}` | 保存体检报告（完整字段） |
| GET | `/api/health/{user_id}` | 获取最新体检报告 |
| GET | `/api/health/{user_id}/history` | 体检报告历史 |
| GET | `/api/preferences/{user_id}` | 获取口味偏好 |
| POST / PUT | `/api/preferences/{user_id}` | 保存口味偏好 |

### 6.2 智能食谱

*   **生成**：`POST /api/meal-plans/generate/{user_id}`，请求体可选 `{ "plan_name": "一周轻食计划" }`
*   **列表**：`GET /api/meal-plans/{user_id}`
*   **详情**：`GET /api/meal-plans/detail/{plan_id}`
*   **删除**：`DELETE /api/meal-plans/detail/{plan_id}`

详情中的每一天包含三餐，每餐提供 **3 个可替换推荐**：

```json
{
  "id": 1,
  "title": "AI 智能周食谱",
  "health_summary": {
    "issues": ["高血糖", "高尿酸"],
    "summary": "结合最近一次体检，已规避相关风险食物，并优先低盐 / 低 GI 选项。"
  },
  "nutrition_goals": {
    "daily_calories": 1400,
    "protein_g": 81,
    "carbs_g": 181,
    "fat_g": 39
  },
  "days": [
    {
      "day": "周一",
      "meals": [
        {
          "meal_type": "早餐",
          "options": [
            {
              "dish_name": "燕麦牛奶 + 水煮蛋",
              "calories": 358,
              "protein": 18,
              "carbs": 42,
              "fat": 9,
              "tags": ["低GI"],
              "items": [
                { "name": "燕麦片", "grams": 40, "calories": 151 },
                { "name": "牛奶", "grams": 250, "calories": 135 },
                { "name": "鸡蛋", "grams": 50, "calories": 72 }
              ]
            },
            { "dish_name": "全麦三明治 + 无糖豆浆", "calories": 310, "protein": 16, "carbs": 44, "fat": 8, "tags": ["低GI"] },
            { "dish_name": "紫薯 + 无糖酸奶 + 坚果", "calories": 330, "protein": 14, "carbs": 45, "fat": 11, "tags": ["低GI"] }
          ]
        }
      ]
    }
  ],
  "shopping_list": [
    {
      "category": "蛋白质",
      "items": [
        { "name": "鸡胸肉", "amount": "约 5 份" },
        { "name": "鸡蛋", "amount": "约 7 份" }
      ]
    }
  ]
}
```

每个 `option` 的 `items` 为食材明细（`name / grams / calories`），`items` 热量之和等于该选项的 `calories`。旧计划没有 `items` 时，后端会在详情接口按菜名动态补齐，不写回数据库。

`shopping_list` 由 Agent 在生成食谱时一并产出；未配置大模型时，后端会从 7 天菜名中提取高频食材生成规则版清单。

### 6.3 AI 营养师

*   **问答**：`POST /api/agent/chat/{user_id}`，请求体 `{ "message": "尿酸高能不能吃虾" }`
    *   响应 `data`：`{ "reply": "...", "answer": "...", "sources": ["高尿酸饮食建议"], "issues": ["高尿酸"], "agent": { "engine": "langgraph | sequential", "used_llm": true } }`
*   **体检解读**：`POST /api/agent/analyze/{user_id}`
    *   响应 `data`：`{ "analysis": "...", "issues": ["高血糖", "高尿酸"], "report": { ... }, "sources": [...], "agent": { ... } }`
*   **运行状态**：`GET /api/agent/status`
    *   响应 `data`：`{ "langgraph_available": false, "llm_configured": false, "embedding_configured": false, "vision_model": null, "ocr_configured": false, "vector_store": "keyword" }`

Agent 工作流位于根目录 `agent/`（状态 → 请求分类 → RAG → Prompt → LLM → 结构化输出 → 回退）。未配置 `LLM_API_KEY` 时，后端使用内置知识库做关键词检索并返回可复现的规则回答；配置后自动切到大模型。未安装 LangGraph 时使用相同节点顺序的顺序执行器，安装 `requirements-agent.txt` 后自动启用 `StateGraph`。
```
