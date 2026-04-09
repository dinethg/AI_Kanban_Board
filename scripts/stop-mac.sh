#!/usr/bin/env bash
set -euo pipefail

docker stop pm-app >/dev/null 2>&1 || true
docker rm -f pm-app >/dev/null 2>&1 || true
echo "Container pm-app has been stopped and removed."
