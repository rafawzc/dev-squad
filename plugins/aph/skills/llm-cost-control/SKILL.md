---
name: llm-cost-control
description: Provider-agnostic LLM call layer with OpenRouter, covering model tiers, per-call usage logging, monthly and per-workflow budget caps enforced before the call, narrow retries, structured output validation and error mapping. Use when building or changing code that calls an LLM or records its cost.
---

# LLM Cost Control

Every paid call goes through one gateway that knows the budget, records what it spent and refuses when the cap is reached. Agents never call a provider SDK directly.

## When to use

- Implementing or changing the `LLMProvider` interface or the OpenRouter adapter
- Adding an agent or workflow step that calls a model
- Recording usage, enforcing caps or choosing a model tier
- Provider facts below were checked against OpenRouter's docs; re-check with `documentation-lookup` before relying on anything not listed

## Shape of the layer

```text
agent/workflow node
  → LLMGateway.generate(task, messages, tier, schema, workflow_run_id)
      1. BudgetGuard.reserve(estimate)        # refuse before spending
      2. provider.generate(...)               # OpenRouter adapter, timeout, narrow retry
      3. validate output against schema
      4. UsageRecorder.record(...)            # always, success or failure
      5. BudgetGuard.settle(actual_cost)
```

```python
class LLMProvider(Protocol):
    async def generate(
        self, messages: list[Message], model: str,
        response_schema: type[BaseModel] | None = None, temperature: float | None = None,
    ) -> LLMResult: ...

@dataclass(frozen=True, slots=True)
class LLMResult:
    text: str
    model: str                 # the model the provider actually used
    generation_id: str
    input_tokens: int
    output_tokens: int
    cached_tokens: int
    cost: Decimal              # provider-reported, in the provider's unit
    latency_ms: int
```

## Model tiers

Map task kinds to tiers in configuration, never hard-code model IDs in agents:

```python
class Tier(StrEnum):
    ECONOMY = "economy"        # extraction, classification, short summaries
    STANDARD = "standard"      # market analysis, competitor comparison
    PREMIUM = "premium"        # product strategy, long content, critical audits

# settings: {"economy": "<model-id>", "standard": "<model-id>", "premium": "<model-id>"}
```

- Start every new task on the cheapest tier that passes its evals (`llm-evals`); promote only with evidence.
- Keep per-tier `max_output_tokens` and a context-size ceiling; refuse inputs that exceed it instead of silently truncating.
- An auto-router may be used in experiments, but the recorded `model` must be the one actually used (from the response).

## OpenRouter facts (confirmed in docs)

- Auth: `Authorization: Bearer <key>`; optional `HTTP-Referer` and `X-OpenRouter-Title` (or `X-Title`) headers; `X-OpenRouter-App-Visibility: hidden` avoids a public app listing.
- Usage comes back by default in `usage`: `prompt_tokens`, `completion_tokens`, `total_tokens`, `cost`, `prompt_tokens_details.cached_tokens`, `completion_tokens_details.reasoning_tokens`. No request flag is needed (the old `usage: {include: true}` is deprecated).
- `cost` is in credits; OpenRouter states 1 credit = 1 USD. Store it as `Decimal` with currency `USD`; convert to BRL for reports with a dated rate, never at call time.
- Streaming: usage arrives in the final chunk before `[DONE]`.
- Generation stats: `GET /api/v1/generation?id=<id>` (reconciliation).
- Key limits: `GET /api/v1/key` returns per-key `limit`, `limit_remaining`, `usage_monthly`; it is not the account balance.
- Structured output: `response_format={"type": "json_schema", "json_schema": {"name": ..., "strict": True, "schema": ...}}`, only on models that support it; validate the result yourself regardless.
- A `200` response can still carry an `error` object (body or SSE event): check the body, not just the status.

## Error mapping and retries

| Status | Meaning | Action |
|--------|---------|--------|
| 400, 401, 403, 404, 413, 422 | Our request, key, permission or guardrail/budget block | Don't retry; raise a typed error |
| 402 | Insufficient credits / key limit | Don't retry; mark budget exhausted, alert (exception: an in-flight budget 402 with `Retry-After` may be retried once) |
| 408, 504 | Timeout | Retry once if the step is idempotent |
| 429 | Rate limited | Retry after `Retry-After` (or backoff with jitter), max 2–3 attempts |
| 502, 503 | Provider down / no provider available | Retry with backoff, max 2–3 attempts, then fail the step |

- Retries are narrow: only transient errors, small max attempts, total time bound. A retried call is a new cost; each attempt is recorded.
- Never retry a schema-validation failure blindly at a higher tier: record it, retry once with the validation error in the prompt if the task allows, then fail.

## Budget guard

```python
async def reserve(self, workflow_run_id: UUID, estimate: Decimal) -> Reservation:
    async with session.begin():
        await session.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": BUDGET_LOCK_KEY})  # serialize reservations
        spent = await usage_repo.month_total_including_open_reservations()
        if spent + estimate > settings.monthly_llm_cap:
            raise BudgetExceeded(scope="month", spent=spent, cap=settings.monthly_llm_cap)
        wf_spent = await usage_repo.workflow_total(workflow_run_id)
        if wf_spent + estimate > settings.workflow_llm_cap:
            raise BudgetExceeded(scope="workflow", spent=wf_spent, cap=settings.workflow_llm_cap)
        return await reservations.create(workflow_run_id, estimate)
```

- Enforce in code before the call; a prompt instruction is not a limit.
- Estimate conservatively: `input_tokens * in_price + max_output_tokens * out_price` from a configured price table, kept separate from recorded actual cost.
- On `BudgetExceeded`, the workflow pauses with a resumable status (data and checkpoints preserved); nothing is deleted.
- Caps live in configuration changed by a human; agents and workflows can read but not raise them.
- Never enable auto top-up from code.

## Usage record (one row per attempt)

`llm_usage`: id, created_at (UTC), provider, model, tier, task, agent, workflow, workflow_run_id, generation_id, input_tokens, output_tokens, cached_tokens, cost, currency, latency_ms, attempt, status (`ok` / `error` / `blocked`), error_code. Record blocked calls too (cost 0) so the dashboard shows refusals.

## Saving cost

- Deterministic first: regex/parsers before LLM extraction (`structured-extraction`), dedupe before analysis (`content-dedup`).
- Cache by content hash for idempotent tasks (same input + prompt version + model → reuse result).
- Batch small items into one call when the task allows; keep prompts' stable prefix first so provider prompt caching can apply.
- Cap output tokens per task; ask for compact JSON, not prose, for machine-consumed results.

## Logging

Log event, model, tokens, cost, latency, IDs. Never log the API key, and don't log full prompts or external content by default (store them, if needed, in a protected table with retention).

## Tests

- Fake provider for all default tests; assert usage rows for success, error and blocked paths.
- Cap reached → no provider call happens (fake records zero calls), status `blocked`.
- 429 with `Retry-After` honored; 400/402 not retried.
- `200` with an `error` body is treated as an error.
- One opt-in `live` smoke test on the cheapest model.
