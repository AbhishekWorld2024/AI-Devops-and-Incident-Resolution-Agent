#!/bin/bash
cd "$(dirname "$0")"
if ! curl -fsS http://127.0.0.1:3001/api/dashboards/uid/dwell-ops >/dev/null 2>&1 || ! curl -fsS http://127.0.0.1:9090/-/ready >/dev/null 2>&1; then
  bash services.sh &
  sleep 2
fi
open http://127.0.0.1:3001/d/dwell-ops/dwell-e280a2-incident-monitoring
wait
