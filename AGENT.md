# Dwell Ops · Ask AI and OpenShift

Open http://127.0.0.1:8088/ and choose **Ask AI**. Select Local Kubernetes. Ask “Is Dwell healthy? Compare the last two memory limits.” Expand Cluster evidence to inspect the revision, pod and restart data. Expand a Reference to see the matching source. Each question runs independently and can only read data. The console displays up to eight recent answers in the current view.

## How it works

The console starts a local MCP subprocess for each question. The tools inspect_dwell and search_runbooks read Kubernetes state and search Markdown files in history/. Ollama all-minilm creates embeddings. The MCP worker builds an in-memory ChromaDB index. Qwen 2.5 selects a troubleshooting category. Python formats observed values and supplies predefined checks. These answers cover pod health, memory, images, logs and rollouts. They do not execute model-generated commands or provide unrestricted chat. The original in-cluster Prometheus observer still uses keyword retrieval and is independent of the console.

## On another Mac

Use the existing lab setup and Docker Desktop. From this directory install requirements-ops.txt in a Python 3.12 virtual environment, then run these commands. Use an isolated kind context named kind-dwell-lab with the Dwell deployment in dwell-lab.

```sh
source .venv/bin/activate
docker exec dwell-local-ai ollama pull all-minilm
docker exec dwell-local-ai ollama pull qwen2.5:1.5b
export OLLAMA_MODEL=qwen2.5:1.5b DWELL_VECTOR=1 ANONYMIZED_TELEMETRY=False
python -m unittest
python console.py
```

Run source env.sh from the repository root to select the isolated lab configuration. Set SANDBOX_CONFIG to override the default .lab/redhat.kubeconfig. Keep credentials, diagnostic reports and logs private. Use a trusted single-user Mac.

## OpenShift staging

Install oc. On macOS run bash openshift/Connect.command from the repository root. Sign in through the Red Hat browser flow and verify the project name. On other systems export SANDBOX_CONFIG and use oc login --web with that configuration. Run bash openshift/deploy.sh only on the intended Sandbox project. This creates an ImageStream, BuildConfig, Deployment, Service and public HTTPS Route for the pinned sample Dwell release. It requires Docker strategy builds, quota, an internal registry and route access. It does not expose the agent. The script checks resource ownership before applying changes. Verify build and rollout results. There is no automated rollback in the Sandbox.

The console polls the selected Sandbox project every 15 seconds while running. Two consecutive observations of the same failure trigger an investigation. The worker reads pod status, revisions, logs and events, and checks route admission. Answers use structured status and runbooks. It does not send raw logs to the model. Reports under reports/openshift appear in the Ask AI panel. This integration is read-only and separate from local Prometheus. A missing login, cluster access problem or absent deployment is reported as disconnected. Route admission does not guarantee external availability.

The OpenShift configuration has not been tested on a live Red Hat cluster. Sandbox is time-limited staging. The sample application uses the original dashboard release and browser storage. Private account and database development is paused.
