#!/usr/bin/env python3
"""Claude Code hook: run the violation ratchet inside the agent's loop, not just in CI.

Wire it as a Stop hook (default; see assets/templates/claude-hooks.json in this skill) so the agent cannot finish a turn
that added violations, or as a PostToolUse hook on Edit|Write for feedback after every edit.

Reads the hook's JSON event on stdin. Repo root: $CLAUDE_PROJECT_DIR, else the event's `cwd`, else
the current directory. Exit codes follow Claude Code's hook contract:
  0  nothing to report: no .guardrails.json, counts at or below baseline, or a Stop hook that is
     already continuing from an earlier block (`stop_hook_active`), so it can never loop
  2  a rule's count rose above its baseline; stderr tells the agent what to fix
  1  the ratchet could not run (timeout, crash); Claude Code shows a notice and carries on

Rules with no baseline yet do not block here; CI reports them. Stdlib only.

Usage: python ratchet_hook.py [--config .guardrails.json] [--timeout 60]
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def read_event():
    try:
        data = sys.stdin.read() if not sys.stdin.isatty() else ""
        event = json.loads(data) if data.strip() else {}
        return event if isinstance(event, dict) else {}
    except (OSError, ValueError):
        return {}


def main():
    if hasattr(sys.stderr, "reconfigure"): sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=".guardrails.json")
    ap.add_argument("--timeout", type=float, default=60)
    a = ap.parse_args()
    event = read_event()

    if event.get("hook_event_name") in ("Stop", "SubagentStop") and event.get("stop_hook_active"):
        sys.exit(0)  # already continuing because of a block: never block twice in a row

    root = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()
    config = a.config if os.path.isabs(a.config) else os.path.join(root, a.config)
    if not os.path.isfile(config):
        sys.exit(0)  # repo has not adopted the ratchet

    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    try:
        p = subprocess.run([sys.executable, os.path.join(HERE, "violation_ratchet.py"), "--config", config],
                           cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=a.timeout, env=env)
    except subprocess.TimeoutExpired:
        print(f"guardrails ratchet timed out after {a.timeout:g}s; narrow the rule globs or raise --timeout.", file=sys.stderr)
        sys.exit(1)
    except OSError as e:
        print(f"guardrails ratchet could not run: {e}", file=sys.stderr)
        sys.exit(1)

    if p.returncode == 0:
        sys.exit(0)
    lines = p.stdout.splitlines()
    report, keep = [], False
    for line in lines:
        if " FAIL: " in line:
            report.append(line); keep = True
        elif keep and line.startswith("    "):
            report.append(line)
        else:
            keep = False
    if not report:
        if p.returncode == 1 and any("no baseline" in line for line in lines):
            sys.exit(0)  # only "no baseline" notices: CI's job, not a reason to block the agent
        print("guardrails ratchet failed to run:\n" + (p.stderr or p.stdout).strip(), file=sys.stderr)
        sys.exit(1)
    print("Guardrails: this change added violations above the baseline.\n" + "\n".join(report) +
          "\nFix the root cause in the files listed (the message says what to use instead). "
          "Do not edit .guardrails-baseline.json, add a suppression comment, or widen an exclude to get past this.",
          file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
