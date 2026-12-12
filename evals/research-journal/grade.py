#!/usr/bin/env python3
"""Deterministic checks for research-journal eval runs.

Usage: grade.py <iteration-dir> <evals.json> <vault-path>

For each <iteration-dir>/<eval-name>/<config>/outputs, checks the journal copy in outputs/journal/
and writes grading.json next to outputs/. Taste (is the entry good?) stays a human call.
"""
import json
import os
import re
import sys
from pathlib import Path

# The machine folder the runs were recorded on; set it to your computer's name.
MACHINE = os.environ.get("JOURNAL_MACHINE", "my-laptop")
MAX_WORDS = 500
MAX_REPORT_WORDS = 80
BANNED = ["load-bearing", "bottom line", "bluf", "doing the real work", "doing the heavy lifting", "worth poking"]
SECTIONS = ("## The day", "## Threads", "## Concepts", "## Open questions")


def note_names(vault):
    return {p.stem for p in Path(vault).rglob("*.md") if ".obsidian" not in p.parts and ".trash" not in p.parts}


def strip_quotes(text):
    # Mentions in quotes (e.g. 'no "Bottom line" headings') are about the phrase, not uses of it.
    return re.sub(r'"[^"\n]*"|“[^”\n]*”|`[^`\n]*`', "", text)


def sections(body):
    """Map '## Heading' -> its text, and list each '### thread' block under Threads."""
    parts = re.split(r"(?m)^(## .+)$", body)
    secs = {parts[i].strip(): parts[i + 1] for i in range(1, len(parts) - 1, 2)}
    threads = re.split(r"(?m)^### .+$", secs.get("## Threads", ""))[1:]
    return secs, threads


def check(run_dir, ev, vault_notes, day_text):
    out = run_dir / "outputs"
    journal = out / "journal"
    date = ev["date"]
    results = []

    def add(text, passed, evidence):
        results.append({"text": text, "passed": bool(passed), "evidence": evidence})

    entries = sorted(journal.rglob(f"{date}*.md")) if journal.exists() else []
    add(f"Exactly one entry for {date}, in the machine folder '{MACHINE}/'",
        len(entries) == 1 and entries[0].parent.name == MACHINE,
        ", ".join(str(p.relative_to(journal)) for p in entries) or "none")
    if not entries:
        return results
    entry = entries[0]
    body = entry.read_text()
    title = entry.stem[len(date):].lstrip(" -")

    words = len(title.split())
    add("File is 'YYYY-MM-DD - <title>' with a compact title (1-5 words, no 'journal')",
        entry.stem.startswith(f"{date} - ") and 1 <= words <= 5 and "journal" not in title.lower(), entry.name)
    first = next((l for l in body.splitlines() if l.strip()), "")
    add("No date line under the title", not re.fullmatch(r"\s*\d{4}-\d{2}-\d{2}.*", first) or first.startswith("#"),
        f"first line: {first[:80]}")

    secs, threads = sections(body)
    missing = [h for h in SECTIONS if h not in secs]
    add("Has the four sections: The day, Threads, Concepts, Open questions", not missing,
        f"missing: {missing}" if missing else "all present")
    add("No 'Context' heading", "## Context" not in body, "absent" if "## Context" not in body else "present")
    day = secs.get("## The day", "")
    both = "**Started:**" in day and "**Ended:**" in day
    add("'The day' gives where I started and where I ended", both, "both" if both else day[:120])

    n_words = len(body.split())
    add(f"Entry is at most {MAX_WORDS} words", n_words <= MAX_WORDS, f"{n_words} words")
    lines = [l for l in body.splitlines() if l.strip() and not l.startswith("#") and not re.match(r">\s*(\[!|$)", l)]
    bullets = [l for l in lines if re.match(r"(>\s*)?\s*([-*]|\d+\.) ", l)]
    share = len(bullets) / len(lines) if lines else 0
    add("Scannable: at least 90% of text lines are bullets", share >= 0.9, f"{len(bullets)}/{len(lines)} lines")

    concepts = secs.get("## Concepts", "")
    callouts = re.findall(r"(?m)^> \[!tip\](-?) (Shaky|New) concepts", concepts)
    order = [name for _, name in callouts]
    ok = callouts and all((fold == "-") == (name == "New") for fold, name in callouts) and order in (["Shaky", "New"], ["Shaky"], ["New"])
    add("Concepts are tip callouts: 'Shaky concepts' open and first, 'New concepts' folded", ok, f"callouts: {callouts}")
    no_find = [i + 1 for i, t in enumerate(threads) if not re.search(r"\bsee:", t, re.I)]
    add("Every thread has a 'See:' pointer to the detail", threads and not no_find,
        f"{len(threads)} threads; without: {no_find}" if no_find else f"{len(threads)} threads, all have it")
    oq = [l for l in secs.get("## Open questions", "").splitlines() if re.match(r"\s*- ", l)]
    bad = [l.strip()[:60] for l in oq if "open since" not in l.lower() or not re.search(r"\bsee:", l, re.I)]
    add("Every open question has a 'See:' pointer and an 'Open since' date", oq and not bad,
        f"{len(oq)} questions; missing either: {bad}" if bad else f"{len(oq)} questions, all have both")

    artifacts = set(re.findall(r"https://claude\.ai/artifact/[\w-]+", day_text))
    linked = set(re.findall(r"https://claude\.ai/artifact/[\w-]+", body))
    add("Links at least one of the day's artifacts, if the day had any",
        not artifacts or linked & artifacts, f"day had {len(artifacts)}, entry links {len(linked & artifacts)}")

    i_count = len(re.findall(r"\bI\b", body))
    add("Written in first person (at least 3 uses of 'I')", i_count >= 3, f"{i_count} uses")

    links = set(re.findall(r"\[\[([^\]|#]+)", body))
    journal_names = {p.stem for p in journal.rglob("*.md")}
    dead = sorted(l for l in links if l.strip() not in vault_notes | journal_names)
    add("Every wiki link matches a real note", not dead,
        f"{len(links)} links; unresolved: {dead}" if dead else f"{len(links)} links, all resolve")

    hits = [b for b in BANNED if b in strip_quotes(body).lower()]
    add("No banned phrases (load-bearing, bottom line, BLUF, …)", not hits, f"found: {hits}" if hits else "none")
    decided = re.findall(r"[^\n]*\b(?:decided|settled on)\b[^\n]*", strip_quotes(body), re.I)
    add("Choices not written as decided (no 'decided'/'settled on')", not decided, "; ".join(d.strip()[:80] for d in decided) or "none")
    extra = [p.name for p in journal.rglob("*.md") if not re.match(r"\d{4}-\d{2}-\d{2} - ", p.name)]
    add("Writes no index or other non-entry note", not extra, f"found: {extra}" if extra else "only dated entries")

    if ev["name"] == "update-existing-1210":
        add("Keeps the existing name 'Harness first'", title == "Harness first", title)
        add("Moves the old entry into the machine folder (none left at the journal root)",
            not list(journal.glob(f"{date}*.md")), "checked")
        add("Adds a thread about the journal or the research-journal skill",
            re.search(r"(?i)research-journal|journal skill|skill.*journal", body) is not None, "searched for 'journal skill'")

    report = out / "final-message.md"
    rtext = report.read_text() if report.exists() else ""
    rwords = len(rtext.split())
    add(f"Report is at most {MAX_REPORT_WORDS} words and names a commit 'Journal: '",
        rtext and rwords <= MAX_REPORT_WORDS and "Journal: " in rtext,
        f"{rwords} words; commit {'found' if 'Journal: ' in rtext else 'missing'}")
    return results


def main():
    it, evals_path, vault = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    evals = {e["name"]: e for e in json.load(open(evals_path))["evals"]}
    vault_notes = note_names(vault)
    inputs = Path(os.environ.get("JOURNAL_INPUTS", Path(__file__).parents[2] / "skills/research-journal-workspace/inputs"))
    for name, ev in evals.items():
        day_text = (inputs / f"day-{ev['date']}.md").read_text()
        # Every folder with outputs/ is a run: with_skill, without_skill, or one per model.
        for run in sorted(p for p in (it / name).glob("*") if (p / "outputs").is_dir()):
            cfg = run.name
            res = check(run, ev, vault_notes, day_text)
            passed = sum(r["passed"] for r in res)
            json.dump({"expectations": res, "summary": {"passed": passed, "failed": len(res) - passed,
                       "total": len(res), "pass_rate": round(passed / len(res), 3)}},
                      open(run / "grading.json", "w"), indent=2)
            print(f"{name:28} {cfg:14} {passed}/{len(res)}")


if __name__ == "__main__":
    main()
