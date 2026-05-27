"""Celery 应用 + 审核任务定义。"""
import asyncio

from celery import Celery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.models.file import File
from app.models.rule import Rule, RuleGroup
from app.services.storage import LocalStorage
from app.services.moderation import ModerationOrchestrator
from app.services.rule_engine import KeywordRule, NSFWRule, OCRRule, NLPRule

celery_app = Celery("moderation", broker=settings.celery_broker_url, backend=settings.celery_result_backend)
celery_app.conf.update(task_serializer="json", result_serializer="json", accept_content=["json"])

# Worker 自己的数据库引擎
engine = create_async_engine(settings.database_url)
session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# 规则类型 → 规则类映射
RULE_CLASS_MAP = {
    "keyword_black": KeywordRule,
    "keyword_white": KeywordRule,
    "nsfw": NSFWRule,
    "ocr": OCRRule,
    "nlp_semantic": NLPRule,
}


def _build_rules(db_rules: list[Rule]) -> list:
    """从数据库规则记录构建规则实例。"""
    instances = []
    for db_rule in db_rules:
        if not db_rule.enabled:
            continue
        cls = RULE_CLASS_MAP.get(db_rule.rule_type)
        if cls is None:
            continue
        config = dict(db_rule.config)
        if db_rule.rule_type == "keyword_white":
            config["mode"] = "white"
        instances.append(cls(str(db_rule.id), config))
    return instances


@celery_app.task(name="moderate_file")
def moderate_file(file_id: str):
    """审核单个文件：从数据库读取 → 执行规则引擎 → 写回结果。"""
    return asyncio.run(_moderate_file_async(file_id))


async def _moderate_file_async(file_id: str):
    import uuid
    async with session_factory() as db:
        # 读取文件记录
        result = await db.execute(select(File).where(File.id == file_id))
        file_record = result.scalar_one_or_none()
        if file_record is None:
            return {"error": "文件不存在"}

        # 标记处理中
        file_record.status = "processing"
        await db.commit()

        # 读取所有规则和规则组
        rules_result = await db.execute(select(Rule))
        db_rules = rules_result.scalars().all()
        groups_result = await db.execute(select(RuleGroup))
        db_groups = groups_result.scalars().all()

        # 构建规则实例
        rule_instances = _build_rules(list(db_rules))
        rule_groups = [
            {"id": str(g.id), "logic_expr": g.logic_expr, "action": g.action,
             "priority": g.priority, "enabled": g.enabled}
            for g in db_groups
        ]

        # 准备输入
        text = file_record.content_text
        image_path = file_record.storage_path if file_record.file_type == "image" else None

        # 执行审核
        orchestrator = ModerationOrchestrator(rule_instances, rule_groups)
        verdict, detail = await orchestrator.moderate(text=text, image_path=image_path)

        # 写回结果
        file_record.status = verdict
        await db.commit()

        # 推送 WebSocket 通知（如果可用）
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                await client.post(
                    "http://localhost:8000/api/internal/notify",
                    json={"file_id": file_id, "status": verdict, "uploader_id": str(file_record.uploader_id)},
                    timeout=5,
                )
        except Exception:
            pass

        return {"file_id": file_id, "status": verdict, "detail": detail}
