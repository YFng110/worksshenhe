"""规则管理 API 路由（admin 专属）。"""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.auth import get_current_user
from app.models.user import User
from app.models.rule import Rule, RuleGroup
from app.schemas.rule import (
    RuleCreate, RuleUpdate, RuleResponse,
    RuleGroupCreate, RuleGroupUpdate, RuleGroupResponse,
)

router = APIRouter(prefix="/api", tags=["rules"])

VALID_RULE_TYPES = {"keyword_black", "keyword_white", "nsfw", "ocr", "nlp_semantic"}


async def _require_admin(db: AsyncSession, username: str) -> User:
    """确保当前用户是 admin，返回 User 对象。"""
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    if not user or user.role != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return user


# ── 规则 CRUD ──

@router.get("/rules", response_model=list[RuleResponse])
async def list_rules(
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    result = await db.execute(select(Rule).order_by(Rule.created_at.desc()))
    rules = result.scalars().all()
    return [RuleResponse.model_validate(r) for r in rules]


@router.post("/rules", response_model=RuleResponse, status_code=201)
async def create_rule(
    body: RuleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    await _require_admin(db, current_user)
    if body.rule_type not in VALID_RULE_TYPES:
        raise HTTPException(status_code=400, detail=f"无效的规则类型: {body.rule_type}")
    rule = Rule(name=body.name, rule_type=body.rule_type, config=body.config, enabled=body.enabled)
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return RuleResponse.model_validate(rule)


@router.put("/rules/{rule_id}", response_model=RuleResponse)
async def update_rule(
    rule_id: uuid.UUID,
    body: RuleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    await _require_admin(db, current_user)
    result = await db.execute(select(Rule).where(Rule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")
    if body.name is not None:
        rule.name = body.name
    if body.config is not None:
        rule.config = body.config
    if body.enabled is not None:
        rule.enabled = body.enabled
    await db.commit()
    await db.refresh(rule)
    return RuleResponse.model_validate(rule)


@router.delete("/rules/{rule_id}")
async def delete_rule(
    rule_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    await _require_admin(db, current_user)
    result = await db.execute(select(Rule).where(Rule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")
    await db.delete(rule)
    await db.commit()
    return {"detail": "已删除"}


@router.patch("/rules/{rule_id}/toggle", response_model=RuleResponse)
async def toggle_rule(
    rule_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    await _require_admin(db, current_user)
    result = await db.execute(select(Rule).where(Rule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")
    rule.enabled = not rule.enabled
    await db.commit()
    await db.refresh(rule)
    return RuleResponse.model_validate(rule)


# ── 规则组 CRUD ──

@router.get("/rule-groups", response_model=list[RuleGroupResponse])
async def list_rule_groups(
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    result = await db.execute(select(RuleGroup).order_by(RuleGroup.priority))
    groups = result.scalars().all()
    return [RuleGroupResponse.model_validate(g) for g in groups]


@router.post("/rule-groups", response_model=RuleGroupResponse, status_code=201)
async def create_rule_group(
    body: RuleGroupCreate,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    await _require_admin(db, current_user)
    group = RuleGroup(
        name=body.name, logic_expr=body.logic_expr, action=body.action,
        priority=body.priority, enabled=body.enabled,
    )
    db.add(group)
    await db.commit()
    await db.refresh(group)
    return RuleGroupResponse.model_validate(group)


@router.put("/rule-groups/{group_id}", response_model=RuleGroupResponse)
async def update_rule_group(
    group_id: uuid.UUID,
    body: RuleGroupUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    await _require_admin(db, current_user)
    result = await db.execute(select(RuleGroup).where(RuleGroup.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="规则组不存在")
    for field in ("name", "logic_expr", "action", "priority", "enabled"):
        val = getattr(body, field, None)
        if val is not None:
            setattr(group, field, val)
    await db.commit()
    await db.refresh(group)
    return RuleGroupResponse.model_validate(group)


@router.delete("/rule-groups/{group_id}")
async def delete_rule_group(
    group_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    await _require_admin(db, current_user)
    result = await db.execute(select(RuleGroup).where(RuleGroup.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="规则组不存在")
    await db.delete(group)
    await db.commit()
    return {"detail": "已删除"}
