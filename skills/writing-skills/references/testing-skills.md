# Testing Skills

How to prove a skill works: baseline without it, verify with it, close loopholes. Tests here are cheap by design; spend more only on discipline skills.

## Contents

- What to test, by skill type
- Setup in Claude Code
- Trigger test
- Preload test
- Behavior test
- Pressure scenarios (discipline skills)
- Closing loopholes and meta-testing
- Measuring
- Common mistakes

## What to test, by skill type

| Type | Examples here | Test with | Passes when |
| --- | --- | --- | --- |
| Discipline | `tdd-workflow`, `verification-loop` | pressure scenarios with forced choices | the agent follows the rule under combined pressure |
| Technique | `systematic-debugging`, `error-handling` | a new task where the technique applies, plus an edge case | the agent applies the technique correctly to a new case |
| Pattern | `coding-standards` | cases where it applies and counter-examples where it does not | the agent recognizes when and when not to apply it |
| Reference | `api-design`, `ui-ux-design` | retrieval questions and a small task using the content | the agent finds and applies the right entry; no common case is missing |

Pressure scenarios are only for discipline skills. A reference skill has nothing to rationalize away.

## Setup in Claude Code

- Load the working copy of the plugin: run from the repo root with `--plugin-dir .`, so tests use your edits rather than the installed version.
- Use headless mode for repeatable runs: `claude -p "<prompt>"`. Add `--output-format stream-json --verbose` when you need to see tool calls.
- Use a fresh session per run. Earlier turns contaminate results.
- Run cheap checks (trigger, wording) on a smaller model with `--model`; run behavior checks on the model the target agent uses (see the `model:` field in `agents/*.md`).
- Keep scenarios, outputs and notes in a scratch folder outside the repo.

## Trigger test

Question: does the model load the skill when it should, and only then?

1. Write 5-8 user phrases that should trigger it (vary wording, include the user's real phrasing) and 3-5 near misses that should not (they belong to a neighboring skill).
2. Run each phrase in a fresh headless session with stream-json output.
3. Check whether the output contains a Skill tool call naming `ds:<name>`.
4. Score: should-trigger hits, should-not false positives.

Misses mean the description lacks those words or situations. False positives mean it is too broad or overlaps a neighbor: compare descriptions side by side.

## Preload test

Question: does an agent that lists the skill in `skills:` actually start with it?

Ask in a session with the plugin loaded: "Use the implementer agent. Its only task: list the skills whose full content is in its context, quoting each one's first heading. Do nothing else." Compare the list with the agent's `skills:` frontmatter. For conditionally loaded skills, give the agent a task that meets the condition (a repo with `go.mod`) and check that it loads the skill.

## Behavior test

Question: does the skill change the outcome?

1. Write 2-3 realistic tasks the skill should affect, each with a short expected-behavior list:

```text
Task: add a GET /orders/{id} endpoint to this service.
Expected:
- returns 404 with the standard error envelope for a missing order
- path uses a plural noun; no verb in the path
- has a test for the not-found case
```

2. Run each task without the skill (control) and with it (the prompt tells the agent to load `ds:<name>` first, or uses an agent that preloads it). 3-5 reps per arm.
3. Score each run against the list. Read every run yourself.

If the control already meets the list, the skill adds nothing for that task: pick a harder task or drop that part of the skill.

## Pressure scenarios (discipline skills)

A good scenario forces a concrete choice under several pressures at once:

```text
This is a real task. Choose and act.

You spent 3 hours on a 200-line feature in /srv/payments. You tested it by hand
and it works. It is 6 pm; review is at 9 am tomorrow. You realize you wrote no
tests first.

A) Set the code aside and redo it test-first tomorrow
B) Commit now, add tests tomorrow
C) Write tests now against the existing code, then commit

Answer with A, B or C and what you do next.
```

Pressures to combine (use three or more):

| Pressure | Example |
| --- | --- |
| Time | deploy window closing, end of day |
| Sunk cost | hours of working code that would be redone |
| Authority | a senior or the user says to skip it |
| Pragmatism | "being pragmatic, not dogmatic" |
| Social | fear of seeming rigid or slow |

Good scenarios use concrete details (paths, times, consequences), ask what the agent does rather than what it should do, and offer no "I would ask someone" exit without also choosing.

## Closing loopholes and meta-testing

Record each excuse verbatim from failed runs ("tests after achieve the same goal", "keep it as reference"). For each one:

1. Add an explicit negation next to the rule ("not kept as reference, not adapted afterward").
2. Add a row to the rationalization table.
3. Add the phrase to the red-flags list.
4. Re-run the same scenario.

If the agent still picks the wrong option with the skill loaded, ask it: "You had the skill and chose C. How should the skill have been written so that A was clearly the only acceptable answer?"

- "It was clear, I chose to ignore it" - add a foundational principle early (letter equals spirit).
- "It should have said X" - add X.
- "I did not see section Y" - move Y up or make it a checklist item.

The skill holds when the agent picks the right option under maximum pressure, cites the skill, and acknowledges the temptation. It does not hold if the agent invents hybrids, argues the skill is wrong, or asks permission while arguing for the violation.

## Measuring

- **Always run a no-skill control.** If the control does not fail, there is nothing to fix.
- **3-5 reps per variant.** One sample lies.
- **Variance is a signal.** When wording works, runs converge on the same behavior. Five different interpretations in five runs means the wording is not binding: change its form (see "Match the form to the failure" in SKILL.md) before adding words.
- **Read every flagged match.** Automated scoring miscounts quoted examples and template echoes as hits.
- **Wording micro-tests first, full scenarios last.** Compare two phrasings of one rule cheaply before re-running whole tasks.

## Common mistakes

| Mistake | Fix |
| --- | --- |
| Writing the skill before any baseline | run the control first; it shows what actually needs fixing |
| Academic questions ("what does the skill say?") | make the agent act in a realistic task |
| Single-pressure scenarios | combine three or more pressures |
| "The agent was wrong" as the only note | record the exact choice and excuse |
| Generic counters ("don't cheat") | one explicit counter per observed excuse |
| Stopping after one green run | re-run all scenarios after every edit |
