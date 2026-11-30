"""End-to-end check of skills/agent-guardrails/assets/templates/guardrails.yml: run its exact commands in a throwaway git repo
that simulates a base branch and a PR branch. Catches drift between the template and the scripts.
(This runs the commands locally; the dogfood job in .github/workflows/ci.yml runs them on GitHub.)
"""
import json
import os
import shutil
import subprocess
import sys
import unittest

from helpers import REPO, SCRIPTS, FixtureCase, read_json

TEMPLATE = os.path.join(REPO, "skills", "agent-guardrails", "assets", "templates", "guardrails.yml")
RATCHET = "python .guardrails/scripts/violation_ratchet.py --config .guardrails.json"
CMDS = {
    "detect": "python .guardrails/scripts/detect_stack.py .",
    "ratchet": RATCHET,
    "not_raised": RATCHET + " --not-raised-vs /tmp/base-baseline.json",
    "show_base": 'git show "origin/${BASE_REF}:.guardrails-baseline.json"',
}


@unittest.skipUnless(shutil.which("git"), "git is required")
class WorkflowTemplateTest(FixtureCase):
    def test_template_uses_the_commands_this_test_runs(self):
        with open(TEMPLATE, encoding="utf-8") as f:
            text = f.read()
        for key, cmd in CMDS.items():
            with self.subTest(step=key):
                self.assertIn(cmd, text, "guardrails.yml template changed; update this test and the docs together")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True)

    def py(self, script, *args):
        p = subprocess.run([sys.executable, os.path.join(".guardrails", "scripts", script), *args],
                           cwd=self.root, capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def setUp(self):
        super().setUp()
        shutil.copytree(SCRIPTS, self.path(".guardrails/scripts"))
        self.tree({"src/a.py": "try:\n    pass\nexcept Exception:\n    pass\n",
                   ".guardrails.json": json.dumps({"baseline_file": ".guardrails-baseline.json", "rules": [
                       {"name": "no-broad-except", "pattern": r"\bexcept\s*(:|\(?\s*(Exception|BaseException)\b)",
                        "globs": ["src/**/*.py"], "message": "Catch specific exceptions."}]})})
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "ci@example.com")
        self.git("config", "user.name", "ci")
        self.assertEqual(self.py("violation_ratchet.py", "--config", ".guardrails.json", "--update")[0], 0)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")
        self.git("checkout", "-q", "-b", "pr")

    def run_pr_checks(self):
        """Mirror of the template's steps, with the base baseline read via git show from main."""
        self.assertEqual(self.py("detect_stack.py", ".")[0], 0)
        ratchet = self.py("violation_ratchet.py", "--config", ".guardrails.json")
        show = subprocess.run(["git", "show", "main:.guardrails-baseline.json"], cwd=self.root,
                              capture_output=True, text=True)
        base_path = self.path("base-baseline.json")
        with open(base_path, "w", encoding="utf-8") as f:
            f.write(show.stdout if show.returncode == 0 else "{}")
        not_raised = self.py("violation_ratchet.py", "--config", ".guardrails.json", "--not-raised-vs", base_path)
        return ratchet[0], not_raised[0]

    def test_clean_pr_passes(self):
        self.tree({"src/b.py": "x = 1\n"})
        self.assertEqual(self.run_pr_checks(), (0, 0))

    def test_pr_adding_a_violation_fails_the_ratchet(self):
        self.tree({"src/b.py": "try:\n    pass\nexcept:\n    pass\n"})
        self.assertEqual(self.run_pr_checks()[0], 1)

    def test_pr_raising_the_baseline_by_hand_fails(self):
        self.tree({"src/b.py": "try:\n    pass\nexcept:\n    pass\n",
                   ".guardrails-baseline.json": json.dumps({"no-broad-except": 2})})
        self.assertEqual(self.run_pr_checks(), (0, 1))

    def test_pr_fixing_a_violation_and_lowering_baseline_passes(self):
        self.tree({"src/a.py": "x = 1\n"})
        self.assertEqual(self.py("violation_ratchet.py", "--config", ".guardrails.json", "--update")[0], 0)
        self.assertEqual(read_json(self.path(".guardrails-baseline.json")), {"no-broad-except": 0})
        self.assertEqual(self.run_pr_checks(), (0, 0))


if __name__ == "__main__":
    unittest.main()
