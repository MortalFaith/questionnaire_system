# 配置镜像加速器后，可使用原始写法
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/ \
    && pip config set global.extra-index-url "https://mirrors.cloud.tencent.com/pypi/simple/ https://repo.huaweicloud.com/pypi/simple/" \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/app/outputs

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
