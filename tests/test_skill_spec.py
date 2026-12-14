"""Guard the distributable skill and its state contract without dependencies."""

import json
import re
import runpy
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "jit-research-coach"
DEMO = ROOT / "examples" / "riscv-gpu-demo" / ".jit-coach"
DOCUMENT = (SKILL / "SKILL.md").read_text(encoding="utf-8")
SCHEMA = json.loads((SKILL / "assets" / "state.schema.json").read_text(encoding="utf-8"))


class SkillSpecTests(unittest.TestCase):
    def test_yaml_frontmatter(self):
        # Use a strict YAML subset: mappings with JSON-quoted string values.
        lines = DOCUMENT.splitlines()
        self.assertEqual(lines[0], "---")
        self.assertIn("---", lines[1:])
        fields = {}
        current = fields
        for line in lines[1:lines.index("---", 1)]:
            if line == "metadata:":
                self.assertNotIn("metadata", fields)
                fields["metadata"] = current = {}
                continue
            match = re.fullmatch(r'(  )?([a-z]+): (".*")', line)
            self.assertIsNotNone(match, line)
            indent, key, value = match.groups()
            if not indent:
                current = fields
            else:
                self.assertIs(current, fields.get("metadata"))
            self.assertNotIn(key, current)
            current[key] = json.loads(value)
            self.assertIsInstance(current[key], str)

        self.assertEqual(set(fields), {"name", "description", "license", "compatibility", "metadata"})
        self.assertEqual(fields["name"], SKILL.name)
        self.assertRegex(fields["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(fields["name"]), 64)
        description = fields["description"]
        self.assertTrue(description.strip())
        self.assertLessEqual(len(description), 1024)
        self.assertRegex(description, r"[A-Za-z]")
        self.assertRegex(description, r"[\u4e00-\u9fff]")
        self.assertEqual(fields["license"], "MIT")
        self.assertEqual(fields["compatibility"], "Requires Python 3.9+ (standard library only)")
        self.assertEqual(set(fields["metadata"]), {"author", "version"})
        self.assertTrue(fields["metadata"]["author"].strip())
        self.assertEqual(fields["metadata"]["version"], "1.0.0")

    def test_line_budget_and_relative_files(self):
        self.assertLessEqual(len(DOCUMENT.splitlines()), 250)
        # Workspace files live outside the package and are created at runtime.
        links = set(re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", DOCUMENT))
        links.update(re.findall(r"(?:assets|references|scripts)/[\w.-]+", DOCUMENT))
        self.assertTrue({
            "references/feasibility-and-pacing.md", "references/resource-and-review.md",
            "assets/state.schema.json", "scripts/learning_ops.py",
        }.issubset(links))
        for link in links:
            with self.subTest(link=link):
                path = SKILL / link
                self.assertFalse(Path(link).is_absolute())
                self.assertIn(SKILL, path.resolve().parents)
                self.assertTrue(path.is_file())

    def test_schema_matches_cli(self):
        ops = runpy.run_path(str(SKILL / "scripts" / "learning_ops.py"))
        self.assertEqual(SCHEMA["$schema"], "https://json-schema.org/draft/2020-12/schema")
        defs = SCHEMA["$defs"]
        node = defs["node"]["properties"]
        review = defs["review"]["properties"]
        audit = defs["feasibility"]["properties"]
        self.assertCountEqual(node["kind"]["enum"], ops["KINDS"])
        self.assertCountEqual(node["status"]["enum"], ops["STATUSES"])
        self.assertCountEqual(audit["verdict"]["enum"], ops["VERDICTS"])
        self.assertEqual(review["interval_days"]["enum"], list(ops["INTERVALS"]))
        self.assertEqual(node["interval_index"]["maximum"], len(ops["INTERVALS"]) - 1)

    def test_schema_fields_match_demo(self):
        state = json.loads((DEMO / "learning-state.json").read_text(encoding="utf-8"))
        nodes = state["nodes"]
        reviews = [review for node in nodes for review in node["review_history"]]
        self.assertGreaterEqual(len(nodes), 8)
        self.assertTrue(reviews)
        self.assertEqual(state["schema_version"], SCHEMA["properties"]["schema_version"]["const"])
        defs = SCHEMA["$defs"]
        for key in ("kind", "status"):
            self.assertCountEqual({n[key] for n in nodes}, defs["node"]["properties"][key]["enum"])
        for spec, records in [
            (SCHEMA, [state]),
            (defs["feasibility"], [state["feasibility"]]),
            (defs["node"], nodes),
            (defs["review"], reviews),
        ]:
            self.assertFalse(spec["additionalProperties"])
            self.assertCountEqual(spec["required"], spec["properties"])
            for field in spec["properties"].values():
                self.assertTrue(field["description"].strip())
            for record in records:
                self.assertEqual(set(record), set(spec["required"]))


if __name__ == "__main__":
    unittest.main()
