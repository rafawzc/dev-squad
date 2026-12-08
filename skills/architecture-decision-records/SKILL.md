---
name: architecture-decision-records
description: Record architectural decisions as numbered ADR files in docs/adr/ with context, alternatives, and consequences. Use when the user says "record this decision" or "ADR this", picks between significant options (framework, database, pattern), or asks why the code is built a certain way.
---

# Architecture Decision Records

Capture significant decisions, and the reasons behind them, in short markdown files that live next to the code.

## When to use

- The user says "record this decision", "ADR this", or "write an ADR"
- A choice is made between significant alternatives: framework, library, database, architecture pattern, API style, auth strategy, deployment model
- Someone states "we decided to..." or "we're doing X instead of Y because..."
- Someone asks "why did we choose X?" (read existing ADRs)
- The planner or architect agent proposes an architectural change (suggest an ADR)
- The code-reviewer agent sees a PR introducing an architectural change without an ADR (flag it)

Do not write ADRs for trivial choices (naming, formatting, minor library swaps with no trade-off).

## Layout

```
docs/adr/
  README.md                       index
  template.md                     blank template
  0001-use-postgres.md
  0002-rest-over-graphql.md
```

File names: four-digit number, kebab-case title. Numbers are never reused.

## ADR template

```markdown
# ADR-NNNN: <Decision title>

**Date**: YYYY-MM-DD
**Status**: proposed | accepted | deprecated | superseded by ADR-NNNN
**Deciders**: <who>

## Context
<2-5 sentences: the problem, constraints, and forces at play.>

## Decision
<1-3 sentences, present tense: "We use X for Y.">

## Alternatives considered
### <Alternative A>
- Pros: ...
- Cons: ...
- Why not: <specific reason>

### <Alternative B>
- Pros / Cons / Why not

## Consequences
### Positive
- ...
### Negative
- ...
### Risks
- <risk> - <mitigation>
```

## Index format

```markdown
# Architecture Decision Records

| ADR | Title | Status | Date |
|-----|-------|--------|------|
| [0001](0001-use-postgres.md) | PostgreSQL as primary datastore | accepted | 2026-01-20 |
| [0002](0002-rest-over-graphql.md) | REST over GraphQL | accepted | 2026-02-01 |
```

## Workflow: writing a new ADR

1. **Initialize (first time only).** If `docs/adr/` doesn't exist, ask the user before creating it, `README.md` (index header), and `template.md`. Do not create files without consent.
2. **Identify the decision.** One decision per ADR. State it in one sentence.
3. **Gather context.** What problem triggered it? What constraints (time, team skill, cost, existing systems)?
4. **List alternatives.** At least one real alternative with a concrete reason it lost. "We just picked it" is not a rationale.
5. **State consequences honestly.** What gets easier, what gets harder, what could go wrong.
6. **Number it.** Scan `docs/adr/` for the highest number and increment.
7. **Confirm.** Show the draft to the user. Write `docs/adr/NNNN-title.md` only after approval; if declined, discard.
8. **Update the index** in `docs/adr/README.md`.
9. **If it supersedes an older ADR**, set the old one's status to `superseded by ADR-NNNN` and link both ways.

For a decision made in the past, use the original date if known and note that it was recorded retroactively.

## Workflow: answering "why did we choose X?"

1. If `docs/adr/` doesn't exist, say so and offer to start recording decisions.
2. Search the index (and file contents) for relevant entries.
3. Summarize the Context and Decision of matching ADRs, with links.
4. If nothing matches, say so and offer to record one now.

## Detecting decision moments

Explicit signals: "let's go with X", "we should use X instead of Y", "the trade-off is worth it because...".

Implicit signals (suggest an ADR; never auto-create):
- Two frameworks/libraries compared and one chosen
- Schema or data-model choice made with a stated rationale
- Architecture pattern chosen (monolith vs services, sync vs event-driven)
- Auth, encryption, or secret-management strategy decided
- Deployment or infrastructure selected after evaluation

## Lifecycle

```
proposed -> accepted -> deprecated
                     -> superseded by ADR-NNNN
```

- **proposed**: under discussion
- **accepted**: in effect
- **deprecated**: no longer relevant (feature removed)
- **superseded**: replaced; always link the replacement

Accepted ADRs are not rewritten. To change a decision, write a new ADR that supersedes it.

## Writing guidelines

Do:
- Be specific: "Use sqlc for queries", not "use a query tool"
- Record the why; it matters more than the what
- Keep it readable in two minutes; context under ~10 lines
- Use present tense for the decision
- Include rejected alternatives

Don't:
- Write essays or design docs (link to them instead)
- Omit trade-offs; every decision has negatives
- Let superseded ADRs go unmarked

## What's worth recording

| Category | Examples |
|---|---|
| Technology | Language, framework, database, cloud provider |
| Architecture | Module boundaries, monolith vs services, event-driven, caching |
| API | REST vs GraphQL vs gRPC, versioning, auth mechanism |
| Data | Schema strategy, normalization, migrations approach |
| Infrastructure | Deployment model, CI/CD, observability stack |
| Security | Auth strategy, encryption, secret management |
| Testing | Frameworks, coverage targets, E2E vs integration balance |
| Process | Branching strategy, release cadence |

Related: the architect agent produces decisions; the doc-writer agent can draft and maintain ADRs; see also blueprint and api-design.

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
