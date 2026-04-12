# Phase 2 Entry — Auth + Stock Dashboard (Full Scope E2E)

- Plan ID: `phase2-entry-2026-04-12`
- Source spec: `.omc/specs/deep-interview-phase2-entry.md` (ambiguity 11%)
- Target branch: `feature/phase2-dashboard` (branched from `feature/phase1-completion`)
- Mode: consensus (ralplan), iteration 2/5 (revised after Architect REVISE + Critic ITERATE)
- Generated: 2026-04-12

---

## 1. Requirements Summary

Deliver a working end-to-end Phase 2 demo on StockPilot: a real user can register, log in, land on a dashboard populated with real seeded KOSPI+KOSDAQ data, browse per-symbol detail pages (price, OHLCV, financials, news, brokerage reports), and log out cleanly. Scope folds in MEDIUM issues #7 (chat GET messages), #8 (React Query auth gates), and #9 (market news endpoint), plus a one-time real-data seed through the backend pipelines (DART + pykrx + Naver news + brokerage/Qdrant). Quality gates (`make test-backend`, `cd frontend && pnpm build`, `make lint`) must pass. Documentation (`STATUS.md`, `STRUCTURE.md`, `ISSUES.md`, `ROADMAP.md`) gets updated in the same branch as part of completion.

---

## 2. RALPLAN-DR Summary

### Principles (non-negotiables)

1. **Quality gates before commit** — `make test-backend`, `cd frontend && pnpm build`, `make lint` must all pass. No `--no-verify`.
2. **Idempotent seed pipelines** — every pipeline uses `ON CONFLICT` upserts; rerunning never duplicates rows.
3. **Auth gate enforced both server + client** — server enforces `get_current_user` on all `/stocks/*` and `/chat/*` endpoints; client uses `enabled: !!accessToken` guard in every React Query hook.
4. **No mocks in demo path** — real DART/KIS/pykrx/Naver data in the 3 demo symbols; empty/error states handled but never the default.
5. **Service-layer discipline** — new backend endpoints use constructor-injected services, lazy router imports, `BaseSchema` + `PaginatedResponse[T]`, custom exceptions.

### Decision Drivers (top 3)

1. **Demo readiness > completeness** — 3 demo flows must pass end-to-end; exhaustive coverage (all KOSPI200 with full financials) is a stretch goal, not a gate.
2. **Real data > mocks** — keys are available; use them. Mock only as last-resort fallback for a single unavailable source.
3. **Idempotency > speed** — pipelines designed for safe reruns first, throughput second. Seeding a single symbol twice must not corrupt data.

### Viable Options (major architectural choice: data pipeline orchestration)

The spec requires running seed pipelines and preserving idempotency. There are three reasonable ways to drive them for Phase 2.

**Option A — Make targets invoking one-shot Python scripts (CHOSEN)**
- Add `make seed-stocks`, `make seed-prices`, `make seed-financials`, `make seed-news`, `make seed-reports`, plus meta `make seed-all`. Each target runs a script under `scripts/` that instantiates the corresponding collector from `backend/pipelines/`.
- Pros: matches existing `scripts/seed_stocks.py` and `scripts/run_initial_collection.py` conventions; zero new infra; easy to rerun per-domain; fits CLAUDE.md (`make` is the documented entrypoint); easy to log per-domain row counts for acceptance.
- Cons: manual operator invocation; no built-in cron. Recovery requires human decision.

**Option B — APScheduler running in-process inside FastAPI**
- Pros: lives inside existing backend; scheduler already scaffolded (`backend/pipelines/scheduler.py`).
- Cons: couples seed (one-time) with schedule (ongoing) prematurely; makes Phase 2 scope blurry (now we're wiring cron); harder to verify "ran once for seed"; harms idempotency debugging because jobs rerun asynchronously during demo prep; APScheduler + async SQLAlchemy edge cases (long-running jobs holding sessions) add risk.

**Option C — Celery worker + Redis broker**
- Pros: scales later; durable retries.
- Cons: massive setup tax (new worker service, result backend, task routing, monitoring) for a one-time seed; Phase 8 infra leakage; no existing Celery code; violates "demo readiness > completeness."

**Decision: Option A.** Reasons: minimum surface area, fastest path to a verifiable seed, clean parity with existing `scripts/` directory, easy rollback (just delete a make target). Options B/C are deferred to Phase 4+/Phase 8.

### Secondary Decision — `stock_prices` partitioning (HB3)

The `stock_prices` ORM uses `id BigInteger autoincrement` primary key, which is incompatible with PostgreSQL native partitioning by `price_date` (partition key must be part of every uniqueness constraint including the PK). Three options considered:

- **(a) Defer partitioning to Phase 8 (CHOSEN)** — keep the table non-partitioned; `ON CONFLICT (stock_id, price_date) DO UPDATE` works on the unique constraint without partitioning. Remove the misleading docstring line and document as deferred.
- (b) Restructure PK to `(id, price_date)` composite and partition now — rejected: schema churn in Phase 2 without demo benefit; migration complexity high.
- (c) Drop `id` entirely and use `(stock_id, price_date)` as PK — rejected: breaks existing FK assumptions; refactor blast radius large.

**Decision: (a) Defer.** Document in `stock_price.py` docstring: `# Partitioning deferred to Phase 8 (deployment optimization)`.

**Invalidation rationale for alternatives:**
- B invalidated by Principle 3 (demo readiness) and risk of conflating one-time seed with recurring schedule work that is explicitly in the Phase 2 Non-Goals (cron is Phase 4+).
- C invalidated by Phase-8 scope leakage; adding a broker/worker for a one-time seed is a project-wide infra change out of Phase 2 scope.

### Secondary Viable Options (frontend auth gate strategy)

**Option F1 — `useEffect` mount + `enabled: !!accessToken` in each hook (CHOSEN)**
- Pros: no Next 16 middleware reshuffle; consistent with existing Zustand `persist` hydration; avoids SSR/hydration mismatch explicitly called out in the spec risk register; easy to unit-test at hook level.
- Cons: every hook touched; small amount of boilerplate; brief race between hydration and first render (mitigated with `isMounted` guard).

**Option F2 — Middleware-based redirect (`middleware.ts` at app root)**
- Pros: centralized; no per-hook change.
- Cons: Next 16 middleware APIs differ per `frontend/AGENTS.md` ("This is NOT the Next.js you know"); tokens live in `localStorage` via Zustand persist, invisible to edge middleware; would require rewriting auth to use cookies. Out of scope.

**Decision: F1.** F2 invalidated because Zustand `persist` stores tokens in `localStorage`, which server-side Next middleware cannot read without re-architecting auth to cookies — that is Phase 7/8 work.

---

## 3. Acceptance Criteria (testable)

### Demo Flow 1 — Sign up → Log in → Dashboard

| # | Criterion | Verification command / action |
|---|-----------|-------------------------------|
| 1.1 | `POST /api/v1/auth/register` returns 201 + tokens for valid payload | `curl -X POST localhost:8000/api/v1/auth/register -d '{"email":"demo@x.io","password":"Demo1234!","name":"Demo"}' -H 'content-type: application/json'` → status 201, JSON has `accessToken` |
| 1.2 | `POST /api/v1/auth/login` returns 200 + access+refresh tokens | curl login, check `accessToken` + `refreshToken` in response |
| 1.3 | `GET /api/v1/auth/me` with Bearer returns current user | curl with `Authorization: Bearer <token>` → 200, email matches |
| 1.4 | `/dashboard` renders without 401 and widgets show seeded data | Manual: log in via UI, navigate to `/dashboard`. Expect market overview numbers, recent-reports list (or empty state with data present in DB), market news list ≥ 1 item for top-30 symbols |
| 1.5 | 401 triggers token refresh | Manual: in devtools set `accessToken` to expired JWT → refresh button → page still loads, network panel shows one 401 followed by `/auth/refresh` 200 then retried request 200 |

### Demo Flow 2 — Search stock → Detail with real data

| # | Criterion | Verification |
|---|-----------|--------------|
| 2.1 | `GET /api/v1/stocks?q=삼성` returns paginated KOSPI/KOSDAQ items | `curl ...q=삼성` → `{items:[...], total, page, size, pages}`, items ≥ 1 |
| 2.2 | `/stocks/005930`, `/stocks/000660`, `/stocks/035420` each render 5 panels with real data | Manual: load each URL. Verify: stock-header price > 0, price-chart renders ≥ 20 candles, financial-summary has revenue > 0, stock-news has ≥ 1 article, brokerage-reports has ≥ 1 row (Samsung) or shows friendly empty state |
| 2.3 | Empty/loading/error states do not crash | Manual: load `/stocks/999999` (invalid) → 404 or empty-state UI, no React boundary explosion |

### Demo Flow 3 — Logout → protected redirect

| # | Criterion | Verification |
|---|-----------|--------------|
| 3.1 | `logout()` clears tokens + persisted store | Manual: click logout; devtools → Application → localStorage `stockpilot-auth` tokens null |
| 3.2 | `/dashboard` after logout redirects to `/login` | Manual: after logout, visit `/dashboard`. Expect navigation to `/login`, NOT 401 page or infinite spinner |
| 3.3 | Hooks do not fire when unauthenticated | Manual: on `/login`, devtools Network tab shows no `/api/v1/stocks`, `/reports`, `/watchlists`, `/alerts` requests |

### MEDIUM Issues Resolved

| # | Criterion | Verification |
|---|-----------|--------------|
| M7 | `GET /api/v1/chat/sessions/{id}/messages?page=1&size=50` returns `PaginatedResponse[ChatMessageResponse]` | Integration test `backend/tests/test_chat.py::test_get_messages_paginated` asserts `items` list with ChatMessage records, `total` correct |
| M8 | All React Query hooks in `frontend/src/hooks/` have `enabled: !!accessToken` | Grep `enabled:` in each hook file; each data hook wraps with token gate. Manual: unauthenticated session makes zero `/api/v1/*` calls except `/auth/*` |
| M9 | `GET /api/v1/stocks/market/news?page=1&size=20` returns paginated market-wide news | curl endpoint → `PaginatedResponse[NewsItem]`; `market-news.tsx` widget reads `data.items` |

### Data seed (one-time for Phase 2)

| # | Criterion | Verification query |
|---|-----------|-------------------|
| D1 | `stocks` contains ≥ 200 KOSPI + 150 KOSDAQ active rows | `SELECT COUNT(*) FROM stocks WHERE market='KOSPI' AND is_active=true;` ≥ 200; same for KOSDAQ ≥ 150 |
| D2 | `stock_prices` has ≥ 30 trading-day rows for the 3 demo symbols (005930, 000660, 035420); all other seeded KOSPI200+KOSDAQ150 symbols get whatever pykrx returns in the 90-day window | `SELECT stock_id, COUNT(*) FROM stock_prices WHERE stock_id IN (demo_ids) GROUP BY stock_id HAVING COUNT(*) >= 30;` row count = 3. For broader population: `SELECT COUNT(DISTINCT stock_id) FROM stock_prices;` ≥ 300 |
| D3 | `financial_statements` has ≥ 1 annual + ≥ 1 quarterly per top-30 symbol | `SELECT COUNT(DISTINCT stock_id) FROM financial_statements;` ≥ 30 |
| D4 | `news_articles` has ≥ 5 rows per top-30 symbol | `SELECT stock_id, COUNT(*) FROM news_articles GROUP BY stock_id HAVING COUNT(*) >= 5;` row count ≥ 30 |
| D5 | `brokerage_reports` has ≥ 1 row for ≥ 10 symbols with resolved `stock_id` | `SELECT COUNT(DISTINCT stock_id) FROM brokerage_reports WHERE stock_id IS NOT NULL;` ≥ 10 |
| D6 | Rerunning any seed target does not duplicate rows | Run `make seed-stocks` twice, compare `COUNT(*)` — identical |

### Quality gates

| # | Criterion | Command |
|---|-----------|---------|
| Q1 | backend tests pass | `make test-backend` exit 0 |
| Q2 | frontend build passes | `cd frontend && pnpm build` exit 0 |
| Q3 | lint passes | `make lint` exit 0 |
| Q4 | new backend code has integration tests | `ls backend/tests/test_chat.py backend/tests/test_stocks.py` both contain new tests |
| Q5 | docs updated | diff of `STATUS.md`, `STRUCTURE.md`, `ISSUES.md`, `ROADMAP.md` on branch vs main |

---

## 4. Implementation Steps

Steps grouped by area, ordered by dependency. Tags:
- `[parallel:W<n>]` — can execute in wave `<n>`
- `[serial: depends on step <X>]` — must wait

### Group A — Backend gaps

**A0. Create Alembic initial migration** `[parallel:W1]`
- File: `backend/alembic/versions/0001_initial_schema.py` (new).
- Action: run `cd backend && alembic revision --autogenerate -m "initial schema"` against running Postgres to generate schema from existing ORM models in `backend/app/models/`. Review output for correctness (15 tables per `STRUCTURE.md`). This step **must run AFTER A0.5 and A0.6** so autogenerate picks up the `dart_corp_code` column and the docstring correction.
- Verification: `make migrate` from a fresh DB creates every table; `python -c "from app.models import *"` imports cleanly; `make test-backend` still passes.
- Rationale: no `versions/` directory exists today; seeds must run against a migrated schema, and STATUS.md promises `make migrate`.

**A0.5. ORM model corrections (HB1 + HB3 + HB6 docstrings)** `[parallel:W1, must-run-before A0]`
- Files:
  - `backend/app/models/stock.py` — add `dart_corp_code: Mapped[str | None] = mapped_column(String(8), nullable=True, index=True)`. This column is referenced by `backend/pipelines/dart_collector.py:29,62` but does not currently exist in the ORM; without it, DART collection cannot work. Alembic autogenerate (A0) will pick it up.
  - `backend/app/models/news_article.py` — update docstring to clarify Phase 2 semantics: news rows are attached to `stock_id` when available; `stock_id IS NULL` is reserved for true market-wide (economy/sector) news which is **Phase 7 source integration** (not in scope for Phase 2).
- Verification: `python -c "from app.models.stock import Stock; print(Stock.__table__.columns.keys())"` includes `dart_corp_code`.
- Rationale: resolves HB1 hard blocker (missing ORM column) and documents HB6 news-table semantics.

**A0.6. `stock_prices` partitioning docstring correction (HB3)** `[parallel:W1, must-run-before A0]`
- File: `backend/app/models/stock_price.py:13`.
- Action: remove the misleading line `"Partitioned by price_date in PostgreSQL."` from the docstring and replace with `"# Partitioning deferred to Phase 8 (deployment optimization)."`.
- Verification: `grep -n "Partitioning deferred" backend/app/models/stock_price.py` returns one match; no occurrence of "Partitioned by price_date" remains.
- Rationale: ORM autoincrement PK is incompatible with PG native partitioning on `price_date`; deferring avoids schema churn in Phase 2 while preserving `ON CONFLICT (stock_id, price_date) DO UPDATE` idempotency.

**A1. Chat messages GET endpoint (Issue #7)** `[parallel:W2, depends on A0]`
- Files:
  - `backend/app/schemas/chat.py` — add `ChatMessagesListParams` (page, size).
  - `backend/app/services/chat_service.py` — add `list_messages(session_id, user_id, params) -> PaginatedResponse[ChatMessageResponse]` using `_get_owned` + `func.count` + offset/limit on `ChatMessage.session_id`, ordered by `created_at asc`.
  - `backend/app/routers/chat.py` — add `GET /sessions/{session_id}/messages` returning `PaginatedResponse[ChatMessageResponse]`. Keep lazy service import + `get_current_user`. **Note:** GET coexists with the existing `POST /sessions/{session_id}/messages`; verify FastAPI OpenAPI distinguishes by HTTP method (standard behavior — no route collision).
  - `backend/tests/test_chat.py` — add `test_get_messages_paginated` (fixture: session with 3 messages, assert 3 items in `items`, correct order, correct `total`) and `test_get_messages_forbidden` (other user's session → 403).
- Verification: `cd backend && python -m pytest tests/test_chat.py -k messages -v` green.

**A2. Market news endpoint (Issue #9)** `[parallel:W2, depends on A0]`
- Files:
  - `backend/app/schemas/stock.py` — add `NewsItem(BaseSchema)` with `id, title, source, publishedAt (alias published_at), sourceUrl (alias source_url), stockSymbol | None`.
  - `backend/app/services/stock_service.py` — add `get_market_news(page, size) -> PaginatedResponse[NewsItem]`. **Phase 2 semantics (HB6):** returns recent news across ALL stocks (`WHERE stock_id IS NOT NULL`), `ORDER BY published_at DESC`, paginated. True market-wide (economy/sector) news with `stock_id IS NULL` is a **Phase 7 source** — not in scope here. Document this in `app/models/news_article.py` docstring (see A0.5) and add to `ROADMAP.md` Phase 7 notes during E1.
  - `backend/app/routers/stocks.py` — replace the hard-coded empty `GET /{symbol}/news` and add `GET /market/news` returning `PaginatedResponse[NewsItem]`. Also wire real implementation of `GET /{symbol}/news` and `GET /{symbol}/reports` to replace the stub empty responses that currently return `{items: []}`.
  - `backend/tests/test_stocks.py` — add `test_get_market_news_paginated`, `test_get_symbol_news`, `test_get_symbol_reports`.
- Verification: `curl /api/v1/stocks/market/news?size=5` returns ≥ 5 items after seed; unit tests green.

**A2.5. Enforce `get_current_user` on `/stocks/*` endpoints (HB2, CLAUDE.md compliance)** `[parallel:W2, depends on A0]`
- File: `backend/app/routers/stocks.py:19-73` currently imports `User` / `get_current_user` but does NOT apply the dependency to any of the six GET endpoints (`list_stocks`, `get_stock`, `get_prices`, `get_financials`, `get_news`, `get_brokerage_reports`). CLAUDE.md Security section mandates: "All API endpoints must have `get_current_user` dependency."
- Action: add `current_user: Annotated[User, Depends(get_current_user)]` parameter to every `/stocks/*` GET handler. Include `GET /market/news` and `GET /{symbol}/news`, `GET /{symbol}/reports` added in A2.
- Tests: update `backend/tests/test_stocks.py` to assert 401 without token on every `/stocks/*` endpoint (use `client.get(..., headers={})` → status 401).
- Frontend impact: `useStocks` (and any existing public-path assumptions) must treat the endpoint as authenticated — already covered by B1 gate `enabled: !!accessToken`.
- Verification: `pytest backend/tests/test_stocks.py -k unauth -v` all green; `curl http://localhost:8000/api/v1/stocks` without token returns 401.
- Rationale: resolves HB2 hard blocker; removes the `useStocks public access` deferral from `.omc/plans/open-questions.md` (marked resolved).

**A3. Implement pipeline stubs → real collectors** `[parallel:W2, depends on A0]`

Sub-steps run in parallel with each other:

- **A3a — PriceCollector (pykrx)** — `backend/pipelines/price_collector.py`:
  - Implement `collect_historical(symbol, start_date, end_date)` using `pykrx.stock.get_market_ohlcv_by_date` via `loop.run_in_executor`.
  - Implement `_bulk_upsert_prices(symbol, df)` with `INSERT ... ON CONFLICT (stock_id, price_date) DO UPDATE SET close_price=EXCLUDED.close_price, ...` (asyncpg or SQLAlchemy pg dialect `on_conflict_do_update`).
  - Implement `collect_daily_close()` calling `collect_historical(today, today)`.
  - Leave `start_realtime_stream` raising `NotImplementedError` (Phase 3).
  - Add unit test `test_price_collector.py::test_bulk_upsert_is_idempotent` using a minimal fake DataFrame (no network).
- **A3b — DartCollector** — `backend/pipelines/dart_collector.py`:
  - Implement `_get_tracked_stocks()` returning stocks with non-null `dart_corp_code` and `is_active=True`.
  - Implement `_fetch_financial_statements(stock)` calling `/fnlttSinglAcntAll.json` with `reprt_code=11014` (annual) + `reprt_code=11013` (Q3) covering current + previous year. Parse → map to `financial_statements` columns.
  - Implement `_upsert_financial_data(stock_id, data)` with `ON CONFLICT (stock_id, fiscal_year, fiscal_quarter, report_type) DO UPDATE`.
  - Rate-limit via `asyncio.Semaphore(5)` + `await asyncio.sleep(0.3)` per request (spec risk: DART rate limits).
  - Unit test: mock httpx, assert upsert dedup.
- **A3c — NaverNewsCollector** — `backend/pipelines/news_collector.py`:
  - Implement `collect_news_for_stock(symbol, pages=3)` using httpx + BeautifulSoup, extracting title + source_url + published_at.
  - Use a realistic browser User-Agent header: `"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15"` to reduce the chance of bot blocks.
  - Implement `_upsert_articles(stock_symbol, articles)` with `ON CONFLICT (source_url) DO NOTHING`.
  - Implement `collect_all_tracked_stocks()` with `asyncio.Semaphore(3)`.
  - **Skip `run_sentiment_analysis`** for Phase 2 (sentiment is a polish item; spec makes no demo requirement for it).
  - Unit test: feed a saved Naver news HTML fixture → assert parsed row count + dedup on rerun.
- **A3d — BrokerageReportCollector** — `backend/pipelines/brokerage_collector.py`:
  - Implement `collect_reports(report_type="company", pages=5)` scraping Naver Research listing.
  - Use the same browser User-Agent string as A3c to avoid bot blocks.
  - Implement `_resolve_stock_id(name_ko: str) -> UUID | None` — exact match against `stocks.name_ko`. If unresolved, log a warning and INSERT the report row with `stock_id = NULL` (common case for Naver Research listing rows whose Korean issuer name does not resolve to a seeded stock). On each subsequent rerun, retry resolution for rows still having `stock_id IS NULL` so new matches can be filled in as the `stocks` table grows.
  - Implement `_upsert_reports(reports)` with `ON CONFLICT (source_url) DO NOTHING`, returning only new rows.
  - **Phase 2 minimum**: store metadata rows only. `_process_and_embed` can remain a stub that logs `"qdrant embedding deferred to Phase 2.1"`. Spec acceptance D5 is "≥ 1 row for ≥ 10 symbols with resolved `stock_id`" — metadata + name resolution satisfies this. RAG retrieval itself is Phase 5 (AI reports) scope.
  - Unit test: HTML fixture → parse → upsert idempotency; separate test for `_resolve_stock_id` with matching and non-matching `name_ko`.
- Verification across A3: `cd backend && python -m pytest tests/test_pipelines/ -v` all green.

**A4. Seed scripts + Make targets** `[serial: depends on A3]`
- Files:
  - `scripts/seed_stocks.py` — **REWRITE** (HB5). The current implementation uses raw `asyncpg`, seeds only 40 PRIORITY_STOCKS, and simply takes the first 100 of each market rather than ranking by market cap. It also never populates `dart_corp_code`. Rewrite to:
    (a) use ORM via `async_sessionmaker` (consistent with the rest of the service layer);
    (b) populate **top-200 KOSPI + top-150 KOSDAQ** ranked by `pykrx.stock.get_market_cap_by_ticker` for the most recent trading day;
    (c) preserve `ON CONFLICT (symbol) DO UPDATE` for idempotency;
    (d) do NOT attempt DART corp_code population here — that is `make seed-dart-codes` (C0 below) which runs after this.
  - `scripts/fetch_dart_corp_codes.py` (new, HB1 / C0 prereq) — download `https://opendart.fss.or.kr/api/corpCode.xml` (a ZIPped XML archive), unzip in memory, parse, and UPDATE `stocks.dart_corp_code` matching by the 6-digit `stock_code`. Idempotent UPDATE (re-running overwrites same value). Wired via `make seed-dart-codes`.
  - `scripts/seed_prices.py` (new) — iterate all active stocks, call `PriceCollector.collect_historical(symbol, today-90d, today)` for top-200; top-50 gets 1y. The **90-day default window** is chosen because: (i) it guarantees ≥ 30 trading days for normally-active symbols (spec D2), (ii) seeds quickly enough for a same-day demo build, (iii) top-50 getting 365 days enables 1y chart depth for the marquee demo symbols without ballooning the whole seed time. (This rationale previously lived only in open-questions.md — documented here.)
  - `scripts/seed_financials.py` (new) — iterate top-50 stocks with `dart_corp_code` populated (i.e., `make seed-dart-codes` MUST have completed), call `DartCollector.collect_all_stocks()`.
  - `scripts/seed_news.py` (new) — iterate top-30 stocks, `NaverNewsCollector.collect_news_for_stock(symbol, pages=2)`.
  - `scripts/seed_reports.py` (new) — `BrokerageReportCollector.collect_reports(pages=3)`.
  - `Makefile` — append:
    ```makefile
    seed-stocks:
    \tpython scripts/seed_stocks.py
    seed-dart-codes:
    \tpython scripts/fetch_dart_corp_codes.py
    seed-prices:
    \tpython scripts/seed_prices.py
    seed-financials: seed-dart-codes
    \tpython scripts/seed_financials.py
    seed-news:
    \tpython scripts/seed_news.py
    seed-reports:
    \tpython scripts/seed_reports.py
    seed-all: seed-stocks seed-dart-codes seed-prices seed-financials seed-news seed-reports
    ```
- Verification: `make seed-stocks && make seed-stocks` → row count identical after second run (D6). `make seed-dart-codes && psql -c "SELECT COUNT(*) FROM stocks WHERE dart_corp_code IS NOT NULL;"` ≥ 200.
- Wall-time impact: +1.5h over the "confirm idempotent" original estimate — this is a rewrite, not a verification.

### Group B — Frontend gaps

**B1. Auth-gated React Query hooks (Issue #8)** `[parallel:W2]`
- Files:
  - `frontend/src/hooks/use-stocks.ts`, `use-reports.ts`, `use-watchlist.ts`, `use-chat.ts`, `use-realtime-prices.ts`, `use-report-progress.ts` — each `useQuery` that hits a protected endpoint gets:
    ```ts
    const accessToken = useAuthStore((s) => s.tokens?.accessToken);
    return useQuery({
      ...,
      enabled: !!accessToken && (existing enabled condition),
    });
    ```
  - Keep public hooks (if any) unchanged. `useStocks` list is currently public on the backend (no `get_current_user`), but per spec Demo Flow 3.3 it must NOT fire unauthenticated → gate it.
- Verification: on `/login`, devtools Network panel shows zero `/api/v1/stocks|reports|watchlists|alerts|chat` requests. Run `cd frontend && pnpm build` — green.

**B2. Market news widget — consume `PaginatedResponse`** `[parallel:W2, depends on A2 schema]`
- File: `frontend/src/components/dashboard/market-news.tsx`.
- Action: change `useQuery<NewsItem[]>` to `useQuery<PaginatedResponse<NewsItem>>`, read `data?.items ?? []`. Keep existing `Array.isArray` defensive path removable. Add `enabled: !!accessToken`.
- Verification: `cd frontend && pnpm build`.

**B3. Dashboard + detail-page widget pagination cleanup** `[parallel:W2, depends on A2]`
- Files:
  - `frontend/src/components/stock/stock-news.tsx` — already handles `{items}` per recent commit; verify with `grep items`. Add token gate.
  - `frontend/src/components/stock/brokerage-reports.tsx` — same verification + token gate.
  - `frontend/src/components/dashboard/recent-reports.tsx` — confirm reads `data.items` (reports API already returns `PaginatedResponse`).
- Verification: `pnpm build` green.

**B4. Logout → redirect + hook silence (Demo Flow 3)** `[parallel:W2]`
- Files:
  - `frontend/src/app/(main)/layout.tsx` — ensure mounts `useEffect` that checks `useAuthStore.getState().isAuthenticated` after hydration and `router.replace('/login')` if false. Handle hydration: use `useState(false)` + `useEffect(() => setMounted(true))` to avoid SSR/hydration mismatch flagged in spec risk.
  - Verify `auth-store.logout()` already clears everything (it does — `{ user: null, tokens: null, isAuthenticated: false }`).
- Verification: manual — log in → navigate → logout → land on `/login`, then manually visit `/dashboard` → auto-redirected.

**B5. Empty / loading / error states for demo flows** `[parallel:W2]`
- Files:
  - `frontend/src/app/(main)/dashboard/page.tsx` — wrap widgets in Suspense-ish guards: show skeletons on `isLoading`, empty-state component on zero items, error message on `isError`.
  - `frontend/src/app/(main)/stocks/[symbol]/page.tsx` — same for 5 panels.
- Acceptance: `/stocks/999999` returns 404 from backend, UI shows "종목을 찾을 수 없습니다" message (not a React crash).
- Verification: manual 3-symbol smoke test + bogus symbol test.

### Group C — Data pipeline run (one-time seed)

**C1. Environment preparation** `[serial: depends on A4]`
- Verify `.env` (root) populated: `DART_API_KEY`, `KIS_APP_KEY`, `KIS_APP_SECRET`, `DATABASE_URL`, `REDIS_URL`, `QDRANT_URL`. Fail fast in each seed script if required key missing.
- `make up` → Postgres/Redis/Qdrant healthy via `docker compose ps`.
- `make migrate` → Alembic head applied (A0).

**C0. Fetch & populate `dart_corp_code` (HB1 prereq)** `[serial: depends on C1, blocks C2 seed-financials]`
- Action: run `make seed-dart-codes` which downloads `https://opendart.fss.or.kr/api/corpCode.xml` (a ZIPped XML payload from OpenDART), unzips in memory, parses `<list>` entries, and UPDATE-joins on the 6-digit `stock_code` to populate `stocks.dart_corp_code`. Idempotent — re-running simply overwrites with the same mapping.
- Verification: `SELECT COUNT(*) FROM stocks WHERE dart_corp_code IS NOT NULL AND is_active = true;` ≥ 200. DART collection (C2 seed-financials) depends on this having populated corp codes for the top-50.
- Rationale: HB1 — `backend/pipelines/dart_collector.py:29,62` reads `stock.dart_corp_code`, but the column was neither in the ORM nor ever populated. A0.5 adds the column; C0 populates it.

**C2. Sequential seed execution** `[serial: depends on C1 + C0]`
- Order is dependency-driven (prices/financials/news/reports all reference `stocks.id`; financials additionally requires `dart_corp_code` populated by C0):
  ```bash
  make seed-stocks       # Populate stocks table (top-200 KOSPI by cap + top-150 KOSDAQ by cap)
  make seed-dart-codes   # Populate stocks.dart_corp_code from OpenDART (C0)
  make seed-prices       # Populate stock_prices (pykrx, 90-day window; 1y for top-50)
  make seed-financials   # Populate financial_statements (DART, top-50 with dart_corp_code)
  make seed-news         # Populate news_articles (Naver, top-30)
  make seed-reports      # Populate brokerage_reports (top-30, metadata only)
  ```
- Each script logs: symbols processed, rows inserted, rows skipped, elapsed time. On failure, log the symbol and continue (don't abort the whole run).
- Verification: run the acceptance SQL queries D1–D5 from §3.

**C3. Rerun idempotency smoke test** `[serial: depends on C2]`
- Run `make seed-all` a second time. Capture row counts before/after. Must be ≤ 2% growth (allowing for new news articles between runs).
- Verification: `SELECT COUNT(*) FROM stocks; SELECT COUNT(*) FROM stock_prices; SELECT COUNT(*) FROM news_articles;` before vs after.

### Group D — Demo verification

**D1. 3 manual demo flows** `[serial: depends on all A+B+C]`
- Boot: `make up && cd backend && uvicorn app.main:app --reload` (or docker-compose dev) `&& cd frontend && pnpm dev`.
- Execute each demo flow in §3 with a throwaway account. Capture screenshots into `docs/phase2-demo/{flow-1,2,3}-*.png`.

**D2. Quality gate run** `[serial: depends on D1]`
- `make test-backend` — full pytest suite including new tests.
- `cd frontend && pnpm build` — production build succeeds.
- `make lint` — ruff + pnpm lint clean.
- Record output into `docs/phase2-demo/quality-gates.txt`.

### Group E — Docs & commit

**E1. Documentation updates** `[serial: depends on D2]`
- `STATUS.md` — new "Recent Changes (2026-04-12)" block summarizing Phase 2 work.
- `STRUCTURE.md` — add new seed scripts; mention `backend/alembic/versions/`; flag new chat endpoint and market-news endpoint.
- `ISSUES.md` — flip #7, #8, #9 to `FIXED`. If #1 (passlib/bcrypt) / #2 (snake/camelCase) / #3/#4 (response-type) were actually closed earlier in the just-completed work referenced in the spec, confirm state and flip appropriately — otherwise leave open with note.
- `ROADMAP.md` — check Phase 1 as ✅; flip Phase 2 to in-progress/complete depending on demo outcome.

**E2. Commit + PR** `[serial: depends on E1]`
- Branch: `feature/phase2-dashboard` (branch off `feature/phase1-completion`).
- Commits (conventional commits, English):
  - `feat(backend): add initial alembic migration`
  - `feat(backend): add dart_corp_code column + fix stock_prices docstring`
  - `feat(backend): enforce get_current_user on /stocks/* endpoints`
  - `feat(backend): implement price/dart/news/brokerage collectors`
  - `feat(backend): add chat messages GET endpoint` (closes #7)
  - `feat(backend): add market news + per-symbol news/reports endpoints` (closes #9)
  - `feat(frontend): auth-gate all React Query hooks` (closes #8)
  - `feat(frontend): wire market news + detail page panels to real endpoints`
  - `feat(frontend): add post-logout redirect guard`
  - `feat(scripts): rewrite seed_stocks + add Phase 2 seed targets`
  - `feat(scripts): add DART corp_code fetcher`
  - `docs: update STATUS/STRUCTURE/ISSUES/ROADMAP for Phase 2`
- Each commit adds `Co-authored-by: Claude <noreply@anthropic.com>` via a HEREDOC per CLAUDE.md:
  ```bash
  git commit -m "$(cat <<'EOF'
  feat(backend): <short description>

  <longer explanation>

  Co-authored-by: Claude <noreply@anthropic.com>
  EOF
  )"
  ```
- PR body must include paste of `make test-backend` + `make lint` output and screenshots per CLAUDE.md PR rules.

---

## 5. Risks & Mitigations

From spec risk register + discoveries:

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| DART/KIS API rate limits during seed | Medium | High | `Semaphore(5)` + 0.3s sleep in DART; batch top-50 first; resumable scripts (idempotent upserts). |
| pykrx returns empty on holidays / symbol-not-found | Medium | Low | Catch `IndexError`/empty DF, log, continue. Non-trading-day check before call. |
| Naver crawling breaks HTML selectors | Medium | Medium | Save one HTML fixture per source into `backend/tests/fixtures/`; parser tests lock selectors; changes surface as test failures. |
| Qdrant ingestion slow | Medium | Medium | Defer `_process_and_embed` to Phase 2.1 (out of Phase 2 acceptance — metadata only for now). |
| Auth-gate `enabled: !!accessToken` breaks SSR/hydration | Low | Medium | Add `isMounted` guard in `(main)/layout.tsx`; gate only hooks (client-side `useQuery`), never server components. |
| Alembic autogenerate mismatch vs models | Medium | High | Manual review of diff before committing; compare against `STRUCTURE.md` 15-table inventory; run `alembic check` after. |
| No `versions/` dir discovered mid-plan | — | — | Added A0 to plan; blocks downstream. |
| Pipelines actually are stubs (not reviewable for idempotency) | — | — | Implementation work folded into A3; was invisible in spec because spec assumed skeleton wiring, not greenfield collectors. |
| Time budget blowout (pipelines + endpoints + frontend + seed in one phase) | High | High | If pressed for time: reduce D2 threshold to top-20 symbols, keep 3 demo symbols mandatory; defer brokerage scrape selectors to a polish PR; Qdrant embeddings explicitly deferred. |
| Wave 2 parallel test runs race on shared DB (HB4) | High | High | `backend/tests/conftest.py:19-29` `engine` fixture is session-scoped and drops/creates all tables; two parallel `pytest` invocations race. Mitigation: W2a lands conftest changes first (if any); W2b–W2e author in parallel but the final `make test-backend` is **serialized** once after all workers merge. Phase 7 can revisit via pytest-xdist + per-worker template DBs. |
| Brokerage scraping may produce reports without resolvable `stock_id` (HB7) | Medium | Low | `_resolve_stock_id` matches exactly on `stocks.name_ko`; unmatched rows are still INSERTed with `stock_id = NULL` so the scrape ledger is preserved. D5 counts only resolved rows (`WHERE stock_id IS NOT NULL`). On rerun, NULL rows are retried for resolution as the `stocks` table grows. |

**New risks discovered during investigation:**
- Pipeline collectors are unimplemented — adds ~40% to estimated effort. **Flagged.**
- No Alembic versions exist — seed cannot run against fresh DB without A0.
- `frontend/AGENTS.md` says Next.js 16 has breaking changes vs training data — devs must read `node_modules/next/dist/docs/` for any new route/middleware work (already done in B4 plan: kept on client).

---

## 6. Verification Steps (final checklist)

Order matters. Each must pass before the next.

1. **Infrastructure boots**
   ```bash
   make up
   docker compose ps | grep healthy
   ```
2. **Schema migrated**
   ```bash
   make migrate
   psql -h localhost -U stockpilot -d stockpilot -c "\dt" | wc -l  # >= 15 tables
   ```
3. **Seed ran**
   ```bash
   make seed-all
   psql ... -c "SELECT market, COUNT(*) FROM stocks GROUP BY market;"   # KOSPI >= 200, KOSDAQ >= 150
   psql ... -c "SELECT COUNT(*) FROM stock_prices;"                      # >= 200 * 20 = 4000
   psql ... -c "SELECT COUNT(DISTINCT stock_id) FROM financial_statements;"  # >= 30
   psql ... -c "SELECT COUNT(DISTINCT stock_id) FROM news_articles;"     # >= 30
   psql ... -c "SELECT COUNT(DISTINCT stock_id) FROM brokerage_reports;" # >= 10
   ```
4. **Seed idempotency**
   ```bash
   make seed-all   # rerun, rows unchanged (±2%)
   ```
5. **Quality gates**
   ```bash
   make test-backend       # exit 0
   cd frontend && pnpm build  # exit 0
   make lint               # exit 0
   ```
6. **Demo flows** — execute flow 1, 2, 3 from §3 manually; screenshots committed to `docs/phase2-demo/`.
7. **Issues flipped**
   ```bash
   grep -E "#[789]\s.*\|\s*FIXED" ISSUES.md   # three matches
   ```
8. **Docs committed**
   ```bash
   git log --oneline feature/phase1-completion..HEAD | grep -E "docs|feat" | wc -l  # >= 9
   ```
9. **PR opened** with test output + screenshots per CLAUDE.md PR rules.

---

## 6.5. Architecture Decision Record (ADR)

### Decision

Phase 2 uses **Make targets + one-shot Python scripts** (Option A) with `pipeline_runs` ledger writes for observability. We **defer `stock_prices` native PG partitioning to Phase 8**. We **enforce `get_current_user` on all `/stocks/*` and `/chat/*` endpoints** to comply with the CLAUDE.md Security mandate. We **add `dart_corp_code` to the `Stock` ORM** and populate it via a new `make seed-dart-codes` target (OpenDART corpCode.xml fetch). We **rewrite `scripts/seed_stocks.py`** to use ORM + market-cap ranking for top-200 KOSPI + top-150 KOSDAQ.

### Drivers

1. **Demo readiness > completeness** — three demo flows must pass end-to-end in a same-day build.
2. **Real data > mocks** — all API keys are available; use them.
3. **Idempotency > speed** — every seed/pipeline is rerun-safe via `ON CONFLICT` upserts.
4. **CLAUDE.md compliance is non-negotiable** — `get_current_user` on every endpoint; no `--no-verify` on commits; `Co-authored-by: Claude` in each commit.

### Alternatives considered

- **APScheduler in-process FastAPI scheduler** — rejected: the `pipeline_runs` ledger benefit is achievable without scheduler infra; conflates one-time seed with recurring scheduling (explicit Phase 4 scope).
- **Celery worker + Redis broker** — rejected: massive infra overhead (new worker service, result backend) for a one-time seed; Phase-8 infra leakage.
- **Synthetic / fixture data** — rejected: spec explicitly demands real DART/pykrx/Naver data; the demo's credibility is tied to live data flow.
- **Partition `stock_prices` now via composite PK** — rejected: schema churn in Phase 2 without demo benefit; blast radius touches FKs.
- **Middleware-based frontend auth redirect** — rejected: Zustand `persist` stores tokens in `localStorage`, invisible to Next.js edge middleware. Would require re-architecting auth to cookies (Phase 7/8 scope).

### Why chosen

Option A (Make + scripts) is the lowest-infra path that preserves operability through the `pipeline_runs` ledger and idempotent reruns, with the least deviation from existing conventions (`scripts/` directory, Makefile entrypoints per CLAUDE.md). Deferring partitioning avoids risky schema churn while the `(stock_id, price_date)` unique constraint already provides the upsert surface the seed needs. Adding `dart_corp_code` is non-optional (the collector already references it); rewriting `seed_stocks.py` was the only way to meet spec D1 thresholds with market-cap-ranked data.

### Consequences

- **No automatic scheduling.** Pipeline execution in Phase 2 is a manual gesture (`make seed-*`). Phase 4 will need to revisit with APScheduler or cron.
- **Wave 2 pytest is serialized at the end of the wave.** Parallel authoring is fine, but the shared DB fixture prevents parallel test runs.
- **Seed time dominated by DART + Naver network latency.** Expect ~2.5 h real-world for the full `make seed-all`.
- **Partitioning debt tracked.** `stock_price.py` docstring explicitly flags deferral; Phase 8 deployment optimization must revisit.
- **Demo symbols are guaranteed deep (≥ 30 trading days, 1y for top-50).** Long-tail KOSPI/KOSDAQ symbols may have shallow price history — documented in D2.

### Follow-ups

- **Phase 4** — introduce APScheduler (or cron) for scheduled refresh of prices/news; extend `pipeline_runs` ledger into a dashboard view.
- **Phase 7** — introduce pytest-xdist + per-worker template DBs to lift the Wave 2 test-run serialization; evaluate true market-wide news (`stock_id IS NULL`) sources.
- **Phase 8** — revisit `stock_prices` partitioning (composite PK migration + pg_partman or native declarative partitioning); production-harden OpenDART corp_code sync (daily refresh).

---

## 7. Parallelization Plan (for autopilot / team execution)

### Wave 1 — Foundation (serial, single worker)
- A0 (Alembic initial migration) — blocks everything downstream on the backend.

### Wave 2 — Parallel authoring, serialized test gate (up to 4 workers + 1 frontend)
Once A0 lands, these workers **author in parallel** but the final `make test-backend` is **serialized** at the end of Wave 2 (HB4: `backend/tests/conftest.py:19-29` engine fixture is session-scoped and drops/creates tables, so two concurrent pytest runs would race on the shared DB). W2a lands any conftest changes first, then W2b–W2e author in parallel; final pytest runs once after all merge.

| Worker | Task | Files |
|--------|------|-------|
| W2a | A1 — chat messages GET (lands first if conftest touched) | `backend/app/routers/chat.py`, `services/chat_service.py`, `schemas/chat.py`, `tests/test_chat.py` |
| W2b | A2 + A2.5 — market news + symbol news/reports endpoints + `get_current_user` on `/stocks/*` | `backend/app/routers/stocks.py`, `services/stock_service.py`, `schemas/stock.py`, `tests/test_stocks.py` |
| W2c | A3a — price collector | `backend/pipelines/price_collector.py`, `tests/test_pipelines/test_price.py` |
| W2d | A3b — DART collector | `backend/pipelines/dart_collector.py`, `tests/test_pipelines/test_dart.py` |
| W2e | A3c + A3d — news + brokerage collectors (incl. `_resolve_stock_id`) | `backend/pipelines/news_collector.py`, `brokerage_collector.py`, tests |
| W2f | B1–B5 — frontend gaps (single worker owns all of frontend to avoid TS merge hell) | `frontend/src/hooks/*.ts`, `components/dashboard/market-news.tsx`, `stock/*.tsx`, `app/(main)/layout.tsx`, page files |

**Wave 2 test-run policy:** Each worker can run **targeted** pytest (e.g., `pytest tests/test_stocks.py -k unauth`) locally while authoring. The canonical `make test-backend` is run **once** after all Wave 2 workers merge to `feature/phase2-dashboard`, before Wave 3 begins. If pytest-xdist + per-worker template DBs are introduced later (Phase 7), this constraint can be relaxed.

### Wave 3 — Seed & verify (serial, single worker)
- A4 (seed scripts + Make targets) `[depends on W2c–W2e]`
- C1–C3 (env prep → seed → idempotency)
- D1–D2 (demo flows + quality gates)

### Wave 4 — Docs + PR (serial, single worker)
- E1 (docs)
- E2 (commits + PR)

**Estimated wall time (revised):**
- W1: ~45 min (A0 Alembic autogenerate + review, +15 min for A0.5/A0.6 model edits)
- W2: ~5.5–7.5 h parallel (longest critical path = W2c/d/e pipeline impl + test), +0.5 h for A2.5 auth additions on `/stocks/*`, +1.5 h for HB1 `fetch_dart_corp_codes.py`, +1 h for HB5 `seed_stocks.py` rewrite
- W3: ~2.5 h (seed run incl. new `seed-dart-codes` step + retries)
- W4: ~30 min

**Total: ~10–12 h single-path, ~7.5–9 h with 4 parallel workers in Wave 2 (serialized pytest gate at end of W2).**
**Revision delta vs iteration 1: +3 h total (HB1 corp_code script ~+1.5 h, HB5 seed_stocks rewrite ~+1 h, HB2 auth additions ~+0.5 h).**

---

## 8. Open Questions (carried to `.omc/plans/open-questions.md`)

- Should brokerage report _embedding_ (Qdrant RAG) be part of Phase 2 acceptance or explicitly Phase 5? (Plan assumes Phase 5 — confirm with user.)
- Real-time KIS WebSocket streaming: confirmed Phase 3 deferral?
- ~~Should `seed-prices` default to 90-day window or 365-day for top-200?~~ **Resolved** — plan §4 A4 documents 90d default + 365d for top-50; rationale inline.
- Sentiment analysis on news (`run_sentiment_analysis`): confirmed Phase 7 polish, not Phase 2?
- What minimum row counts distinguish "Phase 2 PASS" vs "Phase 2 MVP"? Plan uses spec-derived thresholds; confirm.
- ~~Auth gate on `useStocks` list endpoint (public vs authenticated)?~~ **Resolved by A2.5 (HB2)** — server now enforces `get_current_user` on all `/stocks/*` endpoints; client gate via `enabled: !!accessToken` remains.

---

## 9. Changelog (iteration 2 revisions)

Applied in response to Architect REVISE + Critic ITERATE (iteration 1 → 2).

| # | Hard Blocker | Fix | Plan lines changed |
|---|--------------|-----|--------------------|
| HB1 | `dart_corp_code` missing on `Stock` ORM; collector references non-existent column | Added step **A0.5** (ORM column add) and step **C0** / new `scripts/fetch_dart_corp_codes.py` with `make seed-dart-codes`; A4 Makefile updated; `seed-financials` now depends on `seed-dart-codes`. | §4 A0.5, §4 A4 (new fetch script + Makefile), §4 Group C (new C0), Makefile block |
| HB2 | `/stocks/*` endpoints lack `get_current_user` (CLAUDE.md violation) | Added step **A2.5** requiring `Depends(get_current_user)` on all six `/stocks/*` handlers; tests assert 401 without token; open-questions entry marked resolved; Principle 3 updated. | §2 Principle 3, §4 A2.5 (new), §8 open-questions resolution |
| HB3 | `stock_prices` partitioning docstring/ORM/migration mismatch | Added **Secondary Decision** in §2 selecting "(a) Defer to Phase 8"; added step **A0.6** to edit `stock_price.py:13` docstring. | §2 Secondary Decision block, §4 A0.6 (new) |
| HB4 | Wave 2 "6 workers parallel" unrealistic given session-scoped conftest DB fixture | §7 reduced to **4 workers parallel authoring with serialized final pytest**; added risk entry; noted Phase 7 pytest-xdist follow-up. | §5 Risks (new row), §7 Wave 2 table + test-run policy note |
| HB5 | `scripts/seed_stocks.py` is a 40-symbol priority-only raw-asyncpg script, not "confirm idempotent" | A4 now specifies **rewrite**: ORM + `async_sessionmaker`, top-200 KOSPI + top-150 KOSDAQ by market cap, preserves `ON CONFLICT`; wall-time +1.5h. | §4 A4 (rewrite), §7 wall-time revision |
| HB6 | `/market/news` semantics ambiguous | A2 now specifies: Phase 2 returns ALL stocks with `stock_id IS NOT NULL` ordered by recency; true market-wide (`stock_id IS NULL`) is Phase 7; docstring + ROADMAP note. | §4 A2, §4 A0.5 (news_article docstring) |
| HB7 | `BrokerageReport.stock_id` linkage unspecified | A3d now implements `_resolve_stock_id(name_ko)` with rerun retry for NULL rows; D5 updated to count `WHERE stock_id IS NOT NULL`; risk entry added. | §3 D5, §4 A3d, §5 Risks (new row) |
| HB8 | D2 spec drift (20 vs 30 trading days) | §3 D2 restored to ≥ 30 for the 3 demo symbols; broader population sampled via the 90-day window. | §3 D2 row |

### Soft notes applied

- HEREDOC commit template with `Co-authored-by: Claude <noreply@anthropic.com>` embedded in §4 E2.
- Realistic Safari User-Agent string added to A3c (NaverNews) and A3d (Brokerage).
- `seed-prices` 90-day window rationale promoted from open-questions into §4 A4 body.
- A1 note added on GET coexisting with POST on `/sessions/{session_id}/messages` (FastAPI disambiguates by method).
- §7 wall-time revised: +3 h total (HB1 +1.5 h, HB5 +1 h, HB2 +0.5 h).

### Other structural additions

- **ADR section (§6.5)** added with Decision / Drivers / Alternatives / Why chosen / Consequences / Follow-ups.
- Header metadata updated to iteration 2/5.
