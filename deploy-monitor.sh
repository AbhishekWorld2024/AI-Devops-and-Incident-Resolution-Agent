#!/bin/bash
set -euo pipefail
k() { kubectl --context kind-dwell-lab -n monitoring "$@"; }
k create configmap investigator-code --from-file=agent.py --from-file=monitor.py --from-file=cluster.py --dry-run=client -o yaml | k apply -f -
k create configmap investigator-history --from-file=history --dry-run=client -o yaml | k apply -f -
kubectl --context kind-dwell-lab apply -f observer.yaml
k rollout restart deployment/investigator
k rollout status deployment/investigator --timeout=90s
