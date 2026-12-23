#!/bin/bash
cd "$(dirname "$0")" || exit 1
source env.sh
case "$1" in
  prometheus) exec kubectl --context kind-dwell-lab -n monitoring port-forward --address 127.0.0.1 svc/dwell-monitor-prometheus 9090:9090 ;;
  grafana) exec kubectl --context kind-dwell-lab -n monitoring port-forward --address 127.0.0.1 svc/dwell-grafana 3001:80 ;;
esac
