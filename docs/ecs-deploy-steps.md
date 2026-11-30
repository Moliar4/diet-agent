# 华为云 ECS 部署清单（照着敲版）

适用环境（已确认）：

| 项 | 值 |
|---|---|
| 公网 IP | `113.44.128.140` |
| 内网 IP | `192.168.0.108` |
| 操作系统 | openEuler 20.03 64位（用 `dnf`，不是 `apt`） |
| 安全组 | 只开 22（SSH）+ 8000（网页）；数据库端口平时不开 |
| 端口方案 | 后端 8000，MySQL 3306，ChromaDB 宿主机 8080（容器内 8000） |

以下命令分角色整理。`服务器 $` 开头的在 ECS 上执行（SSH 登录后），`本机 $` 开头的在你自己 Windows 电脑的 Git Bash 里执行。

---

## 第 0 步：组员如何共用这台 ECS

这台 ECS 是小组共用的唯一服务器，按角色使用方式不同：

| 角色 | 用途 | 需要什么 |
|---|---|---|
| 老师 / 演示观众 | 访问网页 | 浏览器打开 `http://113.44.128.140:8000`，账号 `demo / demo123`，不需要任何权限 |
| B（后端 / 部署） | 部署更新、查日志、运维 | SSH 登录（见第 1 步，root 密码组内找 D 要） |
| C（向量知识库） | 灌营养知识向量 | 在自己电脑跑脚本 + 临时放行 8080 端口（见第 5 步） |
| D（环境 / 数据库） | 装环境、管安全组 | SSH 登录 + 华为云控制台权限 |
| A（前端） | 改前端页面 | 在本地开发，git 提交后由 B/D 按 6.4 节重新打包部署；不需要服务器权限 |

### 共用守则（每人必读）

1. **改代码走 git，禁止在服务器上直接改**。`/opt/diet-agent` 里是构建产物，服务器上改动
   在下次重新构建时会被覆盖。正确流程：本地改 → 提交分支 → PR 合并 → 按 6.4 节更新服务器。
2. **临时放行 3306/8080 用完立刻删规则**。源地址填「自己本机公网 IP/32」，绝不填
   `0.0.0.0/0`（等于数据库对全网开放）。
3. **不要动数据卷**。`docker-compose down` 不删数据（卷还在），但手动删除
   `mysql_data` / `chroma_data` 卷会清空所有表和同学灌的向量——除非全员确认重来，否则禁止。
4. **查问题先看日志再动手**：`docker ps`（状态）、`docker logs diet-backend`（后端日志）、
   `docker logs diet-mysql`、`docker logs diet-chromadb`。不要遇到异常就 down/up 全家桶。
5. **密码只在组内传**，不提交进 git（`.gitignore` 已排除 `.env`）。

### 可选：给每人建独立 SSH 账号（规范做法，课程项目可跳过）

现在全组共用 root 登录（简单）。想规范一点，在服务器上执行（`zhangsan` 换成组员名字）：

```bash
useradd -m -G wheel,docker zhangsan
passwd zhangsan
```

组员即可 `ssh zhangsan@113.44.128.140` 登录，有 sudo 和 docker 权限，出问题能区分到人。

---

## 第 1 步：D 登录服务器并装 Docker

本机 $：

```bash
ssh root@113.44.128.140
```

第一次连接会问 `Are you sure you want to continue connecting (yes/no)?`，输入 `yes`，再输购买 ECS 时设置的 root 密码。忘了密码就在控制台「重置密码」后重启实例。

服务器 $：

```bash
# openEuler 自带仓库里就有 Docker，不用 get.docker.com 脚本
# 注意：openEuler 仓库的 RPM 未签名，必须加 --nogpgcheck，否则会报 GPG check FAILED
dnf install -y --nogpgcheck docker docker-compose
systemctl enable --now docker

# 验证：两条都有版本号输出即可
docker -v
docker-compose -v
```

> 这台机器是 **aarch64（ARM）**，仓库里装到的是 Docker 18.09 + docker-compose 1.22，
> 所以 compose 文件用的是 `version: "3.7"`（1.22 不认识 3.8），命令是带横杠的
> `docker-compose`，这两个已与仓库里的文件保持一致。

---

## 第 2 步：建目录、上传文件

服务器 $：

```bash
mkdir -p /opt/diet-agent/backend
exit   # 退回本机
```

本机 $（在项目根目录 `C:/Users/star/Desktop/数据采集/diet-agent` 下执行）：

```bash
scp docker-compose.yml root@113.44.128.140:/opt/diet-agent/
scp backend/init.sql root@113.44.128.140:/opt/diet-agent/backend/
```

> compose 文件里 ChromaDB 的端口映射已经是 `"8080:8000"`，不用再改。
> `init.sql` 放在 `backend/` 子目录，和 compose 里的挂载路径对应。

---

## 第 3 步：启动数据库（带密码覆盖）

再次 `ssh root@113.44.128.140` 登录，服务器 $：

```bash
cd /opt/diet-agent
MYSQL_ROOT_PASSWORD=换成强密码 MYSQL_PASSWORD=换成强密码 docker-compose up -d
```

> **密码必须在第一次启动时设置**。MySQL 只在数据卷为空的第一次启动时创建账号和执行
> `init.sql`，之后再改这里的密码是不生效的。`MYSQL_PASSWORD` 是给 `diet_user` 业务账号用的，
> 后面写进 `.env` 的就是它。

检查状态：

```bash
docker ps                       # 两个容器 STATUS 都是 Up
docker logs diet-mysql          # 出现 "ready for connections" 即可
docker logs diet-chromadb

# ChromaDB 心跳（在服务器本机测，走 8080；0.5.23 用 v1 接口）
curl http://127.0.0.1:8080/api/v1/heartbeat
```

> 镜像已固定为 `chromadb/chroma:0.5.23`：Docker Hub 上**没有 latest 标签**，
> 该版本同时提供 amd64/arm64 镜像，且与本地 chromadb 客户端 0.5.23 协议一致。
> 若以后升级客户端，服务端 tag 也要同步换。

> 如果 `docker ps` 里 chromadb 显示 `unhealthy`，多半是健康检查接口版本差异，不影响使用，
> 以 curl 结果为准。如果 `docker-compose up` 卡在 Pulling 拉不动镜像，是国内访问 Docker Hub
> 超时（本机实测过），先配国内镜像加速。注意：中科大源 `docker.mirrors.ustc.edu.cn`、网易
> `hub-mirror.c.163.com` 均已停服，不要再用。
>
> 服务器 $：
> ```bash
> mkdir -p /etc/docker
> cat > /etc/docker/daemon.json <<'EOF'
> {
>   "registry-mirrors": [
>     "https://swr.cn-north-4.myhuaweicloud.com",
>     "https://docker.m.daocloud.io",
>     "https://docker.1panel.live",
>     "https://dockerproxy.net"
>   ]
> }
> EOF
> systemctl daemon-reload
> systemctl restart docker
> docker info | grep -A 6 "Registry Mirrors"
> ```
>
> 第一条是华为云 SWR 加速器（对华为云 ECS 内网访问快）；如果它的区域和你的 ECS 不一致会失效，
> 到 SWR 控制台 →「镜像加速器」复制本区域地址替换即可。多配几个源是为了互相兜底。
> 用 `docker pull hello-world` 验证能拉下来，再回 `/opt/diet-agent` 重新 `docker-compose up -d`。

---

## 第 4 步：B 迁移数据（临时放行 3306）

数据库端口平时不开。在你本机跑迁移脚本前，临时加一条规则，跑完删掉：

1. 控制台 → 安全组 → 入方向 → 添加规则：`TCP 3306`，源地址填**你本机的公网 IP**（百度搜「IP」，填 `IP/32`）。
2. 修改 `backend/.env`：

```env
DATABASE_URL=mysql+pymysql://diet_user:第3步设置的密码@113.44.128.140:3306/diet_agent?charset=utf8mb4
```

3. 本机 $（项目根目录，用 datatask 环境的 Python）：

```bash
"D:/Anaconda/envs/datatask/python.exe" -m backend.scripts.migrate_to_cloud
```

看到「🎉 云端数据库迁移完成」即成功。脚本会建 7 张表并灌入内置数据（营养知识 30+ 条、
分量映射 30 条、demo 账号 demo/demo123）。

4. **删掉临时的 3306 规则**。

### 4.1 本次新增：用户体重接口（B 执行数据库变更）

今日概览改为手动填写「当前体重 / 目标体重」，需要 `users` 表新增一列。**存量云端库**执行：

服务器 $（进入 MySQL 容器后）：

```bash
docker exec -it diet-mysql mysql -u root -p diet_agent
```

```sql
ALTER TABLE users ADD COLUMN target_weight_kg FLOAT NULL COMMENT '目标体重 kg' AFTER weight_kg;
```

> 新库直接用 `backend/init.sql` 建表即可，已包含该列；只有已经上云的存量库需要执行上面的
> `ALTER`。只改 `users` 表，不动其他表和数据卷。

对应接口（前端已接入，完整字段见 `docs/api_contract.md` 3.4）：

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/users/{user_id}` | 返回 `weight_kg`、`target_weight_kg`、`bmi` |
| PUT | `/api/users/{user_id}` | 请求体 `{ "weight_kg": 62.0, "target_weight_kg": 58.0 }` |

鉴权：`Authorization: Bearer <token>`，只能修改自己的资料。

---

## 第 5 步：C 灌向量（临时放行 8080）

1. 临时添加规则：`TCP 8080`，源地址填 C 本机的公网 IP `/32`。
2. 修改 `backend/.env`（C 执行）：

```env
CHROMA_HOST=113.44.128.140
CHROMA_PORT=8080
# EMBEDDING_API_KEY 留空时复用 LLM_API_KEY
```

3. 项目根目录执行：

```bash
python -m agent.knowledge_base.build_index
```

4. **删掉临时的 8080 规则**。

---

## 第 6 步：把后端 + 前端部署到服务器（课程要求的 Web 应用上云）

满足课程「Web 应用部署在云服务器」的要求。后端已做成 Docker 服务加进同一个 compose，
前端 `dist` 由后端直接托管，**一条命令拉起全栈**。种子数据由后端启动时自动灌入，
所以第 4、5 步（临时放行端口跑脚本）在走这条路线时可以跳过。

### 6.1 本机打包项目代码（约 3 MB，含 backend/agent/frontend/dist）

本机 $（项目根目录，Git Bash）：

```bash
cd "C:/Users/star/Desktop/数据采集/diet-agent"
tar czf /tmp/diet-agent-src.tar.gz \
  --exclude='backend/__pycache__' --exclude='*.pyc' --exclude='backend/.env' \
  backend agent frontend/dist docker-compose.yml
scp /tmp/diet-agent-src.tar.gz root@113.44.128.140:/opt/diet-agent/
```

> 打包排除了本地 `backend/.env`（含开发密钥），服务器上的连接配置由 compose 的
> `environment` 提供，不 *.env* 进镜像。

### 6.2 服务器解压、构建并启动

服务器 $：

```bash
cd /opt/diet-agent
tar xzf diet-agent-src.tar.gz
ls   # 应看到 backend/ agent/ frontend/ docker-compose.yml
```

密码用环境变量传给 compose（和第 3 步一致，MySQL 已用这个密码初始化过）：

```bash
export MYSQL_PASSWORD=Diet123456
export MYSQL_ROOT_PASSWORD=Diet123456
# LLM Key 可选：填了走智谱 GLM，留空则 Agent 用内置回退
export LLM_API_KEY=<你的智谱 Key，可留空>
docker-compose up -d --build
```

`--build` 会先构建 `diet-backend` 镜像（装 Python 依赖，第一次约 2-5 分钟）。

### 6.3 验证

```bash
docker ps                                   # 三个容器 diet-mysql / diet-chromadb / diet-backend 全 Up
docker logs diet-backend 2>&1 | tail -15     # 出现 "Application startup complete" 和 Uvicorn running
curl http://127.0.0.1:8000/api/ping          # {"code":200,...}
curl http://127.0.0.1:8000/ | head -c 200    # 返回 HTML（<div id="app">），不是 JSON
```

本机浏览器打开 `http://113.44.128.140:8000`：应看到登录页，演示账号 `demo / demo123`。

### 6.4 常见问题

| 现象 | 处理 |
|---|---|
| backend 构建时 pip 超时 | Dockerfile 已用清华源；仍失败则检查镜像加速配置 |
| pip 报 `RuntimeError: can't start new thread` | ARM 小规格 ECS 线程数受限，pip 的 rich 进度条开不了线程。Dockerfile 已加 `--progress-bar off`；若服务器上是旧文件，执行 `sed -i 's/pip install --no-cache-dir -r/pip install --no-cache-dir --progress-bar off -r/' backend/Dockerfile` 后重建 |
| backend 反复 `Restarting (133)`，日志卡在 `Application startup complete` 后崩溃 | ARM 上 uvloop 0.23 会 SIGTRAP。compose 已给 backend 加 `--loop asyncio`；服务器上是旧文件则执行 `sed -i '/container_name: diet-backend/a\    command: uvicorn backend.main:app --host 0.0.0.0 --port 8000 --loop asyncio' docker-compose.yml` 后 `docker-compose up -d backend` |
| `exec format error` | python:3.9-slim 拉成了 amd64，同 MySQL 修复方式，按 digest 拉 arm64 版 |
| 容器全 Up、`/api/ping` 却返回 `Internal Server Error`，日志反复 `RuntimeError: can't start new thread` | Docker 18.09（2018 年）默认 seccomp 策略在 aarch64 上拦截 Python 建线程所需的 clone 调用——任何新线程都建不了。compose 已给 backend 加 `security_opt: seccomp=unconfined`；服务器上是旧文件则给 backend 服务补上这两行后 `docker-compose up -d backend`：`    security_opt:` 与 `      - seccomp=unconfined` |
| compose 报 `Unsupported config option for services.backend: 'pids_limit'` | openEuler 仓库的 docker-compose 1.22 不认这个字段，删掉该行即可；放开线程限制用 `security_opt: seccomp=unconfined` 就够了 |
| 页面能开但接口 500 | `docker logs diet-backend` 看报错；多为数据库连接串密码与 MySQL 不一致 |
| 改了代码要更新 | 本机重打包上传 → 服务器 `tar xzf` → `docker-compose up -d --build backend` |

---

## ARM 架构修复：MySQL 报 exec format error

现象：`docker ps` 里 `diet-mysql` 反复 `Restarting`，`docker logs diet-mysql` 全是
`standard_init_linux.go:219: exec user process caused "exec format error"`。

原因：ECS 是 aarch64，但某些镜像加速器给 `mysql:8.0` 返回了 amd64 镜像，ARM CPU 跑不了。
ChromaDB 能正常启动是因为它的镜像拿到了正确的 arm64 版本。

处理（在服务器 `/opt/diet-agent` 下执行）：

```bash
docker-compose down
docker pull mysql:8.0@sha256:213bbfaf699693a40a20a12bb4342d2589a15a3dc7153db698eaed252a92458e
# 给按 digest 拉下来的 arm64 镜像重新打上 mysql:8.0 标签，compose 才能引用
docker tag mysql:8.0@sha256:213bbfaf699693a40a20a12bb4342d2589a15a3dc7153db698eaed252a92458e mysql:8.0
docker image inspect mysql:8.0 --format '{{.Architecture}}'   # 应输出 arm64
MYSQL_ROOT_PASSWORD=<你设的密码> MYSQL_PASSWORD=<你设的密码> docker-compose up -d
```

> 这个 digest 对应 Docker Hub 上 `mysql:8.0` 的 `linux/arm64/v8` 镜像，绕过加速器的 manifest
> 选择问题。若 `docker pull ...@sha256:` 也超时，说明该加速器不转发按 digest 拉取，可临时
> 把 `/etc/docker/daemon.json` 里只保留华为云 SWR 一个源再试。

---

## 常见问题

| 现象 | 原因 / 处理 |
|---|---|
| SSH 连不上 | 22 端口规则没加，或输错密码；控制台可用「远程登录」(VNC) 兜底进入 |
| 本机连不上 3306 | 临时规则没加，或源 IP 填的不是你当前公网 IP（宽带 IP 会变，重新查一次） |
| 拉镜像超时 | 配国内镜像加速后重启 Docker（见第 3 步） |
| MySQL 容器反复 `Restarting`，日志 `exec format error` | 镜像架构不匹配：ECS 是 aarch64，但拉取到了 amd64 的 mysql 镜像。按下面的「ARM 架构修复」处理 |
| docker-compose 1.22 报 `unsupported config option` | compose 文件用了高版本语法，本项目已是 3.7，1.22 支持 |
| 迁移脚本报 Access denied | `.env` 里密码和第 3 步 `MYSQL_PASSWORD` 不一致 |
| `docker-compose: command not found` | openEuler 装的是带横杠的 `docker-compose`，不是 `docker compose` |
| dnf 报 `GPG check FAILED` | openEuler 仓库 RPM 未签名，安装命令改为 `dnf install -y --nogpgcheck docker docker-compose` |
| `systemctl enable --now docker` 说没有 docker.service | 上一条安装其实失败了，先解决 GPG 问题再装 |
| compose 报 `version "3.8" is unsupported` | 仓库版 docker-compose 1.22 只支持到 3.7，compose 文件已改 3.7 |
| 拉镜像报 `manifest unknown` / `exec format error` | 本机是 aarch64；compose 已固定 `chromadb/chroma:0.5.23`（有 arm64 镜像），不要用 `latest` |
