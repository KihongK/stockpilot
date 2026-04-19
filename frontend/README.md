# StockPilot Frontend

StockPilot 프론트엔드는 **Next.js 16 + React 19** 기반 UI 레이어입니다.
현재 저장소의 V1 기본 경로는 **OpenAI/Codex-first 백엔드**와 통신하는 대시보드 셸이며, 실시간 시세/리포트/채팅 UI 컴포넌트를 포함합니다.

## 기술 스택

- Next.js 16 App Router
- React 19
- TypeScript 5
- Tailwind CSS 4
- TanStack Query 5
- Zustand 5
- shadcn/ui 기반 컴포넌트

## 로컬 실행

```bash
cd frontend
pnpm install
cp .env.local.example .env.local
pnpm dev
```

브라우저에서 `http://localhost:3000`을 열면 됩니다.

### 환경 변수

`frontend/.env.local.example`을 복사해 사용하세요.

| 변수 | 기본값 | 설명 |
|------|--------|------|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000/api/v1` | 브라우저/Next.js가 호출할 API 기본 URL |
| `NEXT_PUBLIC_WS_URL` | `ws://localhost:8000/api/v1/stocks/ws/prices` | 실시간 시세 구독용 WebSocket URL |

`next.config.ts`는 `NEXT_PUBLIC_API_URL`을 기준으로 `/api/v1/*` 요청을 백엔드로 rewrite 합니다.

## 주요 디렉터리

```text
frontend/
├── src/app/          # App Router 레이아웃/페이지
├── src/components/   # 대시보드·리포트·채팅·주식 UI
├── src/hooks/        # React Query / WebSocket 훅
├── src/lib/          # API 클라이언트, 상수, 유틸리티
├── src/stores/       # Zustand 스토어
└── src/types/        # API 타입 정의
```

## 자주 쓰는 명령

```bash
pnpm dev
pnpm lint
pnpm build
pnpm start
```

## 참고

- 프론트엔드는 기본적으로 백엔드의 OpenAI API 사용 여부를 직접 다루지 않고, `/api/v1` 계약에 맞춰 UI만 렌더링합니다.
- Next.js 관련 세부 규칙은 공식 문서를 우선 참고하세요: <https://nextjs.org/docs>
