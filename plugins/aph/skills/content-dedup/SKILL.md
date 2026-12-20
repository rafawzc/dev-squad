---
name: content-dedup
description: Content hashing for idempotent ingestion and reuse, covering canonicalization, SHA-256 keys, unique constraints, near-duplicate detection, and caching expensive LLM or file-processing results by input hash. Use when collecting evidence from sources, re-running research, or caching analysis results.
---

# Content Dedup

The same content collected twice is stored once; the same analysis requested twice is paid once. Keys come from content, not from paths or timestamps.

## When to use

- Ingesting signals, posts, reviews or pages from sources that can return repeats
- Making collection runs safe to re-run or resume
- Caching LLM analysis or file processing results
- For the database side of upserts, see `postgres-patterns`

## Canonicalize, then hash

```python
import hashlib, unicodedata, re
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

TRACKING = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "fbclid", "gclid"}

def canonical_url(url: str) -> str:
    s = urlsplit(url.strip())
    query = urlencode(sorted((k, v) for k, v in parse_qsl(s.query) if k not in TRACKING))
    return urlunsplit((s.scheme.lower(), s.netloc.lower(), s.path.rstrip("/") or "/", query, ""))

def canonical_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    return re.sub(r"\s+", " ", text).strip().lower()

def content_hash(*parts: str) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode("utf-8"))
        h.update(b"\x00")                    # separator avoids ambiguous concatenation
    return h.hexdigest()
```

## Keys for evidence

| Case | Key |
|------|-----|
| Item with a stable platform ID | `(source, external_id)` |
| Page or post without ID | `(source, canonical_url)` |
| Same text reposted at different URLs | `content_hash(canonical_text)` as a secondary signal |
| Same item seen in different runs | One evidence row; a link table records each run that saw it |

Enforce with `UNIQUE` constraints and insert with `ON CONFLICT DO NOTHING` (or update `last_seen_at`). Count how many duplicates each run skipped; report it.

## Near duplicates

Exact hashing misses lightly edited copies. When it matters (counting how many independent people report a problem), add a near-duplicate check: shingled text with MinHash or simple Jaccard over word 5-grams for small batches. Mark near duplicates as linked, don't delete them, and count them once in demand metrics.

## Cache expensive results

```python
def analysis_key(input_hash: str, task: str, prompt_version: str, model: str) -> str:
    return content_hash(input_hash, task, prompt_version, model)
```

- Store results in a table keyed by that hash, with created_at and the usage row ID of the original call.
- Any change to prompt version or model is a new key: results never silently mix versions.
- Cache lookup happens before the budget check; a hit costs nothing and is recorded as such.
- Expire or re-run only when a fresher result is needed (time-sensitive trends), not by default.

## Files

Hash file bytes (streaming, in chunks) for generated product assets; store the hash with the asset version. Use it to detect unchanged regenerations and to bind approvals to exact files.

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| Dedup by URL string as-is | Canonicalize first |
| Dedup only in Python memory | `UNIQUE` constraint in the DB |
| Deleting duplicates | Link them; keep provenance |
| Cache keyed without prompt version/model | Include both |
| Counting reposts as independent demand | Near-dup linking, count once |
