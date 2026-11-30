"""The in-loop hook (Claude Code) and the commit hooks shipped in skills/agent-guardrails/assets/templates/."""
import json
import os
import shutil
import subprocess
import sys
import unittest

from helpers import REPO, SCRIPTS, FixtureCase, read_json

TEMPLATES = os.path.join(REPO, "skills", "agent-guardrails", "assets", "templates")
HOOK = os.path.join(SCRIPTS, "ratchet_hook.py")
CONFIG = {"baseline_file": ".guardrails-baseline.json",
          "rules": [{"name": "no-sleep", "pattern": r"\btime\.sleep\(", "globs": ["src/**/*.py"],
                     "message": "Use the scheduler instead."}]}


class RatchetHookTest(FixtureCase):
    def setUp(self):
        super().setUp()
        self.tree({".guardrails.json": json.dumps(CONFIG),
                   ".guardrails-baseline.json": json.dumps({"no-sleep": 1}),
                   "src/a.py": "import time\ntime.sleep(1)\n"})

    def hook(self, event=None, project_dir=True, stdin=None):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        if project_dir:
            env["CLAUDE_PROJECT_DIR"] = self.root
        data = stdin if stdin is not None else json.dumps(event or {})
        p = subprocess.run([sys.executable, HOOK], input=data, capture_output=True, text=True,
                           env=env, cwd=REPO, timeout=60)
        return p.returncode, p.stdout, p.stderr

    def add_violation(self):
        self.tree({"src/b.py": "import time\ntime.sleep(2)\n"})

    def test_clean_repo_passes_silently(self):
        code, out, err = self.hook({"hook_event_name": "Stop", "stop_hook_active": False})
        self.assertEqual((code, out, err), (0, "", ""))

    def test_new_violation_blocks_stop_with_reason_on_stderr(self):
        self.add_violation()
        code, out, err = self.hook({"hook_event_name": "Stop", "stop_hook_active": False})
        self.assertEqual(code, 2)
        self.assertIn("[no-sleep] FAIL: 2 violations, baseline 1. Use the scheduler instead.", err)
        self.assertIn("src/b.py:2", err)
        self.assertIn("Fix the root cause", err)

    def test_never_blocks_twice_in_a_row(self):
        self.add_violation()
        code, _, _ = self.hook({"hook_event_name": "Stop", "stop_hook_active": True})
        self.assertEqual(code, 0)

    def test_post_tool_use_reports_too(self):
        self.add_violation()
        code, _, err = self.hook({"hook_event_name": "PostToolUse", "tool_name": "Edit",
                                  "tool_input": {"file_path": self.path("src/b.py")}})
        self.assertEqual(code, 2)
        self.assertIn("src/b.py:2", err)

    def test_falls_back_to_event_cwd(self):
        self.add_violation()
        code, _, _ = self.hook({"hook_event_name": "Stop", "cwd": self.root}, project_dir=False)
        self.assertEqual(code, 2)

    def test_repo_without_config_is_ignored(self):
        os.remove(self.path(".guardrails.json"))
        self.add_violation()
        self.assertEqual(self.hook({"hook_event_name": "Stop"})[0], 0)

    def test_missing_baseline_does_not_block(self):
        os.remove(self.path(".guardrails-baseline.json"))
        self.assertEqual(self.hook({"hook_event_name": "Stop"})[0], 0)

    def test_broken_config_is_a_notice_not_a_block(self):
        self.tree({".guardrails.json": json.dumps({"rules": []})})
        code, _, err = self.hook({"hook_event_name": "Stop"})
        self.assertEqual(code, 1)
        self.assertIn("No rules found", err)

    def test_garbage_stdin_is_tolerated(self):
        self.add_violation()
        self.assertEqual(self.hook(stdin="not json")[0], 2)
        self.assertEqual(self.hook(stdin="")[0], 2)

    def test_hook_never_writes_the_baseline(self):
        self.add_violation()
        self.hook({"hook_event_name": "Stop"})
        self.assertEqual(read_json(self.path(".guardrails-baseline.json")), {"no-sleep": 1})


class HookTemplatesTest(unittest.TestCase):
    def test_claude_hooks_template(self):
        with open(os.path.join(TEMPLATES, "claude-hooks.json"), encoding="utf-8") as f:
            cfg = json.load(f)
        stop = cfg["hooks"]["Stop"]
        self.assertEqual(len(stop), 1)
        self.assertNotIn("matcher", stop[0], "Stop hooks take no matcher")
        h = stop[0]["hooks"][0]
        self.assertEqual(h["type"], "command")
        self.assertIn("${CLAUDE_PROJECT_DIR}/.guardrails/scripts/ratchet_hook.py", h["command"])
        self.assertGreater(h["timeout"], 60, "hook timeout must exceed the script's own 60s default")

    def test_pre_commit_template_runs_the_ratchet(self):
        with open(os.path.join(TEMPLATES, "pre-commit-config.yaml"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("entry: python3 .guardrails/scripts/violation_ratchet.py --config .guardrails.json", text)
        self.assertIn("pass_filenames: false", text)


@unittest.skipUnless(shutil.which("git") and shutil.which("sh") and os.name != "nt", "needs git and sh")
class GitPreCommitScriptTest(FixtureCase):
    def test_blocks_a_commit_that_raises_a_count(self):
        shutil.copytree(SCRIPTS, self.path(".guardrails/scripts"))
        self.tree({".guardrails.json": json.dumps(CONFIG),
                   ".guardrails-baseline.json": json.dumps({"no-sleep": 1}),
                   "src/a.py": "import time\ntime.sleep(1)\n"})
        run = lambda *a: subprocess.run(a, cwd=self.root, capture_output=True, text=True)
        run("git", "init", "-q")
        run("git", "config", "user.email", "ci@example.com")
        run("git", "config", "user.name", "ci")
        hook = self.path(".git/hooks/pre-commit")
        shutil.copy(os.path.join(TEMPLATES, "git-pre-commit.sh"), hook)
        os.chmod(hook, 0o755)
        run("git", "add", "-A")
        self.assertEqual(run("git", "commit", "-q", "-m", "ok").returncode, 0)
        self.tree({"src/b.py": "import time\ntime.sleep(2)\n"})
        run("git", "add", "-A")
        p = run("git", "commit", "-q", "-m", "adds a violation")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("FAIL", p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
