---
name: python-patterns
description: Idiomatic modern Python (3.12+) with type hints, Pydantic v2 models, dataclasses, async I/O, logging and project layout managed by uv. Use when writing, reviewing or refactoring Python code, or designing Python packages and modules.
---

# Python Patterns

Readable, typed, boring Python: explicit over implicit, validate at the edges, trust inside.

## When to use

- Writing or reviewing `.py` files, or designing modules and packages
- Choosing between Pydantic models, dataclasses and plain dicts
- Writing async code, logging, or configuration loading
- For tests, see `python-testing`; for HTTP APIs, `fastapi-patterns`; for cross-language rules, `coding-standards` and `error-handling`

## Core principles

| Principle | Meaning |
|-----------|---------|
| Type every public interface | Params and return types on functions, methods and module-level constants that others import |
| Validate at the boundary | External data (HTTP, files, LLM output, env) becomes a Pydantic model once; inside, pass typed objects, not dicts |
| Immutable by default | `@dataclass(frozen=True, slots=True)` or `model_config = ConfigDict(frozen=True)` for value objects |
| EAFP at I/O, LBYL for domain rules | `try/except` around I/O; explicit checks for business invariants |
| No hidden side effects at import | No DB connections, network calls or env reads at module import time |
| Small modules, explicit exports | One responsibility per module; avoid `utils.py` grab-bags |

## Project layout and tooling (uv)

```text
pyproject.toml        # deps, ruff, mypy, pytest config in one place
uv.lock               # committed
src/<package>/ or top-level packages per the project's architecture
tests/
```

- `uv add <pkg>` / `uv add --dev <pkg>`; `uv sync`; run tools with `uv run`.
- Pin `requires-python = ">=3.12"`. Commit `uv.lock`.
- Lint and format with `ruff check` / `ruff format`; type-check with `mypy` (strict on new code).

## Typing

```python
from collections.abc import Iterable, Mapping, Sequence
from typing import Protocol, Literal, NewType

OpportunityId = NewType("OpportunityId", str)
Tier = Literal["economy", "standard", "premium"]

class Clock(Protocol):
    def now(self) -> datetime: ...

def top_scores(scores: Iterable[float], n: int = 5) -> list[float]:
    return sorted(scores, reverse=True)[:n]
```

- Built-in generics (`list[str]`, `dict[str, int]`), `X | None` instead of `Optional[X]`.
- Accept abstract types (`Iterable`, `Mapping`, `Sequence`), return concrete ones.
- `Protocol` for ports (clock, repository, LLM provider): lets tests pass fakes without inheritance.
- Avoid `Any`; if unavoidable, contain it at the boundary and convert to a model immediately.
- `NewType` for IDs that must not be mixed up.

## Pydantic v2 vs dataclass

| Use | When |
|-----|------|
| Pydantic `BaseModel` | Data crossing a boundary: requests, responses, settings, LLM structured output, external API payloads |
| `@dataclass(frozen=True, slots=True)` | Internal value objects and results with no parsing needs |
| `TypedDict` | Typing a dict shape you don't own (e.g. LangGraph state, JSON blobs) |

```python
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

class Evidence(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    source: str = Field(min_length=1, max_length=64)
    url: HttpUrl
    content: str = Field(max_length=20_000)
    reliability: float = Field(ge=0, le=1)

evidence = Evidence.model_validate(payload)      # raises ValidationError
data = evidence.model_dump(mode="json")
```

- `extra="forbid"` on inbound models so unexpected fields fail loudly.
- Use `model_validate` / `model_validate_json`, never `Model(**untrusted)` on raw input without handling `ValidationError`.

## Configuration

Read env once, through `pydantic-settings`, into a typed object built in one place (an app factory or a cached function). Secrets are `SecretStr`; never log the settings object.

## Dates and money

- Always timezone-aware UTC: `datetime.now(UTC)`; never `datetime.utcnow()` (naive, deprecated).
- Money and cost: `Decimal`, never `float`. Store the currency next to the amount.

## Async

- `async def` only when the function awaits I/O. Don't call blocking I/O (`requests`, sync DB drivers, `time.sleep`) inside async code; use `httpx.AsyncClient`, async drivers, `asyncio.sleep`, or `asyncio.to_thread` for unavoidable sync work.
- Always set timeouts on network calls (`httpx.Timeout(...)`); wrap groups with `asyncio.timeout()`.
- Run concurrent work with `asyncio.TaskGroup`; bound fan-out with `asyncio.Semaphore`.
- Reuse clients (one `httpx.AsyncClient` per app lifespan), don't create one per call.

## Errors

- Define a small exception hierarchy per module boundary (`class IntegrationError(AppError)`), raise specific ones, catch narrowly.
- `raise DomainError("...") from exc` to keep the cause.
- Never `except Exception: pass`. If you must catch broadly at a top-level boundary, log with `logger.exception` and re-raise or convert.

## Logging

```python
import logging
logger = logging.getLogger(__name__)

logger.info("research_run.completed", extra={"run_id": run_id, "signals": count})
```

- Module-level `getLogger(__name__)`; configure handlers once at startup (structured/JSON in services).
- Log events with stable names and IDs; never log secrets, tokens, full prompts with user data, or raw external payloads.
- No `print()` in application code.

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| Passing `dict[str, Any]` across layers | Parse once into a model |
| Mutable default args (`def f(x=[])`) | `x: list[str] | None = None` then `x = x or []` |
| Naive datetimes | `datetime.now(UTC)` |
| `float` for money | `Decimal` |
| Broad `except:` | Catch the specific exception |
| Global clients created at import | Create in app lifespan / factory, inject |
| Business rules in scripts or route handlers | Put them in services / domain functions |
