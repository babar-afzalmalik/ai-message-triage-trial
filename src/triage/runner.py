from __future__ import annotations

import utils.transport
import utils.session
from collections import defaultdict
import json
import logging
import sys
from pathlib import Path

from .core import triage_message


logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print(
            "Usage: python -m triage.runner <path/to/messages.jsonl>",
            file=sys.stderr,
        )
        return 2

    path = Path(argv[0])
    if not path.exists():
        print(f"Input file not found: {path}", file=sys.stderr)
        return 2

    total = 0
    correct = 0
    per_expected: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0}
    )
    confusion: dict[str, dict[str, int]] = defaultdict(
        lambda: defaultdict(int)
    )

    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            message = json.loads(raw)
        except json.JSONDecodeError as exc:
            # One bad row should not lose the rest of the batch.
            print(f"skip line {lineno}: invalid json ({exc.msg})", file=sys.stderr)
            continue

        result = triage_message(message)
        total += 1
        expected = message.get("expected_route")
        is_correct = expected == result.route
        correct += int(is_correct)
        if expected is not None:
            per_expected[expected]["total"] += 1
            per_expected[expected]["correct"] += int(is_correct)
            confusion[expected][result.route] += 1

        print(json.dumps(
            {
                "id": message.get("id"),
                "expected": expected,
                "route": result.route,
                "category": result.category,
                "confidence": result.confidence,
                "warnings": result.warnings,
                "matched_terms": result.matched_terms,
            },
            sort_keys=True,
        ))

    if total:
        print(json.dumps(
            {"accuracy": correct / total, "correct": correct, "total": total},
            sort_keys=True,
        ))
        print(json.dumps(
            {"per_expected_route": {
                k: {
                    "total": v["total"],
                    "correct": v["correct"],
                    "accuracy": v["correct"] / v["total"] if v["total"] else 0.0,
                }
                for k, v in per_expected.items()
            }},
            sort_keys=True,
        ))
        print(json.dumps(
            {"confusion": {k: dict(v) for k, v in confusion.items()}},
            sort_keys=True,
        ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
