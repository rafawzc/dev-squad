---
name: structured-extraction
description: Hybrid extraction that parses deterministically first (APIs, parsers, regex), scores confidence and sends only low-confidence items to an LLM with validated output. Use when turning pages, API payloads or documents into structured records, or improving extraction cost or accuracy.
---

# Structured Extraction

Deterministic code handles the regular cases cheaply and reproducibly; the LLM only handles what code can't, and its output is validated like any other untrusted input.

## When to use

- Normalizing data from sources (API responses, HTML pages, product pages, comments) into records
- Extracting prices, dates, counts, ratings, titles, categories
- Deciding whether a task needs an LLM at all
- For cost routing of the LLM part, see `llm-cost-control`

## Decision framework

| Situation | Approach |
|-----------|----------|
| Source has an API with typed fields | Use the API fields; no LLM |
| Stable markup or format (JSON-LD, meta tags, tables) | Parser / regex; no LLM |
| Mostly regular, some messy items | Parser first, LLM for low-confidence items |
| Free text requiring judgment (pain point, sentiment, category) | LLM with schema, economy tier |
| Judgment with high impact (scores, claims) | LLM proposes, deterministic rules decide |

## Pipeline

```text
raw item → deterministic parser → confidence score
    ≥ threshold → record (method="parser")
    < threshold → LLM (schema) → validate → record (method="llm", model, confidence)
    invalid     → record failure (reason), no guessed values
```

```python
@dataclass(frozen=True, slots=True)
class Parsed:
    fields: dict[str, object]
    confidence: float
    issues: tuple[str, ...]

PRICE_RE = re.compile(r"R\$\s*(\d{1,3}(?:\.\d{3})*,\d{2})")

def parse_price(text: str) -> Decimal | None:
    m = PRICE_RE.search(text)
    if not m:
        return None
    return Decimal(m.group(1).replace(".", "").replace(",", "."))

def score(p: Parsed, required: set[str]) -> float:
    missing = required - {k for k, v in p.fields.items() if v is not None}
    return max(0.0, 1.0 - 0.3 * len(missing) - 0.1 * len(p.issues))
```

## LLM step rules

- Send only the low-confidence items, batched when possible, with the parser's partial result as context.
- Output schema with `extra="forbid"`; every extracted value must be present in the source text (check substrings for quotes, recompute numbers when possible).
- Return `null` for fields not present; prompt explicitly: "do not infer values that are not written in the text".
- Record `method`, `model`, `prompt_version` and `confidence` with each record, so later analysis can weigh or re-run them.
- Re-runnable: same input + same prompt version + same model → same cached result (see `content-dedup`).

## Normalization

- Dates to timezone-aware UTC; keep the original string if parsing was ambiguous.
- Money as `Decimal` + currency code; never assume the currency from the site's country alone.
- Text: Unicode NFC, strip control characters, collapse whitespace; keep a short original excerpt for traceability.
- Language detection when sources are multilingual; store the language code.

## Measuring

Keep a small labeled set of real items per source. Track per method: precision, recall per field, LLM share of items and cost per 100 items. Improve the parser when one pattern keeps going to the LLM.

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| LLM for fields an API already returns | Use the API |
| LLM on every item | Parser first, LLM for the residue |
| Accepting LLM values not found in the source | Verify against the text |
| Guessing missing fields | `null` + issue recorded |
| No record of how a value was extracted | `method`, `model`, `prompt_version` |
