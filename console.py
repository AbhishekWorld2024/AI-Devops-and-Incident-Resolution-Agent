import os, time, json, secrets, subprocess, socket, threading, sys
from pathlib import Path
import httpx, uvicorn
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, Response
os.environ["MODE"]="kind"
import agent, cluster, assistant_ops

app = FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
app.include_router(assistant_ops.router)
base = "http://127.0.0.1:8088"
token = secrets.token_urlsafe(32)
root = Path(__file__).resolve().parent
client = httpx.Client(trust_env=False,timeout=3)
stop = threading.Event()
children = {}

def tunnels():
    while not stop.is_set():
        for port,ns,target,remote in [(3000,"dwell-lab","deploy/dwell",3000),(3001,"monitoring","svc/dwell-grafana",80),(9090,"monitoring","svc/dwell-monitor-prometheus",9090)]:
            if port in children and children[port].poll() is None:
                continue
            try:
                with socket.create_connection(("127.0.0.1",port),timeout=.4):
                    continue
            except OSError:
                children[port]=subprocess.Popen(["kubectl","--context=kind-dwell-lab","-n",ns,"port-forward","--address","127.0.0.1",target,f"{port}:{remote}"], stdout=subprocess.DEVNULL)
        stop.wait(4)

@app.middleware("http")
async def guard(req:Request,call_next):
    if req.headers.get("host")!="127.0.0.1:8088" or req.headers.get("sec-fetch-site")=="cross-site" and req.url.path!="/":
        return Response(status_code=403)
    if req.url.path.startswith("/api/") and (req.headers.get("X-Dwell")!=token or (req.method=="POST" and req.headers.get("origin")!=base)):
        return Response(status_code=403)
    r=await call_next(req)
    r.headers["Cache-Control"]="no-store"
    r.headers["X-Frame-Options"]="DENY"
    r.headers["Content-Security-Policy"]="default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
    return r

@app.get("/")
def home():
    return HTMLResponse(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Dwell | Incident console</title><link rel="stylesheet" href="/ui.css"><div id="root" data-key="{token}"></div><script src="/ui.js"></script></html>')

@app.get("/ui.css")
def css():return FileResponse(root/"ui.css")
@app.get("/ui.js")
def js():return FileResponse(root/"ui.js",media_type="text/javascript")

def prom(q,span=None):
    args=dict(query=q)
    if span:
        args.update(start=time.time()-span,end=time.time(),step=max(10,span//120))
    return client.get("http://127.0.0.1:9090/api/v1/query"+("_range" if span else ""),params=args).raise_for_status().json()["data"]["result"]

@app.get("/api/state")
def state(minutes:int=15):
    data=dict(reports=agent.listing(),metrics=agent.metrics(),errors=[])
    try:
        d=cluster.get("deploy","dwell")
        pods=cluster.get("pods","-l","app=dwell")["items"]
        data.update(config=cluster.config(d["spec"]["template"]),ready=d["status"].get("readyReplicas",0),desired=d["spec"]["replicas"],
                    pods=[dict(name=p["metadata"]["name"],phase=p["status"]["phase"],containers=p["status"].get("containerStatuses",[])) for p in pods])
    except Exception:data["errors"].append("Kubernetes")
    try:
        data["http"]=client.get("http://127.0.0.1:3000/api/config").status_code
    except Exception:data["errors"].append("Dwell HTTP")
    try:
        data["alerts"]=[a for a in client.get("http://127.0.0.1:9090/api/v1/alerts").json()["data"]["alerts"] if a["labels"].get("agent")=="dwell"]
        rows=prom('max(container_memory_working_set_bytes{namespace="dwell-lab",container="dwell"})/1048576',minutes*60 if minutes in [15,60,180] else 900)
        data["series"]=rows[0]["values"] if rows else []
        data["lag"]=float(prom("time()-max(dwell_last_poll_seconds)")[0]["value"][1])
    except Exception:data["errors"].append("Prometheus or agent heartbeat")
    try:
        script='from pathlib import Path; import json; print(json.dumps([json.loads(p.read_text()) for p in sorted(Path("/reports").glob("*.json"), key=lambda p:p.stat().st_mtime,reverse=True)[:30]]))'
        rows=json.loads(subprocess.check_output(["kubectl","--context=kind-dwell-lab","-n","monitoring","exec","deploy/investigator","--","python","-c",script],timeout=8))
        data["reports"]+=rows
        data["reports"].sort(key=lambda x:x["detected"],reverse=True)
    except Exception:data["errors"].append("Investigation archive")
    return data

@app.post("/api/investigate")
def investigate():
    return agent.investigate()

@app.post("/api/decision/{key}/{choice}")
def decision(key:str,choice:str,confirm:str):
    if choice not in ("memory","rollback","reject"):raise HTTPException(400)
    return agent.decide(key,choice,confirm)

if __name__=="__main__":
    assistant_ops.start()
    threading.Thread(target=tunnels,daemon=True).start()
    try:uvicorn.run(app,host="127.0.0.1",port=8088,access_log=False)
    finally:
        stop.set()
        for c in children.values():
            if c.poll() is None:c.terminate()
