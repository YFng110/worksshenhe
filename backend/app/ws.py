"""WebSocket 连接管理器 — 按用户 ID 管理连接，审核完成后推送通知。"""
from fastapi import WebSocket


class ConnectionManager:
    """管理活跃的 WebSocket 连接，按 user_id 索引。"""

    def __init__(self):
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        self._connections.setdefault(user_id, []).append(websocket)

    def disconnect(self, user_id: str, websocket: WebSocket):
        user_conns = self._connections.get(user_id, [])
        if websocket in user_conns:
            user_conns.remove(websocket)

    async def send_to_user(self, user_id: str, data: dict):
        """向指定用户的所有连接推送消息。"""
        for ws in self._connections.get(user_id, []):
            try:
                await ws.send_json(data)
            except Exception:
                pass


manager = ConnectionManager()
