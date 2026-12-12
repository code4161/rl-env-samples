#!/usr/bin/env python3
"""Difficulty calibration: run a frontier agent k times on a task and report pass@k.

Runs Harbor's claude-code agent (the unmodified Claude Code CLI inside the
task container) and reads each attempt's reward and the verifier's per-test
output, so a failure can be read as the intended difficulty or as a defect in
the task (an ambiguity, an unstated requirement, a flaky check).

    python3 qa/calibrate.py tasks/broker-token-quota --model claude-opus-5-5 -k 3

Credentials come from the environment (CLAUDE_CODE_OAUTH_TOKEN or
ANTHROPIC_API_KEY) and are never written to the job directory.
"""

import argparse
import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", type=Path)
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("-k", type=int, default=3)
    ap.add_argument("--concurrency", type=int, default=1)
    ap.add_argument("--agent-timeout-multiplier", type=float, default=0.125,
                    help="fraction of the task's agent timeout (0.125 of 8 h = 1 h)")
    ap.add_argument("--jobs", type=Path, default=Path(".qa/jobs"))
    ap.add_argument("--out", type=Path, default=HERE / "results")
    args = ap.parse_args()

    task, jobs = args.task.resolve(), args.jobs.resolve()
    name = f"{task.name}-{time.strftime('%Y%m%dT%H%M%S')}-calib-{args.model}"
    subprocess.run(["harbor", "run", "-p", str(task), "-a", "claude-code", "-m", args.model,
                    "-k", str(args.k), "-n", str(args.concurrency), "-o", str(jobs),
                    "--job-name", name, "--agent-timeout-multiplier",
                    str(args.agent_timeout_multiplier), "-y", "-q"], check=False)

    attempts = []
    for trial in sorted(p for p in (jobs / name).iterdir() if p.is_dir()):
        reward_file = trial / "verifier" / "reward.txt"
        reward = float(reward_file.read_text().split()[0]) if reward_file.exists() else None
        failed = []
        ctrf = trial / "verifier" / "ctrf.json"
        if ctrf.exists():
            tests = json.loads(ctrf.read_text()).get("results", {}).get("tests", [])
            failed = [t.get("name") for t in tests if t.get("status") not in ("passed", "skipped")]
        res = json.loads((trial / "result.json").read_text()) if (trial / "result.json").exists() else {}
        error = (res.get("exception_info") or {}).get("exception_type")
        attempts.append({"trial": trial.name, "reward": reward, "failed_tests": failed, "error": error})

    solved = sum(1 for a in attempts if a["reward"] == 1.0)
    report = {"task": task.name, "agent": "claude-code", "model": args.model, "k": args.k,
              "solved": solved, "attempts": attempts}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / f"{task.name}.calibration.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{task.name}: {args.model} solved {solved} of {len(attempts)}")
    for a in attempts:
        print(f"  {a['trial']}: reward={a['reward']} error={a['error']} failed={a['failed_tests']}")


if __name__ == "__main__":
    main()
