"""Docs state facts that are derivable from the tree. Pin each one to its source instead of
trusting hand edits to keep up (approach borrowed from michael-denyer/pstack-claude)."""
import json
import os
import re
import unittest

from helpers import REPO, SCRIPTS


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as f:
        return f.read()


README = read("README.md")
SKILLS = sorted(d for d in os.listdir(os.path.join(REPO, "skills"))
                if os.path.isfile(os.path.join(REPO, "skills", d, "SKILL.md")))
TEMPLATES = os.path.join(REPO, "skills", "agent-guardrails", "assets", "templates")
STACK_LABELS = {"javascript-typescript.md": "JS/TS", "python.md": "Python", "go.md": "Go", "rust.md": "Rust",
                "jvm.md": "JVM", "ruby.md": "Ruby", "php.md": "PHP", "other.md": "`other.md`"}


class ReadmeFactsTest(unittest.TestCase):
    def test_scripts_table_matches_scripts_dir(self):
        section = README.split("## Scripts", 1)[1].split("\n## ", 1)[0]
        listed = set(re.findall(r"^\| `(\w+\.py)", section, re.M))
        present = {f for f in os.listdir(SCRIPTS) if f.endswith(".py")}
        self.assertEqual(listed, present)

    def test_every_stack_reference_is_named(self):
        present = set(os.listdir(os.path.join(REPO, "skills", "agent-guardrails", "references", "stacks")))
        self.assertEqual(present, set(STACK_LABELS), "a stack reference was added or removed: update STACK_LABELS and README")
        line = re.search(r"\(JS/TS[^)]*\)", README).group(0)
        for label in STACK_LABELS.values():
            self.assertIn(label, line)

    def test_every_template_is_documented(self):
        for f in os.listdir(TEMPLATES):
            self.assertIn(f"`{f}`", README, f"assets/templates/{f} is not in the README")
        for f in os.listdir(os.path.join(REPO, "templates")):
            self.assertIn(f"`templates/{f}`", README)

    def test_every_skill_is_documented(self):
        for s in SKILLS:
            self.assertIn(f"`skills/{s}/`", README)
            self.assertIn(f"`{s}-<version>.zip`", README)

    def test_install_commands_match_manifests(self):
        market = json.loads(read(".claude-plugin", "marketplace.json"))
        plugin = json.loads(read(".claude-plugin", "plugin.json"))
        self.assertIn(f"/plugin install {plugin['name']}@{market['name']}", README)
        self.assertIn(f"/plugin install {plugin['name']} --marketplace jonam17/{market['name']}", README)
        self.assertIn(f"/{plugin['name']}:guardrails-audit", README)

    def test_python_floor_matches_ruff_and_ci(self):
        floor = re.search(r'target-version = "py3(\d+)"', read("ruff.toml")).group(1)
        ci = read(".github", "workflows", "ci.yml")
        matrix = re.findall(r'"3\.(\d+)"', re.search(r"python: \[(.*?)\]", ci).group(1))
        self.assertEqual(min(matrix, key=int), floor)
        for doc in ("README.md", "CONTRIBUTING.md"):
            self.assertIn(f"3.{floor}+", read(doc), f"{doc} states a different minimum Python")
        self.assertIn(f"Python 3.{floor} to 3.{max(matrix, key=int)}", README)

    def test_ci_os_claim(self):
        ci = read(".github", "workflows", "ci.yml")
        for os_name in ("ubuntu-latest", "macos-latest", "windows-latest"):
            self.assertIn(os_name, ci)
        self.assertIn("Linux, macOS and Windows", README)

    def test_every_action_is_pinned_to_a_sha(self):
        files = [os.path.join(REPO, ".github", "workflows", f) for f in os.listdir(os.path.join(REPO, ".github", "workflows"))]
        files.append(os.path.join(TEMPLATES, "guardrails.yml"))
        for path in files:
            with open(path, encoding="utf-8") as f:
                for n, line in enumerate(f, 1):
                    m = re.search(r"uses: ([\w./-]+)@(\S+)", line)
                    if m and not m.group(1).startswith("docker:"):
                        with self.subTest(file=os.path.basename(path), line=n):
                            self.assertRegex(m.group(2), r"^[0-9a-f]{40}$", "pin actions to a full commit SHA")
                            self.assertRegex(line, r"# v\d+\.\d+\.\d+\s*$", "add the version as a comment")


# Rules that carry real behavior, each pinned by the sentence that states it and why it exists.
# A rewrite that drops one of these should fail loudly, not pass as a clean edit.
RULES = [
    ("skills/agent-guardrails/SKILL.md", "A line is\ndeleted only once its check exists.",
     "eval agents-md-review: never delete a rule before its replacement exists"),
    ("skills/agent-guardrails/SKILL.md", "`--update` refuses to raise a baseline and CI rejects a raised one",
     "the ratchet's core promise; tested in test_violation_ratchet"),
    ("skills/agent-guardrails/SKILL.md", "Confirm with\nthe user before adding dependencies, hooks or CI.",
     "safety: the skill must not change a team's toolchain unasked"),
    ("skills/agent-guardrails/SKILL.md", "When you\ncite these principles to the user, credit her.", "attribution"),
    ("skills/guardrails-audit/SKILL.md", "disable-model-invocation: true",
     "user-invoked orchestration (writing-for-agents split); stripped from Claude.ai zips"),
    ("skills/guardrails-audit/SKILL.md", "Ask before adding dependencies, hooks or CI.", "safety"),
    ("skills/guardrails-audit/SKILL.md", "mark every inferred finding as inferred", "chat-only mode honesty"),
    ("skills/agent-guardrails/scripts/ratchet_hook.py", "already continuing from an earlier block (`stop_hook_active`), so it can never loop",
     "Claude Code Stop hooks that block on every call loop forever"),
]


class SkillRulesTest(unittest.TestCase):
    def test_pinned_rules_are_present(self):
        for rel, phrase, source in RULES:
            with self.subTest(file=rel, source=source):
                text = read(*rel.split("/"))
                self.assertIn(" ".join(phrase.split()), " ".join(text.split()), f"rule dropped ({source})")


if __name__ == "__main__":
    unittest.main()
