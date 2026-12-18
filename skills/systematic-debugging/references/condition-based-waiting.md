# Condition-Based Waiting

Flaky tests often guess at timing with fixed delays. They pass on a fast laptop and fail under load, in CI, or when run in parallel. Wait for the condition you actually care about, not a guess at how long it takes.

## When to use

- Tests contain `sleep`, `setTimeout`, `time.Sleep`, or fixed `waitForTimeout`
- Tests are flaky: pass sometimes, fail under load or in parallel
- Tests wait for async work (events, queues, goroutines, background jobs, DOM updates)

Do not use it when the test is about timing itself (debounce, throttle, rate limits). There, use a fake clock where possible, and document any real delay.

## Core pattern

```ts
// Before: guessing
await new Promise((r) => setTimeout(r, 50))
expect(getResult()).toBeDefined()

// After: waiting for the condition
await waitFor(() => getResult() !== undefined, 'result to be set')
expect(getResult()).toBeDefined()
```

## Implementation

```ts
export async function waitFor<T>(
  condition: () => T | undefined | null | false,
  description = 'condition',
  timeoutMs = 5000,
): Promise<T> {
  const start = Date.now()
  while (true) {
    const value = condition() // re-read every iteration; never cache state outside the loop
    if (value) return value
    if (Date.now() - start > timeoutMs) {
      throw new Error(`timeout waiting for ${description} after ${timeoutMs}ms`)
    }
    await new Promise((r) => setTimeout(r, 10))
  }
}
```

```go
func waitFor(t *testing.T, desc string, timeout time.Duration, cond func() bool) {
    t.Helper()
    deadline := time.Now().Add(timeout)
    for !cond() {
        if time.Now().After(deadline) {
            t.Fatalf("timeout waiting for %s after %s", desc, timeout)
        }
        time.Sleep(10 * time.Millisecond)
    }
}
```

Prefer built-in equivalents when available: Vitest `vi.waitFor`, Testing Library `waitFor`/`findBy*`, Playwright auto-waiting locators and `expect.poll`, testify `require.Eventually`. In Go, signaling beats polling: have the code under test expose a channel, callback, or `sync.WaitGroup` and `select` on it with a `time.After` timeout.

Domain helpers make tests clearer. Wrap the generic poller as `waitForEvent(bus, 'DONE')`, `waitForEventCount(bus, 'ITEM', 5)`, or `waitForEventMatch(bus, e => e.id === id)`, each returning the matched value so the test can assert on it.

## Quick patterns

| Scenario | Condition |
|----------|-----------|
| Event emitted | `() => events.find(e => e.type === 'DONE')` |
| State reached | `() => machine.state === 'ready'` |
| Count reached | `() => items.length >= 5` |
| File written | `() => existsSync(path)` |
| Compound | `() => obj.ready && obj.value > 10` |

## Common mistakes

| Mistake | Fix |
|---------|-----|
| Polling every 1ms | Poll about every 10ms; tight loops burn CPU and slow the code under test |
| No timeout | Always time out, with a message naming what was awaited |
| Cached state read once before the loop | Call the getter inside the loop |
| Timeout tuned to the fast machine | Generous ceiling (seconds); the poll returns early anyway |

## When a fixed delay is correct

Sometimes the behavior under test is time-based, e.g. a tool that emits output every 100ms and you need two ticks:

```ts
await waitForEvent(manager, 'TOOL_STARTED')   // first wait for the trigger condition
await new Promise((r) => setTimeout(r, 200))  // 2 ticks at 100ms - known interval, not a guess
```

Requirements: wait for the triggering condition first, base the delay on a known interval, and leave a comment explaining why. A fake clock (`vi.useFakeTimers()`, an injected `Clock` interface in Go) is usually better still.

## Result to expect

Replacing guessed delays with condition waits typically removes the flakiness and makes the suite faster, because tests continue as soon as the condition holds instead of always sleeping the worst case.
