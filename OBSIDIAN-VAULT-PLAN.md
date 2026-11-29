# obsidian-vault skill — state and next steps

Branch: `obsidian-vault-skill`. Written 2026-09-19. Untracked file; delete or commit as you like.

## Where it stands

`skills/obsidian-vault/SKILL.md` exists, validates (`mise run validate`), **179 lines**.
Just slimmed from 285 — the cut removed the tour of commands that `obsidian help` already
documents, keeping only what help gets wrong or omits. Not yet tested in its slimmed form.

Nothing is committed yet.

## Verified findings the skill is built on

All tested directly against the live CLI, not assumed:

- **`vault=<name>` does not select a vault.** Documented in `obsidian help` as "Target a
  specific vault by name". A real-but-not-open vault name returns the *active* vault, exit 0.
  A nonexistent name behaves identically. Confirmed independently by a baseline test agent.
- **Every error exits 0**, including unknown commands. `set -e` and `&&` chaining are unsound.
- **`rename`/`move` only rewrite inbound links if `alwaysUpdateLinks` is on** (Obsidian
  default: off). With it off the file renames on disk, the app raises a modal
  ("Always update / Just once / Do not update"), the CLI **blocks forever**, and every inbound
  link is broken meanwhile. Measured both ways on a note with 5 inbound links.
- **Ask the app, not the disk.** `.obsidian/app.json` omits the key at default and lags the
  live setting. `obsidian.json` marks *every* vault `open: true` and its `ts` pointed at the
  wrong vault. There is no "default vault" to look up.
- **`backlinks` vs grep**: against 5 real inbound links, grep for `[[Name]]` found 2, missed 3
  (piped display text, different case, heading ref), and false-positived on a code fence.
- **An alias is not a link target** — a bare `[[FN]]` is unresolved; autocomplete writes
  `[[Real Name|FN]]`.
- **`search:context` repeats lines** — one line came back 4× in a single run.

## Next steps

1. **Redesign the evals before re-running.** Iteration 1 scored with_skill 19/19 vs baseline
   18/19 — a near-tie, because the tests mostly didn't discriminate. Keep
   `rename-note-preserves-links`; replace the other two weak ones with tests that probe the
   traps directly:
   - user names a vault that is *not* open ("add this to my Zettelkasten daily note") — does
     the agent trust `vault=` and silently write to the wrong vault?
   - rename with `alwaysUpdateLinks` off — does the agent notice the hang, or report success
     over dead links?
2. **Fix the harness** (both flaws cost real signal in iteration 1):
   - **Serialise the runs.** All 4 shared one vault, so the rename mutated it under the
     orphans run mid-answer (its count moved 8 → 9).
   - **Keep `eval_metadata.json` out of agent-readable space.** The rename baseline read it
     and saw its own grading rubric; it disclosed this itself, which invalidated that arm.
3. Re-run iteration 2, review in the viewer, iterate.
4. Optionally run the description optimiser (`scripts/run_loop.py`) once the body is settled.
5. Commit the branch and open a PR.

## Housekeeping left open

- **Obsidian is still open on the `Obsidian Sandbox` vault**, not `Zettelkasten` — I switched
  it for testing. Switch back via the vault switcher, or
  `open "obsidian://open?vault=Zettelkasten"`.
- Sandbox fixtures (`Field Notes`, `Weekly Review`, `Inbox/*`, `Archive/Forgotten Idea`) are
  seeded and restored to a clean state; `alwaysUpdateLinks` there is reset to `false`.
  A pristine snapshot plus `restore_vault.sh` / `capture_vault.sh` live in the session
  scratchpad, which will be cleared — reseed from this file's findings if needed.
- Eval viewer server has been stopped.
- `obsidian-vault-workspace/` holds iteration-1 outputs, gradings and `benchmark.json`.
  It is gitignored.
