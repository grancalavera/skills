#!/usr/bin/env python3
"""Print every Claude Code conversation from one local day as readable Markdown.

Usage:
  collect_day.py [YYYY-MM-DD] [--projects-dir DIR] [--user-chars N] [--claude-chars N] [--list]

Reads the session transcripts Claude Code keeps under ~/.claude/projects/<project>/<session>.jsonl.
Keeps what people said to each other: the user's messages, Claude's text replies, and a one-line
note for each file write, vault command and commit, so the journal can link to what the day
produced. Drops tool output, hidden reasoning, system reminders and subagent sidechains.

--list prints one line per session (time, project, message count, title) instead of the text.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

TAGS = re.compile(
    r"<(system-reminder|local-command-caveat|local-command-stdout|command-message|"
    r"command-args|task-notification|tools-used-before-summary)[^>]*>.*?</\1[^>]*>",
    re.S,
)
NOTED_BASH = re.compile(r"\b(obsidian (create|rename|move|open)|git (commit|push))\b")


def local_date(ts):
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()


def clean(text):
    text = TAGS.sub("", text)
    text = re.sub(r"<command-name>(.*?)</command-name>", r"[ran \1]", text)
    return text.strip()


def clip(text, n):
    return text if len(text) <= n else text[:n] + f" …[{len(text) - n} more characters]"


def tool_note(block):
    name, inp = block.get("name", ""), block.get("input") or {}
    if name in ("Write", "Edit"):
        return f"{name.lower()} {inp.get('file_path', '')}"
    if name == "Bash" and NOTED_BASH.search(inp.get("command", "")):
        first = inp["command"].strip().splitlines()
        return "bash: " + "; ".join(l.strip() for l in first if NOTED_BASH.search(l))[:300]
    if name == "Skill":
        return f"skill {inp.get('skill', '')}"
    if name == "Agent":
        return f"agent: {inp.get('description', '')}"
    if name.startswith("mcp__claude-artifacts__publish"):
        return f"published artifact: {inp.get('title', inp.get('slug', ''))}"
    return None


def read_session(path, day, user_chars, claude_chars):
    title, cwd, turns = None, None, []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            kind = d.get("type")
            if kind in ("ai-title", "custom-title"):
                title = d.get("customTitle") or d.get("aiTitle") or d.get("title") or title
                continue
            if kind not in ("user", "assistant") or d.get("isSidechain") or d.get("isMeta"):
                continue
            ts = d.get("timestamp")
            if not ts:
                continue
            when = local_date(ts)
            if when.date() != day:
                continue
            cwd = cwd or d.get("cwd")
            content = (d.get("message") or {}).get("content")
            blocks = [{"type": "text", "text": content}] if isinstance(content, str) else (content or [])
            for b in blocks:
                if b.get("type") == "text":
                    text = clean(b.get("text", ""))
                    if text:
                        who = "User" if kind == "user" else "Claude"
                        turns.append((when, who, clip(text, user_chars if who == "User" else claude_chars)))
                elif b.get("type") == "tool_use" and kind == "assistant":
                    note = tool_note(b)
                    if note:
                        turns.append((when, "Action", note))
    return title, cwd, turns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("date", nargs="?", help="local date, YYYY-MM-DD (default: today)")
    ap.add_argument("--projects-dir", default=str(Path.home() / ".claude" / "projects"))
    ap.add_argument("--user-chars", type=int, default=4000, help="clip each user message to N characters")
    ap.add_argument("--claude-chars", type=int, default=1500, help="clip each Claude reply to N characters")
    ap.add_argument("--list", action="store_true", help="list sessions only")
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date) if a.date else dt.date.today()

    sessions = []
    for path in Path(a.projects_dir).glob("*/*.jsonl"):
        if dt.date.fromtimestamp(os.path.getmtime(path)) < day:
            continue  # last written before the day began
        title, cwd, turns = read_session(path, day, a.user_chars, a.claude_chars)
        if any(who == "User" for _, who, _ in turns):
            sessions.append((turns[0][0], path, title, cwd, turns))
    sessions.sort(key=lambda s: s[0])

    if not sessions:
        print(f"No Claude Code sessions found for {day}.")
        return
    if a.list:
        for start, path, title, cwd, turns in sessions:
            n = sum(1 for _, w, _ in turns if w == "User")
            print(f"{start:%H:%M}  {cwd}  {n} user messages  {title or path.stem}")
        return

    import socket, subprocess
    try:
        machine = subprocess.run(["scutil", "--get", "ComputerName"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        machine = socket.gethostname().split(".")[0]
    print(f"# Claude Code sessions on {day}\n")
    print(f"Machine: `{machine.lower().replace(' ', '-')}`\n")
    for start, path, title, cwd, turns in sessions:
        print(f"## {title or 'Untitled session'}\n")
        print(f"Project: `{cwd}` · session `{path.stem}` · {start:%H:%M}–{turns[-1][0]:%H:%M}\n")
        for when, who, text in turns:
            if who == "Action":
                print(f"- *{when:%H:%M} action: {text}*")
            else:
                print(f"**{who}** ({when:%H:%M}):\n\n{text}\n")
        print()


if __name__ == "__main__":
    sys.exit(main())
