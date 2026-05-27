"""文件存储抽象层 — 本地文件系统实现，按日期组织目录。"""
import os
import uuid
from datetime import date


class LocalStorage:
    """本地文件存储，按日期分目录。"""

    def __init__(self, base_dir: str):
        self.base_dir = base_dir

    def _get_date_dir(self) -> str:
        today = date.today().isoformat()
        dir_path = os.path.join(self.base_dir, today)
        os.makedirs(dir_path, exist_ok=True)
        return dir_path

    async def save(self, filename: str, content: bytes) -> str:
        """保存文件并返回存储路径。"""
        ext = os.path.splitext(filename)[1]
        stored_name = f"{uuid.uuid4().hex}{ext}"
        dir_path = self._get_date_dir()
        full_path = os.path.join(dir_path, stored_name)
        with open(full_path, "wb") as f:
            f.write(content)
        return full_path

    async def read(self, path: str) -> bytes:
        """读取文件内容。"""
        with open(path, "rb") as f:
            return f.read()

    async def delete(self, path: str):
        """删除文件。"""
        if os.path.exists(path):
            os.remove(path)
