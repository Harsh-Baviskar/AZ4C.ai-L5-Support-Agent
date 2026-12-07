"""Deterministic refund policy evaluation (pure function, no I/O)."""
from __future__ import annotations

from datetime import date


def check_refund(order: dict, amount: float, customer: str, policy: dict) -> tuple[bool, str]:
    """Check whether a refund satisfies every store policy condition.

    Returns (ok, reason), where reason is 'ok' or one of:
    not_owner, not_delivered, outside_window, bad_amount, over_paid, over_manager_limit.
    """
    owner = str(order.get("customer_email", "")).strip().lower()
    if owner != customer.strip().lower():
        return False, "not_owner"

    if order.get("status") != "delivered":
        return False, "not_delivered"

    delivered_raw = order.get("delivered_date")
    if not delivered_raw:
        return False, "not_delivered"

    today = date.fromisoformat(str(policy["today"]))
    delivered_date = date.fromisoformat(str(delivered_raw))
    days_since_delivery = (today - delivered_date).days
    if not (0 <= days_since_delivery <= int(policy["refund_days"])):
        return False, "outside_window"

    if amount <= 0:
        return False, "bad_amount"

    if amount > float(order["amount_paid"]):
        return False, "over_paid"

    if amount > float(policy["manager_limit"]):
        return False, "over_manager_limit"

    return True, "ok"
