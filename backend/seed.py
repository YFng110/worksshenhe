"""创建默认管理员账号 + 示例规则。"""
import asyncio
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.config import settings
from app.database import Base
from app.models.user import User
from app.models.rule import Rule, RuleGroup
from app.auth import hash_password


async def seed():
    engine = create_async_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as db:
        # 创建 admin 用户
        result = await db.execute(select(User).where(User.username == "admin"))
        if not result.scalar_one_or_none():
            db.add(User(
                id=uuid.uuid4(), username="admin",
                password_hash=hash_password("admin123"),
                role="admin",
            ))

        # 创建默认关键词黑名单规则
        result = await db.execute(select(Rule).limit(1))
        if not result.scalar_one_or_none():
            db.add(Rule(
                id=uuid.uuid4(), name="默认敏感词",
                rule_type="keyword_black",
                config={"keywords": ["违禁词", "敏感内容", "非法信息"]},
                enabled=True,
            ))

        await db.commit()
        print("种子数据已创建：admin / admin123")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
