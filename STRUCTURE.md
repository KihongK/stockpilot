# StockPilot Project Structure

> 프로젝트 구조 변경 시 이 문서를 업데이트합니다.

## Backend (`backend/`)

| 경로 | 역할 |
|------|------|
| `app/main.py` | FastAPI 앱, 라우터 등록, CORS/예외 미들웨어 |
| `app/config.py` | pydantic-settings (`../.env` 로드) |
| `app/core/security.py` | JWT 발급/검증, bcrypt 해싱 |
| `app/core/database.py` | async SQLAlchemy 엔진 + 세션 |
| `app/models/` | ORM 모델 19개 (User, Stock, Report, Skill, AgentSkillBinding, ProviderCredential 등) |
| `app/models/skill.py` | `Skill`, `CustomSkillRevision` — 커스텀 스킬 + 리비전 히스토리 |
| `app/models/agent_skill_binding.py` | `AgentSkillBinding` — 유저별 에이전트-스킬 활성화 매핑 |
| `app/models/provider_credential.py` | `ProviderCredential` — Fernet 암호화 토큰 저장 |
| `app/schemas/base.py` | `BaseSchema` — camelCase alias_generator, populate_by_name, from_attributes |
| `app/schemas/skill.py` | 스킬 CRUD + 에이전트 바인딩 스키마 |
| `app/schemas/provider.py` | 프로바이더 자격증명 스키마 |
| `app/schemas/` | Pydantic 요청/응답 스키마 (모두 `BaseSchema` 상속, 응답은 **camelCase** 직렬화) |
| `app/routers/` | API 엔드포인트 9모듈: auth, stocks, watchlists, reports, chat, pipelines, agents, skills, providers |
| `app/services/` | 비즈니스 로직 9개 (constructor injection: `Service(db)`) |
| `app/services/credential_service.py` | Fernet 암호화/복호화 + 자격증명 CRUD |
| `app/services/skill_service.py` | 스킬 CRUD + 바인딩 upsert |
| `app/services/provider_service.py` | 자격증명 관리 + 사이드카 테스트 프록시 |
| `agents/` | AI Agent 6개 + `llm_router.py` (Claude/vLLM 라우팅) + `orchestrator.py` |
| `pipelines/` | 데이터 수집: DART 재무제표, 주가, 뉴스, 증권사 리포트 |

## Frontend (`frontend/`)

| 경로 | 역할 |
|------|------|
| `next.config.ts` | API rewrite (`/api/v1/*` → backend), `dotenv` 로드 |
| `src/app/(auth)/` | 로그인, 회원가입 페이지 |
| `src/app/(main)/` | dashboard, stocks/[symbol], reports, chat, watchlist |
| `src/components/ui/` | shadcn/ui 기본 컴포넌트 |
| `src/components/{dashboard,stock,report,chat,watchlist}/` | 도메인별 컴포넌트 |
| `src/hooks/` | React Query 훅 (use-stocks, use-reports, use-watchlists 등) |
| `src/stores/auth-store.ts` | Zustand 인증 상태 (tokens, user, login/logout) |
| `src/lib/api-client.ts` | fetch 래퍼 (JWT 자동첨부, 401 재시도, 토큰 갱신) |
| `src/lib/websocket.ts` | WebSocket 매니저 (실시간 시세) |
| `src/types/` | 타입 정의 (**camelCase** ← 백엔드와 불일치) |

## Infrastructure

| 서비스 | 포트 | 용도 |
|--------|------|------|
| PostgreSQL | 5432 | 메인 DB (15 테이블, 파티셔닝) |
| Redis | 6379 | 캐시, pub/sub, 태스크 큐 |
| Qdrant | 6333 | 벡터 DB (증권사 리포트 RAG) |
| vLLM | 8080 | 로컬 LLM (뉴스 감성분석 등) |

## Key Patterns

- **환경 변수**: 루트 `.env` 하나로 통합 관리
- **API 응답**: 일부 plain 배열, 일부 `{ items, total, page, size, pages }` — 통일 필요
- **인증 흐름**: `auth-store` → `api-client` (Bearer 토큰) → 백엔드 `get_current_user`
- **데이터 흐름**: React Query `queryFn` → `apiClient.get()` → Next.js rewrite → FastAPI
