---
name: brainstorming
description: Turn a vague request into an approved design before any code - read the context, ask one question at a time, propose 2-3 approaches with trade-offs, play the design back in sections, and write a short spec. Use when a feature, change, or project is underspecified, before planning.
---

# Brainstorming

Find out what the user actually wants, and why, before anything gets built. Your picture of what they want is usually thinner than it feels. When you understand the why, you make the hundred unmentioned decisions the way they would have.

Run by whoever talks to the user (in the squad: the lead, not the planner - subagents can't ask the user questions). Output: an approved design (spec) that the planner turns into a plan with blueprint.

## First: what do you actually know?

Before replying, sort the request:

| Situation | Do |
|-----------|----|
| Everything that matters is in the request ("rename this field", "make the button primary") | Skip this skill. Do it and say what you did. |
| Small standalone thing (one script, one file) where every gap has an obvious default | Build it; list the defaults you chose. |
| The whole change fits in a message (the actual lines to add or edit) | Show the change, say why this way, ask for a yes. The change is the design; no spec or plan. |
| Something non-trivial is missing (goal, users, scope, behavior, constraints) | Run this skill. |

If the user says "skip the questions" or "just build it", stop here: state any significant choice (language, framework, storage) in one line and proceed through the normal workflow.

## The flow

1. **Look before you ask.** Read what they pointed at, then the code it connects to, until you can explain how the relevant parts work today and what this change would touch. Never ask what the repo, docs, or earlier conversation already answer, and don't reopen settled decisions (see codebase-onboarding, search-first).
2. **First message.** Play the request back in your own words (what, for whom, why), add what you found that bears on it, flag any constraint, conflict, or cheaper path that changes the request, then ask the one question that would most change what gets built.
3. **Questions, one at a time,** until you understand purpose, users, constraints, and success criteria.
4. **Lay out 2-3 approaches** in a message of their own, with trade-offs and your recommendation. The user picks.
5. **Play the design back in sections** (200-300 words each); confirm each before moving on.
6. **Size the work and write the spec** (short or full).
7. **Get approval of the spec,** then hand it to blueprint (planner). Nothing else comes next.

If nothing is open after step 1 and there is one sensible way, steps 2-5 collapse into one message: the approach, a line on why the alternatives don't fit, the design in a few lines, and a request for approval.

## Asking questions

Ask only when the answer would change what gets built and neither the request nor the project answers it. Otherwise make the call, state it with your reason, and let them correct it. Process decisions (where files go, how to write it up, what to read next) are always yours: do them and say so.

- **One question per message.** If a topic needs more, split it.
- **Say why you are asking**: what the answer changes. "If this is for internal admins only, I'd skip pagination and i18n; a public page needs both. Who will use it?"
- **Open questions first.** Until you know the why, ask them to describe it in their words; offered options steer.
- **Then concrete choices.** Once the why is known, name the options, the trade-off of each, and which you'd pick. When they say "you decide", propose something concrete.
- **Build on their last answer** or on something you found, so each question surfaces a consequence they may have missed: "Orders can be edited until shipped. If a discount code expires between creation and edit, does the order keep it?"
- **Match their vocabulary.** If they talk about screens and outcomes, they are handing you the how: make the technical calls and state each in a line. If they raise the how, give options with your pick.
- **Recon.** When looking further would help (deeper in the code, the data, docs of a library), go look and report what you found.

### Ground to cover (territory, not a script)

- What it is and who it is for; why now; what success looks like
- Goals, non-goals, and anti-goals (what would make it a failure even if it "works")
- Current state: what exists, what was tried, what must not break
- Constraints: performance, security, compatibility, deadlines, team skills
- Data: what is stored, who owns it, migrations
- Errors and edge cases: empty, huge, concurrent, offline, unauthorized
- UX: what the user sees and does, states (loading, empty, error, success), accessibility (see ui-ux-design)
- How it will be tested and verified

## Proposing approaches

Generate several real alternatives, drop the weak ones (those that fight the why or that the existing code rules out), and sketch the 2-3 that remain concretely, grounded in what the project already uses.

```
Approach A - server-side filtering in the existing /orders endpoint (recommended)
  + one source of truth, works with pagination, no new infra
  - needs a composite index on (status, created_at)
Approach B - client-side filtering in the Vue table
  + no backend change, ships today
  - breaks past ~2k rows; filter state lost on refresh
Approach C - search service (Meilisearch/OpenSearch)
  + full-text and facets later
  - new infra to run and sync; overkill for 3 filters
I'd go with A: it matches how /users already filters and scales with the data.
```

Recommend one and say why. When there is truly one sensible way, say so and why the others don't fit. Apply YAGNI ruthlessly: cut features the goal doesn't need.

## Playing the design back

As soon as you understand one part, describe it back in 200-300 words, then ask what's wrong or missing before the next part. Typical sections: purpose and users; behavior and UX flow; architecture and components; data model and API; error handling; testing.

- Only what they said goes in as theirs. Anything you filled in is marked as your proposal, with a reason.
- For anything they will look at (a screen, a CLI output, an email), add a short text sketch:

```
Orders  [Status: Any v] [From: ____] [To: ____]  (Clear)
------------------------------------------------------
#1042  Ada L.   Shipped   2026-12-01   120.00 USD
(empty state) No orders match these filters. [Clear filters]
```

- Design for isolation: units with one purpose, clear interfaces, testable on their own. In existing code, follow its patterns; include targeted refactors only where they serve this change.

## Size the work

| Size | Spec |
|------|------|
| Change shown whole | None; the shown change is the design |
| Small change | Short spec: what you covered, a line or two per heading |
| Project | Full spec (template below) |

If it grows mid-conversation, say so and step up a size. If it is really several independent projects, say so, agree on an order, and brainstorm one at a time; each gets its own spec and plan.

## The spec

Write a plain document a capable engineer could plan from without going back to the user. Save it where the caller says (inside the squad: `.ds/spec.md`); otherwise where the project keeps docs (default `docs/specs/YYYY-MM-DD-<topic>-design.md`; the user's preference wins). Commit it only if the user wants specs committed, and then only by its path so nothing else staged goes in: `git add -- <path> && git commit -m "docs(spec): <topic> design" -- <path>`.

```markdown
# <Topic> - Design

## Intent
<What and why, for whom. Success criteria, observable.>

## Goals / Non-goals / Anti-goals

## Constraints
<Versions, performance budgets, compatibility, security, deadlines.>

## Approaches considered
<2-3 options, trade-offs, the one chosen and why.>

## Design
<Components and responsibilities, data model, API/contract,
UX flow and states, error handling, security notes.>

## Testing
<What proves it works: key unit/integration/E2E cases, edge cases.>

## Decisions
<Each decision, marked "user" or "our call (reason)".>

## Open questions / left to the implementer
```

**Self-check before handing it over**: read it as the engineer who will plan from it.

- Placeholders, "TBD", vague lines ("handle errors properly")? Fill them or list them as open questions.
- Contradictions between sections? Fix them.
- Ambiguity: could a requirement be read two ways? Pick one and say so.
- Scope: is this one plan, or several?

Sort the remaining gaps: answered by the conversation or code (write the answer in), minor (decide it, mark it "our call"), or only the user can answer and it changes what gets built (ask, in one message, most important first). Then hand over the spec with the list of calls you made.

## Gate

Nothing gets built until the user approves the design (the change itself, the short spec, or the full spec). Building includes writing product code, scaffolding, installing dependencies, and starting implementation. Reading and exploring are fine.

Exceptions: the user opts out of the questions; or the user approves a throwaway **spike** to learn something (no tests, no plan, labeled throwaway; keeping it is a new request that comes back through this gate).

After approval the next step is planning with blueprint.

## Red flags

| Thought | Reality |
|---------|---------|
| "I'll offer a menu of what they might want" | Options steer. Ask them to describe it first. |
| "I'll fill in sensible defaults" | Fine, but say them out loud; an unspoken default can't be rejected. |
| "They might need more than they asked for" | Note it in one line; build what they asked. |
| "I'll ask three things at once to save time" | One question per message; bundled questions get half-answered. |
| "I've got enough, I'll write the spec" | Lay out the approaches first, in their own message. |
| "They said 'sounds good' to the idea" | Approval covers what they saw. An unwritten spec isn't approved. |
| "The spike works, I'll keep building on it" | Keeping it is a new request. Back through the gate. |
| "This is too simple to need a design" | Then the design is one message long. Show it and get the yes. |

_Adapted from [Superpowers](https://github.com/obra/superpowers) (MIT)._
