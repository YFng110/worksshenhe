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
