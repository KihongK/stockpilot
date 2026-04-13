import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Index, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Stock(Base):
    __tablename__ = "stocks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    name_ko: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    market: Mapped[str] = mapped_column(String(10), nullable=False)  # KOSPI / KOSDAQ
    sector: Mapped[str | None] = mapped_column(String(100), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    listing_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    dart_corp_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    prices: Mapped[list["StockPrice"]] = relationship(  # noqa: F821
        "StockPrice", back_populates="stock", cascade="all, delete-orphan"
    )
    realtime_price: Mapped["StockPriceRealtime | None"] = relationship(  # noqa: F821
        "StockPriceRealtime", back_populates="stock", uselist=False, cascade="all, delete-orphan"
    )
    financial_statements: Mapped[list["FinancialStatement"]] = relationship(  # noqa: F821
        "FinancialStatement", back_populates="stock", cascade="all, delete-orphan"
    )
    news_articles: Mapped[list["NewsArticle"]] = relationship(  # noqa: F821
        "NewsArticle", back_populates="stock"
    )
    brokerage_reports: Mapped[list["BrokerageReport"]] = relationship(  # noqa: F821
        "BrokerageReport", back_populates="stock"
    )
    watchlist_items: Mapped[list["WatchlistItem"]] = relationship(  # noqa: F821
        "WatchlistItem", back_populates="stock", cascade="all, delete-orphan"
    )
    alerts: Mapped[list["WatchlistAlert"]] = relationship(  # noqa: F821
        "WatchlistAlert", back_populates="stock", cascade="all, delete-orphan"
    )
    report_stocks: Mapped[list["ReportStock"]] = relationship(  # noqa: F821
        "ReportStock", back_populates="stock", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_stocks_symbol", "symbol"),
        Index("idx_stocks_market", "market"),
    )
