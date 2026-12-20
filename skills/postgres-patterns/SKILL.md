---
name: postgres-patterns
description: PostgreSQL schema and query patterns with SQLAlchemy 2.0, covering keys, constraints, indexes, UTC timestamps, JSONB, money, state columns, idempotent upserts, transactions and N+1 avoidance. Use when designing tables, writing queries or repositories, or reviewing database code.
---

# PostgreSQL Patterns

The database enforces what must always be true. Application checks are a convenience; constraints are the guarantee.

## When to use

- Designing tables, relationships, indexes or constraints
- Writing SQLAlchemy models, repositories or raw SQL
- Making ingestion or webhook handling idempotent
- For schema changes over time, see `database-migrations`

## Types cheat sheet

| Data | Type |
|------|------|
| IDs | `uuid` (generated in app with `uuid4`/`uuid7`, or `gen_random_uuid()`) or `bigint generated always as identity` |
| Timestamps | `timestamptz`, always UTC, `server_default=func.now()` |
| Money / cost | `numeric(12, 6)` for per-call costs, `numeric(12, 2)` for prices; never `float` |
| Short text with a limit | `text` + `CHECK (char_length(x) <= n)` or `varchar(n)` |
| Enumerated states | `text` + `CHECK (status IN (...))` (easier to migrate than native `ENUM`) |
| Flexible payloads | `jsonb` (raw external payloads, metadata); not for fields you filter or join on often |
| Hashes / natural keys | `text` with a `UNIQUE` constraint |

## SQLAlchemy 2.0 model

```python
class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True), Decimal: Numeric(12, 6)}

class MarketSignal(Base):
    __tablename__ = "market_signals"
    __table_args__ = (
        UniqueConstraint("source_id", "content_hash", name="uq_market_signals_source_hash"),
        CheckConstraint("reliability BETWEEN 0 AND 1", name="ck_market_signals_reliability"),
        Index("ix_market_signals_opportunity_collected", "opportunity_id", "collected_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    source_id: Mapped[UUID] = mapped_column(ForeignKey("sources.id", ondelete="RESTRICT"))
    opportunity_id: Mapped[UUID | None] = mapped_column(ForeignKey("opportunities.id"))
    url: Mapped[str]
    content_hash: Mapped[str] = mapped_column(String(64))
    reliability: Mapped[float]
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    collected_at: Mapped[datetime] = mapped_column(server_default=func.now())
```

- Name constraints explicitly (Alembic autogenerate and error messages depend on it); set a `naming_convention` on `MetaData`.
- Every foreign key column gets an index (Postgres does not create one automatically).
- `ondelete="RESTRICT"` for history (approvals, audit logs, usage); `CASCADE` only for true child rows.

## Indexes

| Query shape | Index |
|-------------|-------|
| `WHERE a = ? AND b > ?` | Composite `(a, b)`: equality columns first, then range |
| `WHERE status = 'pending'` on a big table | Partial index `WHERE status = 'pending'` |
| `ORDER BY created_at DESC LIMIT n` | Index on `(created_at)` or `(filter_col, created_at)` |
| `jsonb @> '{...}'` | GIN on the jsonb column |
| Case-insensitive lookup | Expression index on `lower(col)` |

Check with `EXPLAIN (ANALYZE, BUFFERS)` before adding indexes on guesswork; every index slows writes.

## Idempotent writes

```python
stmt = (
    insert(MarketSignal)
    .values(rows)
    .on_conflict_do_nothing(constraint="uq_market_signals_source_hash")
    .returning(MarketSignal.id)
)
inserted_ids = (await session.execute(stmt)).scalars().all()
```

- Webhooks: store the provider's event ID under a `UNIQUE` constraint; process only when the insert succeeds.
- Use `on_conflict_do_update` only when the newer row should win, and say which fields.

## State columns

- Store the state as a checked `text` column, validate transitions in a domain service, and update with a guard so concurrent writers can't skip states:

```sql
UPDATE opportunities SET status = 'approved', updated_at = now()
WHERE id = :id AND status = 'awaiting_approval'
RETURNING id;
```

  Zero rows returned means the transition was invalid or lost a race: raise, don't ignore.
- Keep history in an append-only table (`approvals`, `audit_logs`, `*_scores`); never overwrite it.

## Transactions and locking

- One transaction per unit of work, owned by the service. Keep them short; never hold one open across an LLM or HTTP call.
- `SELECT ... FOR UPDATE SKIP LOCKED` to claim queued work from multiple workers.
- Default isolation (READ COMMITTED) plus guarded updates covers most cases; use `SERIALIZABLE` only with retry logic.

## Queries

- Avoid N+1: `selectinload()` for collections, `joinedload()` for many-to-one; or write the join.
- Paginate with keyset (`WHERE (created_at, id) < (:c, :i) ORDER BY created_at DESC, id DESC LIMIT n`) for large tables; offset is fine for small admin lists.
- Select only needed columns for list views.
- Always bind parameters; never format SQL strings with user or LLM data.

## Aggregates for dashboards

Compute money metrics in SQL with `numeric` and explicit UTC boundaries (`created_at >= :start AND created_at < :end`). For heavy repeated aggregates, use a materialized view or summary table refreshed by a job.

## Operations

- Connection pool sized for the process count (`pool_size`, `max_overflow`); `pool_pre_ping=True`.
- Set `statement_timeout` for app roles; the app role is not a superuser.
- Back up with `pg_dump` on a schedule and test restore periodically.

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| `timestamp` without time zone | `timestamptz` |
| `float` for money | `numeric` |
| Uniqueness only checked in code | `UNIQUE` constraint |
| FK without index | Add the index |
| Status updated without guard | `WHERE status = :expected` + check rowcount |
| Deleting history rows | Append-only tables, soft states |
| Transaction open during network I/O | Commit before the call, record the outcome after |
