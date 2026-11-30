"""Mutation tests: break the package in specific ways and check the validator says so.
A validator that passes everything is worse than none."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import REPO

IGNORE = shutil.ignore_patterns(".git", "dist", "__pycache__", ".ruff_cache")


class ValidatorMutationTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = os.path.join(self._tmp.name, "repo")
        shutil.copytree(REPO, self.repo, ignore=IGNORE)

    def tearDown(self):
        self._tmp.cleanup()

    def p(self, *parts):
        return os.path.join(self.repo, *parts)

    def edit(self, rel, old, new):
        path = self.p(*rel.split("/"))
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn(old, text, f"mutation target missing in {rel}")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text.replace(old, new, 1))

    def validate(self):
        r = subprocess.run([sys.executable, self.p("tests", "validate_skill.py")], capture_output=True, text=True)
        return r.returncode, r.stdout

    def assertCaught(self, fragment):
        code, out = self.validate()
        self.assertEqual(code, 1, f"validator missed the mutation:\n{out}")
        self.assertIn(fragment, out)

    def test_unmutated_copy_passes(self):
        code, out = self.validate()
        self.assertEqual(code, 0, out)

    def test_unknown_frontmatter_key(self):
        self.edit("skills/agent-guardrails/SKILL.md", "license: MIT\n", "license: MIT\ncontext: fork\n")
        self.assertCaught("unknown frontmatter key 'context'")

    def test_missing_referenced_file(self):
        os.remove(self.p("skills", "agent-guardrails", "assets", "templates", "claude-hooks.json"))
        self.assertCaught("mentions assets/templates/claude-hooks.json")

    def test_missing_toolkit_script(self):
        os.remove(self.p("skills", "agent-guardrails", "scripts", "initial_audit.py"))
        self.assertCaught("skills/guardrails-audit/SKILL.md mentions scripts/initial_audit.py")

    def test_input_files_line_out_of_date(self):
        with open(self.p("skills", "guardrails-audit", "evals", "go-service-readiness", "files", "extra.go"), "w") as f:
            f.write("package main\n")
        self.assertCaught("listing exactly the files in files/")

    def test_case_without_graders(self):
        shutil.rmtree(self.p("skills", "agent-guardrails", "evals", "agents-md-review", "graders"))
        self.assertCaught("no graders")

    def test_unquoted_schema_version(self):
        self.edit("skills/agent-guardrails/evals/agents-md-review/case.yaml", 'schema_version: "1.1"', "schema_version: 1.1")
        self.assertCaught('schema_version must be "1.1", quoted')

    def test_query_that_should_trigger_both_skills(self):
        path = self.p("skills", "guardrails-audit", "evals", "trigger-queries.json")
        with open(path, encoding="utf-8") as f:
            rows = json.load(f)
        with open(self.p("skills", "agent-guardrails", "evals", "trigger-queries.json"), encoding="utf-8") as f:
            stolen = next(r for r in json.load(f) if r["should_trigger"])
        rows.append(stolen)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f)
        self.assertCaught("should trigger both")

    def test_too_few_negative_queries(self):
        path = self.p("skills", "agent-guardrails", "evals", "trigger-queries.json")
        with open(path, encoding="utf-8") as f:
            rows = [r for r in json.load(f) if r["should_trigger"]]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f)
        self.assertCaught("needs >= 8 should-trigger and >= 8 should-not-trigger")

    def test_plugin_version_drift(self):
        with open(self.p("VERSION"), "w") as f:
            f.write("9.9.9\n")
        self.assertCaught("plugin.json version")

    def test_legacy_evals_json(self):
        with open(self.p("skills", "agent-guardrails", "evals", "evals.json"), "w") as f:
            f.write("{}")
        self.assertCaught("legacy format")

    def test_attribution_removed(self):
        self.edit("skills/guardrails-audit/SKILL.md", "Lauren Tan", "the author")
        self.assertCaught("guardrails-audit/SKILL.md: attribution")


if __name__ == "__main__":
    unittest.main()
