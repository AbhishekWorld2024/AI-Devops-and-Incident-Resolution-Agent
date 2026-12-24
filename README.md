# AI DevOps & Incident Resolution Agent

A single-operator Kubernetes incident lab for [Dwell](https://github.com/AbhishekWorld2024/Apartment_Hunting_Dashboard-). Prometheus watches the workload. A read-only LangGraph worker collects evidence and asks a local Ollama model to explain alerts. The React console shows investigations and requires explicit approval for eligible repairs.

## Run a replay

Use Python 3.12 in the repository root.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-ops.txt
python -m unittest
python run.py replay
```

Replay uses synthetic evidence. Type `replay-memory` or `replay-rollback` to test approval.

## Deploy on Apple silicon with Docker Desktop

Install kind, kubectl and Helm 3. Use a fresh lab with no existing cluster called dwell-lab. Run `source env.sh` from the repository root in every terminal to select the isolated kubeconfig. Keep .lab and reports private.

```sh
source env.sh
bash lab.sh setup
docker run -d --name dwell-local-ai --restart unless-stopped -p 127.0.0.1:11434:11434 --memory=3g ollama/ollama
docker exec dwell-local-ai ollama pull qwen2.5:1.5b
docker exec dwell-local-ai ollama pull all-minilm
helm upgrade --install dwell kube-prometheus-stack --repo https://prometheus-community.github.io/helm-charts --version 96.9.5 -n monitoring --create-namespace -f monitoring.yaml --wait
bash build-monitor.sh
bash deploy-monitor.sh
kubectl -n monitoring create configmap dwell-dashboard --from-file=dwell.json --dry-run=client -o yaml | kubectl label --local -f - grafana_dashboard=1 -o yaml | kubectl apply -f -
python console.py
```

Open [Dwell](http://127.0.0.1:3000) and [Dwell Ops](http://127.0.0.1:8088). Use a trusted single-user machine. The console uses local Kubernetes permissions and has no multi-user authentication. The bundled UI can be rebuilt with Node 22 and `bash build-ui.sh`. See [monitoring](MONITORING.md) for report access and alert timing.

## Incident drill

In a second terminal, source env.sh and run `bash lab.sh crash`. This intentionally interrupts local Dwell by reducing memory from 512 MiB to 32 MiB. The two lab tags use identical application code. Review the alert in Investigations and recheck the live evidence before approving any change. Monitor the Workload view for recovery. For another drill, restore the baseline with `bash lab.sh setup` first.

## Measurement and boundaries

The single-operator CLI starts an authenticated FastAPI service on a temporary loopback port. JSON reports in reports/ contain raw evidence and must stay private. Metrics separate replay and kind. MTTR averages resolved cases from investigation start through verification including approval wait. Investigation time includes polling request overhead for the detecting scan. Accuracy averages manual yes/no labels. Recovery success divides verified recoveries by finished attempts including failed checks. Missing denominators return null. These metrics exclude downtime before detection.

The recovery CLI uses direct kubectl queries and file storage. The lab does not yet integrate Alertmanager, CloudWatch, PostgreSQL or production authentication. Do not expose this lab API or grant production access.

## Ask AI and OpenShift

[Agent guide](AGENT.md) covers read-only MCP tools, ChromaDB retrieval, Qwen troubleshooting and the optional OpenShift Sandbox integration. The local drill uses human-approved recovery. OpenShift monitoring is read-only and awaits live Sandbox validation.

For the optional macOS launchers, run `chmod +x *.command openshift/Connect.command` after cloning. Run the commands from the repository root.
