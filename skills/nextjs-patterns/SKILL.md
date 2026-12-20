---
name: nextjs-patterns
description: Next.js App Router with strict TypeScript, covering server vs client components, data fetching from a separate backend API, server actions, loading/empty/error states, auth via cookies, env handling and runtime validation. Use when building, reviewing or refactoring a Next.js or React frontend.
---

# Next.js Patterns

Server components by default, client components at the leaves, every screen with loading, empty and error states.

## When to use

- Creating pages, layouts, components or data fetching in a Next.js App Router project
- Deciding what runs on the server vs the client
- Calling a separate backend API from the frontend
- For visual and UX quality, see `ui-ux-design`; for tests, `react-testing` and `e2e-testing`; for API types, `contract-first`

## TypeScript baseline

- `"strict": true`, `"noUncheckedIndexedAccess": true`; no `any` (use `unknown` + narrowing).
- Types for API data come from the backend contract (generated), not hand-written guesses.
- Validate anything untrusted at runtime (form input, query params) with zod before using it.
- Discriminated unions for UI state: `{ status: "loading" } | { status: "error"; error: string } | { status: "ready"; data: T }`.

## Structure

```text
app/
  (auth)/login/page.tsx
  (dashboard)/layout.tsx          # checks session, renders nav
  (dashboard)/opportunities/
    page.tsx                      # server component: fetch + render
    loading.tsx                   # skeleton
    error.tsx                     # "use client" error boundary with retry
    [id]/page.tsx
components/                       # presentational, reusable
lib/api/                          # typed API client + generated schema
lib/auth.ts
```

## Server vs client

| Server component (default) | Client component (`"use client"`) |
|----------------------------|-----------------------------------|
| Fetching data, reading cookies, secrets | `useState`, effects, event handlers |
| Rendering lists and details | Forms with live validation, dialogs, charts, polling |
| Zero JS shipped | Keep small; push down to the leaves |

Pass serializable props from server to client components; never pass functions or secrets.

## Fetching from the backend API

```ts
// lib/api/server.ts (server-only)
import "server-only";
import { cookies } from "next/headers";

export async function apiGet<T>(path: string): Promise<T> {
  const res = await fetch(`${process.env.API_URL}${path}`, {
    headers: { cookie: (await cookies()).toString() },
    cache: "no-store",                 // operational data: always fresh
    signal: AbortSignal.timeout(10_000),
  });
  if (res.status === 401) redirect("/login");
  if (!res.ok) throw new ApiError(res.status, await res.text());
  return (await res.json()) as T;
}
```

- Server-side calls use the internal URL (`API_URL`); browser-side calls go through a same-origin route/proxy or `NEXT_PUBLIC_API_URL`.
- Only `NEXT_PUBLIC_*` variables reach the browser; never put secrets there.
- Choose caching on purpose: `no-store` for dashboards and approvals; `revalidate` only for slow-changing data.

## Mutations

Server actions or route handlers that call the backend, then `revalidatePath()`. For sensitive actions (approve, reject, publish), require an explicit confirmation step in the UI, disable the button while pending, and show the server's result; the backend still enforces permissions.

```tsx
"use client";
export function ApproveButton({ id }: { id: string }) {
  const [pending, startTransition] = useTransition();
  const [error, setError] = useState<string | null>(null);
  return (
    <>
      <button disabled={pending} onClick={() => startTransition(async () => {
        const r = await approveOpportunity(id);       // server action
        if (!r.ok) setError(r.error);
      })}>
        {pending ? "Aprovando..." : "Aprovar"}
      </button>
      {error && <p role="alert">{error}</p>}
    </>
  );
}
```

## Required states for every data view

- **Loading**: `loading.tsx` or `<Suspense fallback>` with a skeleton.
- **Empty**: explicit message and next action ("Nenhuma oportunidade ainda. Rode uma pesquisa.").
- **Error**: `error.tsx` with a retry (`reset()`), no stack traces shown.
- **Mock data**: if a screen shows sample data, label it visibly as sample; never present it as real.

## Auth

- Session cookie set by the backend (`HttpOnly`); the frontend never reads tokens in JS.
- Check the session in the dashboard `layout.tsx` (server) or `middleware.ts` and redirect to `/login`.
- Hiding a button is UX, not security: the API enforces permissions.

## Formatting for humans

Format money with `Intl.NumberFormat(locale, { style: "currency", currency })` and dates with `Intl.DateTimeFormat`, converting from UTC at render time.

## Performance

- Keep client bundles small: dynamic-import heavy client-only widgets (charts, editors).
- Avoid fetching in `useEffect` when a server component can fetch.
- Parallelize independent server fetches with `Promise.all`.

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| `"use client"` at the page root | Server page, client leaves |
| Hand-written API types drifting from the backend | Generated types (`contract-first`) |
| Secrets in `NEXT_PUBLIC_*` | Server-only env |
| Missing loading/empty/error states | All three per data view |
| `any` for API responses | Generated types + narrowing |
| Authorization only in the UI | Enforced by the API |
| Silent default caching of operational data | `cache: "no-store"` |
