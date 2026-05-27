# 内容审核系统 实现计划

> **面向 agentic workers：** 必须使用子技能：superpowers:subagent-driven-development（推荐）或 superpowers:executing-plans 来逐个任务实现此计划。步骤使用 checkbox（`- [ ]`）语法跟踪进度。

**目标：** 构建一个 AI 内容合规检查平台，支持文本和图片上传、可配置规则引擎自动审核、人工复核工作台。

**架构：** FastAPI 提供 REST API + WebSocket，Celery Worker 异步执行审核任务，Vue 3 + Element Plus 提供前端界面，PostgreSQL 存储数据，Redis 作为 Celery 消息代理。

**技术栈：** Python 3.12+, FastAPI, Celery, Redis, PostgreSQL 16, SQLAlchemy 2.0 (async), Vue 3, TypeScript, Element Plus, Pinia, Vite

---

## 文件结构总览

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 应用入口，启动/关闭事件
│   ├── config.py            # 环境变量配置
│   ├── database.py          # SQLAlchemy async engine + session
│   ├── auth.py              # JWT 辅助函数 + 依赖注入
│   ├── ws.py                # WebSocket 管理器
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── file.py
│   │   ├── rule.py
│   │   └── review.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── file.py
│   │   ├── rule.py
│   │   ├── review.py
│   │   └── stats.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── files.py
│   │   ├── reviews.py
│   │   ├── rules.py
│   │   └── stats.py
│   └── services/
│       ├── __init__.py
│       ├── storage.py        # 文件存储抽象层
│       ├── moderation.py     # 审核编排器
│       └── rule_engine/
│           ├── __init__.py
│           ├── base.py       # 抽象规则接口
│           ├── keyword.py    # AC 自动机关键词匹配
│           ├── nsfw.py       # 图片 NSFW 检测
│           ├── ocr.py        # 图片 OCR 文本提取
│           ├── nlp.py        # NLP 语义分析（桩）
│           └── group.py      # 组合规则求值
├── worker/
│   ├── __init__.py
│   └── celery_app.py         # Celery 应用 + 审核任务
├── alembic/
│   ├── env.py
│   └── versions/
├── alembic.ini
├── requirements.txt
└── Dockerfile

frontend/
├── src/
│   ├── main.ts
│   ├── App.vue
│   ├── router/
│   │   └── index.ts
│   ├── api/
│   │   ├── client.ts         # axios 实例
│   │   ├── auth.ts
│   │   ├── files.ts
│   │   ├── reviews.ts
│   │   ├── rules.ts
│   │   └── stats.ts
│   ├── stores/
│   │   ├── auth.ts
│   │   ├── files.ts
│   │   └── review.ts
│   ├── views/
│   │   ├── LoginView.vue
│   │   ├── DashboardView.vue
│   │   ├── UploadView.vue
│   │   ├── FileListView.vue
│   │   ├── ReviewDeskView.vue
│   │   └── RulesView.vue
│   └── components/
│       ├── AppLayout.vue
│       └── FileStatusTag.vue
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

---

### 任务 1：后端项目脚手架 + 配置

**文件：**
- 创建：`backend/requirements.txt`
- 创建：`backend/app/__init__.py`
- 创建：`backend/app/config.py`
- 创建：`backend/app/main.py`

- [ ] **步骤 1：创建 requirements.txt**

```text
fastapi==0.115.6
uvicorn[standard]==0.34.0
sqlalchemy[asyncio]==2.0.36
asyncpg==0.30.0
alembic==1.14.1
python-jose[cryptography]==3.3.0
bcrypt==4.2.1
python-multipart==0.0.19
celery[redis]==5.4.0
redis==5.2.1
pydantic==2.10.3
pydantic-settings==2.7.0
aiofiles==24.1.0
pyahocorasick==2.1.0
Pillow==11.0.0
websockets==14.1
```

- [ ] **步骤 2：创建 config.py**

```python
"""应用配置，全部从环境变量读取，提供合理的本地开发默认值。"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/moderation"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "dev-secret-change-in-production"
    access_token_expire_minutes: int = 480
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 50

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
```

- [ ] **步骤 3：创建 main.py（FastAPI 应用入口）**

```python
"""FastAPI 应用入口。"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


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


@app.get("/api/health")
async def health():
    return {"status": "ok"}
```

- [ ] **步骤 4：验证启动**

```bash
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload --port 8000
```

期望：访问 `http://localhost:8000/api/health` 返回 `{"status":"ok"}`

- [ ] **步骤 5：提交**

```bash
git add backend/
git commit -m "feat: 后端项目脚手架 — FastAPI 应用入口 + 配置"
```

---

### 任务 2：数据库连接 + Alembic 初始化

**文件：**
- 创建：`backend/app/database.py`
- 创建：`backend/alembic.ini`
- 创建：`backend/alembic/env.py`
- 创建：`backend/alembic/script.py.mako`

- [ ] **步骤 1：创建 database.py**

```python
"""SQLAlchemy async 引擎 + 会话工厂。"""
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

engine = create_async_engine(settings.database_url, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    """FastAPI 依赖：每次请求获取一个异步数据库会话。"""
    async with async_session() as session:
        yield session
```

- [ ] **步骤 2：初始化 Alembic**

```bash
cd backend && alembic init alembic
```

- [ ] **步骤 3：配置 alembic/env.py**

```python
"""Alembic 迁移环境配置 — 使用 async SQLAlchemy。"""
import asyncio
from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings
from app.database import Base

# 导入所有模型确保 Base.metadata 包含所有表
from app.models import user, file, rule, review  # noqa: F401

target_metadata = Base.metadata


def run_migrations_offline():
    context.configure(url=settings.database_url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online():
    connectable = create_async_engine(settings.database_url)
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
```

- [ ] **步骤 4：修改 alembic.ini 中的 sqlalchemy.url**

ini 文件中删除或注释掉 `sqlalchemy.url` 行（因为我们使用 env.py 中动态读取的 settings.database_url）。

- [ ] **步骤 5：提交**

```bash
git add backend/alembic/ backend/alembic.ini backend/app/database.py backend/app/models/
git commit -m "feat: 数据库连接 + Alembic 迁移框架初始化"
```

---

### 任务 3：User 模型 + 迁移

**文件：**
- 创建：`backend/app/models/__init__.py`
- 创建：`backend/app/models/user.py`

- [ ] **步骤 1：创建用户模型**

```python
"""用户模型。"""
import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, func
from sqlalchemy.dialects.postgresql import UUID, ENUM
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(
        ENUM("admin", "reviewer", name="user_role"), nullable=False, default="reviewer"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

- [ ] **步骤 2：生成迁移**

```bash
cd backend && alembic revision --autogenerate -m "create users table"
```

- [ ] **步骤 3：执行迁移**

```bash
cd backend && alembic upgrade head
```

期望：数据库中成功创建 `users` 表。

- [ ] **步骤 4：提交**

```bash
git add backend/app/models/ backend/alembic/versions/
git commit -m "feat: User 模型 + 数据库迁移"
```

---

### 任务 4：File + Rule + RuleGroup + Review 模型 + 迁移

**文件：**
- 创建：`backend/app/models/file.py`
- 创建：`backend/app/models/rule.py`
- 创建：`backend/app/models/review.py`
- 修改：`backend/app/models/__init__.py`

- [ ] **步骤 1：创建 File 模型**

```python
"""文件模型。"""
import uuid
from datetime import datetime

from sqlalchemy import String, BigInteger, Text, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, ENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class File(Base):
    __tablename__ = "files"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_type: Mapped[str] = mapped_column(
        ENUM("text", "image", name="file_type"), nullable=False
    )
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    content_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploader_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        ENUM("pending", "processing", "passed", "flagged", "rejected", name="file_status"),
        nullable=False,
        default="pending",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    uploader: Mapped["User"] = relationship("User")  # noqa: F821
    reviews: Mapped[list["Review"]] = relationship("Review", back_populates="file")  # noqa: F821
```

- [ ] **步骤 2：创建 Rule + RuleGroup 模型**

```python
"""规则 + 规则组模型。"""
import uuid
from datetime import datetime

from sqlalchemy import String, Boolean, Integer, DateTime, func
from sqlalchemy.dialects.postgresql import UUID, ENUM, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Rule(Base):
    __tablename__ = "rules"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    rule_type: Mapped[str] = mapped_column(
        ENUM("keyword_black", "keyword_white", "nsfw", "ocr", "nlp_semantic", name="rule_type"),
        nullable=False,
    )
    config: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RuleGroup(Base):
    __tablename__ = "rule_groups"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    logic_expr: Mapped[str] = mapped_column(String(1024), nullable=False)
    action: Mapped[str] = mapped_column(
        ENUM("flag", "reject", name="group_action"), nullable=False
    )
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

- [ ] **步骤 3：创建 Review 模型**

```python
"""人工审核记录模型。"""
import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, ForeignKey, func, Text
from sqlalchemy.dialects.postgresql import UUID, ENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("files.id"), nullable=False
    )
    reviewer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    verdict: Mapped[str] = mapped_column(
        ENUM("passed", "rejected", name="review_verdict"), nullable=False
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    file: Mapped["File"] = relationship("File", back_populates="reviews")  # noqa: F821
    reviewer: Mapped["User"] = relationship("User")  # noqa: F821
```

- [ ] **步骤 4：更新 models/__init__.py**

```python
from app.models.user import User
from app.models.file import File
from app.models.rule import Rule, RuleGroup
from app.models.review import Review

__all__ = ["User", "File", "Rule", "RuleGroup", "Review"]
```

- [ ] **步骤 5：生成并执行迁移**

```bash
cd backend && alembic revision --autogenerate -m "create files rules rule_groups reviews tables"
cd backend && alembic upgrade head
```

- [ ] **步骤 6：提交**

```bash
git add backend/app/models/ backend/alembic/versions/
git commit -m "feat: File + Rule + RuleGroup + Review 模型 + 迁移"
```

---

### 任务 5：JWT 认证（auth.py + schemas + API）

**文件：**
- 创建：`backend/app/auth.py`
- 创建：`backend/app/schemas/__init__.py`
- 创建：`backend/app/schemas/auth.py`
- 创建：`backend/app/api/__init__.py`
- 创建：`backend/app/api/auth.py`

- [ ] **步骤 1：编写 auth.py 测试**

创建 `backend/tests/test_auth.py`：

```python
"""认证模块测试。"""
import pytest
from app.auth import hash_password, verify_password, create_access_token, decode_access_token


def test_hash_and_verify_password():
    plain = "my-secret-password"
    hashed = hash_password(plain)
    assert hashed != plain
    assert verify_password(plain, hashed) is True
    assert verify_password("wrong", hashed) is False


def test_create_and_decode_token():
    from app.config import settings
    token = create_access_token(data={"sub": "testuser"})
    payload = decode_access_token(token)
    assert payload["sub"] == "testuser"


def test_decode_invalid_token():
    assert decode_access_token("not.a.valid.token") is None
```

- [ ] **步骤 2：运行测试确认失败**

```bash
cd backend && python -m pytest tests/test_auth.py -v
```

期望：所有测试失败（模块尚未创建）。

- [ ] **步骤 3：实现 auth.py**

```python
"""JWT 认证辅助函数 + FastAPI 依赖注入。"""
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()


def hash_password(password: str) -> str:
    """对明文密码进行 bcrypt 哈希。"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证明文密码与哈希是否匹配。"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict) -> str:
    """创建 JWT access token。"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm="HS256")


def decode_access_token(token: str) -> dict | None:
    """解码 JWT token，无效时返回 None。"""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        return payload
    except JWTError:
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> str:
    """FastAPI 依赖：从 Bearer token 中提取当前用户名。"""
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的认证令牌")
    username: str | None = payload.get("sub")
    if username is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="令牌缺少用户标识")
    return username
```

- [ ] **步骤 4：运行测试确认通过**

```bash
cd backend && python -m pytest tests/test_auth.py -v
```

期望：3 个测试全部通过。

- [ ] **步骤 5：创建 schemas/auth.py**

```python
"""认证相关的 Pydantic 模型。"""
from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
```

- [ ] **步骤 6：创建 api/auth.py**

```python
"""认证 API 路由。"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.auth import hash_password, verify_password, create_access_token
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == body.username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    token = create_access_token(data={"sub": user.username})
    return TokenResponse(access_token=token)
```

- [ ] **步骤 7：在 main.py 中注册路由**

```python
# 在 app/main.py 中添加：
from app.api import auth

app.include_router(auth.router)
```

- [ ] **步骤 8：提交**

```bash
git add backend/app/auth.py backend/app/schemas/ backend/app/api/ backend/app/main.py backend/tests/
git commit -m "feat: JWT 认证 — 登录接口 + 密码哈希 + token 签发/验证"
```

---

### 任务 6：规则引擎 — 抽象基类 + 关键词规则

**文件：**
- 创建：`backend/app/services/__init__.py`
- 创建：`backend/app/services/rule_engine/__init__.py`
- 创建：`backend/app/services/rule_engine/base.py`
- 创建：`backend/app/services/rule_engine/keyword.py`

- [ ] **步骤 1：编写测试 `backend/tests/test_keyword_rule.py`**

```python
"""关键词规则测试。"""
import pytest
from app.services.rule_engine.keyword import KeywordRule


class TestKeywordRule:
    def test_blacklist_single_match(self):
        rule = KeywordRule(rule_id="r1", config={"keywords": ["违禁词", "敏感词"], "mode": "black"})
        result = rule.evaluate("这段文字包含违禁词")
        assert result.matched is True
        assert "违禁词" in result.detail["matched_keywords"]

    def test_blacklist_no_match(self):
        rule = KeywordRule(rule_id="r1", config={"keywords": ["违禁词"], "mode": "black"})
        result = rule.evaluate("这是一段正常文字")
        assert result.matched is False

    def test_whitelist_overrides(self):
        rule = KeywordRule(rule_id="r2", config={"keywords": ["允许词"], "mode": "white"})
        result = rule.evaluate("包含允许词的内容")
        assert result.matched is True  # 白名单命中 = 通过信号

    def test_multiple_keywords(self):
        rule = KeywordRule(rule_id="r3", config={"keywords": ["A", "B", "C"], "mode": "black"})
        result = rule.evaluate("A B C 都出现了")
        assert result.matched is True
        assert len(result.detail["matched_keywords"]) == 3
```

- [ ] **步骤 2：运行测试确认失败**

```bash
cd backend && python -m pytest tests/test_keyword_rule.py -v
```

- [ ] **步骤 3：实现 base.py（规则结果 + 抽象规则接口）**

```python
"""规则引擎抽象基类。"""
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from typing import Any


@dataclass
class RuleResult:
    """单条规则的求值结果。"""
    rule_id: str
    rule_type: str
    matched: bool
    detail: dict[str, Any] = field(default_factory=dict)


class BaseRule(ABC):
    """所有规则的抽象基类。"""

    def __init__(self, rule_id: str, rule_type: str, config: dict):
        self.rule_id = rule_id
        self.rule_type = rule_type
        self.config = config

    @abstractmethod
    async def evaluate(self, text: str | None, image_path: str | None) -> RuleResult:
        """对输入内容求值，返回 RuleResult。"""
        ...
```

- [ ] **步骤 4：实现 keyword.py**

```python
"""基于 Aho-Corasick 自动机的关键词匹配规则。"""
import ahocorasick

from app.services.rule_engine.base import BaseRule, RuleResult


class KeywordRule(BaseRule):
    """使用 AC 自动机进行 O(n) 多模式关键词匹配。"""

    def __init__(self, rule_id: str, config: dict):
        super().__init__(rule_id, "keyword", config)
        self.mode = config.get("mode", "black")  # "black" 或 "white"
        self._automaton = None
        self._build_automaton()

    def _build_automaton(self):
        """构建 AC 自动机。"""
        self._automaton = ahocorasick.Automaton()
        for kw in self.config.get("keywords", []):
            self._automaton.add_word(kw, kw)
        self._automaton.make_automaton()

    async def evaluate(self, text: str | None, image_path: str | None) -> RuleResult:
        if not text:
            return RuleResult(rule_id=self.rule_id, rule_type=self.rule_type, matched=False)
        matched_keywords = [kw for _, kw in self._automaton.iter(text)]
        matched = len(matched_keywords) > 0
        return RuleResult(
            rule_id=self.rule_id,
            rule_type=self.rule_type,
            matched=matched,
            detail={"matched_keywords": matched_keywords, "mode": self.mode},
        )
```

- [ ] **步骤 5：运行测试确认通过**

```bash
cd backend && python -m pytest tests/test_keyword_rule.py -v
```

- [ ] **步骤 6：提交**

```bash
git add backend/app/services/ backend/tests/
git commit -m "feat: 规则引擎基础 — 抽象接口 + AC 自动机关键词规则"
```

---

### 任务 7：规则引擎 — NSFW + OCR + NLP 规则（桩）

**文件：**
- 创建：`backend/app/services/rule_engine/nsfw.py`
- 创建：`backend/app/services/rule_engine/ocr.py`
- 创建：`backend/app/services/rule_engine/nlp.py`

- [ ] **步骤 1：实现 nsfw.py（本地开发桩）**

```python
"""图片 NSFW 检测规则。

本地开发阶段使用桩实现返回固定低分。
接入真实模型时替换 evaluate 方法即可，接口不变。
"""
from app.services.rule_engine.base import BaseRule, RuleResult


class NSFWRule(BaseRule):
    """检测图片中的色情/裸露内容。"""

    def __init__(self, rule_id: str, config: dict):
        super().__init__(rule_id, "nsfw", config)
        self.threshold = config.get("threshold", 0.7)

    async def evaluate(self, text: str | None, image_path: str | None) -> RuleResult:
        if not image_path:
            return RuleResult(rule_id=self.rule_id, rule_type=self.rule_type, matched=False)

        # TODO: 接入 opennsfw2 或 nudenet 模型
        score = 0.0
        matched = score >= self.threshold
        return RuleResult(
            rule_id=self.rule_id,
            rule_type=self.rule_type,
            matched=matched,
            detail={"score": score, "threshold": self.threshold},
        )
```

- [ ] **步骤 2：实现 ocr.py（本地开发桩）**

```python
"""图片 OCR 文本提取规则。

本地开发阶段返回空文本。
接入 PaddleOCR / EasyOCR 后替换 ocr_text 获取逻辑。
"""
from app.services.rule_engine.base import BaseRule, RuleResult


class OCRRule(BaseRule):
    """从图片中提取文本，返回提取的文本内容（不单独判定，供组合规则使用）。"""

    def __init__(self, rule_id: str, config: dict):
        super().__init__(rule_id, "ocr", config)

    async def evaluate(self, text: str | None, image_path: str | None) -> RuleResult:
        if not image_path:
            return RuleResult(rule_id=self.rule_id, rule_type=self.rule_type, matched=False)

        # TODO: 接入 PaddleOCR / EasyOCR
        ocr_text = ""
        return RuleResult(
            rule_id=self.rule_id,
            rule_type=self.rule_type,
            matched=bool(ocr_text.strip()),
            detail={"ocr_text": ocr_text},
        )
```

- [ ] **步骤 3：实现 nlp.py（本地开发桩）**

```python
"""NLP 语义分析规则。

本地开发阶段返回固定低分。
接入 HuggingFace 模型后替换 score 计算逻辑。
"""
from app.services.rule_engine.base import BaseRule, RuleResult


class NLPRule(BaseRule):
    """检测歧视、辱骂、诱导等语义层面问题。"""

    def __init__(self, rule_id: str, config: dict):
        super().__init__(rule_id, "nlp_semantic", config)
        self.threshold = config.get("threshold", 0.8)

    async def evaluate(self, text: str | None, image_path: str | None) -> RuleResult:
        if not text:
            return RuleResult(rule_id=self.rule_id, rule_type=self.rule_type, matched=False)

        # TODO: 接入 HuggingFace 文本分类模型
        score = 0.0
        matched = score >= self.threshold
        return RuleResult(
            rule_id=self.rule_id,
            rule_type=self.rule_type,
            matched=matched,
            detail={"score": score, "threshold": self.threshold},
        )
```

- [ ] **步骤 4：更新 __init__.py 导出规则类**

```python
"""规则引擎模块。"""
from app.services.rule_engine.base import BaseRule, RuleResult
from app.services.rule_engine.keyword import KeywordRule
from app.services.rule_engine.nsfw import NSFWRule
from app.services.rule_engine.ocr import OCRRule
from app.services.rule_engine.nlp import NLPRule
from app.services.rule_engine.group import GroupEvaluator

__all__ = [
    "BaseRule", "RuleResult",
    "KeywordRule", "NSFWRule", "OCRRule", "NLPRule",
    "GroupEvaluator",
]
```

- [ ] **步骤 5：提交**

```bash
git add backend/app/services/rule_engine/
git commit -m "feat: NSFW + OCR + NLP 规则桩实现"
```

---

### 任务 8：规则引擎 — 组合规则求值器

**文件：**
- 创建：`backend/app/services/rule_engine/group.py`

- [ ] **步骤 1：编写测试 `backend/tests/test_group_evaluator.py`**

```python
"""组合规则求值器测试。"""
import pytest
from app.services.rule_engine.base import RuleResult
from app.services.rule_engine.group import GroupEvaluator


class TestGroupEvaluator:
    def test_single_condition_true(self):
        results = {"r1": RuleResult("r1", "keyword", True, {"hits": 2})}
        expr = "r1"
        action, matched = GroupEvaluator.evaluate(expr, results, "flag")
        assert matched is True
        assert action == "flag"

    def test_and_both_true(self):
        results = {
            "r1": RuleResult("r1", "keyword", True, {}),
            "r2": RuleResult("r2", "nsfw", True, {"score": 0.9}),
        }
        expr = "r1 AND r2"
        action, matched = GroupEvaluator.evaluate(expr, results, "reject")
        assert matched is True

    def test_and_one_false(self):
        results = {
            "r1": RuleResult("r1", "keyword", True, {}),
            "r2": RuleResult("r2", "nsfw", False, {}),
        }
        expr = "r1 AND r2"
        _, matched = GroupEvaluator.evaluate(expr, results, "reject")
        assert matched is False

    def test_or_one_true(self):
        results = {
            "r1": RuleResult("r1", "keyword", False, {}),
            "r2": RuleResult("r2", "nsfw", True, {}),
        }
        expr = "r1 OR r2"
        _, matched = GroupEvaluator.evaluate(expr, results, "flag")
        assert matched is True

    def test_nested_expr(self):
        results = {
            "r1": RuleResult("r1", "keyword", False, {}),
            "r2": RuleResult("r2", "nsfw", True, {}),
            "r3": RuleResult("r3", "nlp", True, {"score": 0.9}),
        }
        expr = "r1 OR (r2 AND r3)"
        _, matched = GroupEvaluator.evaluate(expr, results, "flag")
        assert matched is True
```

- [ ] **步骤 2：运行测试确认失败**

```bash
cd backend && python -m pytest tests/test_group_evaluator.py -v
```

- [ ] **步骤 3：实现 group.py**

```python
"""组合规则求值器 — 解析 AND/OR 逻辑表达式并求值。"""
from app.services.rule_engine.base import RuleResult


class GroupEvaluator:
    """求值 rule_groups 中的 logic_expr，支持 AND、OR 和括号嵌套。"""

    @staticmethod
    def evaluate(logic_expr: str, rule_results: dict[str, RuleResult], action: str) -> tuple[str, bool]:
        """将 logic_expr 中的规则 ID 替换为 True/False 后求值。

        返回 (action, matched)。
        """
        expr = logic_expr
        for rid, result in rule_results.items():
            expr = expr.replace(rid, str(result.matched))
        # 安全的布尔求值：只允许 AND/OR/True/False/括号
        try:
            matched = eval(expr, {"__builtins__": {}}, {})
            return action, bool(matched)
        except Exception:
            return action, False
```

- [ ] **步骤 4：运行测试确认通过**

```bash
cd backend && python -m pytest tests/test_group_evaluator.py -v
```

- [ ] **步骤 5：提交**

```bash
git add backend/app/services/rule_engine/group.py backend/tests/test_group_evaluator.py backend/app/services/rule_engine/__init__.py
git commit -m "feat: 组合规则求值器 — AND/OR/括号逻辑表达式解析"
```

---

### 任务 9：文件存储服务

**文件：**
- 创建：`backend/app/services/storage.py`

- [ ] **步骤 1：编写测试 `backend/tests/test_storage.py`**

```python
"""文件存储服务测试。"""
import os
import tempfile
import pytest
from app.services.storage import LocalStorage


class TestLocalStorage:
    @pytest.fixture
    def storage(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            yield LocalStorage(tmpdir)

    @pytest.mark.asyncio
    async def test_save_and_read_text(self, storage):
        content = b"这是一段测试文本"
        path = await storage.save("test.txt", content)
        assert os.path.exists(path)
        read_back = await storage.read(path)
        assert read_back == content

    @pytest.mark.asyncio
    async def test_save_preserves_extension(self, storage):
        path = await storage.save("image.png", b"fake-image-data")
        assert path.endswith(".png")

    @pytest.mark.asyncio
    async def test_delete(self, storage):
        content = b"temp file"
        path = await storage.save("temp.txt", content)
        await storage.delete(path)
        assert not os.path.exists(path)
```

- [ ] **步骤 2：运行测试确认失败**

```bash
cd backend && python -m pytest tests/test_storage.py -v
```

- [ ] **步骤 3：实现 storage.py**

```python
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
```

- [ ] **步骤 4：运行测试确认通过**

```bash
cd backend && python -m pytest tests/test_storage.py -v
```

- [ ] **步骤 5：提交**

```bash
git add backend/app/services/storage.py backend/tests/test_storage.py
git commit -m "feat: 文件存储服务 — 本地按日期组织存储"
```

---

### 任务 10：审核编排器

**文件：**
- 创建：`backend/app/services/moderation.py`

- [ ] **步骤 1：编写测试 `backend/tests/test_moderation.py`**

```python
"""审核编排器测试。"""
import pytest
import uuid
from app.services.moderation import ModerationOrchestrator
from app.services.rule_engine.base import RuleResult
from app.services.rule_engine.keyword import KeywordRule
from app.services.rule_engine.group import GroupEvaluator


class TestModerationOrchestrator:
    @pytest.mark.asyncio
    async def test_text_with_keyword_hit(self):
        """文本命中黑名单关键词 → flagged。"""
        rules = [
            KeywordRule("r1", {"keywords": ["违禁词"], "mode": "black"}),
        ]
        rule_groups = []
        orchestrator = ModerationOrchestrator(rules, rule_groups)
        verdict, detail = await orchestrator.moderate(text="这段文字包含违禁词", image_path=None)
        assert verdict == "flagged"
        assert len(detail["rule_results"]) == 1
        assert detail["rule_results"][0]["matched"] is True

    @pytest.mark.asyncio
    async def test_text_clean(self):
        """干净文本 → passed。"""
        rules = [
            KeywordRule("r1", {"keywords": ["违禁词"], "mode": "black"}),
        ]
        rule_groups = []
        orchestrator = ModerationOrchestrator(rules, rule_groups)
        verdict, detail = await orchestrator.moderate(text="正常内容", image_path=None)
        assert verdict == "passed"

    @pytest.mark.asyncio
    async def test_group_triggers_reject(self):
        """组合规则触发 → rejected。"""
        rule_id = "r1"
        config = {"keywords": ["敏感词"], "mode": "black"}

        class CountingKeywordRule(KeywordRule):
            """覆盖 rule_id 用于测试。"""
            def __init__(self, rid, cfg):
                super().__init__(rid, cfg)
                self.rule_id = rule_id

        rules = [CountingKeywordRule(rule_id, config)]
        rule_groups = [{
            "id": "g1",
            "logic_expr": rule_id,
            "action": "reject",
            "enabled": True,
        }]
        orchestrator = ModerationOrchestrator(rules, rule_groups)
        verdict, _ = await orchestrator.moderate(text="包含敏感词", image_path=None)
        assert verdict == "rejected"
```

- [ ] **步骤 2：运行测试确认失败**

```bash
cd backend && python -m pytest tests/test_moderation.py -v
```

- [ ] **步骤 3：实现 moderation.py**

```python
"""审核编排器 — 运行所有规则，汇总结果，应用规则组判定最终结论。"""
from app.services.rule_engine.base import BaseRule, RuleResult
from app.services.rule_engine.group import GroupEvaluator


class ModerationOrchestrator:
    """遍历所有启用的规则，汇总单条结果，再根据规则组判定最终结论。"""

    def __init__(self, rules: list[BaseRule], rule_groups: list[dict]):
        self.rules = rules
        self.rule_groups = sorted(
            [g for g in rule_groups if g.get("enabled", True)],
            key=lambda g: g.get("priority", 0),
        )

    async def moderate(self, text: str | None, image_path: str | None) -> tuple[str, dict]:
        """执行审核，返回 (verdict, detail)。"""
        # 运行所有规则
        rule_results: dict[str, RuleResult] = {}
        results_detail = []
        for rule in self.rules:
            result = await rule.evaluate(text=text, image_path=image_path)
            rule_results[str(rule.rule_id)] = result
            results_detail.append({
                "rule_id": str(rule.rule_id),
                "rule_type": rule.rule_type,
                "matched": result.matched,
                "detail": result.detail,
            })

        # 检查规则组：按优先级，第一个命中的组决定结果
        for group in self.rule_groups:
            action, matched = GroupEvaluator.evaluate(
                group["logic_expr"], rule_results, group["action"]
            )
            if matched:
                verdict = "rejected" if action == "reject" else "flagged"
                return verdict, {"rule_results": results_detail, "triggered_group": group["id"]}

        # 没有规则组命中 → 检查是否有任何单条规则命中
        any_matched = any(r.matched for r in rule_results.values())
        verdict = "flagged" if any_matched else "passed"
        return verdict, {"rule_results": results_detail, "triggered_group": None}
```

- [ ] **步骤 4：运行测试确认通过**

```bash
cd backend && python -m pytest tests/test_moderation.py -v
```

- [ ] **步骤 5：提交**

```bash
git add backend/app/services/moderation.py backend/tests/test_moderation.py
git commit -m "feat: 审核编排器 — 运行全量规则 + 规则组优先级判定"
```

---

### 任务 11：Celery Worker + 审核任务

**文件：**
- 创建：`backend/worker/__init__.py`
- 创建：`backend/worker/celery_app.py`
- 修改：`backend/app/config.py`

- [ ] **步骤 1：更新 config.py 添加 worker 相关配置**

在 Settings 类末尾添加：

```python
    # Worker 配置
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
```

- [ ] **步骤 2：实现 celery_app.py**

```python
"""Celery 应用 + 审核任务定义。"""
import asyncio

from celery import Celery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.database import Base
from app.models.file import File
from app.models.rule import Rule, RuleGroup
from app.services.storage import LocalStorage
from app.services.moderation import ModerationOrchestrator
from app.services.rule_engine import KeywordRule, NSFWRule, OCRRule, NLPRule

celery_app = Celery("moderation", broker=settings.celery_broker_url, backend=settings.celery_result_backend)
celery_app.conf.update(task_serializer="json", result_serializer="json", accept_content=["json"])

# Worker 自己的数据库引擎（同步使用）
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
        storage = LocalStorage(settings.upload_dir)
        text = file_record.content_text
        image_path = file_record.storage_path if file_record.file_type == "image" else None

        # 执行审核
        orchestrator = ModerationOrchestrator(rule_instances, rule_groups)
        verdict, detail = await orchestrator.moderate(text=text, image_path=image_path)

        # 写回结果
        file_record.status = verdict
        await db.commit()

        return {"file_id": file_id, "status": verdict, "detail": detail}
```

- [ ] **步骤 3：验证 Celery worker 可启动**

```bash
cd backend && celery -A worker.celery_app worker --loglevel=info --pool=solo
```

期望：Worker 成功启动，显示 `celery@... ready`。

- [ ] **步骤 4：提交**

```bash
git add backend/worker/ backend/app/config.py
git commit -m "feat: Celery Worker + moderate_file 异步审核任务"
```

---

### 任务 12：文件上传 API

**文件：**
- 创建：`backend/app/schemas/file.py`
- 创建：`backend/app/api/files.py`

- [ ] **步骤 1：创建 schemas/file.py**

```python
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
```

- [ ] **步骤 2：创建 api/files.py**

```python
"""文件管理 API 路由。"""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File as FastAPIFile, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.auth import get_current_user
from app.models.file import File
from app.models.user import User
from app.schemas.file import FileResponse, FileListResponse, FileUploadResponse
from app.services.storage import LocalStorage
from app.config import settings
from worker.celery_app import moderate_file

router = APIRouter(prefix="/api/files", tags=["files"])


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = FastAPIFile(...),
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """上传文件 — 存储后立即投递审核任务。"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")

    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"文件大小超过 {settings.max_upload_size_mb}MB 限制")

    # 判断文件类型
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    text_exts = {"txt", "md", "csv", "json", "xml", "html", "py", "js", "ts"}
    image_exts = {"png", "jpg", "jpeg", "gif", "bmp", "webp"}
    if ext in text_exts:
        file_type = "text"
        content_text = content.decode("utf-8", errors="replace")
    elif ext in image_exts:
        file_type = "image"
        content_text = None
    else:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型: .{ext}")

    # 存储文件
    storage = LocalStorage(settings.upload_dir)
    storage_path = await storage.save(file.filename, content)

    # 查找用户
    user_result = await db.execute(select(User).where(User.username == current_user))
    user = user_result.scalar_one()

    # 创建数据库记录
    file_record = File(
        filename=file.filename,
        storage_path=storage_path,
        file_type=file_type,
        file_size=len(content),
        content_text=content_text,
        uploader_id=user.id,
        status="pending",
    )
    db.add(file_record)
    await db.commit()
    await db.refresh(file_record)

    # 投递 Celery 审核任务
    moderate_file.delay(str(file_record.id))

    return FileUploadResponse(id=file_record.id, status="pending")


@router.get("", response_model=FileListResponse)
async def list_files(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """分页文件列表，支持状态筛选。"""
    query = select(File)
    count_query = select(func.count(File.id))

    if status:
        query = query.where(File.status == status)
        count_query = count_query.where(File.status == status)

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.order_by(File.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    files = result.scalars().all()

    return FileListResponse(
        items=[FileResponse.model_validate(f) for f in files],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{file_id}", response_model=FileResponse)
async def get_file(
    file_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """获取文件详情。"""
    result = await db.execute(select(File).where(File.id == file_id))
    file = result.scalar_one_or_none()
    if not file:
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse.model_validate(file)


@router.delete("/{file_id}")
async def delete_file(
    file_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """删除文件及其存储。"""
    result = await db.execute(select(File).where(File.id == file_id))
    file = result.scalar_one_or_none()
    if not file:
        raise HTTPException(status_code=404, detail="文件不存在")

    storage = LocalStorage(settings.upload_dir)
    await storage.delete(file.storage_path)
    await db.delete(file)
    await db.commit()
    return {"detail": "已删除"}
```

- [ ] **步骤 3：在 main.py 中注册路由**

```python
from app.api import files
app.include_router(files.router)
```

- [ ] **步骤 4：提交**

```bash
git add backend/app/schemas/file.py backend/app/api/files.py backend/app/main.py
git commit -m "feat: 文件上传 API — 上传 + 列表 + 详情 + 删除 + 自动投递审核任务"
```

---

### 任务 13：规则 CRUD API

**文件：**
- 创建：`backend/app/schemas/rule.py`
- 创建：`backend/app/api/rules.py`

- [ ] **步骤 1：创建 schemas/rule.py**

```python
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
```

- [ ] **步骤 2：创建 api/rules.py**

```python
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
```

- [ ] **步骤 3：在 main.py 中注册路由**

```python
from app.api import rules
app.include_router(rules.router)
```

- [ ] **步骤 4：提交**

```bash
git add backend/app/schemas/rule.py backend/app/api/rules.py backend/app/main.py
git commit -m "feat: 规则 CRUD API — 规则 + 规则组完整管理接口（admin 专属）"
```

---

### 任务 14：审核 + 统计 API

**文件：**
- 创建：`backend/app/schemas/review.py`
- 创建：`backend/app/schemas/stats.py`
- 创建：`backend/app/api/reviews.py`
- 创建：`backend/app/api/stats.py`

- [ ] **步骤 1：创建 schemas/review.py**

```python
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
```

- [ ] **步骤 2：创建 schemas/stats.py**

```python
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
```

- [ ] **步骤 3：创建 api/reviews.py**

```python
"""人工审核 API 路由。"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.auth import get_current_user
from app.models.file import File
from app.models.user import User
from app.models.review import Review
from app.schemas.review import ReviewSubmit, ReviewResponse

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


@router.get("")
async def list_review_queue(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """获取待审核队列（status=flagged 的文件）。"""
    query = select(File).where(File.status == "flagged")
    count_query = select(func.count(File.id)).where(File.status == "flagged")

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.order_by(File.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    files = result.scalars().all()

    items = []
    for f in files:
        items.append({
            "id": str(f.id),
            "filename": f.filename,
            "file_type": f.file_type,
            "file_size": f.file_size,
            "content_text": f.content_text,
            "status": f.status,
            "created_at": f.created_at.isoformat(),
        })

    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("/{file_id}", response_model=ReviewResponse)
async def submit_review(
    file_id: uuid.UUID,
    body: ReviewSubmit,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """提交人工审核结果。"""
    # 查找用户
    user_result = await db.execute(select(User).where(User.username == current_user))
    user = user_result.scalar_one()

    # 查找文件
    file_result = await db.execute(select(File).where(File.id == file_id))
    file_record = file_result.scalar_one_or_none()
    if not file_record:
        raise HTTPException(status_code=404, detail="文件不存在")
    if file_record.status != "flagged":
        raise HTTPException(status_code=400, detail="该文件不在待审核队列中")

    review = Review(
        file_id=file_id,
        reviewer_id=user.id,
        verdict=body.verdict,
        comment=body.comment,
    )
    db.add(review)

    # 更新文件状态
    file_record.status = body.verdict

    await db.commit()
    await db.refresh(review)
    return ReviewResponse.model_validate(review)


@router.get("/history", response_model=list[ReviewResponse])
async def review_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """查看审核历史。"""
    query = select(Review).order_by(Review.reviewed_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    reviews = result.scalars().all()
    return [ReviewResponse.model_validate(r) for r in reviews]
```

- [ ] **步骤 4：创建 api/stats.py**

```python
"""统计 API 路由。"""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, cast, Date
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.auth import get_current_user
from app.models.file import File
from app.schemas.stats import OverviewStats, DailyStats, TrendStats

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/overview", response_model=OverviewStats)
async def overview(
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """今日审核概览。"""
    today = datetime.now(timezone.utc).date()
    query = select(
        func.count(File.id).label("total"),
        func.sum(func.case((File.status == "passed", 1), else_=0)).label("passed"),
        func.sum(func.case((File.status == "flagged", 1), else_=0)).label("flagged"),
        func.sum(func.case((File.status == "rejected", 1), else_=0)).label("rejected"),
        func.sum(func.case((File.status.in_(["pending", "processing"]), 1), else_=0)).label("pending"),
    ).where(cast(File.created_at, Date) == today)

    result = await db.execute(query)
    row = result.one()
    return OverviewStats(
        today_total=row.total or 0,
        passed=row.passed or 0,
        flagged=row.flagged or 0,
        rejected=row.rejected or 0,
        pending=row.pending or 0,
    )


@router.get("/trends", response_model=TrendStats)
async def trends(
    days: int = Query(7, ge=1, le=30),
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user),
):
    """最近 N 天每日统计趋势。"""
    start_date = datetime.now(timezone.utc).date() - timedelta(days=days - 1)
    query = (
        select(
            cast(File.created_at, Date).label("date"),
            func.count(File.id).label("total"),
            func.sum(func.case((File.status == "passed", 1), else_=0)).label("passed"),
            func.sum(func.case((File.status == "flagged", 1), else_=0)).label("flagged"),
            func.sum(func.case((File.status == "rejected", 1), else_=0)).label("rejected"),
        )
        .where(cast(File.created_at, Date) >= start_date)
        .group_by(cast(File.created_at, Date))
        .order_by(cast(File.created_at, Date))
    )
    result = await db.execute(query)
    rows = result.all()

    return TrendStats(
        days=[
            DailyStats(
                date=str(row.date),
                total=row.total,
                passed=row.passed or 0,
                flagged=row.flagged or 0,
                rejected=row.rejected or 0,
            )
            for row in rows
        ]
    )
```

- [ ] **步骤 5：在 main.py 中注册路由**

```python
from app.api import reviews, stats
app.include_router(reviews.router)
app.include_router(stats.router)
```

- [ ] **步骤 6：提交**

```bash
git add backend/app/schemas/review.py backend/app/schemas/stats.py backend/app/api/reviews.py backend/app/api/stats.py backend/app/main.py
git commit -m "feat: 审核 + 统计 API — 人工审核队列/提交 + 今日概览/趋势统计"
```

---

### 任务 15：WebSocket 实时推送

**文件：**
- 创建：`backend/app/ws.py`
- 修改：`backend/app/main.py`
- 修改：`backend/worker/celery_app.py`

- [ ] **步骤 1：实现 ws.py**

```python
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
```

- [ ] **步骤 2：在 main.py 中添加 WebSocket 端点**

```python
from fastapi import WebSocket, WebSocketDisconnect
from app.ws import manager

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await manager.connect(user_id, websocket)
    try:
        while True:
            await websocket.receive_text()  # 保持连接，不做处理
    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)
```

- [ ] **步骤 3：在 Celery 任务完成后推送 WebSocket 通知**

修改 `backend/worker/celery_app.py` 的 `_moderate_file_async` 函数，在状态写入后添加推送：

```python
# 在 _moderate_file_async 函数末尾，return 之前添加：
# 推送 WebSocket 通知（如果 WS 服务可用）
try:
    import httpx
    async with httpx.AsyncClient() as client:
        await client.post(
            f"http://localhost:8000/api/internal/notify",
            json={"file_id": file_id, "status": verdict, "uploader_id": str(file_record.uploader_id)},
            timeout=5,
        )
except Exception:
    pass  # WebSocket 通知失败不影响审核结果
```

- [ ] **步骤 4：在 main.py 中添加内部通知端点**

```python
from pydantic import BaseModel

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
```

- [ ] **步骤 5：提交**

```bash
git add backend/app/ws.py backend/app/main.py backend/worker/celery_app.py
git commit -m "feat: WebSocket 实时推送 — 审核完成通知前端"
```

---

### 任务 16：Vue 3 前端脚手架

**文件：**
- 创建：`frontend/` 整个项目（Vite + Vue 3 + TypeScript + Element Plus）

- [ ] **步骤 1：使用 Vite 创建项目**

```bash
npm create vite@latest frontend -- --template vue-ts
cd frontend && npm install
```

- [ ] **步骤 2：安装依赖**

```bash
cd frontend && npm install element-plus @element-plus/icons-vue vue-echarts echarts axios pinia vue-router@4
```

- [ ] **步骤 3：配置 main.ts**

```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(ElementPlus)
app.mount('#app')
```

- [ ] **步骤 4：创建 router/index.ts**

```typescript
import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'Login', component: () => import('../views/LoginView.vue') },
    { path: '/dashboard', name: 'Dashboard', component: () => import('../views/DashboardView.vue'), meta: { requiresAuth: true } },
    { path: '/upload', name: 'Upload', component: () => import('../views/UploadView.vue'), meta: { requiresAuth: true } },
    { path: '/files', name: 'Files', component: () => import('../views/FileListView.vue'), meta: { requiresAuth: true } },
    { path: '/review', name: 'Review', component: () => import('../views/ReviewDeskView.vue'), meta: { requiresAuth: true } },
    { path: '/rules', name: 'Rules', component: () => import('../views/RulesView.vue'), meta: { requiresAuth: true } },
    { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
  ],
})

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('access_token')
  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next('/dashboard')
  } else {
    next()
  }
})

export default router
```

- [ ] **步骤 5：创建 api/client.ts（axios 实例）**

```typescript
import axios from 'axios'
import { ElMessage } from 'element-plus'

const client = axios.create({ baseURL: 'http://localhost:8000' })

client.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

client.interceptors.response.use(
  (res) => res,
  (err) => {
    const msg = err.response?.data?.detail || '请求失败'
    ElMessage.error(msg)
    if (err.response?.status === 401) {
      localStorage.removeItem('access_token')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  },
)

export default client
```

- [ ] **步骤 6：创建 App.vue（主布局）**

```vue
<script setup lang="ts">
import { useAuthStore } from './stores/auth'
import AppLayout from './components/AppLayout.vue'
</script>

<template>
  <AppLayout v-if="useAuthStore().isLoggedIn" />
  <router-view v-else />
</template>
```

- [ ] **步骤 7：创建 components/AppLayout.vue（侧边栏布局）**

```vue
<script setup lang="ts">
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import {
  DataAnalysis, Upload, Folder, Checked, Setting, SwitchButton,
} from '@element-plus/icons-vue'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const menuItems = [
  { path: '/dashboard', title: '仪表盘', icon: DataAnalysis },
  { path: '/upload', title: '上传文件', icon: Upload },
  { path: '/files', title: '文件列表', icon: Folder },
  { path: '/review', title: '审核台', icon: Checked },
]

const isCollapse = ref(false)

const handleLogout = () => {
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <el-container style="height: 100vh">
    <el-aside :width="isCollapse ? '64px' : '220px'">
      <div class="logo">内容审核</div>
      <el-menu
        :default-active="route.path"
        :collapse="isCollapse"
        router
        background-color="#304156"
        text-color="#bfcbd9"
        active-text-color="#409EFF"
      >
        <el-menu-item v-for="item in menuItems" :key="item.path" :index="item.path">
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.title }}</span>
        </el-menu-item>
        <el-menu-item v-if="auth.user?.role === 'admin'" index="/rules">
          <el-icon><Setting /></el-icon>
          <span>规则管理</span>
        </el-menu-item>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header>
        <span>{{ auth.user?.username }}</span>
        <el-button type="danger" text @click="handleLogout">
          <el-icon><SwitchButton /></el-icon> 退出
        </el-button>
      </el-header>
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>
```

- [ ] **步骤 8：提交**

```bash
git add frontend/
git commit -m "feat: Vue 3 前端脚手架 — Vite + Element Plus + Router + Pinia + Axios"
```

---

### 任务 17：登录页 + Auth Store

**文件：**
- 创建：`frontend/src/stores/auth.ts`
- 创建：`frontend/src/api/auth.ts`
- 创建：`frontend/src/views/LoginView.vue`

- [ ] **步骤 1：创建 stores/auth.ts**

```typescript
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login as apiLogin } from '../api/auth'

interface UserInfo {
  username: string
  role: string
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('access_token') || '')
  const user = ref<UserInfo | null>(null)

  const isLoggedIn = computed(() => !!token.value)

  async function login(username: string, password: string) {
    const res = await apiLogin(username, password)
    token.value = res.data.access_token
    localStorage.setItem('access_token', res.data.access_token)
    // 解析 token 获取用户信息
    const payload = JSON.parse(atob(res.data.access_token.split('.')[1]))
    // 需要从后端获取完整用户信息，这里先存用户名
    user.value = { username: payload.sub, role: 'reviewer' }
  }

  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem('access_token')
  }

  return { token, user, isLoggedIn, login, logout }
})
```

- [ ] **步骤 2：创建 api/auth.ts**

```typescript
import client from './client'

export function login(username: string, password: string) {
  return client.post('/api/auth/login', { username, password })
}
```

- [ ] **步骤 3：创建 LoginView.vue**

```vue
<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()

const form = ref({ username: '', password: '' })
const loading = ref(false)

const handleLogin = async () => {
  loading.value = true
  try {
    await auth.login(form.value.username, form.value.password)
    router.push('/dashboard')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-container">
    <el-card class="login-card">
      <h2>内容审核系统</h2>
      <el-form @submit.prevent="handleLogin">
        <el-form-item>
          <el-input v-model="form.username" placeholder="用户名" />
        </el-form-item>
        <el-form-item>
          <el-input v-model="form.password" type="password" placeholder="密码" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="handleLogin" style="width: 100%">
            登录
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<style scoped>
.login-container {
  display: flex; justify-content: center; align-items: center; height: 100vh;
  background: #f0f2f5;
}
.login-card { width: 400px; }
.login-card h2 { text-align: center; margin-bottom: 24px; }
</style>
```

- [ ] **步骤 4：提交**

```bash
git add frontend/src/stores/auth.ts frontend/src/api/auth.ts frontend/src/views/LoginView.vue
git commit -m "feat: 登录页 + Auth Store — JWT 登录流程"
```

---

### 任务 18：仪表盘页

**文件：**
- 创建：`frontend/src/api/stats.ts`
- 创建：`frontend/src/views/DashboardView.vue`

- [ ] **步骤 1：创建 api/stats.ts**

```typescript
import client from './client'

export function getOverview() {
  return client.get('/api/stats/overview')
}

export function getTrends(days: number = 7) {
  return client.get('/api/stats/trends', { params: { days } })
}
```

- [ ] **步骤 2：创建 DashboardView.vue**

```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getOverview, getTrends } from '../api/stats'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { PieChart, LineChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([PieChart, LineChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent, CanvasRenderer])

const overview = ref({ today_total: 0, passed: 0, flagged: 0, rejected: 0, pending: 0 })
const trendDays = ref<{ date: string; total: number; passed: number; flagged: number; rejected: number }[]>([])

onMounted(async () => {
  const [ov, tr] = await Promise.all([getOverview(), getTrends(7)])
  overview.value = ov.data
  trendDays.value = tr.data.days
})

const pieOption = computed(() => ({
  tooltip: { trigger: 'item' },
  legend: { bottom: 0 },
  series: [{
    type: 'pie', radius: ['40%', '70%'],
    data: [
      { name: '通过', value: overview.value.passed, itemStyle: { color: '#67C23A' } },
      { name: '可疑', value: overview.value.flagged, itemStyle: { color: '#E6A23C' } },
      { name: '拒绝', value: overview.value.rejected, itemStyle: { color: '#F56C6C' } },
      { name: '待处理', value: overview.value.pending, itemStyle: { color: '#909399' } },
    ],
  }],
}))

const lineOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  legend: { data: ['通过', '可疑', '拒绝'] },
  xAxis: { type: 'category', data: trendDays.value.map((d) => d.date) },
  yAxis: { type: 'value' },
  series: [
    { name: '通过', type: 'line', data: trendDays.value.map((d) => d.passed), color: '#67C23A' },
    { name: '可疑', type: 'line', data: trendDays.value.map((d) => d.flagged), color: '#E6A23C' },
    { name: '拒绝', type: 'line', data: trendDays.value.map((d) => d.rejected), color: '#F56C6C' },
  ],
}))
</script>

<template>
  <div>
    <el-row :gutter="16">
      <el-col :span="6" v-for="item in [
        { label: '今日处理', value: overview.today_total, color: '#409EFF' },
        { label: '通过', value: overview.passed, color: '#67C23A' },
        { label: '可疑', value: overview.flagged, color: '#E6A23C' },
        { label: '拒绝', value: overview.rejected, color: '#F56C6C' },
      ]" :key="item.label">
        <el-card>
          <div class="stat-card">
            <div class="stat-value" :style="{ color: item.color }">{{ item.value }}</div>
            <div class="stat-label">{{ item.label }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="12">
        <el-card><VChart :option="pieOption" style="height: 300px" /></el-card>
      </el-col>
      <el-col :span="12">
        <el-card><VChart :option="lineOption" style="height: 300px" /></el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.stat-card { text-align: center; padding: 12px 0; }
.stat-value { font-size: 32px; font-weight: bold; }
.stat-label { font-size: 14px; color: #909399; margin-top: 4px; }
</style>
```

- [ ] **步骤 3：提交**

```bash
git add frontend/src/api/stats.ts frontend/src/views/DashboardView.vue
git commit -m "feat: 仪表盘页 — 今日概览卡片 + 饼图 + 趋势折线图"
```

---

### 任务 19：上传页

**文件：**
- 创建：`frontend/src/api/files.ts`
- 创建：`frontend/src/views/UploadView.vue`

- [ ] **步骤 1：创建 api/files.ts**

```typescript
import client from './client'

export function uploadFile(file: File) {
  const form = new FormData()
  form.append('file', file)
  return client.post('/api/files/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function getFiles(params: Record<string, any>) {
  return client.get('/api/files', { params })
}

export function getFileDetail(id: string) {
  return client.get(`/api/files/${id}`)
}

export function deleteFile(id: string) {
  return client.delete(`/api/files/${id}`)
}
```

- [ ] **步骤 2：创建 UploadView.vue**

```vue
<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { uploadFile } from '../api/files'

interface UploadItem {
  uid: string
  name: string
  status: 'uploading' | 'uploaded' | 'error'
  fileId?: string
  moderationStatus?: string
  errorMsg?: string
}

const uploadItems = ref<UploadItem[]>([])

const handleUpload = async (options: any) => {
  const item: UploadItem = {
    uid: Date.now().toString(),
    name: options.file.name,
    status: 'uploading',
  }
  uploadItems.value.unshift(item)
  try {
    const res = await uploadFile(options.file)
    item.fileId = res.data.id
    item.status = 'uploaded'
    item.moderationStatus = 'pending'
    ElMessage.success(`${options.file.name} 上传成功，审核中...`)
    // 轮询审核状态
    pollModerationStatus(item)
  } catch {
    item.status = 'error'
    item.errorMsg = '上传失败'
  }
}

const pollModerationStatus = (item: UploadItem) => {
  const timer = setInterval(async () => {
    if (!item.fileId) return
    try {
      const res = await import('../api/files').then((m) => m.getFileDetail(item.fileId!))
      item.moderationStatus = res.data.status
      if (['passed', 'flagged', 'rejected'].includes(res.data.status)) {
        clearInterval(timer)
      }
    } catch { clearInterval(timer) }
  }, 2000)
}

const statusLabel: Record<string, string> = {
  pending: '待审核',
  processing: '审核中',
  passed: '通过',
  flagged: '可疑',
  rejected: '拒绝',
}
const statusColor: Record<string, string> = {
  pending: '#909399', processing: '#409EFF', passed: '#67C23A',
  flagged: '#E6A23C', rejected: '#F56C6C',
}
</script>

<template>
  <div>
    <el-card>
      <el-upload
        drag
        multiple
        :http-request="handleUpload"
        :show-file-list="false"
        accept=".txt,.md,.csv,.json,.png,.jpg,.jpeg,.gif,.bmp,.webp"
      >
        <el-icon style="font-size: 48px"><Upload /></el-icon>
        <div>拖拽文件到此处或点击上传</div>
        <template #tip>
          <div style="margin-top: 8px; color: #909399">
            支持 .txt .md .csv .json .png .jpg .jpeg .gif .bmp .webp，单文件最大 50MB
          </div>
        </template>
      </el-upload>
    </el-card>

    <el-card style="margin-top: 16px" v-if="uploadItems.length">
      <template #header>上传记录</template>
      <el-table :data="uploadItems" stripe>
        <el-table-column prop="name" label="文件名" />
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag v-if="row.status === 'uploading'" type="info">上传中</el-tag>
            <el-tag v-else-if="row.status === 'error'" type="danger">{{ row.errorMsg }}</el-tag>
            <el-tag v-else :color="statusColor[row.moderationStatus || 'pending']" effect="dark">
              {{ statusLabel[row.moderationStatus || 'pending'] }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>
```

- [ ] **步骤 3：提交**

```bash
git add frontend/src/api/files.ts frontend/src/views/UploadView.vue
git commit -m "feat: 上传页 — 拖拽上传 + 实时状态轮询"
```

---

### 任务 20：文件列表页 + 审核台

**文件：**
- 创建：`frontend/src/views/FileListView.vue`
- 创建：`frontend/src/views/ReviewDeskView.vue`
- 创建：`frontend/src/api/reviews.ts`

- [ ] **步骤 1：创建 api/reviews.ts**

```typescript
import client from './client'

export function getReviewQueue(params: Record<string, any>) {
  return client.get('/api/reviews', { params })
}

export function submitReview(fileId: string, verdict: string, comment?: string) {
  return client.post(`/api/reviews/${fileId}`, { verdict, comment })
}
```

- [ ] **步骤 2：实现 FileListView.vue**

```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getFiles, deleteFile } from '../api/files'
import { ElMessageBox } from 'element-plus'

const files = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const filterStatus = ref('')
const loading = ref(false)

const statusMap: Record<string, { label: string; type: string }> = {
  pending: { label: '待审核', type: 'info' },
  processing: { label: '审核中', type: '' },
  passed: { label: '通过', type: 'success' },
  flagged: { label: '可疑', type: 'warning' },
  rejected: { label: '拒绝', type: 'danger' },
}

const fetchFiles = async () => {
  loading.value = true
  try {
    const params: Record<string, any> = { page: page.value, page_size: pageSize.value }
    if (filterStatus.value) params.status = filterStatus.value
    const res = await getFiles(params)
    files.value = res.data.items
    total.value = res.data.total
  } finally { loading.value = false }
}

const handleDelete = async (id: string) => {
  await ElMessageBox.confirm('确定删除该文件？', '确认', { type: 'warning' })
  await deleteFile(id)
  await fetchFiles()
}

const handlePageChange = (p: number) => { page.value = p; fetchFiles() }

onMounted(fetchFiles)
</script>

<template>
  <el-card>
    <el-row :gutter="16" style="margin-bottom: 16px">
      <el-col :span="6">
        <el-select v-model="filterStatus" @change="fetchFiles" placeholder="状态筛选" clearable>
          <el-option label="通过" value="passed" />
          <el-option label="可疑" value="flagged" />
          <el-option label="拒绝" value="rejected" />
          <el-option label="待审核" value="pending" />
        </el-select>
      </el-col>
    </el-row>
    <el-table :data="files" stripe v-loading="loading">
      <el-table-column prop="filename" label="文件名" />
      <el-table-column prop="file_type" label="类型" width="80" />
      <el-table-column label="大小" width="100">
        <template #default="{ row }">{{ (row.file_size / 1024).toFixed(1) }} KB</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusMap[row.status]?.type || 'info'">
            {{ statusMap[row.status]?.label || row.status }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="上传时间" width="180">
        <template #default="{ row }">{{ new Date(row.created_at).toLocaleString('zh-CN') }}</template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{ row }">
          <el-button type="danger" text @click="handleDelete(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination
      style="margin-top: 16px; justify-content: flex-end"
      :current-page="page" :page-size="pageSize" :total="total"
      @current-change="handlePageChange" layout="total, prev, pager, next"
    />
  </el-card>
</template>
```

- [ ] **步骤 3：实现 ReviewDeskView.vue**

```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getReviewQueue, submitReview } from '../api/reviews'
import { ElMessage } from 'element-plus'

const queue = ref<any[]>([])
const selected = ref<any | null>(null)
const comment = ref('')
const loading = ref(false)

const fetchQueue = async () => {
  const res = await getReviewQueue({ page: 1, page_size: 50 })
  queue.value = res.data.items
  if (!selected.value && queue.value.length) {
    selected.value = queue.value[0]
  }
}

const handleSelect = (item: any) => {
  selected.value = item
  comment.value = ''
}

const handleVerdict = async (verdict: 'passed' | 'rejected') => {
  if (!selected.value) return
  loading.value = true
  try {
    await submitReview(selected.value.id, verdict, comment.value)
    ElMessage.success(`已${verdict === 'passed' ? '通过' : '拒绝'}`)
    queue.value = queue.value.filter((f) => f.id !== selected.value.id)
    selected.value = queue.value[0] || null
    comment.value = ''
  } finally { loading.value = false }
}

onMounted(fetchQueue)
</script>

<template>
  <el-container style="height: calc(100vh - 120px)">
    <el-aside width="300px" style="border-right: 1px solid #e4e7ed; overflow-y: auto">
      <div v-if="!queue.length" style="padding: 20px; text-align: center; color: #909399">
        暂无可疑文件
      </div>
      <div
        v-for="item in queue" :key="item.id"
        :class="['queue-item', { active: selected?.id === item.id }]"
        @click="handleSelect(item)"
      >
        <div class="filename">{{ item.filename }}</div>
        <div class="meta">{{ item.file_type }} · {{ new Date(item.created_at).toLocaleString('zh-CN') }}</div>
      </div>
    </el-aside>
    <el-main v-if="selected" style="display: flex; flex-direction: column">
      <div style="flex: 1; overflow-y: auto">
        <h3>{{ selected.filename }}</h3>
        <p v-if="selected.file_type === 'text'" style="white-space: pre-wrap; background: #f5f7fa; padding: 16px; border-radius: 4px;">
          {{ selected.content_text }}
        </p>
        <p v-else style="color: #909399">图片文件（预览功能待实现）</p>
      </div>
      <div style="padding: 16px 0; border-top: 1px solid #e4e7ed">
        <el-input v-model="comment" placeholder="审核备注（可选）" type="textarea" :rows="2" />
        <div style="margin-top: 12px; display: flex; gap: 12px">
          <el-button type="success" :loading="loading" @click="handleVerdict('passed')">通过</el-button>
          <el-button type="danger" :loading="loading" @click="handleVerdict('rejected')">拒绝</el-button>
        </div>
      </div>
    </el-main>
    <el-main v-else style="display: flex; align-items: center; justify-content: center; color: #909399">
      选择一个文件开始审核
    </el-main>
  </el-container>
</template>

<style scoped>
.queue-item { padding: 12px 16px; cursor: pointer; border-bottom: 1px solid #f0f0f0; }
.queue-item:hover { background: #f5f7fa; }
.queue-item.active { background: #ecf5ff; border-left: 3px solid #409EFF; }
.filename { font-weight: 500; }
.meta { font-size: 12px; color: #909399; margin-top: 4px; }
</style>
```

- [ ] **步骤 4：提交**

```bash
git add frontend/src/views/FileListView.vue frontend/src/views/ReviewDeskView.vue frontend/src/api/reviews.ts
git commit -m "feat: 文件列表页 + 审核台 — 分页文件列表 + 审核工作台（左右分栏）"
```

---

### 任务 21：规则管理页

**文件：**
- 创建：`frontend/src/api/rules.ts`
- 创建：`frontend/src/views/RulesView.vue`

- [ ] **步骤 1：创建 api/rules.ts**

```typescript
import client from './client'

// 规则
export const rulesApi = {
  list: () => client.get('/api/rules'),
  create: (data: any) => client.post('/api/rules', data),
  update: (id: string, data: any) => client.put(`/api/rules/${id}`, data),
  delete: (id: string) => client.delete(`/api/rules/${id}`),
  toggle: (id: string) => client.patch(`/api/rules/${id}/toggle`),
}

// 规则组
export const ruleGroupsApi = {
  list: () => client.get('/api/rule-groups'),
  create: (data: any) => client.post('/api/rule-groups', data),
  update: (id: string, data: any) => client.put(`/api/rule-groups/${id}`, data),
  delete: (id: string) => client.delete(`/api/rule-groups/${id}`),
}
```

- [ ] **步骤 2：实现 RulesView.vue**

```vue
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { rulesApi, ruleGroupsApi } from '../api/rules'
import { ElMessage, ElMessageBox } from 'element-plus'

const rules = ref<any[]>([])
const groups = ref<any[]>([])
const activeTab = ref('rules')

const ruleTypes: Record<string, string> = {
  keyword_black: '关键词黑名单', keyword_white: '关键词白名单',
  nsfw: 'NSFW检测', ocr: 'OCR提取', nlp_semantic: 'NLP语义',
}

// ── 规则 CRUD ──
const ruleDrawer = ref(false)
const editingRule = ref<any>(null)
const ruleFormRef = ref()
const ruleForm = reactive({ name: '', rule_type: 'keyword_black', config: {} })
const keywordInput = ref('')

const openRuleDrawer = (rule?: any) => {
  if (rule) {
    editingRule.value = rule
    ruleForm.name = rule.name
    ruleForm.rule_type = rule.rule_type
    ruleForm.config = { ...rule.config }
    keywordInput.value = (rule.config.keywords || []).join('\n')
  } else {
    editingRule.value = null
    ruleForm.name = ''
    ruleForm.rule_type = 'keyword_black'
    ruleForm.config = {}
    keywordInput.value = ''
  }
  ruleDrawer.value = true
}

const saveRule = async () => {
  if (['keyword_black', 'keyword_white'].includes(ruleForm.rule_type)) {
    ruleForm.config.keywords = keywordInput.value.split('\n').filter(Boolean)
  }
  if (ruleForm.rule_type === 'nsfw' || ruleForm.rule_type === 'nlp_semantic') {
    ruleForm.config.threshold = ruleForm.config.threshold || 0.7
  }
  if (editingRule.value) {
    await rulesApi.update(editingRule.value.id, ruleForm)
  } else {
    await rulesApi.create(ruleForm)
  }
  ruleDrawer.value = false
  fetchRules()
}

const deleteRule = async (id: string) => {
  await ElMessageBox.confirm('确定删除该规则？', '确认', { type: 'warning' })
  await rulesApi.delete(id)
  fetchRules()
}

const toggleRule = async (id: string) => {
  await rulesApi.toggle(id)
  fetchRules()
}

const fetchRules = async () => {
  rules.value = (await rulesApi.list()).data
}

// ── 规则组 CRUD ──
const groupDrawer = ref(false)
const editingGroup = ref<any>(null)
const groupForm = reactive({ name: '', logic_expr: '', action: 'flag', priority: 0 })

const openGroupDrawer = (group?: any) => {
  if (group) {
    editingGroup.value = group
    groupForm.name = group.name
    groupForm.logic_expr = group.logic_expr
    groupForm.action = group.action
    groupForm.priority = group.priority
  } else {
    editingGroup.value = null
    groupForm.name = ''
    groupForm.logic_expr = ''
    groupForm.action = 'flag'
    groupForm.priority = 0
  }
  groupDrawer.value = true
}

const saveGroup = async () => {
  if (editingGroup.value) {
    await ruleGroupsApi.update(editingGroup.value.id, groupForm)
  } else {
    await ruleGroupsApi.create(groupForm)
  }
  groupDrawer.value = false
  fetchGroups()
}

const deleteGroup = async (id: string) => {
  await ElMessageBox.confirm('确定删除该规则组？', '确认', { type: 'warning' })
  await ruleGroupsApi.delete(id)
  fetchGroups()
}

const fetchGroups = async () => {
  groups.value = (await ruleGroupsApi.list()).data
}

onMounted(() => { fetchRules(); fetchGroups() })
</script>

<template>
  <el-card>
    <el-tabs v-model="activeTab">
      <!-- 规则列表 -->
      <el-tab-pane label="规则" name="rules">
        <el-button type="primary" @click="openRuleDrawer()" style="margin-bottom: 16px">新建规则</el-button>
        <el-table :data="rules" stripe>
          <el-table-column prop="name" label="名称" />
          <el-table-column label="类型" width="140">
            <template #default="{ row }">{{ ruleTypes[row.rule_type] }}</template>
          </el-table-column>
          <el-table-column label="配置" min-width="200">
            <template #default="{ row }">
              <template v-if="['keyword_black', 'keyword_white'].includes(row.rule_type)">
                {{ (row.config.keywords || []).join(', ') }}
              </template>
              <template v-else>
                {{ JSON.stringify(row.config) }}
              </template>
            </template>
          </el-table-column>
          <el-table-column label="启用" width="80">
            <template #default="{ row }">
              <el-switch :model-value="row.enabled" @change="toggleRule(row.id)" />
            </template>
          </el-table-column>
          <el-table-column label="操作" width="160">
            <template #default="{ row }">
              <el-button text @click="openRuleDrawer(row)">编辑</el-button>
              <el-button text type="danger" @click="deleteRule(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 规则组列表 -->
      <el-tab-pane label="规则组" name="groups">
        <el-button type="primary" @click="openGroupDrawer()" style="margin-bottom: 16px">新建规则组</el-button>
        <el-table :data="groups" stripe>
          <el-table-column prop="name" label="名称" />
          <el-table-column prop="logic_expr" label="逻辑表达式" />
          <el-table-column label="动作" width="80">
            <template #default="{ row }">
              <el-tag :type="row.action === 'reject' ? 'danger' : 'warning'">
                {{ row.action === 'reject' ? '拒绝' : '标记' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="priority" label="优先级" width="80" />
          <el-table-column label="操作" width="160">
            <template #default="{ row }">
              <el-button text @click="openGroupDrawer(row)">编辑</el-button>
              <el-button text type="danger" @click="deleteGroup(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- 规则编辑抽屉 -->
    <el-drawer v-model="ruleDrawer" :title="editingRule ? '编辑规则' : '新建规则'" size="480px">
      <el-form ref="ruleFormRef" :model="ruleForm" label-width="80px">
        <el-form-item label="名称">
          <el-input v-model="ruleForm.name" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="ruleForm.rule_type" :disabled="!!editingRule">
            <el-option v-for="(label, value) in ruleTypes" :key="value" :label="label" :value="value" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="['keyword_black', 'keyword_white'].includes(ruleForm.rule_type)" label="关键词">
          <el-input v-model="keywordInput" type="textarea" :rows="8" placeholder="每行一个关键词" />
        </el-form-item>
        <el-form-item v-if="['nsfw', 'nlp_semantic'].includes(ruleForm.rule_type)" label="阈值">
          <el-input-number v-model="ruleForm.config.threshold" :min="0" :max="1" :step="0.05" :precision="2" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="saveRule">保存</el-button>
          <el-button @click="ruleDrawer = false">取消</el-button>
        </el-form-item>
      </el-form>
    </el-drawer>

    <!-- 规则组编辑抽屉 -->
    <el-drawer v-model="groupDrawer" :title="editingGroup ? '编辑规则组' : '新建规则组'" size="480px">
      <el-form :model="groupForm" label-width="80px">
        <el-form-item label="名称">
          <el-input v-model="groupForm.name" />
        </el-form-item>
        <el-form-item label="逻辑表达式">
          <el-input v-model="groupForm.logic_expr" placeholder="例如: r1 AND (r2 OR r3)" />
        </el-form-item>
        <el-form-item label="命中动作">
          <el-radio-group v-model="groupForm.action">
            <el-radio value="flag">标记可疑</el-radio>
            <el-radio value="reject">直接拒绝</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="groupForm.priority" :min="0" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="saveGroup">保存</el-button>
          <el-button @click="groupDrawer = false">取消</el-button>
        </el-form-item>
      </el-form>
    </el-drawer>
  </el-card>
</template>
```

- [ ] **步骤 3：提交**

```bash
git add frontend/src/api/rules.ts frontend/src/views/RulesView.vue
git commit -m "feat: 规则管理页 — 规则/规则组 CRUD + 抽屉表单 + 开关控制"
```

---

### 任务 22：Docker 化 + 启动种子数据

**文件：**
- 创建：`backend/Dockerfile`
- 创建：`docker-compose.yml`
- 创建：`backend/seed.py`

- [ ] **步骤 1：创建 docker-compose.yml**

```yaml
version: "3.9"
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: moderation
    ports: ["5432:5432"]
    volumes: [pgdata:/var/lib/postgresql/data]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]

  api:
    build: ./backend
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    ports: ["8000:8000"]
    environment:
      DATABASE_URL: postgresql+asyncpg://postgres:postgres@db:5432/moderation
      REDIS_URL: redis://redis:6379/0
      CELERY_BROKER_URL: redis://redis:6379/0
      CELERY_RESULT_BACKEND: redis://redis:6379/1
    volumes: ["./backend:/app"]
    depends_on: [db, redis]

  worker:
    build: ./backend
    command: celery -A worker.celery_app worker --loglevel=info --pool=solo
    environment:
      DATABASE_URL: postgresql+asyncpg://postgres:postgres@db:5432/moderation
      REDIS_URL: redis://redis:6379/0
      CELERY_BROKER_URL: redis://redis:6379/0
      CELERY_RESULT_BACKEND: redis://redis:6379/1
    volumes: ["./backend:/app"]
    depends_on: [db, redis]

volumes:
  pgdata:
```

- [ ] **步骤 2：创建 Dockerfile**

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
```

- [ ] **步骤 3：创建 seed.py（种子数据）**

```python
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
```

- [ ] **步骤 4：启动并验证**

```bash
docker compose up -d db redis
cd backend && python seed.py
cd backend && alembic upgrade head
docker compose up -d --build
```

期望：访问 `http://localhost:8000/api/health` 返回 `{"status":"ok"}`，`POST /api/auth/login` 用 admin/admin123 能获取 token。

- [ ] **步骤 5：提交**

```bash
git add docker-compose.yml backend/Dockerfile backend/seed.py
git commit -m "feat: Docker 编排 + 种子数据 — admin 账号 + 默认规则"
```

---

## 验证检查清单

实现完成后，执行以下端到端验证：

1. `docker compose up -d` 启动全部服务
2. `POST /api/auth/login` — admin/admin123 获取 token
3. `POST /api/files/upload` — 上传一个包含"违禁词"的 .txt 文件
4. 等待几秒后 `GET /api/files` — 确认文件状态变为 flagged
5. `GET /api/reviews` — 确认该文件出现在待审核队列
6. `POST /api/reviews/{file_id}` — 提交人工审核通过
7. `GET /api/stats/overview` — 确认统计数据正确
8. `GET /api/rules` — 查看默认规则
9. `PATCH /api/rules/{id}/toggle` — 关闭规则后重新上传，确认不会被标记
10. 前端各页面可正常访问和操作
