"""The scripts promise "stdlib only, no installs". Enforce it with a check instead of a sentence."""
import ast
import os
import sys
import unittest

from helpers import SCRIPTS


class StdlibOnlyTest(unittest.TestCase):
    def test_scripts_import_only_stdlib(self):
        allowed = set(sys.stdlib_module_names)
        local = {f[:-3] for f in os.listdir(SCRIPTS) if f.endswith(".py")}
        for fn in sorted(os.listdir(SCRIPTS)):
            if not fn.endswith(".py"):
                continue
            with open(os.path.join(SCRIPTS, fn), encoding="utf-8") as f:
                tree = ast.parse(f.read(), fn)
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    names = [node.module]
                for n in names:
                    top = n.split(".")[0]
                    with self.subTest(script=fn, module=n):
                        self.assertIn(top, allowed | local,
                                      f"{fn} imports {n!r}, which is not in the standard library. "
                                      "Scripts must run with no install step; use the stdlib or move this to an optional tool.")


if __name__ == "__main__":
    unittest.main()
