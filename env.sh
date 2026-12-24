# Source from repository root.
export PATH="$PWD/.venv/bin:/Applications/DwellTools/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
mkdir -p .lab
export KUBECONFIG="$PWD/.lab/kubeconfig"
export PYTHONDONTWRITEBYTECODE=1
export OLLAMA_MODEL="${OLLAMA_MODEL:-qwen2.5:1.5b}"
export SANDBOX_CONFIG="${SANDBOX_CONFIG:-$PWD/.lab/redhat.kubeconfig}"
export DWELL_VECTOR=1
export ANONYMIZED_TELEMETRY=False
