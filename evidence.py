import json,os,subprocess,re,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

def command(target,*args):
    if target=="openshift":
        cfg=os.environ.get("SANDBOX_CONFIG","")
        if not Path(cfg).is_file():raise FileNotFoundError("Sandbox sign-in required")
        prefix=["oc","--kubeconfig",cfg]
    elif target=="kind":
        prefix=["kubectl","--context=kind-dwell-lab","-n","dwell-lab"]
    else:raise ValueError("Unknown target")
    return subprocess.check_output([*prefix,"--request-timeout=7s",*args],stderr=subprocess.PIPE,text=True,timeout=10)

def read(target,kind,*args):
    return json.loads(command(target,"get",kind,*args,"-o","json"))

def overview(target):
    deployment=read(target,"deployment","dwell")
    spec=deployment["spec"]
    template=spec["template"]["spec"]
    container=next(c for c in template["containers"] if c["name"]=="dwell")
    items=read(target,"pods","-l","app=dwell")["items"]
    pods=[]
    failures=[]
    for pod in items:
        if pod["metadata"].get("deletionTimestamp"):continue
        status=pod.get("status",{})
        c=next((x for x in status.get("containerStatuses",[]) if x["name"]=="dwell"),{})
        state=c.get("state",{})
        term=state.get("terminated") or c.get("lastState",{}).get("terminated",{})
        waiting=state.get("waiting",{}).get("reason")
        reason=term.get("reason") if term.get("reason")=="OOMKilled" else waiting or term.get("reason")
        pods.append(dict(name=pod["metadata"]["name"],ready=c.get("ready",False),restarts=c.get("restartCount",0),last_reason=reason,exit=term.get("exitCode")))
        if not c.get("ready") and reason in ("OOMKilled","CrashLoopBackOff","ImagePullBackOff","ErrImagePull","CreateContainerConfigError","Error"):
            failures.append(reason)
    ready=deployment.get("status",{}).get("availableReplicas",0)
    desired=spec.get("replicas",1)
    result=dict(target=target,generation=deployment["metadata"]["generation"],uid=deployment["metadata"]["uid"],desired=desired,ready=ready,pods=pods,
                image=container["image"],limit=container.get("resources",{}).get("limits",{}).get("memory"),
                issue=next(iter(failures),None) or ("Unavailable" if ready<desired or not desired else None))
    if target=="openshift":
        result["project"]=deployment["metadata"]["namespace"]
        try:
            route=read(target,"route","dwell")
            result["admitted"]=any(c["type"]=="Admitted" and c["status"]=="True" for i in route.get("status",{}).get("ingress",[]) for c in i.get("conditions",[]))
            host=route["spec"]["host"]
            if re.fullmatch(r'[a-z0-9.-]+\.openshiftapps\.com',host):result["url"]="https://"+host
            if not result["admitted"]:result["issue"]=result["issue"] or "RouteNotAdmitted"
        except subprocess.CalledProcessError:result["route"]="missing or inaccessible"
    return result

def evidence(target):
    s=overview(target)
    pod=next((p for p in s["pods"] if not p["ready"]),next(iter(s["pods"]),None))
    def detail(*args):
        try:return command(target,*args)[-2500:]
        except subprocess.SubprocessError:return "Unavailable"
    if pod:
        s["logs"]=detail("logs",pod["name"],"-c","dwell","--tail=25",*(["--previous"] if pod["restarts"] and not pod["ready"] else []))
        s["events"]=detail("get","events","--field-selector","involvedObject.name="+pod["name"],"--sort-by=.lastTimestamp")
    else:s["events"]=detail("get","events","--field-selector","involvedObject.name=dwell")
    s["revisions"]=[]
    for rs in read(target,"rs","-l","app=dwell")["items"]:
        if not any(o.get("uid")==s["uid"] for o in rs["metadata"].get("ownerReferences",[])):continue
        c=rs["spec"]["template"]["spec"]["containers"][0]
        s["revisions"].append(dict(revision=rs["metadata"].get("annotations",{}).get("deployment.kubernetes.io/revision"),image=c["image"],memory=c.get("resources",{}).get("limits",{}).get("memory")))
    return s
