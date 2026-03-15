# uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
# http://localhost:8000/docs

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import router
from app.models.db import init_db
import os

app = FastAPI(title="问卷文档生成系统")

@app.on_event("startup")
def startup_event():
    init_db()

# [修改] 配置 CORS，允许所有来源（生产环境建议限制特定域名）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# [修改] 挂载静态文件目录，访问 / 将指向 static 文件夹
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# 将 index.html 设为根路径访问 (需要配合重定向或直接在 static 内配置)
# 简单起见，用户访问 http://your-domain.com/static/index.html
# 或者添加一个根路由重定向
@app.get("/")
async def root():
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/static/index.html")

app.include_router(router, prefix="/api/v1")
