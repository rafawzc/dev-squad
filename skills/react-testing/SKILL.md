---
name: react-testing
description: Component and hook testing for React and Next.js with Vitest, React Testing Library, user-event and MSW, covering query priority, async UI, network mocking and the line between component tests and Playwright E2E. Use when writing or fixing tests for React components, hooks or pages.
---

# React Testing

Test what the user sees and does. Query by role and text, interact with `userEvent`, mock the network, not the components.

## When to use

- Writing or fixing tests for React components, hooks or client-side logic
- Deciding whether a behavior needs a component test or an E2E test
- For full browser flows, see `e2e-testing`; for the TDD loop, `tdd-workflow`

## Setup (Vitest)

```ts
// vitest.config.ts
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  test: { environment: "jsdom", setupFiles: ["./vitest.setup.ts"], globals: true },
});
```

```ts
// vitest.setup.ts
import "@testing-library/jest-dom/vitest";
import { afterAll, afterEach, beforeAll } from "vitest";
import { server } from "./test/msw/server";

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
```

Add `"test": "vitest run"` and `"typecheck": "tsc --noEmit"` to `package.json`.

## Query priority

1. `getByRole("button", { name: /aprovar/i })`
2. `getByLabelText`, `getByPlaceholderText`
3. `getByText`
4. `getByTestId` only when nothing semantic exists

If you can't find an element by role or label, the component likely has an accessibility problem: fix the markup.

## Interactions

```tsx
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

test("shows an error when approval fails", async () => {
  server.use(http.post("*/opportunities/:id/approve", () => HttpResponse.json(
    { error: { code: "invalid_transition", message: "Já aprovada" } }, { status: 409 },
  )));
  const user = userEvent.setup();
  render(<ApproveButton id="op-1" />);

  await user.click(screen.getByRole("button", { name: /aprovar/i }));

  expect(await screen.findByRole("alert")).toHaveTextContent("Já aprovada");
});
```

- `userEvent.setup()` per test; `await` every interaction.
- `findBy*` for things that appear asynchronously; `queryBy*` to assert absence.
- No arbitrary `setTimeout` waits; use `findBy*` or `waitFor` with an assertion inside.

## Network mocking with MSW

- Default handlers in `test/msw/handlers.ts` return realistic shapes typed from the generated API schema.
- Override per test with `server.use(...)` for errors, empty lists and slow responses.
- `onUnhandledRequest: "error"` so an unmocked call fails the test instead of hitting a real API.

## What to cover per component

- Renders data correctly (happy path)
- Loading, empty and error states
- User interactions and their outcomes (including disabled/pending states)
- Accessibility basics: labelled controls, `role="alert"` for errors

## Server components and server actions

React Testing Library renders client components. For async server components, test the data-shaping functions they call as plain units, and cover the rendered page in Playwright. Test server actions as functions with the backend mocked.

## Component test vs E2E

| Component test | Playwright E2E |
|----------------|----------------|
| One component's states and interactions | A user journey across pages (login → review → approve) |
| Network mocked with MSW | Real frontend + API (test database) |
| Fast, many | Slow, few, critical paths only |

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| Testing state variables or implementation | Assert on what's rendered |
| `container.querySelector` | Role/label queries |
| `fireEvent` for user flows | `userEvent` |
| Mocking child components | Render them; mock the network |
| Snapshot tests as the main assertion | Explicit expectations |
| Real API calls from unit tests | MSW with `onUnhandledRequest: "error"` |
