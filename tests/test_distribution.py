"""Verify the checked-in sample and the paths users follow after installation."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/robot.py"
SAMPLE = ROOT / "examples/sample.json"


class Distribution(unittest.TestCase):
    def test_sample_report_reproduces(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "sample.md"
            subprocess.run([sys.executable, "-B", str(CLI), "report", str(SAMPLE), str(output)],
                           check=True, cwd=tmp)
            expected = SAMPLE.with_name("sample-report.md").read_text(encoding="utf-8")
            self.assertEqual(output.read_text(encoding="utf-8"), expected)

    def test_sample_observations(self):
        cases = json.loads(SAMPLE.read_text(encoding="utf-8"))["cases"]
        observations = json.loads(SAMPLE.with_name("observations.json").read_text(encoding="utf-8"))
        self.assertEqual(set(observations), {k for k, c in cases.items() if c["status"] in ("通过", "失败")})
        for key, row in observations.items():
            with self.subTest(key=key):
                self.assertIn("、".join(row["list"]), cases[key]["actual"])
                self.assertIn(key, cases[key]["evidence"])
                if row["list"] != row["store"]:
                    self.assertIn("、".join(row["store"]), cases[key]["actual"])

    def test_sample_baseline_clears_results(self):
        data = json.loads(SAMPLE.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "next.json"
            subprocess.run([sys.executable, "-B", str(CLI), "init", str(output),
                            "--app", data["app"], "--baseline", str(SAMPLE)], check=True, cwd=tmp)
            run = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(set(run["cases"]), set(data["cases"]))
            self.assertTrue(all(c["status"] == "未测" and not c["evidence"] for c in run["cases"].values()))
            self.assertEqual(run["prior"]["BUG-1"]["failed"], ["AFTER-D", "AFTER-M"])

    def test_skill_identity(self):
        header = (ROOT / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
        fields = dict(line.split(": ", 1) for line in header.strip().splitlines())
        self.assertEqual(fields["name"], "lc-test-robot")
        self.assertEqual(fields["license"], "MIT")
        self.assertTrue(fields["description"].strip())
        self.assertIn("$" + fields["name"], (ROOT / "agents/openai.yaml").read_text(encoding="utf-8"))

    def test_relative_links(self):
        docs = [ROOT / f for f in ("README.md", "README.en.md", "SKILL.md", "examples/sample-report.md")]
        for path in docs + list((ROOT / "references").glob("*.md")):
            for url in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if url.startswith(("https://", "#")):
                    continue
                with self.subTest(document=path.name, link=url):
                    target = (path.parent / url.split("#")[0]).resolve()
                    self.assertTrue(target.is_relative_to(ROOT))
                    self.assertTrue(target.is_file())


if __name__ == "__main__":
    unittest.main()
