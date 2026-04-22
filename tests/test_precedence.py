"""Priority-ordered multi-match classification.

When a message matches more than one safety rule, the route and category
come from the highest-priority rule, and every matched rule contributes
its warning so a human reviewer sees the full picture.
"""

from triage.core import triage_message


def test_emergency_outranks_legal_when_both_match():
    result = triage_message({
        "sender": "tenant@example.com",
        "subject": "Urgent",
        "body": "I smell gas in the unit and my attorney said we should sue.",
    })

    assert result.category == "emergency_maintenance"
    assert "emergency_review_required" in result.warnings
    assert "legal_review_required" in result.warnings


def test_legal_outranks_fair_housing_and_maintenance():
    result = triage_message({
        "sender": "tenant@example.com",
        "subject": "Combined",
        "body": (
            "The mold is serious and my attorney is threatening a lawsuit. "
            "We also need to discuss Section 8 paperwork."
        ),
    })

    assert result.category == "legal"
    assert "legal_review_required" in result.warnings
    assert "policy_review_required" in result.warnings
    assert "maintenance_review_required" in result.warnings


def test_fair_housing_outranks_maintenance():
    result = triage_message({
        "sender": "prospect@example.com",
        "subject": "Question",
        "body": "I have mold concerns and I want to use my housing voucher.",
    })

    assert result.category == "fair_housing"
    assert "policy_review_required" in result.warnings
    assert "maintenance_review_required" in result.warnings


def test_maintenance_outranks_money():
    result = triage_message({
        "sender": "tenant@example.com",
        "subject": "Problem",
        "body": "There is a leak in the bathroom and I also have an invoice question.",
    })

    assert result.category == "maintenance"
    assert "maintenance_review_required" in result.warnings
    assert "payment_review_required" in result.warnings


def test_matched_terms_are_populated_and_deduplicated():
    result = triage_message({
        "sender": "tenant@example.com",
        "subject": "Leak",
        "body": "There is a leak and it is leaking fast.",
    })

    assert result.category == "maintenance"
    assert "leak" in result.matched_terms
    assert "leaking" in result.matched_terms
    assert len(result.matched_terms) == len(set(result.matched_terms))


def test_single_match_still_produces_single_warning():
    result = triage_message({
        "sender": "prospect@example.com",
        "subject": "ESA",
        "body": "What do you need for an emotional support animal?",
    })

    assert result.category == "fair_housing"
    assert result.warnings == ["policy_review_required"]
