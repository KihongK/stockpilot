import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class FinancialStatement(Base):
    __tablename__ = "financial_statements"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    stock_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("stocks.id", ondelete="CASCADE"), nullable=False
    )
    fiscal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    fiscal_quarter: Mapped[int] = mapped_column(Integer, nullable=False)
    report_type: Mapped[str] = mapped_column(String(20), nullable=False, default="consolidated")

    # Income Statement
    revenue: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    operating_profit: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    net_income: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    # Balance Sheet
    total_assets: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    total_liabilities: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    total_equity: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    # Cash Flow
    operating_cash_flow: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    investing_cash_flow: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    financing_cash_flow: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    # Ratios
    roe: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    roa: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    debt_ratio: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    per: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    pbr: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    eps: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    bps: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    dividend_yield: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)

    # Metadata
    dart_receipt_no: Mapped[str | None] = mapped_column(String(50), nullable=True)
    raw_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    stock: Mapped["Stock"] = relationship("Stock", back_populates="financial_statements")  # noqa: F821

    __table_args__ = (
        CheckConstraint("fiscal_quarter BETWEEN 1 AND 4", name="chk_fiscal_quarter"),
        UniqueConstraint(
            "stock_id", "fiscal_year", "fiscal_quarter", "report_type",
            name="uq_financial_statement"
        ),
        Index("idx_fin_stmts_stock", "stock_id", "fiscal_year", "fiscal_quarter"),
    )
