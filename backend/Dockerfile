# AI 营养师 Agent - 后端镜像（适配 aarch64 / openEuler  ECS）
FROM python:3.9-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TZ=Asia/Shanghai

WORKDIR /app

# 先装依赖，利用 Docker 层缓存（只装核心依赖，Agent/向量库有内置降级）
COPY backend/requirements.txt /app/backend/requirements.txt
# --progress-bar off：ARM 小规格 ECS 线程数受限，pip 的 rich 进度条会
# 抛 "RuntimeError: can't start new thread"，关掉进度条即可正常安装。
RUN pip install --no-cache-dir --progress-bar off -r /app/backend/requirements.txt \
    -i https://pypi.tuna.tsinghua.edu.cn/simple

# 复制业务代码：保持 backend/、agent/、frontend/dist/ 三级结构
# main.py 用 Path(__file__).parents[1]/frontend/dist 找静态文件，结构不能变
COPY backend/ /app/backend/
COPY agent/   /app/agent/
COPY frontend/dist/ /app/frontend/dist/

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
