---
name: fastapi-patterns
description: FastAPI service structure with thin routers, service layer, dependency injection, pydantic-settings, async SQLAlchemy sessions, lifespan-managed clients, error handlers, auth dependencies and httpx-based tests. Use when building or reviewing FastAPI apps and endpoints.
---

# FastAPI Patterns

Routes validate, call a service, shape the response. Everything else lives behind them.

## When to use

- Creating a FastAPI app, router, dependency or endpoint
- Reviewing where business logic, transactions or external calls live
- Wiring settings, DB sessions, HTTP clients or auth
- For endpoint naming and status codes, see `api-design`; for persistence, `postgres-patterns`; for tests, `python-testing`

## Layout

```text
apps/api/
  main.py            # create_app(): routers, middleware, handlers, lifespan
  routes/            # one router per resource; thin
  dependencies/      # get_settings, get_session, get_current_user, service factories
domain/              # entities, schemas (Pydantic), services, pure rules
infrastructure/      # database (engine, models, repositories), logging, storage
integrations/        # adapters for external APIs behind ports
```

Dependency direction: routes → services → ports; adapters implement ports. Domain never imports FastAPI or SQLAlchemy sessions directly.

## App factory and lifespan

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    app.state.sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    app.state.http = httpx.AsyncClient(timeout=httpx.Timeout(30, connect=5))
    try:
        yield
    finally:
        await app.state.http.aclose()
        await engine.dispose()

def create_app() -> FastAPI:
    app = FastAPI(title="api", lifespan=lifespan)
    app.include_router(health.router)
    app.include_router(opportunities.router, prefix="/api/v1")
    register_exception_handlers(app)
    return app
```

No module-level engines or clients; tests build their own app with overrides.

## Settings

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str
    llm_api_key: SecretStr
    monthly_llm_budget_usd: Decimal = Decimal("20")

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

## Session per request, transaction in the service

```python
async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.sessionmaker() as session:
        yield session

SessionDep = Annotated[AsyncSession, Depends(get_session)]
```

The service owns the unit of work (`async with session.begin(): ...`). Routes never call `commit()`.

## Thin route

```python
@router.post("/opportunities/{opportunity_id}/approve", response_model=ApprovalOut, status_code=201)
async def approve_opportunity(
    opportunity_id: UUID,
    body: ApprovalIn,
    session: SessionDep,
    user: CurrentUser,
) -> ApprovalOut:
    approval = await ApprovalService(session).approve(opportunity_id, body, actor=user)
    return ApprovalOut.model_validate(approval)
```

Bad: querying, branching on business rules, calling external APIs or committing inside the handler.

## Schemas

- Separate `XIn` (request), `XUpdate` (partial), `XOut` (response) models; never return ORM objects or internal fields directly.
- `extra="forbid"` on inbound models; `from_attributes=True` on outbound models built from ORM rows.
- Response models define the OpenAPI contract the frontend consumes (see `contract-first`).

## Errors

```python
class AppError(Exception):
    status_code = 500
    code = "internal_error"

class NotFound(AppError):
    status_code, code = 404, "not_found"

class InvalidTransition(AppError):
    status_code, code = 409, "invalid_transition"

def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse({"error": {"code": exc.code, "message": str(exc)}}, status_code=exc.status_code)
```

Domain raises domain errors; one handler maps them to HTTP. Unexpected exceptions return a generic 500 without internals and are logged with a request ID.

## Auth

- Authentication as a dependency (`CurrentUser = Annotated[User, Depends(get_current_user)]`) applied per router.
- Authorization checks for sensitive actions (approve, publish, change budget) happen in the service, not only in the route, so scripts and workflows can't bypass them.
- Session cookies for a same-site dashboard: `HttpOnly`, `Secure` (outside local dev), `SameSite=Lax`; hash passwords with argon2/bcrypt.

## Async rules

- `async def` endpoints only use async I/O (async SQLAlchemy, `httpx.AsyncClient`). Blocking work goes to `asyncio.to_thread` or a plain `def` endpoint.
- Every outbound call has a timeout; long jobs run in workflows or background tasks with persisted state, not inside the request.

## Health checks

`GET /health` (process up, no dependencies) and `GET /health/ready` (DB reachable, migrations at head). Keep them unauthenticated and cheap.

## Testing

```python
@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c

async def test_approve_requires_auth(client: httpx.AsyncClient) -> None:
    r = await client.post(f"/api/v1/opportunities/{uuid4()}/approve", json={})
    assert r.status_code == 401
```

Override dependencies with `app.dependency_overrides[get_llm] = lambda: FakeLLM([...])`; clear them after each test.

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| Business logic in routes | Service layer |
| `commit()` in routes | Service owns the transaction |
| Returning ORM models | Response schemas |
| Sync DB or `requests` in `async def` | Async drivers / `to_thread` |
| Global clients at import | Lifespan + `app.state` |
| Permission check only in the router | Enforce in the service too |
