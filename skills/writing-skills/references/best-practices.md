# Skill Authoring Best Practices

Condensed from Anthropic's skill authoring guidance, adapted to this plugin.

## Contents

- Conciseness; progressive disclosure
- Workflows and checklists; feedback loops
- Templates and examples; conditional workflows
- Skills that ship scripts
- Iterating with two agents; observing how agents use a skill
- Quality checklist

## Conciseness

The context window is shared with the system prompt, the conversation, other skills and the task. Assume the model is already capable; add only what it lacks. For each paragraph ask:

- Does the agent need this, or does it already know it?
- Does this line justify its token cost, given that preloaded skills load on every agent start?

Bad (explains the obvious):

```markdown
PDF files are a common format that contains text and images. To extract text
you need a library. There are many libraries, but we recommend pdfplumber...
```

Good:

```markdown
Extract text with pdfplumber: `pdfplumber.open(path).pages[0].extract_text()`.
```

Other cuts: point to `--help` instead of documenting every flag; cross-reference another skill instead of repeating its workflow; one compact example instead of three.

## Progressive disclosure

SKILL.md is the overview and table of contents; references hold depth.

| Pattern | Use when | Shape |
| --- | --- | --- |
| Guide + references | a core workflow plus advanced topics | SKILL.md quick start; "Advanced: see references/advanced.md" |
| By domain | independent areas that rarely load together | `references/finance.md`, `references/sales.md`; the agent reads only one |
| Conditional details | a common path and rare paths | common path inline; "For tracked changes, read references/redlining.md" |

Rules:

- Link every reference directly from SKILL.md (one level deep). Agents may only skim a file reached through another file.
- Start any reference over 100 lines with a contents list, so a partial read still shows the scope.
- Name files by content (`form-validation.md`, not `doc2.md`); use forward slashes.
- Say whether a bundled file is to be read ("see `analyze.py` for the algorithm") or run ("run `python scripts/analyze.py`").

## Workflows and checklists

Break multi-step tasks into numbered steps. For long or error-prone workflows, give a checklist the agent copies into its response and ticks off:

```markdown
Copy this checklist and track progress:
- [ ] 1. Read all source documents
- [ ] 2. Identify key themes
- [ ] 3. Cross-check claims against sources
- [ ] 4. Write the summary with citations
```

A visible checklist makes skipped steps obvious to both the agent and the user.

## Feedback loops

The strongest quality pattern: run a validator, fix, repeat until it passes.

```markdown
1. Make the edit.
2. Validate immediately: `<project lint/type-check/test command>`
3. If it fails: read the error, fix, validate again.
4. Proceed only when validation passes.
```

The validator can be a script or a document (a style guide the agent checks against). For batch or destructive operations, add a plan file that is validated before anything is applied: analyze, write plan, validate plan, execute, verify.

## Templates and examples

- **Strict template** when the output format is the contract (API responses, ADRs, commit messages): "Use exactly this structure."
- **Flexible template** when adaptation is expected: "A sensible default; adjust sections to the task."
- **Input/output pairs** when style matters more than structure, for example two or three commit messages generated from described changes.

Examples must be concrete and realistic. One that matches the target stack beats several generic ones.

## Conditional workflows

Guide the agent through decision points explicitly:

```markdown
1. Determine the change type:
   - New endpoint? Follow "Creating an endpoint" below.
   - Changing an existing one? Follow "Changing an endpoint" below.
```

Key each branch to something observable (a file exists, a flag is set), not to the agent's opinion.

## Skills that ship scripts

Most skills in this plugin are instructions only. If a skill bundles a script:

- **Solve, don't punt.** Handle the error cases in the script instead of leaving them to the agent.
- **No magic numbers.** Comment why a timeout or retry count has its value.
- **Prefer a script for deterministic work** (validation, formatting, extraction) over asking the agent to write that code each time; only the script's output costs tokens.
- **Invoke through the interpreter** in the instructions (`bash scripts/check.sh`, `node scripts/check.js`); packaging can drop executable bits.
- **State dependencies** and how to check for them; do not assume a tool is installed.
- **Verbose, specific errors** ("field `signature_date` not found; available: ...") let the agent self-correct.
- **MCP tools** are named with their server prefix so the agent finds the right one.

## Iterating with two agents

1. Do the task once with an agent and no skill. Note the context you had to supply repeatedly: conventions, names, rules, preferences.
2. Ask that agent to draft a skill capturing exactly that.
3. Review the draft for conciseness: cut explanations of things the model already knows.
4. Move bulky material (schemas, long tables) to `references/`.
5. Give a fresh agent the skill and a similar but new task. Watch where it struggles.
6. Bring specific observations back ("it forgot the date filter for Q4 even though the skill mentions it") and revise. Repeat.

Ask teammates who use the skill: does it trigger when expected, is anything unclear, what is missing?

## Observing how agents use a skill

Watch real runs, not just the final answer:

- **Unexpected reading order** - the structure is less intuitive than you think.
- **References never opened** - the "read when" line is unclear, or the file is unneeded.
- **The same reference opened every time** - that content belongs in SKILL.md.
- **A rule in the skill that the agent did not follow** - make it more prominent, or turn it into a checklist item.

## Quality checklist

Core:

- [ ] Description is specific, has key terms, says what and when
- [ ] SKILL.md lean (260 lines or less in this plugin); depth in references
- [ ] No dated statements; consistent terminology
- [ ] Concrete examples; references one level deep; workflows have clear steps

Scripts (if any):

- [ ] Errors handled in the script; constants justified
- [ ] Dependencies stated; forward-slash paths; validation step for critical operations

Testing:

- [ ] At least three realistic scenarios, run with and without the skill
- [ ] Tried with the models the agents use (this plugin mixes opus, sonnet and haiku): what is enough for opus may be too terse for haiku
- [ ] Real usage observed; team feedback folded in
