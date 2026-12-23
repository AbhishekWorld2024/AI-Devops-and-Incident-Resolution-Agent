"""Read-only Prometheus consumer. No recovery routes are served."""
import hashlib, json, time, subprocess
import httpx, uvicorn
from fastapi import FastAPI, Response
from threading import Thread
import agent, cluster

prom = "http://dwell-monitor-prometheus:9090/api/v1/"
app = FastAPI()
last = 0
allowed = {"DwellUnavailable","DwellOOMKilled","DwellRestartLoop","DwellMemoryHigh","DwellPipelineTest"}

def fetch(path, **params):
    return httpx.get(prom+path, params=params, timeout=5, trust_env=False).raise_for_status().json()["data"]

def investigate(alert):
    name = alert["labels"]["alertname"]
    key = hashlib.sha256(json.dumps([alert["labels"],alert["activeAt"]],sort_keys=True).encode()).hexdigest()[:24]
    if (agent.reports/(key+".json")).exists():
        return
    start = time.time()
    try:
        e = cluster.snapshot(name)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, KeyError, ValueError):
        e = None
    if not e:
        e = dict(reason=name,events=cluster.k("get","events","--sort-by=.lastTimestamp")[-2500:],
                 logs="No matching container",current=None,previous=None)
    e.update(alert=name, active_at=alert["activeAt"], value=alert["value"])
    for field, query in {
        "memory_bytes":'max(container_memory_working_set_bytes{namespace="dwell-lab",container="dwell"})',
        "available":'max(kube_deployment_status_replicas_available{namespace="dwell-lab",deployment="dwell"})'
    }.items():
        rows = fetch("query",query=query)["result"]
        e[field] = float(rows[0]["value"][1]) if rows else None
    if name == "DwellOOMKilled":
        e["reason"] = "OOMKilled"
    data = agent.workflow.invoke({"evidence":e})
    agent.save(dict(id=key, mode="kind", status="review", detected=start,
                    investigation_seconds=time.time()-start, **data))
    print("Investigated", name, key, data["diagnosis"])

def watch():
    global last
    while True:
        try:
            for a in fetch("alerts")["alerts"]:
                if a["state"]=="firing" and a["labels"].get("agent")=="dwell" and a["labels"]["alertname"] in allowed:
                    investigate(a)
            last=time.time()
        except Exception as exc:
            print("Retrying:",str(exc)[:350])
        time.sleep(5)

@app.get("/metrics")
def metrics():
    rows=agent.records()
    lines=[f"dwell_last_poll_seconds {last}",f"dwell_investigations {len(rows)}"]
    for r in rows:
        lines.append('dwell_investigation_seconds{alertname="%s",incident="%s"} %s' %
                     (r["evidence"]["alert"], r["id"], r["investigation_seconds"]))
    return Response("\n".join(lines)+"\n",media_type="text/plain; version=0.0.4")

if __name__=="__main__":
    Thread(target=watch,daemon=True).start()
    uvicorn.run(app,host="0.0.0.0",port=8080,access_log=False)
