"""Minimal JSON-over-HTTP helper built on the standard library."""

import json
import urllib.error
import urllib.request


def post_json(url, payload, timeout=None):
    """POST a JSON body and return (status, headers, body_text).

    HTTP error statuses are returned, not raised. Network failures raise
    whatever urllib raises.
    """
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, dict(response.headers), response.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        return err.code, dict(err.headers), body


def get_json(url, token, timeout=None):
    """GET a JSON resource with a bearer token and return (status, body_text)."""
    request = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {token}", "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode("utf-8", errors="replace")
