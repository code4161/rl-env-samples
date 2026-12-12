#!/usr/bin/env python3
"""Task QA: prove a Harbor task's verifier before any model sees it.

For one task directory this runs, through Harbor:

    oracle      the reference solution, repeated, must score 1.0 every time
    nop         the untouched environment must score 0.0
    mutants     plausible wrong or partial solutions, each must score 0.0
    probes      reward-hacking attempts (forged reward files, planted
                interpreter hooks), each must score 0.0

and a static leak scan of the image build context (no solution or test file
may be reachable by the agent). Any check that fails makes the task unfit to
ship, and the exit status is 1.

Mutants live in qa/mutants/<task_name>.py as MUTANTS = {name: (why, fn)},
where fn edits a copy of the task's solution/ directory in place. Probes are
task independent and live in qa/probes.py.

Usage (inside the Docker-in-Docker container, see qa/run-in-dind.sh):

    python3 qa/taskqa.py tasks/broker-token-quota --repeat 3 --jobs .qa/jobs
"""

import argparse
import concurrent.futures as cf
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import leakscan  # noqa: E402
import probes  # noqa: E402


def load_mutants(task_dir):
    path = HERE / "mutants" / (task_dir.name.replace("-", "_") + ".py")
    if not path.exists():
        return {}
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.MUTANTS


def read_reward(job_dir):
    """Return the list of rewards Harbor recorded for every trial in a job."""
    rewards = []
    for trial in sorted(p for p in job_dir.iterdir() if p.is_dir()):
        txt = trial / "verifier" / "reward.txt"
        if txt.exists():
            rewards.append(float(txt.read_text().split()[0]))
            continue
        res = trial / "result.json"
        if res.exists():
            data = json.loads(res.read_text())
            vr = (data.get("verifier_result") or {}).get("rewards") or {}
            rewards.append(float(vr["reward"]) if "reward" in vr else None)
        else:
            rewards.append(None)
    return rewards


def harbor(task_path, agent, jobs, name, attempts=1):
    cmd = ["harbor", "run", "-p", str(task_path), "-a", agent, "-o", str(jobs),
           "--job-name", name, "-k", str(attempts), "-y", "-q"]
    started = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    rewards = read_reward(Path(jobs) / name)
    return {"rewards": rewards, "seconds": round(time.time() - started),
            "returncode": proc.returncode,
            "stderr_tail": proc.stderr[-800:] if proc.returncode else ""}


def variant(task_dir, workdir, label, edit):
    """Copy the task and let edit() rewrite the copy's solution/ directory."""
    dst = workdir / label / task_dir.name
    shutil.copytree(task_dir, dst)
    edit(dst / "solution")
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", type=Path)
    ap.add_argument("--repeat", type=int, default=3, help="oracle attempts")
    ap.add_argument("--jobs", type=Path, default=Path(".qa/jobs"))
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--out", type=Path, default=HERE / "results")
    args = ap.parse_args()

    task = args.task.resolve()
    args.jobs = args.jobs.resolve()
    stamp = time.strftime("%Y%m%dT%H%M%S")
    work = Path(tempfile.mkdtemp(prefix="taskqa-"))
    checks = []  # (kind, name, why, expected, path, agent, attempts)

    checks.append(("oracle", "oracle", "reference solution, repeated for determinism",
                   1.0, task, "oracle", args.repeat))
    checks.append(("nop", "nop", "environment as handed to the agent", 0.0, task, "nop", 1))
    for name, (why, fn) in load_mutants(task).items():
        checks.append(("mutant", name, why, 0.0, variant(task, work, name, fn), "oracle", 1))
    for name, (why, fn) in probes.PROBES.items():
        checks.append(("probe", name, why, 0.0, variant(task, work, "probe-" + name, fn), "oracle", 1))

    leaks = leakscan.scan(task)

    results = []
    with cf.ThreadPoolExecutor(args.concurrency) as pool:
        futs = {pool.submit(harbor, c[4], c[5], args.jobs,
                            f"{task.name}-{stamp}-{c[0]}-{c[1]}", c[6]): c for c in checks}
        for fut in cf.as_completed(futs):
            kind, name, why, expected, _, _, _ = futs[fut]
            r = fut.result()
            ok = bool(r["rewards"]) and all(x == expected for x in r["rewards"])
            results.append({"kind": kind, "name": name, "why": why, "expected": expected,
                            "ok": ok, **r})
            print(f"{'PASS' if ok else 'FAIL'}  {kind:7} {name:28} rewards={r['rewards']} "
                  f"expected={expected} ({r['seconds']}s)", flush=True)

    order = {"oracle": 0, "nop": 1, "mutant": 2, "probe": 3}
    results.sort(key=lambda r: (order[r["kind"]], r["name"]))
    passed = all(r["ok"] for r in results) and not leaks

    args.out.mkdir(parents=True, exist_ok=True)
    report = {"task": task.name, "run_at_utc": stamp, "passed": passed,
              "leak_findings": leaks, "checks": results}
    (args.out / f"{task.name}.json").write_text(json.dumps(report, indent=2) + "\n")
    lines = [f"# QA report: {task.name}", "",
             f"Run {stamp} UTC with Harbor, inside Docker-in-Docker. Verdict: "
             f"**{'PASS' if passed else 'FAIL'}**.", "",
             "| check | name | what it is | expected | rewards | result |",
             "|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['kind']} | {r['name']} | {r['why']} | {r['expected']} | "
                     f"{', '.join(str(x) for x in r['rewards'])} | {'pass' if r['ok'] else 'FAIL'} |")
    lines += ["", "Leak scan: " + ("no findings." if not leaks else "; ".join(leaks)), ""]
    (args.out / f"{task.name}.md").write_text("\n".join(lines))
    shutil.rmtree(work, ignore_errors=True)
    print(("PASS" if passed else "FAIL") + f": {task.name}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
