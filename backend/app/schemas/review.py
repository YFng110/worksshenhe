"""审核相关的 Pydantic 模型。"""
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class ReviewSubmit(BaseModel):
    verdict: str  # passed 或 rejected
    comment: Optional[str] = None


class ReviewResponse(BaseModel):
    id: uuid.UUID
    file_id: uuid.UUID
    reviewer_id: uuid.UUID
    verdict: str
    comment: Optional[str]
    reviewed_at: datetime

    class Config:
        from_attributes = True
