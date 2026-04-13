# StockPilot Known Issues

> 이슈 수정 시 상태를 `OPEN` → `FIXED`로 변경합니다. 새 이슈 발견 시 추가합니다.

## CRITICAL

| # | 이슈 | 위치 | 상태 |
|---|------|------|------|
| 1 | passlib/bcrypt 버전 비호환 — register/login 500 에러 | `backend/app/core/security.py` | FIXED |
| 2 | snake_case/camelCase 불일치 — 백엔드 snake_case, 프론트엔드 camelCase | 전체 API 응답/프론트엔드 타입 | FIXED |
| 3 | `GET /reports` 응답 타입 불일치 — plain 배열 vs `{ items: [] }` | `backend/app/routers/reports.py`, `frontend/src/hooks/use-reports.ts` | FIXED |
| 4 | `GET /stocks` 응답 타입 불일치 — 동일 패턴 | `backend/app/routers/stocks.py`, `frontend/src/hooks/use-stocks.ts` | FIXED |

## HIGH

| # | 이슈 | 위치 | 상태 |
|---|------|------|------|
| 5 | watchlist 생성 500 — selectinload 누락 | `backend/app/services/watchlist_service.py:32` | FIXED |
| 6 | CORS_ALLOW_ALL + credentials 보안 위반 | `backend/app/main.py` CORS 설정 | FIXED |

## MEDIUM

| # | 이슈 | 위치 | 상태 |
|---|------|------|------|
| 7 | 채팅 메시지 GET 엔드포인트 없음 | `backend/app/routers/chat.py` | FIXED |
| 8 | React Query 훅 auth 가드 누락 (useWatchlists, useAlerts, useReports) | `frontend/src/hooks/` | FIXED |
| 9 | `/stocks/market/news` 엔드포인트 없음 — 시장 뉴스 위젯 빈 상태 | 백엔드 라우터 미구현 | FIXED |
| 10 | Phase 4 통합 갭 — SkillRegistry 경로 오류(`backend/skills/`) 및 lifespan 미호출로 skills 테이블 빈 상태 | `backend/agents/runtime/skill_registry.py`, `backend/app/main.py` | FIXED |
| 11 | Phase 4 통합 갭 — `/api/v1/agents` 라우터가 filesystem `sub_agents/*.md` 미연동(stub 응답) | `backend/app/routers/agents.py` | FIXED |
| 12 | Phase 4 통합 갭 — `skill_loader.glob("*.md")`가 하위 디렉터리 미재귀 + README.md 포함 | `backend/agents/runtime/skill_loader.py`, `agent_loader.py` | FIXED |

## Confirmed Working

- 모든 프론트엔드 페이지 렌더링 (200)
- API 프록시 (Next.js rewrite → backend)
- WebSocket 핸드셰이크 (`/api/v1/stocks/ws/prices`)
- 토큰 갱신/로그아웃 API
- 파이프라인/에이전트 헬스체크
- Docker PostgreSQL/Redis/Qdrant 연결
