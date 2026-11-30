#!/usr/bin/env python3
"""Static checks on the skills, their evals and the plugin packaging. Stdlib only.

Exits non-zero with one line per problem. Covers:
- SKILL.md frontmatter: one-line `key: value` fields; only keys Claude.ai accepts, plus Claude
  Code-only keys that tools/build_skill_zip.py strips from uploads; name matches folder,
  kebab-case <= 64 chars; description <= 1024 chars with no angle brackets; under 500 lines.
- Every path SKILL.md names (`references/...`, `scripts/...`, `assets/...`, `<skill_dir>/...`,
  `<toolkit>/...`) exists.
- Every stack family detect_stack.py can emit has a reference file, and every file is reachable.
- Eval case folders follow skill-creator's layout (prompt.md, case.yaml, graders/, files/ with
  place-files.sh), and trigger-queries.json has >= 8 should-trigger and >= 8 should-not-trigger
  queries, none duplicated, and no query a should-trigger for two skills.
- Attribution to Lauren Tan in README.md, NOTICE.md and every SKILL.md.
- VERSION is semver, CHANGELOG.md has its section, and the plugin manifests agree with VERSION.
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.path.join(REPO, "skills")


def _load_builder():
    """The zip builder owns the upload rules; load it by path so there is one source of truth."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_skill_zip", os.path.join(REPO, "tools", "build_skill_zip.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_builder = _load_builder()
BUNDLE, PORTABLE_KEYS = _builder.BUNDLE, _builder.PORTABLE_KEYS

CLAUDE_CODE_ONLY_KEYS = {"disable-model-invocation", "user-invocable", "argument-hint", "when_to_use"}
TOOLKIT = "agent-guardrails"  # what `<toolkit>` resolves to in guardrails-audit
PROMPT_SETTINGS = {"tags", "max_turns", "timeout_seconds", "allowed_tools"}
RESERVED_CASE_NAMES = {"results", "mocks", "node_modules", "files", "true", "false", "null"}
RESERVED_MARKETPLACES = {"claude-code-marketplace", "claude-code-plugins", "claude-plugins-official",
                         "anthropic-marketplace", "anthropic-plugins", "agent-skills", "anthropic-agent-skills"}
errors = []


def err(msg):
    errors.append(msg)


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def skills():
    return sorted(d for d in os.listdir(SKILLS_DIR) if os.path.isfile(os.path.join(SKILLS_DIR, d, "SKILL.md")))


def frontmatter(text, where):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        err(f"{where}: missing YAML frontmatter"); return {}
    fields = {}
    for line in m.group(1).splitlines():
        km = re.match(r"^([\w-]+):\s*(.*)$", line)
        if not km:
            err(f"{where}: frontmatter line {line!r} is not a one-line `key: value` (the zip builder relies on it)")
            continue
        fields[km.group(1)] = km.group(2)
    return fields


def check_skill(skill):
    where = f"skills/{skill}/SKILL.md"
    base = os.path.join(SKILLS_DIR, skill)
    text = read(base, "SKILL.md")
    f = frontmatter(text, where)
    for k in sorted(set(f) - PORTABLE_KEYS - CLAUDE_CODE_ONLY_KEYS):
        err(f"{where}: unknown frontmatter key {k!r}")
    name, desc = f.get("name", ""), f.get("description", "")
    if name != skill:
        err(f"{where}: name {name!r} does not match folder {skill!r}")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        err(f"{where}: name {name!r} must be kebab-case, <= 64 chars")
    if not desc:
        err(f"{where}: description is empty")
    if len(desc) > 1024:
        err(f"{where}: description is {len(desc)} chars (max 1024)")
    if "<" in desc or ">" in desc:
        err(f"{where}: description must not contain angle brackets")
    if text.count("\n") >= 500:
        err(f"{where}: {text.count(chr(10))} lines; keep SKILL.md under 500")
    if "Lauren Tan" not in text or "github.com/poteto" not in text:
        err(f"{where}: attribution to Lauren Tan (github.com/poteto) is missing")

    bundled = {folder for _, folder in BUNDLE.get(skill, [])}
    mentions = set()
    for rel in re.findall(r"`((?:references|scripts|assets|evals)/[\w./-]*)`", text):
        mentions.add((base, rel))
    for rel in re.findall(r"<skill_dir>/([\w./-]+)", text):
        mentions.add((base, rel))
    for rel in re.findall(r"<toolkit>/([\w./-]+)", text):
        mentions.add((os.path.join(SKILLS_DIR, TOOLKIT), rel))
    for root, rel in sorted(mentions):
        rel = rel.rstrip(".")
        if any(rel == b or rel.startswith(b + "/") for b in bundled) and root == base:
            root = os.path.join(SKILLS_DIR, TOOLKIT)
        if not os.path.exists(os.path.join(root, rel)):
            err(f"{where} mentions {rel}, which does not exist under {os.path.relpath(root, REPO)}")
    check_evals(skill, base)


def check_evals(skill, base):
    ev = os.path.join(base, "evals")
    if not os.path.isdir(ev):
        err(f"skills/{skill}: no evals/ folder"); return
    cases = [d for d in sorted(os.listdir(ev)) if os.path.isdir(os.path.join(ev, d))]
    if not cases:
        err(f"skills/{skill}/evals: no case folders")
    for c in cases:
        check_case(skill, os.path.join(ev, c), c)
    if os.path.exists(os.path.join(ev, "evals.json")):
        err(f"skills/{skill}/evals/evals.json: legacy format; write case folders instead")


def check_case(skill, d, name):
    where = f"skills/{skill}/evals/{name}"
    if not re.fullmatch(r"[a-z][a-z0-9-]*", name) or name in RESERVED_CASE_NAMES:
        err(f"{where}: invalid case name")
    try:
        prompt = read(d, "prompt.md")
        case = read(d, "case.yaml")
    except OSError as e:
        err(f"{where}: {e.strerror}: {os.path.basename(e.filename)}"); return
    pm = re.match(r"^---\n(.*?)\n---\n(.*)$", prompt, re.S)
    if not pm:
        err(f"{where}/prompt.md: missing settings block")
    else:
        keys = {ln.split(":", 1)[0].strip() for ln in pm.group(1).splitlines() if ln.strip()}
        for k in sorted(keys - PROMPT_SETTINGS):
            err(f"{where}/prompt.md: unknown settings key {k!r} (the CLI fails to load the case)")
        if not pm.group(2).strip():
            err(f"{where}/prompt.md: empty prompt")
    if not re.search(r'^schema_version: "1\.1"$', case, re.M):
        err(f'{where}/case.yaml: schema_version must be "1.1", quoted')
    if not re.search(rf"^name: {re.escape(name)}$", case, re.M):
        err(f"{where}/case.yaml: name must equal the folder name")
    if not re.search(r"^expected_outcome: \|\n  \S", case, re.M):
        err(f"{where}/case.yaml: expected_outcome block missing")
    gdir = os.path.join(d, "graders")
    graders = sorted(os.listdir(gdir)) if os.path.isdir(gdir) else []
    if not graders:
        err(f"{where}: no graders (the case fails to load)")
    for g in graders:
        gt = read(gdir, g)
        if not re.fullmatch(r"\d\d-[a-z0-9-]+\.md", g):
            err(f"{where}/graders/{g}: name must be NN-few-words.md")
        if not gt.startswith("---\ntype: llm\nfocus: trace\nweight: 1\n---\n\n") or not gt.split("---\n", 2)[2].strip():
            err(f"{where}/graders/{g}: missing the standard block or the statement")
    fdir = os.path.join(d, "files")
    if os.path.isdir(fdir):
        present = sorted(os.path.relpath(os.path.join(r, f), fdir).replace(os.sep, "/")
                         for r, _, fs in os.walk(fdir) for f in fs)
        if not os.path.isfile(os.path.join(d, "place-files.sh")):
            err(f"{where}: files/ without place-files.sh")
        if "scaffold_script: place-files.sh" not in case:
            err(f"{where}/case.yaml: files/ needs context.scaffold_script: place-files.sh")
        last = prompt.rstrip().splitlines()[-1]
        listed = sorted(x.strip() for x in last[len("Input files:"):].split(",")) if last.startswith("Input files:") else None
        if listed != present:
            err(f"{where}/prompt.md: last line must be 'Input files: ' listing exactly the files in files/")


def check_trigger_queries():
    positives = {}
    for skill in skills():
        where = f"skills/{skill}/evals/trigger-queries.json"
        try:
            rows = json.loads(read(SKILLS_DIR, skill, "evals", "trigger-queries.json"))
        except OSError:
            err(f"{where}: missing"); continue
        except ValueError as e:
            err(f"{where}: invalid JSON ({e})"); continue
        if not isinstance(rows, list) or not all(isinstance(r, dict) and isinstance(r.get("query"), str)
                                                 and isinstance(r.get("should_trigger"), bool) for r in rows):
            err(f"{where}: must be a list of {{query: str, should_trigger: bool}}"); continue
        qs = [r["query"] for r in rows]
        if len(set(qs)) != len(qs):
            err(f"{where}: duplicate queries")
        pos = [r["query"] for r in rows if r["should_trigger"]]
        neg = len(rows) - len(pos)
        if len(pos) < 8 or neg < 8:
            err(f"{where}: needs >= 8 should-trigger and >= 8 should-not-trigger (has {len(pos)} and {neg})")
        for q in pos:
            if q in positives:
                err(f"{where}: {q[:50]!r}... should trigger both {positives[q]} and {skill}")
            positives[q] = skill


def check_stack_refs():
    src = read(SKILLS_DIR, "agent-guardrails", "scripts", "detect_stack.py")
    m = re.search(r"ref = \{(.*?)\}", src, re.S)
    if not m:
        err("detect_stack.py: could not find the family -> reference map"); return
    mapped = set(re.findall(r'"([\w-]+\.md)"', m.group(1))) | {"other.md"}
    present = set(os.listdir(os.path.join(SKILLS_DIR, "agent-guardrails", "references", "stacks")))
    for f in sorted(mapped - present):
        err(f"detect_stack.py points to references/stacks/{f}, which does not exist")
    for f in sorted(present - mapped):
        err(f"references/stacks/{f} is never suggested by detect_stack.py")


def check_repo():
    for parts in (("README.md",), ("NOTICE.md",)):
        t = read(REPO, *parts)
        if "Lauren Tan" not in t or "github.com/poteto" not in t:
            err(f"{'/'.join(parts)}: attribution to Lauren Tan (github.com/poteto) is missing")
    v = read(REPO, "VERSION").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", v):
        err(f"VERSION {v!r} is not semver"); return
    if not re.search(rf"^## \[{re.escape(v)}\]", read(REPO, "CHANGELOG.md"), re.M):
        err(f"CHANGELOG.md has no '## [{v}]' section")
    try:
        plugin = json.loads(read(REPO, ".claude-plugin", "plugin.json"))
        market = json.loads(read(REPO, ".claude-plugin", "marketplace.json"))
    except (OSError, ValueError) as e:
        err(f".claude-plugin: {e}"); return
    if plugin.get("version") != v:
        err(f".claude-plugin/plugin.json version {plugin.get('version')!r} != VERSION {v!r}")
    if market.get("name") in RESERVED_MARKETPLACES:
        err(f"marketplace name {market.get('name')!r} is reserved")
    entries = [p for p in market.get("plugins", []) if p.get("source") == "."]
    if len(entries) != 1:
        err("marketplace.json needs exactly one plugin entry with source '.'"); return
    if entries[0].get("name") != plugin.get("name"):
        err("marketplace entry name must equal plugin.json name (install id vs skill prefix)")
    if "version" in entries[0]:
        err("marketplace entry sets version; plugin.json wins and validate warns. Keep it in plugin.json only")


def main():
    for skill in skills():
        check_skill(skill)
    check_trigger_queries()
    check_stack_refs()
    check_repo()
    for e in errors:
        print(f"error: {e}")
    print(f"skill package OK ({', '.join(skills())})" if not errors else f"{len(errors)} problem(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
