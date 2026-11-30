# 云端部署指南（问题三）

> ⚠️ **本文档为早期方案草稿，已过时。**
> 请以 [`docs/ecs-deploy-steps.md`](./ecs-deploy-steps.md) 为准——它包含华为云 ECS
> (openEuler 20.03 / aarch64) 的实测部署步骤，以及 ChromaDB 端口改为 8080、
> MySQL/Python 镜像 ARM 架构修复、seccomp 线程修复等实际踩坑记录。

## 架构概览

```
本地/前端  ──HTTP──>  云服务器 ECS
                        ├── MySQL (3306)    ← 关系型数据
                        └── ChromaDB (8000) ← 向量知识库
```

## 同学 D（部署/测试）的任务

### 1. 云环境准备
- 购买并配置云服务器（ECS），推荐 2核4G 以上
- 安全组开放端口：**3306**（MySQL）、**8000**（ChromaDB）、**22**（SSH）

### 2. Docker 容器化部署
```bash
# 上传 docker-compose.yml 到云服务器
scp docker-compose.yml root@<云端IP>:/opt/diet-agent/
scp backend/init.sql root@<云端IP>:/opt/diet-agent/backend/

# SSH 登录后启动
ssh root@<云端IP>
cd /opt/diet-agent
docker-compose up -d

# 检查服务状态
docker-compose ps
docker logs diet-mysql
docker logs diet-chromadb
```

### 3. 交付连接信息
将以下信息发给同学 B 和 C：
- **MySQL 公网 IP**：`121.xx.xx.xx`
- **MySQL 端口**：`3306`
- **MySQL 账号**：`diet_user`
- **MySQL 密码**：`diet_password_2026`（实际密码以 docker-compose 启动时的环境变量为准）
- **数据库名**：`diet_agent`
- **ChromaDB 公网 IP**：`121.xx.xx.xx`
- **ChromaDB 端口**：`8000`

---

## 同学 B（后端）的任务

### 1. 环境变量替换
修改 `backend/.env`：
```env
# 把 SQLite 替换为云端 MySQL
DATABASE_URL=mysql+pymysql://diet_user:diet_password_2026@121.xx.xx.xx:3306/diet_agent?charset=utf8mb4
```

安装 MySQL 驱动：
```bash
pip install pymysql cryptography
```

### 2. 云端建表与数据初始化
```bash
# 一键完成：连接测试 → 建表 → 灌入种子数据 → 验证
python -m backend.scripts.migrate_to_cloud
```

或手动执行 init.sql：
```bash
mysql -h 121.xx.xx.xx -u diet_user -p diet_agent < backend/init.sql
```

### 3. 验证后端正常启动
必须在**项目根目录**启动（`main.py` 里是相对导入，进入 `backend/` 目录再启动会报
`attempted relative import with no known parent package`）：
```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
# 访问 http://localhost:8000/api/ping 确认返回 {"code":200}
# 登录 demo / demo123，能读到体检报告和食谱即说明读写走的是云端库
```

> 后端启动时本身也会自动建表并灌入内置数据，所以只做第 1 步再启动后端也能用；
> 第 2 步的脚本只是把这些动作拆开、每一步都给出成功或失败的明确提示。

---

## 同学 C（Agent/知识库）的任务

### 1. 修改 ChromaDB 连接配置
修改 `backend/.env`：
```env
# 启用云端 ChromaDB
CHROMA_HOST=121.xx.xx.xx
CHROMA_PORT=8000
# 注释掉本地持久化目录
# CHROMA_PERSIST_DIR=./.chroma
```

### 2. 云端向量库灌入
```bash
# 确保 EMBEDDING_API_KEY 已配置（或复用 LLM_API_KEY）
python -m agent.knowledge_base.build_index
```

脚本会自动检测 `CHROMA_HOST` 配置，连接云端 ChromaDB 并写入向量数据。

---

## 上线前必须处理

1. **改掉 `docker-compose.yml` 里的默认密码**。`MYSQL_ROOT_PASSWORD` / `MYSQL_PASSWORD`
   的默认值写在了会提交到 git 的文件里。启动前在服务器上用环境变量覆盖：
   ```bash
   MYSQL_ROOT_PASSWORD=<强密码> MYSQL_PASSWORD=<强密码> docker-compose up -d
   ```
   注意：MySQL 只在数据卷为空的**第一次**启动时执行 `init.sql` 并创建账号，
   之后再改环境变量不会改动已有账号的密码。
2. **ChromaDB 没有鉴权**，3306 和 8000 不要对全网开放。安全组的入方向规则把
   **授权对象**填成开发同学的公网 IP，而不是 `0.0.0.0/0`。
3. **端口冲突**：ChromaDB 默认占 8000，和后端默认端口相同。后端也部署到这台
   服务器时，把 `docker-compose.yml` 里 ChromaDB 的映射改成别的宿主机端口
   （例如 `"8080:8000"`），并同步修改 `.env` 的 `CHROMA_PORT` 和安全组规则。

---

## 回滚方案

如果云端部署出问题，可随时回退到本地模式：
```env
# .env 中改回
DATABASE_URL=sqlite:///./diet_agent.db
# 注释掉 CHROMA_HOST
# CHROMA_HOST=121.xx.xx.xx
```

重启后端即可恢复本地运行，数据互不影响。
