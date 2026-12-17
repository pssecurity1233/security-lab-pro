import tempfile
import unittest
from pathlib import Path

from soc_report import demo, read_counts, report


class ReportTests(unittest.TestCase):
    def test_example(self):
        result = report(*demo(), True)
        self.assertIn("| 3 | 80 | 0 | 35 | Review |", result)
        self.assertIn("Synthetic demonstration", result)

    def test_short_history(self):
        with self.assertRaises(ValueError):
            report([[1, 2, 1]], [[0, 0, 0]], False)

    def test_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "counts.csv"
            header = "failed_logins,successful_logins,distinct_sources\n"
            path.write_text(header + "2,10,3\n")
            self.assertEqual(read_counts(path), [[2, 10, 3]])
            for bad in ["1,0,2", "-1,0,1", "0,1,0", "1,2,3,extra", ""]:
                path.write_text(header + bad)
                with self.assertRaises(ValueError):
                    read_counts(path)
