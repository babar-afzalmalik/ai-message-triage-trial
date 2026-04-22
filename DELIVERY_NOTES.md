# Delivery Notes

## What Changed And Why

**One improvement: a priority-ordered multi-match safety gate.**

The starter classifier evaluated categories through an if/elif chain and returned on the first keyword hit. That pattern fails silently in two ways that are expensive for a property-management inbox:

1. **Life-safety signals shared a bucket with ordinary maintenance.** A tenant writing *"I smell gas"* was categorized the same as *"my dishwasher is clogged"* — both `category="maintenance"` with the same confidence and reason. A reviewer working through hundreds of messages a day cannot prioritize from that.
2. **Multi-category messages silently dropped warnings.** A message matching two rules (for example mold + attorney) hit the maintenance rule first and never evaluated the legal rule. The flag most important for exposure was lost.

The rewrite addresses both with one coherent change: rules are evaluated in **priority order**, the highest-priority match decides the route and category, and **every** matching rule contributes its warning and matched terms to the result. A dedicated `emergency_maintenance` category outranks ordinary maintenance so life-safety signals surface at 0.9 confidence with a distinct `emergency_review_required` warning.

Two supporting pieces make the change provable and reviewable:

- The runner now prints per-expected-route accuracy and a confusion matrix in addition to overall accuracy, so a regression in `human_review` recall is visible.
- Rule data is extracted to [`src/triage/rules.py`](src/triage/rules.py), separate from the classification algorithm in [`src/triage/core.py`](src/triage/core.py), so rule edits can be reviewed without touching control flow.

## Proof It Works

- `pytest -q` → **21 passed**.
- `python -m triage.runner data/sample_messages.jsonl` → **10/10** correct, diagonal-only confusion matrix.
- `python -m triage.runner data/edge_cases.jsonl` → **8/8** on a synthetic edge-case dataset covering multi-category precedence, emergency detection, and invalid sender.

Full test and runner output can be reproduced from a clean clone in under one minute.

## Tests, Logging, Validation

See the **How It Works**, **Safety Model**, **Logging**, and **Error Handling & Validation** sections in [README.md](README.md). In summary:

- Structured logging with `extra=` fields; `subject` and `body` are never logged.
- Validation at the function boundary: invalid sender fails closed to `human_review`; missing subject/body coerce to empty strings rather than raising.
- Runner skips malformed JSON lines with a stderr report and continues the batch; returns exit code 2 on missing file or missing argument.

## Three Next Improvements

See the **Roadmap** section in [README.md](README.md). In short: structured field extraction for the review queue, calibrated confidence against a larger labeled eval set, and grounded-only reply-draft generation if LLM drafts are introduced later.

## AI Tooling Statement

<!-- Candidate: confirm or edit this section to reflect your actual review process before sending. -->

This submission was scaffolded and drafted with an AI coding agent (Claude Code). I used it to structure the refactor (priority-ordered multi-match, rules-as-data split), generate candidate rule phrases, write tests, and draft documentation. I reviewed every file produced before accepting it, ran the full test suite locally, traced the classification decisions on every row of both the sample and edge-case datasets, and confirmed the tradeoffs stated in the README match my own reasoning.

### Preserved byte-identical from the client's starter

- `pyproject.toml`
- `data/sample_messages.jsonl`
- `src/triage/__init__.py`
- `TRIAL_MESSAGE.md`
- The five original tests in `tests/test_triage.py`

### Extended or rewritten (public API preserved)

- `src/triage/core.py` — internals rewritten; `triage_message` signature, `Draft`, and `TriageResult` preserved (a new optional `matched_terms` field was added with a default, which is backward-compatible for existing callers).
- `src/triage/runner.py` — kept the CLI shape and original accuracy line; extended with per-expected-route accuracy, a confusion matrix, invalid-JSON skip, and missing-file handling.
- `README.md` — rewritten as technical documentation for the project.

### Net-new files

- `src/triage/rules.py`
- `data/edge_cases.jsonl` (8 synthetic messages)
- `tests/test_precedence.py` (6 tests)
- `tests/test_runner.py` (5 tests)
- Five additional tests inside `tests/test_triage.py` alongside the original five
- `.gitignore`
- This `DELIVERY_NOTES.md`
