import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from esg_telemetry.cli import main


class TestCLI(unittest.TestCase):
    def test_cli_factors_command(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["factors"])
        self.assertEqual(code, 0)
        self.assertIn("grid_electricity:ID-JAVA-BALI", buf.getvalue())

    def test_cli_analyze_and_scorecard_json(self) -> None:
        buf_analyze = io.StringIO()
        with redirect_stdout(buf_analyze):
            code = main(["analyze", "--demo", "--format", "json"])
        self.assertEqual(code, 0)
        parsed = json.loads(buf_analyze.getvalue())
        self.assertEqual(parsed["event_count"], 16)
        self.assertIn("supplier_hotspots", parsed)

        buf_score = io.StringIO()
        with redirect_stdout(buf_score):
            code = main(["scorecard", "--demo", "--format", "json"])
        self.assertEqual(code, 0)
        score_parsed = json.loads(buf_score.getvalue())
        self.assertIn("scorecard", score_parsed)
        self.assertIn("green_finance_readiness", score_parsed)

    def test_cli_export_dashboard(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = Path(tmpdir) / "dashboard.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["export-dashboard", "--out", str(out_file)])
            self.assertEqual(code, 0)
            self.assertTrue(out_file.exists())
            data = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertIn("report", data)
            self.assertIn("scorecard", data)


if __name__ == "__main__":
    unittest.main()
