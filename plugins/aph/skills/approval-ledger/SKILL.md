---
name: approval-ledger
description: Human approvals for sensitive transitions (approve opportunity or product, publish, launch campaign, set budget) with payload hashes, version-bound decisions, guarded transitions, single dispatch and audit. Use when building or reviewing approval flows or actions that wait for a human.
---

# Approval Ledger

A human approves an exact version of an exact thing. The system acts on that approval once, records what happened and never lets a stale or changed version slip through.

## When to use

- Implementing approve/reject for opportunities, products, publications, campaigns or budgets
- Building the step that executes an approved external action (publish, create campaign)
- Reviewing code where an agent, script or webhook could change a lifecycle state
- For money limits, see `spend-guardrails`; for workflow pauses, `langgraph-workflows`

## Objects

| Table | Meaning |
|-------|---------|
| `approval_requests` | Something waiting for a human: subject type/ID, action, `subject_version`, `payload_hash`, summary, requested_by (agent/workflow), status `pending → approved/rejected/superseded/expired` |
| `approvals` | Append-only decisions: request ID, decision, actor (authenticated user), reason, decided_at, the `subject_version` and `payload_hash` decided on |
| `dispatch_claims` | One per approved request that triggers an external action: token, state `claimed → dispatching → done / unknown / cancelled` |
| `audit_logs` | Append-only record of every approval, rejection, dispatch, block and external response |

## Filing a request

1. Validate and size-limit the summary and payload (refuse empty or oversized input; don't truncate silently).
2. Compute `payload_hash = sha256(canonical_json(payload))` over exactly what will be acted on (product file hashes, page copy, price, campaign settings).
3. If an open request exists for the same subject and action, mark it `superseded` and create a new one with the next `subject_version`. Decisions on the old version can no longer release anything.
4. The dashboard shows the summary, evidence and the hash prefix, so the human knows which version they approve.

Filing never authorizes anything by itself.

## Deciding

```python
async def decide(self, request_id: UUID, decision: Decision, actor: User, seen_version: int) -> Approval:
    async with self.session.begin():
        req = await self.requests.get_for_update(request_id)
        if req.status != "pending":
            raise InvalidTransition("request is not pending")
        if req.subject_version != seen_version:
            raise StaleDecision("a newer version was filed; review it again")
        approval = await self.approvals.insert(req, decision, actor)   # append-only
        await self.requests.set_status(req.id, decision.status)
        if decision.approved:
            await self.subjects.transition(req.subject_id, expected=req.from_state, to=req.to_state)
        await self.audit.record("approval.decided", actor=actor.id, request=req.id, hash=req.payload_hash)
        return approval
```

- Only an authenticated human (via the API) can decide. Agents, workflows, webhooks and scripts call `file_request`, never `decide`.
- The subject's state transition happens in the same transaction, with a guard on the expected current state (see `postgres-patterns`).
- Gate checks run before approval is possible (e.g. an opportunity without sufficient demand evidence cannot be approved, whatever its score). The UI disables the button, and the service enforces it.

## Acting on an approval (external dispatch)

1. **Claim**: in one transaction, check the request is `approved`, its hash still equals the current payload hash, and no active claim exists; insert a claim (`UNIQUE(request_id)`). Losers stop.
2. **Begin**: move the claim to `dispatching` and read the exact payload bound to the hash. Commit. Never regenerate content at this point.
3. **Send** to the external API with an idempotency key derived from the request ID, outside any DB transaction.
4. **Complete**: on confirmed success, record the external ID and response in one transaction, mark claim `done`, transition the subject (`published`).
5. **Unknown**: on timeout, crash or ambiguous response, mark `unknown`. Unknown never auto-retries; a human reconciles it by checking the platform, then records the outcome.

The guarantee is at most one automatic attempt per approval, not exactly-once delivery. Reconciliation covers the gap.

## Expiry and changes

- Approvals for spending or publishing expire (configurable); an expired approval needs a new decision.
- Any change to the payload after approval (new file, edited copy, new price) creates a new request; the old approval releases nothing.
- Revoking before dispatch: cancel the claim and supersede the request. After dispatch begins, changes wait for reconciliation.

## Never

- Auto-approve by timeout for publication or spend.
- Let a model or webhook write to `approvals` or flip a subject to an approved/published state.
- Delete or update rows in `approvals` or `audit_logs`.
- Append internal metadata (hashes, operator names) to externally published content.

## Invariants to test

- A decision on an old `subject_version` changes nothing.
- Two concurrent dispatchers produce one external call.
- Changed payload after approval cannot be claimed.
- `unknown` claims are never retried automatically.
- Non-human principals receive 403 on the decide endpoint; the service rejects them even if called directly.
- Rejected and superseded requests never reach dispatch.
- Every decision, block and dispatch has an audit row.
