# Dwell monitoring on this Mac

[Grafana dashboard](http://127.0.0.1:3001/d/dwell-ops/dwell-e280a2-incident-monitoring) · [Prometheus alerts](http://127.0.0.1:9090/alerts)

If the links stop responding, open Monitoring.command and leave the forwarding terminal open. Closing a port forward does not stop monitoring. The two services are ClusterIP only. Local ports bind to loopback. Grafana allows anonymous viewing inside the lab. Keep the ports private.

## Review an alert

In Terminal, change to the original dwell-lab folder. Run these commands.

```sh
source env.sh
bash investigations.sh
kubectl -n monitoring logs deploy/investigator --tail=20
kubectl -n monitoring exec deploy/investigator -- ls /reports
```

To inspect one full report, use `kubectl -n monitoring exec deploy/investigator -- cat /reports/ID.json` with its actual identifier. Reports contain pod logs and should stay private. These read-only investigations are separate from the recovery CLI. For an ongoing failure use `python run.py kind` to recheck evidence and review any eligible action. Only the original 1.0.8 to 1.0.9 lab regression qualifies for the scripted repair. No alert approves a change.

## How detection works

Prometheus evaluates four rules every five seconds. Unavailability must persist for 15 seconds, a waiting loop for 10 seconds, and memory above 85% for 30 seconds. The OOM rule requires an OOM termination and a restart increase in two minutes. A very early failure can precede the first sample. The availability rule covers sustained downtime. The worker polls firing alerts every five seconds between investigations. Scrape intervals, rule holds and local inference add latency. Distinct rules may produce separate reports for the same outage.

The worker uses the local Qwen model through Docker Desktop and falls back to rules and retrieved excerpts if unavailable. Treat model summaries as hypotheses. The raw test report includes an old startup warning. Current readiness was healthy. The dashboard counts synthetic investigations too.

## Operations

The kind cluster and Docker Desktop must be running. Check `kubectl -n monitoring get pods,pvc` and `docker ps`. The investigator has read access to Dwell pods, logs, events, deployments and ReplicaSets. It serves metrics only. Prometheus retains up to three days or 1500 MB. The 1 GiB report volume survives pod replacement. Removing the cluster removes local volumes. Review report storage periodically.

Helm release dwell uses kube-prometheus-stack 96.9.5 with monitoring.yaml. The dashboard is provisioned from dwell.json. Agent code changes are installed with bash deploy-monitor.sh. To repeat the non-disruptive test, apply test-rule.yaml, wait for a new DwellPipelineTest report, then delete the test rule with kubectl delete -f test-rule.yaml. Allow time for configuration propagation.
