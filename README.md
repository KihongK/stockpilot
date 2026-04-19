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
LLM:        OpenAI / Codex-first (V1 default) · Claude / local OpenAI-compatible providers (optional)
Vector DB:  Qdrant (BGE-M3 임베딩, 증권사 리포트 RAG)
DB:         PostgreSQL 16 (파티셔닝, pg_trgm 한글 검색)
Cache:      Redis 7 (실시간 가격 pub/sub, 태스크 큐, 세션)
Deploy:     Docker Compose (7 서비스)
```

## 시스템 아키텍처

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
│  │  Report · (Community)                      │     │
│  │  LLM Router: OpenAI-first Provider Registry│     │
│  └────────────────────────────────────────────┘     │
└──┬──────────┬──────────┬──────────┬─────────────────┘
   │          │          │          │
┌──▼──┐  ┌───▼──┐  ┌───▼───┐  ┌──────────────┐
│PgSQL│  │Redis │  │Qdrant │  │OpenAI / Codex│
│:5432│  │:6379 │  │:6333  │  │+ codex-sidecar│
└─────┘  └──────┘  └───────┘  └──────────────┘
```

## Agent 구성

6개의 AI Agent가 협업하여 종목 분석을 수행합니다:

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

| Agent | LLM | 역할 |
|-------|-----|------|
| Financial | OpenAI (V1 default) | DART 재무제표 분석, 비율/추세 도출 |
| News | OpenAI (V1 default) | 뉴스 감성 분석/요약 |
| Research | OpenAI (V1 default) | 증권사 리포트 RAG 검색 + 합성 |
| Community | Optional provider | 종목토론방 여론 분석 (선택) |
| Analyst | OpenAI (V1 default) | 위 결과 종합, 리스크 평가, 투자 인사이트 |
| Report | OpenAI (V1 default) | 구조화된 JSON + Markdown 보고서 생성 |

## 빠른 시작

### 사전 요구사항

- Docker & Docker Compose
- Node.js 20+ & pnpm
- Python 3.12+ & uv
- (선택) NVIDIA GPU + CUDA (로컬 OpenAI-compatible provider 실험용)

### 1. 환경 변수 설정

프로젝트 루트에서 `.env` 하나로 백엔드/프론트엔드 환경 변수를 통합 관리합니다.

```bash
cp .env.example .env
# .env 파일을 열어 API 키들을 입력하세요:
# - LLM_OPENAI_API_KEY: OpenAI API 키 (V1 기본 경로)
# - LLM_OPENAI_MODEL: 기본 모델명 (예: gpt-5)
# - DART_API_KEY: DART OpenAPI 키 (재무제표 수집용)
# - KIS_APP_KEY / KIS_APP_SECRET: 한국투자증권 API (실시간 시세용, 선택)
# - JWT_SECRET_KEY: 프로덕션 배포 시 반드시 변경
```

#### 필수 키 생성 (최초 1회)

`SIDECAR_TOKEN` — Codex sidecar 인증 토큰:
```bash
openssl rand -hex 32
```

`ENCRYPTION_KEY` — 프로바이더 자격증명 Fernet 암호화 키:
```bash
cd backend && uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

> **주의**: `ENCRYPTION_KEY`는 분실 시 저장된 모든 프로바이더 자격증명을 복호화할 수 없습니다. 프로덕션 배포 전에 반드시 교체하고 안전하게 보관하세요.

#### 최초 실행 후 DB 마이그레이션

인프라가 올라온 후 반드시 실행:
```bash
make migrate       # Alembic upgrade head — 모든 테이블 생성
```

> **참고 (선택)**: `make seed-skills` — 시스템 스킬 마크다운 파일을 DB에 동기화합니다. 백엔드 startup 시 자동으로 실행되므로 CI 부트스트래핑용으로만 필요합니다. (OPTIONAL)

### 2. Docker로 인프라 실행

```bash
# 전체 서비스 기동 (postgres, redis, qdrant, backend, frontend, worker)
make up

# 또는 개발 모드 (볼륨 마운트 + 핫 리로드)
make dev
```

### 3. 로컬 개발 (Docker 없이)

#### 최초 실행

```bash
# 인프라 (PostgreSQL, Redis, Qdrant)
docker compose up postgres redis qdrant -d

# 백엔드
cd backend
python -m venv .venv             # 가상환경 생성
source .venv/bin/activate        # 가상환경 활성화
uv sync                          # 의존성 설치
alembic upgrade head             # DB 마이그레이션
uvicorn app.main:app --reload    # http://localhost:8000

# 프론트엔드 (새 터미널)
cd frontend
pnpm install                     # 의존성 설치
pnpm dev                         # http://localhost:3000
```

#### 이후 실행

```bash
# 인프라
docker compose up postgres redis qdrant -d

# 백엔드
cd backend
source .venv/bin/activate        # 가상환경 활성화
uvicorn app.main:app --reload    # http://localhost:8000

# 프론트엔드 (새 터미널)
cd frontend
pnpm dev                         # http://localhost:3000
```

> **참고**: 의존성이 변경된 경우 백엔드는 `uv sync`, 프론트엔드는 `pnpm install`을 다시 실행하세요.
> DB 스키마가 변경된 경우 `alembic upgrade head`를 실행하세요.

### 4. 초기 데이터 세팅 (최초 1회)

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
│   │   ├── llm_router.py          #   OpenAI-first provider registry 라우팅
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
│   └── vllm/Dockerfile            #   optional OpenAI-compatible local model server
│
├── scripts/                       # 유틸리티 스크립트
│   ├── seed_stocks.py             #   종목 마스터 데이터 시드
│   ├── init_qdrant.py             #   Qdrant 컬렉션 초기화
│   └── run_initial_collection.py  #   첫 데이터 수집 실행
│
├── docker-compose.yml             # 프로덕션 구성 (7 서비스)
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
| 네이버 뉴스 | 장중 1시간, 장외 4시간 | PostgreSQL → OpenAI-first 감성/요약 분석 |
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
| `LLM_OPENAI_API_KEY` | O | V1 기본 OpenAI API 키 |
| `LLM_OPENAI_MODEL` | O | V1 기본 모델명 |
| `DART_API_KEY` | O | DART OpenAPI 키 |
| `KIS_APP_KEY` | - | 한국투자증권 API (실시간 시세) |
| `KIS_APP_SECRET` | - | 한국투자증권 API Secret |
| `JWT_SECRET_KEY` | O | JWT 서명 키 (프로덕션 시 변경 필수) |
| `DATABASE_URL` | - | PostgreSQL 접속 URL (기본값 제공) |
| `REDIS_URL` | - | Redis 접속 URL (기본값 제공) |
| `QDRANT_URL` | - | Qdrant 접속 URL (기본값 제공) |
| `LLM_OPENAI_BASE_URL` | - | OpenAI-compatible endpoint override |
| `LLM_CLAUDE_API_KEY` | - | 선택적 Claude provider 자격증명 |
| `LLM_VLLM_BASE_URL` | - | 선택적 로컬 OpenAI-compatible provider URL |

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
