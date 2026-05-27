"""规则相关的 Pydantic 模型。"""
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class RuleCreate(BaseModel):
    name: str
    rule_type: str  # keyword_black, keyword_white, nsfw, ocr, nlp_semantic
    config: dict = {}
    enabled: bool = True


class RuleUpdate(BaseModel):
    name: Optional[str] = None
    config: Optional[dict] = None
    enabled: Optional[bool] = None


class RuleResponse(BaseModel):
    id: uuid.UUID
    name: str
    rule_type: str
    config: dict
    enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True


class RuleGroupCreate(BaseModel):
    name: str
    logic_expr: str
    action: str  # flag, reject
    priority: int = 0
    enabled: bool = True


class RuleGroupUpdate(BaseModel):
    name: Optional[str] = None
    logic_expr: Optional[str] = None
    action: Optional[str] = None
    priority: Optional[int] = None
    enabled: Optional[bool] = None


class RuleGroupResponse(BaseModel):
    id: uuid.UUID
    name: str
    logic_expr: str
    action: str
    priority: int
    enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True
