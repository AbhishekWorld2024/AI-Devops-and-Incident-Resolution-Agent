#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p ../.lab
export KUBECONFIG="${SANDBOX_CONFIG:-$PWD/../.lab/redhat.kubeconfig}"
oc=oc
umask 077
echo "Paste the Red Hat Sandbox API server URL from Copy login command (https://api.…:6443)"
read -r server
[[ "$server" =~ ^https://api\.[a-zA-Z0-9.-]+\.openshiftapps\.com(:6443)?$ ]] || { echo 'Check the Red Hat Sandbox API URL.'; exit 1; }
"$oc" login --server="$server" --web
"$oc" project
