"""Static leak scan: nothing the verifier or the oracle knows may reach the agent.

The agent sees only what the environment image is built from. This fails a
task when:

  * any file under environment/ is byte-identical to a file under solution/
    or tests/ (an answer or a hidden check shipped into the image), or
  * the environment Dockerfile copies or mounts solution/ or tests/, or
  * the canary string is missing from instruction, solution or tests (so the
    task could be scraped into training data without a marker).
"""

import hashlib
import re
from pathlib import Path

CANARY = re.compile(r"canary GUID [0-9a-f-]{36}")


def _digests(root):
    out = {}
    if root.exists():
        for p in root.rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts:
                out.setdefault(hashlib.sha256(p.read_bytes()).hexdigest(), []).append(p)
    return out


def scan(task: Path):
    findings = []
    env = _digests(task / "environment")
    secret = {}
    for sub in ("solution", "tests"):
        for digest, paths in _digests(task / sub).items():
            secret.setdefault(digest, []).extend(paths)
    for digest, paths in env.items():
        if digest in secret:
            # an empty file or a module the task states is kept as shipped is not an answer
            if all(p.stat().st_size == 0 for p in paths):
                continue
            hidden = [str(p.relative_to(task)) for p in secret[digest]]
            if all(h.startswith("tests/pristine/") for h in hidden):
                continue  # pristine copies exist to detect tampering with shipped files
            findings.append(f"{paths[0].relative_to(task)} is identical to {', '.join(hidden)}")
    dockerfile = task / "environment" / "Dockerfile"
    if dockerfile.exists():
        for n, line in enumerate(dockerfile.read_text().splitlines(), 1):
            if re.match(r"\s*(COPY|ADD)\b", line, re.I) and re.search(r"\b(solution|tests)/", line):
                findings.append(f"environment/Dockerfile line {n} copies {line.strip()}")
    for name in ("instruction.md", "solution/solve.sh", "tests/test.sh"):
        p = task / name
        if p.exists() and not CANARY.search(p.read_text()):
            findings.append(f"{name} has no canary GUID")
    return findings


if __name__ == "__main__":
    import sys
    for t in sys.argv[1:]:
        f = scan(Path(t))
        print(t, "no findings" if not f else "\n  " + "\n  ".join(f))
