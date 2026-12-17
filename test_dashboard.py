import io
import unittest
from ipaddress import ip_address
from unittest.mock import patch
from dashboard import app, TOKEN, HOST, aggregate, analyze


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def post(self, path, **kwargs):
        return self.client.post(path, base_url="http://" + HOST,
                                headers={"X-Lab": TOKEN}, **kwargs)

    def test_access(self):
        self.assertEqual(self.client.get("/").status_code, 403)
        self.assertEqual(self.client.post("/review/demo", base_url="http://" + HOST).status_code, 403)

    def test_demo(self):
        self.assertEqual(self.post("/review/demo").json["rows"][2]["level"], "High")

    def test_csv(self):
        header = b"failed_logins,successful_logins,distinct_sources\n"
        response = self.post("/review/csv", data={
            "baseline": (io.BytesIO(header + b"1,1,1\n2,2,1\n"*16), "history.csv"),
            "current": (io.BytesIO(header + b"40,0,9\n"), "current.csv")})
        self.assertEqual(response.json["rows"][0]["failed"], 40)
        self.assertEqual(self.post("/review/csv").status_code, 400)

    def test_windows(self):
        history, current, hits = aggregate([[71,4625,"192.0.2.1"],[71,4624,"-"]],{ip_address("192.0.2.1")})
        self.assertEqual(current[-1], [1,1,1])
        result = analyze(history,current,hits)
        self.assertFalse(result["scored"])
        self.assertEqual(result["rows"][-1]["level"], "High")

    @patch("dashboard.build_opener")
    def test_assistant(self, opener):
        response = opener.return_value.open.return_value.__enter__.return_value
        response.read.return_value = b'{"response":"Check audit coverage"}'
        result = self.post("/explain", json=dict(failed=1,success=3,hits=0,sources=1))
        self.assertEqual(result.json["answer"], "Check audit coverage")

    @patch("dashboard.subprocess.run")
    def test_windows_reader(self, run):
        import os
        from dashboard import windows, LogError
        with patch.dict(os.environ, {"SystemRoot":"C:/Windows"}), patch("dashboard.sys.platform", "win32"):
            run.return_value.returncode = 0
            run.return_value.stdout = b'[{"slot":71,"id":4625,"ip":"192.0.2.1"}]'
            self.assertEqual(windows(set())[1][-1], [1,0,1])
            for code, expected in [(10,"Access denied"),(11,"No 4624"),(2,"50,000")]:
                run.return_value.returncode = code
                with self.assertRaisesRegex(LogError, expected):
                    windows(set())
