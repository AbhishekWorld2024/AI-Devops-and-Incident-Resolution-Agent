def answer(s,topic):
    parts=[f"Kubernetes reports {s['ready']} of {s['desired']} replicas available. "+
           (f"Observed issue: {s['issue']}." if s["issue"] else "No current failure was detected in the sampled pod states.")]
    items=sorted(s["revisions"],key=lambda x:int(x.get("revision") or 0))
    if len(items)>=2:
        p,c=items[-2:]
        parts.append(f"Memory limits by revision: {p['revision']} → {p['memory'] or 'unset'}, {c['revision']} → {c['memory'] or 'unset'}.")
    parts.append(f"Current image: {s['image']}. Current memory limit: {s['limit'] or 'unset'}.")
    if s["pods"]:parts.append("Restarts across current pods: "+str(sum(p["restarts"] for p in s["pods"]))+".")
    if s.get('admitted') is False:parts.append('The route is not admitted.')
    checks={
       "memory":"Check memory working set and recent termination reasons before adjusting limits. A previous OOM does not establish a current failure.",
       "release":"Compare the deployed image and configuration with the last healthy revision. Check rollout events before considering rollback.",
       "image":"Check that the image and tag exist and that the project can pull them.",
       "health":"Verify the HTTP route and readiness endpoint. Available replicas alone do not prove customer-facing functionality.",
       "logs":"Inspect previous container logs and termination times. Distinguish old probe warnings from active failures."}
    parts.append(checks.get(topic,checks["health"]))
    return " ".join(parts)
