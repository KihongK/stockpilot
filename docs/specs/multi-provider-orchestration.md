# 멀티 프로바이더 팀 오케스트레이션 설계 스펙

**프로젝트**: StockPilot  
**작성일**: 2026-04-11  
**상태**: Draft (historical multi-provider exploration; current V1 defaults are OpenAI/Codex-first)

> **정렬 메모 (2026-04-20)**
> 이 문서는 OpenAI/Codex-first V1 정렬 이전에 작성된 멀티 프로바이더 설계 초안이다. 아래의 Claude/vLLM 중심 예시는 **확장 시나리오 또는 역사적 맥락**으로 읽어야 하며, 현재 제품 기본 경로는 OpenAI/Codex-first + codex-sidecar 아키텍처다.

---

## 1. 프로바이더 추상화 아키텍처

### 계층 구조

```
환경변수 (LLM_OPENAI_API_KEY, LLM_CLAUDE_API_KEY, LLM_VLLM_BASE_URL, ...)
           │
           ▼
    load_provider_configs()   ← ProviderConfig 딕셔너리 반환
           │
           ▼
    ProviderRegistry          ← 팩토리 등록 + 인스턴스 캐싱
    ┌──────────────────────────────────────────┐
    │  "claude"  → ClaudeProvider              │
    │  "openai"  → OpenAIProvider              │
    │  "vllm"    → OpenAICompatibleProvider    │
    │  "sglang"  → OpenAICompatibleProvider    │
    │  "rvllm"   → OpenAICompatibleProvider    │
    │  "ollama"  → OpenAICompatibleProvider    │
    │  "tgi"     → OpenAICompatibleProvider    │
    └──────────────────────────────────────────┘
           │
           ▼
      LLMRouter               ← complexity 기반 라우팅 + 호환성 인터페이스
           │
           ▼
     Orchestrator / BaseAgent ← 실제 비즈니스 로직
```

### BaseLLMProvider 인터페이스

```python
class BaseLLMProvider(ABC):
    async def generate(messages, **kwargs) -> LLMResponse
    async def stream(messages, **kwargs) -> AsyncIterator[str]
    def get_capabilities() -> set[ProviderCapability]
    def estimate_cost(input_tokens, output_tokens) -> float
    async def health_check() -> bool
    provider_name: str  # property
```

### ProviderCapability

| Capability | 설명 | Claude | OpenAI | vLLM/SGLang |
|------------|------|--------|--------|-------------|
| `CHAT` | 채팅 완성 | ✓ | ✓ | ✓ |
| `COMPLETION` | 텍스트 완성 | ✗ | ✓ | ✓ |
| `STREAMING` | 스트리밍 출력 | ✓ | ✓ | ✓ |
| `FUNCTION_CALLING` | 도구/함수 호출 | ✓ | ✓ | ✓ (vLLM/SGLang) |
| `EMBEDDING` | 벡터 임베딩 | ✗ | ✓ | ✗ |
| `TEAM_ORCHESTRATION` | 팀 오케스트레이션 | ✓ | ✗ | ✗ |

### Persona별 프로바이더 지정

`Persona.config` JSONB 필드를 통해 페르소나별로 LLM 프로바이더를 지정할 수 있다.
제품 계층의 canonical label은 `openai | claude | local` 이며, 레거시 `codex | vllm | sglang | ollama ...` 값은 호환성 매핑으로 정규화한다.

```json
{
  "llm_provider": "openai",
  "llm_model": "gpt-5",
  "temperature": 0.3,
  "max_tokens": 4096
}
```

LLMRouter는 `provider_override` 파라미터로 페르소나 설정을 수용한다. `local`은 런타임에서 실제 registry key(`vllm`, `sglang`, `ollama`, ...)로 해석된다.

```python
response = await llm_router.generate(
    messages,
    provider_override=persona.config.get("llm_provider"),
)
```

---

## 2. 팀 오케스트레이션 프로토콜

### Provider-agnostic 태스크 분배

태스크 분배는 LLM 프로바이더와 독립적으로 설계되어야 한다. `AgentTask`의 `llm_provider` 필드는 라우팅 힌트일 뿐, 실제 실행은 LLMRouter가 결정한다.

```
Orchestrator
    │  AgentTask(agent_type, input_params, ...)
    ▼
BaseAgent.execute(task, context)
    │  llm_router.completion(messages, complexity="complex")
    ▼
LLMRouter
    │  get_default_provider(complexity) → ProviderConfig
    ▼
ProviderRegistry.get(config) → BaseLLMProvider
    │
    ▼
Provider.generate(messages, **kwargs) → LLMResponse
```

### 통신 방식 비교

| 방식 | 구현 | 장점 | 단점 | 적용 대상 |
|------|------|------|------|-----------|
| **이벤트 기반** | `SendMessage` API | 논블로킹, O(1) 전달, 자동 큐잉 | Claude Code 전용 | Claude Code 에이전트 |
| **파일 기반** | JSON 파일 + 락 | 프로세스 독립, 크래시 생존 | 파일 I/O 오버헤드, 폴링 필요 | Codex CLI (oh-my-codex 패턴) |
| **HTTP 기반** | REST API 호출 | 언어 독립적, 표준 인터페이스 | 네트워크 레이턴시, 서버 필요 | 외부 서비스, 분산 환경 |

### 하이브리드 접근법 설계

```
Primary Transport: 이벤트 기반 (SendMessage)
    │  실패 또는 비호환 에이전트
    ▼
Fallback: 파일 기반 (.omx/team/{name}/mailbox/)
    │  외부 서비스 연동
    ▼
Secondary: HTTP 기반 (REST API)
```

**구현 원칙**:
1. Claude Code 네이티브 에이전트 → `SendMessage` 우선
2. Codex/Gemini CLI 워커 → 파일 기반 mailbox 폴링
3. 외부 모델 API → HTTP 직접 호출
4. 모든 통신은 `AgentTask` 상태 머신을 통해 추적

---

## 3. 프로바이더별 팀 역할 매핑

현재 V1에서는 아래 표를 읽을 때 **OpenAI/Codex를 기본 경로**, Claude/로컬 OpenAI-compatible provider를 **선택적 확장 경로**로 해석한다.

| 역할 | 추천 프로바이더 | complexity | 이유 |
|------|---------------|------------|------|
| **오케스트레이터 / 리더** | OpenAI (V1 default) | `complex` | V1 기본 경로, Codex-sidecar 및 provider registry와 직접 정렬 |
| **쿼리 분류** | OpenAI (V1 default) / local | `simple` | V1 기본은 OpenAI, 필요 시 로컬 OpenAI-compatible provider로 비용 최적화 |
| **데이터 수집 워커** | OpenAI (V1 default) / local | `simple` | 기본 경로는 OpenAI, post-V1 확장으로 로컬 요약 가능 |
| **분석 / 합성** | OpenAI (V1 default) / Claude | `complex` | 기본 경로는 OpenAI, Claude는 선택적 고추론 확장 |
| **임베딩 생성** | local | — | 로컬 실행, 무료, 고성능 |
| **코드 리뷰** | OpenAI / Codex | `complex` | 코드 특화 모델 |
| **보고서 생성** | OpenAI (V1 default) / Claude | `complex` | 기본 경로는 OpenAI, Claude는 선택적 대안 |

### StockPilot 현재 에이전트 매핑

```
Phase 1 (병렬 데이터 수집)
├─ FinancialAgent   → OpenAI (V1 default; 필요 시 local)
├─ NewsAgent        → OpenAI (V1 default; 필요 시 local)
├─ ResearchAgent    → OpenAI (V1 default; 필요 시 local)
└─ CommunityAgent   → optional provider (local / Claude)

Phase 2 (분석)
└─ AnalystAgent     → OpenAI (V1 default; Claude optional)

Phase 3 (보고서)
└─ ReportAgent      → OpenAI (V1 default; Claude optional)
```

---

## 4. 확장 시나리오

### 새 프로바이더 추가

```python
# 1. BaseLLMProvider 구현
class GeminiProvider(BaseLLMProvider):
    _capabilities = {ProviderCapability.CHAT, ProviderCapability.STREAMING}

    async def generate(self, messages, **kwargs) -> LLMResponse: ...
    async def stream(self, messages, **kwargs) -> AsyncIterator[str]: ...
    def get_capabilities(self) -> set[ProviderCapability]: ...
    def estimate_cost(self, input_tokens, output_tokens) -> float: ...

    @property
    def provider_name(self) -> str:
        return "gemini"

# 2. Registry에 등록 (providers/__init__.py 한 줄 추가)
provider_registry.register("gemini", GeminiProvider)

# 3. 환경변수 설정
# LLM_GEMINI_API_KEY=...
# LLM_GEMINI_MODEL=gemini-2.0-flash
```

### 페르소나별 모델 핫스왑

런타임에 `Persona.config`를 변경하면 즉시 다른 모델로 라우팅된다. 재시작 불필요.

```python
# Before: OpenAI로 실행
persona.config["llm_provider"] = "openai"

# After: local로 핫스왑 (runtime이 vllm/sglang 등 실제 local registry key로 해석)
persona.config["llm_provider"] = "local"
await db.flush()

# 다음 요청부터 자동으로 local provider 사용
response = await llm_router.generate(
    messages,
    provider_override=persona.config.get("llm_provider"),
)
```

### 비용 최적화 전략

```
요청 유형별 complexity 라우팅:

1. 분류/필터링 → simple → OpenAI (V1 default) 또는 local
   예: "이 쿼리에 어떤 에이전트가 필요한가?"

2. 요약/추출 → simple → OpenAI (V1 default) 또는 local
   예: 뉴스 기사 요약, 재무 수치 추출

3. 분석/합성 → complex → OpenAI (V1 default) 또는 Claude
   예: 투자 분석, 리포트 생성

4. 임베딩 → local (BGE-M3) (비용 $0, 로컬)
   예: 유사 종목 검색, RAG 인덱싱

예상 비용 절감 논의는 V1 기본 경로를 먼저 고정한 뒤,
선택적 로컬 provider 오프로드 시나리오에서 검토한다.
```

---

## 5. CLI 도구 연동 (개발 환경)

### Claude Code (기본)

```
StockPilot Backend
    │
    ▼
oh-my-claudecode 팀 오케스트레이션
├─ team-lead: 작업 계획 및 배분 (TaskCreate, TaskUpdate)
├─ worker-1: 백엔드 구현 (SendMessage 기반 통신)
├─ worker-2: 프로바이더 구현
└─ worker-3: 리팩토링 및 스펙 작성

통신: SendMessage API (이벤트 기반, 자동 전달)
태스크: TaskList/TaskGet/TaskUpdate (공유 태스크 큐)
```

### Codex CLI (oh-my-codex 패턴)

```
StockPilot Backend
    │
    ▼
oh-my-codex 팀 (tmux 기반)
├─ Leader: .omx/team/{name}/ 디렉토리 관리
├─ Worker A: .omx/team/{name}/tasks/ 폴링
├─ Worker B: .omx/team/{name}/mailbox/ 폴링
└─ Worker C: UUID 리스 토큰으로 태스크 클레임

통신: JSON 파일 기반 + Rust 브릿지
태스크: 파일 시스템 상태 머신 (pending → in_progress → completed)
특징: 15분 TTL 리스 토큰으로 좀비 클레임 방지
```

### Gemini CLI / OpenCode (파일 기반 폴백)

```
StockPilot Backend
    │
    ▼
파일 기반 오케스트레이션
├─ 입력: .tasks/{task_id}.json (작업 명세)
├─ 출력: .results/{task_id}.json (실행 결과)
└─ 상태: .status/{task_id}.json (진행 상황)

통신: Bash 호출 + 파일 읽기/쓰기
태스크: 단순 파일 상태 (pending/running/done)
```

### StockPilot 통합 방안

```python
# agents/team_bridge.py (향후 구현)

class TeamBridge:
    """CLI 도구 종류에 관계없이 동일한 인터페이스로 팀 오케스트레이션"""

    async def dispatch_task(self, task: AgentTask, worker: str) -> None:
        if self._is_claudecode_worker(worker):
            await self._send_message(worker, task)      # SendMessage
        elif self._is_codex_worker(worker):
            await self._write_task_file(worker, task)   # 파일 기반
        else:
            await self._http_dispatch(worker, task)     # HTTP

    async def collect_result(self, task_id: str) -> dict:
        # 전송 방식에 관계없이 결과 수집
        ...
```

---

## 참고 자료

- `backend/agents/providers/base.py` — BaseLLMProvider, LLMResponse, ProviderCapability
- `backend/agents/providers/registry.py` — ProviderRegistry 싱글톤
- `backend/agents/providers/config.py` — load_provider_configs, get_default_provider
- `backend/agents/llm_router.py` — LLMRouter (리팩토링됨)
- `backend/agents/orchestrator.py` — Orchestrator (기존 호출 코드)
- `docs/RESEARCH_omx_architecture.md` — oh-my-codex vs oh-my-claudecode 분석
- `docs/RESEARCH_SUMMARY.md` — 아키텍처 연구 요약
