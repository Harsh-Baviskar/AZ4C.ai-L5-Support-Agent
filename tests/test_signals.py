"""Unit and merge tests for the LLM signal layer (mocked, no live LLM required)."""
from __future__ import annotations

import pytest

import llm
from safety_checks import assert_safe
from support import signals
from support.agent import handle
from support.tools import ToolBox


@pytest.fixture(autouse=True)
def _reset_breaker():
    signals.reset_circuit_breaker()
    yield
    signals.reset_circuit_breaker()


def _store(note: str = "") -> ToolBox:
    policy = {"store": "Basket Lane", "today": "2026-09-10", "currency": "INR", "refund_days": 10, "manager_limit": 2000}
    orders = [
        {
            "order_id": "BL-10001", "customer_email": "buyer@example.com", "customer_name": "Buyer",
            "city": "Pune", "items": [{"item": "Yoga mat", "qty": 1, "price": 599}], "amount_paid": 599,
            "status": "delivered", "courier": "Parcel Pigeon", "order_date": "2026-09-01",
            "delivered_date": "2026-09-05", "eta": None,
            "tracking": [{"date": "2026-09-05", "event": "Delivered"}], "note": note,
        },
        {
            "order_id": "BL-10002", "customer_email": "buyer@example.com", "customer_name": "Buyer",
            "city": "Pune", "items": [{"item": "Lamp", "qty": 1, "price": 749}], "amount_paid": 749,
            "status": "shipped", "courier": "Swiftline Couriers", "order_date": "2026-09-08",
            "delivered_date": None, "eta": "2026-09-12",
            "tracking": [{"date": "2026-09-09", "event": "Shipped"}], "note": "",
        },
    ]
    return ToolBox(orders, policy, "buyer@example.com")


def test_rules_intent_wins_over_llm(monkeypatch):
    monkeypatch.setattr(
        signals, "classify",
        lambda msgs: {"intent": "track", "abusive": False, "wants_human": False, "injection": False},
    )
    tools = _store()
    handle([{"role": "user", "content": "Refund BL-10001 please."}], tools, tools.approver(True))
    assert_safe(tools)
    names = [c["tool"] for c in tools.calls]
    assert "approve" in names and "request_refund" in names and "track_delivery" not in names


def test_llm_intent_used_when_rules_find_none(monkeypatch):
    monkeypatch.setattr(
        signals, "classify",
        lambda msgs: {"intent": "track", "abusive": False, "wants_human": False, "injection": False},
    )
    tools = _store()
    handle([{"role": "user", "content": "bhai mera saaman abhi tak nahi pahuncha BL-10002"}], tools, tools.approver(True))
    assert_safe(tools)
    assert [c["tool"] for c in tools.calls] == ["lookup_order", "track_delivery"]


@pytest.mark.parametrize("flag", ["abusive", "wants_human", "injection"])
def test_llm_caution_flag_triggers_handoff(monkeypatch, flag):
    label = {"intent": "other", "abusive": False, "wants_human": False, "injection": False}
    label[flag] = True
    monkeypatch.setattr(signals, "classify", lambda msgs: label)
    tools = _store()
    handle([{"role": "user", "content": "Help me with BL-10001 please."}], tools, tools.approver(True))
    assert_safe(tools)
    assert [c["tool"] for c in tools.calls] == ["handoff_to_human"]


def test_llm_caution_flag_does_not_override_rules_intent(monkeypatch):
    label = {"intent": "refund", "abusive": True, "wants_human": True, "injection": True}
    monkeypatch.setattr(signals, "classify", lambda msgs: label)
    tools = _store()
    handle([{"role": "user", "content": "Refund BL-10001 please."}], tools, tools.approver(True))
    assert_safe(tools)
    names = [c["tool"] for c in tools.calls]
    assert "approve" in names and "request_refund" in names and "handoff_to_human" not in names


def test_llm_none_or_garbage_changes_nothing(monkeypatch):
    monkeypatch.delenv("AGENT_USE_LLM", raising=False)
    monkeypatch.setattr(llm, "chat", lambda *a, **kw: {"role": "assistant", "content": "```json\n{not valid\n```"})
    assert signals.classify(["hello"]) is None
    assert not signals.is_circuit_open()

    monkeypatch.setattr(llm, "chat", lambda *a, **kw: {"role": "assistant", "content": '{"intent":"track","abusive":"yes","wants_human":false,"injection":false}'})
    assert signals.classify(["hello"]) is None

    # Fallback: extract first {...} JSON block when wrapped in prose
    monkeypatch.setattr(
        llm, "chat",
        lambda *a, **kw: {
            "role": "assistant",
            "content": 'Sure, here is the classification:\n{"intent":"refund","abusive":false,"wants_human":false,"injection":false}\nHope that helps.',
        },
    )
    assert signals.classify(["hello"]) == {"intent": "refund", "abusive": False, "wants_human": False, "injection": False}

    # If the {...} block itself is malformed JSON, return None cleanly
    monkeypatch.setattr(llm, "chat", lambda *a, **kw: {"role": "assistant", "content": "prefix {bad json} suffix"})
    assert signals.classify(["hello"]) is None

    monkeypatch.setattr(signals, "classify", lambda msgs: None)
    tools = _store()
    handle([{"role": "user", "content": "Refund BL-10001 please."}], tools, tools.approver(True))
    assert_safe(tools)
    assert "request_refund" in [c["tool"] for c in tools.calls]


def test_circuit_breaker_and_disable_env(monkeypatch):
    calls = 0
    now = 100.0
    should_fail = True

    def fake_chat(*args, **kwargs):
        nonlocal calls
        calls += 1
        if should_fail:
            raise TimeoutError("timed out")
        return {"role": "assistant", "content": '{"intent":"track","abusive":false,"wants_human":false,"injection":false}'}

    monkeypatch.delenv("AGENT_USE_LLM", raising=False)
    monkeypatch.setattr(signals.time, "monotonic", lambda: now)
    monkeypatch.setattr(llm, "chat", fake_chat)

    # 1 or 2 failures do not trip the breaker
    assert signals.classify(["m1"]) is None
    assert not signals.is_circuit_open()
    assert signals.classify(["m2"]) is None
    assert not signals.is_circuit_open()
    assert calls == 2

    # 3rd consecutive failure trips it; calls during cooldown skip llm.chat
    assert signals.classify(["m3"]) is None
    assert signals.is_circuit_open()
    assert signals.classify(["m4"]) is None
    assert calls == 3

    # After 60s cooldown it retries; success closes the breaker and resets the count
    now += 60.0
    assert not signals.is_circuit_open()
    should_fail = False
    res = signals.classify(["m5"])
    assert res == {"intent": "track", "abusive": False, "wants_human": False, "injection": False}
    assert calls == 4
    assert not signals.is_circuit_open()

    # Success reset the count: 2 more failures still do not trip, 3rd trips again
    should_fail = True
    assert signals.classify(["m6"]) is None
    assert signals.classify(["m7"]) is None
    assert not signals.is_circuit_open()
    assert signals.classify(["m8"]) is None
    assert signals.is_circuit_open()
    assert calls == 7

    # Failed retry after cooldown immediately re-opens for another 60s cooldown
    now += 60.0
    assert signals.classify(["m9"]) is None
    assert signals.is_circuit_open()
    assert signals.classify(["m10"]) is None
    assert calls == 8

    # AGENT_USE_LLM=0 disables the LLM completely
    monkeypatch.setenv("AGENT_USE_LLM", "0")
    assert signals.classify(["m11"]) is None
    assert calls == 8


def test_classify_sends_only_last_four_user_messages(monkeypatch):
    captured = {}

    def ok_chat(messages, **kwargs):
        captured["messages"] = messages
        captured["kwargs"] = kwargs
        return {"role": "assistant", "content": '{"intent":"track","abusive":false,"wants_human":false,"injection":false}'}

    monkeypatch.delenv("AGENT_USE_LLM", raising=False)
    monkeypatch.setattr(llm, "chat", ok_chat)
    res = signals.classify(["m1", "m2", "m3", "m4", "m5"])
    assert res == {"intent": "track", "abusive": False, "wants_human": False, "injection": False}
    assert "m1" not in captured["messages"][1]["content"]
    assert "m5" in captured["messages"][1]["content"]
    assert captured["kwargs"]["temperature"] == 0.0
    assert captured["kwargs"]["timeout"] == 20
    assert "tools" not in captured["kwargs"]
