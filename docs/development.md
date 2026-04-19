# StockPilot 개발 가이드

## 목차

1. [개발 환경 세팅](#1-개발-환경-세팅)
2. [백엔드 개발](#2-백엔드-개발)
3. [프론트엔드 개발](#3-프론트엔드-개발)
4. [Agent 개발](#4-agent-개발)
5. [데이터 파이프라인 개발](#5-데이터-파이프라인-개발)
6. [API 규칙](#6-api-규칙)
7. [코드 컨벤션](#7-코드-컨벤션)
8. [Pull Request 규칙](#8-pull-request-규칙)

---

## 1. 개발 환경 세팅

### 필수 도구

| 도구 | 버전 | 설치 |
|------|------|------|
| Docker & Compose | 최신 | [docker.com](https://docs.docker.com/get-docker/) |
| Python | 3.12+ | `pyenv install 3.12` |
| uv | 최신 | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Node.js | 20+ | `nvm install 20` |
| pnpm | 9+ | `npm install -g pnpm` |

### 인프라 서비스 실행

```bash
# PostgreSQL, Redis, Qdrant만 Docker로 실행 (개발 시 추천)
docker compose up postgres redis qdrant -d

# 상태 확인
docker compose ps
docker compose logs postgres  # DB 초기화 확인

# 선택: post-V1 실험용 로컬 OpenAI-compatible 엔드포인트
# docker compose --profile legacy-local-llm up vllm -d
```

### 백엔드 로컬 실행

```bash
cd backend

# 가상환경 + 의존성 설치
uv sync

# 환경 변수
cp .env.example .env
# .env에서 OPENAI_API_KEY / OPENAI_MODEL 등 설정
# ChatGPT 앱 구독과 OpenAI API 과금은 별개입니다.

# DB 마이그레이션
uv run alembic upgrade head

# 개발 서버
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# API 문서 확인: http://localhost:8000/docs
```

### 프론트엔드 로컬 실행

```bash
cd frontend

# 의존성 설치
pnpm install

# 환경 변수
cp .env.local.example .env.local
# 필요하면 아래 값을 로컬 환경에 맞게 조정하세요.
# NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
# NEXT_PUBLIC_WS_URL=ws://localhost:8000/api/v1/stocks/ws/prices

# 개발 서버
pnpm dev

# 브라우저: http://localhost:3000
```

---

## 2. 백엔드 개발

### 새 API 엔드포인트 추가하기

1. **스키마 정의** (`app/schemas/`):

```python
# app/schemas/example.py
from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime

class ExampleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None

class ExampleResponse(BaseModel):
    id: UUID
    name: str
    description: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
```

2. **모델 추가** (`app/models/`):

```python
# app/models/example.py
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, TimestampMixin, UUIDMixin

class Example(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "examples"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
```

3. **서비스 로직** (`app/services/`):

```python
# app/services/example_service.py
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.example import Example
from app.schemas.example import ExampleCreate

class ExampleService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: ExampleCreate) -> Example:
        example = Example(**data.model_dump())
        self.db.add(example)
        await self.db.commit()
        await self.db.refresh(example)
        return example

    async def get_by_id(self, id: UUID) -> Example | None:
        result = await self.db.execute(select(Example).where(Example.id == id))
        return result.scalar_one_or_none()
```

4. **라우터 등록** (`app/routers/`):

```python
# app/routers/examples.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user
from app.schemas.example import ExampleCreate, ExampleResponse
from app.services.example_service import ExampleService

router = APIRouter(prefix="/examples", tags=["examples"])

@router.post("", response_model=ExampleResponse, status_code=201)
async def create_example(
    data: ExampleCreate,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    service = ExampleService(db)
    return await service.create(data)
```

5. **main.py에 라우터 추가**:

```python
from app.routers import examples
app.include_router(examples.router, prefix=api_prefix)
```

6. **마이그레이션 생성**:

```bash
cd backend
uv run alembic revision --autogenerate -m "add examples table"
uv run alembic upgrade head
```

### DB 마이그레이션 규칙

```bash
# 마이그레이션 생성 (모델 변경 후)
uv run alembic revision --autogenerate -m "설명"

# 마이그레이션 적용
uv run alembic upgrade head

# 마이그레이션 롤백 (1단계)
uv run alembic downgrade -1

# 현재 상태 확인
uv run alembic current

# 히스토리 보기
uv run alembic history
```

주의: `--autogenerate`는 모든 변경을 감지하지 못합니다.
파티셔닝, 부분 인덱스, 트리거 등은 수동으로 마이그레이션 파일을 편집하세요.

---

## 3. 프론트엔드 개발

### 새 페이지 추가하기

```
src/app/(main)/new-page/page.tsx
```

```tsx
// src/app/(main)/new-page/page.tsx
import { NewPageContent } from '@/components/new-page/content';

export default function NewPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">새 페이지</h1>
      <NewPageContent />
    </div>
  );
}
```

### 새 API 훅 추가하기

```typescript
// src/hooks/use-example.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import type { ExampleResponse } from '@/types/api';

// 목록 조회
export function useExamples() {
  return useQuery({
    queryKey: ['examples'],
    queryFn: () => apiClient.get<ExampleResponse[]>('/examples'),
  });
}

// 생성
export function useCreateExample() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: { name: string; description?: string }) =>
      apiClient.post<ExampleResponse>('/examples', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['examples'] });
    },
  });
}
```

### shadcn/ui 컴포넌트 추가

```bash
cd frontend
pnpx shadcn@latest add [component-name]

# 예시
pnpx shadcn@latest add alert-dialog
pnpx shadcn@latest add popover
```

추가된 컴포넌트는 `src/components/ui/`에 생성됩니다.

### 상태 관리 가이드

| 데이터 종류 | 도구 | 예시 |
|-------------|------|------|
| API 데이터 | TanStack Query | 종목 목록, 리포트, 채팅 메시지 |
| UI 상태 | Zustand | 사이드바 접기, 테마, 활성 탭 |
| 실시간 데이터 | WebSocket + Query 캐시 | 주가 업데이트 |
| 폼 데이터 | React Hook Form + Zod | 로그인, 리포트 생성 |
| URL 파라미터 | Next.js searchParams | 필터, 페이지네이션 |

**규칙**: 서버에서 오는 데이터는 반드시 TanStack Query로 관리하세요.
Zustand에 API 데이터를 넣지 마세요.

---

## 4. Agent 개발

### 새 Agent 구현하기

```python
# backend/agents/my_agent.py
from agents.base import BaseAgent, AgentType, AgentTask, AgentContext, AgentError

class MyAgent(BaseAgent):
    """새로운 분석 Agent."""

    agent_type = AgentType.MY_TYPE  # AgentType enum에 먼저 추가

    def get_llm_complexity(self) -> str:
        """OpenAI-first router에 전달할 복잡도 힌트."""
        return "complex"

    def get_required_context(self) -> list[AgentType]:
        """이 Agent가 실행되기 전에 완료되어야 할 Agent 목록"""
        return []  # 독립 실행이면 빈 리스트

    async def execute(self, task: AgentTask, context: AgentContext) -> dict:
        # 1. 데이터 수집 (DB 조회 또는 외부 API)
        stock_symbols = context.stock_symbols
        data = await self._fetch_data(stock_symbols)

        # 2. LLM 호출
        response = await self.llm_router.completion(
            messages=[{"role": "user", "content": f"분석해주세요: {data}"}],
            complexity=self.get_llm_complexity(),
            system_prompt="당신은 한국 주식 전문 애널리스트입니다.",
            max_tokens=2048,
        )

        # 3. 결과 반환
        return {
            "analysis": response.content,
            "sources": ["출처 정보"],
            "metadata": {"tokens": response.tokens_used},
        }

    async def _fetch_data(self, symbols: list[str]) -> dict:
        # DB 또는 외부 API에서 데이터 가져오기
        ...
```

### Agent 등록

`orchestrator.py`에서 Agent를 등록하고 실행 계획에 추가:

```python
# Orchestrator 생성 시
agents = {
    AgentType.FINANCIAL: FinancialAgent(llm_router),
    AgentType.NEWS: NewsAgent(llm_router),
    AgentType.MY_TYPE: MyAgent(llm_router),  # 새 Agent 추가
    ...
}
orchestrator = Orchestrator(agents, llm_router)
```

### LLM 호출 팁

V1에서는 `simple`/`complex` 모두 OpenAI 계열 호출로 수렴합니다. `OPENAI_BASE_URL`은 post-V1에 self-hosted OpenAI-compatible 엔드포인트를 붙일 때만 바꾸는 것을 권장합니다.

```python
# 간단한 분류/추출 → OpenAI 경량 호출 프로필
response = await self.llm_router.completion(
    messages=[...],
    complexity="simple",
    max_tokens=100,
)

# 복잡한 분석/합성/생성 → OpenAI 주력 호출 프로필
response = await self.llm_router.completion(
    messages=[...],
    complexity="complex",
    system_prompt="역할 설명...",
    max_tokens=4096,
    temperature=0.3,  # 분석은 낮은 temperature
)
```

---

## 5. 데이터 파이프라인 개발

### 새 Collector 구현하기

```python
# backend/pipelines/my_collector.py
import httpx
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession

class MyCollector:
    """새 데이터 수집기."""

    def __init__(self, db: AsyncSession, config: dict):
        self.db = db
        self.http = httpx.AsyncClient(timeout=30.0)

    async def collect(self):
        """메인 수집 로직."""
        try:
            data = await self._fetch_external_data()
            await self._store_data(data)
        except Exception as e:
            await self._log_pipeline_error("my_collector", str(e))
            raise

    async def _fetch_external_data(self):
        """외부 API/크롤링."""
        resp = await self.http.get("https://api.example.com/data")
        resp.raise_for_status()
        return resp.json()

    async def _store_data(self, data):
        """DB에 저장 (upsert)."""
        ...
```

### 스케줄러에 등록

```python
# backend/pipelines/scheduler.py
from apscheduler.triggers.cron import CronTrigger

scheduler.add_job(
    my_collector.collect,
    CronTrigger(hour="*/4", minute=0, timezone="Asia/Seoul"),
    id="my_collector",
)
```

---

## 6. API 규칙

### URL 패턴

```
GET    /api/v1/{resource}              # 목록 조회 (페이지네이션)
POST   /api/v1/{resource}              # 생성
GET    /api/v1/{resource}/{id}         # 단건 조회
PUT    /api/v1/{resource}/{id}         # 수정
DELETE /api/v1/{resource}/{id}         # 삭제
GET    /api/v1/{resource}/{id}/{sub}   # 하위 리소스
```

### 응답 형식

```json
// 단건
{ "id": "uuid", "name": "...", "created_at": "2026-03-26T..." }

// 목록 (페이지네이션)
{
  "items": [...],
  "total": 100,
  "page": 1,
  "size": 20,
  "pages": 5
}

// 에러
{ "detail": "에러 메시지" }
```

### 인증

- 공개 API: `/auth/register`, `/auth/login`, `/health`
- 인증 필요: 그 외 모든 엔드포인트
- 헤더: `Authorization: Bearer {access_token}`
- 토큰 만료: 30분 (설정 가능), refresh token으로 갱신

---

## 7. 코드 컨벤션

### 백엔드 (Python)

- **포매터**: ruff format
- **린터**: ruff check
- **타입 힌트**: 모든 함수에 타입 어노테이션 필수
- **네이밍**: snake_case (함수/변수), PascalCase (클래스)
- **비동기**: DB/외부 호출은 모두 async/await
- **import 순서**: stdlib → 서드파티 → 로컬 (ruff isort 자동 정렬)

### 프론트엔드 (TypeScript)

- **포매터/린터**: ESLint (next config)
- **컴포넌트**: 함수형 컴포넌트 + named export
- **네이밍**: camelCase (변수/함수), PascalCase (컴포넌트/타입), kebab-case (파일명)
- **타입**: `interface` 선호 (extends 가능), API 타입은 `types/api.ts`에 집중
- **스타일**: Tailwind CSS 유틸리티 클래스, 커스텀 CSS 최소화
---

## 8. Pull Request 규칙

이 저장소의 PR은 아래 내용을 기본으로 포함해야 합니다.

1. **Summary** — 무엇이 바뀌었는지
2. **Why** — 왜 필요한 변경인지
3. **Changes** — 핵심 변경 사항 목록
4. **Verification** — 실행한 검증 명령과 결과
5. **Risks / Follow-ups** — 남아 있는 리스크나 후속 작업

### UI 변경 규칙
사용자에게 보이는 UI가 바뀌는 PR은 **스크린샷 또는 짧은 녹화**를 반드시 포함해야 합니다.

권장 항목:
- 가능하면 **Before / After** 둘 다 첨부
- 여러 화면/상태가 바뀌면 의미 있는 상태를 함께 첨부
- 반응형 영향이 있으면 주요 viewport 기준으로 첨부
- 스크린샷을 첨부할 수 없으면 PR 본문에 이유를 명시

### 템플릿
기본 PR 템플릿은 아래 파일을 사용합니다.

- `.github/PULL_REQUEST_TEMPLATE.md`
- 상세 규칙: `.github/pr-guidelines.md`
