---
name: e2e-testing
description: Playwright end-to-end testing - project layout, page objects, resilient locators, config, flaky-test fixes, artifacts, and CI. Use when writing or debugging browser E2E tests for any web frontend (Vue, React, etc.) or setting them up in CI.
---

# E2E Testing with Playwright

Stable, fast, maintainable browser tests that exercise real user flows.

## When to use

- Adding E2E coverage for critical user journeys (login, checkout, CRUD flows)
- Setting up Playwright in a project or CI pipeline
- Fixing flaky E2E tests
- For unit/component tests see `tdd-workflow`; for Vue component tests see `vue-patterns`

## What to cover

- E2E tests are expensive: cover the few critical journeys end to end, push edge cases down to unit/component tests.
- Each test is independent: own setup, own data, no ordering assumptions.
- Never run destructive or real-money flows against production; gate them on environment.

## Layout

```text
tests/e2e/
  auth/login.spec.ts
  features/search.spec.ts
  pages/          # page objects
  fixtures/       # custom fixtures, test data builders
playwright.config.ts
```

## Locators

Prefer, in order: `getByRole` > `getByLabel` / `getByPlaceholder` / `getByText` > `getByTestId`. Avoid CSS/XPath tied to layout or styling classes.

```ts
await page.getByRole("button", { name: "Save" }).click();
await page.getByLabel("Email").fill("user@example.com");
await page.getByTestId("item-card").first().click(); // when no accessible name exists
```

Add `data-testid` attributes in the app for elements with no stable role or text.

## Page Object Model

```ts
import { type Page, type Locator, expect } from "@playwright/test";

export class ItemsPage {
  readonly searchInput: Locator;
  readonly itemCards: Locator;

  constructor(readonly page: Page) {
    this.searchInput = page.getByRole("searchbox", { name: "Search items" });
    this.itemCards = page.getByTestId("item-card");
  }

  async goto() {
    await this.page.goto("/items");
    await expect(this.searchInput).toBeVisible();
  }

  async search(query: string) {
    const response = this.page.waitForResponse((r) => r.url().includes("/api/search") && r.ok());
    await this.searchInput.fill(query);
    await response; // register the wait before triggering the request
  }
}
```

Page objects expose intent-level actions and locators; keep assertions in tests (except readiness checks).

## Test structure

```ts
import { test, expect } from "@playwright/test";
import { ItemsPage } from "./pages/ItemsPage";

test.describe("Item search", () => {
  let items: ItemsPage;

  test.beforeEach(async ({ page }) => {
    items = new ItemsPage(page);
    await items.goto();
  });

  test("finds items by keyword", async () => {
    await items.search("test");
    await expect(items.itemCards.first()).toContainText(/test/i);
  });

  test("shows empty state", async ({ page }) => {
    await items.search("xyznonexistent123");
    await expect(page.getByText("No results")).toBeVisible();
    await expect(items.itemCards).toHaveCount(0);
  });
});
```

Use web-first assertions (`await expect(locator).toBeVisible()`, `toHaveText`, `toHaveCount`); they retry. Avoid `expect(await locator.count())`.

## Auth and test data

- Log in once in a setup project, save `storageState`, reuse it in other projects instead of logging in per test.
- Seed data through the API or fixtures, not through the UI.
- Mock unstable third-party calls with `page.route()`; keep your own backend real when possible.
- Use test credentials from the project's seed or example config, never real accounts.

## Configuration

```ts
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 2 : undefined,
  reporter: process.env.CI ? [["html", { open: "never" }], ["junit", { outputFile: "results.xml" }]] : "list",
  use: {
    baseURL: process.env.BASE_URL ?? "http://localhost:5173",
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    actionTimeout: 10_000,
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "firefox", use: { ...devices["Desktop Firefox"] } },
    { name: "webkit", use: { ...devices["Desktop Safari"] } },
  ],
  webServer: {
    command: "npm run dev", // or a preview build for CI
    url: "http://localhost:5173",
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
});
```

Adjust the port to the app's dev server (Vite defaults to 5173).

## Flaky tests

| Cause | Bad | Good |
|-------|-----|------|
| Fixed waits | `page.waitForTimeout(5000)` | Wait for a condition: `expect(locator).toBeVisible()` or `waitForResponse` |
| Racing a request | Start wait after the click | Create the `waitForResponse` promise before the action |
| Brittle selectors | `.btn-primary > span` | `getByRole("button", { name })` |
| Shared state | Tests depend on each other's data | Unique data per test, isolated contexts |
| Animations | Click mid-transition | Auto-waiting locator actions; disable animations in test builds |

Avoid `waitForLoadState("networkidle")` as a general sync point; it is slow and unreliable with polling or websockets.

Find flakiness: `npx playwright test path/to.spec.ts --repeat-each=10`.
Quarantine with a tracked issue, then fix:

```ts
test.fixme(true, "Flaky - issue #123");
test.skip(!!process.env.CI, "Flaky in CI - issue #123");
```

## Debugging and artifacts

```bash
npx playwright test --ui                 # interactive runner
npx playwright test --debug              # step through with inspector
npx playwright show-trace trace.zip      # inspect a failed run
npx playwright show-report               # HTML report
npx playwright codegen http://localhost:5173  # record locators
```

Traces (`trace: "on-first-retry"`) capture DOM snapshots, network, and console; they are the first thing to open for a CI failure. Screenshots: `await page.screenshot({ path, fullPage: true })` or `locator.screenshot()`.

## CI

```yaml
# .github/workflows/e2e.yml
jobs:
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20 }
      - run: npm ci
      - run: npx playwright install --with-deps
      - run: npx playwright test
      - uses: actions/upload-artifact@v4
        if: failure()
        with:
          name: playwright-report
          path: playwright-report/
          retention-days: 14
```

Shard large suites with `--shard=1/4` across a matrix.

## Reporting results

When summarizing a run, include: totals (passed / failed / flaky / skipped), and for each failure the spec file and line, the error, the trace or screenshot path, and a suspected cause (app bug vs test bug).

## Checklist

- [ ] Covers the critical journey, not every edge case
- [ ] Role/label/test-id locators; no layout-coupled CSS
- [ ] Web-first assertions; no fixed timeouts
- [ ] Independent tests with their own data
- [ ] Passes with `--repeat-each=5` locally
- [ ] Traces and reports uploaded on CI failure

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
