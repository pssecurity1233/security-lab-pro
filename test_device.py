import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import device


class DeviceTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for attr,value in [('FOLDER',Path(folder.name)),('LATEST',None)]:
            swap=patch.object(device,attr,value)
            swap.start()
            self.addCleanup(swap.stop)
        self.rows=[dict(name=str(i),detail="<script>bad()</script>",action="Verify",state="Info")
                   for i in range(18)]
        self.rows[-1]["state"]="Urgent"

    def test_report(self):
        with patch.object(device,"powershell",return_value=json.dumps(self.rows)):
            r=device.collect()
        self.assertEqual(r["checks"][0]["state"],"Urgent")
        page=(device.FOLDER/"latest.html").read_text(encoding='utf8')
        self.assertIn("&lt;script&gt;",page)
        self.assertNotIn("<script>",page)

    def test_missing(self):
        with patch.object(device,"powershell",return_value='[]'):
            self.assertEqual(device.collect()["checks"][0]["state"],"Unknown")

    def test_unconfirmed(self):
        with patch.object(device,"powershell",side_effect=["Unverified",json.dumps(self.rows)]), patch("sys.argv",["device.py","quick"]), patch("webbrowser.open"):
            with self.assertRaises(SystemExit):
                device.main()
            self.assertIn("unverified",device.LATEST["scan"])
