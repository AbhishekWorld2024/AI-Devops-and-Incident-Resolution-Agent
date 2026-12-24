import asyncio,os,sys,json,time,threading,subprocess
from pathlib import Path
from typing import Literal
import httpx
import evidence
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

router=APIRouter()
root=Path(__file__).parent
archive=root/"reports"/"openshift"
sandbox={"connected":False,"message":"Waiting for a Sandbox login"}
gate=asyncio.Semaphore(1)

class Question(BaseModel):
    question:str=Field(min_length=3,max_length=800)
    target:Literal["kind","openshift"]

async def investigate(question,target):
    env={k:os.environ[k] for k in ("HOME","PATH","PYTHONPATH","KUBECONFIG","SANDBOX_CONFIG","ANONYMIZED_TELEMETRY","PYTHONDONTWRITEBYTECODE") if k in os.environ}
    params=StdioServerParameters(command=sys.executable,args=[str(root/"mcp_dwell.py")],env=env)
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as session:
            await session.initialize()
            result=await session.call_tool("inspect_dwell",{"target":target})
            if result.isError:raise RuntimeError("Cluster unavailable")
            facts=result.structuredContent or json.loads(result.content[0].text)
            hits=await session.call_tool("search_runbooks",{"question":question+" "+str(facts.get("issue") or "")})
            refs=[] if hits.isError else (hits.structuredContent or json.loads(hits.content[0].text))["sources"]
    # Exclude raw application logs and event messages from chat generation.
    summary={k:v for k,v in facts.items() if k not in ("logs","events","uid")}
    from guidance import answer
    choices=["health","memory","release","logs","image"]
    prompt="Choose the most relevant troubleshooting category for this question and current signal. Return JSON with the key topic. "+json.dumps({"question":question,"issue":facts.get("issue"),"suggestions":refs})
    topic="health"
    source="rules"
    async with httpx.AsyncClient(trust_env=False,timeout=45) as client:
        try:
            response=await client.post("http://127.0.0.1:11434/api/generate",json={"model":os.environ.get("OLLAMA_MODEL","qwen2.5:1.5b"),"prompt":prompt,"stream":False,"format":{"type":"object","properties":{"topic":{"type":"string","enum":choices}},"required":["topic"]},"options":{"temperature":0,"num_predict":40,"num_ctx":2048}})
            selected=json.loads(response.raise_for_status().json()["response"])["topic"]
            if selected in choices:topic,source=selected,"local model"
        except (httpx.HTTPError,KeyError,ValueError):
            pass
    topic={"OOMKilled":"memory","ImagePullBackOff":"image","ErrImagePull":"image","CrashLoopBackOff":"logs"}.get(facts.get("issue"),topic)
    return dict(answer=answer(summary,topic),topic=topic,selection=source,evidence=summary,sources=refs)

@router.post("/api/ask")
async def ask(q:Question):
    async with gate:
        try:return await asyncio.wait_for(investigate(q.question,q.target),timeout=110)
        except Exception as exc:raise HTTPException(503,"Cannot retrieve evidence. Check the selected cluster, MCP worker and local model.") from exc

@router.get("/api/sandbox")
def status():
    reports=sorted(archive.glob("*.json"),key=lambda p:p.stat().st_mtime,reverse=True)
    return dict(**sandbox,reports=[json.loads(p.read_text()) for p in reports[:10]])

def watch():
    global sandbox
    prior=None
    count=0
    reported=None
    while True:
        try:
            s=evidence.overview("openshift")
            sandbox=dict(connected=True,checked=time.time(),**s)
            key=(s["uid"],s["generation"],s["issue"])
            count=count+1 if key==prior else 1
            prior=key
            if not s["issue"]:reported=None
            elif count>=2 and key!=reported:
                report=asyncio.run(investigate("Explain the current failure and suggest read-only checks.","openshift"))
                archive.mkdir(parents=True,exist_ok=True,mode=0o700)
                p=archive/(str(time.time_ns())+".json")
                tmp=p.with_suffix(".tmp")
                tmp.write_text(json.dumps(dict(time=time.time(),**report),indent=2))
                tmp.replace(p)
                reported=key
        except FileNotFoundError:
            sandbox={"connected":False,"message":"Sandbox login required"}
        except Exception as ex:
            sandbox={"connected":False,"message":"Check Sandbox access, project and deployment · "+type(ex).__name__}
        time.sleep(15)

def start():
    threading.Thread(target=watch,daemon=True).start()
