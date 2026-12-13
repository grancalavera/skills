---
name: journal-topics
description: Charts the topics of Leon's research journal month by month (one line per topic, counting journal days) as a dashboard artifact, from a topics file of keyword patterns kept in his vault. Use when he asks to chart, graph, count or trend the journal's topics or themes, to refresh or rebuild the journal topics dashboard, or to change, split or merge the topic classes.
compatibility: macOS with the Obsidian app running and its `obsidian` CLI; Python 3; the claude-artifacts MCP server (Data type); git access to the vault repo.
---

# Journal topics

Leon's research journal (written by the `research-journal` skill) has one entry per day per machine, and each entry's threads are its `### ` headings. This skill sorts those headings into topics with keyword patterns, counts how many journal days touch each topic per month, and publishes the counts as a dashboard: a multi-series line chart with a clickable key, one small chart per topic, and the table of counts.

The topics are Leon's classification of his own work, so they live in his vault next to the journal, and every run reuses them. That makes the dashboard reproducible: same journal, same topics file, same numbers.

## Where things live

- Journal: vault `zettelkasten`, folder `4. Projects/Research Journal/`. Check `obsidian vault info=name` prints `zettelkasten` (ignore case), then take the disk path from `obsidian vault info=path` (the CLI exits 0 on failure; a leading `Error:` means it failed).
- Machines: each machine keeps its own journal, topics file and dashboard, and the skill works only on this machine's. The machine's name is this computer's, as the `research-journal` skill derives it; the script prints it. If this machine has no journal folder, the script stops: tell Leon. Never read or change another machine's folder or dashboard.
- Topics file: `4. Projects/Research Journal/<machine>/topics.json`, which the script reads by default. Format, and how headings are matched, in the docstring of `scripts/journal_topics.py` (`--help`). It also records this machine's dashboard slug under `dashboard`.
- Counting: `scripts/journal_topics.py`. Page: `assets/dashboard.html`.

## Steps

1. **Topics file.** If it exists and Leon didn't ask to change the topics, use it as it is and go to step 2.

   Otherwise draft or revise it. Run `python3 scripts/journal_topics.py "<journal dir>" --headings` to list every heading with its day. Group them into 6–12 topics named the way Leon talks about his work (a project, a codebase, a field of study), each with a case-insensitive regex over heading words, and list catch-all headings ("Smaller items", "Other", "Housekeeping") under `ignore`. Watch for patterns that hit inside other words: `entit` matches "identities", `dates?` matches "updates", `kit` matches "toolkit"; anchor them with `\b`. Keep topics in the file in the order they should appear.

   The draft is done when, after a counting run (step 2), fewer than one heading in ten matches no topic and every topic counts at least a handful of days. Show Leon the topics with their day totals and the unmatched headings, and let him rename, merge or split before you publish. Changing his classification is his call.

2. **Count.** `python3 scripts/journal_topics.py "<journal dir>" --out <temp dir>`, adding `--topics <draft>` to count with a draft before you save it. It writes `topics-by-month.json` and `entries-by-month.json` (each `{rows, meta}`, with the script and topics file in `meta`, so readers can check how every number was made) and prints the totals and the unmatched headings.

3. **Publish.** The dashboard is an artifact of the Data type on the claude-artifacts server; follow that type's own instructions for the mechanics. What this skill fixes:
   - Two file datasets with these ids, which the page reads: `topics` ("Days per topic per month", from `topics-by-month.json`) and `entries` ("Journal days per month", from `entries-by-month.json`). Both `format: "json"`, with `updated: {at: <now, ISO with Z>, by: "Claude"}`.
   - `files/index.html` is `assets/dashboard.html` exactly as it is in the skill.
   - **First time** (no `dashboard` in topics.json): create the artifact from the Data type, titled "Research journal topics by month: <machine>", upload both JSON files as assets, write `dash/meta`, both datasets and `files/index.html` in one batch, then add the new slug to topics.json as `dashboard`.
   - **Refresh** (slug recorded): upload the new JSON files to that artifact, then `update` each dataset's `source.url` and `updated` (read each first for its version). Replace `files/index.html` only if it differs from the template, and keep any wording Leon changed there in the editor.
   - Then read the page's `check` and `runs` documents as the type describes, and fix what they report.

4. **Commit** topics.json in the vault when it changed: `git -C <vault> add` that file and commit `Journal topics: <what changed>`. Commits are signed through 1Password; if signing fails, tell Leon and leave the change staged. Push only when he asks.

5. **Report**: the machine, the dashboard link, the topic totals, how many headings matched no topic, and anything the counts show that changed since the last run.
