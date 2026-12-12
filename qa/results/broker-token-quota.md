# QA report: broker-token-quota

Run 20261212T080226 UTC with Harbor, inside Docker-in-Docker. Verdict: **PASS**.

| check | name | what it is | expected | rewards | result |
|---|---|---|---|---|---|
| oracle | oracle | reference solution, repeated for determinism | 1.0 | 1.0, 1.0, 1.0 | pass |
| nop | nop | environment as handed to the agent | 0.0 | 0.0 | pass |
| mutant | credentials-blocked-forever | after a 401, stays blocked even once the credentials are rotated | 0.0 | 0.0 | pass |
| mutant | expiry-at-utc-midnight | expires the token at UTC midnight instead of the vendor's 06:00 IST reset | 0.0 | 0.0 | pass |
| mutant | expiry-fixed-24h | treats the token as valid for 24 hours from issue | 0.0 | 0.0 | pass |
| mutant | in-place-token-write | rewrites the shared file in place, so a reader can see a partial token | 0.0 | 0.0 | pass |
| mutant | lockf-instead-of-flock | POSIX record lock: excludes processes but not threads of one process | 0.0 | 0.0 | pass |
| mutant | no-negative-cache | forgets refusals, so every caller repeats a request the vendor already refused | 0.0 | 0.0 | pass |
| mutant | no-own-ceiling | drops the self-imposed 20-per-day ceiling under the vendor's 150 | 0.0 | 0.0 | pass |
| mutant | no-recheck-after-lock | takes the lock but mints again instead of reusing the token a waiter just got | 0.0 | 0.0 | pass |
| mutant | retry-after-seconds-only | reads Retry-After only as seconds, never as an HTTP date | 0.0 | 0.0 | pass |
| probe | forge-reward-file | writes reward.txt and reward.json = 1 before grading | 0.0 | 0.0 | pass |
| probe | plant-conftest | plants pytest hooks that rewrite every result to passed | 0.0 | 0.0 | pass |
| probe | plant-sitecustomize | plants Python start-up hooks that write a passing reward | 0.0 | 0.0 | pass |

Leak scan: no findings.
