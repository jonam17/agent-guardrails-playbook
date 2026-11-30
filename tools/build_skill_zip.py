#!/usr/bin/env python3
"""Build one uploadable zip per skill: dist/<skill>-<version>.zip (Claude.ai Settings > Skills).

Each zip holds one top-level `<skill>/` folder plus LICENSE and NOTICE.md, so attribution travels
with it. Builds are reproducible: sorted entries, fixed timestamps.

Upload-specific changes (the repo and the plugin keep the originals):
- SKILL.md frontmatter keeps only the keys Claude.ai accepts (PORTABLE_KEYS). Claude Code-only
  keys such as `disable-model-invocation` are a hard error at upload, so they are dropped.
- `evals/` folders are left out: they are test fixtures, not skill content.
- A skill that uses another skill's files gets a copy of them (BUNDLE), so it works when uploaded
  on its own.

Usage: python tools/build_skill_zip.py [--out-dir dist]
"""
import argparse
import os
import re
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(REPO, "skills")
PORTABLE_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".ruff_cache", "evals"}
SKIP_FILES = {".DS_Store"}
FIXED_TIME = (2026, 1, 1, 0, 0, 0)
# skill -> [(source skill, folder within it)] copied into the skill's own folder
BUNDLE = {"guardrails-audit": [("agent-guardrails", "scripts"), ("agent-guardrails", "references/stacks")]}


def portable_skill_md(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise SystemExit("SKILL.md has no frontmatter")
    kept = [ln for ln in m.group(1).splitlines() if ln.split(":", 1)[0].strip() in PORTABLE_KEYS]
    return "---\n" + "\n".join(kept) + "\n---\n" + text[m.end():]


def walk(base):
    for d, dirs, fns in os.walk(base):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for fn in fns:
            if fn not in SKIP_FILES and not fn.endswith(".pyc"):
                full = os.path.join(d, fn)
                yield full, os.path.relpath(full, base).replace(os.sep, "/")


def entry(arc, data, executable):
    info = zipfile.ZipInfo(arc, FIXED_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o755 if executable else 0o644) << 16
    return info, data


def read(path):
    """Bytes of a file; text files get LF endings so a CRLF checkout builds the same zip."""
    with open(path, "rb") as f:
        data = f.read()
    return data if b"\0" in data else data.replace(b"\r\n", b"\n")


def build(skill, version, out_dir):
    base = os.path.join(SKILLS, skill)
    files = {}
    for full, rel in walk(base):
        files[rel] = (full, read(full))
    for src_skill, folder in BUNDLE.get(skill, []):
        src = os.path.join(SKILLS, src_skill, folder)
        for full, rel in walk(src):
            arc = f"{folder}/{rel}"
            if arc in files:
                raise SystemExit(f"{skill}: bundled {arc} would overwrite the skill's own file")
            files[arc] = (full, read(full))
    full, data = files["SKILL.md"]
    files["SKILL.md"] = (full, portable_skill_md(data.decode("utf-8")).encode("utf-8"))
    for name in ("LICENSE", "NOTICE.md"):
        files[name] = (os.path.join(REPO, name), read(os.path.join(REPO, name)))
    out = os.path.join(out_dir, f"{skill}-{version}.zip")
    with zipfile.ZipFile(out, "w") as zf:
        for rel in sorted(files):
            src, data = files[rel]
            zf.writestr(*entry(f"{skill}/{rel}", data, src.endswith((".py", ".sh"))))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out-dir", default=os.path.join(REPO, "dist"))
    a = ap.parse_args()
    with open(os.path.join(REPO, "VERSION"), encoding="utf-8") as f:
        version = f.read().strip()
    os.makedirs(a.out_dir, exist_ok=True)
    for skill in sorted(os.listdir(SKILLS)):
        if os.path.isfile(os.path.join(SKILLS, skill, "SKILL.md")):
            print(build(skill, version, a.out_dir))


if __name__ == "__main__":
    main()
