"""FastAPI 应用入口。"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时初始化，关闭时清理。"""
    yield


app = FastAPI(title="内容审核系统", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册 API 路由
from app.api import auth, files, reviews, rules, stats
app.include_router(auth.router)
app.include_router(files.router)
app.include_router(reviews.router)
app.include_router(rules.router)
app.include_router(stats.router)

# WebSocket
from app.ws import manager


@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await manager.connect(user_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)


class NotifyBody(BaseModel):
    file_id: str
    status: str
    uploader_id: str


@app.post("/api/internal/notify")
async def internal_notify(body: NotifyBody):
    await manager.send_to_user(body.uploader_id, {
        "type": "moderation_complete",
        "file_id": body.file_id,
        "status": body.status,
    })
    return {"ok": True}


@app.get("/api/health")
async def health():
    return {"status": "ok"}
