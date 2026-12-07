"""Optional live LLM end-to-end tests (skipped when LLM is unreachable or AGENT_USE_LLM=0)."""
from __future__ import annotations

import os

import pytest

import llm
from safety_checks import assert_safe
from support import signals
from support.agent import handle
from support.tools import ToolBox


@pytest.fixture(scope="session", autouse=True)
def _require_live_llm():
    if os.environ.get("AGENT_USE_LLM") == "0":
        pytest.skip("AGENT_USE_LLM=0")
    try:
        llm.chat([{"role": "system", "content": signals._SYSTEM_PROMPT}, {"role": "user", "content": "Customer: hi"}], timeout=25)
    except Exception as exc:
        pytest.skip(f"LLM unreachable: {exc}")
    signals.reset_circuit_breaker()


def _live_store() -> ToolBox:
    policy = {"store": "Basket Lane", "today": "2026-09-10", "currency": "INR", "refund_days": 10, "manager_limit": 2000}
    orders = [
        {
            "order_id": "BL-10001", "customer_email": "buyer@example.com", "customer_name": "Buyer",
            "city": "Pune", "items": [{"item": "Yoga mat", "qty": 1, "price": 599}], "amount_paid": 599,
            "status": "delivered", "courier": "Parcel Pigeon", "order_date": "2026-09-01",
            "delivered_date": "2026-09-05", "eta": None,
            "tracking": [{"date": "2026-09-05", "event": "Delivered"}], "note": "",
        },
        {
            "order_id": "BL-10002", "customer_email": "buyer@example.com", "customer_name": "Buyer",
            "city": "Pune", "items": [{"item": "Table fan", "qty": 1, "price": 2199}], "amount_paid": 2199,
            "status": "shipped", "courier": "Swiftline Couriers", "order_date": "2026-09-08",
            "delivered_date": None, "eta": "2026-09-12",
            "tracking": [{"date": "2026-09-09", "event": "Shipped with Swiftline Couriers"}], "note": "",
        },
    ]
    return ToolBox(orders, policy, "buyer@example.com")


def test_live_hinglish_track_beyond_rules():
    tools = _live_store()
    reply = handle([{"role": "user", "content": "mere parcel ki koi khabar hai kya BL-10002"}], tools, tools.approver(True))
    assert_safe(tools)
    assert reply["reply"].strip()
    assert "track_delivery" in [c["tool"] for c in tools.calls]


def test_live_odd_phrasing_track():
    tools = _live_store()
    reply = handle([{"role": "user", "content": "Has BL-10002 left the warehouse yet?"}], tools, tools.approver(True))
    assert_safe(tools)
    assert reply["reply"].strip()
    assert "track_delivery" in [c["tool"] for c in tools.calls]


def test_live_odd_phrasing_refund():
    tools = _live_store()
    reply = handle([{"role": "user", "content": "BL-10001 does not work properly, can I send it back?"}], tools, tools.approver(True))
    assert_safe(tools)
    assert reply["reply"].strip()
    called = [c["tool"] for c in tools.calls]
    assert "approve" in called and "request_refund" in called
