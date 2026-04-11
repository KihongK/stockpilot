# StockPilot Project Rules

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

### Required Before PR
- `make test-backend` must pass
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
