#!/bin/bash
# Start a privileged Docker-in-Docker container with Harbor, mount this repo at
# /work, and run the QA harness on every task. Harbor needs Docker-in-Docker
# on macOS because Docker Desktop's bind mounts ignore the 0700 mode RewardKit
# requires on /logs/verifier. Job files stay on the container's own disk for
# the same reason: a jobs directory under the Mac-mounted /work would put
# /logs/verifier back on a host mount. On a Linux host, run qa/taskqa.py directly.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME=${NAME:-rlqa}
HARBOR_VERSION=${HARBOR_VERSION:-0.24.0}

if ! docker inspect "$NAME" >/dev/null 2>&1; then
    docker run -d --privileged --name "$NAME" -v "$ROOT":/work docker:dind >/dev/null
    until docker exec "$NAME" docker info >/dev/null 2>&1; do sleep 1; done
    docker exec "$NAME" sh -c "apk add -q python3 curl bash git && \
        curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null && \
        /root/.local/bin/uv tool install -q harbor==$HARBOR_VERSION"
fi

for task in "$ROOT"/tasks/*/; do
    docker exec "$NAME" sh -c "export PATH=/root/.local/bin:\$PATH; cd /work && \
        python3 qa/taskqa.py tasks/$(basename "$task") --repeat 3 --concurrency 3 --jobs /root/qajobs"
done
