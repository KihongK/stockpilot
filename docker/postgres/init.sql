-- =============================================================
-- EXTENSIONS
-- =============================================================
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- for text search

-- =============================================================
-- ENUM TYPES
-- =============================================================
CREATE TYPE user_role AS ENUM ('free', 'premium', 'admin');
CREATE TYPE market_type AS ENUM ('KOSPI', 'KOSDAQ');
CREATE TYPE report_status AS ENUM ('pending', 'generating', 'completed', 'failed');
CREATE TYPE agent_status AS ENUM ('queued', 'running', 'completed', 'failed', 'cancelled');
CREATE TYPE agent_type AS ENUM (
    'financial', 'news', 'research', 'community', 'analyst', 'report'
);
CREATE TYPE llm_provider AS ENUM ('claude', 'vllm');
CREATE TYPE alert_type AS ENUM ('price_above', 'price_below', 'percent_change', 'volume_spike');
CREATE TYPE alert_status AS ENUM ('active', 'triggered', 'disabled');
CREATE TYPE chat_role AS ENUM ('user', 'assistant', 'system');
CREATE TYPE pipeline_status AS ENUM ('idle', 'running', 'completed', 'failed');

-- =============================================================
-- USERS
-- =============================================================
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    name            VARCHAR(100) NOT NULL,
    role            user_role NOT NULL DEFAULT 'free',
    api_calls_today INT NOT NULL DEFAULT 0,
    api_calls_reset TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users (email);

-- =============================================================
-- STOCKS
-- =============================================================
CREATE TABLE stocks (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol          VARCHAR(20) NOT NULL UNIQUE,   -- e.g., '005930'
    name_ko         VARCHAR(100) NOT NULL,          -- 삼성전자
    name_en         VARCHAR(100),                   -- Samsung Electronics
    market          market_type NOT NULL,
    sector          VARCHAR(100),
    industry        VARCHAR(100),
    listing_date    DATE,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_stocks_symbol ON stocks (symbol);
CREATE INDEX idx_stocks_name_ko ON stocks USING gin (name_ko gin_trgm_ops);
CREATE INDEX idx_stocks_market ON stocks (market);

-- =============================================================
-- STOCK PRICES (partitioned by quarter for performance)
-- =============================================================
CREATE TABLE stock_prices (
    id              BIGSERIAL,
    stock_id        UUID NOT NULL REFERENCES stocks(id) ON DELETE CASCADE,
    price_date      DATE NOT NULL,
    open_price      BIGINT NOT NULL,        -- KRW (won), no decimals
    high_price      BIGINT NOT NULL,
    low_price       BIGINT NOT NULL,
    close_price     BIGINT NOT NULL,
    volume          BIGINT NOT NULL,
    change_rate     NUMERIC(8, 4),          -- percent change
    market_cap      BIGINT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (id, price_date)
) PARTITION BY RANGE (price_date);

-- Create partitions for 2026
CREATE TABLE stock_prices_2026_q1 PARTITION OF stock_prices
    FOR VALUES FROM ('2026-01-01') TO ('2026-04-01');
CREATE TABLE stock_prices_2026_q2 PARTITION OF stock_prices
    FOR VALUES FROM ('2026-04-01') TO ('2026-07-01');
CREATE TABLE stock_prices_2026_q3 PARTITION OF stock_prices
    FOR VALUES FROM ('2026-07-01') TO ('2026-10-01');
CREATE TABLE stock_prices_2026_q4 PARTITION OF stock_prices
    FOR VALUES FROM ('2026-10-01') TO ('2027-01-01');

-- Catch-all for historical data
CREATE TABLE stock_prices_historical PARTITION OF stock_prices
    FOR VALUES FROM ('2000-01-01') TO ('2026-01-01');

CREATE INDEX idx_stock_prices_stock_date ON stock_prices (stock_id, price_date DESC);
CREATE UNIQUE INDEX idx_stock_prices_unique ON stock_prices (stock_id, price_date);

-- =============================================================
-- STOCK PRICES REALTIME (latest intraday snapshot)
-- =============================================================
CREATE TABLE stock_prices_realtime (
    stock_id        UUID PRIMARY KEY REFERENCES stocks(id) ON DELETE CASCADE,
    current_price   BIGINT NOT NULL,
    change_amount   BIGINT NOT NULL DEFAULT 0,
    change_rate     NUMERIC(8, 4) NOT NULL DEFAULT 0,
    volume          BIGINT NOT NULL DEFAULT 0,
    high_price      BIGINT,
    low_price       BIGINT,
    open_price      BIGINT,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================================
-- FINANCIAL STATEMENTS
-- =============================================================
CREATE TABLE financial_statements (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    stock_id        UUID NOT NULL REFERENCES stocks(id) ON DELETE CASCADE,
    fiscal_year     INT NOT NULL,
    fiscal_quarter  INT NOT NULL CHECK (fiscal_quarter BETWEEN 1 AND 4),
    report_type     VARCHAR(20) NOT NULL DEFAULT 'consolidated', -- consolidated / separate
    -- Income Statement
    revenue             BIGINT,     -- 매출액
    operating_profit    BIGINT,     -- 영업이익
    net_income          BIGINT,     -- 당기순이익
    -- Balance Sheet
    total_assets        BIGINT,     -- 총자산
    total_liabilities   BIGINT,     -- 총부채
    total_equity        BIGINT,     -- 총자본
    -- Cash Flow
    operating_cash_flow BIGINT,     -- 영업활동현금흐름
    investing_cash_flow BIGINT,     -- 투자활동현금흐름
    financing_cash_flow BIGINT,     -- 재무활동현금흐름
    -- Ratios (pre-computed for query speed)
    roe                 NUMERIC(8, 4),
    roa                 NUMERIC(8, 4),
    debt_ratio          NUMERIC(8, 4),
    per                 NUMERIC(10, 2),
    pbr                 NUMERIC(10, 2),
    eps                 BIGINT,
    bps                 BIGINT,
    dividend_yield      NUMERIC(6, 4),
    -- Metadata
    dart_receipt_no     VARCHAR(50),    -- DART filing ID
    raw_data            JSONB,          -- full DART response
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (stock_id, fiscal_year, fiscal_quarter, report_type)
);

CREATE INDEX idx_fin_stmts_stock ON financial_statements (stock_id, fiscal_year DESC, fiscal_quarter DESC);

-- =============================================================
-- WATCHLISTS
-- =============================================================
CREATE TABLE watchlists (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            VARCHAR(100) NOT NULL DEFAULT 'My Watchlist',
    is_default      BOOLEAN NOT NULL DEFAULT FALSE,
    display_order   INT NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_watchlists_user ON watchlists (user_id);

-- =============================================================
-- WATCHLIST ITEMS (junction table)
-- =============================================================
CREATE TABLE watchlist_items (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    watchlist_id    UUID NOT NULL REFERENCES watchlists(id) ON DELETE CASCADE,
    stock_id        UUID NOT NULL REFERENCES stocks(id) ON DELETE CASCADE,
    display_order   INT NOT NULL DEFAULT 0,
    added_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (watchlist_id, stock_id)
);

CREATE INDEX idx_watchlist_items_watchlist ON watchlist_items (watchlist_id);

-- =============================================================
-- WATCHLIST ALERTS
-- =============================================================
CREATE TABLE watchlist_alerts (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    stock_id        UUID NOT NULL REFERENCES stocks(id) ON DELETE CASCADE,
    alert_type      alert_type NOT NULL,
    threshold_value NUMERIC(15, 4) NOT NULL,
    status          alert_status NOT NULL DEFAULT 'active',
    triggered_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_alerts_user ON watchlist_alerts (user_id, status);
CREATE INDEX idx_alerts_active ON watchlist_alerts (stock_id, status) WHERE status = 'active';

-- =============================================================
-- NEWS ARTICLES
-- =============================================================
CREATE TABLE news_articles (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    stock_id        UUID REFERENCES stocks(id) ON DELETE SET NULL,  -- nullable for market-wide news
    title           TEXT NOT NULL,
    content         TEXT,
    summary         TEXT,                   -- LLM-generated summary
    source          VARCHAR(100) NOT NULL,  -- 'naver', 'hankyung', etc.
    source_url      TEXT NOT NULL UNIQUE,
    author          VARCHAR(100),
    published_at    TIMESTAMPTZ NOT NULL,
    sentiment_score NUMERIC(5, 4),          -- -1.0 to 1.0
    sentiment_label VARCHAR(20),            -- positive / negative / neutral
    keywords        TEXT[],
    is_processed    BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_news_stock ON news_articles (stock_id, published_at DESC);
CREATE INDEX idx_news_published ON news_articles (published_at DESC);
CREATE INDEX idx_news_source_url ON news_articles (source_url);

-- =============================================================
-- BROKERAGE REPORTS (metadata; embeddings in Qdrant)
-- =============================================================
CREATE TABLE brokerage_reports (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    stock_id        UUID REFERENCES stocks(id) ON DELETE SET NULL,
    title           TEXT NOT NULL,
    brokerage_firm  VARCHAR(100) NOT NULL,  -- 증권사
    analyst_name    VARCHAR(100),
    target_price    BIGINT,
    opinion         VARCHAR(50),            -- 매수/중립/매도
    source_url      TEXT NOT NULL UNIQUE,
    pdf_url         TEXT,
    summary         TEXT,                   -- LLM-generated summary
    published_at    TIMESTAMPTZ NOT NULL,
    qdrant_point_ids TEXT[],                -- references to Qdrant vectors
    is_embedded     BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_brokerage_stock ON brokerage_reports (stock_id, published_at DESC);
CREATE INDEX idx_brokerage_firm ON brokerage_reports (brokerage_firm);

-- =============================================================
-- REPORTS (AI-generated analysis reports)
-- =============================================================
CREATE TABLE reports (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title           VARCHAR(500) NOT NULL,
    report_type     VARCHAR(50) NOT NULL DEFAULT 'comprehensive',
    status          report_status NOT NULL DEFAULT 'pending',
    content         JSONB,
    content_markdown TEXT,
    tags            TEXT[],
    is_public       BOOLEAN NOT NULL DEFAULT FALSE,
    error_message   TEXT,
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_reports_user ON reports (user_id, created_at DESC);
CREATE INDEX idx_reports_status ON reports (status);
CREATE INDEX idx_reports_tags ON reports USING gin (tags);

-- =============================================================
-- REPORT-STOCK JUNCTION
-- =============================================================
CREATE TABLE report_stocks (
    report_id       UUID NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    stock_id        UUID NOT NULL REFERENCES stocks(id) ON DELETE CASCADE,
    PRIMARY KEY (report_id, stock_id)
);

-- =============================================================
-- AGENT TASKS (tracks individual agent executions)
-- =============================================================
CREATE TABLE agent_tasks (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id       UUID REFERENCES reports(id) ON DELETE SET NULL,
    chat_message_id UUID,                   -- FK added after chat_messages created
    agent_type      agent_type NOT NULL,
    status          agent_status NOT NULL DEFAULT 'queued',
    llm_provider    llm_provider,
    -- Input/Output
    input_params    JSONB NOT NULL DEFAULT '{}',
    output_data     JSONB,
    error_message   TEXT,
    -- Metrics
    tokens_used     INT DEFAULT 0,
    cost_usd        NUMERIC(10, 6) DEFAULT 0,
    duration_ms     INT,
    retry_count     INT NOT NULL DEFAULT 0,
    -- Timestamps
    queued_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_agent_tasks_report ON agent_tasks (report_id);
CREATE INDEX idx_agent_tasks_status ON agent_tasks (status);

-- =============================================================
-- CHAT SESSIONS
-- =============================================================
CREATE TABLE chat_sessions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title           VARCHAR(255),
    stock_context   UUID REFERENCES stocks(id),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    message_count   INT NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_chat_sessions_user ON chat_sessions (user_id, updated_at DESC);

-- =============================================================
-- CHAT MESSAGES
-- =============================================================
CREATE TABLE chat_messages (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id      UUID NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role            chat_role NOT NULL,
    content         TEXT NOT NULL,
    agent_context   JSONB,
    tokens_used     INT DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_chat_messages_session ON chat_messages (session_id, created_at);

-- Add FK from agent_tasks to chat_messages
ALTER TABLE agent_tasks
    ADD CONSTRAINT fk_agent_tasks_chat_message
    FOREIGN KEY (chat_message_id) REFERENCES chat_messages(id) ON DELETE SET NULL;

-- =============================================================
-- DATA PIPELINE STATUS (tracks collection job runs)
-- =============================================================
CREATE TABLE pipeline_runs (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_name   VARCHAR(100) NOT NULL,
    status          pipeline_status NOT NULL DEFAULT 'idle',
    records_processed INT DEFAULT 0,
    records_failed  INT DEFAULT 0,
    error_log       JSONB,
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    next_run_at     TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_pipeline_runs_name ON pipeline_runs (pipeline_name, started_at DESC);

-- =============================================================
-- UPDATED_AT TRIGGER
-- =============================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply to relevant tables
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_stocks_updated_at BEFORE UPDATE ON stocks
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_financial_statements_updated_at BEFORE UPDATE ON financial_statements
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_watchlists_updated_at BEFORE UPDATE ON watchlists
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_reports_updated_at BEFORE UPDATE ON reports
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_chat_sessions_updated_at BEFORE UPDATE ON chat_sessions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =============================================================================
-- PERSONA SYSTEM
-- =============================================================================

CREATE TABLE personas (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            VARCHAR(100) NOT NULL UNIQUE,
    display_name    VARCHAR(200) NOT NULL,
    avatar          VARCHAR(500),
    system_prompt   TEXT NOT NULL,
    llm_provider    VARCHAR(20) NOT NULL,
    llm_model       VARCHAR(100) NOT NULL,
    persona_type    VARCHAR(20) NOT NULL DEFAULT 'user_custom',
    role            VARCHAR(20) NOT NULL DEFAULT 'agent',
    workspace_id    UUID,
    config          JSONB NOT NULL DEFAULT '{}',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_personas_workspace_id ON personas (workspace_id);
CREATE INDEX idx_personas_role ON personas (role);
CREATE INDEX idx_personas_persona_type ON personas (persona_type);

CREATE TABLE workspaces (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name                VARCHAR(100) NOT NULL UNIQUE,
    description         TEXT NOT NULL DEFAULT '',
    manager_persona_id  UUID REFERENCES personas(id) ON DELETE SET NULL,
    config              JSONB NOT NULL DEFAULT '{}',
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_workspaces_manager_persona_id ON workspaces (manager_persona_id);

-- Add deferred FK from personas to workspaces (circular reference)
ALTER TABLE personas ADD CONSTRAINT fk_personas_workspace
    FOREIGN KEY (workspace_id) REFERENCES workspaces(id) ON DELETE SET NULL;

CREATE TABLE activity_logs (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id      UUID REFERENCES chat_sessions(id) ON DELETE SET NULL,
    persona_id      UUID REFERENCES personas(id) ON DELETE SET NULL,
    workspace_id    UUID REFERENCES workspaces(id) ON DELETE SET NULL,
    action_type     VARCHAR(30) NOT NULL,
    summary         TEXT NOT NULL,
    metadata        JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_activity_logs_created_at ON activity_logs (created_at);
CREATE INDEX idx_activity_logs_persona_created ON activity_logs (persona_id, created_at);
CREATE INDEX idx_activity_logs_workspace_created ON activity_logs (workspace_id, created_at);

CREATE TABLE cron_jobs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name                VARCHAR(200) NOT NULL,
    description         TEXT NOT NULL DEFAULT '',
    creator_type        VARCHAR(20) NOT NULL,
    creator_persona_id  UUID REFERENCES personas(id) ON DELETE SET NULL,
    target_persona_id   UUID NOT NULL REFERENCES personas(id) ON DELETE CASCADE,
    workspace_id        UUID REFERENCES workspaces(id) ON DELETE SET NULL,
    cron_expression     VARCHAR(100) NOT NULL,
    task_template       JSONB NOT NULL,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    last_run_at         TIMESTAMPTZ,
    next_run_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_cron_jobs_target_persona ON cron_jobs (target_persona_id);
CREATE INDEX idx_cron_jobs_workspace ON cron_jobs (workspace_id);
CREATE INDEX idx_cron_jobs_is_active ON cron_jobs (is_active);

CREATE TABLE cron_job_runs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cron_job_id         UUID NOT NULL REFERENCES cron_jobs(id) ON DELETE CASCADE,
    status              VARCHAR(20) NOT NULL DEFAULT 'queued',
    result_summary      TEXT,
    output_session_id   UUID REFERENCES chat_sessions(id) ON DELETE SET NULL,
    output_report_id    UUID REFERENCES reports(id) ON DELETE SET NULL,
    duration_ms         INTEGER,
    error_message       TEXT,
    started_at          TIMESTAMPTZ,
    completed_at        TIMESTAMPTZ
);

CREATE INDEX idx_cron_job_runs_job_started ON cron_job_runs (cron_job_id, started_at);
CREATE INDEX idx_cron_job_runs_status ON cron_job_runs (status);

-- Extend chat_sessions
ALTER TABLE chat_sessions ADD COLUMN persona_id UUID REFERENCES personas(id) ON DELETE SET NULL;
ALTER TABLE chat_sessions ADD COLUMN workspace_id UUID REFERENCES workspaces(id) ON DELETE SET NULL;

-- Extend agent_tasks
ALTER TABLE agent_tasks ADD COLUMN requester_persona_id UUID REFERENCES personas(id) ON DELETE SET NULL;
ALTER TABLE agent_tasks ADD COLUMN target_persona_id UUID REFERENCES personas(id) ON DELETE SET NULL;
ALTER TABLE agent_tasks ADD COLUMN workspace_id UUID REFERENCES workspaces(id) ON DELETE SET NULL;
ALTER TABLE agent_tasks ADD COLUMN delegated_via VARCHAR(20);
ALTER TABLE agent_tasks ADD COLUMN parent_task_id UUID REFERENCES agent_tasks(id) ON DELETE SET NULL;
CREATE INDEX idx_agent_tasks_target_persona ON agent_tasks (target_persona_id);
CREATE INDEX idx_agent_tasks_workspace ON agent_tasks (workspace_id);
