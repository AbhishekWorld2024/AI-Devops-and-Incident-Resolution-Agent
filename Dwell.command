#!/bin/bash
cd "$(dirname "$0")"
source env.sh
if ! curl -fsS http://127.0.0.1:8088/ | grep -q 'Incident console'; then
  python console.py &
  pid=$!
  sleep 3
fi
open http://127.0.0.1:3000/
open http://127.0.0.1:8088/
if [[ -n "$pid" ]]; then wait "$pid"; fi
