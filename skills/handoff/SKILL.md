---
name: handoff
description: Export a concise summary of the current conversation to a handoff file and open a fresh conversation in the same project to keep context small and save tokens. Trigger when the user runs /handoff or asks to export a summary and switch to a new chat.
---

# Handoff to Fresh Conversation

Use this workflow when the conversation context has grown large or the user invokes `/handoff` to continue work in a clean, low-token thread within the same project.

## Step 1: Write a concise handoff summary

Create `<Artifact Directory Path>/handoff.md` (with `ArtifactMetadata` if in the artifact directory, `Overwrite: true`) containing only what the next session needs to resume without re-reading everything:

1. **Goal**: 1–2 sentences on what the user is trying to accomplish.
2. **Completed**: Bullet list of verified changes, exact file paths, and key commands/tests already run.
3. **Key Decisions & Constraints**: Important choices, root causes found, or gotchas discovered.
4. **Remaining Work**: Exact next steps to perform.
5. **Working Directory / Branch**: Current workspace path and git branch (if applicable).

Keep the file concise (under ~100 lines) so the new conversation starts small.

## Step 2: Create a new conversation in the same project

Use `ConversationService/CreateConversation` via `run_command` to start a new conversation in the same project (`$ANTIGRAVITY_PROJECT_ID` when set), passing an initial prompt that points to the handoff file:

```bash
python3 - << 'EOF'
import json, os, urllib.request

ls_addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "localhost:5387")
csrf = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "")
project_id = os.environ.get("ANTIGRAVITY_PROJECT_ID", "")
handoff_path = "<FULL_PATH_TO_HANDOFF_MD>"
title = "<SHORT_CONTINUATION_TITLE>"

body = {
    "title": title,
    "prompt": [
        {
            "text": (
                f"Continue from the previous session handoff at {handoff_path}. "
                "Read that file first, then proceed with the remaining work."
            )
        }
    ],
}
if project_id:
    body["projectId"] = project_id

req = urllib.request.Request(
    f"http://{ls_addr}/product.v1.ConversationService/CreateConversation",
    data=json.dumps(body).encode("utf-8"),
    headers={
        "Content-Type": "application/json",
        "Connect-Protocol-Version": "1",
        "x-antigravity-csrf-token": csrf,
    },
    method="POST",
)
with urllib.request.urlopen(req, timeout=10) as resp:
    print(resp.read().decode("utf-8"))
EOF
```

If the terminal sandbox blocks localhost HTTP, rerun the command outside the sandbox (or if `CreateConversation` is unavailable in the current environment, tell the user to open a new conversation in the same project and paste `@<handoff_path> Continue from this handoff summary`).

## Step 3: Report back to the user

- Link the handoff summary file (`file://...`).
- Tell the user the new conversation title/ID has been created in the same project so they can switch to it and continue with a fresh, small context.
