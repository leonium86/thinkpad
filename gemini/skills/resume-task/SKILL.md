---
name: resume-task
description: >-
  Quickly recover context from the previous Antigravity conversation, any
  interrupted background tasks, and current ~/thinkpad git state in a single
  compact command. Use when the user asks to pull up, resume, or finish the
  last conversation, tab, or task.
---

# Resume Task

Run the helper script once instead of reading `conversations/SKILL.md` or
parsing raw `transcript.jsonl` files manually:

```bash
python3 ~/.gemini/config/skills/resume-task/scripts/resume.py
```

Options:
- `--id <conversation-id>`: Inspect a specific conversation instead of the latest.
- `--count <n>`: Show the last `n` recent conversations in the index (default `5`).
- `--max-chars <n>`: Truncation cap per message (default `1200`).
- `--all-messages`: Print every user/assistant text message instead of just the latest ones.

## After Running

1. Summarize the interrupted/last task briefly only if the user asked to view it.
2. If the user asked to finish or continue it, verify any dirty files in `git diff` and continue directly from the next incomplete step or interrupted task log.
3. Only read a specific `transcript_full.jsonl` line if a required detail was truncated.
