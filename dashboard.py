import json
panels=[]
def panel(title,expr,x,y,w,h,unit="short",legend="",color="blue",threshold=None):
    stat=h==4
    defaults=dict(unit=unit,color=dict(mode="fixed",fixedColor=color))
    if threshold:
        defaults.update(color=dict(mode="thresholds"),thresholds=dict(mode="absolute",steps=[
            dict(value=None,color=threshold[0]),dict(value=threshold[1],color=threshold[2])]))
    panels.append(dict(id=len(panels)+1,title=title,type="stat" if stat else "timeseries",
        datasource=dict(type="prometheus",uid="prometheus"),gridPos=dict(x=x,y=y,w=w,h=h),
        fieldConfig=dict(defaults=defaults,overrides=[]),
        targets=[dict(refId="A",expr=expr,legendFormat=legend,instant=stat,range=not stat)],
        options=dict(colorMode="background",graphMode="none") if stat else {}))
prefix='namespace="dwell-lab",container="dwell"'
panel('Available replicas','max(kube_deployment_status_replicas_available{namespace="dwell-lab",deployment="dwell"})',0,0,6,4,threshold=('red',1,'green'))
panel('Firing alerts','count(ALERTS{agent="dwell",alertstate="firing",severity!="test"}) or vector(0)',6,0,6,4,threshold=('green',1,'red'))
panel('Last agent poll','time() - max(dwell_last_poll_seconds)',12,0,6,4,'s',threshold=('green',20,'orange'))
panel('Investigations incl. tests','max(dwell_investigations)',18,0,6,4)
panel('Memory working set','max by(pod)(container_memory_working_set_bytes{'+prefix+'})',0,4,12,8,'bytes','{{pod}}','green')
panels[-1]['targets'].append(dict(refId='B',expr='max(kube_pod_container_resource_limits{'+prefix+',resource="memory"})',legendFormat='Limit'))
panels[-1]['fieldConfig']['defaults']['color']={'mode':'palette-classic'}
panel('Container restarts','max by(pod)(kube_pod_container_status_restarts_total{'+prefix+'})',12,4,12,8,'short','{{pod}}','orange')
panel('Alert history','sum by(alertname)(ALERTS{agent="dwell",alertstate="firing"}) or vector(0)',0,12,12,7,'short','{{alertname}}','red')
panel('Investigation duration','max by(alertname)(dwell_investigation_seconds)',12,12,12,7,'s','{{alertname}}')
print(json.dumps(dict(uid="dwell-ops",title="Dwell • Incident monitoring",schemaVersion=39,refresh="5s",time={"from":"now-30m","to":"now"},panels=panels),indent=2))
