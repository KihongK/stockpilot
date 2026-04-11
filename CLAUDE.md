@STATUS.md
@STRUCTURE.md
@ISSUES.md
@ROADMAP.md

# StockPilot Project Rules

## Documentation (Auto-Update Required)

작업 완료 후 커밋 전에 반드시 해당 문서를 업데이트할 것:

| 문서 | 업데이트 시점 |
|------|-------------|
| `STATUS.md` | 모든 작업 후 (Recent Changes에 변경사항 추가) |
| `STRUCTURE.md` | 파일/디렉터리 추가·삭제·이동 시 |
| `ISSUES.md` | 이슈 수정 시 `OPEN` → `FIXED`, 새 이슈 발견 시 추가 |
| `ROADMAP.md` | Phase 완료·시작, 주요 결정 시 |

## Language

- Code, comments, commit messages, PR descriptions: English
- Documentation (docs/, README): Korean allowed

## Architecture

- Backend: FastAPI + SQLAlchemy (async) + PostgreSQL + Redis
- Frontend: Next.js 16 App Router + TypeScript
- Infrastructure: Docker Compose (7 services)

## Backend Conventions

### Service Layer Pattern
- Services accept `AsyncSession` via constructor injection
- Use `_get_or_raise()` private helper for 404 handling
- Use `model_dump(exclude_unset=True)` for partial updates
- Use `model_validate()` for ORM-to-Pydantic conversion
- Flow: build model → `db.add()` → `await db.flush()` → `await db.refresh()` → return response

### Router Pattern
- Lazy service import inside each handler (circular import prevention)
- `Annotated[AsyncSession, Depends(get_db)]` for DB session
- `Annotated[User, Depends(get_current_user)]` for auth
- Service instantiated per-request: `PersonaService(db).method()`

### Error Handling
- Custom exceptions: `NotFoundError`, `ForbiddenError`
- Exception handlers registered in `main.py`
- Services raise exceptions; routers let them propagate

## Testing

### Required Before Every Commit
- Backend 변경 시: `make test-backend` 실행하여 통과 확인
- Frontend 변경 시: `pnpm build` 실행하여 빌드 통과 확인
- `make lint` 실행하여 통과 확인
- 테스트/빌드 실패 시 커밋하지 말 것

### Required Before PR
- `make test-backend` must pass
- `pnpm build` must pass
- `make lint` must pass
- New features must include integration tests
- Test pattern: `@pytest.mark.asyncio` + `async def test_xxx(db: AsyncSession)`

### Test Quality
- Assert specific values, not just `is not None`
- Create prerequisite data (FK dependencies) within each test
- Test both happy path and error cases (404, validation)

## PR Rules

### Every PR Must Include
1. **Test results**: paste output of `make test-backend` and `make lint`
2. **Screenshots**: required for any UI changes (before/after)
3. **Related issue**: link if applicable

### Commit Convention
- Format: `type: description` (Conventional Commits)
- Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`
- Language: English
- Co-authored-by: Claude <noreply@anthropic.com> (when AI-assisted)

## Security

- All API endpoints must have `get_current_user` dependency
- Never expose raw SQL — use ORM parameterized queries only
- Do not commit `.env`, credentials, or API keys
- Validate at system boundaries (user input, external APIs)

## Commands

```bash
make up              # Start all services
make down            # Stop all services
make test-backend    # Run backend tests
make test-frontend   # Run frontend tests
make lint            # Run linters
make migrate         # Run Alembic migrations
make build           # Build Docker images
```
