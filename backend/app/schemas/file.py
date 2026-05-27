"""文件相关的 Pydantic 模型。"""
import uuid
from datetime import datetime
from pydantic import BaseModel


class FileResponse(BaseModel):
    id: uuid.UUID
    filename: str
    file_type: str
    file_size: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class FileListResponse(BaseModel):
    items: list[FileResponse]
    total: int
    page: int
    page_size: int


class FileUploadResponse(BaseModel):
    id: uuid.UUID
    status: str
