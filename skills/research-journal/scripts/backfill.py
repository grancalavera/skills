#!/usr/bin/env python3
"""Back-fill the research journal on this machine, one headless Claude run per day.

Usage:
  python3 <skill-dir>/scripts/backfill.py [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--dry-run]
      [--transcripts-only] [--min-prompts N] [--redo] [--no-push] [--no-sign] [--state-dir DIR]

Needs only Python 3's standard library, the `claude` and `obsidian` CLIs, and git. It finds
Claude Code's data in $CLAUDE_CONFIG_DIR (default ~/.claude), the vault through the obsidian
CLI, and keeps its working files in the system temp directory.

The vault is the only record of what is done: a day counts as done when this machine's
journal folder (4. Projects/Research Journal/<machine>/) holds an entry named "<day> - *.md".
Done days are skipped (--redo runs them again). Obsidian must have the vault open, even for
--dry-run, because the script asks the obsidian CLI where the vault is.

For each local day with Claude Code activity on this machine and no entry yet, oldest first, the script:
  1. writes a digest of the day to <state-dir>/digests/<day>.md
     (default state dir: <system temp dir>/research-journal-backfill):
     - from the session transcripts (<config dir>/projects/*/*.jsonl) via
       this skill's collect_day.py, when transcripts survive for that day;
     - otherwise from <config dir>/history.jsonl, which keeps only the user's prompts;
  2. runs `claude -p` on Sonnet (medium effort) with the research-journal skill,
     no session persistence (the runs don't pollute later journal days), and a fixed tool allowlist;
  3. checks the entry now exists and the vault gained a "Journal: ... <day> ..." commit,
     or that the agent replied SKIP; stops at the first failure.

A day the agent skips (nothing worth an entry) leaves no entry, so the next run tries it again.
Pushes the vault once at the end (unless --no-push or --no-sign). --no-sign makes the agents'
commits unsigned, for a run too long for the signing agent to stay unlocked; the script then
skips the push and prints the command that signs every unpushed commit in one pass. Days run in order because each entry
carries open questions forward from earlier entries.
"""
import argparse
import collections
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
CONFIG = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").expanduser()
COLLECT = SKILL / "scripts" / "collect_day.py"
PROJECTS = CONFIG / "projects"
HISTORY = CONFIG / "history.jsonl"
VAULT_NAME = "zettelkasten"
JOURNAL = "4. Projects/Research Journal"

ALLOWED_TOOLS = [
    "Read", "Write", "Edit", "Glob", "Grep",
    "Bash(obsidian:*)", "Bash(git -C:*)", "Bash(python3:*)",
    "Bash(ls:*)", "Bash(cat:*)", "Bash(scutil:*)", "Bash(hostname:*)",
]


def local_day(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone().date()


def transcript_days():
    """Local days on which some transcript holds a message typed by the user."""
    days = collections.Counter()
    for path in PROJECTS.glob("*/*.jsonl"):
        seen = set()
        with open(path, encoding="utf-8", errors="ignore") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if d.get("type") != "user" or d.get("isSidechain") or d.get("isMeta") or not d.get("timestamp"):
                    continue
                content = (d.get("message") or {}).get("content")
                if isinstance(content, list) and not any(
                    isinstance(b, dict) and b.get("type") == "text" for b in content
                ):
                    continue  # tool results only
                seen.add(local_day(d["timestamp"]))
        for day in seen:
            days[day] += 1
    return days


def substantive(prompt):
    text = prompt.strip()
    return len(text) >= 15 and not text.startswith("/")


def history_by_day():
    """history.jsonl rows grouped by local day: (time, project, session, prompt)."""
    rows = collections.defaultdict(list)
    if not HISTORY.exists():
        return rows
    with open(HISTORY, encoding="utf-8", errors="ignore") as f:
        for line in f:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            ts = r.get("timestamp")
            if not ts:
                continue
            when = dt.datetime.fromtimestamp(ts / 1000)
            pasted = " [+ pasted text]" if r.get("pastedContents") else ""
            rows[when.date()].append((when, r.get("project", "?"), r.get("sessionId", "?"), (r.get("display") or "") + pasted))
    return rows


def history_digest(day, rows, machine):
    out = [f"# Claude Code prompts on {day} (prompts only)\n", f"Machine: `{machine}`\n",
           "Source: ~/.claude/history.jsonl. The full transcripts for this day no longer exist: "
           "only Leon's typed prompts survive, with no Claude replies, tool actions or session titles.\n"]
    sessions = collections.OrderedDict()
    for when, project, sid, text in sorted(rows):
        sessions.setdefault((project, sid), []).append((when, text))
    for (project, sid), items in sessions.items():
        out.append(f"## Session `{(sid or '?')[:8]}` in `{project}` · {items[0][0]:%H:%M}–{items[-1][0]:%H:%M}\n")
        for when, text in items:
            text = text if len(text) <= 3000 else text[:3000] + " …[clipped]"
            out.append(f"**User** ({when:%H:%M}):\n\n{text}\n")
    return "\n".join(out)


def machine_name():
    try:
        name = subprocess.run(["scutil", "--get", "ComputerName"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        name = subprocess.run(["hostname", "-s"], capture_output=True, text=True).stdout.strip()
    return name.lower().replace(" ", "-")


def obsidian(*args):
    return subprocess.run(["obsidian", *args], capture_output=True, text=True).stdout.strip()


def has_entry(vault, machine, day):
    return any((Path(vault) / JOURNAL / machine).glob(f"{day} - *.md"))


def vault_head(vault):
    return subprocess.run(["git", "-C", vault, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def journal_commits_since(vault, base, day):
    log = subprocess.run(["git", "-C", vault, "log", "--format=%s", f"{base}..HEAD"],
                         capture_output=True, text=True).stdout.splitlines()
    return [s for s in log if s.startswith("Journal:") and str(day) in s]


PROMPT = """You are the subagent the research-journal skill describes: follow {skill}/SKILL.md yourself, do not start another agent.

Leon's request: back-fill the research journal for {day} on this machine ({machine}). This is one day in a batch back-fill that runs oldest first, so entries for earlier days may already exist; never read or carry forward from entries dated after {day}.

The day's sessions are already collected in {digest}. Read that file instead of running collect_day.py.{history_note}

Differences from the skill's steps, for this batch run:
- Commit the entry, but do not push; the batch pushes once at the end.
- Do not run `obsidian open`.
- Do not edit references/taste.md.
- If the digest holds nothing worth a journal entry (only trivial or ops prompts), write no note, make no commit, and reply with the single line `SKIP: <reason>`.
- Otherwise end your reply with the line `DONE: <note file name>`.
"""

HISTORY_NOTE = """

Only Leon's prompts survive for this day (no replies, actions or titles). Write a shorter entry, around 150–250 words:
- In "The day", say the entry is reconstructed from prompts only.
- Record what he asked and worked on; do not claim outcomes, answers or decisions the prompts don't show.
- For "See:", point to the session by `<first 8 chars of id>` and project folder; there is no title.
- Leave out the Concepts callouts unless his own prompts show a term he struggled with."""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="start", type=dt.date.fromisoformat)
    ap.add_argument("--to", dest="end", type=dt.date.fromisoformat,
                    default=dt.date.today() - dt.timedelta(days=1), help="last day (default: yesterday)")
    ap.add_argument("--dry-run", action="store_true", help="write digests and print the plan; run no agents")
    ap.add_argument("--transcripts-only", action="store_true", help="skip days known only from history.jsonl")
    ap.add_argument("--min-prompts", type=int, default=2,
                    help="history-only days need this many substantive prompts (default 2)")
    ap.add_argument("--redo", action="store_true", help="also run days that already have an entry")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--no-sign", action="store_true",
                    help="agents commit unsigned; implies --no-push; sign the batch afterwards")
    ap.add_argument("--state-dir", type=Path, default=Path(tempfile.gettempdir()) / "research-journal-backfill",
                    help="where digests and logs go (default: <system temp dir>/research-journal-backfill)")
    a = ap.parse_args()
    STATE = a.state_dir.expanduser().resolve()

    machine = machine_name()
    (STATE / "digests").mkdir(parents=True, exist_ok=True)
    (STATE / "logs").mkdir(parents=True, exist_ok=True)

    if obsidian("vault", "info=name") != VAULT_NAME:
        sys.exit(f"Obsidian's active vault is not '{VAULT_NAME}'. Open it in Obsidian, then rerun.")
    vault = obsidian("vault", "info=path")

    tdays = transcript_days()
    hist = history_by_day()
    plan = []
    for day in sorted(set(tdays) | set(hist)):
        if (a.start and day < a.start) or day > a.end:
            continue
        if day in tdays:
            plan.append((day, "transcripts"))
        elif not a.transcripts_only and sum(substantive(r[3]) for r in hist[day]) >= a.min_prompts:
            plan.append((day, "history"))

    todo = [(d, s) for d, s in plan if a.redo or not has_entry(vault, machine, d)]
    print(f"Machine {machine}: {len(plan)} days planned, {len(plan) - len(todo)} already in the vault, {len(todo)} to run.")

    for day, source in todo:
        digest = STATE / "digests" / f"{day}.md"
        if source == "transcripts":
            text = subprocess.run([sys.executable, str(COLLECT), str(day), "--projects-dir", str(PROJECTS)], capture_output=True, text=True, check=True).stdout
        else:
            text = history_digest(day, hist[day], machine)
        digest.write_text(text)
        if a.dry_run:
            print(f"  {day}  {source:<11}  {len(text):>7} chars  {digest}")
    if a.dry_run or not todo:
        return 0

    env = os.environ.copy()
    if a.no_sign:
        # One-off git config for the agents only (GIT_CONFIG_COUNT/KEY/VALUE); the vault's config stays as it is.
        n = int(env.get("GIT_CONFIG_COUNT", "0"))
        env.update({"GIT_CONFIG_COUNT": str(n + 1), f"GIT_CONFIG_KEY_{n}": "commit.gpgsign", f"GIT_CONFIG_VALUE_{n}": "false"})

    for i, (day, source) in enumerate(todo, 1):
        digest = STATE / "digests" / f"{day}.md"
        prompt = PROMPT.format(skill=SKILL, day=day, machine=machine, digest=digest,
                               history_note=HISTORY_NOTE if source == "history" else "")
        print(f"[{i}/{len(todo)}] {day} ({source}) …", flush=True)
        base = vault_head(vault)
        run = subprocess.run(
            ["claude", "-p", prompt, "--model", "sonnet", "--effort", "medium",
             "--no-session-persistence", "--output-format", "json",
             "--add-dir", str(SKILL), str(STATE), "--allowedTools", *ALLOWED_TOOLS],
            cwd=vault, env=env, capture_output=True, text=True,
        )
        (STATE / "logs" / f"{day}.json").write_text(run.stdout + ("\n--- stderr ---\n" + run.stderr if run.stderr else ""))
        try:
            reply = json.loads(run.stdout).get("result", "")
        except json.JSONDecodeError:
            reply = ""
        last = reply.strip().splitlines()[-1] if reply.strip() else ""

        if run.returncode == 0 and last.startswith("SKIP:"):
            print(f"    skipped: {last[5:].strip()}")
        elif run.returncode == 0 and has_entry(vault, machine, day) and journal_commits_since(vault, base, day):
            print(f"    {last}")
        else:
            sys.exit(f"    failed (exit {run.returncode}); see {STATE / 'logs' / f'{day}.json'}. "
                     "Fix and rerun; days with an entry are skipped.")

    if a.no_sign:
        print(f"Commits are unsigned. Sign every unpushed commit with:\n  git -C '{vault}' rebase -f --gpg-sign @{{u}}")
    elif not a.no_push:
        push = subprocess.run(["git", "-C", vault, "push"], capture_output=True, text=True)
        print("Pushed the vault." if push.returncode == 0 else f"Push failed:\n{push.stderr}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
