"""统计相关的 Pydantic 模型。"""
from pydantic import BaseModel


class OverviewStats(BaseModel):
    today_total: int
    passed: int
    flagged: int
    rejected: int
    pending: int


class DailyStats(BaseModel):
    date: str
    total: int
    passed: int
    flagged: int
    rejected: int


class TrendStats(BaseModel):
    days: list[DailyStats]
