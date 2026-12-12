# Kestrel Securities Trading API: authentication and limits

API version 3. Base URL for production is https://api.kestrel.example/; the mock
used on this host listens on http://127.0.0.1:8650/.

## Access tokens

Every API call carries a bearer token in the Authorization header. Tokens are
obtained from the token endpoint with the API key and secret shown in the
developer console.

    POST /v1/token
    Content-Type: application/json

    {"api_key": "<key>", "api_secret": "<secret>"}

A successful response is HTTP 200:

    {"access_token": "<opaque string>", "token_type": "Bearer"}

### Token lifetime

All access tokens expire at the daily session reset, 06:00 Asia/Kolkata
(IST, UTC+05:30). A token is valid from the moment it is issued until the next
06:00 IST after its issue time, and is rejected from 06:00:00 IST onwards. The
lifetime does not depend on when the token was issued: a token issued at
21:00 IST lives for nine hours, and a token issued at 05:59 IST lives for one
minute.

Issuing a new token does not revoke tokens issued earlier the same day. Any
number of processes may use the same token concurrently.

### Errors

| Status | Meaning | What to do |
|---|---|---|
| 400 | Malformed request body | Fix the request. |
| 401 | The API key or secret is invalid, disabled or expired | Do not retry with the same key pair. It stays invalid until it is replaced in the developer console. |
| 429 | Rate limited, see below | Wait until the time given by Retry-After. |
| 500, 502, 503, 504 | Temporary failure, most often during the 06:00 reset | Retry later. |

Error responses carry a JSON body {"error": "<code>", "message": "<text>"}.

## Rate limits

| API group | Per second | Per minute |
|---|---|---|
| Orders (place, modify, cancel) | 10 | 250 |
| Live data (quotes, depth, LTP) | 10 | 300 |
| Non-trading (holdings, positions, profile) | 20 | 500 |

Limits apply per API key. A request over a limit is answered with HTTP 429 and
is not executed.

Note: the token endpoint POST /v1/token is also limited to 150 requests per
API key in any rolling 24 hours. Every request to the endpoint counts toward
this limit, including requests rejected with 401 or 429. While the limit is
exceeded the endpoint answers 429 to every request, so a client that retries
on 429 keeps itself locked out.

### Retry-After

A 429 response always carries a Retry-After header as defined in RFC 9110
section 10.2.3. Its value is either a number of seconds or an HTTP-date, for
example:

    Retry-After: 120
    Retry-After: Tue, 10 Mar 2026 01:30:00 GMT

Requests sent before that time are rejected again and counted again.

## Holdings and orders

    GET /v1/holdings              {"holdings": [{"symbol": ..., "qty": ...}]}
    GET /v1/orders?type=stop      {"orders": [{"symbol": ..., "trigger": ...}]}

Both return 401 when the bearer token is missing, unknown or expired.
