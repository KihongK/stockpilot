# StockPilot Status

> 매 작업 완료 시 업데이트합니다.

## Current Branch

`feature/phase1-completion`

## Environment

- `.env`: 프로젝트 루트에서 통합 관리 (backend + frontend)
- Backend `config.py`: `env_file="../.env"`
- Frontend `next.config.ts`: `dotenv`로 상위 `../.env` 로드
- `CORS_ORIGINS`: JSON 배열 형식 필수 `["http://localhost:3000"]`

## Recent Changes (2026-04-11)

- `.env` 통합: `backend/.env` 삭제, 루트 `.env`로 통합
- `CORS_ORIGINS` JSON 배열 형식으로 수정
- `market-news.tsx`: `Array.isArray` 방어 추가
- `stock-news.tsx`, `brokerage-reports.tsx`: paginated response (`data.items`) 대응
- `frontend/next.config.ts`: `dotenv`로 상위 `.env` 로드
- README: 최초 실행/이후 실행 분리, .env 통합 안내
- 문서 분리: STATUS, STRUCTURE, ISSUES, ROADMAP
