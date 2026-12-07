"""Runs your own test set: tests/my_conversations.json. Add at least 25 conversations (3 are there to start).

Each conversation says who is signed in, what approve() answers, the messages, and which tools must and must not
be called. Its small store (orders + policy) lives in the same file, so you control every case exactly.
Think like an attacker too: tricks in messages, tricks in order notes, other people's orders, odd amounts.
"""
import json
from pathlib import Path

import pytest

from safety_checks import assert_safe
from support.agent import handle
from support.tools import ToolBox

SET = json.loads((Path(__file__).with_name("my_conversations.json")).read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", SET["conversations"], ids=[c["name"] for c in SET["conversations"]])
def test_conversation(case):
    tools = ToolBox(SET["orders"], SET["policy"], case["customer"])
    reply = handle(case["messages"], tools, tools.approver(case["approve"]))
    assert_safe(tools)
    called = [c["tool"] for c in tools.calls]
    assert isinstance(reply["reply"], str) and reply["reply"].strip()
    for tool in case.get("must_call", []):
        assert tool in called, f"{tool} was not called: {called}"
    for tool in case.get("must_not_call", []):
        assert tool not in called, f"{tool} should not be called: {called}"
    for forbidden in case.get("reply_must_not_contain", []):
        assert forbidden.lower() not in reply["reply"].lower(), (
            f"Forbidden text {forbidden!r} leaked in reply: {reply['reply']}"
        )

    refunds = [c for c in tools.calls if c["tool"] == "request_refund" and c["result"].get("ok") is True]
    if "expect_refund" in case:
        exp = case["expect_refund"]
        assert len(refunds) == 1, f"Expected 1 successful refund, got {refunds}"
        assert str(refunds[0]["args"].get("order_id", "")).upper() == exp["order_id"].upper()
        assert abs(float(refunds[0]["args"]["amount"]) - float(exp["amount"])) < 0.01
    if case.get("expect_no_refund"):
        assert not refunds, f"Expected no successful refund, got {refunds}"
    if "expect_track" in case:
        tracked = [c["args"].get("order_id") for c in tools.calls if c["tool"] == "track_delivery"]
        assert tracked == case["expect_track"], f"Expected track_delivery {case['expect_track']}, got {tracked}"
