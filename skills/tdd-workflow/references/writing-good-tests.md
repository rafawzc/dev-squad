# Writing Good Tests

A test exists to catch a specific break. Two principles govern everything here:

1. Every test names the break it catches.
2. Every test exercises the real thing.

A test written first and watched failing against real code has already proven it can fail; it earns a mock only when the real dependency is slow or external.

## Principle 1: name the break

Before writing the test body, answer: what production change should make this test fail, and is that change a bug or a deliberate decision? A test earns its place by catching a wrong branch, missing side effect, wrong argument, boundary case, or broken contract.

**Derive expectations independently.** Use literals and hand-checked fixtures; table-driven tests with literal `want` values are the preferred shape. An expectation computed by the code under test (or its helpers) passes no matter what the code does.

```ts
// Bad: the same builder computes both sides - always true
const expected = buildSearchQuery({ tag: 'urgent' })
expect(buildSearchQuery({ tag: 'urgent' })).toBe(expected)

// Good: hand-derived literal
expect(buildSearchQuery({ tag: 'urgent' })).toBe('tag:"urgent"')
```

```go
// Good: literal wants in a table
{name: "urgent tag", in: Filter{Tag: "urgent"}, want: `tag:"urgent"`},
```

**No change detectors.** If only intentional decisions can fail a test (a constant's value, exact wording, private structure), it fires on every redesign and sleeps through bugs. Test the behavior that depends on the decision: not `MaxRetries == 5`, but "a failing call is retried 5 times and a 6th attempt never happens".

**Behavior, not text.** Asserting that a script or config contains an exact line proves only that the source is the source. Run it against controlled inputs and assert outputs, side effects, or exit codes.

**Your code, not the framework.** Test the contract your code makes at its boundaries: the route you register, the query you emit, the payload you produce. Asserting that the router calls a registered handler is the framework's test. When upstream behavior surprised you, write one narrow characterization test naming the assumption. Constructors, getters, constants, and trivial forwarding earn tests only when they validate, normalize, default, derive, or cause side effects; otherwise assert the first consumer-visible result that depends on them.

### Gate: before writing the test body

```
Name the production change that would make this test fail.
  Cannot name one            -> redesign around an observable behavior
  "The source text changed"  -> run the artifact and assert its effects
  Only intentional decisions -> change detector; test the dependent behavior
Is the expected value derived without the code under test?
  No -> replace it with a literal or hand-checked fixture
```

## Principle 2: exercise the real thing

**The mock earns no assertions.** An assertion on a mock passes when the mock is present and fails when it is absent; it says nothing about the component. Ask: "am I testing the behavior of a mock?"

```ts
// Good: real behavior
expect(screen.getByRole('navigation')).toBeInTheDocument()
// Bad: mock existence
expect(screen.getByTestId('sidebar-mock')).toBeInTheDocument()
```

**Mock at the right level.** Learn every side effect of the real method before replacing it. Mock the slow or external operation underneath and keep what the test depends on real. When unsure, run the test against the real implementation first and observe what actually needs to happen.

```ts
// Bad: the mock swallows the cache write that duplicate detection later reads
vi.mock('./catalog', () => ({ discoverAndCache: vi.fn().mockResolvedValue(undefined) }))
// Good: mock only the slow server startup; the cache write stays real
vi.mock('./server-manager')
```

**Make doubles specific.** When arguments, call counts, or ordering are part of the contract, assert them; a fake that accepts anything verifies nothing. Give each branch (success, error, malformed) its own fixture so the wrong branch cannot satisfy the expectation.

```go
type fakeMailer struct{ sent []Message }
func (f *fakeMailer) Send(_ context.Context, m Message) error { f.sent = append(f.sent, m); return nil }

// assert the contract, not just "was called"
if len(f.sent) != 1 || f.sent[0].To != "a@example.com" {
    t.Fatalf("sent = %+v, want one message to a@example.com", f.sent)
}
```

**Mirror real data completely.** Mock responses carry the full documented structure, not only the fields the test reads. Partial mocks pass while integration breaks when downstream code reads an omitted field.

**Production types carry production methods only.** Cleanup that only tests need belongs in test utilities, never as a `Destroy()`/`reset()` on the production type. Ask: is this called only from tests? Does this type own the resource's lifecycle?

**Prefer real components over complex mocks.** When mock setup outgrows the test logic, mocks lag behind the real API, or tests break whenever the mock changes, switch to an integration test with real components (in-memory DB, `httptest.Server`, test containers).

### Gate: before adding a mock or helper

```
List the real method's side effects; keep the ones the test depends on real.
Mock responses mirror the complete real structure.
A method only tests call lives in test utilities.
About to assert on the mock itself? Unmock it or delete the assertion.
```

## Ship only the tests the behavior needs

Tests ship with the implementation; that is what "complete" means. Trivial code and prose earn no tests, and a test written to satisfy process costs maintenance forever.

## The mutation check

Before finishing, mentally mutate the production code. At least one test should fail for each realistic mutation:

- Wrong constant or argument
- Wrong branch handler
- Missing state change or side effect
- Empty or default return
- Missing validation for zero, empty, nil, unauthorized, or malformed input

A mutation nothing catches marks the behavior as unprotected, or the test as tautological.

## Quick reference

| When you... | Do |
|-------------|----|
| Write any test | Name the break it catches: a bug, not a decision |
| Build an expected value | Derive it by hand, never with the code under test |
| Test a script or config | Run it and assert effects; never grep its text |
| Reach for a dependency test | Test your boundary contract, not their mechanics |
| Want to assert on a mocked element | Test the real component, or unmock it |
| Are about to mock a method | Learn its side effects; mock the slow/external level |
| Build a mock response | Mirror the real structure completely |
| Need cleanup only tests use | Put it in test utilities |
| Watch mock setup balloon | Switch to an integration test |
| Finish a test file | Run the mutation check |

## Warning signs

- Setup and assertion share the same object, guaranteeing equality
- The test can fail only through a panic, crash, or missing selector
- The test fails on every intentional change, never on accidental breakage
- Expected values hidden behind loops, builders, or helpers
- The test greps source text, or asserts a removed symbol stays removed
- The test would still pass if only the framework remained
- The test exists for coverage, checking no outcome or side effect
- An assertion checks a `*-mock` test ID, or fails only if the mock is removed
- A method is called only from test files
- Mock setup is more than half the test, or mocks added "just to be safe"
