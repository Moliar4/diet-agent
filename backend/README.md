# 后端服务（FastAPI）

按 `10、Agent项目-智能饮食规划助手.pdf` 的结构复现：`core`（配置、模型、RAG、食谱生成）+ `routers`（按业务拆分）+ 根目录 `agent/`（LangGraph 工作流、Prompt、知识库索引）。

默认使用 SQLite，无需 MySQL 和大模型 Key 即可完整跑通；配置 `LLM_API_KEY` 后自动切换到大模型回答。Agent 工作流在未安装 LangGraph 时会使用相同节点顺序的顺序执行器，安装可选依赖后自动启用 `StateGraph`。

## 启动

在项目根目录 `diet-agent/` 下执行：

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

- 接口文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/api/ping

首次启动会自动建表并写入演示数据：

| 账号 | 密码 |
|---|---|
| `demo` | `demo123` |

## 前端联调

在 `frontend/.env.local` 中关闭 Mock：

```env
VITE_USE_MOCK=false
```

Vite 已配置 `/api` 代理到 `http://localhost:8000`，直接访问 http://localhost:5173 即可。

## 配置

复制 `backend/.env.example` 为 `backend/.env` 后修改。**不要提交含真实密钥的 `.env`。**

- `DATABASE_URL`：默认 `sqlite:///./diet_agent.db`。切换 MySQL 时安装 `pymysql` 并改为 `mysql+pymysql://...`。
- `SECRET_KEY`：登录令牌签名密钥，务必替换。
- `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL`：任意 OpenAI 兼容接口；留空时走内置 RAG 与规则回答。
- `VISION_MODEL`：可选的视觉模型，复用同一个 `LLM_API_KEY`；餐食图片和体检报告图片识别共用。智谱填 `glm-4v-flash`，OpenAI 填 `gpt-4o-mini`。留空时餐食图片回退到内置菜品规则，报告图片返回明确错误提示。
- `EMBEDDING_API_KEY` / `EMBEDDING_BASE_URL` / `EMBEDDING_MODEL`：可选的向量检索配置；留空时使用关键词检索。
- `CHROMA_PERSIST_DIR` / `CHROMA_COLLECTION_NAME` / `TOP_K`：ChromaDB 持久化目录、集合名与召回数量。
- `UPLOAD_MAX_MB`：体检报告上传大小上限，默认 10MB。

## Agent 工作流

根目录 `agent/` 按 PDF 的流程图拆分：

```text
agent/
├── state.py                    # LangGraph 状态
├── prompts/templates.py        # 系统提示词 + 食谱 / 解读 / 问答模板
├── workflows/nutrition_agent.py# 请求分类 → RAG → Prompt → LLM → 结构化输出 → 回退
└── knowledge_base/build_index.py # 可选 ChromaDB 索引脚本
```

运行模式可在 `GET /api/agent/status` 查看：

```json
{ "langgraph_available": false, "llm_configured": false, "embedding_configured": false, "vision_model": null, "ocr_configured": false, "vector_store": "keyword" }
```

启用完整版（可选，不影响无 Key 运行）：

```bash
pip install -r requirements-agent.txt
# 在 backend/.env 填入 LLM_API_KEY / EMBEDDING_API_KEY
python -m agent.knowledge_base.build_index   # 可选：构建向量索引
```

没有 Key 时，食谱、问答、体检解读分别回退到 `plan_generator` 与 `rag_engine` 的确定性结果；
有 Key 时，食谱会要求 LLM 返回严格 JSON，解析失败同样自动回退，前端无需改动。

## 接口概览

### PDF 复现接口

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/users/` | 创建用户 |
| GET / PUT | `/api/users/{user_id}` | 用户资料 |
| POST / GET | `/api/health/{user_id}` | 保存 / 获取最新体检报告 |
| GET | `/api/health/{user_id}/history` | 报告历史 |
| GET / POST | `/api/preferences/{user_id}` | 口味偏好 |
| POST | `/api/meal-plans/generate/{user_id}` | 生成 7 天 × 三餐 × 3 个推荐 |
| GET | `/api/meal-plans/{user_id}` | 食谱列表 |
| GET | `/api/meal-plans/detail/{plan_id}` | 食谱详情 |
| POST | `/api/agent/chat/{user_id}` | AI 营养师问答 |
| POST | `/api/agent/analyze/{user_id}` | 体检指标解读 |
| POST | `/api/chat/analyze` | 餐食图片/文字分析（识别菜名 + 份量折算 + 运动建议） |
| POST | `/api/chat/exercise-log` | 运动打卡 |
| GET | `/api/agent/status` | 查看 LangGraph / LLM / 向量库运行模式 |

> `/api/chat/analyze` 会优先调用 `VISION_MODEL`（复用 `LLM_API_KEY`）识别图片中的菜品并估算营养；未配置视觉模型或识别失败时，回退到内置菜品规则或用户补充的菜名。两者都没有时会返回 422 提示补充菜名，不会乱猜。智谱可使用免费的 `glm-4v-flash`。

### 兼容现有前端的接口

`/api/auth/login`、`/api/auth/register`、`/api/user/health-report`（含 `/upload`）、
`/api/user/preferences`、`/api/plan/generate`、`/api/plan/latest`、
`/api/chat/analyze`、`/api/chat/exercise-log`、`/api/iot/today`、`/api/iot/sync`。

## 报告识别说明

有文字层的 PDF 先用 `pypdf` 抽取文字并按关键词解析；图片和扫描版 PDF（用 `PyMuPDF` 逐页渲染）调用 `VISION_MODEL`，直接按固定 JSON 提取“血糖 / 收缩压 / 舒张压 / 尿酸 / 胆固醇”，再做范围校验；
识别不到指标时返回明确错误“未检测到常规检验单指标”，不再回填最近报告或示例数值，前端提示用户重新上传或手动填写。

## 安全

- `.env`、`*.db`、上传文件均已在 `.gitignore` 中忽略。
- 只提交 `.env.example`，**严禁将含真实密钥的 `.env` 推到 GitHub**。
