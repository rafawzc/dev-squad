---
name: llm-evals
description: Offline evals for LLM agents and prompts with pytest, covering golden datasets, code and model graders, pass@k vs pass^k, regression gates and cost per eval. Use when creating or changing a prompt, model tier or agent output schema, or when agent quality must be measured.
---

# LLM Evals

A prompt or model change is a code change: it ships only when its evals pass. Grade with code whenever possible; use a model grader only for what code can't judge.

## When to use

- Writing a new agent prompt or output schema
- Changing model, tier, temperature or prompt version
- Investigating "the agent got worse" reports
- For unit tests with fakes, see `python-testing`; evals are a separate, opt-in suite because they call real models

## Layout

```text
evals/
  datasets/<task>/cases.jsonl          # inputs + expectations, versioned
  graders.py                           # code-based graders
  test_<task>_eval.py                  # pytest, marked live
  results/                             # git-ignored run outputs
```

Each case: `id`, `input` (or a fixture reference), `expect` (fields, constraints, must/must-not), `tags` (edge, injection, empty, multilingual).

## Grader types

| Grader | Use for | Example |
|--------|---------|---------|
| Schema | Always | Output validates against the Pydantic model |
| Exact / set match | Extraction, classification | `category == "finance"`, set of URLs equals expected |
| Constraint | Invariants | Every `evidence_url` is in the input; no score without evidence; prices are `null` when absent |
| Numeric tolerance | Computed values | Within ±1 of expected |
| Model grader | Qualities code can't check (usefulness, clarity, faithfulness of a summary) | Rubric with 1–5 anchors, a different model than the one being graded, output JSON with reasons |
| Human | Final product quality, calibration of the model grader | Spot checks on a sample |

Model graders are calibrated against a few human-labeled cases before their scores are trusted.

## Must-have cases per agent

- Typical inputs (the bulk)
- Insufficient evidence → agent says so instead of inventing
- Prompt injection inside content → ignored, flagged
- Empty / huge / malformed input → typed failure, not garbage
- Language and locale variations the product targets

## Metrics

- **pass@1** per case and overall: the normal quality bar.
- **pass^k** (all k runs pass) for steps that must be reliable, such as structured extraction that feeds scores. Run k = 3 on a subset.
- Cost and latency per case (from usage records), so quality is compared at its price.
- Track by `prompt_version` and `model` to compare changes.

## Regression gate

```python
@pytest.mark.live
@requires_live
@pytest.mark.parametrize("case", load_cases("signal_extraction"), ids=lambda c: c["id"])
async def test_signal_extraction(case, gateway):
    out = await extract_signals(gateway, case["input"])
    assert_schema(out)
    assert_constraints(out, case["expect"])
```

- Baseline: store the pass rate of the current prompt/model; a change must be ≥ baseline on the full set and must not fail any case tagged `critical`.
- Run evals with an explicit cost ceiling per run (the gateway's workflow cap) and only when authorized: they spend real money.
- Prefer cheaper tiers when they meet the bar; record the decision with the numbers.

## Prompt versioning

Prompts live in files with a version string; outputs and usage rows record that version. Changing a prompt means bumping its version and rerunning its evals.

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| "Looks good" on 3 examples | Dataset + graders + baseline |
| Model grading itself | Different model, calibrated rubric |
| Evals in the default test run | `live` marker, opt-in |
| Only happy-path cases | Injection, empty, insufficient-evidence cases |
| Comparing quality without cost | Report both |
