import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class BrokerageReport(Base):
    __tablename__ = "brokerage_reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    stock_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("stocks.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    brokerage_firm: Mapped[str] = mapped_column(String(100), nullable=False)
    analyst_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    target_price: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    opinion: Mapped[str | None] = mapped_column(String(50), nullable=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    pdf_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    qdrant_point_ids: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    is_embedded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    stock: Mapped["Stock | None"] = relationship("Stock", back_populates="brokerage_reports")  # noqa: F821

    __table_args__ = (
        Index("idx_brokerage_stock", "stock_id", "published_at"),
        Index("idx_brokerage_firm", "brokerage_firm"),
    )
