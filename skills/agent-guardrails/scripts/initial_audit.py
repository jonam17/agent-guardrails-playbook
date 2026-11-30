#!/usr/bin/env python3
"""First-run audit: detect the stack, review agent instruction files, scan for common
agent-slop hotspots, and propose a starter ratchet config. Read-only unless --write-config.

Usage:
  python initial_audit.py [repo_path] [--out GUARDRAILS_AUDIT.md] [--write-config]
"""
import argparse, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKIP = {".git", "node_modules", "venv", ".venv", "dist", "build", "target", "vendor", "__pycache__", ".next"}

# family -> (extensions, [(name, regex, message)]) ; starter candidates, to be reviewed by a human.
CANDIDATES = {
    "node": ((".ts", ".tsx", ".js", ".jsx", ".mjs"), [
        ("no-use-effect", r"\buseEffect\(", "useEffect needs nuance agents lack. Use an approved wrapper or derive state. Fix the root cause."),
        ("no-imperative-timers", r"\b(setTimeout|requestAnimationFrame|requestIdleCallback)\(", "Timers often patch over architecture problems. Use the scheduler or fix the data flow."),
        ("no-explicit-any", r":\s*any\b|\bas any\b", "Avoid any: model the type. Fix the root cause."),
        ("no-lint-suppressions", r"eslint-disable|@ts-ignore|@ts-expect-error", "Do not suppress checks. Fix the root cause."),
    ]),
    "python": ((".py",), [
        ("no-time-sleep", r"\btime\.sleep\(", "Blocking sleep hides timing bugs. Fix ordering or use the scheduler."),
        ("no-broad-except", r"\bexcept\s*(:|\(?\s*(Exception|BaseException)\b)", "Catch specific exceptions. Fix the root cause."),
        ("no-lint-suppressions", r"#\s*(noqa|type:\s*ignore|pylint:\s*disable)", "Do not suppress checks. Fix the root cause."),
    ]),
    "go": ((".go",), [
        ("no-time-sleep", r"\btime\.Sleep\(", "Fix synchronization at the root cause or use an injected clock."),
        ("no-panic", r"\bpanic\(", "Return errors instead of panicking in product code."),
        ("no-lint-suppressions", r"//\s*nolint", "Do not suppress linters. Fix the root cause."),
    ]),
    "rust": ((".rs",), [
        ("no-unwrap", r"\.unwrap\(\)|\.expect\(", "Handle errors explicitly. Use ? or typed errors."),
        ("no-unsafe", r"\bunsafe\s*\{", "Isolate unsafe in one reviewed module."),
        ("no-lint-allow", r"#!?\[allow\(", "Do not silence lints. Fix the root cause."),
    ]),
    "jvm": ((".java", ".kt", ".scala"), [
        ("no-println", r"System\.out\.print", "Use the logger."),
        ("no-suppress-warnings", r"@SuppressWarnings|@Suppress\(", "Do not suppress warnings. Fix the root cause."),
    ]),
    "ruby": ((".rb",), [("no-rubocop-disable", r"rubocop:disable", "Do not suppress cops. Fix the root cause.")]),
    "php": ((".php",), [("no-phpstan-ignore", r"@phpstan-ignore|@psalm-suppress", "Do not suppress analysis. Fix the root cause.")]),
    "*": ((), [("no-todo-hack-comments", r"\b(TODO|FIXME|HACK|XXX)\b", "Comments excusing shortcuts are escape hatches. Fix the root cause or file a tracked issue.")]),
}
GENERIC_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".py", ".go", ".rs", ".java", ".kt", ".scala", ".rb", ".php")

def run(cmd):
    try:
        # Force UTF-8 on the child's pipes: Windows defaults to a legacy code page and would crash on
        # non-ASCII text in AGENTS.md or file paths.
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=120, env=env).stdout
    except (OSError, subprocess.SubprocessError) as e:
        return f"(failed: {e})"

def collect(root, exts):
    for d, dn, fns in os.walk(root):
        dn[:] = [x for x in dn if x not in SKIP]
        for fn in fns:
            if fn.endswith(exts):
                yield os.path.join(d, fn)

def count(root, exts, rx):
    n, top = 0, {}
    pat = re.compile(rx)
    for p in collect(root, exts):
        try:
            with open(p, encoding="utf-8", errors="ignore") as f:
                c = sum(1 for line in f if pat.search(line))
        except OSError:
            continue
        if c:
            n += c
            top[os.path.relpath(p, root)] = c
    return n, sorted(top.items(), key=lambda kv: -kv[1])[:3]

def main():
    # Source lines and paths may be non-ASCII; never crash on a legacy console/pipe encoding (Windows).
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--out", help="write the report here (relative paths resolve against the repo)")
    ap.add_argument("--write-config", action="store_true", help="draft a starter .guardrails.json in the repo")
    a = ap.parse_args()
    root, out_path = os.path.abspath(a.repo), a.out
    if not os.path.isdir(root):
        sys.exit(f"Not a directory: {root}")
    stack = json.loads(run([sys.executable, os.path.join(HERE, "detect_stack.py"), root, "--json"]) or "{}")
    fams = stack.get("stack_families") or []
    lines = ["# Guardrails initial audit", f"Repo: `{root}`", ""]
    lines += ["## 1. Stack", f"- Languages: {stack.get('languages')}", f"- Families: {fams} | Monorepo: {stack.get('monorepo')}",
              f"- Frameworks: {stack.get('frameworks')}", f"- Read next: {stack.get('suggested_reference_files')}", ""]
    lines += ["## 2. Guardrail coverage by layer"]
    for k, v in (stack.get("layers") or {}).items():
        lines.append(f"- **{k}**: " + "; ".join(f"{a}={b}" for a, b in v.items()))
    lines += ["", "## 3. Gaps"] + [f"- {g}" for g in stack.get("gaps", [])] + [""]
    lines += ["## 4. Agent instruction files (encodable vs judgment)", run([sys.executable, os.path.join(HERE, "audit_agent_files.py"), root]).strip(), ""]
    lines += ["## 5. Hotspot scan (candidate rules, current counts)", "| Candidate | Count | Worst files |", "|---|---|---|"]
    rules = []
    for fam in list(fams) + ["*"]:
        if fam not in CANDIDATES:
            continue
        exts, cands = CANDIDATES[fam]
        exts = exts or GENERIC_EXT
        globs = [f"**/*{e}" for e in exts]
        for name, rx, msg in cands:
            n, top = count(root, exts, rx)
            lines.append(f"| `{name}` ({fam}) | {n} | {', '.join(f'{p} ({c})' for p, c in top) or '-'} |")
            if n:
                rules.append({"name": name, "pattern": rx, "globs": globs, "exclude": [], "message": msg})
    lines += ["", "Counts are starting points: review each pattern, narrow globs/excludes (tests, generated code), "
              "and prefer real linter rules where the stack supports them.", "",
              "## 6. Suggested next steps", "1. Read the stack reference named above.",
              "2. Pick the 2-3 candidates with the highest count x review cost; replace each with a real lint/boundary rule where possible, otherwise ratchet it.",
              "3. Add/adjust hooks and CI so checks block (see the skill's `assets/templates/` and the pre-commit, CI and hook setup in SKILL.md step 6).",
              "4. Move encodable lines out of AGENTS.md/CLAUDE.md once their checks exist.", ""]
    report = "\n".join(lines)
    if out_path:
        with open(os.path.join(root, out_path) if not os.path.isabs(out_path) else out_path, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Wrote {out_path}")
    else:
        print(report)
    if a.write_config:
        cfg_path = os.path.join(root, ".guardrails.json")
        if os.path.exists(cfg_path):
            print(".guardrails.json already exists; not overwritten.")
        else:
            with open(cfg_path, "w", encoding="utf-8") as f:
                json.dump({"baseline_file": ".guardrails-baseline.json", "rules": rules}, f, indent=2)
            print(f"Wrote .guardrails.json with {len(rules)} starter rules. Review, then run violation_ratchet.py --config .guardrails.json --update")

if __name__ == "__main__":
    main()
