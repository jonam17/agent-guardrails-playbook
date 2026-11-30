#!/usr/bin/env python3
"""Classify rules in AGENTS.md / CLAUDE.md / .cursorrules as encodable vs judgment (heuristic).

Usage: python audit_agent_files.py [repo_path]
The output is a starting point for human/agent review, not a verdict.
"""
import os, re, sys

FILES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules", ".windsurfrules",
         ".github/copilot-instructions.md"]
RULES = [  # (regex, suggested mechanism)
    (r"\b(import|imports|layer|boundary|boundaries|folder|director(y|ies)|module)\b", "L2: import-boundary rule + directory convention"),
    (r"\b(any|type|types|typed|nullable|null|enum|schema)\b", "L1: stricter types / schema validation"),
    (r"\b(test|tests|coverage|assert|e2e|regression)\b", "L3: test or CI coverage gate"),
    (r"\b(format|formatting|naming|camelcase|snake_case|semicolon|indent|style|lint)\b", "L2: formatter or lint rule"),
    (r"\b(never|do not|don't|must not|avoid|ban|forbid|deprecated)\b.*(`[^`]+`|\buse\b|\bcall\b)", "L2: ban the API (restricted-syntax / banned-api)"),
    (r"\b(comment|comments|todo|fixme|hack)\b", "L2: comment policy rule"),
    (r"\b(commit|branch|pr|pull request|changelog)\b", "Hook/CI: commit or PR check"),
]
JUDGMENT = r"\b(tone|voice|prefer|consider|explain|ask|clarify|be concise|friendly|when unsure|trade-?off|product|ux)\b"

def lines(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        for i, l in enumerate(f, 1):
            s = l.strip()
            if re.match(r"^([-*+]|\d+[.)])\s+\S", s) or (len(s) > 30 and not s.startswith("#")):
                yield i, re.sub(r"^([-*+]|\d+[.)])\s+", "", s)

def main():
    # Source lines and paths may be non-ASCII; never crash on a legacy console/pipe encoding (Windows).
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    found = [p for p in FILES if os.path.isfile(os.path.join(root, p))]
    d = os.path.join(root, ".cursor", "rules")
    if os.path.isdir(d):
        found += [".cursor/rules/" + f for f in sorted(os.listdir(d))]
    if not found:
        print("No agent instruction files found."); return
    enc = jud = 0
    print("| File:line | Rule | Classification | Suggested mechanism |\n|---|---|---|---|")
    for rel in found:
        for n, text in lines(os.path.join(root, rel)):
            mech = next((m for p, m in RULES if re.search(p, text, re.I)), None)
            if mech and not re.search(JUDGMENT, text, re.I):
                enc += 1; cls = "encodable"
            else:
                jud += 1; cls, mech = "judgment/unclear", "keep as prose (re-check)"
            print(f"| {rel}:{n} | {text[:90].replace('|','/')} | {cls} | {mech} |")
    print(f"\nEncodable: {enc} | Judgment/unclear: {jud} | Prose that could move into code: {enc/(enc+jud or 1):.0%}")

if __name__ == "__main__":
    main()
