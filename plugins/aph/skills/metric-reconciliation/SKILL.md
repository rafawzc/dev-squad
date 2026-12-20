---
name: metric-reconciliation
description: Reconcile sources reporting different values for one metric (sales platform, ads platform, internal DB) with a six-field spec, an evidence-backed bridge, an owning system and a drift guard. Use when numbers disagree or before acting on revenue, refunds, spend, CAC or ROAS.
---

# Metric Reconciliation

When two numbers disagree, the cause is almost always a definition: period, time zone, filter, gross vs net, currency or duplicates. Explain the whole gap with evidence before anyone acts on either number.

## When to use

- Sales platform, ads platform and the internal database show different revenue, sales, refunds or spend
- Computing CAC, ROAS or margin from more than one source
- Defining a financial metric for the dashboard for the first time

## Core ideas

- **The system that creates the record owns the definition.** Sales and refunds: the sales platform (via webhooks/API). Ad spend and attributed conversions: the ads platform. LLM and API cost: the internal usage table. Dashboards copy; they don't redefine.
- **One gap, many reconciling items.** The difference is the sum of named, evidenced items. If they don't sum to the gap, the reconciliation isn't finished.
- **Attribution is not accounting.** Ads platforms report modeled conversions; the sales platform reports actual sales. Reconcile them as different metrics, never "fix" one with the other.

## 1. Write the six-field spec for both sides

| Field | Write |
|-------|-------|
| Metric | The exact label each system uses |
| Entity level | Order, line item, refund, campaign, ad |
| Period | Start/end, inclusive/exclusive, time zone (store UTC; platforms often report in account local time) |
| Population | Filters: status (approved, refunded, chargeback), test orders, products |
| Unit | Currency, gross vs net of fees, taxes and refunds |
| Snapshot | When it was read (recent days may still change: refunds, late conversions) |

If the two sides can't be written in the same six fields, that mismatch is the finding.

## 2. Pull both numbers with their own definitions

Record value, filters as shown, date range as shown, read time. Prefer exports or API queries over screenshots; row counts prove filters.

## 3. Build the bridge

From A to B, one line per reconciling item, each with a signed amount and evidence:

| Step | Item | Amount | Evidence |
|------|------|--------|----------|
| A | Sales platform gross sales | 4,820.00 | 103 approved orders, export 2026-12-01 |
| 1 | Refunds in period (B is net) | −470.00 | 10 refund events |
| 2 | Platform fees (B is net of fees) | −386.00 | fee field per order |
| 3 | Time zone boundary (local vs UTC) | +47.00 | order #1182 on day boundary |
| 4 | Duplicate webhook stored twice | −47.00 | same event id twice before unique key |
| B | Internal net revenue | 3,964.00 | `sales` table query |

- Compute B − A first; the items must sum to it within tolerance.
- Order matters: unit conversions (gross→net) first, then period cuts, then duplicates.
- A residual that doesn't close stays as `unexplained` with what evidence would settle it. Never "other" or "rounding" to force closure.
- Check the arithmetic: `python3 scripts/bridge_check.py bridge.json` (exit 0 = balanced; see the script header for the JSON format).

## 4. Record the canonical definition

```markdown
# Net revenue
- Owner: sales platform (system of record), mirrored in `sales` via webhooks
- Entity: order; Period: calendar month, UTC, [start, end)
- Population: approved orders minus refunds and chargebacks; excludes test orders
- Unit: BRL, net of platform fees
- Last verified: <date> against <n> rows
```

Store definitions in the repo (e.g. `docs/metrics/`) and make dashboard queries follow them.

## 5. Guard against drift

Keep the bridge next to the definition. A scheduled job recomputes both sides for closed periods and alerts when the gap exceeds tolerance. Rechecking an old bridge file only re-verifies arithmetic; it is not a drift check.

## Anti-patterns

| Anti-pattern | Fix |
|-------------|-----|
| Adjusting one number to match the other | Bridge with evidence |
| Trusting the newer or prettier dashboard | Owning system decides |
| Comparing percentages first | Compare counts and amounts, then rates |
| Including today's incomplete data | Closed periods only |
| Mixing attributed conversions with actual sales | Separate metrics |
| Forcing closure with "other" | Leave `unexplained` open |

_Adapted from everything-claude-code (MIT); `scripts/bridge_check.py` is unchanged from the original._
