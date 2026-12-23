import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
os.environ.update(MODE="replay", AGENT_TOKEN="x"*32, OLLAMA_MODEL="")
import agent
from fastapi.testclient import TestClient

class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        agent.reports = Path(tmp.name)
        self.c = TestClient(agent.app,headers={"Authorization":"Bearer "+agent.token})

    def test_flow(self):
        self.assertEqual(TestClient(agent.app).post("/investigate").status_code,401)
        r = self.c.post("/investigate").json()
        self.assertEqual(r["references"][0]["file"],"memory.md")
        url = "/incidents/"+r["id"]
        for action in ["rollback","memory","reject"]:
            if action!="rollback":
                url="/incidents/"+self.c.post("/investigate").json()["id"]
            q=url+"/decision?action="+action+"&confirm="
            self.assertEqual(self.c.post(q+"kind-"+action).status_code,409)
            self.assertEqual(self.c.post(q+"replay-"+action).json()["status"],"rejected" if action=="reject" else "resolved")
            self.assertEqual(self.c.post(q+"replay-"+action).status_code,409)
        self.c.post(url+"/review?correct=true")
        self.assertEqual(self.c.get("/metrics").json()["accuracy"],1)

    def test_unknown(self):
        self.assertFalse(agent.analyze({"evidence":{"reason":"Error"},"references":[]})["actions"])

    def test_stale(self):
        with patch("cluster.snapshot",return_value=None), patch("cluster.k") as k:
            with self.assertRaises(ValueError):
                agent.cluster.recover({},"memory")
            k.assert_not_called()
