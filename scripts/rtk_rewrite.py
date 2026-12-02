#!/usr/bin/env python3
"""PreToolUse hook for Antigravity that rewrites run_command via `rtk rewrite`."""
import json
import shutil
import subprocess
import sys

RTK_BIN = shutil.which("rtk") or "/opt/homebrew/bin/rtk"


def allow():
    print(json.dumps({"decision": "allow"}))


def main():
    raw = sys.stdin.read()
    if not raw.strip():
        allow()
        return

    try:
        payload = json.loads(raw)
    except Exception:
        allow()
        return

    tool_call = payload.get("toolCall") or {}
    if tool_call.get("name") != "run_command":
        allow()
        return

    args = tool_call.get("args") or {}
    if args.get("IsDaemon"):
        allow()
        return

    cmd = (args.get("CommandLine") or "").strip()
    if not cmd or cmd.startswith("rtk "):
        allow()
        return

    try:
        res = subprocess.run(
            [RTK_BIN, "rewrite", cmd],
            text=True,
            capture_output=True,
            timeout=3,
        )
    except Exception:
        allow()
        return

    rewritten = (res.stdout or "").strip()
    if rewritten and rewritten != cmd and res.returncode in (0, 3):
        print(
            json.dumps(
                {
                    "decision": "allow",
                    "overwrite": {"CommandLine": rewritten},
                }
            )
        )
        return

    allow()


if __name__ == "__main__":
    main()
