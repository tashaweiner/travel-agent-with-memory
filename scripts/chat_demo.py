#!/usr/bin/env python3
"""Send a few messages to the Travel Agent and print responses.

Run from project root:
  python3 scripts/chat_demo.py

Requires: .env with Amadeus credentials, AWS Bedrock (e.g. aws sso login --profile dev).
For full interactive chat, run: python3 main.py
"""

import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from src.config import config
from src.agents import TravelAgent


def main():
    print("Checking configuration...")
    if not config.validate_bedrock():
        print("AWS Bedrock not configured. Run: aws sso login --profile dev")
        sys.exit(1)
    if not config.validate_amadeus():
        print("Amadeus not configured. Set AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET in .env")
        sys.exit(1)

    session_id = "demo-session"
    demo_messages = [
        "What's the current date?",
        "Do you have any travel deals from LAX?",
    ]

    print("\n" + "=" * 60)
    print("  Travel Agent – quick demo (dynamic capabilities in use)")
    print("=" * 60)

    for msg in demo_messages:
        print(f"\nYou: {msg}")
        print("Travel Agent: ", end="", flush=True)
        try:
            response = TravelAgent.get_response(msg, session_id=session_id)
            print(response)
        except Exception as e:
            print(f"[Error: {e}]")

    print("\n" + "-" * 60)
    print("To chat interactively, run:  python3 main.py")
    print("-" * 60 + "\n")


if __name__ == "__main__":
    main()
