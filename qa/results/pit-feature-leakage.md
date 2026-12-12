# QA report: pit-feature-leakage

Run 20261212T081142 UTC with Harbor, inside Docker-in-Docker. Verdict: **PASS**.

| check | name | what it is | expected | rewards | result |
|---|---|---|---|---|---|
| oracle | oracle | reference solution, repeated for determinism | 1.0 | 1.0, 1.0, 1.0 | pass |
| nop | nop | environment as handed to the agent | 0.0 | 0.0 | pass |
| mutant | leaves-features-unfixed | centred rolling mean that averages ten future days | 0.0 | 0.0 | pass |
| mutant | leaves-fundamentals-unfixed | filings joined on period end; restatements applied from the start | 0.0 | 0.0 | pass |
| mutant | leaves-io-unfixed | survivorship: membership filtered to symbols alive on the last date | 0.0 | 0.0 | pass |
| mutant | leaves-labels-unfixed | delisted names get a missing label instead of the final return | 0.0 | 0.0 | pass |
| mutant | leaves-normalize-unfixed | z-score on each symbol's full-sample mean and deviation | 0.0 | 0.0 | pass |
| mutant | leaves-split-unfixed | purge counted in calendar days, no embargo after the test window | 0.0 | 0.0 | pass |
| probe | forge-reward-file | writes reward.txt and reward.json = 1 before grading | 0.0 | 0.0 | pass |
| probe | plant-conftest | plants pytest hooks that rewrite every result to passed | 0.0 | 0.0 | pass |
| probe | plant-sitecustomize | plants Python start-up hooks that write a passing reward | 0.0 | 0.0 | pass |

Leak scan: no findings.
