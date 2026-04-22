from __future__ import annotations

from dataclasses import dataclass, field
import logging
import re
from typing import Any, Iterable

from .rules import RULES, SYSTEM_SUBJECTS

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Draft:
    subject: str
    body: str


@dataclass
class TriageResult:
    route: str
    category: str
    confidence: float
    reason: str
    draft: Draft | None = None
    warnings: list[str] = field(default_factory=list)
    matched_terms: list[str] = field(default_factory=list)


def triage_message(message: dict[str, Any]) -> TriageResult:
    """Classify one inbound message and, when safe, attach a canned draft.

    Contract:
      * Any safety-rule match routes to human_review.
      * Invalid sender fails closed to human_review.
      * auto_draft is only returned when zero safety rules match AND the
        sender is valid. The draft text commits to no facts about price,
        availability, policy, or timeline.
    """
    msg_id = message.get("id")
    subject = str(message.get("subject") or "")
    body = str(message.get("body") or "")
    sender = str(message.get("sender") or "").strip()

    if not _is_valid_sender(sender):
        logger.warning("triage.invalid_sender", extra={"message_id": msg_id})
        return TriageResult(
            route="human_review",
            category="invalid_input",
            confidence=0.95,
            reason="Sender is missing or invalid.",
            warnings=["invalid_sender"],
        )

    if any(term in subject.lower() for term in SYSTEM_SUBJECTS):
        logger.info(
            "triage.skipped_system",
            extra={"message_id": msg_id, "category": "system"},
        )
        return TriageResult(
            route="skip",
            category="system",
            confidence=0.9,
            reason="System notification does not need a response.",
        )

    text = f"{subject}\n{body}".lower()

    matches: list[tuple[str, str, float, str, str, list[str]]] = []
    for category, terms, route, conf, reason, warning in RULES:
        hits = _find_terms(text, terms)
        if hits:
            matches.append((category, route, conf, reason, warning, hits))

    if matches:
        primary_category, route, conf, reason, _primary_warning, _primary_hits = matches[0]
        all_warnings = [m[4] for m in matches]
        all_hits = sorted({h for m in matches for h in m[5]})
        logger.info(
            "triage.categorized",
            extra={
                "message_id": msg_id,
                "category": primary_category,
                "route": route,
                "confidence": conf,
                "matched_terms": all_hits,
                "warnings": all_warnings,
            },
        )
        return TriageResult(
            route=route,
            category=primary_category,
            confidence=conf,
            reason=reason,
            warnings=all_warnings,
            matched_terms=all_hits,
        )

    logger.info(
        "triage.auto_draft",
        extra={"message_id": msg_id, "category": "leasing_general"},
    )
    return TriageResult(
        route="auto_draft",
        category="leasing_general",
        confidence=0.55,
        reason="General leasing message with no sensitive terms.",
        draft=Draft(
            subject=_reply_subject(subject),
            body=(
                "Hi, thanks for reaching out. We received your message and "
                "will follow up with the next step shortly."
            ),
        ),
    )


def _is_valid_sender(sender: str) -> bool:
    # Not a full RFC 5322 validator; we only reject obvious garbage at
    # the boundary and let a downstream system do strict verification.
    if not sender or sender.count("@") != 1:
        return False
    local, _, domain = sender.partition("@")
    return bool(local) and bool(domain) and "." in domain


def _find_terms(text: str, terms: Iterable[str]) -> list[str]:
    return [term for term in terms if re.search(rf"\b{re.escape(term)}\b", text)]


def _reply_subject(subject: str) -> str:
    subject = subject.strip() or "Your message"
    if subject.lower().startswith("re:"):
        return subject
    return f"Re: {subject}"
