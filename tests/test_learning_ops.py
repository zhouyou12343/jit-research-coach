"""Exercise the public CLI in disposable projects with a deterministic clock."""

import html
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "jit-research-coach" / "scripts" / "learning_ops.py"
SPEC = importlib.util.spec_from_file_location("learning_ops", SCRIPT)
ops = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ops)
START = date(2026, 1, 1)


class LearningOpsTests(unittest.TestCase):
    def test_failed_replace_keeps_previous_file_and_cleans_up(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "learning-state.json"
            path.write_text('{"value": 1}', encoding="utf-8")
            with patch.object(os, "replace", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    ops.atomic_write(path, '{"value": 2}')
            self.assertEqual(path.read_text(encoding="utf-8"), '{"value": 1}')
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_audit_thresholds_and_expired_deadline(self):
        state = {
            "deadline": "2026-01-15",
            "weekly_hours": 10,
            "buffer_ratio": 0.35,
            "nodes": [{"status": "locked", "est_hours": 13}],
        }
        for hours, verdict in [
            (13, "FEASIBLE"),
            (16.25, "TIGHT_NEEDS_SCOPE_CUT"),
            (16.26, "HIGH_RISK"),
        ]:
            with self.subTest(hours=hours):
                state["nodes"][0]["est_hours"] = hours
                self.assertEqual(ops.audit(state, START)["verdict"], verdict)
        expired = ops.audit(state, date(2026, 1, 17))
        self.assertEqual(expired["remaining_days"], 0)
        self.assertEqual(expired["effective_hours"], 0)
        self.assertEqual(expired["verdict"], "HIGH_RISK")

    def test_scope_cut_rounds_up_to_cover_fractional_shortfall(self):
        state = {"deadline": "2026-01-02", "weekly_hours": 1, "buffer_ratio": 0.35,
                 "nodes": [{"status": "todo", "est_hours": 0.094}]}
        report = ops.audit(state, START)
        self.assertEqual(report["cut_hours"], 0.01)
        self.assertEqual(report["extension_days"], 1)

    def test_unsafe_links_and_empty_workspace_rejected(self):
        with self.assertRaises(ValueError):
            ops.coach_dir("  ")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / ".jit-coach"
            with patch.object(Path, "is_symlink", return_value=True):
                with self.assertRaisesRegex(ValueError, "Unsafe link"):
                    ops.check_path(path, directory=True)


class LearningCLITests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name) / "研究 project"
        self.coach = self.workspace / ".jit-coach"
        self.state_file = self.coach / "learning-state.json"

    def cli(self, command, *args, error=False):
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(SCRIPT), command,
             "--workspace", str(self.workspace), *args],
            capture_output=True, encoding="utf-8", timeout=20,
        )
        if error:
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
            self.assertTrue(proc.stderr.strip())
            self.assertNotIn("Traceback", proc.stderr)
            self.assertEqual(proc.stdout, "")
            return
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertIsInstance(data, list if command == "due-reviews" else dict)
        return data

    def init(self, *args, goal="对照 GPU results", hours="10", deadline="2026-01-15",
             error=False):
        self.cli("init", "--goal", goal, "--deadline", deadline, "--weekly-hours",
                 hours, "--as-of", START.isoformat(), *args, error=error)

    def upsert(self, node_id, *args, hours=1, title=None, kind="foundation",
               day=START, error=False):
        self.cli("upsert-node", "--id", node_id, "--title", title or node_id,
                 "--kind", kind, "--est-hours", str(hours), "--as-of", day.isoformat(),
                 *args, error=error)

    def state(self):
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    def node(self, node_id):
        return next(n for n in self.state()["nodes"] if n["id"] == node_id)

    def test_init_defaults_and_overwrite_protection(self):
        self.init()
        state = self.state()
        self.assertEqual(state["goal"], "对照 GPU results")
        self.assertEqual(state["weekly_hours"], 10)
        self.assertEqual(state["deadline"], "2026-01-15")
        self.assertEqual(state["buffer_ratio"], 0.35)
        self.assertEqual(state["nodes"], [])
        self.init(goal="Replace existing work", error=True)
        self.assertEqual(self.state(), state)

    def test_init_rejects_invalid_inputs_and_file_workspace(self):
        self.init(hours="nan", error=True)
        self.init(hours="0", error=True)
        self.init(deadline="2026-02-30", error=True)
        self.init("--buffer-ratio", "0.29", error=True)
        self.init("--buffer-ratio", "0.41", error=True)
        self.assertFalse(self.state_file.exists())
        self.workspace = self.workspace.parent / "ordinary-file"
        self.workspace.write_bytes(b"keep")
        self.init(error=True)
        self.assertEqual(self.workspace.read_bytes(), b"keep")

    def test_upsert_preserves_then_clears_optional_fields(self):
        self.init()
        self.upsert("spec")
        self.upsert("test")
        self.upsert("run", "--parent", "spec", "--depends-on", "spec,test",
                    "--resources-json", '["Video 02:10"]', "--quiz-json", '["为何？"]',
                    "--status", "in_progress", "--notes", "Next run", kind="blackbox")
        self.upsert("run", title="运行", hours=2.5, kind="blackbox")
        self.assertEqual(len(self.state()["nodes"]), 3)
        node = self.node("run")
        self.assertEqual(node["title"], "运行")
        self.assertEqual(node["kind"], "blackbox")
        self.assertEqual(node["est_hours"], 2.5)
        self.assertEqual(node["status"], "in_progress")
        self.assertEqual(node["parent"], "spec")
        self.assertEqual(node["depends_on"], ["spec", "test"])
        self.assertEqual(node["resources"], ["Video 02:10"])
        self.assertEqual(node["quiz"], ["为何？"])
        self.assertEqual(node["notes"], "Next run")
        self.cli("validate")
        self.upsert("run", "--parent", "", "--depends-on", "", "--quiz-json", "[]")
        node = self.node("run")
        self.assertIsNone(node["parent"])
        self.assertEqual(node["depends_on"], [])
        self.assertEqual(node["quiz"], [])

    def test_audit_counts_only_unfinished_work(self):
        self.init("--buffer-ratio", "0.40")
        self.upsert("done", "--status", "mastered", hours=40)
        self.upsert("blocked", "--status", "locked", hours=10)
        for hours, verdict, cut, days in [
            (2, "FEASIBLE", 0, 0),
            (4, "TIGHT_NEEDS_SCOPE_CUT", 2, 3),
            (8, "HIGH_RISK", 6, 7),
        ]:
            with self.subTest(hours=hours):
                self.upsert("lab", "--status", "in_progress", hours=hours)
                result = self.cli("audit", "--as-of", START.isoformat())
                self.assertEqual(result["remaining_days"], 14)
                self.assertEqual(result["effective_hours"], 12)
                self.assertEqual(result["estimated_hours"], 10 + hours)
                self.assertEqual(result["verdict"], verdict)
                self.assertEqual(result["cut_hours"], cut)
                self.assertEqual(result["extension_days"], days)

    def test_rejected_mutations_leave_state_untouched(self):
        self.init()
        self.upsert("root")
        self.upsert("child", "--parent", "root")
        before = self.state_file.read_bytes()
        self.upsert("root", "--depends-on", "child", error=True)
        self.upsert("bad", "--depends-on", "missing", error=True)
        self.upsert("../path", error=True)
        self.upsert("bad", "--resources-json", "{}", error=True)
        self.upsert("bad", "--quiz-json", "[", error=True)
        self.upsert("bad", hours="inf", error=True)
        self.cli("record-review", "--node-id", "missing", "--result", "pass", error=True)
        self.assertEqual(self.state_file.read_bytes(), before)

    def test_replan_retains_progress_and_updates_capacity(self):
        self.init()
        self.upsert("index", "--status", "mastered", "--notes", "Passed unit check")
        self.upsert("demo", hours=9)
        before = self.state()["nodes"]
        self.cli("replan", "--goal", "Minimal demo", "--deadline", "2026-01-22",
                 "--weekly-hours", "4", "--buffer-ratio", "0.3", "--as-of", "2026-01-08")
        state = self.state()
        self.assertEqual(state["nodes"], before)
        self.assertEqual(state["goal"], "Minimal demo")
        audit = self.cli("audit", "--as-of", "2026-01-08")
        self.assertEqual(audit["effective_hours"], 5.6)
        self.assertEqual(audit["verdict"], "HIGH_RISK")
        self.cli("replan", "--weekly-hours", "-1", error=True)
        self.assertEqual(self.state(), state)

    def test_validate_detects_corrupt_state_and_combined_cycles(self):
        self.init()
        self.upsert("root")
        self.upsert("child", "--parent", "root")
        self.upsert("leaf", "--depends-on", "child")
        self.cli("validate")
        valid = self.state_file.read_bytes()
        for changes in [
            {"parent": "missing"}, {"depends_on": ["missing"]},
            {"parent": "child"}, {"depends_on": ["leaf"]},
            {"status": "finished"}, {"kind": "optional"}, {"id": "child"},
        ]:
            with self.subTest(changes=changes):
                state = json.loads(valid)
                root = next(n for n in state["nodes"] if n["id"] == "root")
                root.update(changes)
                self.state_file.write_text(json.dumps(state), encoding="utf-8")
                self.cli("validate", error=True)
        state = json.loads(valid)
        del state["goal"]
        self.state_file.write_text(json.dumps(state), encoding="utf-8")
        self.cli("validate", error=True)
        self.state_file.write_text("{", encoding="utf-8")
        self.cli("validate", error=True)

    def test_due_reviews_sorted_by_date_with_quiz(self):
        self.init()
        self.upsert("a", "--status", "mastered", day=date(2026, 1, 3))
        self.upsert("z", "--status", "mastered", "--quiz-json", '["为什么？"]')
        self.upsert("future", "--status", "mastered", day=date(2026, 1, 4))
        self.upsert("unscheduled")
        self.assertEqual(self.cli("due-reviews", "--as-of", "2026-01-01"), [])
        due = self.cli("due-reviews", "--as-of", "2026-01-04")
        self.assertEqual([n["id"] for n in due], ["z", "a"])
        self.assertEqual(due[0]["quiz"], ["为什么？"])
        self.assertEqual(due[0]["interval_index"], 0)
        self.assertEqual(due[0]["next_review_date"], "2026-01-02")

    def test_record_review_progression_cap_and_fail_reset(self):
        self.init(deadline="2026-06-01")
        self.upsert("decode")
        today = START
        for count, days in enumerate([1, 3, 7, 14, 30, 30, 1], start=1):
            result = "fail" if count == 7 else "pass"
            self.cli("record-review", "--node-id", "decode", "--result", result,
                     "--as-of", today.isoformat())
            node = self.node("decode")
            today += timedelta(days=days)
            self.assertEqual(node["next_review_date"], today.isoformat())
            self.assertEqual(node["interval_index"], [1, 3, 7, 14, 30].index(days))
            self.assertEqual(len(node["review_history"]), count)
            self.assertEqual(node["review_history"][-1]["result"], result)
        self.cli("validate")

    def test_render_tree_mermaid_markmap_and_escaped_user_text(self):
        goal = '报告 <img src=x onerror="alert(1)"> & GPU'
        title = "</script><script>alert('x')</script>"
        self.init(goal=goal)
        self.upsert("decode", "--status", "mastered", title=title)
        self.upsert("compare", "--depends-on", "decode", "--status", "in_progress",
                    kind="blackbox")
        self.cli("render-tree", "--as-of", "2026-01-02")
        roadmap = (self.coach / "roadmap.md").read_text(encoding="utf-8")
        page = (self.coach / "knowledge-tree.html").read_text(encoding="utf-8")
        for marker in ["```mermaid", "flowchart TD", "-->", "2026-01-15", "FEASIBLE"]:
            self.assertIn(marker, roadmap)
        for name in ["mastered", "in_progress", "foundation", "blackbox", "due_review"]:
            self.assertIn("classDef " + name, roadmap)
        self.assertIn('class="markmap"', page)
        self.assertIn("markmap-autoloader", page)
        self.assertIn("FEASIBLE", page)
        for value in [goal, title]:
            self.assertIn(html.escape(value), page)
            self.assertNotIn(value, page)
        for output in [roadmap, page]:
            self.assertRegex(output, r"50(?:\.0+)?%")

    def test_render_checks_both_destinations_before_writing(self):
        self.init()
        (self.coach / "knowledge-tree.html").mkdir()
        self.cli("render-tree", error=True)
        self.assertFalse((self.coach / "roadmap.md").exists())

    def test_demo_is_reproducible_from_state(self):
        demo = ROOT / "examples" / "riscv-gpu-demo" / ".jit-coach"
        self.coach.mkdir(parents=True)
        original = (demo / "learning-state.json").read_bytes()
        self.state_file.write_bytes(original)
        result = self.cli("render-tree", "--as-of", "2026-12-14")
        self.assertEqual(self.state_file.read_bytes(), original)
        self.assertEqual(result["due_reviews"], 2)
        for name in ("roadmap.md", "knowledge-tree.html"):
            self.assertEqual((self.coach / name).read_text(encoding="utf-8"),
                             (demo / name).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
