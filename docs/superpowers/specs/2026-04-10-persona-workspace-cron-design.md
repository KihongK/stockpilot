# StockPilot: Persona, Workspace & Cron System Design

## Overview

StockPilot에 OpenClaw 스타일의 멀티 페르소나 + 워크스페이스 + 동적 크론 시스템을 추가한다. oh-my-claudecode 팀 스킬의 Lead-Worker 패턴을 3단 계층(비서 → 매니저 → 에이전트)으로 확장하고, 사용자가 비서뿐 아니라 매니저/에이전트에 직접 접근할 수 있는 유연한 구조를 설계한다.

**대상 환경**: 싱글 유저 개인 서버, 웹 UI 전용 (Next.js)

**향후 비전**: 동물의 숲/스타듀밸리 스타일의 게임 UI 전환 예정. 에이전트가 시각적 캐릭터로 표현되고, 사용자가 이동하며 대화하는 형태. 현재는 채팅 기반 UI에 집중하되, 백엔드에서 에이전트 상태/선제 메시지/visual 메타데이터를 지원하여 향후 프론트 전환 시 백엔드 변경 최소화.

---

## 1. 계층 구조

### 3단 계층

```
┌─────────────────────────────────────────────┐
│  Secretary (비서) - 전역 싱글턴              │
│  - 모든 세션 활동 모니터링 (Activity Log)     │
│  - 크로스 워크스페이스 데이터 중계            │
│  - 세션 종합 정리 / 삭제 / 아카이빙          │
│  - 글로벌 크론 잡 관리                       │
└──────┬──────────────┬───────────────────────┘
       │              │
┌──────▼─────┐  ┌─────▼──────┐
│ WS 매니저   │  │ WS 매니저   │  ...
│ (리서치)    │  │ (트레이딩)  │
│ - 소속 에이전트 오케스트레이션 │
│ - 워크스페이스 내 태스크 분배  │
│ - 비서에게 크로스WS 요청 위임  │
└──┬────┬───┘  └──┬────┬────┘
   │    │         │    │
┌──▼┐ ┌▼──┐   ┌──▼┐ ┌▼──┐
│에이│ │에이│   │에이│ │에이│
│전트│ │전트│   │전트│ │전트│
└───┘ └───┘   └───┘ └───┘
```

### 사용자 접근 경로

사용자는 계층의 어느 레벨에든 직접 접근 가능:

```
사용자 ──→ 비서        (기본: 자동 라우팅)
사용자 ──→ 매니저      (직접: 특정 워크스페이스에 바로 요청)
사용자 ──→ 에이전트    (직접: 특정 페르소나에 바로 대화)
         │
         └──→ 모든 경우 ActivityLog에 기록 → 비서가 인지
```

---

## 2. 데이터 모델

### Persona (신규)

```python
Persona:
  id: UUID (PK)
  name: str                    # 고유 식별자 (slug)
  display_name: str            # 표시 이름
  avatar: str | None           # 아바타 이미지 경로
  system_prompt: text          # 페르소나 성격/전문분야 정의
  llm_provider: str            # "claude" | "vllm"
  llm_model: str               # "claude-opus-4-20250801", "EXAONE-3.5" 등
  persona_type: str            # "system_preset" | "user_custom"
  role: str                    # "secretary" | "manager" | "agent"
  workspace_id: UUID | None    # FK → Workspace (secretary는 null)
  config: JSONB                # temperature, max_tokens, visual 메타데이터 등
  is_active: bool
  created_at, updated_at: datetime
```

### Workspace (신규)

```python
Workspace:
  id: UUID (PK)
  name: str                    # 고유 식별자 (slug)
  description: str
  manager_persona_id: UUID | None  # FK → Persona (매니저 역할, 생성 후 연결)
  config: JSONB                # 워크스페이스별 설정
  is_active: bool
  created_at, updated_at: datetime
```

### 생성 순서 (Persona ↔ Workspace 순환 참조 해소)

1. 매니저 Persona 생성 (`workspace_id=null`)
2. Workspace 생성 (`manager_persona_id=매니저`)
3. 매니저 Persona 업데이트 (`workspace_id=생성된 WS`)
4. 에이전트 Persona 생성 (`workspace_id=WS`)

### ChatSession (기존 확장)

```python
ChatSession:
  # 기존 필드 유지
  id, user_id, title, stock_context, is_active, message_count, timestamps
  # 신규 추가
  persona_id: UUID             # FK → Persona (대화 상대 페르소나)
  workspace_id: UUID | None    # FK → Workspace (소속 워크스페이스)
```

### ActivityLog (신규)

```python
ActivityLog:
  id: UUID (PK)
  session_id: UUID | None      # FK → ChatSession
  persona_id: UUID | None      # FK → Persona
  workspace_id: UUID | None    # FK → Workspace
  action_type: str             # "message" | "task_created" | "task_completed" | "cron_fired" | "error"
  summary: str                 # 간략 요약
  metadata: JSONB              # 상세 데이터
  created_at: datetime
```

### AgentTask (기존 확장)

```python
AgentTask:
  # 기존 필드 유지
  id, report_id, chat_message_id, agent_type, status, llm_provider,
  input_params, output_data, tokens_used, cost_usd, duration_ms,
  retry_count, error_message, queued_at, started_at, completed_at
  # 신규 추가
  requester_persona_id: UUID | None   # FK → Persona (요청한 에이전트)
  target_persona_id: UUID | None      # FK → Persona (실행할 에이전트)
  workspace_id: UUID | None           # FK → Workspace
  delegated_via: str | None           # "direct" | "manager" | "secretary"
  parent_task_id: UUID | None         # FK → AgentTask (크로스WS 상위 태스크)
```

---

## 3. 크론 잡 시스템

기존 APScheduler의 하드코딩 6개 데이터 수집 잡은 그대로 유지. 그 위에 동적 크론 레이어를 추가한다.

### CronJob (신규)

```python
CronJob:
  id: UUID (PK)
  name: str
  description: str
  creator_type: str            # "secretary" | "manager" | "agent" | "user"
  creator_persona_id: UUID | None  # FK → Persona (user면 null)
  target_persona_id: UUID      # FK → Persona (실행 담당)
  workspace_id: UUID | None    # FK → Workspace (글로벌이면 null)
  cron_expression: str         # "0 9 * * 1-5" (평일 9시)
  task_template: JSONB         # 실행할 작업 정의
  is_active: bool
  last_run_at, next_run_at: datetime | None
  created_at, updated_at: datetime
```

task_template 구조:

```json
{
  "action": "analyze_stock",
  "params": {"symbols": ["005930"], "depth": "brief"},
  "output": "session"
}
```

output 타입: `"session"` (채팅 세션에 기록), `"report"` (리포트 생성), `"silent"` (로그만)

지원하는 action enum:

```python
class CronAction(str, Enum):
  ANALYZE_STOCK = "analyze_stock"         # 종목 분석
  SUMMARIZE_NEWS = "summarize_news"       # 뉴스 요약
  GENERATE_REPORT = "generate_report"     # 리포트 생성
  CLEANUP_SESSIONS = "cleanup_sessions"   # 세션 정리
  GENERATE_SUMMARY = "generate_summary"   # 활동 종합 정리
  MONITOR_ALERTS = "monitor_alerts"       # 관심종목 알림 체크
  CUSTOM_PROMPT = "custom_prompt"         # 사용자 정의 프롬프트 실행
```

`CUSTOM_PROMPT`의 경우 `params.prompt`에 자유 텍스트 프롬프트를 전달.

### CronJobRun (신규)

```python
CronJobRun:
  id: UUID (PK)
  cron_job_id: UUID            # FK → CronJob
  status: str                  # "queued" | "running" | "completed" | "failed"
  result_summary: str | None
  output_session_id: UUID | None   # FK → ChatSession
  output_report_id: UUID | None    # FK → Report
  duration_ms: int | None
  error_message: str | None
  started_at, completed_at: datetime | None
```

### 크론 잡 유형별 예시

| 유형 | 예시 | creator | target |
|------|------|---------|--------|
| 페르소나 자율 | 매일 장 전 관심종목 브리핑 | secretary | 리서치 매니저 |
| 사용자 정의 | "매일 9시 삼성전자 뉴스 요약" | user | 뉴스 에이전트 |
| 비서 관리 | 매주 일요일 세션 정리 및 종합 | secretary | secretary |
| 에이전트 간 | 재무제표 업데이트 후 분석 트리거 | 재무 에이전트 | 분석 에이전트 |

### 동작 흐름

1. **등록**: 사용자/비서/매니저/에이전트 → `POST /api/v1/cron-jobs` → DB 저장 → APScheduler에 동적 추가
2. **실행**: APScheduler trigger → CronJobRun 생성 (queued) → target 페르소나에게 task_template 전달 → 에이전트 실행 → output 타입에 따라 저장 → ActivityLog 기록
3. **서버 재시작**: `cron_service.sync_scheduler()`가 DB의 active 크론을 APScheduler에 재등록

### 비서의 크론 관리

- 실패한 크론 잡 감지 → 사용자에게 알림
- 중복/충돌 크론 감지 → 정리 제안
- 주기적 크론 실행 요약 생성 (비서 자체 크론)

---

## 4. 비서(Secretary) 오케스트레이션

### 핵심 역할

1. **라우팅** - 사용자 요청 분석 → 적절한 매니저/에이전트로 전달
2. **중계** - 크로스 워크스페이스 데이터 요청 처리
3. **모니터링** - ActivityLog 기반 전체 활동 파악
4. **관리** - 세션 삭제, 아카이빙, 종합 정리
5. **크론 관리** - 글로벌 크론 잡 감독, 실패 알림

### 요청 처리 흐름

```
사용자 메시지 수신
      │
      ▼
  [대상 판별]
      │
      ├── 비서에게 직접 → 비서가 처리
      │     예: "전체 종합 정리해줘", "크론 등록해줘"
      │
      ├── 매니저에게 직접 → 매니저가 처리 → ActivityLog 기록
      │     예: "리서치 매니저: 삼성전자 분석해줘"
      │
      ├── 에이전트에게 직접 → 에이전트가 처리 → ActivityLog 기록
      │     예: "뉴스 에이전트: 오늘 반도체 뉴스 요약"
      │
      └── 대상 불명확 → 비서가 분석 후 라우팅
            예: "삼성전자 어떻게 생각해?" → 리서치 매니저에게 위임
```

### 크로스 워크스페이스 위임

```
[리서치 WS] 분석 에이전트: "삼성전자 최신 뉴스 필요"
      │
      ▼
  매니저가 판단: 뉴스 에이전트가 다른 WS 소속
      │
      ▼
  비서에게 크로스WS 요청
      │
      ▼
  비서 → [뉴스모니터링 WS] 뉴스 에이전트에게 태스크 위임
      │
      ▼
  결과 반환: 비서 → 리서치 매니저 → 분석 에이전트
```

### 종합 정리

```
사용자: "이번 주 활동 정리해줘"
      │
      ▼
  비서가 ActivityLog 조회 (이번 주)
      ├── 워크스페이스별 활동 요약
      ├── 완료된 태스크 목록
      ├── 크론 잡 실행 결과 요약
      ├── 주요 인사이트 종합
      └── 다음 주 예정 크론 잡 미리보기
```

---

## 5. 프론트엔드 UI 구조

채팅 기반 UI에 집중하되, 향후 게임 UI 전환 가능한 구조.

### 페이지 구조

```
/(main)
  ├── /dashboard              # 기존 유지 (시장 개요, 관심종목)
  ├── /secretary              # 비서 전용 채팅 (신규)
  │     - 전체 활동 요약 뷰
  │     - 크론 잡 관리 패널
  │     - 세션 관리 (삭제/아카이빙)
  │
  ├── /workspaces             # 워크스페이스 목록 (신규)
  │     └── /[workspaceId]    # 워크스페이스 상세
  │           - 소속 에이전트 목록 + 실시간 상태 표시
  │           - 매니저와 채팅
  │           - 워크스페이스 크론 잡 목록
  │
  ├── /personas               # 페르소나 관리 (신규)
  │     - 프리셋/커스텀 페르소나 목록
  │     - 페르소나 생성/편집 (프롬프트, 모델, 아바타)
  │
  ├── /chat                   # 기존 채팅 리팩토링
  │     └── /[sessionId]      # 특정 페르소나와의 대화
  │           - 페르소나 아바타 + 이름 표시
  │           - 에이전트 상태 인디케이터 (idle/working/waiting)
  │
  ├── /cron-jobs              # 크론 잡 대시보드 (신규)
  │     - 전체 크론 목록, 실행 이력, 즉시 실행
  │     - 크론 등록 폼
  │
  ├── /stocks/[symbol]        # 기존 유지
  ├── /watchlist              # 기존 유지
  └── /reports                # 기존 유지
```

### 사이드바 레이아웃

```
┌──────────────┐
│ 비서          │  ← 항상 상단 고정
├──────────────┤
│ 📂 리서치 WS │  ← 워크스페이스 접이식
│   ├ 매니저   │     에이전트 옆에 상태 dot
│   ├ 재무분석 │     🟢 idle  🟡 working
│   └ 뉴스     │     🔴 error
├──────────────┤
│ 📂 트레이딩  │
│   ├ 매니저   │
│   └ 전략     │
├──────────────┤
│ 크론 잡      │  ← 크론 대시보드 바로가기
└──────────────┘
```

### 에이전트 → 사용자 선제 메시지

알림 배너로 표시, 클릭 시 해당 세션으로 이동.

### 실시간 WebSocket 이벤트

```
WebSocket /api/v1/ws/agents

agent_status_change:
  { persona_id, status: "working", task_summary: "삼성전자 뉴스 수집 중" }

agent_notification:
  { persona_id, type: "proactive", message: "반도체 급등 감지", session_id }

cron_job_event:
  { cron_job_id, status, summary }

activity_update:
  { action_type, persona_id, summary }
```

---

## 6. API 엔드포인트

### 페르소나 관리

```
GET    /api/v1/personas                       # 목록 (필터: role, workspace_id, type)
POST   /api/v1/personas                       # 생성 (커스텀)
GET    /api/v1/personas/{id}                  # 상세
PATCH  /api/v1/personas/{id}                  # 수정
DELETE /api/v1/personas/{id}                  # 삭제 (커스텀만)
GET    /api/v1/personas/{id}/status           # 실시간 상태
PATCH  /api/v1/personas/{id}/model            # LLM 모델 핫스왑
```

### 워크스페이스 관리

```
GET    /api/v1/workspaces                     # 목록
POST   /api/v1/workspaces                     # 생성
GET    /api/v1/workspaces/{id}                # 상세 (소속 페르소나 포함)
PATCH  /api/v1/workspaces/{id}                # 수정
DELETE /api/v1/workspaces/{id}                # 삭제
POST   /api/v1/workspaces/{id}/personas       # 페르소나 배치
DELETE /api/v1/workspaces/{id}/personas/{pid}  # 페르소나 제거
```

### 비서

비서 채팅은 `/chat/sessions` + `persona_id=secretary_persona_id`로 통합. 비서 전용 관리 API만 별도:

```
GET    /api/v1/secretary/summary              # 활동 종합 정리
POST   /api/v1/secretary/cleanup              # 세션 정리 요청
GET    /api/v1/secretary/activity              # ActivityLog 조회
```

### 크론 잡

```
GET    /api/v1/cron-jobs                      # 목록 (필터: workspace, persona)
POST   /api/v1/cron-jobs                      # 등록
PATCH  /api/v1/cron-jobs/{id}                 # 수정
DELETE /api/v1/cron-jobs/{id}                 # 삭제
POST   /api/v1/cron-jobs/{id}/trigger         # 즉시 실행
GET    /api/v1/cron-jobs/{id}/history         # 실행 이력
```

### 기존 확장

```
POST   /api/v1/chat/sessions                  # + persona_id, workspace_id 파라미터
POST   /api/v1/chat/sessions/{id}/messages    # 기존 유지 (에이전트 연동)
POST   /api/v1/tasks/delegate                 # 크로스WS 태스크 요청
GET    /api/v1/tasks/{id}                     # 태스크 상태 조회
```

---

## 7. 백엔드 서비스 및 에이전트 구조

### 신규 서비스

```
services/
  ├── persona_service.py        # 페르소나 CRUD, 모델 핫스왑, 상태 관리
  ├── workspace_service.py      # 워크스페이스 CRUD, 페르소나 배치
  ├── secretary_service.py      # 비서 오케스트레이션
  │     - route_request()       사용자 요청 → 대상 판별
  │     - delegate_cross_ws()   크로스WS 위임
  │     - generate_summary()    활동 종합 정리
  │     - cleanup_sessions()    세션 정리/아카이빙
  ├── cron_service.py           # 동적 크론 등록/관리/실행
  │     - register_job()        DB + APScheduler 동적 추가
  │     - execute_job()         타겟 페르소나에게 태스크 전달
  │     - sync_scheduler()      재시작 시 DB→APScheduler 동기화
  ├── activity_service.py       # ActivityLog 기록/조회
  └── delegation_service.py     # 에이전트 간 태스크 위임
```

### 에이전트 구조 확장

```
agents/
  ├── base.py                   # BaseAgent에 persona_id, status 추가
  ├── orchestrator.py           # 기존 유지 (리포트 파이프라인)
  ├── secretary_orchestrator.py # 비서 전용 오케스트레이터 (신규)
  ├── manager_orchestrator.py   # 매니저 오케스트레이터 (신규)
  ├── persona_registry.py       # 페르소나 ↔ 에이전트 매핑 (신규)
  │     - DB Persona → 런타임 에이전트 인스턴스
  │     - LLM 모델 핫스왑
  │     - 에이전트 상태 관리 (idle/working/waiting)
  ├── llm_router.py             # 확장: 페르소나별 모델 설정 우선
  ├── task_queue.py             # 기존 유지
  └── (기존 6개 에이전트 유지, persona_id 연결)
```

### LLM 라우팅 우선순위

1. 페르소나에 지정된 `llm_provider` + `llm_model` (최우선)
2. 지정 없으면 기존 복잡도 기반 라우팅 (complex → Claude, simple → vLLM)
3. 런타임에 `PATCH /personas/{id}/model`로 핫스왑 가능

---

## 8. 향후 게임 UI 대비

현재 백엔드에서 미리 지원하는 것들:

1. **에이전트 상태 API**: `GET /personas/{id}/status` → idle / working / waiting + task_summary
2. **선제 메시지**: WebSocket `agent_notification` 이벤트 → 에이전트가 먼저 사용자에게 말 걸기
3. **Persona.config JSONB**: visual 메타데이터 확장 필드
   - 향후: `{ "position": {"x": 100, "y": 200}, "emotion": "happy", "sprite": "analyst_idle.png" }`
4. **ActivityLog**: 에이전트가 무엇을 하고 있는지 시각적으로 표현할 데이터 소스

프론트엔드만 게임 UI로 교체하면 백엔드 변경 없이 전환 가능한 구조.

---

## 9. 기존 코드 변경 범위

### 변경 필요

| 파일 | 변경 내용 |
|------|----------|
| `models/chat.py` | ChatSession에 persona_id, workspace_id FK 추가 |
| `schemas/chat.py` | ChatSessionCreate에 persona_id, workspace_id 추가 |
| `routers/chat.py` | 세션 생성 시 페르소나 연결 |
| `services/chat_service.py` | stream_response()에서 에이전트 오케스트레이터 호출 |
| `agents/base.py` | BaseAgent에 persona_id, status 필드 추가 |
| `agents/llm_router.py` | 페르소나별 모델 설정 우선 로직 |
| `agents/orchestrator.py` | AgentContext에 persona 정보 추가 |
| `pipelines/scheduler.py` | 동적 크론 잡 로딩 로직 추가 |
| `app/main.py` | 신규 라우터 등록, WebSocket 엔드포인트 추가 |
| `app/dependencies.py` | 신규 서비스 DI 등록 |

### 신규 생성

| 파일 | 내용 |
|------|------|
| `models/persona.py` | Persona 모델 |
| `models/workspace.py` | Workspace 모델 |
| `models/activity_log.py` | ActivityLog 모델 |
| `models/cron_job.py` | CronJob, CronJobRun 모델 |
| `schemas/persona.py` | 페르소나 요청/응답 스키마 |
| `schemas/workspace.py` | 워크스페이스 스키마 |
| `schemas/cron_job.py` | 크론 잡 스키마 |
| `routers/personas.py` | 페르소나 API |
| `routers/workspaces.py` | 워크스페이스 API |
| `routers/secretary.py` | 비서 API |
| `routers/cron_jobs.py` | 크론 잡 API |
| `services/persona_service.py` | 페르소나 서비스 |
| `services/workspace_service.py` | 워크스페이스 서비스 |
| `services/secretary_service.py` | 비서 서비스 |
| `services/cron_service.py` | 크론 서비스 |
| `services/activity_service.py` | 활동 로그 서비스 |
| `services/delegation_service.py` | 태스크 위임 서비스 |
| `agents/secretary_orchestrator.py` | 비서 오케스트레이터 |
| `agents/manager_orchestrator.py` | 매니저 오케스트레이터 |
| `agents/persona_registry.py` | 페르소나 레지스트리 |

### 유지 (변경 없음)

- `models/stock.py`, `stock_price.py`, `financial_statement.py`, `news_article.py`, `brokerage_report.py`
- `routers/stocks.py`, `watchlists.py`, `reports.py`
- `services/stock_service.py`, `report_service.py`, `watchlist_service.py`, `alert_service.py`
- `pipelines/` 내 개별 collector들
- `agents/` 내 6개 도메인 에이전트 (persona_id 연결만 추가)

### 프론트엔드 신규/변경

| 경로 | 내용 |
|------|------|
| `src/app/(main)/secretary/page.tsx` | 비서 채팅 페이지 |
| `src/app/(main)/workspaces/page.tsx` | 워크스페이스 목록 |
| `src/app/(main)/workspaces/[id]/page.tsx` | 워크스페이스 상세 |
| `src/app/(main)/personas/page.tsx` | 페르소나 관리 |
| `src/app/(main)/cron-jobs/page.tsx` | 크론 잡 대시보드 |
| `src/components/layout/sidebar.tsx` | 사이드바에 WS/에이전트 트리 추가 |
| `src/components/chat/` | 페르소나 아바타, 상태 표시 추가 |
| `src/hooks/use-agent-status.ts` | WebSocket 에이전트 상태 훅 |
| `src/hooks/use-personas.ts` | 페르소나 CRUD 훅 |
| `src/hooks/use-workspaces.ts` | 워크스페이스 훅 |
| `src/hooks/use-cron-jobs.ts` | 크론 잡 훅 |
| `src/stores/workspace-store.ts` | Zustand 워크스페이스 상태 |
| `src/types/api.ts` | Persona, Workspace, CronJob 타입 추가 |
| `src/lib/websocket.ts` | 에이전트 WebSocket 연결 추가 |

---

## 10. DB 마이그레이션 (PostgreSQL DDL 변경)

### 신규 테이블

- `personas` - 페르소나 정의
- `workspaces` - 워크스페이스
- `activity_logs` - 활동 로그
- `cron_jobs` - 동적 크론 잡
- `cron_job_runs` - 크론 실행 이력

### 기존 테이블 변경

- `chat_sessions` - ADD `persona_id UUID REFERENCES personas(id)`, ADD `workspace_id UUID REFERENCES workspaces(id)`
- `agent_tasks` - ADD `requester_persona_id`, `target_persona_id`, `workspace_id`, `delegated_via`, `parent_task_id`

### 인덱스

- `personas`: (workspace_id), (role), (persona_type)
- `activity_logs`: (created_at), (persona_id, created_at), (workspace_id, created_at)
- `cron_jobs`: (target_persona_id), (workspace_id), (is_active)
- `cron_job_runs`: (cron_job_id, started_at), (status)

---

## 11. 구현 단계 분해

이 스펙은 단일 플랜으로 다루기엔 범위가 크므로 5단계로 분해한다.

| Phase | 범위 | 의존성 |
|-------|------|--------|
| **1. DB 모델 + CRUD** | Persona, Workspace, ActivityLog, CronJob/CronJobRun 모델 + Alembic 마이그레이션 + 페르소나/워크스페이스 CRUD API + 스키마 | 없음 |
| **2. 오케스트레이션** | SecretaryOrchestrator, ManagerOrchestrator, PersonaRegistry, DelegationService + 비서 라우팅/중계/종합 정리 + ActivityLog 기록 | Phase 1 |
| **3. 크론 잡** | CronService (동적 등록/실행/동기화) + 크론 API + 비서 크론 관리 | Phase 1, 2 |
| **4. 프론트엔드** | 비서/워크스페이스/페르소나/크론 잡 페이지 + 사이드바 리팩토링 + 채팅 페르소나 연동 | Phase 1, 2, 3 |
| **5. 실시간** | WebSocket 에이전트 상태/알림 + 선제 메시지 + 프론트 실시간 훅 | Phase 2, 4 |

각 Phase는 독립적으로 플래닝 → 구현 → 검증 사이클을 거친다.
