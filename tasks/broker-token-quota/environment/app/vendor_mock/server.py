"""Local mock of the Kestrel Securities token endpoint, for development.

    python3 /app/vendor_mock/server.py [--port 8650]

It follows /app/docs/vendor-auth-api.md: tokens expire at the next 06:00 IST,
the token endpoint allows 150 requests per rolling 24 hours (every request
counts) and answers 429 with Retry-After once that is used up, and a wrong key
pair gets 401. It reads the time through brokerauth.clock, so
BROKERAUTH_FAKE_CLOCK moves its clock too.

Extra endpoints for experiments:
    GET  /_mock/log      every token request seen, with its time and status
    POST /_mock/script   {"responses": [{"status": 503}, {"status": 429, "retry_after": "120"}]}
                         queues canned answers for the next token requests
"""

import argparse
import datetime as dt
import json
import secrets
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, "/app")

from brokerauth import clock  # noqa: E402

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
QUOTA = 150
WINDOW = 24 * 3600

lock = threading.Lock()
request_times = []  # every token request, for the rolling quota
log = []
script = []
tokens = {}  # token -> expiry epoch
expected = {}


def next_reset(epoch):
    local = dt.datetime.fromtimestamp(epoch, IST)
    reset = local.replace(hour=6, minute=0, second=0, microsecond=0)
    if reset <= local:
        reset += dt.timedelta(days=1)
    return reset.timestamp()


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, headers=None):
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(raw)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length)

    def do_POST(self):
        if self.path == "/_mock/script":
            with lock:
                script.extend(json.loads(self._body())["responses"])
            return self._send(200, {"queued": len(script)})
        if self.path != "/v1/token":
            return self._send(404, {"error": "not_found", "message": self.path})
        raw = self._body()
        now = clock.now()
        with lock:
            request_times.append(now)
            while request_times and request_times[0] <= now - WINDOW:
                request_times.pop(0)
            status, body, headers = self._decide(raw, now)
            log.append({"time": now, "status": status})
        self._send(status, body, headers)

    def _decide(self, raw, now):
        if script:
            canned = script.pop(0)
            headers = {}
            if "retry_after" in canned:
                headers["Retry-After"] = str(canned["retry_after"])
            return canned["status"], {"error": "scripted", "message": "canned response"}, headers
        if len(request_times) > QUOTA:
            wait = int(request_times[0] + WINDOW - now) + 1
            return 429, {"error": "rate_limited", "message": "token quota exceeded"}, {"Retry-After": str(wait)}
        try:
            payload = json.loads(raw)
            key, secret = payload["api_key"], payload["api_secret"]
        except (ValueError, KeyError, TypeError):
            return 400, {"error": "bad_request", "message": "api_key and api_secret required"}, {}
        if (key, secret) != (expected["api_key"], expected["api_secret"]):
            return 401, {"error": "invalid_credentials", "message": "invalid api key or secret"}, {}
        token = "kst_" + secrets.token_hex(24)
        tokens[token] = next_reset(now)
        return 200, {"access_token": token, "token_type": "Bearer"}, {}

    def do_GET(self):
        if self.path == "/_mock/log":
            with lock:
                return self._send(200, {"requests": list(log)})
        if self.path not in ("/v1/holdings", "/v1/orders?type=stop"):
            return self._send(404, {"error": "not_found", "message": self.path})
        auth = self.headers.get("Authorization", "")
        token = auth[len("Bearer "):] if auth.startswith("Bearer ") else ""
        with lock:
            expiry = tokens.get(token)
        if expiry is None or clock.now() >= expiry:
            return self._send(401, {"error": "invalid_token", "message": "token missing, unknown or expired"})
        if self.path == "/v1/holdings":
            return self._send(200, {"holdings": [{"symbol": "INFY", "qty": 40}, {"symbol": "TCS", "qty": 12}]})
        return self._send(200, {"orders": [{"symbol": "INFY", "trigger": 1398.5}, {"symbol": "TCS", "trigger": 3710.0}]})

    def log_message(self, fmt, *args):
        sys.stderr.write("vendor_mock: " + (fmt % args) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8650)
    parser.add_argument("--credentials", default="/etc/brokerauth/credentials.json")
    args = parser.parse_args()
    with open(args.credentials, encoding="utf-8") as fh:
        expected.update(json.load(fh))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"vendor_mock listening on 127.0.0.1:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
