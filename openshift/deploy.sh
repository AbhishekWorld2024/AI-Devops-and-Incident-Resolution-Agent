#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export KUBECONFIG="${SANDBOX_CONFIG:-$PWD/../.lab/redhat.kubeconfig}"
test -s "$KUBECONFIG" || { echo "Sign in to the Sandbox first"; exit 1; }
server=$(oc whoami --show-server)
[[ "$server" =~ ^https://api\.[a-zA-Z0-9.-]+\.openshiftapps\.com(:6443)?$ ]] || exit 2
project=$(oc project -q)
[[ -n "$project" && "$project" != default ]] || exit 2
target() { oc --server="$server" -n "$project" "$@"; }
for kind in buildconfig imagestream deployment service route; do
  existing=$(target get "$kind" dwell --ignore-not-found -o jsonpath='{.metadata.name} {.metadata.labels.managed-by}')
  if [[ -n "$existing" && "$existing" != "dwell dwell-ops" ]]; then echo "Existing resource $kind/dwell belongs to another app"; exit 3; fi
done
target apply -f build.yaml
target start-build dwell --wait --follow
image=$(target get istag dwell:latest -o jsonpath='{.image.metadata.name}')
[[ "$image" =~ ^sha256:[a-f0-9]{64}$ ]] || exit 4
sed "s|DWELL_IMAGE|image-registry.openshift-image-registry.svc:5000/$project/dwell@$image|" app.yaml | target apply -f -
target rollout status deployment/dwell --timeout=300s
host=$(target get route dwell -o jsonpath='{.spec.host}')
curl --retry 6 --retry-all-errors -fsS "https://$host/api/config"
echo "Dwell is available at https://$host"
