---
name: langgraph-workflows
description: Durable LangGraph (Python) workflows with typed state, PostgreSQL checkpointer, thread IDs, human-in-the-loop interrupts, resume after failure, retry policies and idempotent side effects. Use when building, reviewing or debugging LangGraph graphs, checkpoints or approval pauses.
---

# LangGraph Workflows

A graph is a resumable state machine. Checkpoints make it survive crashes; idempotent nodes make re-runs safe; business truth still lives in your own tables.

## When to use

- Building or changing a LangGraph `StateGraph`, its nodes, edges or state
- Persisting checkpoints in PostgreSQL and resuming interrupted runs
- Pausing for human approval with `interrupt()`
- APIs here were checked against the official docs for `langgraph` 1.x and `langgraph-checkpoint-postgres` 3.x; before relying on anything else, use `documentation-lookup`

## Rules that matter most

1. **Nodes re-run.** On resume after `interrupt()`, after a retry or after a crash, a node runs again from its first line. Every side effect in a node must be idempotent.
2. **Checkpoints are not the business record.** Persist results (signals, scores, products, approvals) in your own tables, inside the node, with idempotent writes. Mark a run complete only after those writes commit.
3. **State is small and serializable.** IDs, statuses, short summaries; not raw pages, large blobs or clients.
4. **One `thread_id` per workflow run**, stored in your own `*_runs` table so you can find and resume it.

## State and graph

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy

class DiagnosticState(TypedDict, total=False):
    run_id: str
    db_ok: bool
    llm_usage_id: str | None
    error: str | None

builder = StateGraph(DiagnosticState)
builder.add_node("check_db", check_db)
builder.add_node("call_llm", call_llm, retry_policy=RetryPolicy(max_attempts=3))
builder.add_node("record_result", record_result)
builder.add_edge(START, "check_db")
builder.add_conditional_edges("check_db", lambda s: "call_llm" if s.get("db_ok") else "record_result")
builder.add_edge("call_llm", "record_result")
builder.add_edge("record_result", END)
```

Nodes return partial state updates (`return {"db_ok": True}`); they don't mutate the input.

## PostgreSQL checkpointer

```python
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

# libpq-style URI: "postgresql://user:pass@host:5432/db" (not the SQLAlchemy "postgresql+psycopg://" form)
async with AsyncPostgresSaver.from_conn_string(settings.checkpoint_db_uri) as checkpointer:
    await checkpointer.setup()               # creates/migrates its tables; safe to call at startup
    graph = builder.compile(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": run.thread_id}}
    await graph.ainvoke({"run_id": str(run.id)}, config)
```

- Package `langgraph-checkpoint-postgres` (uses psycopg 3). Sync variant: `from langgraph.checkpoint.postgres import PostgresSaver`.
- If you pass your own psycopg connection instead of `from_conn_string`, open it with `autocommit=True` and `row_factory=dict_row`.
- The checkpointer owns its tables: exclude them from Alembic autogenerate (see `database-migrations`).
- Keep `thread_id` short (under 255 chars); a UUID is ideal.
- Open the checkpointer once per process lifespan (e.g. FastAPI lifespan or the scheduler's startup), not per request.

## Human-in-the-loop

```python
from langgraph.types import interrupt, Command

async def await_approval(state: State) -> dict:
    # Anything above this line runs AGAIN on resume: keep it read-only or idempotent.
    decision = interrupt({"kind": "opportunity_approval", "opportunity_id": state["opportunity_id"]})
    return {"approved": decision["approved"]}

# Later, after the human decides (via the API, which records the approval in your table first):
await graph.ainvoke(Command(resume={"approved": True}), config)
```

- The interrupt payload must be JSON-serializable; keep it to IDs and a short summary.
- The authoritative approval is the row in your `approvals` table, written by the authenticated API with the actor and timestamp. The resume value only carries the decision into the graph; the node re-checks the stored approval before any sensitive step.
- One `interrupt()` per node; for re-asking, loop with a conditional edge back to the node, never `while True`. Interrupts in a node are matched by order: don't make their number or order depend on changing data.
- Never wrap `interrupt()` in a bare `try/except`: it works by raising.

## Resume and inspect

```python
snapshot = await graph.aget_state(config)      # .values, .next, .tasks, .created_at
if snapshot.next:                              # unfinished: continue from the last checkpoint
    await graph.ainvoke(None, config)
```

- `invoke(None, config)` continues a failed or interrupted run from its latest checkpoint; nodes that already completed in that step are not re-run.
- If a brand-new thread crashed before its first checkpoint, there is nothing to resume: start it again with the original input.
- On startup, a recovery job can list your `*_runs` rows in `running` status and resume each thread.
- `get_state_history(config)` lists snapshots newest first for debugging.

## Durability

`ainvoke(..., durability="sync")` persists each checkpoint before the next step starts. Use it for workflows with costly or external side effects; `"async"` and `"exit"` trade safety for speed. Confirm the default for your version in the docs rather than assuming it.

## Retries and errors

- `RetryPolicy` (from `langgraph.types`) retries the whole node with backoff; the default `retry_on` skips programming errors such as `ValueError`/`TypeError` and only retries 5xx for httpx/requests errors. Pass a custom `retry_on` for your own transient error types.
- Keep retry counts low on nodes that call paid APIs, and let your own budget guard refuse the call instead of retrying into a cap.
- Validate LLM output inside the node with a Pydantic model; a validation failure is a typed error, not silently accepted data.
- Record failures (error type, node, run ID) in your runs table so they are diagnosable without reading checkpoints.

## Idempotent side effects

```python
async def persist_signals(state: State) -> dict:
    # Key derived from durable state, not generated inside the node.
    key = f"signals:{state['run_id']}:{state['batch_no']}"
    await repo.insert_signals_once(key, state["signal_ids"])   # ON CONFLICT DO NOTHING
    return {"persisted": True}
```

- Derive idempotency keys from state that was already checkpointed (run ID, entity ID, step number).
- External actions (publish, charge, send) require an idempotency key the provider honors, or a claim row in your DB written before the call (see the approval patterns for publishing).
- Read-before-write: check whether the result already exists before calling an LLM again.

## Testing

- Compile with an in-memory checkpointer (`from langgraph.checkpoint.memory import InMemorySaver`) for unit tests; with the Postgres checkpointer in integration tests.
- Inject fakes for LLM and external adapters through the node closures or a context object, not globals.
- Test: happy path, a node failure followed by `invoke(None, config)` resuming, an interrupt followed by `Command(resume=...)`, and that re-running a node doesn't duplicate rows.

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| Side effect before `interrupt()` that isn't idempotent | Move it after, or make it idempotent |
| Business results only in checkpoint state | Write to your own tables in the node |
| Large documents in state | Store in DB/storage, keep the ID in state |
| New `thread_id` on resume | Reuse the stored `thread_id` |
| Idempotency key generated inside the node | Derive from checkpointed state |
| Approval decided only by the resume value | Check the stored approval record |
| Unbounded retries on paid calls | Small `max_attempts` + budget guard |
