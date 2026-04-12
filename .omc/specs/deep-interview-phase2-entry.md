# Deep Interview Spec: Phase 2 Entry — Auth + Stock Dashboard (Full Scope E2E)

## Metadata
- Interview ID: `phase2-entry-2026-04-12`
- Rounds: 4
- Final Ambiguity Score: 11%
- Type: brownfield
- Generated: 2026-04-12
- Threshold: 20%
- Status: PASSED
- Branch: `feature/phase1-completion` (will branch to `feature/phase2-dashboard` for execution)

## Clarity Breakdown
| Dimension | Score | Weight | Weighted |
|-----------|-------|--------|----------|
| Goal Clarity | 0.92 | 0.35 | 0.322 |
| Constraint Clarity | 0.90 | 0.25 | 0.225 |
| Success Criteria | 0.85 | 0.25 | 0.213 |
| Context Clarity | 0.85 | 0.15 | 0.128 |
| **Total Clarity** | | | **0.887** |
| **Ambiguity** | | | **0.113 (11%)** |

## Goal

Phase 2 entry delivers a **working end-to-end demo**: a real user can register → log in → see populated KOSPI+KOSDAQ stock data (price, financials, news, brokerage reports) on the dashboard and per-symbol detail pages, all backed by data ingested via real DART/KIS/pykrx/news pipelines into PostgreSQL. Three remaining MEDIUM issues (#7, #8, #9) are folded into Phase 2 because they directly affect the auth+dashboard surface.

## Constraints

- **Branch**: continue from `feature/phase1-completion` after merging the just-completed CRITICAL/HIGH fixes; new work on `feature/phase2-dashboard`.
- **Stack**: FastAPI + async SQLAlchemy + Postgres + Redis (backend), Next.js 16 App Router + TS + Zustand + React Query (frontend).
- **External APIs**: DART (재무) + KIS (시세) keys are available; `.env` must be populated. pykrx for OHLCV does not need a key.
- **Conventions** (from CLAUDE.md):
  - Code/comments/commits in English; docs/ Korean OK.
  - Service-layer pattern: constructor injection (`Service(db)`), `_get_or_raise()`, `model_dump(exclude_unset=True)`, `model_validate()`.
  - Router pattern: lazy service import, `Annotated[AsyncSession, Depends(get_db)]`, `Annotated[User, Depends(get_current_user)]`.
  - Custom exceptions (`NotFoundError`, `ForbiddenError`); raise in services, propagate from routers.
  - All endpoints require `get_current_user` unless explicitly public.
- **Quality gates** (must pass before commit/PR):
  - `make test-backend`
  - `cd frontend && pnpm build`
  - `make lint`
- **No `--no-verify`**, no destructive git ops.
- **Schemas**: continue using `BaseSchema` (camelCase aliases) and `PaginatedResponse[T]` introduced in the just-completed work.

## Non-Goals

- Phase 3+ scope: real-time WebSocket price streaming wiring, watchlist UX polish, alerts.
- Phase 4+ scope: multi-agent orchestration end-to-end runs.
- Phase 5+ scope: AI report generation/viewing.
- Phase 6+ scope: AI chat full features (only the missing GET endpoint #7 is in scope here).
- Phase 7 scope: i18n, dark mode, performance polish, automated E2E (Playwright/Cypress).
- Production deployment (Phase 8).
- UI redesign — keep current shadcn/ui look; only fix loading/empty/error states needed to make demo flows work.

## Acceptance Criteria

### Demo Flow 1 — Sign Up → Log In → Dashboard
- [ ] `POST /api/v1/auth/register` succeeds with valid email/password/name and returns tokens.
- [ ] `POST /api/v1/auth/login` returns access+refresh tokens; tokens persist in `auth-store`.
- [ ] Authenticated `GET /api/v1/auth/me` returns the current user.
- [ ] `/dashboard` renders without 401, shows market overview widgets populated with seeded data (no empty-state-only).
- [ ] Token refresh on 401 (api-client retry path) verified manually with a forced expiry.

### Demo Flow 2 — Search Stock → View Detail with Real Data
- [ ] `GET /api/v1/stocks?q=...` returns paginated KOSPI+KOSDAQ symbols (real seed data, not mocks).
- [ ] Navigate to `/stocks/{symbol}` shows: current price (KIS), 30-day OHLCV chart (pykrx), latest financial summary (DART), news list (news pipeline), brokerage reports (rag/qdrant pipeline).
- [ ] All five panels render with real data for at least 3 sample symbols (e.g., 005930 삼성전자, 000660 SK하이닉스, 035420 NAVER).
- [ ] Empty/loading/error states do not crash; show meaningful UI.

### Demo Flow 3 — Logout → Protected Route Redirect
- [ ] `auth-store.logout()` clears tokens + persisted state.
- [ ] Visiting `/dashboard` after logout redirects to `/login` (not 401 page, not crash).
- [ ] React Query hooks (`useStocks`, `useReports`, `useWatchlists`, `useAlerts`) do not fire requests when unauthenticated (resolves Issue #8).

### MEDIUM Issues (folded into Phase 2)
- [ ] **Issue #7**: `GET /api/v1/chat/sessions/{id}/messages` endpoint added with proper auth + pagination, returns message history. Schema in `app/schemas/chat.py`. Service method on `ChatService`.
- [ ] **Issue #8**: All React Query hooks under `frontend/src/hooks/` gated by `useAuthStore` — `enabled: !!accessToken`. No fetch attempts when logged out.
- [ ] **Issue #9**: `GET /api/v1/stocks/market/news` endpoint returns paginated market-wide news (uses news pipeline output, not per-symbol). Frontend `market-news.tsx` widget consumes it.

### Data Pipeline Run (one-time seed for Phase 2)
- [ ] `pipelines/` scripts runnable via Make target (e.g., `make seed-stocks`, `make seed-prices`, `make seed-financials`, `make seed-news`).
- [ ] After seed: PostgreSQL `stocks` table contains ≥ all KOSPI200 + KOSDAQ150 symbols; `stock_prices` has ≥ 30 days for each; `financial_statements` has latest annual + quarterly per symbol; `news_articles` and `brokerage_reports` populated for ≥ top 30 symbols.
- [ ] Idempotent: re-running a pipeline does not duplicate rows.

### Quality Gates
- [ ] `make test-backend` passes (full suite, with Postgres up).
- [ ] `cd frontend && pnpm build` passes.
- [ ] `make lint` passes.
- [ ] New backend code has integration tests (`@pytest.mark.asyncio`).
- [ ] STATUS.md, STRUCTURE.md, ISSUES.md, ROADMAP.md updated.
- [ ] ISSUES.md MEDIUM #7, #8, #9 → FIXED.
- [ ] ROADMAP.md Phase 1 → checked, Phase 2 → in progress / completed (depending on close).

## Assumptions Exposed & Resolved

| Assumption | Challenge | Resolution |
|------------|-----------|------------|
| "Phase 2 진입" means starting fresh | Skeleton already exists per STRUCTURE.md | Phase 2 = wire up + seed real data, not greenfield |
| MEDIUM issues are deferred | They block dashboard demo (#8) and surface area (#7, #9) | Folded into Phase 2 scope |
| Mock data is acceptable | User chose Full scope with real APIs | Real pipelines + real DART/KIS keys |
| API keys may not exist | Contrarian probe: config.py defaults are empty | User confirmed real keys available; `.env` must be populated before pipeline run |
| Demo = automated tests | User chose manual 3-flow QA | Automation deferred to Phase 7 |

## Technical Context (Brownfield)

### Backend ready (no changes needed beyond gaps)
- `app/routers/auth.py` — login/register/refresh/me already wired.
- `app/services/` — service layer in place for stocks, watchlists, reports, chat.
- `app/core/security.py` — bcrypt direct (just fixed in #1).
- `app/schemas/base.py` — BaseSchema + PaginatedResponse (just added).
- `app/dependencies.py` — `get_current_user`, `get_db` ready.

### Backend gaps (Phase 2 work)
- `app/routers/chat.py` missing GET messages endpoint (#7).
- `app/routers/stocks.py` missing `/market/news` endpoint (#9).
- `pipelines/*` scripts likely need Make targets + idempotency review.
- DB migrations: confirm Alembic head matches current models.

### Frontend ready
- `lib/api-client.ts` — JWT + refresh + 401 retry done.
- `stores/auth-store.ts` — Zustand persisted store.
- shadcn/ui base components.
- Pages: `(auth)/login`, `(auth)/signup`, `(main)/dashboard`, `stocks/[symbol]`, watchlist, reports, chat.

### Frontend gaps (Phase 2 work)
- React Query hooks in `src/hooks/` lack `enabled: !!accessToken` gates (#8).
- `market-news.tsx`, `stock-news.tsx`, `brokerage-reports.tsx` — consume new endpoints.
- `dashboard` page widgets — confirm they call newly-paginated endpoints (`data.items`).
- Empty/loading/error states for the 3 demo flows.

### Infrastructure ready
- Docker Compose: Postgres, Redis, Qdrant, vLLM all defined.
- Frontend rewrite `/api/v1/* → backend` set.

## Ontology (Key Entities)

| Entity | Type | Fields | Relationships |
|--------|------|--------|---------------|
| User | core domain | id, email, name, role, apiCallsToday | hasMany Watchlist, ChatSession, Report |
| Stock | core domain | id, symbol, nameKo, nameEn, market, sector, currentPrice | hasMany StockPrice, FinancialStatement, NewsArticle, BrokerageReport |
| StockPrice | supporting | priceDate, open, high, low, close, volume, changeRate | belongsTo Stock |
| FinancialStatement | supporting | fiscalYear, fiscalQuarter, revenue, operatingProfit, netIncome, per, pbr, roe | belongsTo Stock |
| NewsArticle | supporting | title, source, publishedAt, url, sentiment | belongsTo Stock (or market-wide for #9) |
| BrokerageReport | supporting | broker, reportDate, targetPrice, rating, summary | belongsTo Stock |
| Watchlist | supporting | name, isDefault, displayOrder | belongsTo User, hasMany Stock |
| ChatSession | supporting | title, createdAt | belongsTo User, hasMany ChatMessage |
| ChatMessage | supporting | role, content, createdAt | belongsTo ChatSession (#7 surfaces these) |
| Pipeline | external | name, lastRunAt, status | independent (cron/Make) |

## Ontology Convergence

| Round | Entity Count | New | Changed | Stable | Stability Ratio |
|-------|-------------|-----|---------|--------|----------------|
| 1 | 6 (User, Stock, Dashboard, AuthSession, MEDIUM-issue trio) | 6 | - | - | N/A |
| 2 | 7 (added DemoFlow as a meta-entity) | 1 | 0 | 6 | 86% |
| 3 | 9 (added FinancialStatement, NewsArticle, BrokerageReport; AuthSession dropped) | 3 | 0 | 5 | 71% |
| 4 | 10 (added Pipeline as external; demo flows formalized; final list) | 1 | 0 | 9 | 90% |

Domain model converges around Stock + supporting time-series/text data + auth surface.

## Risk Register

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| DART/KIS API rate limits during seed | Medium | High | Throttle + resume markers + small-batch first |
| pykrx returns inconsistent volume/close on holidays | Medium | Low | Skip non-trading days, log and continue |
| Qdrant ingestion of brokerage reports is slow | Medium | Medium | Seed top 30 only for Phase 2; defer rest |
| Frontend hook `enabled: !!accessToken` gate breaks SSR/hydration | Low | Medium | Guard via `useEffect` mount, not server-render |
| Migration drift between models and Alembic head | Medium | High | `make migrate` + manual `alembic check` before seed |

## Interview Transcript

<details>
<summary>Full Q&A (4 rounds)</summary>

### Round 1 — Goal Clarity
**Q:** Phase 2의 진짜 산출물은? (E2E vs UX 완성도 vs 둘 다 vs MEDIUM 우선)
**A:** End-to-end 동작 (인증 → 시드 → 대시보드 실데이터)
**Ambiguity:** 40%

### Round 2 — Success Criteria
**Q:** "E2E 동작" verify 기준 (구체 demo flow 3개 vs 자동화 vs QA 체크리스트 vs 시드+렌더링)
**A:** 구체 demo flow 3개 통과
**Ambiguity:** 25%

### Round 3 — Constraints
**Q:** Scope 경계 + MEDIUM 이슈 포함 여부 (Minimal vs Standard vs Full)
**A:** Full: KOSPI+KOSDAQ + 전체 데이터 + MEDIUM 3건 모두
**Ambiguity:** 17%

### Round 4 — Contrarian (data source feasibility)
**Q:** API 키 빈값인데 Full 가능한가? (실 키 vs Mock vs Hybrid vs Standard 축소)
**A:** 실제 API 키 있음 — 설정 후 실 pipeline 실행
**Ambiguity:** 11%
</details>

## Suggested Next Step

The 3-stage pipeline (deep-interview → ralplan → autopilot) would normally take this spec, refine via Planner/Architect/Critic consensus, then execute. Given the project's documented preference for tight feedback (CLAUDE.md: testing before every commit, paste test results in PR), recommend the consensus path before unleashing autonomous execution on a multi-pipeline data seed.
