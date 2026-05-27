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
