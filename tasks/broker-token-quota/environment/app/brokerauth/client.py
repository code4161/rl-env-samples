"""Access-token helper shared by every scheduled job on the trading host."""

import json
import time

from . import config, transport


class BrokerAuthError(Exception):
    """Raised when an access token cannot be obtained."""


# The token is kept for the life of the process so repeated calls inside a
# job do not hit the token endpoint again.
_client_token = None


def _load_credentials():
    with open(config.CREDENTIALS_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def _mint():
    creds = _load_credentials()
    status, _headers, body = transport.post_json(
        config.BASE_URL + "/v1/token",
        {"api_key": creds["api_key"], "api_secret": creds["api_secret"]},
    )
    if status != 200:
        raise BrokerAuthError(f"token request failed: HTTP {status}: {body[:200]!r}")
    return json.loads(body)["access_token"]


def get_token():
    """Return an access token for the broker API."""
    global _client_token
    if _client_token is not None:
        return _client_token
    last_error = None
    for attempt in range(3):
        try:
            _client_token = _mint()
            return _client_token
        except Exception as exc:  # retry anything, the endpoint is flaky at open
            last_error = exc
            time.sleep(1 + attempt)
    raise BrokerAuthError(f"could not obtain a token after 3 attempts: {last_error}")
