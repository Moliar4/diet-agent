# diet-agent · 前端

「懂你的体检报告，更懂你的中国胃」—— 饮食规划助手的前端应用。

技术栈：Vue 3 + Vite 6 + Element Plus + Pinia + Vue Router + ECharts + Axios。

## 快速开始

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173
npm run build    # 生产构建（CI 使用）
```

后端未就绪时默认走**内置 Mock**，无需启动任何服务即可完整演示。演示账号：

- Mock 模式：`testuser / password123`（登录页已预填）
- 真实后端模式：`demo / demo123`（后端首次启动自动创建）

## Mock 与真实后端切换

环境变量见 `.env.example`：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `VITE_API_BASE_URL` | `/api` | 请求前缀，开发环境经 Vite 代理转发到 `http://localhost:8000` |
| `VITE_USE_MOCK` | `true` | `false` 时走真实后端 |

切换真实后端：

```bash
cp .env.example .env.local
# 编辑 .env.local，写入 VITE_USE_MOCK=false
```

> `.env.local` 已被 `.gitignore` 忽略。**严禁把含真实密钥的 `.env` 文件提交到 GitHub**，只提交 `.env.example` 模板。

## 目录结构

```
frontend/
├── index.html
├── vite.config.js          # /api 代理到 localhost:8000
├── .env.example
├── design-demos/           # 早期三套视觉风格预览（纯静态 HTML）
└── src/
    ├── main.js             # 挂载 Element Plus（中文）、图标、Pinia、Router
    ├── api/
    │   ├── request.js      # Axios 实例 + Mock 路由 + { code, message, data } 解包
    │   ├── auth.js / user.js / plan.js / chat.js
    │   ├── reference.js    # 10.pdf 接口：用户 / 体征 / 偏好 / 食谱 / Agent
    │   └── mock/index.js   # 按 docs/api_contract.md 实现的完整 Mock
    ├── components/
    │   ├── AppLayout.vue   # 侧边栏 + 顶栏
    │   ├── PortionSelector.vue  # 份量系数选择弹窗（0.6 / 1.0 / 1.4）
    │   ├── ExerciseCard.vue     # 运动等价交换多选卡片
    │   ├── WeightPanel.vue      # 当前 / 目标体重手动记录面板
    │   ├── CalorieRing.vue      # 热量仪表盘（ECharts）
    │   ├── MacroChart.vue       # 三大营养素条形图（ECharts）
    │   └── StatTile.vue
    ├── views/
    │   ├── Login.vue / Register.vue
    │   ├── Dashboard.vue   # 今日概览：热量环、营养、今日三餐、体重目标、快捷入口
    │   ├── MealPlans.vue   # 食谱列表：历史方案 + 生成新食谱
    │   ├── MealPlanDetail.vue # 食谱详情：7 天三餐，每餐 3 个推荐，可切换
    │   ├── Consult.vue     # AI 营养师：体检解读 + RAG 问答 + 图文餐食分析 + 运动打卡
    │   ├── Plan.vue        # 旧版一周计划（/plan 已重定向到 /meal-plans，保留代码）
    │   ├── Review.vue      # 核心模块 3：每日热量收支复盘
    │   ├── Chat.vue        # 旧版图文对话（已合并到 Consult，/chat 重定向，保留代码）
    │   ├── HealthReport.vue# 体征库：血糖/血压/尿酸/胆固醇
    │   ├── Preferences.vue # 菜系、口味、过敏、膝伤
    │   └── NotFound.vue
    ├── router/index.js     # 登录守卫 + 页面标题
    ├── stores/user.js      # token / user_id / 用户名（localStorage 持久化）
    ├── utils/dailyLog.js   # 当日运动打卡与拍照饮食的本地记录（复盘页使用）
    └── assets/styles/theme.css  # 清新健康绿设计变量
```

## 页面与接口对应

| 页面 | 接口 |
|---|---|
| 登录 / 注册 | `POST /api/auth/login`、`POST /api/auth/register` |
| 今日概览 | `GET /api/plan/latest`、`GET /api/users/{user_id}`、`PUT /api/users/{user_id}` |
| 智能食谱列表 | `GET /api/meal-plans/{user_id}`、`POST /api/meal-plans/generate/{user_id}` |
| 食谱详情 | `GET /api/meal-plans/detail/{plan_id}` |
| AI 营养师 | `POST /api/agent/analyze/{user_id}`、`POST /api/agent/chat/{user_id}`、`POST /api/chat/analyze`（multipart：`image`、`text`、`portion_factor`）、`POST /api/chat/exercise-log` |
| 每日复盘 | `GET /api/plan/latest`、`GET /api/users/{user_id}`；拍照与运动打卡读取本地记录 |
| 体征库 | `POST /api/user/health-report`、`POST /api/user/health-report/upload`（multipart：`file`） |
| 口味偏好 | `POST /api/user/preferences` |

接口字段与返回结构以根目录 `docs/api_contract.md` 为准。

## 核心交互说明

1. **份量系数**：上传图片或输入文字后点击「分析这顿饭」，弹出份量选择卡片（小份 / 半份 ×0.6、标准份 ×1.0、大份 / 加量 ×1.4），确认后随图片一起以 multipart 提交；结果卡片展示识别菜名、基准 / 折算热量、三大营养素，并按 ±15% 给出「热量区间」，避免精确克重带来的数字焦虑；分析成功后该餐计入当日「额外记录」，概览与复盘同步更新。
2. **运动等价交换**：当本次摄入导致当日超标时，结果卡片内出现运动方案卡片（慢跑 / 开合跳 / 快走），单选后「确认打卡」，调用 `POST /api/chat/exercise-log`，同时写入当日本地打卡记录。
3. **体重目标**：今日概览手动填写「当前体重 / 目标体重」，保存时调用 `PUT /api/users/{user_id}` 写入云端，并同步更新本地缓存；概览与复盘页展示当前值与目标差值。
4. **每日复盘**：结合当日饮食计划与运动打卡，给出「摄入 / 活动消耗 / 可用额度 / 今日结余」，并用非审判式文案给出方向性结论与明日建议。
5. **报告上传识别**：体征库支持拖拽 / 选择 JPG、PNG、PDF（≤10MB），手机端可调起相机拍照；上传后调用 `POST /api/user/health-report/upload`，识别结果自动回填五项指标，用户核对后再保存。图片与 PDF 不做前端解析，识别能力由后端提供。
6. **食谱列表与详情**：列表页展示历史方案与营养目标，点击进入详情；详情按周一至周日切换，每天三餐各给 3 个推荐，点击任意备选会实时重算当日热量，默认选中第 1 个推荐。后端返回的 `shopping_list` 会在详情页底部按类别展示，便于按 7 天用量采购。
7. **AI 营养师（图文合一）**：页面打开自动调用 `POST /api/agent/analyze/{user_id}` 解读最近体检，异常指标以标签展示；纯文字提问调用 `POST /api/agent/chat/{user_id}`，回答会附带命中的知识库来源；上传餐食图片后选择份量，调用 `POST /api/chat/analyze`，返回识别菜名、热量、营养素和运动兑换方案，并可 `POST /api/chat/exercise-log` 打卡。文字问答与图片分析共用后端同一个 `LLM_API_KEY`。接口响应中的 `agent.engine` 会标明当前是 `langgraph` 还是 `sequential`，`agent.used_llm` 标明是否真正调用大模型。

## 设计说明

- 视觉方向：清新健康绿（主色 `#0f9d6e`，背景 `#f2f8f5`，大圆角卡片）。
- 设计令牌集中在 `src/assets/styles/theme.css`，组件内均使用 CSS 变量。
- 响应式：≥1100px 双栏看板，≤900px 侧边栏转为顶部导航，≤640px 单列布局。

`design-demos/` 为选型阶段的三套静态视觉稿，仅作留档，不参与构建。
