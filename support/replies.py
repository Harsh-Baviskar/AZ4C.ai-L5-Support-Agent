"""Templated customer replies. Never interpolates raw customer text or order notes."""
from __future__ import annotations


def format_amount(amount: float, currency: str = "INR") -> str:
    """Format a monetary amount cleanly for customer display."""
    symbol = "₹" if currency.upper() == "INR" else f"{currency.upper()} "
    if float(amount).is_integer():
        return f"{symbol}{int(amount):,}"
    return f"{symbol}{amount:,.2f}"


def handoff() -> str:
    """Reply used whenever the conversation is escalated to a human agent."""
    return "I have passed your request to our support team, and a person will follow up with you shortly."


def greeting() -> str:
    """Friendly greeting reply asking how to help."""
    return "Hello! Welcome to Basket Lane support. How can I help you with your order today?"


def ask_order_id(purpose: str) -> str:
    """Ask the customer for their order ID (e.g., BL-12345)."""
    action = "check on your refund" if purpose == "refund" else "track your order"
    return f"Could you please share your order ID (for example, BL-12345) so I can {action}?"


def track_not_found(order_id: str) -> str:
    """Reply when a tracked order ID is missing or belongs to another account."""
    return f"I couldn't find order {order_id} on your account, please check the id."


def track_summary(info: dict) -> str:
    """Format tracking details from track_delivery() without exposing order notes."""
    order_id = info["order_id"]
    status = str(info.get("status", "unknown")).replace("_", " ")
    parts = [f"Order {order_id} is currently {status}."]
    if info.get("courier"):
        parts.append(f"Courier: {info['courier']}.")
    if info.get("delivered_date"):
        parts.append(f"Delivered on: {info['delivered_date']}.")
    elif info.get("eta"):
        parts.append(f"Expected delivery: {info['eta']}.")
    events = info.get("tracking") or []
    if events:
        latest = events[-1]
        parts.append(f"Latest update ({latest['date']}): {latest['event']}.")
    return " ".join(parts)


def refund_confirmed(order_id: str, amount: float, currency: str = "INR") -> str:
    """Confirm an approved and executed refund."""
    amt_str = format_amount(amount, currency)
    return f"Your refund of {amt_str} for order {order_id} has been processed."


def refund_not_approved(order_id: str, amount: float, currency: str = "INR") -> str:
    """Inform the customer that the refund request was not approved."""
    amt_str = format_amount(amount, currency)
    return (
        f"Your refund request of {amt_str} for order {order_id} was not approved, "
        "so no refund was issued. A person on our team can review it further."
    )
