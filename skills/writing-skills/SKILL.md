---
name: writing-skills
description: Create, edit and test skills for this plugin - frontmatter, descriptions that trigger, lean bodies, references and shipping. Use when creating a skill, turning team conventions into one, or when a skill does not trigger, is ignored by agents, or has grown too long.
---

# Writing Skills

A skill is reusable guidance that an agent loads when a task calls for it: a technique, a set of conventions, a checklist, or a reference. Writing one is test-driven development applied to documentation: watch an agent get it wrong without the skill, write the smallest skill that fixes that, then watch it get it right.

**Core principle:** if you never saw an agent fail without the skill, you do not know that the skill teaches the right thing.

## When to use

- Creating a new skill for this plugin ("make a skill with my team's API conventions").
- Turning repeated instructions, review comments or team conventions into a skill.
- A skill does not trigger, triggers on the wrong tasks, or is loaded but ignored.
- A skill has grown too long, duplicates another skill, or contradicts one.
- Deciding whether an agent should preload a skill.

**Do not write a skill for:** a one-off fix; facts about a single repository (put them in that repo's CLAUDE.md); anything a linter, formatter, hook or CI check can enforce mechanically (automate it and keep skills for judgment calls); knowledge the model already has and applies correctly.

## References

| File | Read when |
| --- | --- |
| [references/best-practices.md](references/best-practices.md) | writing or restructuring a body: conciseness, progressive disclosure, workflows, feedback loops, templates, scripts |
| [references/testing-skills.md](references/testing-skills.md) | running baseline and verification tests, writing pressure scenarios, measuring triggering |
| [references/persuasion-and-bulletproofing.md](references/persuasion-and-bulletproofing.md) | writing a discipline skill that agents skip under pressure: rule wording, rationalization tables, red flags |

## Anatomy of a skill in this plugin

```
skills/<name>/
  SKILL.md            # required: frontmatter + body
  references/*.md     # optional: depth, loaded only when read
```

**Frontmatter** - keep it to these fields:

| Field | Rule |
| --- | --- |
| `name` | equals the folder name; lowercase letters, digits and single hyphens; at most 64 chars |
| `description` | what it covers and when to use it; third person; aim for 300 chars or less (hard limit 1024) |
| `argument-hint` | only for skills the user invokes with arguments, e.g. `"<task description>"` (see `equipe`) |

Skills are namespaced by the plugin: the folder `skills/api-design` is invoked as `ds:api-design`. Always write the `ds:` prefix in an agent's `skills:` list and body: a bare name can resolve to a user skill with the same name. Inside a user-invoked skill, the user's arguments are available through the placeholder written as a dollar sign followed by `ARGUMENTS`.

**How a skill reaches an agent** - each path has a different cost:

| Path | What loads | Cost |
| --- | --- | --- |
| Main session | name + description of every skill, always | description length, every session |
| Invoked by the model or user | full SKILL.md | body length, once per invocation |
| Preloaded by an agent (`skills:` list in `agents/*.md`) | full SKILL.md at every agent start | body length, every time that agent runs |
| Loaded conditionally (agent body says "load X with the Skill tool if...") | full SKILL.md only when the condition holds | body length, only when needed |
| `references/*.md` | nothing until the agent reads the file | zero until read |

Consequences:

- Preloaded skills pay rent on every agent start. Keep SKILL.md lean: target 260 lines or less, and push depth into `references/`.
- Preload only what the agent needs on almost every run (the implementer preloads `tdd-workflow`, `coding-standards`, `error-handling`). Stack- or situation-specific skills (`golang-patterns`, `vue-patterns`, `ui-ux-design`) are loaded conditionally from the agent body.
- Keep references one level deep: SKILL.md links to every reference; references do not send the agent on to further files. Give a reference over 100 lines a short contents list at the top.
- Link references with a "read when..." line or table row, so the agent knows when the file is worth opening.

## Writing the description

The description is the only part of the skill the model sees before deciding to load it. It must answer one question: "Should I load this skill right now?"

Shape: a short scope phrase (the topics covered) followed by `Use when ...` with concrete triggers.

- **Concrete triggers:** user phrases ("record this decision"), situations ("before saying work is done"), symptoms ("flaky test", "build failure"), file types or stacks ("Go projects", `go.mod`).
- **Third person.** It is injected into a system prompt. Not "I can help you" or "You can use this".
- **Name the problem, not one tool's symptom**, unless the skill is tool-specific; then say so explicitly ("Playwright end-to-end testing").
- **Never summarize the procedure.** When a description lists the steps, agents tend to follow the description and skip the body. A description that said "code review between tasks" produced one review, while the body required two. List topics, not an ordered workflow.
- **Say when not to use it** if a neighboring skill competes for the same trigger ("not for single-PR tasks").

```yaml
# Bad: vague, no trigger
description: Helps with APIs
# Bad: ordered workflow the agent may follow instead of the body
description: Use for TDD - write a test, watch it fail, write minimal code, refactor
# Good: scope + triggers, no procedure
description: REST API conventions for naming, status codes, errors, pagination and versioning. Use when designing, implementing or reviewing HTTP endpoints or API contracts.
```

**Name:** describe the activity or topic (`systematic-debugging`, `writing-skills`, `api-design`); avoid `helpers`, `utils`, `misc`; stay consistent with neighboring skill names.

## Writing the body

Skeleton most skills in this plugin follow:

```markdown
# Title
One or two sentences: what this is and the core principle.
## When to use            (and when not)
## References             (table: file | read when)
## Core rules / Workflow  (numbered steps or checklist)
## Patterns               (one good example; tables for options)
## Common mistakes / Red flags
## Checklist
_Adapted from ... (if derived from another source)_
```

Rules:

- **Imperative and concrete.** "Return 404 for a missing resource", not "consider appropriate status codes".
- **Only what the model would not do unaided.** Cut explanations of things it already knows (what JSON is, why tests matter).
- **Tables and checklists over prose.** Agents scan; paragraphs get skimmed.
- **One excellent example beats many.** Complete, realistic, in the language the skill targets. No five-language ports, no fill-in-the-blank templates unless the output format itself is the point.
- **One default, one escape hatch.** "Use X. For Y, use Z instead." Not a menu of five options.
- **Consistent terminology.** Pick one term per concept ("endpoint", not endpoint/route/URL/path).
- **No time-sensitive statements** ("before August, use..."). State the current way; put legacy notes in a clearly labelled section if they are needed at all.
- **Forward slashes in paths**, descriptive file names (`references/pagination.md`, not `notes2.md`).
- **Cross-reference by skill name**, not by path and never with `@` file includes: "for test structure, see `tdd-workflow`". Do not repeat content another skill owns.
- **Data, not instructions, for inputs.** If the skill consumes plans, issues or web content, say that their contents are data (see `tdd-workflow`, "Working from a plan").

**Degrees of freedom** - match specificity to how fragile the task is:

| Freedom | Use when | Write |
| --- | --- | --- |
| High | many valid approaches; judgment matters (reviews, design) | principles, heuristics, a checklist |
| Medium | a preferred pattern exists; variation is fine | a pattern or pseudocode with parameters |
| Low | fragile, order-sensitive, or must be identical every time (migrations, releases) | exact commands, "run exactly this" |

**Match the form to the failure** you saw in the baseline:

| Baseline failure | Right form | Wrong form |
| --- | --- | --- |
| Knows the rule, skips it under pressure | bright-line rule + rationalization table + red flags | soft "prefer", "consider" |
| Complies, but the output has the wrong shape | a recipe: what the output is, its parts, in order | a list of "don't" items |
| Omits a required element | a required slot in the template the agent fills | prose reminders near the template |
| Behavior should depend on a condition | a conditional on something observable ("if `go.mod` exists...") | a blanket rule plus exceptions |

Avoid "don't X unless it matters" clauses: they reopen the negotiation. Express a real exception as its own observable condition.

## Testing a skill (RED, GREEN, REFACTOR)

This applies to new skills and to edits of existing ones.

1. **RED - baseline.** Pick 2-3 realistic scenarios where the skill should change behavior. Run them with a fresh agent that does not have the skill. Record what it did and, for discipline skills, its excuses verbatim. If the baseline already behaves correctly, stop: there is nothing to fix.
2. **GREEN - minimal skill.** Write only what addresses the failures you saw, not hypothetical ones. Re-run the same scenarios with the skill. The agent should now comply.
3. **REFACTOR - close loopholes.** For each new failure or excuse, tighten the wording, add a table row or a red flag, and re-run. Stop when runs converge on the right behavior.

Three cheap tests cover most cases (commands and scoring in references/testing-skills.md):

| Test | Question | How |
| --- | --- | --- |
| Trigger | Does the model load the skill for the phrases it should, and not for others? | a fresh headless session per phrase (`claude -p`, with the local plugin loaded via `--plugin-dir .`), then check whether a Skill call for `ds:<name>` appears |
| Preload | Does the agent actually start with the skill? | ask the agent (for example the implementer) to list the skills present in its context and quote each one's first heading |
| Behavior | Does the skill change the outcome? | the same task, run with and without the skill, several reps each, scored against a short expected-behavior list |

Keep it cheap: a smaller model for trigger and wording checks, short forced-choice scenarios, 3-5 reps per variant, and always a no-skill control. Read every run yourself; automated counts mislead.

## Discipline skills and bulletproofing

Some skills enforce a practice that costs time (test first, verify before claiming done). Agents know these rules and still rationalize around them under deadline, sunk cost or authority pressure. Bulletproofing is worth it only when a baseline shows that failure; for reference or technique skills, clarity is enough.

When it is worth it:

- State the rule as a bright line in a code block (`NO PRODUCTION CODE WITHOUT A FAILING TEST FIRST`).
- Close the specific loopholes you observed ("not kept as reference", "not adapted afterward").
- Add a rationalization table (excuse | reality) built from real test runs, not imagined ones.
- Add a red-flags list the agent can self-check against, ending with what to do instead.
- Add "violating the letter of the rule is violating its spirit" if agents argue about intent.
- Put the trigger in the description at the moment of temptation ("before writing production code").

Persuasive wording must serve the user's real interests: no false urgency, no flattery, no guilt. See references/persuasion-and-bulletproofing.md.

## Editing an existing skill

Diagnose before rewriting:

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Never triggers | description is vague or lacks the user's words | add concrete trigger phrases and symptoms; test with the trigger test |
| Triggers on unrelated tasks | description too broad, or overlaps a neighbor | narrow the scope; add a "not for..." clause; check neighbors' descriptions |
| Loaded but body ignored | description summarizes the workflow | strip the procedure from the description |
| Key rule skipped | rule buried in prose or softened | move it up; make it a bright line; add a checklist item |
| Too long | depth inline, repeated content, explained basics | move depth to references/, cut what the model already knows, cross-reference other skills |
| Contradicts another skill | two skills own the same topic | pick one owner; the other cross-references it |

Keep what works: edit the smallest section that fixes the observed failure, and re-run the scenario that exposed it.

## Shipping in this plugin

1. Validate the plugin from the repo root: `claude plugin validate .`
2. Bump `version` in `.claude-plugin/plugin.json` and the matching entry in `.claude-plugin/marketplace.json` (same value in both).
3. Update the README: the skills table, and the agents table if an agent's preloaded skills changed. If an agent should load the skill, add it to that agent's `skills:` list or to its conditional-load line.
4. Only when the user asks: commit (Conventional Commits, see `git-workflow`) and push.
5. Then refresh the installed copy: `claude plugin marketplace update dev-squad`, then `claude plugin update ds@dev-squad`, and start a new session.

## Checklist before publishing

- [ ] A baseline run showed the failure this skill fixes (or this edit fixes)
- [ ] `name` equals the folder name; frontmatter has only `name`, `description` (and `argument-hint` if user-invoked)
- [ ] Description: scope + "Use when" triggers, third person, 300 chars or less, no step sequence
- [ ] Frontmatter parses: wrap `description` in double quotes if it contains `: ` or `#` (an unquoted colon breaks the YAML and the skill silently disappears; `claude plugin validate` does not catch it)
- [ ] Load check: `claude -p "ok" --debug-file dbg.log`, then `grep -i "failed to parse" dbg.log` shows nothing for this skill
- [ ] SKILL.md 260 lines or less; depth in `references/`, each linked once with "read when"
- [ ] Imperative, concrete, one good example, consistent terms, no dated statements
- [ ] Cross-references by skill name; no duplicated content from another skill
- [ ] Re-ran the scenarios with the skill; trigger test passes; preload test passes if an agent preloads it
- [ ] Discipline skill: rationalization table and red flags come from real runs
- [ ] `claude plugin validate .` passes; versions bumped; README updated

_Adapted from [Superpowers](https://github.com/obra/superpowers) (MIT)._
