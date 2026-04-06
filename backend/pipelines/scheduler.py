import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)


def setup_scheduler(
    price_collector,
    news_collector,
    brokerage_collector,
    dart_collector,
) -> AsyncIOScheduler:
    """
    Set up APScheduler with all data collection jobs.

    Args:
        price_collector: PriceCollector instance
        news_collector: NaverNewsCollector instance
        brokerage_collector: BrokerageReportCollector instance
        dart_collector: DartCollector instance

    Returns:
        Configured AsyncIOScheduler (not yet started)
    """
    scheduler = AsyncIOScheduler()

    # Stock prices: daily at 16:00 KST (after market close)
    scheduler.add_job(
        price_collector.collect_daily_close,
        CronTrigger(hour=16, minute=0, timezone="Asia/Seoul"),
        id="daily_prices",
        name="Daily stock price collection",
        replace_existing=True,
    )

    # News: every 1 hour during market hours (09-16 KST)
    scheduler.add_job(
        news_collector.collect_all_tracked_stocks,
        CronTrigger(hour="9-16", minute=0, timezone="Asia/Seoul"),
        id="hourly_news",
        name="Hourly news collection (market hours)",
        replace_existing=True,
    )

    # News: every 4 hours off-hours
    scheduler.add_job(
        news_collector.collect_all_tracked_stocks,
        CronTrigger(hour="0,4,20", minute=0, timezone="Asia/Seoul"),
        id="offhours_news",
        name="Off-hours news collection",
        replace_existing=True,
    )

    # Brokerage reports: every 6 hours
    scheduler.add_job(
        brokerage_collector.collect_reports,
        CronTrigger(hour="*/6", minute=30, timezone="Asia/Seoul"),
        id="brokerage_reports",
        name="Brokerage report collection",
        replace_existing=True,
    )

    # DART financials: quarterly check (1st and 15th of Jan, Apr, Jul, Oct)
    scheduler.add_job(
        dart_collector.collect_all_stocks,
        CronTrigger(month="1,4,7,10", day="1,15", hour=6, timezone="Asia/Seoul"),
        id="dart_financials",
        name="DART financial statement collection",
        replace_existing=True,
    )

    # Sentiment analysis batch: every 2 hours
    scheduler.add_job(
        news_collector.run_sentiment_analysis,
        CronTrigger(hour="*/2", minute=15, timezone="Asia/Seoul"),
        id="sentiment_batch",
        name="Sentiment analysis batch",
        replace_existing=True,
    )

    logger.info("Scheduler configured with %d jobs", len(scheduler.get_jobs()))
    return scheduler
