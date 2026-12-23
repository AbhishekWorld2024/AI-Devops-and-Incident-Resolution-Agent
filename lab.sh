#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
k() { kubectl --context kind-dwell-lab -n dwell-lab "$@"; }
case ${1:-} in
setup)
  for tool in docker kind kubectl curl tar; do command -v "$tool" || exit 1; done
  docker info >/dev/null
  dir=$(mktemp -d)
  curl -fsSL https://codeload.github.com/AbhishekWorld2024/Apartment_Hunting_Dashboard-/tar.gz/83a469aa43e6d5df432f090487d488f56c26eb7c | tar -xz --strip-components=1 -C "$dir"
  docker build -f Dockerfile -t dwell:1.0.8 "$dir"
  docker tag dwell:1.0.8 dwell:1.0.9
  kind get clusters | grep -qx dwell-lab || kind create cluster --name dwell-lab
  kind load docker-image --name dwell-lab dwell:1.0.8 dwell:1.0.9
  k get namespace dwell-lab >/dev/null 2>&1 || k create namespace dwell-lab
  k apply -f deployment.yaml
  k rollout status deployment/dwell --timeout=180s ;;
crash)
  k rollout status deployment/dwell --timeout=30s
  k patch deployment dwell --type=json -p='[{"op":"test","path":"/spec/template/spec/containers/0/image","value":"dwell:1.0.8"},{"op":"replace","path":"/spec/template/spec/containers/0/image","value":"dwell:1.0.9"},{"op":"replace","path":"/spec/template/spec/containers/0/resources/limits/memory","value":"32Mi"}]' ;;
view) k port-forward deployment/dwell 3000:3000 ;;
*) echo "Usage: bash lab.sh setup|view|crash"; exit 1 ;;
esac
