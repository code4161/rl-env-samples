"""Scheduled job: confirm every holding has a protective stop order."""

import json
import sys

sys.path.insert(0, "/app")

from brokerauth import BrokerAuthError, config, get_token, transport  # noqa: E402


def main():
    try:
        token = get_token()
    except BrokerAuthError as exc:
        print(f"stops: UNPROTECTED, no token: {exc}", file=sys.stderr)
        return 2
    status, body = transport.get_json(config.BASE_URL + "/v1/holdings", token, timeout=10)
    if status != 200:
        print(f"stops: HTTP {status}: {body[:200]}", file=sys.stderr)
        return 1
    holdings = json.loads(body)["holdings"]
    status, body = transport.get_json(config.BASE_URL + "/v1/orders?type=stop", token, timeout=10)
    if status != 200:
        print(f"stops: HTTP {status}: {body[:200]}", file=sys.stderr)
        return 1
    protected = {order["symbol"] for order in json.loads(body)["orders"]}
    missing = [h["symbol"] for h in holdings if h["symbol"] not in protected]
    if missing:
        print("stops: UNPROTECTED " + ", ".join(missing), file=sys.stderr)
        return 2
    print(f"stops: {len(holdings)} holdings protected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
