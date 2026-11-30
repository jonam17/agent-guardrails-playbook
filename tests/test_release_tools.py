import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

from helpers import REPO

TOOLS = os.path.join(REPO, "tools")


def tool(name, *args):
    p = subprocess.run([sys.executable, os.path.join(TOOLS, name), *args], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


class ReleaseToolsTest(unittest.TestCase):
    def build(self, d):
        code, out, err = tool("build_skill_zip.py", "--out-dir", d)
        self.assertEqual(code, 0, err)
        return {os.path.basename(p): p for p in out.split()}

    def names(self, path):
        with zipfile.ZipFile(path) as zf:
            return zf.namelist()

    def skill_md(self, path, skill):
        with zipfile.ZipFile(path) as zf:
            return zf.read(f"{skill}/SKILL.md").decode("utf-8")

    def test_one_zip_per_skill(self):
        with open(os.path.join(REPO, "VERSION"), encoding="utf-8") as f:
            v = f.read().strip()
        with tempfile.TemporaryDirectory() as d:
            zips = self.build(d)
            self.assertEqual(sorted(zips), [f"agent-guardrails-{v}.zip", f"guardrails-audit-{v}.zip"])
            for name, path in zips.items():
                skill = name.rsplit("-", 1)[0]
                names = self.names(path)
                self.assertTrue(all(n.startswith(f"{skill}/") for n in names), name)
                for required in ("SKILL.md", "LICENSE", "NOTICE.md"):
                    self.assertIn(f"{skill}/{required}", names)
                self.assertFalse(any("/evals/" in n for n in names), f"{name} ships eval fixtures")
                self.assertFalse(any("__pycache__" in n for n in names))

    def test_upload_frontmatter_is_portable(self):
        """Claude.ai rejects Claude Code-only keys at upload; the repo copy keeps them."""
        with tempfile.TemporaryDirectory() as d:
            zips = self.build(d)
            audit = next(p for n, p in zips.items() if n.startswith("guardrails-audit-"))
            text = self.skill_md(audit, "guardrails-audit")
            front = text.split("---\n", 2)[1]
            keys = {ln.split(":", 1)[0] for ln in front.splitlines()}
            self.assertEqual(keys, {"name", "description", "license"})
            with open(os.path.join(REPO, "skills", "guardrails-audit", "SKILL.md"), encoding="utf-8") as f:
                repo_text = f.read()
            self.assertIn("disable-model-invocation: true", repo_text)
            self.assertEqual(text.split("---\n", 2)[2], repo_text.split("---\n", 2)[2], "body must be unchanged")

    def test_audit_zip_bundles_the_toolkit(self):
        with tempfile.TemporaryDirectory() as d:
            zips = self.build(d)
            audit = next(p for n, p in zips.items() if n.startswith("guardrails-audit-"))
            names = set(self.names(audit))
            for f in ("scripts/initial_audit.py", "scripts/detect_stack.py", "scripts/violation_ratchet.py",
                      "references/stacks/go.md", "references/stacks/other.md", "references/adoption-roadmap.md"):
                self.assertIn(f"guardrails-audit/{f}", names)

    def test_zip_build_is_reproducible(self):
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            a, b = self.build(d1), self.build(d2)
            for name in a:
                with open(a[name], "rb") as f1, open(b[name], "rb") as f2:
                    self.assertEqual(f1.read(), f2.read(), f"{name} is not reproducible")

    def test_crlf_checkout_builds_the_same_text(self):
        """Windows checks files out with CRLF; the zip must still hold LF text and parse the frontmatter."""
        sys.path.insert(0, TOOLS)
        try:
            import build_skill_zip as b
        finally:
            sys.path.remove(TOOLS)
        with tempfile.TemporaryDirectory() as d:
            text, blob = os.path.join(d, "SKILL.md"), os.path.join(d, "x.bin")
            with open(text, "wb") as f:
                f.write(b"---\r\nname: x\r\ndisable-model-invocation: true\r\n---\r\nbody\r\n")
            with open(blob, "wb") as f:
                f.write(b"\x00\r\n\x01")
            self.assertEqual(b.read(text), b"---\nname: x\ndisable-model-invocation: true\n---\nbody\n")
            self.assertEqual(b.read(blob), b"\x00\r\n\x01")
            self.assertEqual(b.portable_skill_md(b.read(text).decode()), "---\nname: x\n---\nbody\n")

    def test_gitattributes_pins_lf(self):
        with open(os.path.join(REPO, ".gitattributes"), encoding="utf-8") as f:
            self.assertIn("eol=lf", f.read())

    def test_release_notes_for_current_version(self):
        with open(os.path.join(REPO, "VERSION"), encoding="utf-8") as f:
            v = f.read().strip()
        code, out, err = tool("release_notes.py", f"v{v}")
        self.assertEqual(code, 0, err)
        self.assertIn("### ", out)
        self.assertNotIn(f"## [{v}]", out)  # heading itself is not part of the body
        # A release body must not @-mention people: GitHub notifies them on every release.
        prose = re.sub(r"`[^`]*`", "", out)  # code spans do not notify
        self.assertNotRegex(prose, r"(?<![\w/])@[A-Za-z0-9-]+")
        self.assertNotIn("]: https://", out)

    def test_release_notes_missing_version_fails(self):
        code, _, err = tool("release_notes.py", "99.0.0")
        self.assertNotEqual(code, 0)
        self.assertIn("no notes", err)


if __name__ == "__main__":
    unittest.main()
