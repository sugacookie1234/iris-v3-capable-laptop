"""python -m iris.call setup | ring [--reason TEXT] | status"""
from __future__ import annotations

import argparse
import secrets
import sys


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="IRIS calls your phone (free: ntfy + Tailscale).")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("setup", help="Create your private ring channel and save the call address.")
    ring = sub.add_parser("ring", help="Ring your phone now and hold the call.")
    ring.add_argument("--reason", default="", help="What IRIS says first when you answer.")
    sub.add_parser("status", help="Show whether calling is set up (never the secret topic).")
    args = parser.parse_args(argv)

    from iris.local_config import effective_environment, save_updates
    from iris.call.service import CallConfig, CallError, DEFAULT_PORT, place_call
    settings = effective_environment()

    if args.command == "setup":
        topic = str(settings.get("IRIS_CALL_NTFY_TOPIC", "")).strip() or "iris-" + secrets.token_urlsafe(24)
        print("1. On your phone, install the ntfy app, tap +, and subscribe to this topic (keep it private;\n"
              "   anyone with it can make your phone ring):\n\n   " + topic + "\n\n"
              "   In the topic's settings allow it to override Do Not Disturb if you want calls at night.")
        print("2. Install Tailscale on this laptop and your phone, signed in to the same account. Then, on the\n"
              f"   laptop, run once:   tailscale serve --bg http://127.0.0.1:{DEFAULT_PORT}\n"
              "   It prints this laptop's address, like https://laptop.tail1234.ts.net")
        url = input("Paste that https address: ").strip().rstrip("/")
        login = input("Your Tailscale login (the email you signed in with): ").strip().lower()
        try:
            CallConfig.from_settings({"IRIS_CALL_NTFY_TOPIC": topic, "IRIS_CALL_PUBLIC_URL": url,
                                      "IRIS_CALL_OWNER_LOGIN": login})
        except CallError as error:
            print(error, "Nothing saved.")
            return 1
        save_updates({"IRIS_CALL_NTFY_TOPIC": topic, "IRIS_CALL_PUBLIC_URL": url, "IRIS_CALL_OWNER_LOGIN": login})
        print("Saved (encrypted). Test it: python -m iris.call ring --reason \"Testing, sir.\"")
        return 0

    if args.command == "status":
        try:
            config = CallConfig.from_settings(settings)
        except CallError as error:
            print(error)
            return 1
        print(f"Calling is set up: alerts via {config.server}, call page at {config.public_url}, "
              f"answerable only by {config.owner_login}.")
        return 0

    try:
        print("Ringing your phone…", flush=True)
        outcome = place_call(args.reason, settings)
    except CallError as error:
        print("Call failed:", error)
        return 1
    print(f"Call answered; {outcome['turns']} exchanges." if outcome["answered"]
          else "Missed call: not answered within 2 minutes (a missed-call alert was sent).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
