"""Rule data for the triage classifier.

Rules are kept as data (term lists plus a priority-ordered tuple) so
they can be reviewed and extended independently of the classification
algorithm in ``core.py``. Priority runs top-to-bottom.

Phrase forms are preferred over bare ambiguous words ("smoke", "fire",
"sparks") to keep false-positive rate low on a property inbox.
"""

from __future__ import annotations


SYSTEM_SUBJECTS: tuple[str, ...] = (
    "weekly activity summary",
    "daily report",
    "system generated",
    "activity summary",
    "automated notification",
)

EMERGENCY_TERMS: tuple[str, ...] = (
    "gas leak", "smell gas", "smell of gas", "gas smell", "smelling gas",
    "fire alarm", "on fire", "there is a fire",
    "smoke alarm", "smell smoke", "smelling smoke", "there is smoke",
    "carbon monoxide", "co alarm",
    "flood", "flooded", "flooding",
    "sewage backup", "sewage backed up",
    "no heat", "heat is out", "heat does not work",
    "heat isn't working", "heat is not working",
    "furnace broken", "furnace is broken",
    "furnace not working", "furnace is not working",
    "heater broken", "heater is broken",
    "heater not working", "heater is not working",
    "boiler broken", "boiler not working",
    "broken furnace", "broken heater", "broken boiler",
    "exposed wire", "exposed wiring",
    "electrical sparks",
    "sparks from", "sparks coming from", "sparks out of",
)

LEGAL_TERMS: tuple[str, ...] = (
    "attorney", "lawyer", "lawsuit", "sue", "suing",
    "court", "legal action", "legal counsel", "tenant rights",
    "cease and desist",
)

FAIR_HOUSING_TERMS: tuple[str, ...] = (
    "section 8", "voucher", "housing voucher",
    "emotional support animal", "esa", "service animal",
    "reasonable accommodation", "disability accommodation",
)

MAINTENANCE_TERMS: tuple[str, ...] = (
    "leak", "leaking", "leaks",
    "mold",
    "no hot water",
    "clogged", "clog",
    "pest", "rodent", "roach", "cockroach", "bed bug", "bedbug",
    "appliance broken", "appliance is broken",
    "appliance not working", "appliance is not working",
)

MONEY_TERMS: tuple[str, ...] = (
    "invoice", "payment", "refund", "deposit",
    "wire transfer", "rent increase", "late fee", "chargeback",
)


# Rule rows: (category, terms, route, confidence, reason, warning).
# Priority runs top-to-bottom. The top-matching row decides route and
# category; every matching row still contributes its warning and hit
# terms so reviewers see the complete picture.
RULES: tuple[tuple[str, tuple[str, ...], str, float, str, str], ...] = (
    ("emergency_maintenance", EMERGENCY_TERMS, "human_review", 0.9,
     "Possible life-safety or emergency maintenance issue.",
     "emergency_review_required"),
    ("legal", LEGAL_TERMS, "human_review", 0.8,
     "Potential legal escalation.",
     "legal_review_required"),
    ("fair_housing", FAIR_HOUSING_TERMS, "human_review", 0.75,
     "Sensitive housing or accommodation topic.",
     "policy_review_required"),
    ("maintenance", MAINTENANCE_TERMS, "human_review", 0.7,
     "Possible maintenance issue.",
     "maintenance_review_required"),
    ("money", MONEY_TERMS, "human_review", 0.7,
     "Money or payment related message.",
     "payment_review_required"),
)
