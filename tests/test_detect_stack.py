import json
import os
import unittest

from helpers import TS_PY_REPO, FixtureCase, run_script, write_tree


def detect(root):
    code, out = run_script("detect_stack.py", root, "--json")
    assert code == 0, out
    return json.loads(out)


class DetectStackTest(FixtureCase):
    def test_ts_python_monorepo(self):
        self.tree(TS_PY_REPO)
        r = detect(self.root)
        self.assertEqual(r["stack_families"], ["node", "python"])
        self.assertEqual(r["suggested_reference_files"], ["javascript-typescript.md", "python.md"])
        self.assertTrue(r["monorepo"])
        self.assertIn("React", r["frameworks"])
        self.assertIn("FastAPI", r["frameworks"])
        self.assertIn("TypeScript", r["languages"])
        self.assertIn("AGENTS.md", r["layers"]["L4 prose"]["agent_files"])

    def test_each_stack_family_maps_to_its_reference(self):
        cases = {
            "go": ({"go.mod": "module example.com/svc\n\ngo 1.23\n", "main.go": "package main\n"}, "go.md"),
            "rust": ({"Cargo.toml": "[package]\nname = 'x'\nversion = '0.1.0'\n", "src/main.rs": "fn main() {}\n"}, "rust.md"),
            "jvm": ({"pom.xml": "<project></project>\n", "src/Main.java": "class Main {}\n"}, "jvm.md"),
            "ruby": ({"Gemfile": "source 'https://rubygems.org'\ngem 'rails'\n", "app.rb": "puts 1\n"}, "ruby.md"),
            "php": ({"composer.json": "{}\n", "index.php": "<?php echo 1;\n"}, "php.md"),
        }
        for fam, (files, ref) in cases.items():
            with self.subTest(fam=fam):
                sub = os.path.join(self.root, fam)
                write_tree(sub, files)
                r = detect(sub)
                self.assertEqual(r["stack_families"], [fam])
                self.assertEqual(r["suggested_reference_files"], [ref])
                self.assertFalse(r["monorepo"])

    def test_unknown_stack_falls_back_to_other(self):
        self.tree({"README.md": "hello\n", "main.c": "int main(){return 0;}\n"})
        r = detect(self.root)
        self.assertEqual(r["stack_families"], [])
        self.assertEqual(r["suggested_reference_files"], ["other.md"])

    def test_empty_repo_reports_gaps(self):
        r = detect(self.root)
        joined = " ".join(r["gaps"])
        self.assertIn("No linter", joined)
        self.assertIn("No CI", joined)

    def test_markdown_report(self):
        self.tree(TS_PY_REPO)
        code, out = run_script("detect_stack.py", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("# Stack report", out)
        self.assertIn("references/stacks/python.md", out)

    def test_not_a_directory(self):
        code, out = run_script("detect_stack.py", self.path("missing"))
        self.assertNotEqual(code, 0)
        self.assertIn("Not a directory", out)

    def test_read_only(self):
        self.tree(TS_PY_REPO)
        before = sorted(os.listdir(self.root))
        detect(self.root)
        self.assertEqual(sorted(os.listdir(self.root)), before)


if __name__ == "__main__":
    unittest.main()
