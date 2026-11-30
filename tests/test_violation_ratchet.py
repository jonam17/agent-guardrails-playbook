import json
import unittest

from helpers import FixtureCase, read_json, run_script

CONFIG = {
    "baseline_file": ".guardrails-baseline.json",
    "rules": [{"name": "no-sleep", "pattern": r"\btime\.sleep\(", "globs": ["src/**/*.py"],
               "exclude": ["src/platform/"], "message": "Use the scheduler instead."}],
}


class RatchetTest(FixtureCase):
    def setUp(self):
        super().setUp()
        self.tree({".guardrails.json": json.dumps(CONFIG),
                   "src/a.py": "import time\ntime.sleep(1)\n",
                   "src/platform/clock.py": "import time\ntime.sleep(1)\n"})  # excluded: the approved module

    def ratchet(self, *args):
        return run_script("violation_ratchet.py", "--config", ".guardrails.json", *args, cwd=self.root)

    def baseline(self):
        return read_json(self.path(".guardrails-baseline.json"))

    def test_missing_baseline_fails(self):
        code, out = self.ratchet()
        self.assertEqual(code, 1)
        self.assertIn("no baseline", out)

    def test_update_then_pass(self):
        self.assertEqual(self.ratchet("--update")[0], 0)
        self.assertEqual(self.baseline(), {"no-sleep": 1})  # the excluded file is not counted
        code, out = self.ratchet()
        self.assertEqual(code, 0, out)
        self.assertIn("ok: 1 (baseline 1)", out)

    def test_new_violation_fails_with_message_and_location(self):
        self.ratchet("--update")
        self.tree({"src/b.py": "import time\ntime.sleep(2)\n"})
        code, out = self.ratchet()
        self.assertEqual(code, 1)
        self.assertIn("FAIL: 2 violations, baseline 1. Use the scheduler instead.", out)
        self.assertIn("src/b.py:2", out)

    def test_failure_lists_the_new_hit_even_when_it_sorts_first(self):
        """Regression: the report used to print the last N hits by path order as "the new ones",
        pointing at an old baselined line. Counts can't locate new hits, so list them all."""
        self.tree({"src/a.py": "x = 1\n", "src/z.py": "import time\ntime.sleep(1)\n"})
        self.ratchet("--update")
        self.tree({"src/a.py": "import time\ntime.sleep(2)\n"})
        code, out = self.ratchet()
        self.assertEqual(code, 1)
        self.assertIn("src/a.py:2", out)
        self.assertIn("src/z.py:2", out)
        self.assertIn("1 more than the baseline allows", out)

    def test_failure_listing_is_capped(self):
        self.ratchet("--update")
        self.tree({"src/many.py": "import time\n" + "time.sleep(1)\n" * 60})
        code, out = self.ratchet()
        self.assertEqual(code, 1)
        self.assertIn("... and 11 more", out)

    def test_fix_passes_and_update_lowers(self):
        self.ratchet("--update")
        self.tree({"src/a.py": "x = 1\n"})
        code, out = self.ratchet()
        self.assertEqual(code, 0)
        self.assertIn("lower the baseline", out)
        self.assertEqual(self.ratchet("--update")[0], 0)
        self.assertEqual(self.baseline(), {"no-sleep": 0})

    def test_update_refuses_to_raise(self):
        self.ratchet("--update")
        self.tree({"src/b.py": "import time\ntime.sleep(2)\n"})
        code, out = self.ratchet("--update")
        self.assertEqual(code, 1)
        self.assertIn("refusing to raise baseline (1 -> 2)", out)
        self.assertEqual(self.baseline(), {"no-sleep": 1})

    def test_not_raised_vs(self):
        self.ratchet("--update")
        self.tree({"base.json": json.dumps({"no-sleep": 1})})
        self.assertEqual(self.ratchet("--not-raised-vs", "base.json")[0], 0)
        # A PR that hand-edits the baseline upward is caught.
        self.tree({".guardrails-baseline.json": json.dumps({"no-sleep": 5})})
        code, out = self.ratchet("--not-raised-vs", "base.json")
        self.assertEqual(code, 1)
        self.assertIn("baseline raised 1 -> 5", out)
        # A brand-new rule (absent on the base branch) is allowed.
        self.tree({".guardrails-baseline.json": json.dumps({"no-sleep": 1, "new-rule": 3})})
        self.assertEqual(self.ratchet("--not-raised-vs", "base.json")[0], 0)

    def test_non_ascii_hit_is_printed(self):
        self.ratchet("--update")
        self.tree({"src/b.py": "import time\ntime.sleep(2)  # été ✓\n"})
        code, out = self.ratchet()
        self.assertEqual(code, 1)
        self.assertIn("src/b.py:2", out)

    def test_next_picks_the_worst_file_and_is_read_only(self):
        self.ratchet("--update")
        self.tree({"src/b.py": "import time\ntime.sleep(1)\ntime.sleep(2)\n"})
        before = self.baseline()
        code, out = self.ratchet("--next")
        self.assertEqual(code, 0, out)
        self.assertIn("[no-sleep] next: src/b.py (2 of 3 violations, baseline 1)", out)
        self.assertIn("src/b.py:2", out)
        self.assertIn("src/b.py:3", out)
        self.assertNotIn("src/a.py:2", out)
        self.assertIn("why: Use the scheduler instead.", out)
        self.assertEqual(self.baseline(), before)

    def test_next_ties_break_alphabetically(self):
        self.tree({"src/c.py": "import time\ntime.sleep(1)\n"})
        code, out = self.ratchet("--next")
        self.assertEqual(code, 0, out)
        self.assertIn("next: src/a.py (1 of 2 violations, no baseline yet)", out)

    def test_next_with_nothing_left(self):
        self.tree({"src/a.py": "x = 1\n"})
        code, out = self.ratchet("--next")
        self.assertEqual(code, 0)
        self.assertIn("nothing to burn down", out)

    def test_next_rule_filter(self):
        cfg = dict(CONFIG, rules=CONFIG["rules"] + [
            {"name": "no-print", "pattern": r"\bprint\(", "globs": ["src/**/*.py"], "message": "Use logging."}])
        self.tree({".guardrails.json": json.dumps(cfg), "src/p.py": "print(1)\n"})
        code, out = self.ratchet("--next", "--rule", "no-print")
        self.assertEqual(code, 0, out)
        self.assertIn("[no-print] next: src/p.py", out)
        self.assertNotIn("[no-sleep]", out)
        code, out = self.ratchet("--next", "--rule", "typo")
        self.assertEqual(code, 2)
        self.assertIn("unknown rule(s): typo", out)

    def test_conflicting_modes_rejected(self):
        code, out = self.ratchet("--next", "--update")
        self.assertEqual(code, 2)
        self.assertIn("choose one of", out)
        code, out = self.ratchet("--rule", "no-sleep")
        self.assertEqual(code, 2)
        self.assertIn("--rule only works with --next", out)

    def test_single_rule_mode(self):
        code, out = run_script("violation_ratchet.py", "--name", "no-sleep", "--pattern", r"time\.sleep\(",
                               "--glob", "src/*.py", "--update", cwd=self.root)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.baseline(), {"no-sleep": 1})

    def test_single_rule_mode_requires_args(self):
        code, out = run_script("violation_ratchet.py", "--name", "x", cwd=self.root)
        self.assertEqual(code, 2)
        self.assertIn("provide --config", out)

    def test_empty_config_errors(self):
        self.tree({".guardrails.json": json.dumps({"rules": []})})
        code, out = self.ratchet()
        self.assertNotEqual(code, 0)
        self.assertIn("No rules found", out)


if __name__ == "__main__":
    unittest.main()
