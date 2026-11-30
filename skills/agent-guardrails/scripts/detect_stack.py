#!/usr/bin/env python3
"""Detect a repo's stack and guardrail coverage. Stack-agnostic, stdlib only.

Usage: python detect_stack.py [repo_path] [--json]
Prints a markdown report (default) or JSON. Read-only; never modifies the repo.
"""
import json, os, re, sys
from collections import Counter

SKIP = {".git", "node_modules", "venv", ".venv", "dist", "build", "target", "vendor",
        "__pycache__", ".next", ".tox", "coverage", ".idea", ".gradle", "Pods", ".terraform"}
MAX_FILES = 30000
MAX_DEPTH = 6

LANG_EXT = {".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript",
            ".mjs": "JavaScript", ".py": "Python", ".go": "Go", ".rs": "Rust", ".java": "Java",
            ".kt": "Kotlin", ".kts": "Kotlin", ".cs": "C#", ".rb": "Ruby", ".php": "PHP",
            ".swift": "Swift", ".ex": "Elixir", ".exs": "Elixir", ".scala": "Scala",
            ".cpp": "C++", ".cc": "C++", ".c": "C", ".dart": "Dart", ".vue": "Vue", ".svelte": "Svelte"}

MANIFESTS = {"package.json": "node", "pyproject.toml": "python", "requirements.txt": "python",
             "setup.py": "python", "Pipfile": "python", "go.mod": "go", "Cargo.toml": "rust",
             "pom.xml": "jvm", "build.gradle": "jvm", "build.gradle.kts": "jvm", "Gemfile": "ruby",
             "composer.json": "php", "mix.exs": "elixir", "Package.swift": "swift",
             "pubspec.yaml": "dart", "deno.json": "node", "bun.lockb": "node"}

# name -> (substring(s) to look for in dependency text, kind)
FRAMEWORKS = {
    "React": "react", "Next.js": "next", "Vue": "vue", "Svelte": "svelte", "Angular": "@angular/core",
    "Electron": "electron", "Express": "express", "NestJS": "@nestjs", "Fastify": "fastify",
    "React Native": "react-native", "Django": "django", "Flask": "flask", "FastAPI": "fastapi",
    "Pydantic": "pydantic", "SQLAlchemy": "sqlalchemy", "Spring": "springframework",
    "Rails": "rails", "Laravel": "laravel", "Gin": "gin-gonic", "Echo": "labstack/echo",
    "Actix": "actix", "Axum": "axum", "Tokio": "tokio", "Phoenix": "phoenix", "Flutter": "flutter",
}

# tool -> (layer, config-file regex)
TOOLS = {
    "eslint": ("static", r"^(\.eslintrc.*|eslint\.config\..*)$"),
    "biome": ("static", r"^biome\.jsonc?$"),
    "prettier": ("format", r"^(\.prettierrc.*|prettier\.config\..*)$"),
    "dependency-cruiser": ("boundaries", r"^\.dependency-cruiser\..*$"),
    "nx": ("boundaries", r"^nx\.json$"),
    "turborepo": ("monorepo", r"^turbo\.json$"),
    "ruff": ("static", r"^(ruff|\.ruff)\.toml$"),
    "flake8": ("static", r"^(\.flake8|tox\.ini|setup\.cfg)$"),
    "pylint": ("static", r"^(\.pylintrc|pylintrc)$"),
    "mypy": ("types", r"^(mypy\.ini|\.mypy\.ini)$"),
    "pyright": ("types", r"^pyrightconfig\.json$"),
    "import-linter": ("boundaries", r"^\.importlinter$"),
    "golangci-lint": ("static", r"^\.golangci\.(yml|yaml|toml|json)$"),
    "clippy": ("static", r"^(clippy\.toml|\.clippy\.toml)$"),
    "cargo-deny": ("static", r"^deny\.toml$"),
    "rubocop": ("static", r"^\.rubocop\.yml$"),
    "phpstan": ("types", r"^phpstan\.neon(\.dist)?$"),
    "psalm": ("types", r"^psalm\.xml$"),
    "checkstyle": ("static", r"^checkstyle.*\.xml$"),
    "detekt": ("static", r"^detekt.*\.ya?ml$"),
    "ktlint/editorconfig": ("format", r"^\.editorconfig$"),
    "swiftlint": ("static", r"^\.swiftlint\.ya?ml$"),
    "credo": ("static", r"^\.credo\.exs$"),
    "pre-commit": ("hooks", r"^\.pre-commit-config\.ya?ml$"),
    "husky": ("hooks", r"^\.husky$"),
    "lefthook": ("hooks", r"^lefthook\.ya?ml$"),
    "jest": ("tests", r"^jest\.config\..*$"),
    "vitest": ("tests", r"^vitest\.config\..*$"),
    "playwright": ("e2e", r"^playwright\.config\..*$"),
    "cypress": ("e2e", r"^cypress\.config\..*$"),
    "pytest": ("tests", r"^(pytest\.ini|conftest\.py)$"),
    "tsconfig": ("types", r"^tsconfig.*\.json$"),
    "GitHub Actions": ("ci", r"^.*\.ya?ml$"),  # refined below via path
    "GitLab CI": ("ci", r"^\.gitlab-ci\.ya?ml$"),
    "CircleCI": ("ci", r"^config\.yml$"),
    "Jenkins": ("ci", r"^Jenkinsfile$"),
}

AGENT_FILES = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules", ".github/copilot-instructions.md",
               "FEATURE_MAP.md", ".claude", ".cursor/rules", ".windsurfrules"]

DEP_HINTS = {  # substring in manifest text -> (tool, layer)
    "fast-check": ("fast-check", "property"), "hypothesis": ("hypothesis", "property"),
    "proptest": ("proptest", "property"), "bombadil": ("bombadil", "property"),
    "@playwright/test": ("playwright", "e2e"), "playwright": ("playwright", "e2e"),
    "cypress": ("cypress", "e2e"), "eslint": ("eslint", "static"), "ruff": ("ruff", "static"),
    "mypy": ("mypy", "types"), "pyright": ("pyright", "types"), "import-linter": ("import-linter", "boundaries"),
    "eslint-plugin-boundaries": ("eslint-plugin-boundaries", "boundaries"),
    "dependency-cruiser": ("dependency-cruiser", "boundaries"), "vitest": ("vitest", "tests"),
    "jest": ("jest", "tests"), "pytest": ("pytest", "tests"), "typescript": ("typescript", "types"),
}

def read(path, limit=200_000):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read(limit)
    except OSError:
        return ""

def scan(root):
    langs, manifests, files_seen = Counter(), [], 0
    tools, agent, dep_text, flags = {}, [], "", {"tsconfig_strict": None, "tla": False, "lean": False,
                                                "test_files": 0, "go_tests": 0,
                                                "pkg_names": set(), "other_text": ""}
    for dirpath, dirnames, filenames in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        depth = 0 if rel == "." else rel.count(os.sep) + 1
        dirnames[:] = [d for d in dirnames if d not in SKIP and depth < MAX_DEPTH]
        for d in list(dirnames):  # directory-style tools
            if d == ".husky":
                tools.setdefault("husky", ("hooks", os.path.join(rel, d)))
        for fn in filenames:
            files_seen += 1
            if files_seen > MAX_FILES:
                return langs, manifests, tools, agent, dep_text, flags, True
            ext = os.path.splitext(fn)[1].lower()
            full = os.path.join(dirpath, fn)
            relp = os.path.relpath(full, root)
            if ext in LANG_EXT:
                langs[LANG_EXT[ext]] += 1
            if fn in MANIFESTS:
                manifests.append((relp, MANIFESTS[fn]))
                raw = read(full)
                dep_text += "\n" + raw
                if fn == "package.json":
                    try:
                        j = json.loads(raw)
                        for sect in ("dependencies", "devDependencies", "peerDependencies"):
                            flags["pkg_names"].update((j.get(sect) or {}).keys())
                    except ValueError:
                        pass
                else:
                    flags["other_text"] += "\n" + raw.lower()
            if fn.startswith("tsconfig") and fn.endswith(".json") and flags["tsconfig_strict"] is None:
                flags["tsconfig_strict"] = bool(re.search(r'"strict"\s*:\s*true', read(full)))
            if ext == ".tla": flags["tla"] = True
            if ext == ".lean": flags["lean"] = True
            if re.search(r"(\.test\.|\.spec\.|_test\.py|^test_.*\.py)", fn): flags["test_files"] += 1
            if fn.endswith("_test.go"): flags["go_tests"] += 1
            for name, (layer, pat) in TOOLS.items():
                if name == "GitHub Actions":
                    if ".github" in relp.split(os.sep) and "workflows" in relp.split(os.sep) and ext in (".yml", ".yaml"):
                        tools.setdefault(name, (layer, relp))
                elif re.match(pat, fn):
                    tools.setdefault(name, (layer, relp))
            if fn == "pyproject.toml":
                t = read(full)
                for sec, tool, layer in (("[tool.ruff", "ruff", "static"), ("[tool.mypy", "mypy", "types"),
                                         ("[tool.pyright", "pyright", "types"), ("[tool.pytest", "pytest", "tests"),
                                         ("[tool.importlinter", "import-linter", "boundaries"),
                                         ("[tool.pylint", "pylint", "static")):
                    if sec in t: tools.setdefault(tool, (layer, relp))
            if fn == "package.json" and "eslintConfig" in read(full):
                tools.setdefault("eslint", ("static", relp))
    for a in AGENT_FILES:
        if os.path.exists(os.path.join(root, a)):
            agent.append(a)
    return langs, manifests, tools, agent, dep_text, flags, False

def main():
    # Source lines and paths may be non-ASCII; never crash on a legacy console/pipe encoding (Windows).
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = os.path.abspath(args[0] if args else ".")
    if not os.path.isdir(root):
        sys.exit(f"Not a directory: {root}")
    langs, manifests, tools, agent, dep_text, flags, truncated = scan(root)
    low = dep_text.lower()
    names = {n.lower() for n in flags["pkg_names"]}
    def fw(k):
        k = k.lower()
        if k in names or (k.startswith("@") and any(n.startswith(k) for n in names)):
            return True
        return bool(re.search(r"(?<![\w@/.-])" + re.escape(k) + r"(?![\w-])", flags["other_text"]))
    frameworks = sorted(n for n, k in FRAMEWORKS.items() if fw(k))
    for key, (tool, layer) in DEP_HINTS.items():
        if key in low:
            tools.setdefault(tool, (layer, "declared in manifest"))
    has = lambda *layers: sorted(n for n, (l, _) in tools.items() if l in layers)
    typed_langs = {"TypeScript", "Go", "Rust", "Java", "Kotlin", "C#", "Swift", "Scala", "Dart", "C++"}
    primary = [l for l, _ in langs.most_common(3)]
    layers = {
        "L1 types/architecture": {
            "typed_language": any(l in typed_langs for l in primary),
            "type_tools": has("types"), "tsconfig_strict": flags["tsconfig_strict"]},
        "L2 static analysis": {"linters": has("static"), "boundary_tools": has("boundaries"), "formatters": has("format")},
        "L3 verification": {"test_runners": has("tests"), "e2e": has("e2e"), "property_based": has("property"),
                            "formal": [x for x, v in (("TLA+", flags["tla"]), ("Lean", flags["lean"])) if v],
                            "test_file_count": flags["test_files"] + flags["go_tests"]},
        "enforcement": {"hooks": has("hooks"), "ci": has("ci")},
        "L4 prose": {"agent_files": agent},
    }
    gaps = []
    if not layers["L2 static analysis"]["linters"]: gaps.append("No linter detected: add one for the primary language before writing custom rules.")
    if not layers["L2 static analysis"]["boundary_tools"]: gaps.append("No import-boundary tool: add one and encode layers in directory names.")
    if flags["tsconfig_strict"] is False: gaps.append("tsconfig is not strict.")
    if "TypeScript" in primary and flags["tsconfig_strict"] is None: gaps.append("TypeScript present but no tsconfig found.")
    if not layers["enforcement"]["hooks"]: gaps.append("No pre-commit hooks: checks cannot block agent commits locally.")
    if not layers["enforcement"]["ci"]: gaps.append("No CI detected: checks cannot block merges.")
    if not (layers["L3 verification"]["test_runners"] or flags["go_tests"] or flags["test_files"]): gaps.append("No tests detected.")
    if not layers["L3 verification"]["e2e"]: gaps.append("No e2e/runtime harness: agents cannot verify behavior by running the app.")
    if not layers["L3 verification"]["property_based"]: gaps.append("No property-based testing.")
    if "FEATURE_MAP.md" not in agent: gaps.append("No FEATURE_MAP.md (shared feature vocabulary).")
    stacks = sorted({m[1] for m in manifests})
    ref = {"node": "javascript-typescript.md", "python": "python.md", "go": "go.md", "rust": "rust.md",
           "jvm": "jvm.md", "ruby": "ruby.md", "php": "php.md"}
    refs = [ref.get(s, "other.md") for s in stacks] or ["other.md"]
    out = {"root": root, "languages": dict(langs.most_common(8)), "manifests": [m[0] for m in manifests][:30],
           "stack_families": stacks, "frameworks": frameworks, "layers": layers, "gaps": gaps,
           "suggested_reference_files": sorted(set(refs)), "monorepo": len({os.path.dirname(m[0]) for m in manifests}) > 1,
           "scan_truncated": truncated}
    if "--json" in sys.argv:
        print(json.dumps(out, indent=2)); return
    print(f"# Stack report: {root}\n")
    print("Languages:", ", ".join(f"{k} ({v})" for k, v in out["languages"].items()) or "none detected")
    print("Stack families:", ", ".join(stacks) or "unknown", "| Monorepo:", out["monorepo"])
    print("Frameworks:", ", ".join(frameworks) or "none detected")
    print("Manifests:", ", ".join(out["manifests"][:10]) or "none")
    print("\n## Guardrail coverage")
    for k, v in layers.items():
        print(f"- **{k}**: " + "; ".join(f"{a}={b}" for a, b in v.items()))
    print("\n## Gaps")
    for g in gaps or ["none obvious"]: print(f"- {g}")
    print("\nRead next: " + ", ".join(f"references/stacks/{r}" for r in out["suggested_reference_files"]))
    if truncated: print("\n(Scan truncated at file limit.)")

if __name__ == "__main__":
    main()
