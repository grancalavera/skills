# Leon's taste in journal entries

Rules Leon has stated about the journal, newest last. They override the defaults in SKILL.md.

## Rules

- **One note per day, never one long document.** (2026-12-10)
- **The title is a few compact words that capture the day**, like `Harness first`. No generic suffix such as "Research journal": every entry would carry it, so it says nothing. Not poetic. (2026-12-10)
- **No date line under the title.** The filename starts with the date already. (2026-12-10)
- **No index note.** Just the daily entries in the folder. (2026-12-10)
- **Write for picking up after a gap.** The test of every line: would it help me, days later, see what I was doing, what to pick up, or where to find the detail? (2026-12-12)
- **Short and scannable.** Bullets, top-down, enough to give an idea of what happened only. The first entries ran to 2,000 words and were too long. (2026-12-12)
- **The day as a journey:** where I started, where I ended. Not under a heading called "Context". (2026-12-12)
- **Link artifacts when they exist.** (2026-12-12)
- **A Concepts section near the end:** new concepts learned, and concepts I struggle to internalise, such as pass-to-fail vs pass-to-pass. (2026-12-12)
- **Keep Open questions, and make them traceable:** say where to find the information, and show what I keep asking or keep failing to finish across days. (2026-12-12)
- **Namespace by machine.** I run this on my personal and my work laptop; each machine gets its own folder, named after the computer. (2026-12-12)
- **Short report.** I like what it says, but it should be much shorter. (2026-12-12)
- **Outcomes, not process.** A high-level description of what happened; interpret and collapse with judgement. Claude's wrong turns, file locations and intermediate numbers are noise; one line plus a link is enough. (2026-12-12, round 2)
- **Concepts in Obsidian tip callouts:** "Shaky concepts" first and prominent, "New concepts" less prominent. (2026-12-12, round 2)
- **Less assertive about decisions.** I hold most choices loosely. Don't write "Decided:" for something Claude proposed and I went along with; say it's a working choice or where I'm leaning. Example I objected to: "Decided: <a file format Claude proposed>… <a working rule for the dataset>." I don't consider those settled. (2026-12-12, round 3)
- **Don't report the day's small corrections.** Fixing a wrong fact along the way (that a repo is our own IP, not a client's) is like saving a file in the wrong folder and moving it: you wouldn't tell your boss. Keep a correction only if it changed the direction of the work. (2026-12-12, round 4)
- **Label pointers "See:", not "Find it".** The pointer itself stays; only the wording changes. (2026-12-12, round 4)
- **Main point first, then detail.** This is his general writing rule, so "The day" ends with where he landed. (standing preference)
- **Section headings name their content.** Never "Bottom line" or "BLUF"; "TL;DR" is allowed. (standing preference, TL;DR allowed 2026-12-10)

## Feedback log

Raw comments from review rounds, so rules above can be traced to what he said.

- 2026-12-10, on the first entry ("Harness first"): "okay-ish. It's good enough."
- 2026-12-10, on the test runs: "I don't want an index".
- 2026-12-12, round 1 review, 6 Dec with skill: "I like the way the context is presented like a journey of the day: what I started where I ended. I don't like the title "Context", and is too wordy. Include links to artifacts when they exist." On a paragraph about a correction in a PR investigation: "too many details, is enough to give an idea of what happened only." "Add a section towards the end with new concepts learned, and also highlight concepts that I struggle to internalise." "Keep open questions." "Report: I like it but make it much shorter."
- 2026-12-12, round 1 review, every other entry: "too long".
- 2026-12-12, round 1 summary: "what is important is to try to think what would I be using them for… the gap from Friday to Monday… What is important to pick up? … in the open questions, can those be traced to see like something that I repeatedly fail to complete, something that I repeatedly continue asking? … hints to where to find that information." "say which environment this was taken from… namespace them with the name of the actual laptop." "easier to scan, like top down, something like bullet points."
- 2026-12-12, round 2, 6 Dec: "this has too much information which is not relevant at this level" (on the per-token cost correction and the cache-write share). "a high level description of what was happening is better, and focus on outcomes not process". Suggested: "What the PR <n> probe cost: $<x> at api prices, as described [link to artifact]".
- 2026-12-12, round 2, 9 Dec: "interpret and collapse, use a bit of judgement". Suggested, for the deletion: "I ran a destructive command by mistake on my own workspace and lost all my data, asked Claude to add safeguards, lost: [describe]. Partially restored from git and claude sessions. Permanently lost: [describe]".
- 2026-12-12, round 2, 8 Dec: "it would be nice to see this in obsidian's tip style", "make the New less prominent, maybe": "New Concepts: … Shaky Concepts: …". 10 Dec: "same as before for concepts."

### 2026-12-12, round 3

> I think in general, I am less assertive. And for example, I don't consider these matters settled:
> "Decided: <a file format Claude proposed, so a colleague can read it>. <a working rule for the dataset>." (specifics removed for this public repo)

### 2026-12-12, round 4

> Overall, there is this tendency to highlight what Claude did. For example, a correction that <a repo> is <our own> IP and not a client project. That's not really important. That's just something that happened throughout the day. It's like, for example, if I was trying to summarize my progress in a project to my boss. If I said something, oh, you know what? I was creating a file for something and I made it in the wrong directory, so I just rename it and put it in the correct directory. It's not really important.

On the Haiku entry: "I don't like this: Find it: session "<title>" <id> . I don't like "Find it", not the concept but the wording, use "See:" Instead."
