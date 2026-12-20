---
name: python-testing
description: Pytest patterns for Python services covering fixtures, parametrization, fakes vs mocks, async tests, real PostgreSQL in integration tests, markers for opt-in live tests, and coverage. Use when writing, fixing or organizing Python tests.
---

# Python Testing

Test behavior through public interfaces. Prefer fakes you own over mocks of code you don't. Keep the default suite fast, offline and free.

## When to use

- Writing or fixing pytest tests, fixtures or conftest files
- Deciding between unit, integration and end-to-end tests in a Python service
- Testing code that calls a database, an HTTP API or an LLM provider
- For the red/green/refactor loop itself, see `tdd-workflow`; for FastAPI specifics, `fastapi-patterns`

## Layout

```text
tests/
  conftest.py          # shared fixtures only
  unit/                # pure logic, no I/O, milliseconds
  integration/         # real DB / app wiring, fakes for paid or remote services
  e2e/                 # full stack, few tests
```

Configure in `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra --strict-markers"
asyncio_mode = "auto"
markers = [
  "integration: needs local services (database)",
  "live: calls a real paid or remote API; opt-in only",
]
```

## Fixtures

```python
@pytest.fixture
def clock() -> FrozenClock:
    return FrozenClock(datetime(2026, 1, 1, tzinfo=UTC))

@pytest.fixture
def scorer(clock: FrozenClock) -> OpportunityScorer:
    return OpportunityScorer(clock=clock)
```

- Function scope by default; widen scope only for expensive, read-only resources (a DB engine, a container).
- Fixtures build objects; assertions stay in tests.
- Use `yield` fixtures for teardown; never rely on test order.

## Parametrize instead of loops

```python
@pytest.mark.parametrize(
    ("score", "band"),
    [(0, "discard"), (39.99, "discard"), (40, "monitor"), (85, "priority"), (100, "priority")],
)
def test_band_boundaries(score: float, band: str) -> None:
    assert classify(score) == band
```

Always include boundary values and invalid inputs (`pytest.raises(ValidationError)`).

## Fakes vs mocks

| Situation | Use |
|-----------|-----|
| Port you own (repository, LLM provider, clock) | A small in-memory fake implementing the `Protocol` |
| Third-party HTTP API | `respx` (httpx) or a fake adapter behind your port |
| Verifying a call was made with exact args | `unittest.mock` / `mocker`, sparingly |
| Database | Real PostgreSQL (see below), not a mock |

```python
class FakeLLM:
    def __init__(self, replies: list[str]) -> None:
        self.replies, self.calls = list(replies), []

    async def generate(self, messages, model, response_schema=None, temperature=None):
        self.calls.append((messages, model))
        return LLMResult(text=self.replies.pop(0), input_tokens=10, output_tokens=5, cost=Decimal("0"))
```

Fakes live under `tests/` and are named `Fake*` so nobody mistakes them for production code.

## Async tests

With `pytest-asyncio` and `asyncio_mode = "auto"`, write `async def test_...` directly. Use `httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test")` for in-process API tests.

## Database integration tests

- Use a real PostgreSQL: a throwaway container (`testcontainers[postgres]`) or a dedicated test database from Docker Compose. Never the operational database.
- Apply migrations once per session (`alembic upgrade head`) so tests exercise the real schema.
- Isolate each test: wrap it in a transaction rolled back at teardown, or truncate tables.
- Test constraints and idempotency for real: insert the same natural key twice and assert the second is rejected or ignored.

## Paid and remote APIs

- The default suite never calls a paid API (LLMs, ads, payments). Use fakes.
- Real calls are `@pytest.mark.live`, skipped unless an env flag enables them:

```python
requires_live = pytest.mark.skipif(
    os.getenv("RUN_LIVE_TESTS") != "1", reason="live tests are opt-in"
)

@pytest.mark.live
@requires_live
async def test_provider_smoke(real_provider) -> None:
    result = await real_provider.generate([{"role": "user", "content": "ping"}], model=CHEAPEST)
    assert result.output_tokens > 0
```

- Agents do not run live tests unless the user asked for it in this session.

## What to assert

- Observable behavior and persisted state, not private helpers.
- Error paths: invalid input, timeouts, provider errors, budget exhaustion, duplicate delivery.
- One behavior per test; name it after the behavior (`test_blocks_call_when_monthly_cap_reached`).

## Coverage

`uv run pytest --cov --cov-report=term-missing`. Use coverage to find untested branches, not as the goal; critical paths (money, permissions, state transitions) need explicit tests regardless of percentage.

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| Mocking the database | Real PostgreSQL in integration tests |
| Mocking what you're testing | Mock only the edges |
| `time.sleep` in tests | Inject a clock; poll with a timeout for async conditions |
| Tests sharing mutable state | Function-scoped fixtures, rollback per test |
| Live API calls in the default run | `live` marker + env flag |
| Asserting on log text for behavior | Assert on return values and stored state |
