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
> 以 curl 结果为准。如果 `docker-compose up` 卡在 Pulling 拉不动镜像，先配国内镜像加速：
> ```bash
> mkdir -p /etc/docker
> printf '{\n  "registry-mirrors": ["https://docker.mirrors.ustc.edu.cn"]\n}\n' > /etc/docker/daemon.json
> systemctl restart docker
> ```
> 然后重新 `docker-compose up -d`。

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

看到「🎉 云端数据库迁移完成」即成功。脚本会建 8 张表并灌入内置数据（营养知识 30+ 条、
分量映射 30 条、demo 账号 demo/demo123）。

4. **删掉临时的 3306 规则**。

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

## 第 6 步（将来）：把后端也部署到服务器

满足课程「Web 应用部署在云服务器」的要求。要点：

- 前端 `npm run build` 后的 `frontend/dist` 由后端直接托管（`SERVE_FRONTEND=auto` 已支持）
- 服务器上跑 `uvicorn backend.main:app --host 0.0.0.0 --port 8000`
- 此时 `.env` 里数据库改用本机地址更快更安全：
  `DATABASE_URL=mysql+pymysql://...@127.0.0.1:3306/diet_agent`、`CHROMA_HOST=127.0.0.1`
- 老师同学访问 `http://113.44.128.140:8000` 即完整页面

---

## 常见问题

| 现象 | 原因 / 处理 |
|---|---|
| SSH 连不上 | 22 端口规则没加，或输错密码；控制台可用「远程登录」(VNC) 兜底进入 |
| 本机连不上 3306 | 临时规则没加，或源 IP 填的不是你当前公网 IP（宽带 IP 会变，重新查一次） |
| 拉镜像超时 | 配国内镜像加速后重启 Docker（见第 3 步） |
| 迁移脚本报 Access denied | `.env` 里密码和第 3 步 `MYSQL_PASSWORD` 不一致 |
| `docker-compose: command not found` | openEuler 装的是带横杠的 `docker-compose`，不是 `docker compose` |
| dnf 报 `GPG check FAILED` | openEuler 仓库 RPM 未签名，安装命令改为 `dnf install -y --nogpgcheck docker docker-compose` |
| `systemctl enable --now docker` 说没有 docker.service | 上一条安装其实失败了，先解决 GPG 问题再装 |
| compose 报 `version "3.8" is unsupported` | 仓库版 docker-compose 1.22 只支持到 3.7，compose 文件已改 3.7 |
| 拉镜像报 `manifest unknown` / `exec format error` | 本机是 aarch64；compose 已固定 `chromadb/chroma:0.5.23`（有 arm64 镜像），不要用 `latest` |
