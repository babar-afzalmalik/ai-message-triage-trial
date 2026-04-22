# AI Message Triage

Classifies inbound property-management messages, drafts generic replies for safe cases, and routes anything with a safety, legal, fair-housing, maintenance, or money signal to human review.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Run

```bash
python -m triage.runner data/sample_messages.jsonl
python -m triage.runner data/edge_cases.jsonl
```

Emits one JSON line per input message plus three summary lines: overall accuracy, per-expected-route accuracy, and an expected → actual confusion matrix.

## Tests

```bash
pytest -q
```

Expected:

```
.....................                                                    [100%]
21 passed in 0.07s
```

## What Changed

The starter classifier used an if/elif chain and returned on the first keyword hit. Two failure modes mattered for a property-management inbox: life-safety signals shared a bucket with ordinary maintenance (a reviewer could not prioritize), and multi-category messages silently dropped warnings (a message matching both `mold` and `attorney` hit the maintenance rule first and never evaluated the legal rule).

The focused improvement is a **priority-ordered multi-match safety gate**:

- Rules are evaluated in priority order; the highest-priority match decides route and category.
- **Every** matching rule contributes its warning and matched terms to the result, so no flag is silently dropped.
- A dedicated `emergency_maintenance` category outranks ordinary maintenance so life-safety signals surface at 0.9 confidence with a distinct warning.
- Rule data is extracted to [`src/triage/rules.py`](src/triage/rules.py), separate from the classifier in [`src/triage/core.py`](src/triage/core.py), so rule edits can be reviewed without touching control flow.
- The runner prints per-expected-route accuracy and a confusion matrix in addition to overall accuracy, so a regression in `human_review` recall is visible.

The public API (`triage_message`, `Draft`, `TriageResult`), the baseline dataset, the build config, and the original five tests are preserved byte-identical from the starter.

**Verified:** 21/21 tests pass. Sample dataset: 10/10 routes correct, diagonal-only confusion matrix. Edge-case dataset: 8/8.

## How It Works

Every inbound message is routed to one of three outcomes:

- `auto_draft` — generic canned reply. No facts committed.
- `human_review` — any safety-rule match, or an invalid sender.
- `skip` — automated system notifications.

### Classification

Rules live as data in [`src/triage/rules.py`](src/triage/rules.py) and are evaluated by the classifier in [`src/triage/core.py`](src/triage/core.py). Each rule carries a category, a phrase list, a route, a confidence, a reason string, and a warning tag.

Rules are evaluated in priority order:

1. **`emergency_maintenance`** — life-safety or physical hazard (gas leak, smoke alarm, no heat, flooding, carbon monoxide, exposed wiring, sparks from an outlet).
2. **`legal`** — litigation exposure (attorney, lawyer, lawsuit, sue, cease and desist).
3. **`fair_housing`** — Fair Housing Act / ADA topics (Section 8, housing voucher, ESA, service animal, reasonable accommodation).
4. **`maintenance`** — ordinary service requests (leak, mold, clogged, pests, no hot water, appliance broken).
5. **`money`** — payment or billing (invoice, refund, deposit, rent increase, chargeback, wire transfer).

The highest-priority matching rule decides the route and category. **Every** matching rule also contributes its warning and matched terms to the result, so a multi-category message (for example mold + attorney) routes as `legal` but still surfaces the maintenance flag for reviewer context.

Phrase forms are preferred over bare ambiguous words. `smoke alarm`, `on fire`, and `sparks from` match; bare `smoke`, `fire`, and `sparks` do not. This keeps the false-positive rate low on a general inbox.

### Safety Model

- Any safety-rule match routes to `human_review`.
- Invalid sender (missing `@`, multiple `@`, no dot in domain, empty local part) fails closed to `human_review` with `category=invalid_input`.
- `auto_draft` is only reachable when zero safety rules match **and** the sender is valid.
- The canned draft body commits to no facts about price, availability, policy, or timeline. There is no fabrication surface.

### Logging

Events use structured `extra=` fields so log aggregators can query them without parsing message text:

| Event | Level | Fields |
|---|---|---|
| `triage.invalid_sender` | WARNING | `message_id` |
| `triage.skipped_system` | INFO | `message_id`, `category` |
| `triage.categorized` | INFO | `message_id`, `category`, `route`, `confidence`, `matched_terms`, `warnings` |
| `triage.auto_draft` | INFO | `message_id`, `category` |

Message `subject` and `body` are intentionally never logged. If the original content is needed for debugging, retrieve it from the durable store by `message_id`.

### Error Handling & Validation

- Missing or non-string `subject` / `body` coerce to `""` rather than raising.
- Sender is validated at the function boundary and fails closed on obvious garbage.
- The runner skips malformed JSON lines with a stderr report (`skip line N: invalid json`) and continues the batch. One bad row does not lose the rest.
- The runner returns exit code `2` on missing file or missing argument, `0` otherwise.

### Evaluation Output

Three trailing JSON lines after per-message output:

- `{"accuracy": ..., "correct": N, "total": M}` — overall.
- `{"per_expected_route": {route: {total, correct, accuracy}}}` — per-category accuracy so a regression in `human_review` recall is visible.
- `{"confusion": {expected: {actual: count}}}` — confusion matrix for misroute diagnosis.

Two labeled datasets ship with the project:

- [`data/sample_messages.jsonl`](data/sample_messages.jsonl) — ten baseline cases.
- [`data/edge_cases.jsonl`](data/edge_cases.jsonl) — eight cases covering multi-category precedence, emergency detection, and invalid sender.

## Project Layout

```
src/triage/
├── __init__.py
├── core.py      # classifier algorithm
├── rules.py     # rule data (term lists + priority table)
└── runner.py    # CLI entrypoint

tests/
├── test_triage.py       # baseline, emergency, draft genericity, validation
├── test_precedence.py   # priority-ordered multi-match
└── test_runner.py       # CLI error paths and eval output
```

## Follow-On Ideas

1. **Structured field extraction for the human-review queue.** When a message routes to human review, extract `unit_number`, `property_hint`, `callback_phone`, `named_amount`, and `requested_action` with a regex pass plus a small grounded LLM pass. Surface these as pre-filled fields in the review UI to cut median time-to-resolve on human-review items.
2. **Calibrated confidence.** Replace hand-tuned per-rule confidence constants with calibration against a larger labeled eval set. Add a per-category threshold so ambiguous messages fall back to human review without code changes.
3. **Grounded-only reply-draft generation.** If drafts become LLM-generated, constrain generation to cite only facts that appeared in the inbound message or in a provided property/unit record. Any ungrounded claim is blocked and the message is rerouted to human review — the only safe way to scale auto-drafts without fair-housing or misrepresentation exposure.
