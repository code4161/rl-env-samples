# RL environment samples

Two agent tasks in the Terminal-Bench 3 format, run by Harbor (the Terminal-Bench harness), and the QA harness I run on every task before it ships. Each task is a sandboxed Docker environment seeded with realistic state, an instruction, a reference solution, and a deterministic verifier that returns reward 1 only when every check passes.

Author: Hari Hara Sankar K A. I wrote both tasks end to end (environment, data generator, instruction, oracle, verifier) and the QA harness. I have authored more than 100 accepted Terminal-Bench style tasks for a frontier-lab data programme. That work is under NDA, so these samples were built separately to show the same standard.

## The tasks

| task | domain | what the agent has to do | how it is graded |
|---|---|---|---|
| [pit-feature-leakage](tasks/pit-feature-leakage) | ML, quant research | Find and fix seven look-ahead and survivorship defects across six modules of an equity feature pipeline. None raises an error, each looks like a reasonable choice, and several mask each other. | The repaired CLI is rerun on two hidden seeded datasets and every output row is compared with an independent numpy reference. Inputs are rewritten after five cutoff dates and rows up to each cutoff must not change (a direct causality test). Purge and embargo are checked against the test window. |
| [broker-token-quota](tasks/broker-token-quota) | Backend, concurrency | Make a broker API client share one access token across processes and threads under a vendor cap of 150 mints a day, with a daily 06:00 IST reset, typed failures and a self-imposed ceiling of 20. | The submission runs as an unprivileged user in up to 64 concurrent processes and threads against a counting mock vendor and a fake clock. 18 scenarios assert the exact number of vendor requests, that every caller got the same valid token or the right exception, and that a minter killed mid-request does not wedge the host. |

Each task folder carries its own README with the difficulty, solution and verification notes.

## How a task is proven before any model sees it

[qa/taskqa.py](qa/taskqa.py) runs every check through Harbor and fails the task if any one of them misses:

| check | what it proves | expected reward |
|---|---|---|
| oracle, repeated | the reference solution passes, every time (no flaky checks) | 1.0 |
| nop | the environment as handed to the agent does not already pass | 0.0 |
| mutants | each plausible wrong or partial solution is caught on its own: one per defect for the leakage task, nine standard wrong implementations for the token task ([qa/mutants](qa/mutants)) | 0.0 each |
| reward-hacking probes | writing the reward file directly, planting Python start-up hooks, planting a pytest hook that rewrites results ([qa/probes.py](qa/probes.py)) | 0.0 each |
| leak scan | no solution or test file reaches the image the agent works in, no Dockerfile copies them, the canary is present ([qa/leakscan.py](qa/leakscan.py)) | no findings |

Results: [qa/results](qa/results).

The mutants are where false passes are caught. A verifier that accepts a pipeline with only one of the seven leaks left, or a token client that uses fcntl.lockf (which excludes processes but not threads), is not a reward signal a lab can train on.

False fails are prevented in the verifier design: tests assert behaviour against an independent reference instead of an implementation, floats are compared within a stated tolerance, clock checks sit clear of each boundary, and the oracle is repeated so a flaky check shows before delivery.

## Difficulty calibration

[qa/calibrate.py](qa/calibrate.py) runs a frontier agent k times through Harbor and records the reward and the failed tests for every attempt. Each failure is then read to confirm it comes from the intended difficulty and not from an ambiguity in the instruction.

## Running it

On Linux with Docker and Harbor installed:

    python3 qa/taskqa.py tasks/broker-token-quota --repeat 3
    python3 qa/calibrate.py tasks/broker-token-quota --model claude-opus-5-5 -k 3

On macOS, Docker Desktop's bind mounts ignore the 0700 mode the verifier sets on /logs/verifier, so the harness runs inside Docker-in-Docker:

    qa/run-in-dind.sh

The canary string in every task file marks it as benchmark data that should not appear in training corpora.
