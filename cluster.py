import json, os
import subprocess
import time


def k(*args):
    return subprocess.check_output(
        ["kubectl", *([] if os.getenv("DWELL_OBSERVER") else ["--context=kind-dwell-lab"]), "-n", "dwell-lab", *args],
        text=True, timeout=20)


def get(*args):
    return json.loads(k("get", *args, "-o", "json"))


def owned(obj, uid):
    return any(x["uid"] == uid for x in obj["metadata"].get("ownerReferences", []))


def config(template):
    c, = template["spec"]["containers"]
    if c["name"] != "dwell":
        raise ValueError("Unexpected workload")
    return [c["image"], c["resources"]["limits"]["memory"]]


def snapshot(alert=None):
    d = get("deployment", "dwell")
    m = d["metadata"]
    rev = int(m["annotations"]["deployment.kubernetes.io/revision"])
    sets = {int(r["metadata"]["annotations"]["deployment.kubernetes.io/revision"]): r
            for r in get("rs", "-l", "app=dwell")["items"] if owned(r, m["uid"])}
    if rev not in sets or config(sets[rev]["spec"]["template"]) != config(d["spec"]["template"]):
        return
    for p in get("pods", "-l", "app=dwell")["items"]:
        if not owned(p, sets[rev]["metadata"]["uid"]) or "deletionTimestamp" in p["metadata"]:
            continue
        for c in p["status"].get("containerStatuses", []):
            if c["name"] != "dwell" or (c["ready"] and not alert):
                continue
            reason = (c["state"].get("terminated") or c.get("lastState", {}).get("terminated") or
                      c["state"].get("waiting", {})).get("reason")
            if not alert and reason not in ("OOMKilled", "CrashLoopBackOff", "ImagePullBackOff", "Error"):
                continue
            term = c["state"].get("terminated") or c.get("lastState", {}).get("terminated") or {}
            name = p["metadata"]["name"]
            try:
                logs = k("logs", name, "-c", "dwell", *([] if c["ready"] or not c["restartCount"] else ["--previous"]), "--tail=40")[-4000:]
            except subprocess.CalledProcessError:
                logs = "Previous logs unavailable"
            return dict(uid=m["uid"], generation=m["generation"], pod=name, reason=reason or alert, ready=c["ready"],
                        exit_code=term.get("exitCode"), terminated_at=term.get("finishedAt"),
                        restarts=c["restartCount"],
                        current=config(d["spec"]["template"]),
                        previous=config(sets[rev-1]["spec"]["template"]) if rev-1 in sets else None,
                        logs=logs, events=k("get", "events", "--field-selector",
                                           "involvedObject.uid="+p["metadata"]["uid"])[-4000:])


def recover(e, action):
    fresh = snapshot()
    if not fresh or any(fresh[key] != e[key] for key in ("uid","generation","pod","reason","current","previous")):
        raise ValueError("Evidence changed. Investigate again.")
    path = "/spec/template/spec/containers/0/"
    ops = [dict(op="test", path="/metadata/"+key, value=e[key]) for key in ("uid","generation")]
    ops.append(dict(op="replace", path=path+"resources/limits/memory", value="512Mi"))
    if action == "rollback":
        # Lab releases differ only in tag and memory.
        ops.append(dict(op="replace", path=path+"image", value="dwell:1.0.8"))
    k("patch", "deployment", "dwell", "--type=json", "-p", json.dumps(ops))
    for _ in range(40):
        time.sleep(3)
        d = get("deployment","dwell")
        if d["metadata"]["uid"] != e["uid"] or d["metadata"]["generation"] != e["generation"]+1:
            return False
        s = d["status"]
        if (s.get("observedGeneration") == e["generation"]+1 and
                s.get("updatedReplicas") == s.get("readyReplicas") == s.get("replicas") == 1):
            # Readiness probes hit Dwell's HTTP route. Require a stable interval.
            for i in range(3):
                time.sleep(5)
                check = get("deployment","dwell")
                if (check["metadata"]["uid"] != e["uid"] or
                    check["metadata"]["generation"] != e["generation"]+1 or
                    check["status"].get("readyReplicas") != 1):
                    return False
            return True
    return False
