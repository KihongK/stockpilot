# StockPilot 아키텍처 문서

## 목차

1. [시스템 개요](#1-시스템-개요)
2. [레이어 아키텍처](#2-레이어-아키텍처)
3. [백엔드 구조](#3-백엔드-구조)
4. [프론트엔드 구조](#4-프론트엔드-구조)
5. [Agent 오케스트레이션](#5-agent-오케스트레이션)
6. [데이터 흐름](#6-데이터-흐름)
7. [데이터베이스 설계](#7-데이터베이스-설계)
8. [데이터 파이프라인](#8-데이터-파이프라인)
9. [인프라 및 배포](#9-인프라-및-배포)
10. [설계 결정 사항](#10-설계-결정-사항)

---

## 1. 시스템 개요

StockPilot은 한국 주식 시장에 특화된 AI 분석 서비스입니다.
핵심 차별점은 **Multi-Agent 시스템**으로, 여러 전문 Agent가 각기 다른 데이터 소스를 분석한 뒤 그 결과를 종합하여 하나의 투자 인사이트를 도출합니다.

### 핵심 설계 원칙

- **한국 주식 우선, 확장 가능한 구조**: 현재는 KOSPI/KOSDAQ 대상이지만 `market_type` 필드와 데이터 소스 추상화를 통해 해외 시장으로 확장 가능
- **프레임워크 없는 Agent 오케스트레이션**: LangGraph/LangChain 미사용, `BaseAgent` + `Orchestrator` 직접 구현
- **Harness-first, OpenAI-first V1**: V1 happy path는 OpenAI API와 Codex-style tool/prompt contracts를 기준으로 설계하고, generalized BYO/OpenAI-compatible 엔드포인트는 이후 단계로 분리
- **보고서 저장/검색/비교**: 일회성 분석이 아닌 축적 가능한 리서치 자산

---

## 2. 레이어 아키텍처

```
┌──────────────────────────────────────────────────────────────┐
│                     CLIENT LAYER                             │
│  Next.js 16 · TypeScript · Tailwind · shadcn/ui             │
│  Pages: Dashboard, Stock Detail, Reports, Chat, Watch       │
│  State: TanStack Query (서버) + Zustand (클라이언트)          │
│  Realtime: WebSocket (시세) + SSE (리포트 진행률, 채팅)       │
└────────────────────┬──────────────┬─────────────────────────┘
                     │ REST/SSE     │ WebSocket
┌────────────────────▼──────────────▼─────────────────────────┐
│                     API LAYER                                │
│  FastAPI · Python 3.12 · async/await                        │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Routers (7) → Services (6) → Models/Schemas         │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Agent Orchestration Engine                           │   │
│  │  Orchestrator → Agent Pool → Harness-first Router     │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Background Worker (Redis Queue Consumer)             │   │
│  └──────────────────────────────────────────────────────┘   │
└──┬──────────┬──────────┬──────────┬────────────────────────┘
   │          │          │          │
┌──▼──────────▼──────────▼──────────┴────────────────────────┐
│                     DATA LAYER                              │
│  PostgreSQL 16    Redis 7       Qdrant                      │
│  · 15 테이블       · 가격 캐시     · 리포트 임베딩            │
│  · 파티셔닝        · 세션 관리     · BGE-M3                 │
│  · pg_trgm        · 태스크 큐     · 코사인 유사도            │
│  · JSONB          · pub/sub      ·                         │
└──┬─────────────────────────────────────────────────────────┘
   │
┌──▼─────────────────────────────────────────────────────────┐
│             EXTERNAL DATA + MODEL RUNTIMES                 │
│  DART OpenAPI   KIS API/pykrx   Naver News   Naver증권      │
│  OpenAI API (V1 default)   Optional OpenAI-compatible endpoint │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. 백엔드 구조

### 디렉토리 레이아웃

```
backend/
├── app/                    # FastAPI 애플리케이션
│   ├── main.py             # 앱 팩토리 (create_app)
│   ├── config.py           # 환경 설정 (pydantic-settings)
│   ├── dependencies.py     # FastAPI 의존성 주입
│   ├── core/               # 횡단 관심사
│   ├── models/             # SQLAlchemy ORM 모델
│   ├── schemas/            # Pydantic 요청/응답 스키마
│   ├── routers/            # API 엔드포인트 핸들러
│   └── services/           # 비즈니스 로직
├── agents/                 # Agent 오케스트레이션 엔진
├── pipelines/              # 데이터 수집 파이프라인
└── worker.py               # 백그라운드 워커 프로세스
```

### 요청 처리 흐름

```
HTTP 요청
    → CORSMiddleware
    → RateLimitMiddleware
    → Router (엔드포인트 매칭)
    → Dependencies (DB 세션, 인증 체크)
    → Service (비즈니스 로직)
    → Model (DB 쿼리)
    → Schema (응답 직렬화)
    → HTTP 응답
```

### 주요 모듈 설명

| 모듈 | 파일 | 역할 |
|------|------|------|
| **Config** | `app/config.py` | 모든 환경 변수를 `Settings` 클래스로 관리. `pydantic-settings` 사용, `.env` 자동 로드 |
| **Database** | `app/core/database.py` | `create_async_engine` + `async_sessionmaker`. 모든 DB 접근은 비동기 |
| **Security** | `app/core/security.py` | JWT 토큰 생성/검증 (`python-jose`), 비밀번호 해싱 (`passlib[bcrypt]`) |
| **Dependencies** | `app/dependencies.py` | `get_db()`: 요청 단위 DB 세션, `get_current_user()`: JWT 디코딩 → User 객체 |
| **Services** | `app/services/` | 라우터와 모델 사이의 비즈니스 로직 계층. DB 트랜잭션 관리 담당 |

### 프로세스 모델

| 프로세스 | 역할 | 실행 방법 |
|----------|------|-----------|
| **backend** | API 서버 (HTTP + WebSocket) | `uvicorn app.main:app` |
| **worker** | 리포트 생성 큐 소비자 | `python worker.py` |
| **scheduler** | 데이터 수집 크론 (worker 내 실행) | APScheduler (worker 프로세스 내부) |

---

## 4. 프론트엔드 구조

### 기술 선택 근거

| 기술 | 이유 |
|------|------|
| **Next.js App Router** | 서버 컴포넌트로 초기 로딩 최적화, 파일 기반 라우팅 |
| **TanStack Query** | 서버 상태 캐싱, 자동 재검증, 옵티미스틱 업데이트 |
| **Zustand** | 클라이언트 전용 상태 (인증, UI)를 위한 경량 상태 관리 |
| **shadcn/ui** | Tailwind 기반 커스터마이즈 가능한 컴포넌트, 복사-붙여넣기 방식 |
| **lightweight-charts** | TradingView 수준의 캔들스틱 차트, 경량 |

### 상태 관리 전략

```
서버 상태 (API 데이터)          → TanStack Query
  └ 캐싱, 무효화, 백그라운드 리패치, 페이지네이션

클라이언트 상태 (UI)            → Zustand
  └ 사이드바 접기, 테마, 활성 워치리스트

실시간 상태 (시세)             → WebSocket Context
  └ 가격 업데이트 → TanStack Query 캐시 머지

폼 상태                       → React Hook Form + Zod
  └ 로그인, 회원가입, 리포트 생성, 알림 설정

URL 상태 (필터/페이지)         → Next.js searchParams
  └ 리포트 필터, 종목 검색 파라미터
```

### 실시간 데이터 흐름

```
KIS WebSocket → Backend → Redis pub/sub → FastAPI WebSocket → Next.js
                                                                  │
                                                    useRealtimePrices()
                                                                  │
                                                    React Query 캐시 업데이트
                                                                  │
                                                    컴포넌트 자동 리렌더
```

### 페이지 구성

| 경로 | 페이지 | 주요 컴포넌트 |
|------|--------|---------------|
| `/dashboard` | 대시보드 | WatchlistWidget, MarketOverview, SectorHeatmap, RecentReports, MarketNews |
| `/stocks/[symbol]` | 종목 상세 | StockHeader, PriceChart (캔들스틱), FinancialSummary, StockNews |
| `/reports` | 리포트 목록 | ReportFilters, ReportCard 그리드 |
| `/reports/new` | 리포트 생성 | 종목 선택, 리포트 유형, 생성 버튼 |
| `/reports/[id]` | 리포트 상세 | ReportProgress (생성 중) 또는 ReportContent (완료) |
| `/chat` | AI 채팅 | ChatSidebar, ChatMessages, ChatInput, SourceCitations |
| `/watchlist` | 관심 종목 | WatchlistTable, AlertsPanel, AddStockDialog |

---

## 5. Agent 오케스트레이션

### 아키텍처

프레임워크(LangGraph 등) 없이 직접 구현한 오케스트레이션 엔진입니다.
3가지 핵심 추상화로 구성됩니다:

```
┌─────────────────────────────────────────────────┐
│                Orchestrator                       │
│  · 실행 계획 관리 (phase별 병렬/순차)               │
│  · Agent 디스패치 및 결과 수집                      │
│  · 에러 처리 (재시도, 부분 실패 허용)               │
│  · 진행률 보고 (Redis pub/sub → SSE)               │
└──────────┬──────────────────────────────────────┘
           │
    ┌───────────────▼───────────────┐
    │  Harness-first LLM Router      │
    │  V1 default  → OpenAI API      │
    │  Optional    → OpenAI-compatible│
    │               endpoint (post-V1)│
    └───────────────┬────────────────┘
           │
    ┌──────▼──────────────────────────────────────┐
    │              Agent Pool                       │
    │  ┌──────────┐ ┌──────────┐ ┌──────────┐     │
    │  │Financial │ │News      │ │Research  │     │
    │  │Agent     │ │Agent     │ │Agent     │     │
    │  └──────────┘ └──────────┘ └──────────┘     │
    │  ┌──────────┐ ┌──────────┐ ┌──────────┐     │
    │  │Community │ │Analyst   │ │Report    │     │
    │  │Agent     │ │Agent     │ │Agent     │     │
    │  └──────────┘ └──────────┘ └──────────┘     │
    └─────────────────────────────────────────────┘
```

### 핵심 클래스

| 클래스 | 파일 | 역할 |
|--------|------|------|
| `BaseAgent` | `agents/base.py` | 모든 Agent의 ABC. `execute()`, `get_llm_complexity()`, `get_required_context()` |
| `AgentTask` | `agents/base.py` | 작업 단위 (입력/출력, 상태, LLM 프로바이더, 토큰/비용 추적) |
| `AgentContext` | `agents/base.py` | Agent 간 공유 컨텍스트 (종목, 결과 딕셔너리, 메타데이터) |
| `LLMRouter` | `agents/llm_router.py` | complexity/intent 기반 OpenAI 모델 선택. post-V1 OpenAI-compatible endpoint 확장 지점 |
| `Orchestrator` | `agents/orchestrator.py` | 실행 계획 기반 phase별 실행, 재시도, 타임아웃 |
| `TaskQueue` | `agents/task_queue.py` | Redis 기반 리포트 생성 큐, 진행률 pub/sub |

### 리포트 생성 실행 계획

```python
REPORT_EXECUTION_PLAN = [
    # Phase 1: 데이터 수집 (병렬 실행)
    [AgentType.FINANCIAL, AgentType.NEWS, AgentType.RESEARCH],
    # Phase 2: 종합 분석 (Phase 1 결과 필요)
    [AgentType.ANALYST],
    # Phase 3: 보고서 생성 (Phase 2 결과 필요)
    [AgentType.REPORT],
]
```

- Phase 1의 3개 Agent는 `asyncio.gather()`로 **병렬 실행**
- Phase 2, 3은 이전 Phase 결과에 의존하므로 **순차 실행**
- Phase 1에서 일부 Agent 실패 시 → 부분 결과로 계속 진행 (graceful degradation)
- Phase 2, 3 실패 시 → 전체 실패 (critical failure)

### LLM 라우팅 매트릭스

| Agent / 작업 | Provider | 이유 |
|--------------|----------|------|
| FinancialAgent | **OpenAI** | 다단계 재무 비율 분석, 추세 서술 |
| NewsAgent | **OpenAI** | 감성 분류/요약 — 동일 provider 내 경량 호출 |
| ResearchAgent | **OpenAI** | RAG 멀티 문서 합성, 복합 추론 |
| CommunityAgent | **Optional / post-V1** | 의견 분류 — 기본 V1 경로 밖 |
| AnalystAgent | **OpenAI** | 교차 검증, 리스크 평가, 인사이트 도출 |
| ReportAgent | **OpenAI** | 장문 구조화 보고서 생성 |
| 채팅 쿼리 분류 | **OpenAI** | 어떤 Agent가 필요한지 구조화 분류 |
| 채팅 최종 답변 | **OpenAI** | Agent 결과 기반 합성 답변 |

### 채팅 흐름

```
사용자 질문
    → _classify_chat_query() [OpenAI]
    → 필요한 Agent만 선별 호출 (병렬)
    → _generate_chat_answer() [OpenAI] — Agent 결과를 컨텍스트로 전달
    → SSE 스트리밍 응답
```

---

## 6. 데이터 흐름

### 리포트 생성 (비동기)

```
1. POST /api/v1/reports
    → ReportService: DB에 report 레코드 생성 (status=pending)
    → TaskQueue.enqueue_report(): Redis 큐에 추가
    → 즉시 202 응답 (report_id 반환)

2. Worker 프로세스
    → TaskQueue.dequeue_report(): Redis 큐에서 가져옴
    → Orchestrator.run_report(): 3-phase Agent 실행
    → 각 phase 완료 시 TaskQueue.update_progress()
    → Redis pub/sub으로 진행률 이벤트 발행

3. 프론트엔드
    → GET /api/v1/reports/:id/status (SSE 또는 polling)
    → ReportProgress 컴포넌트에서 Agent별 진행률 표시
    → 완료 시 ReportContent로 전환
```

### 실시간 시세

```
KIS WebSocket (장중 09:00-15:30 KST)
    → PriceCollector: 메시지 파싱
    → stock_prices_realtime 테이블 upsert
    → Redis PUBLISH price:{symbol} {data}
    → FastAPI WebSocket handler: Redis SUBSCRIBE → 클라이언트 전송
    → useRealtimePrices(): WebSocket onMessage → React Query 캐시 머지
```

### 뉴스 수집 + 감성/요약 분석

```
APScheduler (1시간 간격)
    → NaverNewsCollector.collect_news_for_stock()
    → BeautifulSoup으로 기사 파싱
    → news_articles 테이블 upsert (source_url UNIQUE로 중복 방지)

APScheduler (2시간 간격)
    → NaverNewsCollector.run_sentiment_analysis()
    → 미처리 기사 조회
    → OpenAI로 감성/요약 분석 (score: -1.0 ~ 1.0, label: positive/negative/neutral)
    → sentiment_score, sentiment_label 업데이트
```

---

## 7. 데이터베이스 설계

### ERD 관계도

```
users
  ├── 1:N → watchlists
  │           └── N:M → stocks (via watchlist_items)
  ├── 1:N → watchlist_alerts → stocks
  ├── 1:N → reports
  │           └── N:M → stocks (via report_stocks)
  │           └── 1:N → agent_tasks
  └── 1:N → chat_sessions
              └── 1:N → chat_messages

stocks
  ├── 1:N → stock_prices (파티셔닝)
  ├── 1:1 → stock_prices_realtime
  ├── 1:N → financial_statements
  ├── 1:N → news_articles
  └── 1:N → brokerage_reports

pipeline_runs (독립)
```

### 주요 테이블 상세

#### stock_prices (파티셔닝)

시세 데이터는 분기별 레인지 파티셔닝 적용:

```sql
CREATE TABLE stock_prices (...) PARTITION BY RANGE (price_date);
CREATE TABLE stock_prices_2026_q1 PARTITION OF stock_prices
    FOR VALUES FROM ('2026-01-01') TO ('2026-04-01');
```

- 이유: 일별 시세가 종목수 x 거래일수 만큼 빠르게 증가
- 효과: 특정 기간 조회 시 해당 파티션만 스캔, 오래된 파티션 DROP으로 빠른 정리

#### reports (JSONB content)

```json
{
  "executive_summary": "...",
  "financial_analysis": { ... },
  "news_sentiment": { ... },
  "brokerage_consensus": { ... },
  "risk_assessment": { ... },
  "recommendation": { ... },
  "metadata": {
    "agents_used": ["financial", "news", "research"],
    "llm_provider": "openai",
    "total_tokens": 15000,
    "generation_time_sec": 45
  }
}
```

- JSONB를 선택한 이유: Agent 조합에 따라 섹션이 가변적, 스키마 진화에 유연
- `content_markdown` 컬럼에 렌더링용 Markdown도 별도 저장

#### 인덱스 전략

| 테이블 | 인덱스 | 용도 |
|--------|--------|------|
| stocks | `GIN (name_ko gin_trgm_ops)` | 한글 유사 검색 |
| stock_prices | `(stock_id, price_date DESC)` | 종목별 최신 시세 조회 |
| news_articles | `(stock_id, published_at DESC)` | 종목별 최신 뉴스 |
| reports | `GIN (tags)` | 태그 기반 리포트 검색 |
| watchlist_alerts | `(stock_id, status) WHERE status = 'active'` | 활성 알림 부분 인덱스 |

---

## 8. 데이터 파이프라인

### 수집 스케줄

```python
# APScheduler 설정 (backend/pipelines/scheduler.py)

daily_prices:      매일 16:00 KST (장 마감 후)
hourly_news:       09:00-16:00 KST 매시 정각
offhours_news:     00:00, 04:00, 20:00 KST
brokerage_reports: 6시간마다 (00:30, 06:30, 12:30, 18:30)
dart_financials:   분기별 (1/4/7/10월 1일, 15일)
sentiment_batch:   2시간마다
```

### Qdrant 벡터 DB (증권사 리포트 RAG)

```
수집: Naver증권 크롤링 → PDF 다운로드 → pdfplumber 텍스트 추출
청킹: 512 토큰, 50 토큰 오버랩
임베딩: BGE-M3 (BAAI/bge-m3, 다국어, 벡터 1024차원)
저장: Qdrant "brokerage_reports" 컬렉션, 코사인 유사도
검색: ResearchAgent가 종목 관련 청크 검색 → OpenAI로 합성
```

### Rate Limiting

| 소스 | 제한 | 대응 |
|------|------|------|
| DART OpenAPI | ~10,000 req/day, 5 req/sec | asyncio.Semaphore(5), 0.3s 딜레이 |
| Naver 크롤링 | robots.txt 준수 | 1 req/sec, polite crawling |
| KIS WebSocket | 연결 수 제한 | 단일 연결, 심볼 구독 관리 |
| pykrx | ~1 req/sec | 순차 실행, 에러 시 3회 재시도 |

---

## 9. 인프라 및 배포

### Docker Compose 서비스

| 서비스 | 이미지 | 포트 | 역할 |
|--------|--------|------|------|
| frontend | ./frontend (빌드) | 3000 | Next.js 웹 서버 |
| backend | ./backend (빌드) | 8000 | FastAPI API 서버 |
| worker | ./backend (빌드) | - | 백그라운드 워커 |
| postgres | postgres:16-alpine | 5432 | 관계형 데이터베이스 |
| redis | redis:7-alpine | 6379 | 캐시, 큐, pub/sub |
| qdrant | qdrant/qdrant:latest | 6333 | 벡터 데이터베이스 |

`docker/vllm`은 optional legacy artifact입니다. 기본 compose 경로에서는 시작하지 않으며, post-V1에 OpenAI-compatible 로컬 엔드포인트를 실험할 때만 `legacy-local-llm` profile로 사용합니다.

### 개발 환경 vs 프로덕션

| 항목 | 개발 (dev) | 프로덕션 |
|------|-----------|---------|
| 백엔드 | `--reload` 핫 리로드, 볼륨 마운트 | Gunicorn + Uvicorn workers |
| 프론트엔드 | `next dev` (HMR) | `next build` + `next start` |
| LLM runtime | OpenAI API 기본, 필요 시 `OPENAI_BASE_URL`로 실험적 대체 | OpenAI API primary, 동일 계약 유지 |
| CORS | 모든 origin 허용 | 특정 도메인만 허용 |
| DB | 기본 비밀번호 | 강력한 비밀번호 + SSL |

### Nginx 리버스 프록시

```
/ → frontend:3000        # 정적 파일 + SSR
/api/ → backend:8000     # REST API
/ws/ → backend:8000      # WebSocket (upgrade 처리)
```

---

## 10. 설계 결정 사항

### ADR-001: LangGraph 대신 직접 구현

**결정**: Agent 오케스트레이션을 LangGraph/LangChain 없이 직접 구현

**이유**:
- Agent 수가 6개로 제한적, 복잡한 그래프 불필요
- 실행 계획이 고정적 (3-phase 파이프라인)
- 프레임워크 의존성 제거로 디버깅 용이
- LLM 라우팅 로직을 세밀하게 제어 가능

**트레이드오프**: 스트리밍, 체크포인팅 등 고급 기능은 직접 구현해야 함

### ADR-002: OpenAI-first, Harness-first V1

**결정**: V1 happy path는 OpenAI API 하나로 통일하고, Codex-style harness contracts를 기준으로 에이전트 프롬프트/도구 인터페이스를 정리한다.

**이유**:
- 사용자와 개발자가 따라야 할 기본 경로를 하나로 유지할 수 있음
- GPU/로컬 모델 운영을 기본 요구사항에서 제거해 초기 셋업을 단순화할 수 있음
- 이후 `OPENAI_BASE_URL`만 바꿔 OpenAI-compatible 엔드포인트로 확장하기 쉬움

**후속 확장**: `docker/vllm`은 post-V1 실험용 로컬 OpenAI-compatible 엔드포인트로만 유지한다.

### ADR-003: JSONB로 리포트 콘텐츠 저장

**결정**: reports.content를 정규화된 테이블 대신 JSONB로 저장

**이유**:
- Agent 조합에 따라 리포트 구조가 가변적
- 개발 초기 스키마 변경이 빈번할 것으로 예상
- PostgreSQL JSONB는 인덱싱 및 부분 쿼리 지원

**트레이드오프**: 복잡한 집계 쿼리는 정규화 대비 불리

### ADR-004: pykrx를 MVP 기본 시세 소스로

**결정**: MVP에서는 pykrx(일봉), 이후 KIS WebSocket(실시간) 추가

**이유**:
- pykrx는 즉시 사용 가능 (증권사 계좌 불필요)
- KIS API는 계좌 개설 + 승인 절차 필요 (수일~수주)
- 아키텍처는 실시간 대응 가능하게 미리 설계 (WebSocket, Redis pub/sub)

### ADR-005: 커뮤니티 Agent MVP 제외

**결정**: Community Agent는 Phase 4 이후 선택적 구현

**이유**:
- 네이버 종목토론방 데이터 품질 불안정
- 크롤링 법적 리스크 추가 검토 필요
- 재무/뉴스/증권사 리포트만으로 충분한 인사이트 도출 가능
