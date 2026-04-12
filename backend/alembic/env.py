import asyncio
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# Import all models so Alembic can detect schema
from app.models.base import Base  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.stock import Stock  # noqa: F401
from app.models.stock_price import StockPrice, StockPriceRealtime  # noqa: F401
from app.models.financial_statement import FinancialStatement  # noqa: F401
from app.models.watchlist import Watchlist, WatchlistItem, WatchlistAlert  # noqa: F401
from app.models.news_article import NewsArticle  # noqa: F401
from app.models.brokerage_report import BrokerageReport  # noqa: F401
from app.models.report import Report, ReportStock  # noqa: F401
from app.models.agent_task import AgentTask  # noqa: F401
from app.models.chat import ChatSession, ChatMessage  # noqa: F401
from app.models.pipeline_run import PipelineRun  # noqa: F401
from app.models.persona import Persona  # noqa: F401
from app.models.workspace import Workspace  # noqa: F401
from app.models.activity_log import ActivityLog  # noqa: F401
from app.models.cron_job import CronJob, CronJobRun  # noqa: F401
from app.models.skill import Skill, CustomSkillRevision  # noqa: F401
from app.models.agent_skill_binding import AgentSkillBinding  # noqa: F401
from app.models.provider_credential import ProviderCredential  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# Override sqlalchemy.url from environment variable if set
database_url = os.getenv("DATABASE_URL")
if database_url:
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    elif database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+asyncpg://", 1)
    config.set_main_option("sqlalchemy.url", database_url)


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
