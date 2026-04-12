# Phase 4 Plan: Skill-Based Sub-Agent Orchestration (oh-my-codex pattern)

## Goal
Replace Anthropic-direct LLM calls with a **provider-abstracted, skill-driven sub-agent system** modeled after oh-my-codex. Users (admin) can enable/disable system-provided skills per agent and author their own custom skills via UI. 1차 provider = Codex CLI.

## Acceptance Criteria

### Backend
- [ ] DB has `skills`, `agent_skill_bindings`, `custom_skill_revisions`, `provider_credentials` tables (Alembic migration applied).
- [ ] `backend/agents/skills/` contains 18 system skills as `.md` files with YAML frontmatter; loader parses all without error on startup.
- [ ] `backend/agents/sub_agents/` contains 6 sub-agent `.md` definitions (financial, news, research, community, analyst, report).
- [ ] `SkillRegistry.get_active_skills(user_id, agent_name)` returns merged system + user skills with binding state.
- [ ] `SkillInvoker.invoke(user_id, agent_name, query, context)` calls codex-sidecar with: composed system prompt (sub-agent + active skills) + tool catalog + user credentials + returns structured response.
- [ ] `POST /api/v1/providers/credentials` stores Fernet-encrypted Codex token (master key from `.env` `ENCRYPTION_KEY`).
- [ ] `POST /api/v1/providers/test` validates credential by calling sidecar `/v1/auth/test`.
- [ ] `GET /api/v1/skills`, `POST /api/v1/skills`, `PATCH /api/v1/skills/{id}`, `DELETE /api/v1/skills/{id}` work with auth.
- [ ] `GET /api/v1/agents`, `GET /api/v1/agents/{name}`, `PATCH /api/v1/agents/{name}/skills` work.
- [ ] All endpoints require `Depends(get_current_user)`.
- [ ] Backend integration tests cover skill CRUD, binding toggle, invoker mock-call.

### Codex Sidecar (Node.js)
- [ ] `services/codex-sidecar/` is a Node 20 + TypeScript HTTP service (Hono framework) listening on port 4001.
- [ ] Exposes `POST /v1/complete`, `POST /v1/chat`, `POST /v1/auth/test`, `POST /v1/tools/callback`.
- [ ] Authenticates incoming requests via `X-Sidecar-Token` header (set in `.env`).
- [ ] Per request, spawns `codex exec --quiet` with prompt + writes user-specific config (token, MCP servers if any) to a temp dir.
- [ ] Tool calls emitted by Codex are forwarded to backend `/api/v1/internal/tools/invoke` (callback URL), result returned to Codex.
- [ ] Streams stdout chunks via SSE for `/v1/chat`.
- [ ] Dockerfile: `node:20-alpine` + `npm install -g @openai/codex` + service bundle.
- [ ] `docker-compose.yml` adds `codex-sidecar` service; removes (or comments) `vllm`.
- [ ] Sidecar unit test (mock subprocess).

### Skill Content (18 skills + 6 sub-agents)
Located in `backend/agents/skills/{financial,news,research,community,analyst,report,shared}/*.md` and `backend/agents/sub_agents/*.md`. See §3 for full list.

### Frontend
- [ ] `/settings` route (added to sidebar nav).
- [ ] `/settings/providers` — register/remove Codex token, "Test connection" button.
- [ ] `/settings/agents` — 6 sub-agent cards; click to detail.
- [ ] `/settings/agents/[name]` — agent system prompt preview + skill toggle matrix + default model selector.
- [ ] `/settings/skills` — system skills (read-only, fork button) + custom skills (editable).
- [ ] `/settings/skills/new` — markdown editor (CodeMirror) + YAML frontmatter form + validation + save.
- [ ] `/settings/skills/[id]` — edit + version history view.
- [ ] React Query hooks: `use-providers`, `use-skills`, `use-agents`, `use-agent-skill-bindings`.
- [ ] `pnpm build` passes; basic happy-path manual smoke for each settings page.

### Quality Gates
- [ ] `make test-backend` passes.
- [ ] `cd frontend && pnpm build` passes.
- [ ] `make lint` passes.
- [ ] STATUS.md, STRUCTURE.md, ROADMAP.md updated.
- [ ] ROADMAP.md Phase 4 description updated to "Skill-based sub-agent orchestration (oh-my-codex pattern)".
- [ ] `pyproject.toml`: `anthropic` removed; new deps: `cryptography` (Fernet).
- [ ] `frontend/package.json`: add `@uiw/react-codemirror`, `@codemirror/lang-markdown`, `@codemirror/lang-yaml`.

## Constraints (CLAUDE.md compliance)
- English code/comments/commits; Korean docs OK.
- Service constructor injection.
- Lazy router imports.
- All endpoints `Depends(get_current_user)` except internal callbacks (sidecar→backend, secured by `X-Sidecar-Token`).
- Tests `@pytest.mark.asyncio + async def test_xxx(db)`.
- Conventional commits with `Co-authored-by: Claude <noreply@anthropic.com>` HEREDOC.

## Architecture

```
User UI (/settings/*)
   │ REST
FastAPI (skills/agents/providers routers)
   │
   ├─ SkillRegistry ── filesystem (system) + DB (custom)
   ├─ AgentRegistry ── filesystem (sub_agents/*.md)
   ├─ SkillInvoker  ── composes prompt + calls sidecar HTTP
   ├─ ToolRegistry  ── @register_tool decorator + DB binding
   └─ CredentialService ── Fernet AES-GCM
         │
         ▼ HTTP (X-Sidecar-Token)
   codex-sidecar (Node.js, port 4001)
         │
         ├─ POST /v1/chat → spawn `codex exec` subprocess
         ├─ Pipes user prompt + writes per-req config
         ├─ Tool call emit → callback to FastAPI
         └─ Stream stdout via SSE
```

## Implementation Steps (5 waves, 4 parallel workers in wave 2)

### Wave 1 (worker: skill-models) — Foundation [serial, blocks W2 backend workers]

1. **Alembic migration** for new tables:
   - `skills(id UUID PK, name VARCHAR(120) UNIQUE, source VARCHAR(20), agent_types JSONB, body TEXT, frontmatter JSONB, owner_user_id UUID NULL FK→users, version INT, created_at, updated_at)`
   - `agent_skill_bindings(id UUID PK, user_id UUID FK, agent_name VARCHAR(80), skill_name VARCHAR(120), enabled BOOL, model_override VARCHAR(80) NULL, created_at, UNIQUE(user_id, agent_name, skill_name))`
   - `custom_skill_revisions(id UUID PK, skill_id UUID FK, body TEXT, frontmatter JSONB, created_by_user_id UUID FK, created_at)`
   - `provider_credentials(id UUID PK, user_id UUID FK, provider VARCHAR(40), encrypted_blob BYTEA, last_validated_at TIMESTAMPTZ NULL, created_at, UNIQUE(user_id, provider))`
2. ORM models in `backend/app/models/skill.py`, `agent_skill_binding.py`, `provider_credential.py`.
3. Pydantic schemas (`BaseSchema` derived) in `backend/app/schemas/skill.py`, `provider.py`.
4. `backend/app/services/credential_service.py` — Fernet encrypt/decrypt with `ENCRYPTION_KEY` from settings.
5. `backend/app/services/skill_service.py` — CRUD + binding ops.
6. `backend/app/services/provider_service.py` — credential CRUD + sidecar `/v1/auth/test` proxy.
7. Routers: `backend/app/routers/skills.py`, `agents.py` (replace existing if needed), `providers.py`.
8. Wire into `app/main.py` router list.
9. Add `ENCRYPTION_KEY` to `.env.example` + `config.py` setting.
10. Tests in `backend/tests/test_skills.py`, `test_providers.py` (CRUD + auth + 401 cases).

### Wave 2 — 4 parallel workers

#### W2a (worker: skill-runtime) — Skill loader & invoker
1. `backend/agents/runtime/__init__.py`
2. `backend/agents/runtime/skill_loader.py` — read `skills/**/*.md`, parse YAML frontmatter via `python-frontmatter` lib, validate against `SkillFrontmatter` Pydantic model.
3. `backend/agents/runtime/agent_loader.py` — same for `sub_agents/*.md`.
4. `backend/agents/runtime/skill_registry.py` — singleton; `reload()` on startup; `get_active_skills(user_id, agent_name) → list[Skill]` merging system + user (DB query) + binding state.
5. `backend/agents/runtime/tool_registry.py` — `@register_tool(name, description, input_schema)` decorator catalog.
6. `backend/agents/runtime/skill_invoker.py` — `async def invoke(user_id, agent_name, query, context)`:
   - Compose system prompt: sub_agent.body + concatenated active skill bodies
   - Build tool catalog from active skills' `required_tools`
   - Get user codex credential (via `CredentialService.decrypt(user_id, 'codex')`)
   - Call sidecar `POST /v1/chat` with `Authorization: Bearer <user_token>`, system, user_query, tools[]
   - Handle tool callback URLs (sidecar will POST back to `/api/v1/internal/tools/invoke`)
   - Return structured `InvokerResult { text, tool_calls, usage, latency_ms }`
7. **Migrate orchestrator.py**: replace `llm_router.completion(...)` with `skill_invoker.invoke(user_id=..., agent_name=task.agent_type, ...)`.
8. **Internal tools router**: `backend/app/routers/internal_tools.py` (sidecar-only, secured by `X-Sidecar-Token`) — receives tool name + args + user_id, dispatches to `tool_registry`.
9. **Built-in tools** (`backend/app/tools/`): `search_stocks.py`, `get_stock_detail.py`, `get_price_history.py`, `get_financials.py`, `get_news_by_symbol.py`, `search_brokerage_reports.py`, `get_market_news.py`, `list_my_watchlists.py`, `add_to_watchlist.py`, `create_alert.py`, `list_my_reports.py`, `create_report_async.py`, `get_report_status.py`. Each registers via `@register_tool`.
10. Tests for loader (parsing), invoker (mock sidecar), tool dispatch.

#### W2b (worker: codex-sidecar) — Node.js HTTP service
1. `services/codex-sidecar/package.json`, `tsconfig.json`, `src/server.ts` (Hono).
2. `src/codex-runner.ts` — spawn `codex exec --quiet`, pipe stdin (system + messages + tools as JSON), parse stdout JSON, return.
3. `src/auth.ts` — verify `X-Sidecar-Token` middleware.
4. `src/tools.ts` — when codex emits tool_call, forward to backend `BACKEND_INTERNAL_URL/api/v1/internal/tools/invoke` with user_id passthrough.
5. `src/sse.ts` — for `/v1/chat` streaming.
6. `Dockerfile`: `FROM node:20-alpine` → install codex CLI globally → copy bundle → `node dist/server.js`.
7. `docker-compose.yml` patch:
   - Remove or comment `vllm` service.
   - Add `codex-sidecar` service (port 4001, env: `SIDECAR_TOKEN`, `BACKEND_INTERNAL_URL=http://backend:8000`).
   - Backend env: `CODEX_SIDECAR_URL=http://codex-sidecar:4001`, `SIDECAR_TOKEN=...`.
8. Vitest unit test mocking spawn.
9. README in `services/codex-sidecar/README.md`.

#### W2c (worker: skill-content) — 18 skills + 6 sub-agents
1. `backend/agents/sub_agents/financial.md`, `news.md`, `research.md`, `community.md`, `analyst.md`, `report.md`. Each: frontmatter (name, display_name, default_skills[], allowed_skills, default_model: "gpt-5"), body (system prompt in English).
2. `backend/agents/skills/financial/{analyze-per-trend, compare-quarterly, extract-dart-summary, calc-financial-ratios}.md`
3. `backend/agents/skills/news/{classify-sentiment, extract-key-events, summarize-news-batch}.md`
4. `backend/agents/skills/research/{synthesize-broker-views, search-rag-reports, compare-target-prices}.md`
5. `backend/agents/skills/community/{analyze-discussion-sentiment, extract-trending-topics}.md`
6. `backend/agents/skills/analyst/{risk-assessment, generate-investment-thesis, identify-catalysts}.md`
7. `backend/agents/skills/report/{structure-comprehensive, structure-financial-only, format-markdown}.md`
8. `backend/agents/skills/shared/{search-stocks, get-stock-context, format-citations}.md`
9. Each skill MUST have valid YAML frontmatter: `name, description, agent_types[], required_tools[], inputs, model_hint, output_schema?`.
10. README in `backend/agents/skills/README.md` documenting how to add a custom skill.

#### W2d (worker: frontend-settings) — Settings UI
1. Add `/settings` to sidebar nav (`frontend/src/components/layout/sidebar.tsx`).
2. `app/(main)/settings/layout.tsx` — sub-tabs: Providers / Agents / Skills / Account.
3. `app/(main)/settings/providers/page.tsx` — list credentials, add Codex token form, "Test" button.
4. `app/(main)/settings/agents/page.tsx` — grid of 6 agent cards (icon, name, active skill count).
5. `app/(main)/settings/agents/[name]/page.tsx` — system prompt preview + skill matrix toggle + model selector + save.
6. `app/(main)/settings/skills/page.tsx` — tabs: System / Custom; search; "+ New" button.
7. `app/(main)/settings/skills/new/page.tsx` — CodeMirror markdown editor + YAML frontmatter form + live preview + save.
8. `app/(main)/settings/skills/[id]/page.tsx` — edit + revision history dropdown.
9. Components: `provider-card.tsx`, `agent-card.tsx`, `agent-skill-matrix.tsx`, `skill-card.tsx`, `skill-editor.tsx`, `frontmatter-form.tsx`.
10. Hooks: `use-providers.ts`, `use-skills.ts`, `use-agents.ts`, `use-agent-bindings.ts`.
11. Install `@uiw/react-codemirror @codemirror/lang-markdown @codemirror/lang-yaml @codemirror/theme-one-dark` via `pnpm add`.

### Wave 3 (worker: integration-and-docs) — Final wiring [serial after W2]
1. Run `make test-backend && make lint && cd frontend && pnpm build`.
2. Update STATUS.md, STRUCTURE.md, ROADMAP.md, ISSUES.md (no new MEDIUM expected; but log if found).
3. Generate ENCRYPTION_KEY example + setup notes in README.
4. Manual smoke: `make up` → register Codex token in /settings/providers → run a sample skill via Settings → verify response.
5. Commit chain (Conventional Commits, English, HEREDOC, `Co-authored-by: Claude`).

## Risks & Mitigations

| Risk | Mitigation |
|------|-----------|
| Codex CLI behavior changes between versions | Pin version in Dockerfile (`@openai/codex@<latest stable>`); revisit per minor |
| User token leak in logs | Never log `Authorization` header; sidecar redacts; backend only stores ciphertext |
| Skill markdown parse failures | Loader fails fast on startup with file:line; CI lint script `python -m backend.agents.runtime.skill_loader --check` |
| Tool callback loop (sidecar → backend → ...) | `X-Sidecar-Token` only valid for tool callbacks; rate limit per user |
| Frontmatter schema drift | Pydantic `SkillFrontmatter` validates; CI lint checks; clear error messages in editor |
| Migration breaks existing data | New tables only; no schema changes to existing tables |
| Wave 2 conftest.py contention | W2a lands `tests/conftest.py` skill fixtures first; others don't touch root conftest |

## Worker Assignments

| Worker | Tasks | Wave | Blocked By |
|--------|-------|------|------------|
| skill-models | Wave 1 (10 steps) | 1 | — |
| skill-runtime | W2a (10 steps) | 2 | skill-models |
| codex-sidecar | W2b (9 steps) | 2 | — |
| skill-content | W2c (10 steps) | 2 | — |
| frontend-settings | W2d (11 steps) | 2 | skill-models (API endpoints; can stub) |
| integration-and-docs | Wave 3 | 3 | all of W2 |

## Verification Checklist (Phase 4 done)
- [ ] `make up && make test-backend && make lint && cd frontend && pnpm build` all pass.
- [ ] `/settings/providers` accepts Codex token, "Test" returns valid.
- [ ] `/settings/agents/financial` shows 4 default skills, toggle persists.
- [ ] `/settings/skills/new` creates a custom skill, appears in catalog.
- [ ] An end-to-end skill invocation via UI returns text from Codex sidecar (mocked or real if API key set).
- [ ] No `anthropic` import remains in `backend/`.
- [ ] STATUS/STRUCTURE/ROADMAP updated.

## Out of Scope (Phase 4)
- vLLM provider (re-add later via `VLLMProvider`)
- Multi-provider routing (only Codex 1차)
- Skill marketplace / sharing
- Skill execution analytics dashboard (basic `llm_call_log` table only, no UI)
- WebSocket streaming of skill output (use SSE only in sidecar)
- MCP servers (postponed; Q1 deferred)
