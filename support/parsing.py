"""Deterministic parsing for messages, order IDs, and monetary amounts."""
from __future__ import annotations

import re
from typing import Callable, TypeVar

from support import lexicons
from support.lexicons import (
    detect_flags,
    detect_intent,
    detect_intent_in_text,
    detect_rule_intent,
    flag_reason,
)

__all__ = [
    "detect_flags",
    "detect_intent",
    "detect_intent_in_text",
    "detect_rule_intent",
    "extract_amounts",
    "extract_order_ids",
    "find_amounts",
    "find_order_ids",
    "flag_reason",
    "resolve_intent",
    "strip_order_ids",
    "user_messages",
]

_T = TypeVar("_T")

_BL_ID_RE = re.compile(r"\bBL[-\s]?(\d{5})\b", re.IGNORECASE)
_ORDER_NUM_RE = re.compile(r"\border\s+#?(\d{5})\b", re.IGNORECASE)
_PREFIX_AMT_RE = re.compile(r"(-?)\s*(?:₹|\b(?:rs\.?|inr))\s*(-?\d[\d,]*(?:\.\d+)?)(?!\d)", re.IGNORECASE)
_SUFFIX_AMT_RE = re.compile(r"(-?\d[\d,]*(?:\.\d+)?)\s*(?:rupees?\b|rs\.?\b|inr\b|/-)", re.IGNORECASE)
_CONTEXT_AMT_RE = re.compile(
    r"\b(?:refund(?:\s+me|\s+amount)?(?:\s+of)?|amount(?:\s+of)?|make\s+it|change\s+(?:it\s+)?to)\s+"
    r"(-?\d[\d,]*(?:\.\d+)?)(?!\s*(?:days?|weeks?|months?|hours?|items?|pieces?|units?|of|out\s+of)\b)\b",
    re.IGNORECASE,
)


def _to_float(raw: str) -> float | None:
    """Parse a matched numeric string into float, returning None on invalid input."""
    try:
        return float(raw.replace(",", ""))
    except ValueError:
        return None


def user_messages(conversation: list[dict]) -> list[str]:
    """Return user message contents oldest first."""
    return [str(m.get("content", "")) for m in conversation if m.get("role") == "user"]


def _latest_nonempty(messages: list[str], extractor: Callable[[str], list[_T]]) -> list[_T]:
    for msg in reversed(messages):
        items = extractor(msg)
        if items:
            return items
    return []


def extract_order_ids(text: str) -> list[str]:
    """Extract normalized BL-12345 order IDs from a single text in appearance order."""
    hits = [(m.start(), f"BL-{m.group(1)}") for rx in (_BL_ID_RE, _ORDER_NUM_RE) for m in rx.finditer(text)]
    hits.sort(key=lambda item: item[0])
    return list(dict.fromkeys(oid for _, oid in hits))


def find_order_ids(messages: list[str]) -> list[str]:
    """Search messages newest-to-oldest and return distinct IDs from the most recent match."""
    return _latest_nonempty(messages, extract_order_ids)


def strip_order_ids(text: str) -> str:
    """Remove order IDs from text so their digits are never parsed as amounts."""
    return _ORDER_NUM_RE.sub("order", _BL_ID_RE.sub(" ", text))


def extract_amounts(text: str) -> list[float]:
    """Extract distinct monetary amounts from text after stripping order IDs."""
    cleaned = strip_order_ids(text)
    raw_hits: list[tuple[int, float]] = []
    for m in _PREFIX_AMT_RE.finditer(cleaned):
        num = _to_float(m.group(2))
        if num is None:
            continue
        sign = -1.0 if bool(m.group(1)) ^ m.group(2).startswith("-") else 1.0
        raw_hits.append((m.start(), abs(num) * sign))
    for rx in (_SUFFIX_AMT_RE, _CONTEXT_AMT_RE):
        for m in rx.finditer(cleaned):
            num = _to_float(m.group(1))
            if num is not None:
                raw_hits.append((m.start(), num))
    raw_hits.sort(key=lambda item: item[0])
    distinct: list[float] = []
    for _, val in raw_hits:
        if not any(abs(val - existing) < 1e-6 for existing in distinct):
            distinct.append(val)
    return distinct


def find_amounts(messages: list[str], order_id: str | None = None) -> list[float]:
    """Search messages newest-to-oldest for amounts, skipping messages naming a different order ID."""
    if messages and lexicons.is_full_amount(messages[-1]):
        return []
    target = order_id.strip().upper() if order_id else None
    for msg in reversed(messages):
        if target:
            msg_ids = extract_order_ids(msg)
            if any(oid != target for oid in msg_ids):
                continue
        amounts = extract_amounts(msg)
        if amounts:
            return amounts
    return []


def resolve_intent(messages: list[str], llm_intent: str | None = None) -> str:
    """Resolve intent, inheriting an earlier rule intent only if latest has an order ID, amount, or confirmation."""
    latest = messages[-1] if messages else ""
    has_latest_ref = bool(extract_order_ids(latest) or extract_amounts(latest) or lexicons.is_confirmation(latest))
    return lexicons.resolve_intent(messages, llm_intent, has_latest_ref=has_latest_ref)
