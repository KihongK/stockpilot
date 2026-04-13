# StockPilot Status

> 매 작업 완료 시 업데이트합니다.

## Current Branch

`feature/phase1-completion`

## Environment

- `.env`: 프로젝트 루트에서 통합 관리 (backend + frontend)
- Backend `config.py`: `env_file="../.env"`
- Frontend `next.config.ts`: `dotenv`로 상위 `../.env` 로드
- `CORS_ORIGINS`: JSON 배열 형식 필수 `["http://localhost:3000"]`

## Recent Changes (2026-04-13) — Infra Polish

- **Makefile**: `test-backend`, `lint`, `migrate` targets now use `uv run` prefix (fixes Permission denied / ruff not found errors on macOS)
- **Makefile**: Added `format` target (`uv run ruff format .`)
- **`.env.example`**: Improved `SIDECAR_TOKEN` and `ENCRYPTION_KEY` comments — added generation one-liners and production warnings
- **`README.md`**: Added "필수 키 생성" subsection with Fernet/sidecar token generation commands, `make migrate` first-run note, and optional `make seed-skills` CI note

## Recent Changes (2026-04-13) — Phase 4 Integration Smoke Test

- **Integration smoke test passed** end-to-end on local stack:
  - Alembic: 4 new tables created + `stamp head` applied (25 tables total, baseline via `Base.metadata.create_all`)
  - Codex sidecar Docker image (`stockpilot-codex-sidecar`) built; container `/health` returns 200
  - Backend: register (201) / login (200) / auth-gated endpoints (401 without token, 200 with token)
  - Provider credentials: POST 201 (Fernet-encrypted store) + GET list + DB persistence verified
  - `GET /api/v1/agents` returns 6 sub-agents with full frontmatter (display_name, default_skills, allowed_skills, default_model, system_prompt_preview)
  - `GET /api/v1/skills` returns 21 skills (18 per-agent + 3 shared) synced from filesystem at startup
- **Issue #10, #11, #12 FIXED** (Phase 4 integration gaps discovered and patched during smoke test):
  - `SkillRegistry.SYSTEM_SKILLS_DIR` corrected: `backend/skills/` → `backend/agents/skills/`
  - `app/main.py` lifespan now calls `SkillRegistry.sync_system_skills()` on startup (idempotent)
  - `app/routers/agents.py` replaced hard-coded stub with `AgentLoader.load_agents_from_dir(sub_agents/)` reads
  - `skill_loader.load_skills_from_dir` uses `rglob("*.md")` + skips README files
  - `agent_loader.load_agents_from_dir` skips README files

## Recent Changes (2026-04-12) — Phase 4 Wave 1

- **Phase 4 Wave 1**: Skill-based sub-agent orchestration foundation
  - New ORM models: `Skill`, `CustomSkillRevision`, `AgentSkillBinding`, `ProviderCredential`
  - New Pydantic schemas: `app/schemas/skill.py`, `app/schemas/provider.py`
  - New services: `CredentialService` (Fernet encrypt/decrypt), `SkillService` (CRUD + binding), `ProviderService` (credential + sidecar test)
  - New routers: `GET|POST /api/v1/skills`, `PATCH|DELETE /api/v1/skills/{id}`, `GET|POST|DELETE /api/v1/providers/credentials`, `POST /api/v1/providers/test`, `GET /api/v1/agents`, `GET /api/v1/agents/{name}`, `GET|PATCH /api/v1/agents/{name}/skills`
  - Alembic migration: `0001_add_skill_tables.py` adds 4 new tables
  - `config.py` — added `ENCRYPTION_KEY`, `CODEX_SIDECAR_URL`, `SIDECAR_TOKEN` settings
  - `pyproject.toml` — added `cryptography>=42.0.0` dependency
  - Tests: `test_skills.py` (7 tests), `test_providers.py` (8 tests) — all 18 new tests pass
  - Pytest config fixed: `asyncio_mode=auto`, `asyncio_default_fixture_loop_scope=session`, `NullPool` for test isolation

## Recent Changes (2026-04-12)

- **Issue #3 FIXED**: `GET /reports` and `GET /reports/search` now return `PaginatedResponse[ReportResponse]` — added `func.count` total query, `math.ceil` pages calculation
- **Issue #4 FIXED**: `GET /stocks` now returns `PaginatedResponse[StockResponse]` — same pattern; frontend hooks already consumed `data.items` uniformly
- Added `PaginatedResponse[T]` generic schema to `backend/app/schemas/base.py`
- **Issue #2 IN PROGRESS**: Added `backend/app/schemas/base.py` with `BaseSchema` (camelCase `alias_generator`, `populate_by_name=True`, `from_attributes=True`); all 10 schema files migrated from `BaseModel` → `BaseSchema`; backend now emits camelCase JSON (`nameKo`, `currentPrice`, etc.)



- **Issue #1 FIXED**: Replaced `passlib` with direct `bcrypt` library in `security.py` — eliminates 500 on register/login caused by bcrypt 4.1+ version incompatibility
- **Issue #5 FIXED**: `create_watchlist` now returns explicit empty stocks list instead of triggering async lazy-load; `update_watchlist` re-fetches via `get_watchlist` (selectinload) to avoid same bug
- **Issue #6 FIXED**: `CORS_ALLOW_ALL` default changed to `False`; when `True`, `allow_credentials` is now set to `False` (mutually exclusive per CORS spec)
- Added `tests/test_auth.py` with unit tests for bcrypt hash/verify and watchlist create

## Recent Changes (2026-04-11)

- `.env` 통합: `backend/.env` 삭제, 루트 `.env`로 통합
- `CORS_ORIGINS` JSON 배열 형식으로 수정
- `market-news.tsx`: `Array.isArray` 방어 추가
- `stock-news.tsx`, `brokerage-reports.tsx`: paginated response (`data.items`) 대응
- `frontend/next.config.ts`: `dotenv`로 상위 `.env` 로드
- README: 최초 실행/이후 실행 분리, .env 통합 안내
- 문서 분리: STATUS, STRUCTURE, ISSUES, ROADMAP
