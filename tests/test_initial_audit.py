import os
import unittest

from helpers import TS_PY_REPO, FixtureCase, read_json, run_script


class InitialAuditTest(FixtureCase):
    def test_report_sections_and_hotspots(self):
        self.tree(TS_PY_REPO)
        code, out = run_script("initial_audit.py", self.root)
        self.assertEqual(code, 0, out)
        for heading in ("## 1. Stack", "## 2. Guardrail coverage", "## 3. Gaps",
                        "## 4. Agent instruction files", "## 5. Hotspot scan", "## 6. Suggested next steps"):
            self.assertIn(heading, out)
        self.assertRegex(out, r"`no-use-effect` \(node\) \| 1 \|")
        self.assertRegex(out, r"`no-explicit-any` \(node\) \| 2 \|")
        self.assertRegex(out, r"`no-broad-except` \(python\) \| 1 \|")
        self.assertRegex(out, r"`no-time-sleep` \(python\) \| 1 \|")
        # Go candidates must not appear for a repo with no Go.
        self.assertNotIn("(go)", out)

    def test_out_and_write_config(self):
        self.tree(TS_PY_REPO)
        code, out = run_script("initial_audit.py", self.root, "--out", "GUARDRAILS_AUDIT.md", "--write-config")
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(self.path("GUARDRAILS_AUDIT.md")))
        cfg = read_json(self.path(".guardrails.json"))
        names = {r["name"] for r in cfg["rules"]}
        self.assertIn("no-use-effect", names)
        self.assertIn("no-broad-except", names)
        # Only candidates with hits become rules.
        self.assertNotIn("no-lint-suppressions-python", names)
        for r in cfg["rules"]:
            self.assertTrue(r["message"])
            self.assertTrue(r["globs"])

    def test_out_flag_before_path_and_no_path(self):
        """`--out FILE` must not be mistaken for the repo path, whatever the argument order."""
        self.tree(TS_PY_REPO)
        code, out = run_script("initial_audit.py", "--out", "report.md", cwd=self.root)
        self.assertEqual(code, 0, out)
        with open(self.path("report.md"), encoding="utf-8") as f:
            report = f.read()
        self.assertIn(f"Repo: `{self.root}`", report)
        code, out = run_script("initial_audit.py", "--out", "r2.md", self.root)
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(self.path("r2.md")))

    def test_non_ascii_agent_file_and_source(self):
        """Regression: non-ASCII text must not crash the audit (Windows pipes default to a legacy code page)."""
        self.tree({"AGENTS.md": "- Never call `time.sleep` — use the scheduler (règle ✓).\n",
                   "pyproject.toml": "[project]\nname = 'x'\n",
                   "café/módulo.py": "import time\ntime.sleep(1)  # été\n"})
        code, out = run_script("initial_audit.py", self.root, "--out", "a.md")
        self.assertEqual(code, 0, out)
        with open(self.path("a.md"), encoding="utf-8") as f:
            report = f.read()
        self.assertIn("—", report)
        self.assertRegex(report, r"`no-time-sleep` \(python\) \| 1 \|")

    def test_broad_except_catches_all_common_forms(self):
        """Regression: `except Exception as e:` (the form agents write most) was missed."""
        self.tree({"pyproject.toml": "[project]\nname = 'x'\n",
                   "m.py": "try: pass\nexcept: pass\n"
                           "try: pass\nexcept Exception as e: pass\n"
                           "try: pass\nexcept (Exception, KeyError): pass\n"
                           "try: pass\nexcept ValueError: pass\n"
                           "try: pass\nexcept ExceptionGroup: pass\n"})
        code, out = run_script("initial_audit.py", self.root)
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"`no-broad-except` \(python\) \| 3 \|")

    def test_rejects_missing_repo(self):
        code, out = run_script("initial_audit.py", self.path("nope"))
        self.assertNotEqual(code, 0)
        self.assertIn("Not a directory", out)

    def test_write_config_does_not_overwrite(self):
        self.tree(TS_PY_REPO)
        self.tree({".guardrails.json": '{"rules": []}'})
        code, out = run_script("initial_audit.py", self.root, "--write-config")
        self.assertEqual(code, 0, out)
        self.assertIn("not overwritten", out)
        self.assertEqual(read_json(self.path(".guardrails.json")), {"rules": []})

    def test_generated_config_round_trips_through_ratchet(self):
        self.tree(TS_PY_REPO)
        run_script("initial_audit.py", self.root, "--write-config")
        code, out = run_script("violation_ratchet.py", "--config", ".guardrails.json", "--update", cwd=self.root)
        self.assertEqual(code, 0, out)
        code, out = run_script("violation_ratchet.py", "--config", ".guardrails.json", cwd=self.root)
        self.assertEqual(code, 0, out)
        base = read_json(self.path(".guardrails-baseline.json"))
        self.assertEqual(base["no-use-effect"], 1)


if __name__ == "__main__":
    unittest.main()
