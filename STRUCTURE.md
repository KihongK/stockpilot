# StockPilot Project Structure

> 프로젝트 구조 변경 시 이 문서를 업데이트합니다.

## Backend (`backend/`)

| 경로 | 역할 |
|------|------|
| `app/main.py` | FastAPI 앱, 라우터 등록, CORS/예외 미들웨어 |
| `app/config.py` | pydantic-settings (`../.env` 로드) |
| `app/core/security.py` | JWT 발급/검증, bcrypt 해싱 |
| `app/core/database.py` | async SQLAlchemy 엔진 + 세션 |
| `app/models/` | ORM 모델 15개 (User, Stock, Report, ChatSession 등) |
| `app/schemas/` | Pydantic 요청/응답 스키마 (**snake_case**) |
| `app/routers/` | API 엔드포인트 7모듈: auth, stocks, watchlists, reports, chat, pipelines, agents |
| `app/services/` | 비즈니스 로직 6개 (constructor injection: `Service(db)`) |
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
