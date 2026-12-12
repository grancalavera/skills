---
name: research-journal
description: Writes or updates Leon's daily research journal entry in his zettelkasten Obsidian vault, from every Claude Code session he had that day on this machine. Use whenever he says "update the journal", "journal this", "write today's journal", "add this to the research journal", "what did I do yesterday, put it in the journal", or asks to record what he has been thinking about, even if he doesn't say "research".
compatibility: macOS with the Obsidian app running and its `obsidian` CLI; Python 3; git access to the vault repo.
---

# Research journal

Leon keeps a research journal: one short note per day per machine, so that after a gap (Friday to Monday, a week on something else) he can see in a minute what he was doing, what he learned, and what to pick up. You write it for him, in his voice, from that day's Claude Code transcripts.

Write every entry for that reader: Leon, days later, scanning top-down to decide what to do next. If a line wouldn't help him pick up the work, find the source, or notice a pattern in his own thinking, leave it out. The transcripts and the notes they link hold the detail; the entry points to them.

## Where it lives

- Vault: `zettelkasten`. Folder: `4. Projects/Research Journal/<machine>/`.
- `<machine>` is this computer's name, from `scutil --get ComputerName` (fall back to `hostname -s`), lowercased with spaces turned into hyphens, e.g. `work-laptop`. Leon runs the journal on his personal and work laptops; each machine sees only its own sessions, so each writes its own folder.
- One note per day: `YYYY-MM-DD - <title>.md`.

Use the `obsidian` CLI for creating, moving and renaming notes, and plain file tools for writing text into them (the CLI has no in-place edit). Before the first write, check `obsidian vault info=name` prints `zettelkasten`; if it doesn't, stop and ask Leon to switch vaults. Every CLI failure exits 0, so read the output and treat a leading `Error:` as failure. Get the vault's disk path from `obsidian vault info=path`.

## Steps

**Back-filling a range of days?** Skip these steps and the Sonnet hand-off; go to "Back-filling many days" below.

**In Claude Code, hand the work to Sonnet.** In a four-model comparison Leon couldn't tell the entries apart, but on a later run Haiku slipped back into details he had already rejected, and following his taste is the point of this skill. Sonnet followed it, at under half the cost of Opus. So if you're running in Claude Code and can start subagents, start one on Sonnet at medium effort (Agent tool: `model: sonnet`, `effort: medium`). Give it this skill's path, the day, Leon's exact request, and anything from this conversation the saved transcript may not have caught yet. Then relay its report. If you are that subagent, or subagents aren't available, follow the steps yourself.

1. **Pick the day.** Today unless he names one ("yesterday", "Monday", a date). Use local dates.
2. **Collect the day's sessions.** Run the bundled script and save its output to a scratch file:
   ```bash
   python3 <skill-dir>/scripts/collect_day.py YYYY-MM-DD > <scratch>/day.md
   python3 <skill-dir>/scripts/collect_day.py YYYY-MM-DD --list   # one line per session
   ```
   It prints every session from every project on this machine that day: his messages, your replies (clipped), and a line for each note written, vault command, commit and published artifact. Read all of it. The current session is included up to its last saved message; add anything said since from the conversation itself.
3. **Read what exists.** Today's entry if it exists, and the entries from the last two weeks in this machine's folder: you need their Open questions and Concepts to trace what keeps coming back (see below). Read `references/taste.md`: it records what Leon has said he likes and dislikes, and it overrides anything here that conflicts with it.
4. **Write or update the entry** (see below).
5. **Commit and push** only the entry (see below).
6. **Report** in at most five short lines: the note's name, the day in one sentence, anything carried over or repeated, and the commit. Open the note with `obsidian open path="..."`.

## What goes in an entry

The journal records thinking, not activity: what he wanted to understand or decide, what he found out, where he landed. Ops (board sweeps, settings, clean-up) get one line at most, or nothing.

Aim for 250–400 words; a very full day may reach 500. Every section is bullets, one idea per bullet, a line or two each.

Write at the level of outcomes, not process. Interpret and collapse: read what happened, decide what it amounted to, and say that in one plain line, the way he'd report progress to his manager. Not how Claude got there, which wrong turns it took, or which file held the data. The manager test also decides what stays: he wouldn't tell his manager that he saved a file in the wrong folder and moved it, so the entry doesn't either. For example:

- Process (too much): "The migration picked up `DATABASE_URL` from my shell, which still pointed at production, and dropped the `events` table. Claude added a check that refuses any URL without `localhost` and asks [y/N] before a drop."
- Outcome (right): "I ran a migration against production by mistake and lost the events table; Claude added a guard. Restored from backup: <what>. Lost for good: <what>."
- Process (too much): "Claude first said the logs didn't record durations, then found them in the container's mounted volume. Median 41 s; p95 3 min; retries make up 60% of the total."
- Outcome (right): "How long the nightly job takes: about 40 s typically, minutes when it retries ([artifact](url))."

The link carries the detail; the line says what he'd want to remember.

```
## The day

- **Started:** <where the day began: the question or task he came in with>
- **Then:** <the turns it took, if any, in a few words each>
- **Ended:** <where he landed: the main thing learned, or where his thinking stands>

## Threads

### <Topic, named by its content>

- <What he asked or proposed, what turned out true, where he's leaning.>
- **See:** <[[vault note]], [artifact title](url), repo/issue, session "<title>" `<first 8 chars of id>`>

## Concepts

> [!tip] Shaky concepts
> - **<term>**: <what he mixed up or asked again> (also <YYYY-MM-DD>)

> [!tip]- New concepts
> - **<term>**: <one-line meaning, as he'd say it>

## Open questions

- <Question, in his words where possible.> See: <pointer>. Open since <YYYY-MM-DD>.
```

- **Title:** a few plain words that capture the day, like `Harness first`. No "Research journal" suffix, nothing poetic. No date line under it: the filename carries the date.
- **Corrections:** leave them out by default. A day is full of small fixes: a fact Claude got wrong and he put right, a misread, a slip in a name or a path. Those are process, whoever made them, even when he made the correction himself. Keep a correction only when it changed the direction of the work (what he's building, testing or asking next), and then say the new direction, not the story of the fix.
- **Threads:** three to five on a normal day. Merge small ones; put a stray question that taught him something in Concepts instead.
- **See:** every thread and every open question says where the detail lives (label it "See:", Leon's choice over "Find it"), so he can go straight there. Link artifacts by their claude.ai URL whenever the day published or used one. Name the session by its title and short id, which `collect_day.py` prints in each session header.
- **Concepts:** two Obsidian tip callouts. **Shaky concepts** comes first and stays open: terms he struggles to internalise: ones he asked about again, confused with a neighbour (pass-to-fail vs pass-to-pass), or got corrected on. When an earlier entry already lists the term, mark it "also <date>": a term that keeps coming back is the signal he wants. **New concepts** comes second and is folded (`[!tip]-`), so it stays out of the way: terms he met for the first time. Leave out a callout that would be empty.
- **Open questions:** keep it to real unresolved questions and unfinished work he means to return to. Carry forward any open question from entries dated before the day you're writing (never from later ones, when you back-fill an old day) that today's transcripts didn't resolve and that came up again or stays relevant, keeping its original "Open since" date; an item open for several entries is exactly what he wants to see. Drop questions today resolved, and say so in the thread.
- **Voice:** first person, as Leon ("I asked…", "I'm leaning towards…"). He reads it as his own record.
- **Hold choices loosely.** Most choices in a session are working choices: Claude proposed something and he went along with it, or he picked an option to keep moving. He doesn't consider those settled, and an entry that says "Decided:" makes them look closed when he'd return to them. Write them as what they are: "For now…", "Leaning towards…", "I went with X to keep moving", "Claude suggested X; I didn't push back". Use "decided" only when he said in his own words that the matter is closed, and quote or point to where. When unsure, phrase it tentatively: overstating a decision misleads him more than understating one.
- **Only what happened.** Every claim must come from the transcripts; your replies there are clipped, so if a number or conclusion was cut off, leave it out rather than guess. Don't add background knowledge. A `[[wiki link]]` must match a real note.
- **Writing:** main point first, active voice, plain words. Headings name their content: no "Context", "Bottom line" or "BLUF". No stock phrases such as "load-bearing" or "doing the real work"; no sentences that give agency to inert things.

## Updating an existing entry

If the day's note exists, extend it rather than rewrite it: Leon may have edited it by hand, and his edits win. Add new threads or bullets, update **Ended** if where he landed has changed, and move answered questions out of Open questions. Keep the entry within the length limit by tightening your own earlier bullets, not his. Rename the note (with `obsidian rename`) only if the day's centre has clearly moved, and say so in the report. If the day's own note sits outside a machine folder (entries from before 2026-12-12 do), move it into this machine's folder with `obsidian move` first. Leave other days' notes where they are.

## Back-filling many days

When Leon asks to back-fill the journal over a range of days, don't write the entries yourself: run `scripts/backfill.py` yourself, with no subagent (`--help` for options). It finds every day with sessions on this machine, skips days that already have an entry, and starts one headless Claude per remaining day, oldest first.

1. Run it with `--dry-run`: it prints the date list, every date still to do, oldest first.
2. Turn his request ("the oldest 3", "November", "since Monday") into dates from that list, and pass them as `--from` and `--to`. A range runs only the listed dates inside it, so first-to-last of the dates you picked runs exactly those dates.
3. Run it for real in the background, and report what it prints.

## Commit and push

The vault is a git repo with other work in progress. Stage only the entry, by path, never with `git add -A`:

```bash
git -C "<vault-path>" add "4. Projects/Research Journal/<machine>/<entry>.md"
git -C "<vault-path>" commit -m "Journal: <machine> YYYY-MM-DD - <title>"
git -C "<vault-path>" push
```

When you moved an older entry, stage its old path too, so git records the move. If the push fails, report it and leave the commit in place.

## Learning Leon's taste

When Leon comments on an entry ("too long", "I like the corrections", "more numbers"), fix the entry, then add the comment to `references/taste.md` as a short rule with the date and the reason he gave. Keep rules general: write "Record the numbers behind a decision", not "Mention 8 of 20".
