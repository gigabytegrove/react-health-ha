#!/usr/bin/env python3
"""Run a one-time read-only probe; credentials are never command-line arguments."""
import argparse
import getpass
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "react_health"))
from core import AuthError, Client, TransportError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token-type", choices=("id", "access"), default="id")
    args = parser.parse_args()
    try:
        email = input("React Health Plus email: ").strip()
        password = getpass.getpass("React Health Plus password: ")
        result = Client(email, password, args.token_type).poll()
    except (AuthError, TransportError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        return 130
    print(json.dumps({"token_type": args.token_type, **result}, indent=2))
    return 0 if all(item["outcome"] == "json_received" for item in result["routes"].values()) else 2


if __name__ == "__main__":
    sys.exit(main())
