---
name: competitor-analysis
description: Scope and score competitors of a digital product (ebook, guide, spreadsheet, template, kit) with tiers, sources, evidence-anchored 1-5 rubrics, asserted vs proven claims and gaps. Use when analyzing competing offers, designing a competitor agent's output or reviewing a gap claim.
---

# Competitor Analysis

Decide who really competes, score them on the same evidence-anchored rubric, and find gaps buyers actually complain about. A gap is a finding only if demand exists around it.

## When to use

- Mapping competing offers for a niche or an opportunity
- Defining the schema, rubric and prompts for a competitor-analysis agent
- Reviewing a "low competition" or "clear gap" claim before scoring or approval
- For demand evidence, see `market-research`

## 1. Frame first

Write the target in one line before searching: *who* (audience), *problem*, *format* (ebook, spreadsheet, template, kit), *price band*, *language/market*. Competitors are defined relative to this frame; without it the set is noise.

## 2. Tiers

| Tier | Definition |
|------|------------|
| Direct | Same audience, same problem, similar format and price band |
| Adjacent | Same problem, different format or price (course vs template, premium vs low-ticket) |
| Substitute | Free or indirect alternatives: free videos, blog posts, generic tools, AI chat, doing it by hand |

Substitutes decide willingness to pay: if a free substitute solves the problem well, a paid product must be clearly better or faster.

## 3. Sources

- Marketplaces and product pages (offer, price, bonuses, guarantees, sales copy)
- Public reviews, comments and Q&A on those products (complaints are the best gap signal)
- Ads libraries (active ads, how long they've run, angles; long-running ads suggest profitability, not proof)
- Search results and video platforms for the problem (free substitutes and their quality)
- Communities discussing the problem (what people tried and why it failed)

Use official APIs or allowed access; respect terms and rate limits. Record URL and date for every data point.

## 4. Score with anchored rubrics (1–5)

Dimensions for digital products:

| Dimension | 1 | 3 | 5 |
|-----------|---|---|---|
| Offer clarity | Vague promise, unclear deliverable | Clear deliverable, generic promise | Specific outcome, clear deliverable and audience |
| Content depth / usefulness | Thin, generic, outdated | Solid but unremarkable | Comprehensive, practical, current |
| Format quality | Broken files, poor layout | Usable | Polished, easy to apply |
| Social proof | None or unverifiable | Some reviews/testimonials | Many verifiable reviews, sustained sales signals |
| Price/value | Overpriced for what's delivered | Fair | Strong value for price |
| Acquisition strength | No visible marketing | Some ads or organic presence | Long-running ads, strong organic reach |

- Each score needs a one-line justification and the source link. No evidence, no score (`null`).
- **Asserted vs proven**: seller claims ("10k students", "R$ 1M sold") are asserted unless corroborated; they don't raise social proof above 3.
- Calibrate across the set: read all scores side by side before finalizing; a 4 must mean the same for everyone.
- Don't collapse into one composite in this step; scoring the opportunity is a separate, deterministic step that consumes these structured fields.

## 5. Gaps

A gap is a specific, repeated, evidenced shortfall:

- Recurring complaints in reviews ("too generic", "no spreadsheet included", "outdated for 2026 rules")
- Under-served sub-audience (beginners, a profession, a region, a language)
- Missing format (only courses exist; nobody offers a ready template)
- Price gap with demand evidence at that price

For each gap record: description, evidence (≥2 sources), which competitors it applies to, and whether demand evidence supports it. Distinguish "no competitors" (needs demand check) from "competitors exist but fail at X" (stronger).

## 6. Profile card (structured output)

```json
{
  "name": "...",
  "url": "https://...",
  "tier": "direct",
  "format": "spreadsheet + guide",
  "price": {"amount": "47.00", "currency": "BRL", "observed_at": "2026-12-20"},
  "positioning": "in their own words, short quote",
  "scores": {"offer_clarity": {"score": 4, "why": "...", "source": "https://..."}},
  "proof": [{"claim": "...", "status": "asserted"}],
  "complaints": [{"text": "short quote", "source": "https://...", "count_observed": 7}],
  "notes": "..."
}
```

Prices are recorded only when seen on the page, with the date; otherwise `null`.

## Ethics and originality

Study competitors to find gaps; never copy their content, structure verbatim, names or branding. Products built from this analysis must be original. Keep quotes short and only for evidence.

## Bias checks

- Visible, heavily marketed products aren't the whole market: look for quiet sellers with many reviews.
- Don't over-score polished design over substance, or dismiss plain products that sell well.
- Note survivorship: abandoned products signal where demand may be weak.
