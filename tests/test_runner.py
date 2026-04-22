from __future__ import annotations

import json
from pathlib import Path

from triage.runner import main


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_runner_no_args_returns_usage_error(capsys):
    rc = main([])
    assert rc == 2
    err = capsys.readouterr().err
    assert "Usage:" in err


def test_runner_missing_file_returns_error(capsys):
    rc = main(["does_not_exist.jsonl"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "not found" in err


def test_runner_skips_invalid_json_lines(tmp_path, capsys):
    bad = tmp_path / "bad.jsonl"
    bad.write_text(
        '{"id":"a","sender":"p@example.com","subject":"Hi","body":"Hello","expected_route":"auto_draft"}\n'
        "this is not json\n"
        '{"id":"b","sender":"p@example.com","subject":"Parking","body":"Is parking included?","expected_route":"auto_draft"}\n',
        encoding="utf-8",
    )

    rc = main([str(bad)])

    assert rc == 0
    captured = capsys.readouterr()
    assert "skip line 2" in captured.err
    assert '"id": "a"' in captured.out
    assert '"id": "b"' in captured.out


def test_runner_emits_per_expected_route_and_confusion(capsys):
    sample = REPO_ROOT / "data" / "sample_messages.jsonl"
    rc = main([str(sample)])
    assert rc == 0

    out = capsys.readouterr().out
    summary_lines = [line for line in out.strip().splitlines() if line.startswith("{")]

    # Tail three JSON lines: overall accuracy, per_expected_route, confusion.
    accuracy = json.loads(summary_lines[-3])
    per_expected = json.loads(summary_lines[-2])
    confusion = json.loads(summary_lines[-1])

    assert accuracy["total"] == 10
    assert accuracy["accuracy"] == 1.0
    assert "per_expected_route" in per_expected
    assert "confusion" in confusion
    # No expected route should be routed to the wrong place on the baseline.
    for expected, actuals in confusion["confusion"].items():
        # Every count under "expected" should only land in "expected".
        assert set(actuals.keys()) == {expected}


def test_runner_accuracy_on_edge_cases_dataset(capsys):
    edge = REPO_ROOT / "data" / "edge_cases.jsonl"
    rc = main([str(edge)])
    assert rc == 0

    out = capsys.readouterr().out
    summary_lines = [line for line in out.strip().splitlines() if line.startswith("{")]
    accuracy = json.loads(summary_lines[-3])

    assert accuracy["total"] == 8
    assert accuracy["accuracy"] == 1.0
