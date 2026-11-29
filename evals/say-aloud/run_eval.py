#!/usr/bin/env python3
"""Run one multi-turn say-aloud eval in a fresh headless Claude session.

Usage: run_eval.py <evals.json> <eval_id> <skill_dir> <run_dir>

Creates a throwaway project with the skill under .claude/skills/say-aloud,
puts the fake `say` first on PATH, and plays each turn with `claude -p`
(resuming the same session). For every turn it records what went to `say`
and what went to screen, in run_dir/outputs/transcript.md and turns.json.
"""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
evals_path, eval_id, skill_dir, run_dir = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
ev = next(e for e in json.loads(Path(evals_path).read_text())["evals"] if e["id"] == eval_id)

out = run_dir / "outputs"
out.mkdir(parents=True, exist_ok=True)
project = Path(tempfile.mkdtemp(prefix=f"say-eval-{eval_id}-"))
shutil.copytree(skill_dir, project / ".claude/skills/say-aloud", ignore=shutil.ignore_patterns("evals"))
say_log = project / "say.log"
env = dict(os.environ, SAY_LOG=str(say_log), PATH=f"{HERE / 'fakebin'}:{os.environ['PATH']}")

session, turns, start, tokens = None, [], time.time(), 0
for i, prompt in enumerate(ev["turns"]):
    before = say_log.read_text() if say_log.exists() else ""
    tools = ",".join(["Bash(say:*)", *ev.get("allowed_tools", [])])
    cmd = ["claude", "-p", prompt, "--output-format", "json",
           "--allowedTools", tools, "--model", "claude-opus-5-5"]
    if session:
        cmd += ["--resume", session]
    proc = subprocess.run(cmd, cwd=project, env=env, capture_output=True, text=True)
    try:
        res = json.loads(proc.stdout)
    except json.JSONDecodeError:
        res = {"result": f"[runner error] {proc.stdout}\n{proc.stderr}"}
    session = res.get("session_id", session)
    u = res.get("usage") or {}
    tokens += sum(u.get(k, 0) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    after = say_log.read_text() if say_log.exists() else ""
    spoken = [s.split("\n", 1)[1].strip() if "\n" in s else "" for s in after[len(before):].split("=== say")[1:]]
    turns.append({"turn": i + 1, "user": prompt, "spoken": spoken, "screen": res.get("result", "")})

(out / "turns.json").write_text(json.dumps(turns, indent=2))
md = [f"# {ev['name']}\n"]
for t in turns:
    md.append(f"## Turn {t['turn']}\n\n**User:**\n\n{t['user']}\n")
    md.append("**Spoken (say):**\n\n" + ("\n\n".join(f"> {s}" for s in t["spoken"]) or "_(nothing spoken)_") + "\n")
    md.append(f"**On screen:**\n\n{t['screen']}\n\n---\n")
(out / "transcript.md").write_text("\n".join(md))
dur = time.time() - start
(run_dir / "timing.json").write_text(json.dumps({"total_tokens": tokens, "duration_ms": int(dur * 1000), "total_duration_seconds": round(dur, 1)}, indent=2))
shutil.rmtree(project, ignore_errors=True)
print(f"done eval {eval_id} -> {run_dir}")
