# diet-agent
懂你的体检报告，更懂你的中国胃。

## 📖 项目简介
[项目名称] 是一款基于大语言模型与多模态技术的闭环饮食规划 Agent。针对传统减脂工具“计划难落地、记录门槛高、数字焦虑重”的痛点，本项目实现了从“个性化周食谱生成”到“单餐图像热量动态评估”的全链路服务。系统不仅结合用户的体检指标与菜系偏好生成食谱，还能在用户饮食超标时，智能推荐“等价运动交换”方案，让健康管理真正融入日常餐桌。

## ✨ 核心功能
*   **🍱 个性化食谱生成**：结合体检指标、忌口与菜系偏好（如川、湘、粤），生成兼顾健康与口味的周计划及营养素比例。
*   **📸 多模态模糊计算**：拍照识别菜品 + 用户一键选择“份量系数”，动态输出热量区间。
*   **🏃 等价运动交换**：当热量超标时，结合用户身体禁忌，智能推荐多种等价运动方案。
*   **⌚ IoT 设备静默同步**：接入体重秤/手环数据，降低用户手动记录负担。
*   **💬 动态纠偏对话**：支持图文对话，实时分析单餐内容，并自动微调后续的饮食计划。

## 🛠️ 技术架构
*   **前端**：Vue3 + Element Plus + ECharts + Axios
*   **后端**：FastAPI + MySQL + SQLAlchemy
*   **AI 核心**：LangGraph + LangChain + ChromaDB + LLM
*   **多模态与部署**：视觉大模型 API (VLM) + Docker + GitHub Actions (CI)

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
│   ├── app/
│   │   ├── api/              # 路由接口 (用户、对话、推荐等)
│   │   ├── core/             # 配置、数据库连接、安全认证
│   │   ├── models/           # 数据库模型
│   │   ├── schemas/          # 数据校验模型
│   │   └── services/         # 业务逻辑层 (调用Agent, 系数计算等)
│   ├── static/uploads/       # 存放用户上传的图片 (仅保留.gitkeep文件)
│   ├── tests/                # 单元测试脚本 (供 CI 调用)
│   ├── sql/                  # 数据库初始化脚本
│   ├── .env.example          # 后端环境变量模板 (数据库密码、API Key)
│   └── requirements.txt      # Python 依赖
│
├── agent/                    # AI Agent 与知识库 (同学 C)
│   ├── workflows/            # LangGraph 状态机编排
│   ├── prompts/              # Prompt 模板库
│   └── knowledge_base/       # 知识库构建脚本与向量数据
│
├── multimodal/               # 多模态处理模块 (同学 D)
│   ├── vision_api.py         # 视觉大模型接口调用封装
│   └── test_images/          # 测试样本图
│
├── docs/                     # 项目文档
│   ├── api_contract.md       # 核心 API 接口契约 (B负责更新)
│   └── architecture.png      # 系统架构图
│
├── docker-compose.yml        # 容器化部署配置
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

