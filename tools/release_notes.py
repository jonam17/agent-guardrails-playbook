#!/usr/bin/env python3
"""Print the CHANGELOG.md section for one version (used as the GitHub release body).

Usage: python tools/release_notes.py 0.1.0
Exits non-zero if the section is missing or empty, so a release cannot ship without notes.
"""
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def section(text, version):
    m = re.search(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)", text, re.S | re.M)
    if not m:
        return ""
    # Drop Markdown link definitions ([0.1.0]: https://...) that sit at the end of the file.
    lines = [ln for ln in m.group(1).splitlines() if not re.match(r"^\[[^\]]+\]:\s", ln)]
    return "\n".join(lines).strip()


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: release_notes.py VERSION")
    version = sys.argv[1].lstrip("v")
    with open(os.path.join(REPO, "CHANGELOG.md"), encoding="utf-8") as f:
        body = section(f.read(), version)
    if not body:
        sys.exit(f"CHANGELOG.md has no notes for {version}")
    print(body)


if __name__ == "__main__":
    main()
