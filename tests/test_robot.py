"""Run with python3 -B tests/test_robot.py from the repository root."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import robot


class Records(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "r.json"
        self.args = argparse.Namespace(app="Fixture", level="L2", baseline=None)
        self.data = json.loads(robot.init(self.args))
        self.fill(self.data)
        sample = (ROOT / "references/report.md").read_text(encoding="utf-8").split("```json")[1].split("```")[0]
        self.data.update(json.loads(sample))
        self.case = self.data["cases"]["LIM-01-web"]
        self.item = self.data["issues"]["UX-1"]

    @staticmethod
    def fill(d):
        d.update(build="0.1", scope="R1", tools="Web", verdict="test", gaps="n/a",
                 review={"产品":"p","用户":"u","外部":"e"})

    def next(self, old):
        self.path.write_text(json.dumps(old))
        self.args.baseline = self.path
        return json.loads(robot.init(self.args))

    def fail_case(self):
        self.case["status"] = "失败"
        self.item.update(grade="P1", kind="缺陷")

    def test_pass_with_design_issue(self):
        output = robot.render(self.data)
        self.assertIn("通过 1", output)
        self.assertIn("P2 1", output)

    def test_missing_evidence(self):
        self.case["evidence"] = ""
        with self.assertRaises(ValueError):
            robot.render(self.data)

    def test_duplicate_id(self):
        self.path.write_text('{"X":{}, "X":{}}')
        with self.assertRaises(ValueError):
            robot.read(self.path)

    def test_orphan_failure(self):
        self.case["status"] = "失败"
        with self.assertRaises(ValueError):
            robot.render(self.data)

    def test_unknown_case(self):
        self.item["cases"] = ["Y"]
        with self.assertRaises(ValueError):
            robot.render(self.data)

    def test_invalid_severity(self):
        self.item["grade"] = "P4"
        with self.assertRaises(ValueError):
            robot.render(self.data)

    def test_claim_defect_without_failure(self):
        self.item["kind"] = "缺陷"
        with self.assertRaises(ValueError):
            robot.render(self.data)

    def test_only_blocked(self):
        self.data["issues"] = {}
        self.case.update(status="阻塞", actual="no driver", evidence="")
        output = robot.render(self.data)
        self.assertIn("通过 0", output)
        self.assertIn("阻塞 1", output)

    def test_regression(self):
        self.fail_case()
        b = self.next(self.data)
        self.fill(b)
        c = b["cases"]["LIM-01-web"]
        self.assertEqual(c["expect"], self.case["expect"])
        self.assertEqual(c["evidence"], "")
        self.assertEqual(c["status"], "未测")
        self.assertNotIn(self.case["actual"], robot.render(b))
        third = self.next(b)
        self.fill(third)
        self.assertIn("历史高风险未复核", robot.render(third))
        third["resolved"]["UX-1"] = {"cases":["LIM-01-web"],"note":"fixed"}
        with self.assertRaises(ValueError):
            robot.render(third)
        third["cases"]["UNRELATED"] = dict(self.case, status="通过")
        third["resolved"]["UX-1"]["cases"] = ["UNRELATED"]
        with self.assertRaises(ValueError):
            robot.render(third)
        third["resolved"]["UX-1"]["cases"] = ["LIM-01-web"]
        third["cases"]["LIM-01-web"].update(status="通过",actual="ok",evidence="new")
        self.assertIn("复测关闭", robot.render(third))
        self.assertFalse(self.next(third)["prior"])

    def test_regrade(self):
        b = self.next(self.data)
        self.fill(b)
        b["issues"]["UX-1"] = dict(self.item, grade="P3")
        b["cases"]["LIM-01-web"] = self.case
        self.assertIn("评级调整至 P3", robot.render(b))

    def test_same_source(self):
        self.data["cases"]["android"] = dict(self.case, target="Android", status="未测", actual="无设备", evidence="")
        self.assertIn("通过 1 · 未测 1", robot.render(self.data))

    def test_wrong_project(self):
        self.args.app = "Other"
        with self.assertRaises(ValueError):
            self.next(self.data)

    def test_cli_exclusive_output(self):
        self.path.write_text(json.dumps(self.data))
        out = self.path.with_suffix(".md")
        cmd = [sys.executable, "-B", robot.__file__, "report", str(self.path), str(out)]
        subprocess.run(cmd, check=True, capture_output=True)
        out.write_text("saved")
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertEqual(out.read_text(), "saved")


if __name__ == "__main__":
    unittest.main(verbosity=2)
