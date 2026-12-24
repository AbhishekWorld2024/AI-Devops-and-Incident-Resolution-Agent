from unittest import TestCase
from unittest.mock import patch
import evidence
class Ops(TestCase):
    def test_wrong_target(self):
        with self.assertRaises(ValueError):
            evidence.command("production","get","pods")
    def test_unconfigured(self):
        with patch.dict("os.environ",{"SANDBOX_CONFIG":"/no/such/file"}):
            with self.assertRaises(FileNotFoundError):
                evidence.overview("openshift")
    def test_status(self):
        deployment=dict(metadata=dict(namespace="sandbox-dev",generation=2,uid="abc"),
            spec=dict(replicas=1,template=dict(spec=dict(containers=[dict(name="dwell",image="dwell",resources={"limits":{"memory":"512Mi"}})]))),status=dict(availableReplicas=1))
        c=dict(name="dwell",ready=True,lastState={"terminated":{"reason":"OOMKilled","exitCode":137}})
        pods=dict(items=[dict(metadata=dict(name="sample"),status=dict(containerStatuses=[c]))])
        route=dict(spec=dict(host="dwell.apps.sandbox.openshiftapps.com"),status=dict(ingress=[dict(conditions=[dict(type="Admitted",status="True")])]))
        with patch("evidence.read",side_effect=[deployment,pods,route]*3):
            self.assertIsNone(evidence.overview("openshift")["issue"])
            c["ready"]=False
            self.assertEqual(evidence.overview("openshift")["issue"],"OOMKilled")
            c["ready"]=True
            route["status"]={}
            self.assertEqual(evidence.overview("openshift")["issue"],"RouteNotAdmitted")
    def test_memory_comparison(self):
        from guidance import answer
        data=dict(ready=1,desired=1,image="dwell",issue=None,pods=[],limit="512Mi",revisions=[
            dict(revision="10",memory="512Mi"),dict(revision="9",memory="32Mi")])
        self.assertIn("9 → 32Mi, 10 → 512Mi",answer(data,"memory"))

class LiveClassification(TestCase):
    def test_live_oom_and_synthetic_are_distinct(self):
        import agent
        sample=dict(reason="OOMKilled", current=["dwell:1.0.9","32Mi"],previous=["dwell:1.0.8","512Mi"])
        for alert in ["DwellRestartLoop","DwellUnavailable","DwellOOMKilled",None,"DwellPipelineTest"]:
            result=agent.analyze(dict(evidence=dict(sample,alert=alert),references=[]))
            self.assertEqual("synthetic" in result["narrative"].lower(),alert=="DwellPipelineTest")
            self.assertEqual(bool(result["actions"]), alert is None)
