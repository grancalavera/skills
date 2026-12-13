#!/usr/bin/env python3
"""Count research-journal days per topic per month, from a topics file of keyword patterns.

Usage:
  python3 journal_topics.py <journal-dir> [--machine NAME | --all-machines] --headings
      Print every thread heading with its day, one per line, for drafting a topics file.
  python3 journal_topics.py <journal-dir> [--machine NAME | --all-machines] --topics <topics.json> --out <dir>
      Write <dir>/topics-by-month.json and <dir>/entries-by-month.json, each {rows, meta},
      and print a summary plus the headings that match no topic.

<journal-dir> is the vault's "Research Journal" folder. Entries are "<YYYY-MM-DD> - <title>.md";
their threads are their "### " headings.

By default only this machine's subfolder counts: <journal-dir>/<machine>, where <machine> is
`scutil --get ComputerName` (falling back to `hostname -s`), lowercased, spaces turned into
hyphens, as the research-journal skill names it. The script stops if that folder doesn't exist.
--machine NAME reads another machine's subfolder instead. --all-machines reads every entry
under <journal-dir>, in any machine's subfolder or at its top level.

topics.json:
  {"topics": [{"name": "...", "pattern": "<Python regex, case-insensitive>"}, ...],
   "ignore": ["Smaller items", ...],          # catch-all headings to skip
   "dashboard": "<artifact slug>"}            # optional; the skill records it

A heading takes every topic whose pattern it matches. A day counts once for a topic when any
of its threads (across machines) matches; a day with no matching thread falls back to its
titles. Months run from the first entry's month to the last's, with zeros filled in.
Needs only Python 3's standard library.
"""
import argparse
import collections
import json
import re
import subprocess
import sys
from pathlib import Path

ENTRY = re.compile(r"^(\d{4}-\d{2}-\d{2}) - (.+)\.md$")


def entries(journal):
    """Yield (day, title, [thread headings]) for every entry under journal."""
    for f in sorted(journal.rglob("*.md")):
        m = ENTRY.match(f.name)
        if not m:
            continue
        threads = [l[4:].strip() for l in f.read_text(encoding="utf-8").splitlines() if l.startswith("### ")]
        yield m.group(1), m.group(2), threads


def machine_name():
    try:
        name = subprocess.run(["scutil", "--get", "ComputerName"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        name = subprocess.run(["hostname", "-s"], capture_output=True, text=True).stdout.strip()
    return name.lower().replace(" ", "-")


def month_range(first, last):
    y, m = map(int, first.split("-"))
    while f"{y}-{m:02d}" <= last:
        yield f"{y}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("journal", type=Path)
    scope = ap.add_mutually_exclusive_group()
    scope.add_argument("--machine", help="read this machine's subfolder (default: this computer's name)")
    scope.add_argument("--all-machines", action="store_true", help="read every entry under the journal folder")
    ap.add_argument("--headings", action="store_true", help="list thread headings and exit")
    ap.add_argument("--topics", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()

    if a.all_machines:
        root, scope_label = a.journal, "all machines"
    else:
        machine = a.machine or machine_name()
        root, scope_label = a.journal / machine, f"machine {machine}"
        if not root.is_dir():
            sys.exit(f"No journal folder for machine '{machine}': {root} doesn't exist. "
                     f"Pass --machine NAME or --all-machines.")
    found = list(entries(root))
    if not found:
        sys.exit(f"No entries named 'YYYY-MM-DD - title.md' under {root}")
    if a.headings:
        for day, title, threads in found:
            for t in threads or [f"(title) {title}"]:
                print(f"{day}\t{t}")
        return 0
    if not (a.topics and a.out):
        ap.error("--topics and --out are required unless --headings")

    spec = json.loads(a.topics.read_text(encoding="utf-8"))
    topics = [(t["name"], re.compile(t["pattern"], re.I)) for t in spec["topics"]]
    ignore = set(spec.get("ignore", []))

    days = collections.defaultdict(set)   # day -> topics
    titles = collections.defaultdict(list)
    unmatched, n_headings = [], 0
    for day, title, threads in found:
        titles[day].append(title)
        for t in threads:
            if t in ignore:
                continue
            n_headings += 1
            hit = {name for name, r in topics if r.search(t)}
            if not hit:
                unmatched.append(f"{day}  {t}")
            days[day] |= hit
    for day in titles:
        if not days[day]:
            days[day] = {name for name, r in topics for title in titles[day] if r.search(title)}

    months = list(month_range(min(days)[:7], max(days)[:7]))
    count = collections.Counter((d[:7], t) for d, ts in days.items() for t in ts)
    per_month = collections.Counter(d[:7] for d in days)
    meta = [
        {"label": "journal_topics.py", "value": Path(__file__).read_text(encoding="utf-8"), "type": "code", "lang": "python"},
        {"label": "topics.json", "value": a.topics.read_text(encoding="utf-8"), "type": "code", "lang": "json"},
        {"label": "Input", "value": f"{scope_label}: {len(days)} journal days, {min(days)} to {max(days)}; "
                                    f"{n_headings - len(unmatched)} of {n_headings} thread headings match a topic"},
    ]
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "topics-by-month.json").write_text(json.dumps({"rows": [
        {"month": mo, "topic": name, "days": count[mo, name]} for name, _ in topics for mo in months],
        "meta": meta}, ensure_ascii=False), encoding="utf-8")
    (a.out / "entries-by-month.json").write_text(json.dumps({"rows": [
        {"month": mo, "entries": per_month[mo]} for mo in months], "meta": meta}, ensure_ascii=False), encoding="utf-8")

    totals = collections.Counter(t for ts in days.values() for t in ts)
    print(f"{scope_label}: {len(days)} days, {months[0]} to {months[-1]}; wrote {a.out}/topics-by-month.json and entries-by-month.json")
    for name, _ in topics:
        print(f"  {totals[name]:4}  {name}")
    print(f"{len(unmatched)} of {n_headings} headings match no topic:")
    print("\n".join(f"  {u}" for u in unmatched))
    return 0


if __name__ == "__main__":
    sys.exit(main())
