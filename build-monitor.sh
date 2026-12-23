#!/bin/bash
set -eu
dir=$(mktemp -d)
cp requirements.txt "$dir"
base=https://dl.k8s.io/release/v1.37.0/bin/linux/arm64/kubectl
curl -fsSL "$base" -o "$dir/kubectl"
echo "$(curl -fsSL "$base.sha256")  $dir/kubectl" | shasum -a 256 -c -
docker build -f Monitor.Dockerfile -t dwell-monitor:1 "$dir"
kind load docker-image --name dwell-lab dwell-monitor:1
