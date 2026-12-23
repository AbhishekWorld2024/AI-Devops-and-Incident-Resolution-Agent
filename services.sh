#!/bin/bash
set -eu
cd "$(dirname "$0")"
bash service.sh grafana &
g=$!
bash service.sh prometheus &
p=$!
trap 'kill "$g" "$p" 2>/dev/null || true' EXIT
wait
