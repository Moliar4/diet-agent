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
*   **说明**：前端通过表单或直接填写指标提交（简化版，不处理PDF解析）。
*   **请求体**：
    ```json
    {
      "blood_glucose": 5.8,      // 血糖 (mmol/L)
      "systolic_bp": 130,        // 收缩压 (mmHg)
      "diastolic_bp": 85,        // 舒张压 (mmHg)
      "uric_acid": 420,          // 尿酸 (μmol/L)
      "cholesterol": 5.2,        // 胆固醇 (mmol/L)
      "goals": "减脂"            // 健康目标
    }
    ```
*   **响应体**：`data` 为 null，提示保存成功。

### 3.2 设置口味偏好与禁忌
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
      "duration": "30分钟"
    }
    ```
*   **响应体**：`data` 为 null。提示打卡成功，触发后端动态修改明日计划。

---

## 6. 物联网设备同步模块 (IoT)

### 6.1 接收设备静默推送
*   **路径**：`POST /api/iot/sync`
*   **说明**：模拟手环/体脂秤通过 Webhook 推送数据给后端，无需用户手动输入。
*   **请求体**：
    ```json
    {
      "device_type": "scale",    // 设备类型：scale(体脂秤), band(手环)
      "weight": 65.5,            // 体重 (kg)
      "steps": 8500              // 今日步数
    }
    ```
*   **响应体**：`data` 为 null。

### 6.2 获取今日IoT看板数据
*   **路径**：`GET /api/iot/today`
*   **响应体**：
    ```json
    {
      "code": 200,
      "message": "success",
      "data": {
        "weight": 65.5,
        "steps": 8500,
        "last_sync_time": "2023-10-24 08:00:00"
      }
    }
    ```
```

