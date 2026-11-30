import unittest

from helpers import TS_PY_REPO, FixtureCase, run_script


class AuditAgentFilesTest(FixtureCase):
    def test_classifies_encodable_and_judgment(self):
        self.tree(TS_PY_REPO)
        code, out = run_script("audit_agent_files.py", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("Encodable: 1 | Judgment/unclear: 1", out)
        self.assertRegex(out, r"AGENTS\.md:2 .*\| encodable \| L2: import-boundary")

    def test_cursor_rules_dir_and_claude_md(self):
        self.tree({"CLAUDE.md": "- Do not use `any` in TypeScript types.\n",
                   ".cursor/rules/style.mdc": "- Use snake_case naming for Python modules.\n"})
        code, out = run_script("audit_agent_files.py", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("CLAUDE.md:1", out)
        self.assertIn(".cursor/rules/style.mdc:1", out)
        self.assertIn("Encodable: 2", out)

    def test_no_files(self):
        code, out = run_script("audit_agent_files.py", self.root)
        self.assertEqual(code, 0)
        self.assertIn("No agent instruction files found", out)


if __name__ == "__main__":
    unittest.main()
