"""Shared helpers: build throwaway fixture repos and run the scripts as a user would (subprocess)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "skills", "agent-guardrails", "scripts")


def run_script(name, *args, cwd=None):
    """Run a script and return (exit_code, stdout + stderr)."""
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, name), *args],
                       cwd=cwd, capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout + p.stderr


def write_tree(root, files):
    """files: {relative/path: text}. Creates parent dirs."""
    for rel, text in files.items():
        path = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class FixtureCase(unittest.TestCase):
    """Each test gets a fresh temp dir in self.root."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def tree(self, files):
        write_tree(self.root, files)

    def path(self, rel):
        return os.path.join(self.root, *rel.split("/"))


TS_PY_REPO = {
    "package.json": json.dumps({"name": "web", "dependencies": {"react": "^19.0.0"},
                                "devDependencies": {"eslint": "^9.0.0", "vitest": "^3.0.0"}}),
    "tsconfig.json": json.dumps({"compilerOptions": {"strict": True}}),
    "src/App.tsx": "import { useEffect } from 'react';\n"
                   "export function App(props: any) {\n"
                   "  useEffect(() => { setTimeout(() => {}, 10); }, []);\n"
                   "  // TODO: remove hack\n"
                   "  return null;\n}\n",
    "src/util.ts": "export const x = 1 as any; // @ts-ignore\n",
    "api/pyproject.toml": "[project]\nname = 'api'\ndependencies = ['fastapi']\n",
    "api/app/main.py": "import time\n\ndef handler():\n    try:\n        time.sleep(1)\n    except Exception:\n        pass\n",
    "AGENTS.md": "# Rules\n"
                 "- Never import server code from `src/client/`.\n"
                 "- Prefer a friendly tone when explaining trade-offs to the user.\n",
}
