#!/usr/bin/env python3
"""Language-agnostic ratchet: count regex matches, fail if a count rises above its baseline.

Single rule:
  python violation_ratchet.py --name use-effect --pattern "\\buseEffect\\(" --glob "src/**/*.tsx" [--update]
Config file (many rules, used by CI):
  python violation_ratchet.py --config .guardrails.json [--update]
  python violation_ratchet.py --config .guardrails.json --not-raised-vs /tmp/base-baseline.json
  python violation_ratchet.py --config .guardrails.json --next [--rule NAME]

.guardrails.json:
  {"baseline_file": ".guardrails-baseline.json",
   "rules": [{"name": "...", "pattern": "regex", "globs": ["src/**/*.ts"], "exclude": ["src/platform/"],
              "message": "what is wrong, why, what to do instead"}]}

Counts may only go down. --update lowers (or sets new) baselines and refuses to raise any.
--not-raised-vs compares baselines to another baseline file (e.g. from the PR base branch) so a PR
cannot hand-edit a baseline upward.
--next is the burn-down: for each rule with violations, it prints the one file with the most hits
and its lines, so an agent (or a daily scheduled run) can fix exactly one file per PR and then run
--update to lower the baseline. Read-only; always exits 0.
"""
import argparse, glob, json, os, re, sys

DEFAULT_EXCLUDE = ["node_modules/", ".git/", "vendor/", "dist/", "build/", "target/", ".venv/", "__pycache__/"]
DEFAULT_MSG = "Fix the root cause; do not suppress or add a justification comment."
MAX_LISTED = 50

def find_hits(rule):
    rx = re.compile(rule["pattern"])
    excl = DEFAULT_EXCLUDE + list(rule.get("exclude", []))
    hits, seen = [], set()
    for g in rule["globs"]:
        for p in sorted(glob.glob(g, recursive=True)):
            q = p.replace(os.sep, "/")
            if p in seen or not os.path.isfile(p) or any(x in q for x in excl):
                continue
            seen.add(p)
            try:
                with open(p, encoding="utf-8", errors="ignore") as f:
                    for i, line in enumerate(f, 1):
                        if rx.search(line):
                            hits.append(f"{q}:{i}: {line.strip()[:100]}")
            except OSError:
                pass
    return hits

def worst_file(hits):
    """(path, [hit lines]) for the file with the most hits; ties go to the first path alphabetically."""
    by_file = {}
    for h in hits:
        # Hits look like "path:line: text"; the regex keeps a Windows drive colon (C:/...) in the path.
        by_file.setdefault(re.match(r"(.*?):\d+: ", h).group(1), []).append(h)
    path = min(by_file, key=lambda p: (-len(by_file[p]), p))
    return path, by_file[path]

def next_report(rules, base):
    out = []
    for r in rules:
        hits = find_hits(r)
        if not hits:
            out.append(f"[{r['name']}] nothing to burn down (0 violations)")
            continue
        path, lines = worst_file(hits)
        prev = base.get(r["name"])
        out.append(f"[{r['name']}] next: {path} ({len(lines)} of {len(hits)} violations"
                   + (f", baseline {prev})" if prev is not None else ", no baseline yet)"))
        out.append(f"    why: {r.get('message', DEFAULT_MSG)}")
        out += [f"    {h}" for h in lines]
    out.append("Fix that one file, run the tests, then run --update to lower the baseline. One file per PR keeps review cheap.")
    return "\n".join(out)

def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}

def main():
    # Source lines and paths may be non-ASCII; never crash on a legacy console/pipe encoding (Windows).
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    ap.add_argument("--name"); ap.add_argument("--pattern")
    ap.add_argument("--glob", action="append"); ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--message", default=DEFAULT_MSG)
    ap.add_argument("--baseline", default=None)
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--not-raised-vs", dest="vs")
    ap.add_argument("--next", action="store_true", help="print the worst file per rule to fix next (read-only)")
    ap.add_argument("--rule", action="append", default=[], help="with --next: only these rule names")
    a = ap.parse_args()
    if a.rule and not a.next:
        ap.error("--rule only works with --next")
    if sum(map(bool, (a.update, a.vs, a.next))) > 1:
        ap.error("choose one of --update, --not-raised-vs, --next")

    if a.config:
        cfg = load(a.config)
        rules = cfg.get("rules", [])
        baseline_path = a.baseline or cfg.get("baseline_file", ".guardrails-baseline.json")
        if not rules:
            sys.exit(f"No rules found in {a.config}")
    else:
        if not (a.name and a.pattern and a.glob):
            ap.error("provide --config, or --name, --pattern and --glob")
        rules = [{"name": a.name, "pattern": a.pattern, "globs": a.glob, "exclude": a.exclude, "message": a.message}]
        baseline_path = a.baseline or ".guardrails-baseline.json"

    base = load(baseline_path)

    if a.next:
        unknown = sorted(set(a.rule) - {r["name"] for r in rules})
        if unknown:
            ap.error(f"unknown rule(s): {', '.join(unknown)}")
        picked = [r for r in rules if not a.rule or r["name"] in a.rule]
        print(next_report(picked, base))
        sys.exit(0)

    if a.vs:
        other, bad = load(a.vs), 0
        for k, v in base.items():
            if k in other and v > other[k]:
                print(f"[{k}] baseline raised {other[k]} -> {v}: not allowed. Fix violations instead."); bad += 1
        print("baselines not raised" if not bad else f"{bad} baseline(s) raised")
        sys.exit(1 if bad else 0)

    failed = 0
    for r in rules:
        name, msg = r["name"], r.get("message", DEFAULT_MSG)
        hits = find_hits(r)
        cur, prev = len(hits), base.get(name)
        if a.update:
            if prev is None or cur <= prev:
                base[name] = cur
                print(f"[{name}] baseline set to {cur}")
            else:
                print(f"[{name}] refusing to raise baseline ({prev} -> {cur})"); failed += 1
            continue
        if prev is None:
            print(f"[{name}] no baseline; current count {cur}. Run with --update."); failed += 1
        elif cur > prev:
            print(f"[{name}] FAIL: {cur} violations, baseline {prev}. {msg}")
            # The baseline stores counts, not locations, so the new hits can't be singled out.
            # List every current hit; `git diff` shows which lines this change added.
            print(f"    {cur - prev} more than the baseline allows. Current hits (the new ones are in your diff):")
            for h in hits[:MAX_LISTED]:
                print("   ", h)
            if cur > MAX_LISTED:
                print(f"    ... and {cur - MAX_LISTED} more")
            failed += 1
        else:
            note = "  <- lower the baseline with --update" if cur < prev else ""
            print(f"[{name}] ok: {cur} (baseline {prev}){note}")
    if a.update:
        with open(baseline_path, "w", encoding="utf-8") as f:
            json.dump(base, f, indent=2, sort_keys=True)
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
