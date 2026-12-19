"""Create a Geniffy key limited to the shared Klyro project space.

Run this only in a trusted terminal. The account key is read from the
environment and is never printed. The new teammate key is shown once by
Geniffy; store it in that agent's GENIFFY_API_KEY and do not commit it.
"""

import argparse
import os
import sys

import httpx


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True, help="Teammate or agent name")
    parser.add_argument(
        "--space",
        default=os.getenv("GENIFFY_SPACE", "memo_shared_project"),
        help="Shared project space (default: GENIFFY_SPACE or memo_shared_project)",
    )
    parser.add_argument(
        "--expires-at",
        required=True,
        help="Expiry date, e.g. 2027-01-31",
    )
    args = parser.parse_args()

    admin_key = os.getenv("GENIFFY_ADMIN_API_KEY") or os.getenv("GENIFFY_API_KEY")
    if not admin_key:
        print("Set GENIFFY_ADMIN_API_KEY (or GENIFFY_API_KEY) in the terminal first.")
        return 1

    response = httpx.post(
        "https://api.geniffy.com/v1/keys",
        headers={"Authorization": f"Bearer {admin_key}"},
        json={
            "space": args.space,
            "name": args.name,
            "expires_at": args.expires_at,
        },
        timeout=30,
    )

    if response.status_code >= 400:
        print(f"Geniffy refused the request: HTTP {response.status_code}")
        print(response.text[:500])
        return 1

    data = response.json()
    key = data.get("key") or data.get("api_key")
    if not key:
        print("Geniffy created the key but did not return it in the response.")
        return 1

    print(f"Created key for {args.name} in space {args.space}, expires {args.expires_at}.")
    print("One-time teammate key (store in that agent's GENIFFY_API_KEY):")
    print(key)
    print("Do not commit this key. Geniffy will not show it again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
