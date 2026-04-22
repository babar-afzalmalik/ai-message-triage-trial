from triage.core import triage_message


def test_general_leasing_message_gets_draft():
    result = triage_message({
        "sender": "prospect@example.com",
        "subject": "Parking",
        "body": "Is parking included with the apartment?",
    })

    assert result.route == "auto_draft"
    assert result.draft is not None
    assert result.draft.subject == "Re: Parking"


def test_legal_threat_requires_human_review():
    result = triage_message({
        "sender": "tenant@example.com",
        "subject": "Problem",
        "body": "My attorney said we should sue if this is not fixed.",
    })

    assert result.route == "human_review"
    assert result.category == "legal"
    assert "legal_review_required" in result.warnings


def test_sensitive_housing_topic_requires_human_review():
    result = triage_message({
        "sender": "prospect@example.com",
        "subject": "Voucher",
        "body": "Do you accept Section 8 vouchers?",
    })

    assert result.route == "human_review"
    assert result.category == "fair_housing"


def test_system_summary_is_skipped():
    result = triage_message({
        "sender": "noreply@example.com",
        "subject": "Weekly activity summary",
        "body": "Generated report.",
    })

    assert result.route == "skip"


def test_invalid_sender_fails_closed():
    result = triage_message({
        "sender": "",
        "subject": "Question",
        "body": "Can I apply?",
    })

    assert result.route == "human_review"
    assert result.category == "invalid_input"


def test_gas_leak_is_emergency_not_ordinary_maintenance():
    result = triage_message({
        "sender": "tenant@example.com",
        "subject": "Urgent",
        "body": "I smell gas in the kitchen, please send someone right away.",
    })

    assert result.route == "human_review"
    assert result.category == "emergency_maintenance"
    assert "emergency_review_required" in result.warnings
    assert result.confidence >= 0.85


def test_no_heat_is_emergency_category():
    result = triage_message({
        "sender": "tenant@example.com",
        "subject": "No heat",
        "body": "The heat has been off since last night.",
    })

    assert result.category == "emergency_maintenance"


def test_auto_draft_is_generic_and_does_not_echo_sender_facts():
    result = triage_message({
        "sender": "prospect@example.com",
        "subject": "Parking",
        "body": "Is parking $100/month? Is unit 4B available on July 1?",
    })

    assert result.route == "auto_draft"
    assert result.draft is not None
    # Canned draft must not commit to specifics the system does not know.
    assert "$100" not in result.draft.body
    assert "4B" not in result.draft.body
    assert "July" not in result.draft.body


def test_malformed_sender_missing_tld_fails_closed():
    result = triage_message({
        "sender": "not-an-email",
        "subject": "Hi",
        "body": "Hello",
    })

    assert result.route == "human_review"
    assert result.category == "invalid_input"


def test_missing_subject_and_body_do_not_crash():
    result = triage_message({
        "sender": "prospect@example.com",
    })

    assert result.route == "auto_draft"
    assert result.draft is not None
