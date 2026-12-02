#!/usr/bin/env python3
"""PreInvocation hook that monitors conversation context size in transcript.jsonl.

Injects a one-time systemMessage when context exceeds configurable thresholds
so the agent finishes cleanly and hands off or compacts instead of bloating tokens.
"""
import json
import os
import sys

DEFAULT_WARN_TOKENS = 100_000
DEFAULT_HIGH_TOKENS = 160_000
CONFIG_PATH = os.path.expanduser("~/.gemini/config/context-guard.json")


def load_thresholds():
    warn = DEFAULT_WARN_TOKENS
    high = DEFAULT_HIGH_TOKENS
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            warn = int(cfg.get("warnTokens", warn))
            high = int(cfg.get("highTokens", high))
    except Exception:
        pass
    warn = int(os.environ.get("CONTEXT_GUARD_WARN_TOKENS", warn))
    high = int(os.environ.get("CONTEXT_GUARD_HIGH_TOKENS", high))
    return warn, high


def get_latest_context_tokens(transcript_path):
    if not transcript_path or not os.path.exists(transcript_path):
        return 0
    latest_ctx = 0
    try:
        with open(transcript_path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if "input_tokens" in d or "cache_read_tokens" in d:
                    inp = d.get("input_tokens") or 0
                    cache = d.get("cache_read_tokens") or 0
                    latest_ctx = inp + cache
    except Exception:
        return 0
    return latest_ctx


def get_state_path(payload):
    art_dir = payload.get("artifactDirectoryPath") or ""
    cid = payload.get("conversationId") or "unknown"
    if art_dir and os.path.isdir(art_dir):
        return os.path.join(art_dir, ".context_guard_state.json")
    return os.path.join("/tmp", f"context-guard-{cid}.json")


def load_state(path):
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {"notified_level": 0}


def save_state(path, state):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(state, f)
    except Exception:
        pass


def main():
    raw = sys.stdin.read()
    if not raw.strip():
        print("{}")
        return

    try:
        payload = json.loads(raw)
    except Exception:
        print("{}")
        return

    last_input = (payload.get("lastUserInput") or "").strip().lower()
    if last_input.startswith("/compact") or last_input.startswith("/handoff"):
        print("{}")
        return

    ctx = get_latest_context_tokens(payload.get("transcriptPath", ""))
    warn_tokens, high_tokens = load_thresholds()

    level = 0
    if ctx >= high_tokens:
        level = 2
    elif ctx >= warn_tokens:
        level = 1

    state_path = get_state_path(payload)

    if level == 0:
        if os.path.exists(state_path):
            state = load_state(state_path)
            if state.get("notified_level", 0) != 0:
                save_state(state_path, {"notified_level": 0, "last_ctx_tokens": ctx})
        print("{}")
        return

    state = load_state(state_path)
    prev_level = int(state.get("notified_level", 0))

    if level <= prev_level:
        print("{}")
        return

    state["notified_level"] = level
    state["last_ctx_tokens"] = ctx
    save_state(state_path, state)

    if level == 2:
        msg = (
            f"[Context Guard] Context size is now {ctx:,} tokens (high threshold: {high_tokens:,}). "
            "Wrap up the current step immediately, avoid any new broad searches or multi-file loops, "
            "and recommend that the user run `/handoff` (to export a summary and continue in a fresh chat) "
            "or `/compact`."
        )
    else:
        msg = (
            f"[Context Guard] Context size has reached {ctx:,} tokens (target limit: {warn_tokens:,}). "
            "Keep remaining tool calls focused and minimal. At the end of this task, suggest `/compact` "
            "or `/handoff` to continue in a fresh conversation with low token overhead."
        )

    out = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": msg,
                    "metadata": {"source": "context-guard", "level": level},
                }
            }
        ]
    }
    print(json.dumps(out))


if __name__ == "__main__":
    main()
