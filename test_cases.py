import tempfile
from unittest import TestCase
from unittest.mock import patch
from dashboard import app, TOKEN, HOST


class CaseTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict("os.environ", LOCALAPPDATA=folder.name)
        env.start()
        self.addCleanup(env.stop)

    def post(self, path, data):
        return app.test_client().post(path, base_url="http://" + HOST,
                                      json=data, headers={"X-Lab": TOKEN})

    def test_lifecycle(self):
        row = self.post("/review/demo", {}).json["rows"][2]
        self.assertEqual(row["score"], 60)
        for _ in range(2):
            self.assertEqual(len(self.post("/cases",dict(proof=row["proof"])).json), 1)
        case = self.post("/cases",dict(id=1,state="Resolved",note="Demo reviewed")).json[0]
        self.assertEqual(len(case["history"]), 2)
        self.assertEqual(self.post("/cases",{}).json[0]["state"],"Resolved")
        self.assertTrue(self.post("/cases/1/pdf",{}).data.startswith(b"%PDF"))

    def test_invalid(self):
        self.assertEqual(self.post("/cases",dict(proof="fake")).status_code,400)
        self.assertEqual(self.post("/cases",dict(id=1,state="Other",note="x")).status_code,400)
        self.assertEqual(self.post("/cases/99/pdf",{}).status_code,404)
