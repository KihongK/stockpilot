# StockPilot 개발 로드맵

> 최종 업데이트: 2026-04-20

## 전체 현황

```
Phase 0  ████████████████████  완료 — 프로젝트 스켈레톤
Phase 1  ████████████████████  완료 — Persona/Workspace/Cron 시스템 (DB + CRUD)
Phase 2  ░░░░░░░░░░░░░░░░░░░░  미착수 — 데이터 수집 파이프라인
Phase 3  ░░░░░░░░░░░░░░░░░░░░  미착수 — 인증 + 종목 대시보드
Phase 4  ░░░░░░░░░░░░░░░░░░░░  미착수 — 워치리스트 + 실시간 시세
Phase 5  ░░░░░░░░░░░░░░░░░░░░  미착수 — Agent 오케스트레이션 (비서/매니저)
Phase 6  ░░░░░░░░░░░░░░░░░░░░  미착수 — AI 리포트 생성/조회
Phase 7  ░░░░░░░░░░░░░░░░░░░░  미착수 — AI 채팅 + 크론 잡
Phase 8  ░░░░░░░░░░░░░░░░░░░░  미착수 — 프론트엔드 (Persona/Workspace/Cron UI)
Phase 9  ░░░░░░░░░░░░░░░░░░░░  미착수 — 실시간 WebSocket + 선제 메시지
Phase 10 ░░░░░░░░░░░░░░░░░░░░  미착수 — 폴리시 + 배포
```

---

## Phase 0: 프로젝트 스켈레톤 ✅ 완료

프로젝트의 전체 구조와 기반 코드를 구축했다.

### 완료 항목

| 영역 | 내용 |
|------|------|
| **인프라** | Docker Compose (7 서비스), Makefile, `.env.example` |
| **Backend 구조** | FastAPI 앱 팩토리, config, dependencies, core (DB/Redis/Security/Middleware) |
| **DB 스키마** | 15개 테이블 DDL (`init.sql`), Alembic 설정 |
| **ORM 모델** | User, Stock, StockPrice, FinancialStatement, NewsArticle, BrokerageReport, Report, ChatSession, ChatMessage, AgentTask, Watchlist, WatchlistItem, WatchlistAlert |
| **Pydantic 스키마** | Auth, Stock, Report, Chat, Watchlist, Agent, Pipeline |
| **API 라우터** | Auth, Stocks, Watchlists, Reports, Chat, Agents, Pipelines (46 endpoints) |
| **서비스 레이어** | AuthService, StockService, ReportService, ChatService, WatchlistService, AlertService |
| **Agent 시스템** | BaseAgent, Orchestrator, LLMRouter, TaskQueue, 6개 도메인 Agent |
| **데이터 파이프라인** | Scheduler, DartCollector, PriceCollector, NewsCollector, BrokerageCollector, EmbeddingService |
| **Worker** | 백그라운드 리포트 생성 큐 워커 |
| **Frontend 구조** | Next.js 16 App Router, 28개 컴포넌트, hooks, stores, types, API client |
| **문서** | architecture.md, development.md |

---

## Phase 1: Persona/Workspace/Cron 시스템 (DB + CRUD) ✅ 완료

설계 스펙(`docs/superpowers/specs/2026-04-10-persona-workspace-cron-design.md`) 기반으로 3단 계층 시스템의 데이터 레이어와 CRUD API를 구현한다.

### 완료 항목 ✅

| 항목 | 커밋 | 파일 |
|------|------|------|
| Persona SQLAlchemy 모델 + 테스트 | `6128e85` | `models/persona.py`, `tests/test_models.py` |
| Workspace SQLAlchemy 모델 + 테스트 | `8b02ba6` | `models/workspace.py` |
| ActivityLog, CronJob, CronJobRun 모델 + 테스트 | `712626d` | `models/activity_log.py`, `models/cron_job.py` |
| ChatSession/AgentTask 필드 확장 | `b8aaa30` | `models/chat.py`, `models/agent_task.py` |
| 모델 등록 (\_\_init\_\_, alembic, init.sql) | `46c3dad` | `models/__init__.py`, `alembic/env.py`, `init.sql` |
| Persona Pydantic 스키마 | `2f5fd18` | `schemas/persona.py` |
| Workspace, CronJob 스키마 | `d1e67c8` | `schemas/workspace.py`, `schemas/cron_job.py` |
| PersonaService (CRUD + 모델 핫스왑) | `df9b7f4` | `services/persona_service.py` |
| WorkspaceService (CRUD + 페르소나 관리) | `050b89e` | `services/workspace_service.py` |
| ActivityService (로깅 + 조회) | `4fc3701` | `services/activity_service.py` |
| Persona API 라우터 | `198e894` | `routers/personas.py` |
| Workspace API 라우터 | `49709eb` | `routers/workspaces.py` |
| CronService (CRUD + 즉시 실행 + 실행 이력) | — | `services/cron_service.py` |
| CronJob API 라우터 | — | `routers/cron_jobs.py` |
| Secretary API 라우터 (활동 요약/세션 정리) | — | `routers/secretary.py` |
| main.py 라우터 등록 (cron_jobs, secretary) | — | `main.py`, `schemas/__init__.py` |
| CronJob 서비스 통합 테스트 (7 cases) | — | `tests/test_cron_service.py` |
| Secretary API 통합 테스트 (3 cases) | — | `tests/test_secretary.py` |

### 남은 항목 ❌

| 항목 | 우선순위 | 설명 |
|------|----------|------|
| Alembic 마이그레이션 생성 | 높음 | `alembic revision --autogenerate` 실행 (DB 환경 필요) |

---

## Phase 2: 데이터 수집 파이프라인 구현

스켈레톤으로 작성된 파이프라인 코드를 실제 동작하도록 구현한다.

### 작업 목록

| 항목 | 설명 |
|------|------|
| **DART 재무제표 수집기** | `dart_collector.py` — DART OpenAPI 연동, 분기 재무제표 파싱, DB 저장 |
| **주가 일봉 수집기** | `price_collector.py` — pykrx 라이브러리로 KOSPI/KOSDAQ 일봉 OHLCV 수집 |
| **뉴스 수집기** | `news_collector.py` — 네이버 뉴스 크롤링, OpenAI-first 감성 분석/요약 연동 (필요 시 local provider 확장) |
| **증권사 리포트 수집기** | `brokerage_collector.py` — PDF 다운로드 → 텍스트 추출 → BGE-M3 임베딩 → Qdrant 저장 |
| **임베딩 서비스** | `embedding_service.py` — BGE-M3 sentence-transformers 연동 검증 |
| **스케줄러 설정** | `scheduler.py` — APScheduler 크론 잡 실제 설정 (수집 주기별) |
| **종목 마스터 시드** | `scripts/seed_stocks.py` — KRX에서 KOSPI/KOSDAQ 전 종목 마스터 데이터 수집 |
| **Qdrant 초기화** | `scripts/init_qdrant.py` — 컬렉션 생성, 인덱스 설정 |
| **초기 수집 스크립트** | `scripts/run_initial_collection.py` — 첫 데이터 수집 (과거 데이터 백필) |
| **파이프라인 모니터링** | Pipeline 실행 상태 DB 기록, 에러 재시도 로직 |

### 검증 기준

- [ ] `make seed` 실행 후 stocks 테이블에 KOSPI/KOSDAQ 종목 로드 확인
- [ ] DART API로 삼성전자(005930) 재무제표 수집/저장 확인
- [ ] pykrx로 최근 3개월 일봉 데이터 수집 확인
- [ ] 뉴스 크롤링 + 감성분석 결과 DB 저장 확인
- [ ] Qdrant에 증권사 리포트 임베딩 저장 + 유사도 검색 확인

---

## Phase 3: 인증 + 종목 대시보드

프론트엔드와 백엔드를 연결하여 기본 사용자 플로우를 완성한다.

### 작업 목록

| 항목 | 설명 |
|------|------|
| **회원가입/로그인** | 프론트엔드 auth 페이지 ↔ 백엔드 JWT 연동 |
| **인증 미들웨어** | 프론트엔드 route guard, 토큰 자동 갱신 |
| **종목 검색** | 한글 종목명 검색 (pg_trgm), 자동완성 |
| **종목 상세 페이지** | 종목 헤더, 기본 시세 정보 표시 |
| **캔들스틱 차트** | lightweight-charts로 일봉/주봉/월봉 차트 렌더링 |
| **재무 요약** | 재무제표 데이터 표/차트 표시 |
| **관련 뉴스** | 종목별 뉴스 목록 + 감성 라벨 표시 |
| **시장 개요 위젯** | KOSPI/KOSDAQ 지수, 거래량 표시 |

### 검증 기준

- [ ] 회원가입 → 로그인 → 대시보드 접근 플로우 동작
- [ ] "삼성전" 검색 시 삼성전자 자동완성
- [ ] 종목 상세 페이지에서 캔들스틱 차트 + 재무 요약 + 뉴스 표시

---

## Phase 4: 워치리스트 + 실시간 시세

### 작업 목록

| 항목 | 설명 |
|------|------|
| **워치리스트 CRUD** | 프론트엔드 ↔ 백엔드 워치리스트 생성/관리 연동 |
| **워치리스트 위젯** | 대시보드에 관심 종목 시세 요약 표시 |
| **가격 알림** | 알림 조건 설정 (상한/하한/변동률/거래량) |
| **KIS WebSocket 연동** | `price_collector.py` — 한국투자증권 실시간 시세 수신 |
| **Redis Pub/Sub** | 실시간 시세 → Redis → Backend WebSocket → Frontend |
| **실시간 시세 UI** | WebSocket 훅 + 실시간 가격 변동 표시 |

### 검증 기준

- [ ] 워치리스트 생성 → 종목 추가/제거 동작
- [ ] 장중 실시간 시세 업데이트 (WebSocket)
- [ ] 가격 알림 조건 도달 시 알림 발생

---

## Phase 5: Agent 오케스트레이션 구현 (비서/매니저)

설계 스펙의 3단 계층(비서 → 매니저 → 에이전트)을 실제 동작하도록 구현한다.

### 작업 목록

| 항목 | 설명 |
|------|------|
| **PersonaRegistry** | `agents/persona_registry.py` — DB Persona ↔ 런타임 에이전트 인스턴스 매핑, 상태 관리, LLM 핫스왑 |
| **SecretaryOrchestrator** | `agents/secretary_orchestrator.py` — 사용자 요청 라우팅, 크로스WS 중계, 활동 종합 정리 |
| **ManagerOrchestrator** | `agents/manager_orchestrator.py` — 워크스페이스 내 에이전트 태스크 분배, 오케스트레이션 |
| **DelegationService** | `services/delegation_service.py` — 에이전트 간 태스크 위임 (direct/manager/secretary) |
| **LLM Router 확장** | `agents/llm_router.py` — OpenAI-first 기본값 + persona별 `openai|claude|local` 설정 우선순위 적용 |
| **BaseAgent 확장** | `agents/base.py` — persona_id, status 필드 추가 |
| **Orchestrator 확장** | `agents/orchestrator.py` — AgentContext에 persona 정보 주입 |
| **6개 도메인 Agent 연결** | 기존 Agent에 persona_id 매핑 |

### 검증 기준

- [ ] 비서에게 요청 → 적절한 매니저/에이전트로 라우팅 확인
- [ ] 크로스 워크스페이스 태스크 위임 동작
- [ ] 페르소나별 LLM 모델 핫스왑 동작
- [ ] ActivityLog에 모든 에이전트 활동 기록

---

## Phase 6: AI 리포트 생성/조회

Agent 파이프라인을 연결하여 실제 종목 분석 리포트를 생성한다.

### 작업 목록

| 항목 | 설명 |
|------|------|
| **Financial Agent** | DART 재무제표 조회 → 비율/추세 분석 (OpenAI V1 default) |
| **News Agent** | 뉴스 감성 분석 결과 집계 (OpenAI V1 default, local optional) |
| **Research Agent** | Qdrant RAG로 증권사 리포트 유사 검색 + 합성 (OpenAI V1 default) |
| **Analyst Agent** | 3개 Agent 결과 종합 → 리스크 평가 + 투자 인사이트 (OpenAI V1 default, Claude optional) |
| **Report Agent** | 최종 구조화 JSON + Markdown 보고서 생성 (OpenAI V1 default, Claude optional) |
| **Worker 연동** | Redis 태스크 큐 → 백그라운드 리포트 생성 |
| **SSE 진행률** | 리포트 생성 진행률 실시간 스트리밍 |
| **리포트 UI** | 리포트 목록, 상세 뷰, 진행률 바 프론트엔드 |
| **리포트 비교** | 2개 종목 비교 리포트 기능 |
| **리포트 검색** | 리포트 전문 검색 |

### 검증 기준

- [ ] "삼성전자 분석해줘" → 3-Phase Agent 파이프라인 실행 → 리포트 생성
- [ ] SSE로 진행률 실시간 표시
- [ ] 생성된 리포트 목록/상세 조회 동작

---

## Phase 7: AI 채팅 + 크론 잡

자연어 채팅 인터페이스와 동적 크론 잡 시스템을 구현한다.

### 작업 목록

| 항목 | 설명 |
|------|------|
| **채팅 서비스 연동** | `chat_service.py` — stream_response()에서 에이전트 오케스트레이터 호출 |
| **SSE 스트리밍 응답** | 채팅 메시지 SSE 실시간 스트리밍 |
| **출처 인용** | 뉴스/리포트/재무 데이터 출처 표시 |
| **채팅 UI** | 메시지 인터페이스, 소스 인용 컴포넌트 |
| **페르소나 채팅 연결** | 특정 페르소나와 대화 (persona_id 기반 세션) |
| **CronService** | `services/cron_service.py` — 동적 등록/실행/DB↔APScheduler 동기화 |
| **크론 API** | `routers/cron_jobs.py` — CRUD + 즉시 실행 + 실행 이력 |
| **크론 실행 엔진** | 크론 트리거 → CronJobRun 생성 → target 페르소나 태스크 실행 |
| **비서 크론 관리** | 실패 감지/알림, 중복 감지, 실행 요약 |

### 검증 기준

- [ ] 채팅에서 "삼성전자 어떻게 생각해?" → 에이전트 SSE 응답 + 출처 인용
- [ ] 크론 잡 등록 → 스케줄에 따라 자동 실행
- [ ] 크론 실행 이력 조회

---

## Phase 8: 프론트엔드 — Persona/Workspace/Cron UI

3단 계층 시스템의 프론트엔드를 구현한다.

### 작업 목록

| 항목 | 설명 |
|------|------|
| **사이드바 리팩토링** | 비서 상단 고정 + 워크스페이스 접이식 트리 + 에이전트 상태 dot |
| **비서 페이지** | `/secretary` — 비서 채팅, 전체 활동 요약, 세션 관리 |
| **워크스페이스 페이지** | `/workspaces`, `/workspaces/[id]` — 목록 + 상세 (소속 에이전트, 매니저 채팅) |
| **페르소나 관리 페이지** | `/personas` — 프리셋/커스텀 목록, 생성/편집 폼 (프롬프트, 모델, 아바타) |
| **크론 잡 대시보드** | `/cron-jobs` — 전체 크론 목록, 실행 이력, 등록 폼, 즉시 실행 |
| **채팅 페르소나 연동** | 채팅 UI에 페르소나 아바타 + 이름 표시, 상태 인디케이터 |
| **hooks 추가** | `use-personas.ts`, `use-workspaces.ts`, `use-cron-jobs.ts` |
| **stores 추가** | `workspace-store.ts` Zustand 상태 |
| **types 추가** | Persona, Workspace, CronJob TypeScript 타입 |

### 검증 기준

- [ ] 사이드바에서 워크스페이스/에이전트 트리 표시 + 상태 확인
- [ ] 페르소나 생성/편집/삭제 동작
- [ ] 크론 잡 등록 → 대시보드에서 실행 이력 확인
- [ ] 특정 에이전트 클릭 → 해당 페르소나 채팅 세션 시작

---

## Phase 9: 실시간 WebSocket + 선제 메시지

에이전트 상태 실시간 동기화와 에이전트 → 사용자 선제 알림을 구현한다.

### 작업 목록

| 항목 | 설명 |
|------|------|
| **에이전트 WebSocket** | `/api/v1/ws/agents` — 에이전트 상태 변경, 알림, 크론 이벤트 |
| **상태 이벤트** | `agent_status_change` — idle/working/waiting + task_summary |
| **선제 메시지** | `agent_notification` — 에이전트가 먼저 사용자에게 알림 (급등 감지 등) |
| **크론 이벤트** | `cron_job_event` — 크론 실행 상태 실시간 표시 |
| **활동 업데이트** | `activity_update` — 전체 활동 스트림 |
| **프론트 실시간 훅** | `use-agent-status.ts` — WebSocket 에이전트 상태 구독 |
| **알림 배너 UI** | 선제 메시지 → 배너 표시 → 클릭 시 해당 세션 이동 |

### 검증 기준

- [ ] 에이전트 작업 중 → 사이드바 상태 dot 실시간 변경
- [ ] 에이전트 선제 메시지 → 알림 배너 표시 → 세션 이동
- [ ] 크론 잡 실행 → 실시간 상태 업데이트

---

## Phase 10: 폴리시 + 배포

최종 품질 개선과 프로덕션 배포를 진행한다.

### 작업 목록

| 항목 | 설명 |
|------|------|
| **다크 모드** | next-themes 기반 라이트/다크 테마 전환 |
| **성능 최적화** | React Query 캐싱 전략, 이미지 최적화, 번들 사이즈 |
| **에러 처리** | 전역 에러 바운더리, API 에러 토스트, 재시도 로직 |
| **로딩 상태** | 스켈레톤 UI, 로딩 인디케이터 |
| **접근성** | ARIA 라벨, 키보드 네비게이션 |
| **보안 강화** | Rate limiting 튜닝, CORS 정책, CSP 헤더 |
| **로깅/모니터링** | 구조화 로깅, 헬스체크 엔드포인트 |
| **CI/CD** | GitHub Actions (lint, test, build, deploy) |
| **프로덕션 배포** | Docker Compose 프로덕션 설정, SSL/TLS, 도메인 연결 |
| **문서 정리** | API 문서 최종 검수, 사용자 가이드 |

### 검증 기준

- [ ] Lighthouse 성능 점수 90+ 달성
- [ ] Docker Compose 프로덕션 환경에서 전체 서비스 정상 동작
- [ ] CI 파이프라인에서 lint + test + build 통과

---

## 의존성 그래프

```
Phase 0 (스켈레톤) ✅
  │
  ├── Phase 1 (Persona/Workspace CRUD) 🔄
  │     │
  │     ├── Phase 5 (Agent 오케스트레이션)
  │     │     │
  │     │     ├── Phase 6 (AI 리포트)
  │     │     ├── Phase 7 (AI 채팅 + 크론)
  │     │     │     │
  │     │     │     └── Phase 9 (실시간 WebSocket)
  │     │     │
  │     │     └── Phase 8 (프론트엔드 Persona/WS/Cron UI)
  │     │           │
  │     │           └── Phase 9 (실시간 WebSocket)
  │     │
  │     └── Phase 3 (인증 + 대시보드)
  │           │
  │           └── Phase 4 (워치리스트 + 실시간 시세)
  │
  ├── Phase 2 (데이터 파이프라인) ← Phase 3, 6에서 데이터 필요
  │
  └── Phase 10 (폴리시 + 배포) ← 모든 Phase 완료 후
```

### 권장 작업 순서

```
1. Phase 1 잔여 완료 (CronJob 서비스/라우터, 통합 테스트)
2. Phase 2 (데이터 파이프라인) — Phase 3, 6에서 실제 데이터 필요
3. Phase 3 (인증 + 대시보드) — 사용자 플로우 시작점
4. Phase 4 (워치리스트 + 실시간 시세)
5. Phase 5 (Agent 오케스트레이션) — 핵심 AI 기능의 기반
6. Phase 6 (AI 리포트) + Phase 7 (AI 채팅 + 크론) — 병렬 진행 가능
7. Phase 8 (프론트엔드 Persona/WS/Cron UI)
8. Phase 9 (실시간 WebSocket)
9. Phase 10 (폴리시 + 배포)
```

---

## 향후 비전

현재 구현과 별개로 장기적으로 고려 중인 방향:

| 주제 | 설명 |
|------|------|
| **게임 UI 전환** | 동물의 숲/스타듀밸리 스타일 — 에이전트가 시각적 캐릭터로 표현, 이동하며 대화하는 형태. 현재 백엔드에서 `Persona.config` JSONB에 visual 메타데이터를 지원하여 프론트 전환 시 백엔드 변경 최소화 |
| **해외 시장 확장** | `market_type` 필드 활용, 데이터 소스 추상화를 통해 NYSE/NASDAQ 등 지원 |
| **커뮤니티 분석** | 종목토론방 여론 분석 (Community Agent, 선택적 provider / 로컬 OpenAI-compatible provider 실험) |
| **프리미엄 기능** | 사용자 등급별 API 쿼터, 고급 분석 리포트 |
