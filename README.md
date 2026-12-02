# Context Guard

An Antigravity plugin that keeps conversations lean and reduces token burn across three mechanisms:

1. **Token Threshold Guard (`PreInvocation` hook — `scripts/check_context.py`)**
   - Reads the latest `input_tokens + cache_read_tokens` from the active conversation's `transcript.jsonl`.
   - Injects a one-time reminder at **100,000 tokens** (warn) and **160,000 tokens** (high) so the agent avoids broad exploratory loops and suggests `/handoff` or `/compact`.
   - Never spams repeated messages on every turn; resets automatically if `/compact` shrinks context below the threshold.

2. **RTK Command Rewriter (`PreToolUse` hook — `scripts/rtk_rewrite.py`)**
   - Intercepts `run_command` before execution and calls `rtk rewrite <CommandLine>`.
   - Rewrites supported commands (`git`, `rg`, `grep`, `ls`, `eslint`, `vitest`, `jest`, `pnpm`, `docker`, `kubectl`, etc.) to `rtk ...` via `overwrite` so noisy CLI output is filtered before entering context.
   - Gracefully falls back (`{"decision": "allow"}`) if `rtk` is not installed, for `IsDaemon: true` commands, or for unsupported commands.

3. **`/handoff` Skill (`skills/handoff/SKILL.md`)**
   - Exports a concise `handoff.md` summary of completed work, key decisions, and remaining tasks.
   - Calls `ConversationService/CreateConversation` to open a new conversation in the **same project** (`$ANTIGRAVITY_PROJECT_ID`) pre-seeded with a prompt pointing to `handoff.md`.

## Installation

```bash
agy plugin install https://github.com/fredle09/context-guard
```

### Optional: Install `rtk` for CLI Output Filtering

On macOS:

```bash
brew install rtk
```

Without `rtk`, the threshold hook and `/handoff` skill still work normally, and `rtk_rewrite.py` passes commands through unchanged.

## Customizing Thresholds

Create `~/.gemini/config/context-guard.json` (optional):

```json
{
  "warnTokens": 100000,
  "highTokens": 160000
}
```

Or set environment variables `CONTEXT_GUARD_WARN_TOKENS` and `CONTEXT_GUARD_HIGH_TOKENS`.
