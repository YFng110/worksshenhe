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
