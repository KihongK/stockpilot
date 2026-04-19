# StockPilot

한국 주식 시장을 위한 AI 기반 종목 분석 서비스.
Multi-Agent 시스템이 재무제표, 뉴스, 증권사 리포트를 수집/분석하여 투자 인사이트를 제공합니다.

## 주요 기능

| 기능 | 설명 |
|------|------|
| **주가 대시보드** | 관심 종목 시세 준실시간 표시, KOSPI/KOSDAQ 지수, 섹터 히트맵 |
| **AI 리서치** | 종목 종합 분석 보고서 자동 생성 (재무 + 뉴스 + 증권사 리포트 종합) |
| **AI 채팅** | 자연어로 종목/시장 질의응답, 출처 인용 포함 |
| **관심 종목 관리** | 워치리스트, 가격 알림 설정 |

## 기술 스택

```
Frontend:   Next.js 16 · TypeScript · Tailwind CSS · shadcn/ui
Backend:    FastAPI · Python 3.12 · SQLAlchemy (async) · Alembic
LLM:        OpenAI API (V1 default) · Codex-style harness-first orchestration
Vector DB:  Qdrant (BGE-M3 임베딩, 증권사 리포트 RAG)
DB:         PostgreSQL 16 (파티셔닝, pg_trgm 한글 검색)
Cache:      Redis 7 (실시간 가격 pub/sub, 태스크 큐, 세션)
Deploy:     Docker Compose (핵심 6 서비스 + optional legacy local-llm profile)
```

## 시스템 아키텍처

> V1의 기본 경로는 **OpenAI API + Codex-style harness contracts** 입니다. `docker/vllm`은 실험용/사후 확장용 OpenAI-compatible 로컬 엔드포인트로만 남겨두었고, 기본 compose 대상이 아닙니다.

```
┌─────────────────────────────────────────────────────┐
│  Next.js Frontend (:3000)                           │
│  Dashboard · Stock Detail · Reports · Chat · Watch  │
└──────────────┬─────────────────┬────────────────────┘
               │ REST/SSE        │ WebSocket
┌──────────────▼─────────────────▼────────────────────┐
│  FastAPI Backend (:8000)                            │
│  Auth · Stock · Report · Chat · Agent · Pipeline    │
│  ┌────────────────────────────────────────────┐     │
│  │  Agent Orchestration Engine                │     │
│  │  Financial · News · Research · Analyst ·   │     │
│  │  Report · (Community, optional post-V1)    │     │
│  │  Harness-first Router → OpenAI API         │     │
│  └────────────────────────────────────────────┘     │
└──┬──────────┬──────────┬──────────┬─────────────────┘
   │          │          │          │
┌──▼──┐  ┌───▼──┐  ┌───▼───┐  ┌────▼────┐
│PgSQL│  │Redis │  │Qdrant │  │OpenAI API│
│:5432│  │:6379 │  │:6333  │  │ managed │
└─────┘  └──────┘  └───────┘  └─────────┘
```

## Agent 구성

핵심 5개의 AI Agent가 V1 기본 경로를 구성하고, Community Agent는 post-V1 확장으로 남겨둡니다:

```
Phase 1 (병렬 수집)          Phase 2 (종합)         Phase 3 (보고서)
┌──────────────────┐
│ Financial Agent  │──┐
│ (DART 재무제표)   │  │
├──────────────────┤  │   ┌──────────────┐   ┌──────────────┐
│ News Agent       │──┼──→│ Analyst Agent│──→│ Report Agent │
│ (뉴스 감성 분석)  │  │   │ (인사이트 도출)│   │ (최종 보고서)  │
├──────────────────┤  │   └──────────────┘   └──────────────┘
│ Research Agent   │──┘
│ (증권사 리포트 RAG)│
└──────────────────┘
```

| Agent | Runtime | 역할 |
|-------|---------|------|
| Financial | OpenAI | DART 재무제표 분석, 비율/추세 도출 |
| News | OpenAI | 뉴스 감성/요약 분류 (V1 기본 경로) |
| Research | OpenAI | 증권사 리포트 RAG 검색 + 합성 |
| Community | Optional / post-V1 | 종목토론방 여론 분석 (선택) |
| Analyst | OpenAI | 위 결과 종합, 리스크 평가, 투자 인사이트 |
| Report | OpenAI | 구조화된 JSON + Markdown 보고서 생성 |

## 빠른 시작

### 사전 요구사항

- Docker & Docker Compose
- Node.js 20+ & pnpm
- Python 3.12+ & uv
- (선택) GPU 또는 self-hosted OpenAI-compatible endpoint (post-V1 실험용)

### 1. 환경 변수 설정

```bash
cp .env.example .env
# .env 파일을 열어 API 키들을 입력하세요:
# - OPENAI_API_KEY: OpenAI API 키 (V1 필수)
# - OPENAI_MODEL: 기본 모델명 (예: gpt-5)
# - OPENAI_BASE_URL: 기본값 https://api.openai.com/v1
# - DART_API_KEY: DART OpenAPI 키 (재무제표 수집용)
# - KIS_APP_KEY / KIS_APP_SECRET: 한국투자증권 API (실시간 시세용, 선택)
# - JWT_SECRET_KEY: 프로덕션 배포 시 반드시 변경
```

### 2. Docker로 인프라 실행

```bash
# 기본 V1 서비스 기동 (postgres, redis, qdrant, backend, frontend, worker)
make up

# 또는 개발 모드 (볼륨 마운트 + 핫 리로드)
make dev
```

> 참고: ChatGPT Plus/Pro 구독은 OpenAI API 사용량 과금과 별개입니다. 필요하면 API 키를 별도로 발급받아야 합니다.
>
> 선택 사항: post-V1 실험으로 로컬 OpenAI-compatible 엔드포인트를 붙이려면 `docker compose --profile legacy-local-llm up vllm -d`를 사용하세요.

### 3. 로컬 개발 (Docker 없이)

```bash
# 데이터베이스만 Docker로 실행
docker compose up postgres redis qdrant -d

# 백엔드
cd backend
uv sync                          # 의존성 설치
cp .env.example .env             # 환경 변수
uv run alembic upgrade head      # DB 마이그레이션
uv run uvicorn app.main:app --reload  # http://localhost:8000

# 프론트엔드 (새 터미널)
cd frontend
pnpm install                     # 의존성 설치
cp .env.local.example .env.local # 환경 변수
# NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
# NEXT_PUBLIC_WS_URL=ws://localhost:8000/api/v1/stocks/ws/prices
pnpm dev                         # http://localhost:3000
```

### 4. 초기 데이터 세팅

```bash
python scripts/seed_stocks.py           # KOSPI/KOSDAQ 종목 마스터 데이터
python scripts/init_qdrant.py           # Qdrant 컬렉션 생성
python scripts/run_initial_collection.py # 첫 데이터 수집 (재무제표, 시세, 뉴스)
```

## 프로젝트 구조

```
stockpilot/
├── frontend/                      # Next.js 16 (TypeScript)
│   ├── src/
│   │   ├── app/                   # App Router 페이지
│   │   │   ├── (auth)/            #   로그인, 회원가입
│   │   │   └── (main)/            #   대시보드, 종목상세, 리포트, 채팅, 워치리스트
│   │   ├── components/            # UI 컴포넌트 (30+)
│   │   │   ├── ui/                #   shadcn/ui 기본 컴포넌트
│   │   │   ├── layout/            #   사이드바, 탑바, 검색
│   │   │   ├── dashboard/         #   워치리스트 위젯, 시장 개요, 뉴스
│   │   │   ├── stock/             #   종목 헤더, 캔들스틱 차트, 재무 요약
│   │   │   ├── report/            #   리포트 카드, 콘텐츠, 진행률
│   │   │   ├── chat/              #   채팅 UI, 메시지, 출처 인용
│   │   │   └── watchlist/         #   관심종목 테이블, 알림 패널
│   │   ├── hooks/                 # React Query + WebSocket 커스텀 훅
│   │   ├── stores/                # Zustand 상태 관리 (auth, ui)
│   │   ├── lib/                   # API 클라이언트, WebSocket, 유틸리티
│   │   └── types/                 # TypeScript 타입 정의
│   └── package.json
│
├── backend/                       # FastAPI (Python 3.12)
│   ├── app/
│   │   ├── main.py                # FastAPI 앱 팩토리, 라우터 등록
│   │   ├── config.py              # pydantic-settings 설정
│   │   ├── dependencies.py        # DI (DB 세션, 인증, 설정)
│   │   ├── core/                  # 횡단 관심사
│   │   │   ├── database.py        #   async SQLAlchemy 엔진
│   │   │   ├── security.py        #   JWT + bcrypt
│   │   │   ├── redis.py           #   Redis 클라이언트
│   │   │   ├── exceptions.py      #   커스텀 예외
│   │   │   └── middleware.py      #   Rate limiting
│   │   ├── models/                # SQLAlchemy ORM (15 테이블)
│   │   ├── schemas/               # Pydantic 요청/응답 스키마
│   │   ├── routers/               # API 엔드포인트 (7 모듈, 46 라우트)
│   │   └── services/              # 비즈니스 로직 (6 서비스)
│   ├── agents/                    # AI Agent 오케스트레이션
│   │   ├── base.py                #   BaseAgent, AgentTask, AgentContext
│   │   ├── llm_router.py          #   OpenAI-first 라우팅 + post-V1 확장 지점
│   │   ├── orchestrator.py        #   병렬/순차 실행 엔진
│   │   ├── task_queue.py          #   Redis 태스크 큐
│   │   └── *_agent.py             #   6개 Agent 구현체
│   ├── pipelines/                 # 데이터 수집 파이프라인
│   │   ├── scheduler.py           #   APScheduler 크론 설정
│   │   ├── dart_collector.py      #   DART 재무제표
│   │   ├── price_collector.py     #   주가 (KIS WebSocket + pykrx)
│   │   ├── news_collector.py      #   네이버 뉴스 크롤링
│   │   ├── brokerage_collector.py #   증권사 리포트 + PDF → Qdrant
│   │   └── embedding_service.py   #   BGE-M3 임베딩
│   ├── worker.py                  # 백그라운드 워커 (리포트 생성 큐)
│   ├── alembic/                   # DB 마이그레이션
│   └── pyproject.toml             # uv 프로젝트 설정
│
├── docker/                        # Docker 설정
│   ├── nginx/nginx.conf           #   리버스 프록시
│   ├── postgres/init.sql          #   전체 DDL (15 테이블, 인덱스, 트리거)
│   ├── qdrant/config.yaml         #   벡터 DB 설정
│   └── vllm/Dockerfile            #   optional legacy OpenAI-compatible local server
│
├── scripts/                       # 유틸리티 스크립트
│   ├── seed_stocks.py             #   종목 마스터 데이터 시드
│   ├── init_qdrant.py             #   Qdrant 컬렉션 초기화
│   └── run_initial_collection.py  #   첫 데이터 수집 실행
│
├── docker-compose.yml             # 프로덕션 구성 (6 core services + optional profile)
├── docker-compose.dev.yml         # 개발 오버라이드
├── Makefile                       # 공용 명령어
└── .env.example                   # 환경 변수 템플릿
```

## API 엔드포인트

### 인증
| Method | Endpoint | 설명 |
|--------|----------|------|
| POST | `/api/v1/auth/register` | 회원가입 |
| POST | `/api/v1/auth/login` | 로그인 (JWT 발급) |
| POST | `/api/v1/auth/refresh` | 토큰 갱신 |
| GET | `/api/v1/auth/me` | 현재 사용자 정보 |

### 종목
| Method | Endpoint | 설명 |
|--------|----------|------|
| GET | `/api/v1/stocks` | 종목 검색/목록 |
| GET | `/api/v1/stocks/:symbol` | 종목 상세 + 최신 시세 |
| GET | `/api/v1/stocks/:symbol/prices` | 과거 시세 (일봉/주봉/월봉) |
| GET | `/api/v1/stocks/:symbol/financials` | 재무제표 |
| GET | `/api/v1/stocks/:symbol/news` | 관련 뉴스 |
| GET | `/api/v1/stocks/:symbol/reports` | 증권사 리포트 |
| WS | `/api/v1/stocks/ws/prices` | 실시간 시세 스트림 |

### 관심 종목
| Method | Endpoint | 설명 |
|--------|----------|------|
| GET/POST | `/api/v1/watchlists` | 워치리스트 CRUD |
| POST/DELETE | `/api/v1/watchlists/:id/stocks` | 종목 추가/제거 |
| GET/POST | `/api/v1/alerts` | 가격 알림 관리 |

### AI 리포트
| Method | Endpoint | 설명 |
|--------|----------|------|
| POST | `/api/v1/reports` | 리포트 생성 요청 |
| GET | `/api/v1/reports` | 리포트 목록 (필터/페이징) |
| GET | `/api/v1/reports/:id` | 리포트 상세 |
| GET | `/api/v1/reports/:id/status` | 생성 진행률 (SSE) |
| POST | `/api/v1/reports/compare` | 종목 비교 리포트 |
| GET | `/api/v1/reports/search` | 리포트 전문 검색 |

### AI 채팅
| Method | Endpoint | 설명 |
|--------|----------|------|
| POST | `/api/v1/chat/sessions` | 새 채팅 세션 |
| GET | `/api/v1/chat/sessions` | 세션 목록 |
| POST | `/api/v1/chat/sessions/:id/messages` | 메시지 전송 (SSE 응답) |

전체 API 문서: http://localhost:8000/docs (Swagger UI)

## DB 스키마

15개 테이블, PostgreSQL 16:

```
users ─1:N─ watchlists ─N:M─ stocks
users ─1:N─ reports ─N:M─ stocks (via report_stocks)
users ─1:N─ chat_sessions ─1:N─ chat_messages
stocks ─1:N─ stock_prices (파티셔닝)
stocks ─1:N─ financial_statements
stocks ─1:N─ news_articles
stocks ─1:N─ brokerage_reports
reports ─1:N─ agent_tasks
pipeline_runs (데이터 파이프라인 이력)
```

주요 특징:
- `stock_prices`: 분기별 파티셔닝으로 대량 시세 데이터 성능 최적화
- `pg_trgm`: 한글 종목명 유사 검색 (`삼성전` → 삼성전자)
- `JSONB`: 리포트 콘텐츠, Agent 결과 등 유연한 구조
- UUID PK + `updated_at` 자동 트리거

## 데이터 파이프라인

| 데이터 소스 | 수집 주기 | 저장소 |
|-------------|-----------|--------|
| DART 재무제표 | 분기 (1/4/7/10월) | PostgreSQL |
| 주가 일봉 (pykrx) | 매일 16:00 KST | PostgreSQL |
| 주가 실시간 (KIS WebSocket) | 장중 실시간 | Redis → WebSocket |
| 네이버 뉴스 | 장중 1시간, 장외 4시간 | PostgreSQL → OpenAI 감성/요약 분석 |
| 증권사 리포트 | 6시간마다 | PostgreSQL + Qdrant (BGE-M3) |

## 개발 명령어

```bash
make up              # Docker 전체 기동
make dev             # 개발 모드 (핫 리로드)
make down            # 서비스 중지
make logs            # 로그 보기
make migrate         # DB 마이그레이션 실행
make seed            # 종목 데이터 시드
make test-backend    # 백엔드 테스트
make test-frontend   # 프론트엔드 테스트
make lint            # 린트 검사
make clean           # 볼륨 포함 전체 삭제
```

## 환경 변수

| 변수 | 필수 | 설명 |
|------|------|------|
| `OPENAI_API_KEY` | O | OpenAI API 키 (`platform.openai.com`, ChatGPT 앱 구독과 별도) |
| `OPENAI_MODEL` | - | V1 기본 모델명 (기본값 제공) |
| `OPENAI_BASE_URL` | - | OpenAI API base URL (기본값 `https://api.openai.com/v1`) |
| `OPENAI_SIMPLE_MODEL` | - | 간단한 분류/요약용 보조 모델 (기본: gpt-5-mini) |
| `OPENAI_PROJECT` | - | OpenAI 프로젝트 식별자 (선택) |
| `OPENAI_ORGANIZATION` | - | OpenAI 조직 식별자 (선택) |
| `DART_API_KEY` | O | DART OpenAPI 키 |
| `KIS_APP_KEY` | - | 한국투자증권 API (실시간 시세) |
| `KIS_APP_SECRET` | - | 한국투자증권 API Secret |
| `JWT_SECRET_KEY` | O | JWT 서명 키 (프로덕션 시 변경 필수) |
| `DATABASE_URL` | - | PostgreSQL 접속 URL (기본값 제공) |
| `REDIS_URL` | - | Redis 접속 URL (기본값 제공) |
| `QDRANT_URL` | - | Qdrant 접속 URL (기본값 제공) |
| `NEXT_PUBLIC_API_URL` | - | 프론트엔드가 호출할 백엔드 API URL (기본값 `http://localhost:8000/api/v1`) |
| `NEXT_PUBLIC_WS_URL` | - | 프론트엔드 실시간 시세 WebSocket URL (기본값 `ws://localhost:8000/api/v1/stocks/ws/prices`) |

## 개발 로드맵

- [x] Phase 0: 프로젝트 스켈레톤 (Backend + Frontend + Docker + Agents)
- [ ] Phase 1: 데이터 수집 파이프라인 구현
- [ ] Phase 2: 인증 + 종목 대시보드
- [ ] Phase 3: 워치리스트 + 실시간 시세
- [ ] Phase 4: Agent 오케스트레이션 구현
- [ ] Phase 5: AI 리포트 생성/조회
- [ ] Phase 6: AI 채팅
- [ ] Phase 7: 폴리시 (i18n, 다크모드, 성능 최적화)
- [ ] Phase 8: 배포

## 라이선스

Private Project
