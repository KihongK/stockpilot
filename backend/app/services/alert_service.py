from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.stock import Stock
from app.models.watchlist import WatchlistAlert
from app.schemas.stock import StockResponse
from app.schemas.watchlist import AlertCreate, AlertResponse, AlertUpdate


class AlertService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_alerts(self, user_id: UUID) -> list[AlertResponse]:
        """List all active/triggered alerts for a user."""
        result = await self.db.execute(
            select(WatchlistAlert)
            .where(WatchlistAlert.user_id == user_id)
            .options(selectinload(WatchlistAlert.stock))
            .order_by(WatchlistAlert.created_at.desc())
        )
        alerts = result.scalars().all()
        return [self._to_response(a) for a in alerts]

    async def create_alert(self, user_id: UUID, body: AlertCreate) -> AlertResponse:
        """Create a new price/volume alert."""
        result = await self.db.execute(select(Stock).where(Stock.id == body.stock_id))
        stock = result.scalar_one_or_none()
        if stock is None:
            raise NotFoundError(f"Stock {body.stock_id} not found")

        alert = WatchlistAlert(
            user_id=user_id,
            stock_id=body.stock_id,
            alert_type=body.alert_type,
            threshold_value=body.threshold_value,
            status="active",
        )
        self.db.add(alert)
        await self.db.flush()
        await self.db.refresh(alert)

        alert.stock = stock
        return self._to_response(alert)

    async def update_alert(
        self, alert_id: UUID, user_id: UUID, body: AlertUpdate
    ) -> AlertResponse:
        """Update an existing alert."""
        alert = await self._get_owned(alert_id, user_id)
        if body.alert_type is not None:
            alert.alert_type = body.alert_type
        if body.threshold_value is not None:
            alert.threshold_value = body.threshold_value
        if body.status is not None:
            alert.status = body.status
        await self.db.flush()
        return self._to_response(alert)

    async def delete_alert(self, alert_id: UUID, user_id: UUID) -> None:
        """Delete an alert."""
        alert = await self._get_owned(alert_id, user_id)
        await self.db.delete(alert)

    async def check_alerts(self, stock_id: UUID, current_price: float) -> list[WatchlistAlert]:
        """Check and return triggered alerts for a given stock price."""
        result = await self.db.execute(
            select(WatchlistAlert).where(
                WatchlistAlert.stock_id == stock_id,
                WatchlistAlert.status == "active",
            )
        )
        alerts = result.scalars().all()
        triggered = []
        for alert in alerts:
            threshold = float(alert.threshold_value)
            if alert.alert_type == "price_above" and current_price >= threshold:
                triggered.append(alert)
            elif alert.alert_type == "price_below" and current_price <= threshold:
                triggered.append(alert)
        return triggered

    async def trigger_alert(self, alert: WatchlistAlert) -> None:
        """Mark an alert as triggered."""
        from datetime import UTC, datetime
        alert.status = "triggered"
        alert.triggered_at = datetime.now(UTC)

    async def _get_owned(self, alert_id: UUID, user_id: UUID) -> WatchlistAlert:
        result = await self.db.execute(
            select(WatchlistAlert)
            .where(WatchlistAlert.id == alert_id)
            .options(selectinload(WatchlistAlert.stock))
        )
        alert = result.scalar_one_or_none()
        if alert is None:
            raise NotFoundError(f"Alert {alert_id} not found")
        if alert.user_id != user_id:
            raise ForbiddenError()
        return alert

    def _to_response(self, alert: WatchlistAlert) -> AlertResponse:
        return AlertResponse(
            id=alert.id,
            stock=StockResponse.model_validate(alert.stock),
            alert_type=alert.alert_type,
            threshold_value=float(alert.threshold_value),
            status=alert.status,
            triggered_at=alert.triggered_at,
            created_at=alert.created_at,
        )
