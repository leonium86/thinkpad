#!/usr/bin/env python3
"""Compact summary of the most recent Antigravity conversation and local repo state."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import urllib.error
import urllib.request

BRAIN_DIR = pathlib.Path.home() / ".gemini" / "antigravity-cli" / "brain"
THINKPAD_DIR = pathlib.Path.home() / "thinkpad"


def list_conversations_api(page_size: int) -> list[dict]:
    addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").strip()
    token = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "").strip()
    if not addr or not token:
        return []
    url = f"http://{addr}/product.v1.ConversationService/ListConversations"
    req = urllib.request.Request(
        url,
        data=json.dumps({"pageSize": page_size, "includeArchived": False}).encode(),
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": token,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as resp:
            return json.loads(resp.read().decode()).get("conversations", [])
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return []


def list_conversations_fs(limit: int) -> list[dict]:
    if not BRAIN_DIR.is_dir():
        return []
    dirs = [d for d in BRAIN_DIR.iterdir() if d.is_dir() and (d / ".system_generated" / "logs" / "transcript.jsonl").is_file()]
    dirs.sort(key=lambda d: (d / ".system_generated" / "logs" / "transcript.jsonl").stat().st_mtime, reverse=True)
    return [{"id": d.name, "annotations": {}, "state": {}} for d in dirs[:limit]]


def trim(text: str, limit: int) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + f"\n... [truncated {len(text) - limit} chars]"


def clean_user_content(raw: str) -> str:
    start = raw.find("<USER_REQUEST>")
    end = raw.find("</USER_REQUEST>")
    if start != -1 and end != -1:
        return raw[start + len("<USER_REQUEST>") : end].strip()
    return raw.strip()


def load_transcript(conv_id: str) -> list[dict]:
    log_dir = BRAIN_DIR / conv_id / ".system_generated" / "logs"
    for name in ("transcript_full.jsonl", "transcript.jsonl"):
        p = log_dir / name
        if p.is_file():
            rows = []
            for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
            return rows
    return []


def inspect_conversation(conv_id: str, title: str, max_chars: int, all_messages: bool) -> None:
    rows = load_transcript(conv_id)
    print(f"\n=== TARGET: {conv_id} ({title or 'untitled'}) — {len(rows)} steps ===")
    if not rows:
        print("No transcript found.")
        return

    user_msgs: list[tuple[int, str, str]] = []
    assistant_msgs: list[tuple[int, str, str]] = []
    running_tasks: list[tuple[int, str]] = []
    last_tools: list[str] = []

    for d in rows:
        idx = d.get("step_index", -1)
        ts = d.get("created_at", "")
        t = d.get("type")
        if t == "USER_INPUT":
            user_msgs.append((idx, ts, clean_user_content(str(d.get("content", "")))))
        elif t == "PLANNER_RESPONSE":
            c = str(d.get("content", "") or "").strip()
            if c:
                assistant_msgs.append((idx, ts, c))
            tcs = d.get("tool_calls") or []
            if tcs:
                names = [tc.get("name", "?") for tc in tcs]
                last_tools.append(f"[{idx}] {', '.join(names)}")
        elif t == "GENERIC" and d.get("status") == "RUNNING":
            lines = str(d.get("content", "")).splitlines()
            desc = next((l for l in lines if l.startswith("Task Description:")), lines[0] if lines else "")
            running_tasks.append((idx, desc[:180]))

    shown_users = user_msgs if all_messages else user_msgs[-3:]
    print("\n--- User Messages ---")
    for idx, ts, msg in shown_users:
        print(f"[{idx} @ {ts}] {trim(msg, max_chars)}")

    if assistant_msgs:
        shown_asst = assistant_msgs if all_messages else assistant_msgs[-1:]
        print("\n--- Last Assistant Message ---")
        for idx, ts, msg in shown_asst:
            print(f"[{idx} @ {ts}]\n{trim(msg, max_chars)}")

    if last_tools:
        print("\n--- Last Tool Calls ---")
        for entry in last_tools[-3:]:
            print(f"  {entry}")

    if running_tasks:
        print("\n--- Tasks Marked RUNNING at Stop ---")
        for idx, first in running_tasks[-5:]:
            print(f"  [{idx}] {first}")

    task_dir = BRAIN_DIR / conv_id / ".system_generated" / "tasks"
    if task_dir.is_dir():
        logs = sorted(task_dir.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
        if logs:
            print("\n--- Latest Background Task Log (tail 15) ---")
            latest = logs[0]
            lines = latest.read_text(encoding="utf-8", errors="replace").splitlines()
            print(f"  file: {latest}")
            for line in lines[-15:]:
                print(f"  {line[:180]}")


def print_thinkpad_git() -> None:
    if not (THINKPAD_DIR / ".git").exists():
        return
    status = subprocess.run(
        ["git", "-C", str(THINKPAD_DIR), "status", "-s", "-b"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    diff_stat = subprocess.run(
        ["git", "-C", str(THINKPAD_DIR), "diff", "--stat"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    print("\n=== ~/thinkpad GIT STATE ===")
    print(status or "(clean)")
    if diff_stat:
        print(diff_stat)


def main() -> int:
    ap = argparse.ArgumentParser(description="Summarize last Antigravity conversation compactly.")
    ap.add_argument("--id", dest="conv_id", help="Specific conversation ID to inspect.")
    ap.add_argument("--count", type=int, default=5, help="Recent conversations to list.")
    ap.add_argument("--max-chars", type=int, default=1200, help="Max chars per printed message.")
    ap.add_argument("--all-messages", action="store_true", help="Print all user/assistant messages.")
    args = ap.parse_args()

    current_id = os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "").strip()
    convs = list_conversations_api(max(args.count + 2, 10)) or list_conversations_fs(max(args.count + 2, 10))

    print("=== RECENT CONVERSATIONS ===")
    for c in convs[: args.count]:
        cid = c.get("id", "")
        title = (c.get("annotations") or {}).get("title") or (c.get("state") or {}).get("summary") or ""
        upd = (c.get("state") or {}).get("updateTime", "")
        mark = " (current)" if cid == current_id else ""
        print(f"  {cid}{mark} | {upd} | {title[:80]}")

    target_id = args.conv_id
    target_title = ""
    if not target_id:
        for c in convs:
            cid = c.get("id", "")
            if cid and cid != current_id:
                target_id = cid
                target_title = (c.get("annotations") or {}).get("title") or ""
                break
    else:
        for c in convs:
            if c.get("id") == target_id:
                target_title = (c.get("annotations") or {}).get("title") or ""
                break

    if target_id:
        inspect_conversation(target_id, target_title, args.max_chars, args.all_messages)
    else:
        print("\nNo previous conversation found.")

    print_thinkpad_git()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
