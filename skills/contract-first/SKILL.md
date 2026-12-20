---
name: contract-first
description: Keep a backend API and its frontend in sync through one machine-checked contract, using the FastAPI OpenAPI schema to generate TypeScript types and a typed client, with drift checks. Use when adding or changing endpoints a frontend consumes, or when front and back types disagree.
---

# Contract-First

One authoritative contract, generated types on the consumer side, a check that fails when they drift. Nobody hand-copies a response shape.

## When to use

- Adding, changing or removing an endpoint the frontend calls
- Frontend and backend disagree about a field, a status code or an error shape
- Planning parallel front and back work on the same feature
- For endpoint design itself, see `api-design`; for schemas on the backend, `fastapi-patterns`

## The contract

With FastAPI the contract is the OpenAPI document generated from the Pydantic request/response models and `response_model`s. Make it precise:

- Every route declares `response_model` and the non-2xx responses it can return (`responses={404: {"model": ErrorOut}, 409: {...}}`).
- Stable `operation_id`s (set `generate_unique_id_function` to `route.name` or explicit names) so generated client names don't churn.
- One shared error envelope model (`{"error": {"code", "message"}}`) used by every handler.
- Enums and constrained fields declared in models (they become enums/limits in the schema).

## Export and commit the schema

```python
# scripts/export_openapi.py
import json
from apps.api.main import create_app

print(json.dumps(create_app().openapi(), indent=2, sort_keys=True))
```

```bash
uv run python scripts/export_openapi.py > contracts/openapi.json
```

Commit `contracts/openapi.json`. Its diff in a PR is the contract change, reviewed explicitly.

## Generate consumer types

```bash
pnpm add -D openapi-typescript && pnpm add openapi-fetch
pnpm openapi-typescript ../../contracts/openapi.json -o lib/api/schema.d.ts
```

```ts
import createClient from "openapi-fetch";
import type { paths } from "./schema";

export const api = createClient<paths>({ baseUrl: process.env.API_URL });

const { data, error, response } = await api.GET("/api/v1/opportunities/{id}", {
  params: { path: { id } },
});
```

Paths, params, bodies and responses are type-checked; a renamed field breaks `tsc`, not production.

## Drift checks

- Backend test: export the schema and compare with the committed `contracts/openapi.json`; fail if different ("run the export script").
- Frontend: regenerate types in CI or a pre-commit step and fail on a diff; `pnpm typecheck` catches consumers of changed fields.
- MSW handlers and fixtures are typed from the same schema, so mocks can't drift from real responses.

## Change protocol

| Change | Compatible? | How |
|--------|-------------|-----|
| Add optional response field | Yes | Ship backend first |
| Add optional request field | Yes | Backend accepts before frontend sends |
| Add required request field | No | Add as optional → update consumers → make required |
| Remove/rename a field | No | Add new → migrate consumers → remove old |
| Change status code or error code | No | Treat as breaking; update consumers in the same change |

For a single-repo app where back and front deploy together, a breaking change is acceptable only when both sides change in the same commit and the drift checks pass.

## Parallel work

1. Agree the contract first: write/adjust the Pydantic models and route signatures (handlers can raise `NotImplementedError`), export the schema.
2. Frontend builds against generated types and MSW mocks.
3. Backend implements to the same models.
4. Integrate: E2E against the real API confirms both sides.

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| Hand-written TS interfaces for API data | Generated types |
| Routes without `response_model` | Declare it |
| Undocumented error responses | `responses=` with the error model |
| Schema not committed | Commit and diff it |
| Mocks with invented shapes | Type mocks from the schema |
