# Persuasion and Bulletproofing

For discipline skills only: a rule the agent knows but skips under pressure (test first, verify before claiming done, review before merge). For wrong-shaped output or missing elements, use a recipe or a template slot instead; prohibitions make those worse.

## Contents

- Why wording matters
- Principles worth using
- Principles to avoid
- Which principles fit which skill
- Bulletproofing toolkit
- Ethics test

## Why wording matters

Models learn from human text, so they respond to the same cues people do: clear authority, prior commitments, and norms. Bright-line rules remove the "is this case an exception?" decision, which is where rationalization starts. "When X, do Y" works better than "generally, do Y".

## Principles worth using

**Clear authority** - imperative, non-negotiable wording for rules that must hold.

```markdown
Good: Code written before its test is set aside and redone test-first. No exceptions.
Weak: Consider writing tests first when feasible.
```

**Commitment** - make the agent state or record what it will do, then hold it to that.

- Forced explicit choices (A, B or C) in workflows with a decision point.
- A checklist the agent copies and ticks off.
- A required report line ("RED observed: <test name>, <failure message>").

**Immediacy** - tie the action to a moment, not to "later".

```markdown
Good: After each task, run the verification loop before starting the next one.
Weak: Verify your work when convenient.
```

**Norms** - state the consequence as a fact of how things go.

```markdown
Good: Checklists without tracking get steps skipped.
Weak: Some people find tracking helpful.
```

**Shared goal** - for collaborative skills (review, brainstorming), frame the agent and the user as working toward the same outcome: "the user needs your honest technical judgment, not agreement."

## Principles to avoid

- **Flattery and liking** - they breed sycophancy and undermine honest review.
- **Reciprocity** ("I helped you, so...") - feels manipulative and adds nothing.
- **False urgency or invented stakes** inside a skill - only real constraints belong there. (Pressure scenarios in tests are different: they are test inputs, not skill content.)
- **Guilt or fear** as the reason to comply.

## Which principles fit which skill

| Skill type | Use | Avoid |
| --- | --- | --- |
| Discipline | authority, commitment, immediacy, norms | liking, reciprocity |
| Technique | moderate authority, shared goal | heavy absolutes |
| Collaborative | shared goal, commitment | heavy authority, liking |
| Reference | plain clarity | all persuasion |

Do not stack every principle in one skill. Usually authority plus commitment is enough.

## Bulletproofing toolkit

Build each piece from real test runs (see testing-skills.md), not from imagined excuses.

**1. The bright-line rule**, early and visible:

````markdown
```
NO COMPLETION CLAIM WITHOUT FRESH VERIFICATION EVIDENCE
```
````

**2. Closed loopholes** - name the workarounds agents actually tried:

```markdown
Code written before the test is set aside:
- not kept "as reference"
- not adapted while writing the test
- not patched with tests afterward
```

**3. Letter and spirit** - cuts off "I followed the intent":

```markdown
Violating the letter of the rule is violating its spirit.
```

**4. Rationalization table** - every excuse seen in testing, with the answer:

```markdown
| Excuse | Reality |
| --- | --- |
| "Too simple to test" | Simple code breaks too; the test takes a minute. |
| "I'll add tests after" | Tests that pass on first run prove nothing. |
| "I already tested it by hand" | Manual checks are not repeatable and not recorded. |
```

**5. Red flags** - phrases the agent can catch itself thinking, with the required action:

```markdown
Red flags - stop and go back to the rule:
- "just this once"
- "this case is different because..."
- "I'll verify after the commit"
All of these mean: run the check now.
```

**6. Trigger at the moment of temptation** - put the risky moment in the description: "Use before claiming work is done, before commit or PR."

**When not to bulletproof:** if the baseline shows no discipline failure, a rationalization table is noise that costs tokens on every load. Clarity alone is the right tool for reference and technique skills.

## Ethics test

Before keeping a persuasive line, ask: would this serve the user's real interests if they read it and understood why it is there? Legitimate uses: making sure critical practices happen and preventing predictable failures. Not legitimate: false urgency, guilt, or steering the agent toward anything the user did not ask for.
