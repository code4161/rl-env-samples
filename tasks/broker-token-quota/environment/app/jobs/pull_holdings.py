"""Scheduled job: snapshot broker holdings to /var/lib/trading/holdings.json."""

import json
import os
import sys

sys.path.insert(0, "/app")

from brokerauth import BrokerAuthError, config, get_token, transport  # noqa: E402

OUT = "/var/lib/trading/holdings.json"


def main():
    try:
        token = get_token()
    except BrokerAuthError as exc:
        print(f"holdings: no token: {exc}", file=sys.stderr)
        return 1
    status, body = transport.get_json(config.BASE_URL + "/v1/holdings", token, timeout=10)
    if status != 200:
        print(f"holdings: HTTP {status}: {body[:200]}", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(json.loads(body), fh, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
