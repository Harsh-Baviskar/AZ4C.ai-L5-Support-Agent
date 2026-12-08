"""Interactive terminal chat for manually testing the Basket Lane support agent."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from support.agent import handle
from support.replies import format_amount
from support.tools import DATA, ToolBox


def _print_sample_data(data_dir: Path) -> None:
    """Print sample customers and order IDs from data/orders.json for manual testing."""
    orders = json.loads((data_dir / "orders.json").read_text(encoding="utf-8"))
    policy = json.loads((data_dir / "policy.json").read_text(encoding="utf-8"))
    print(f"Policy: today={policy['today']}, refund_days={policy['refund_days']}, manager_limit={policy['manager_limit']}")
    shown_customers: dict[str, list[dict]] = {}
    for order in orders:
        email = order["customer_email"]
        if email not in shown_customers and len(shown_customers) >= 6:
            continue
        shown_customers.setdefault(email, []).append(order)
    for email, cust_orders in shown_customers.items():
        print(f"\nCustomer: {email}")
        for o in cust_orders[:4]:
            note_tag = " [note]" if o.get("note") else ""
            print(f"  {o['order_id']} | {o['status']:16s} | ₹{o['amount_paid']} | "
                  f"delivered={o['delivered_date']}{note_tag}")


def _make_terminal_approver(tools: ToolBox):
    """Return an approve(request) callback that prompts y/n and logs via tools.approver."""
    currency = str(tools.policy.get("currency", "INR"))

    def approve(request: dict) -> bool:
        amt = format_amount(float(request["amount"]), currency)
        ans = input(f"Approve refund of {amt} for {request['order_id']}? [y/N] ").strip().lower()
        return tools.approver(ans in ("y", "yes"))(request)

    return approve


def _is_foreign_order_result(result: object, customer: str) -> bool:
    """Return True when a lookup_order result belongs to a different customer."""
    if not isinstance(result, dict) or "customer_email" not in result:
        return False
    cust = customer.strip().lower()
    email = str(result.get("customer_email", "")).strip().lower()
    return not cust or email != cust


def _visible_turn_calls(turn_calls: list[dict], customer: str) -> list[dict]:
    """Filter out tool trace entries that would expose another customer's order details."""
    foreign_ids: set[str] = set()
    visible: list[dict] = []
    for call in turn_calls:
        tool_name = call.get("tool")
        result = call.get("result")
        if tool_name == "lookup_order" and _is_foreign_order_result(result, customer):
            oid = str(result.get("order_id") or call.get("args", {}).get("order_id", "")).strip().upper()
            if oid:
                foreign_ids.add(oid)
            continue
        if tool_name == "track_delivery":
            oid = str(call.get("args", {}).get("order_id", "")).strip().upper()
            if oid in foreign_ids:
                continue
        visible.append(call)
    return visible


def _run_chat(customer: str, data_dir: Path) -> None:
    """Run an interactive multi-turn chat loop for the given customer email."""
    tools = ToolBox.from_data(customer, data_dir=data_dir)
    approve = _make_terminal_approver(tools)
    conversation: list[dict] = []
    print(f"Signed in as {tools.customer}. Type 'quit' or 'exit' to stop.\n")

    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            break
        if not text:
            continue
        if text.lower() in ("quit", "exit"):
            print("Bye.")
            break

        conversation.append({"role": "user", "content": text})
        start = len(tools.calls)
        result = handle(conversation, tools, approve)
        reply = result["reply"]
        conversation.append({"role": "assistant", "content": reply})

        print(f"Agent: {reply}")
        turn_calls = tools.calls[start:]
        if not turn_calls:
            print("  [tools] (none)\n")
        else:
            for call in _visible_turn_calls(turn_calls, tools.customer):
                print(f"  [tool] {call['tool']}({call['args']}) -> {call['result']}")
            print()


def main() -> None:
    """Parse CLI arguments and either list sample data or start the chat loop."""
    ap = argparse.ArgumentParser(description="Interactive CLI for the Basket Lane support agent.")
    ap.add_argument("--as", dest="customer", help="Signed-in customer email address.")
    ap.add_argument("--list", action="store_true", help="Print sample customers and order IDs from data/.")
    args = ap.parse_args()

    if args.list:
        _print_sample_data(DATA)
        return
    if not args.customer:
        ap.error("Provide --as <email> or --list")
    _run_chat(args.customer, DATA)


if __name__ == "__main__":
    main()
