#!/usr/bin/env python3
"""Test that the dynamic capability list is generated from tool docstrings.

Run from project root: python3 scripts/test_dynamic_prompt.py
No AWS or Amadeus required; only tests prompt generation.
"""

import sys
from pathlib import Path

# Ensure project root is on path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Import after path is set (may still load config/boto3 via src.__init__)
try:
    from src.prompts import get_capability_list, get_agent_prompt
except Exception as e:
    print("Import failed (install deps: pip install -r requirements.txt):", e)
    sys.exit(1)


def main():
    print("=" * 60)
    print("Dynamic capabilities test")
    print("=" * 60)

    print("\n1. Generated capability list (from tool docstrings):\n")
    cap = get_capability_list("travel")
    print(cap)

    print("\n2. Full prompt (first ~1400 chars) – 'Your Capabilities' is injected:\n")
    prompt = get_agent_prompt("travel")
    print(prompt[:1400])
    print("\n... [rest of prompt omitted]\n")

    print("3. Check: capability section contains tool names from registry:")
    tool_names = [
        "search_flights",
        "get_flight_details",
        "get_current_date",
        "search_destination_tips",
        "get_user_profile",
        "get_user_bookings",
        "get_user_spending_summary",
        "get_travel_deals",
        "store_fact",
        "recall_facts",
    ]
    for name in tool_names:
        mark = "✓" if name in prompt else "✗"
        print(f"   {mark} {name}")
    print("\nDone.")


if __name__ == "__main__":
    main()
