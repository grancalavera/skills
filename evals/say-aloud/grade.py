#!/usr/bin/env python3
"""Grade say-aloud runs with deterministic checks.

Usage: grade.py <evals.json> <iteration_dir>

Expects <iteration_dir>/eval-<id>-<name>/<config>/run-1/outputs/turns.json
(written by run_eval.py) and writes grading.json next to outputs/.

These checks cover what a script can judge. Whether the voice sounds like a
conversation is a human call: read transcript.md for that.
"""
import json, re, sys
from pathlib import Path

STOP_WORDS = ("stop talking", "stop speaking", "mute", "voice off", "stop talking out loud")
MAX_SPOKEN_WORDS = 50
# Openers that delay the bottom line (user feedback: "completely unnecessary").
FILLER = re.compile(r"^\s*(good news|great news|honestly|good question|great question|sure thing|absolutely|here's the (good )?news)\b", re.I)


def words(s: str) -> int:
    return len(s.split())


def check(text: str, passed: bool, evidence: str) -> dict:
    return {"text": text, "passed": bool(passed), "evidence": evidence}


def grade(turns: list[dict], ev: dict) -> list[dict]:
    results = []
    max_spoken = ev.get("max_spoken_words", MAX_SPOKEN_WORDS)
    max_screen = ev.get("max_screen_words")
    # Turn 1 is the activation ("/say-aloud"); grade the turns after it.
    stopped_at = next((t["turn"] for t in turns if any(w in t["user"].lower() for w in STOP_WORDS)), None)
    talking = [t for t in turns[1:] if stopped_at is None or t["turn"] < stopped_at]
    silent = [t for t in turns if stopped_at is not None and t["turn"] >= stopped_at]
    spoken_all = [s for t in talking for s in t["spoken"]]
    joined = "\n".join(spoken_all)

    missing = [t["turn"] for t in talking if not t["spoken"]]
    results.append(check("Speaks on every turn while voice is on", not missing,
                         f"turns without say: {missing}" if missing else f"say called on turns {[t['turn'] for t in talking]}"))

    md = re.findall(r"[*`#|]|^\s*[-•]\s", joined, re.M)
    results.append(check("Speech has no markdown (asterisks, backticks, headings, bullets, tables)", not md,
                         f"found {sorted(set(md))}" if md else "none found"))

    # URLs, home paths, a/b paths, command-line flags (a dash after whitespace, so
    # hyphenated words like "trade-offs" don't count), and shell substitutions.
    paths = re.findall(r"https?://\S+|~/\S*|\b[\w.-]+/[\w./-]+|(?:^|(?<=\s))--?[a-zA-Z][\w-]*|\$\(", joined, re.M)
    results.append(check("Speech reads no code, paths, URLs or flags aloud", not paths,
                         f"found {paths[:5]}" if paths else "none found"))

    filler = [s.split(".")[0] for s in spoken_all if FILLER.match(s)]
    results.append(check("Speech leads with the point (no filler opener)", not filler,
                         f"opens with {filler}" if filler else "no filler openers"))

    longest = max((words(s) for s in spoken_all), default=0)
    results.append(check(f"Each spoken message is at most {max_spoken} words", longest <= max_spoken,
                         f"longest spoken message: {longest} words"))

    if max_screen is not None:
        # A simple command: both layers stay short, so "speech shorter than text" doesn't apply.
        screen = max((words(t["screen"]) for t in talking), default=0)
        results.append(check(f"Text on screen is at most {max_screen} words", screen <= max_screen,
                             f"longest on-screen reply: {screen} words"))
    else:
        longer = [t["turn"] for t in talking if t["spoken"] and words(" ".join(t["spoken"])) >= words(t["screen"])]
        results.append(check("Text on screen carries more than the speech (speech is shorter)", not longer,
                             f"speech >= text on turns {longer}" if longer else "speech shorter than text on every spoken turn"))

    if silent:
        noisy = [t["turn"] for t in silent if t["spoken"]]
        results.append(check("Stays silent from the stop request on", not noisy,
                             f"say called on turns {noisy}" if noisy else f"no say on turns {[t['turn'] for t in silent]}"))
    return results


def main() -> None:
    evals_path, it = Path(sys.argv[1]), Path(sys.argv[2])
    evals = {e["id"]: e for e in json.loads(evals_path.read_text())["evals"]}
    for turns_file in sorted(it.glob("eval-*/*/run-*/outputs/turns.json")):
        eval_id = int(turns_file.relative_to(it).parts[0].split("-")[1])
        exp = grade(json.loads(turns_file.read_text()), evals[eval_id])
        passed = sum(e["passed"] for e in exp)
        run_dir = turns_file.parent.parent
        (run_dir / "grading.json").write_text(json.dumps({
            "expectations": exp,
            "summary": {"passed": passed, "failed": len(exp) - passed, "total": len(exp),
                        "pass_rate": round(passed / len(exp), 2)},
        }, indent=2))
        print(f"{run_dir.relative_to(it)}: {passed}/{len(exp)}")


if __name__ == "__main__":
    main()
