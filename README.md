# diet-agent
懂你的体检报告，更懂你的中国胃。

## 📖 项目简介
diet-agent 是一款基于大语言模型与多模态技术的闭环饮食规划 Agent。针对传统减脂工具“计划难落地、记录门槛高、数字焦虑重”的痛点，本项目实现了从“个性化周食谱生成”到“单餐图像热量动态评估”的全链路服务。系统不仅结合用户的体检指标与菜系偏好生成食谱，还能在用户饮食超标时，智能推荐“等价运动交换”方案，让健康管理真正融入日常餐桌。

## ✨ 核心功能
*   **🍱 个性化食谱生成**：结合体检指标、忌口与菜系偏好（如川、湘、粤），生成兼顾健康与口味的周计划及营养素比例。
*   **📸 多模态模糊计算**：拍照识别菜品 + 用户一键选择“份量系数”，动态输出热量区间。
*   **🏃 等价运动交换**：当热量超标时，结合用户身体禁忌，智能推荐多种等价运动方案。
*   **⌚ IoT 设备静默同步**：接入体重秤/手环数据，降低用户手动记录负担。
*   **💬 AI 营养师（图文合一）**：同一个页面里结合体检报告与 RAG 知识库回答“尿酸高能不能吃虾”，也可以上传餐食照片、选择份量后折算热量和运动。
*   **📅 每日复盘**：把计划摄入、拍照记录、步数与运动放在同一本账里，只给方向，不制造焦虑。

## 🛠️ 技术架构
*   **前端**：Vue3 + Element Plus + ECharts + Axios
*   **后端**：FastAPI + SQLite（可切换 MySQL） + SQLAlchemy
*   **AI 核心**：LangGraph + LangChain + ChromaDB + LLM
*   **多模态与部署**：视觉大模型 API (VLM) + GitHub Actions (CI)

## 🚀 快速启动

前后端可分别运行；前端默认使用内置 Mock，不启动后端也能浏览全部页面。

```bash
# 1. 后端（默认 SQLite，无需 MySQL / 大模型 Key）
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000

# 2. 前端
cd frontend
npm install
npm run dev
```

- 前端：http://localhost:5173（默认 Mock）
- 后端接口文档：http://localhost:8000/docs
- 演示账号：`demo` / `demo123`

### 一键启动（Windows）

双击根目录的 `start.bat`：弹出两个窗口，分别运行后端（`datatask` conda 环境，端口 8000）和前端（端口 5173），然后访问 http://localhost:5173 。

- 换环境或换电脑时，只改脚本里的 `PYTHON_EXE` 一行。
- 脚本直接调用环境里的 `python.exe`，不使用 `conda activate`（新开的 cmd 窗口没有做过 `conda init`，会报错）。
- 脚本是纯 ASCII 的批处理：cmd 在 UTF-8 代码页下解析含中文的批处理会错位，所以提示文字用英文。
- 联调模式依赖 `frontend/.env.local`（`VITE_USE_MOCK=false`）。这个文件已被 git 忽略，新克隆的仓库需要自己建一份。

### 后端直接托管前端（部署用，只开一个窗口）

```bash
cd frontend && npm run build      # 生成 frontend/dist
cd .. && uvicorn backend.main:app --port 8000
```

访问 http://127.0.0.1:8000/ 就是页面。后端发现 `frontend/dist` 存在时会自动托管（`SERVE_FRONTEND=auto`）；`/dashboard` 这类前端路由会回退到 `index.html`，`/api`、`/docs` 和找不到的 `/assets/*` 仍是 404。只想开接口时，在 `backend/.env` 设置 `SERVE_FRONTEND=false`。

前端联调真实后端时，在 `frontend/.env.local` 中写入 `VITE_USE_MOCK=false`，Vite 会把 `/api` 代理到 `http://localhost:8000`。

> 不配置任何 Key 也能完整演示：食谱、问答、体检解读会走内置知识库与规则生成的确定性回退。
> 后续拿到 Key 后，在 `backend/.env` 填入 `LLM_API_KEY` 即可自动切换大模型，前端无需改动。

第一次在其他电脑上运行，或遇到环境问题，请直接看 **[docs/运行指南.md](docs/运行指南.md)**（含 Windows / macOS 命令、Mock 与真实后端切换、常见报错处理）。

### 可选：启用 LangGraph / ChromaDB / 大模型

```bash
pip install -r requirements-agent.txt          # LangGraph + LangChain + ChromaDB
# backend/.env 中填入 LLM_API_KEY（及可选的 EMBEDDING_API_KEY）
python -m agent.knowledge_base.build_index     # 可选：构建营养知识向量索引
```

当前运行模式可通过 `GET /api/agent/status` 查看；未安装 LangGraph 时 Agent 会自动使用同序顺序执行器。

## 📂 完整目录结构
*(注：请严格遵循此结构，环境变量配置文件请勿上传真实密钥)*
```text
├── .github/workflows/        # CI 流水线配置
│   └── ci.yml                # GitHub Actions 配置 (自动检查代码规范与构建)
│
├── frontend/                 # 前端 Vue3 工程 (同学 A)
│   ├── src/
│   │   ├── api/              # Axios 接口封装
│   │   ├── assets/           # 静态资源
│   │   ├── components/       # 公共组件 (份量选择卡片、运动卡片等)
│   │   ├── router/           # 路由配置
│   │   ├── stores/           # Pinia 状态管理
│   │   └── views/            # 页面 (Dashboard, Chat, Reports等)
│   ├── .env.example          # 前端环境变量模板
│   ├── package.json
│   └── vite.config.js
│
├── backend/                  # 后端 FastAPI 服务 (同学 B)
│   ├── core/                 # 配置、数据库、模型、鉴权、RAG、食谱生成
│   ├── routers/              # 路由接口 (用户、体征、偏好、食谱、Agent、对话、IoT)
│   ├── knowledge_base/       # 内置营养知识库
│   ├── static/uploads/       # 存放用户上传的报告 (仅保留.gitkeep文件)
│   ├── main.py               # 应用入口、建表与演示数据
│   ├── .env.example          # 后端环境变量模板 (数据库密码、API Key)
│   ├── requirements.txt      # Python 依赖
│   └── README.md             # 后端启动与接口说明
│
├── agent/                    # AI Agent 与知识库 (同学 C)
│   ├── state.py              # LangGraph 状态定义
│   ├── workflows/            # StateGraph 工作流 + 无依赖顺序回退
│   ├── prompts/              # Prompt 模板库
│   └── knowledge_base/       # ChromaDB 索引构建脚本
│
├── requirements-agent.txt    # 可选：LangGraph / LangChain / ChromaDB
│
├── multimodal/               # 多模态处理模块 (同学 D，待补充)
│   ├── vision_api.py         # 视觉大模型接口调用封装（待补充）
│   └── test_images/          # 测试样本图（待补充）
│
├── docs/                     # 项目文档
│   ├── api_contract.md       # 核心 API 接口契约 (B负责更新)
│   └── architecture.png      # 系统架构图（待补充）
│
├── docker-compose.yml        # 容器化部署配置（待补充）
├── .gitignore                # Git 忽略配置
└── README.md                 
```

## ⚙️ 开发与 CI 规范
1. **环境隔离**：拉取代码后，请将各目录下的 `.env.example` 复制并重命名为 `.env`，填入本地真实配置，**严禁将含真实密钥的 `.env` 文件推送到 GitHub**。
2. **持续集成 (CI)**：项目配置了 GitHub Actions。每次向 `main` 分支提交或发起 PR 时，会自动运行 Lint 检查与构建测试，确保主干代码不会崩。
3. **接口契约**：前后端开发必须以 `docs/api_contract.md` 为准，修改字段需全员知会。

## 👥 团队分工
*   **[A]**：前端交互开发与 UI/UX 实现
*   **[B]**：后端架构、数据库设计与 API 接口开发
*   **[C]**：LangGraph 工作流编排与 RAG 知识库构建
*   **[D]**：多模态识别封装、系统集成、CI/CD 与部署

