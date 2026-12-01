---
name: board-sweep
description: One pass of the dispatcher's board sweep, which reconciles the board, applies agent outcomes, starts agents on `ready-for-agent` items and keeps the release issue current. The dispatcher runs it on a timer with `/loop 5m /board-sweep`.
compatibility: Requires Python 3.11+, Git and the GitHub CLI (`gh`).
---

# Board sweep

One pass keeps the board in step with GitHub and fills free agent slots. Only the dispatcher session runs it, and only in a workspace whose `workspace.toml` has a `[board]`. Lane roles, movers and outcomes are in the `workspace` skill's [board.md](../workspace/board.md); claims, briefs and notifications are in the [dispatcher](../dispatcher/SKILL.md) skill.

## Steps

1. **Reconcile.** From the workspace root, run the script beside this file in the foreground with a 120000 ms Bash timeout, passing the issue or PR URL of every task in your in-flight list:

   ```bash
   <this skill's dir>/scripts/reconcile --in-flight <url> --in-flight <url> ...
   ```

   It adds missing PRs and sub-issues to the board, makes terminal moves, removes worktrees whose PR merged or closed, rewrites the drift report, and prints one JSON object (keys below). It never moves a card into or out of `needs-info`, `ready-for-human` or `ready-for-agent`.
   - **Exit 0**: go on with its JSON.
   - **Exit 1** (bad `workspace.toml`, no `gh`) or **exit 2** (GitHub failed or timed out), or the Bash timeout: skip steps 2–4 this pass. [Notify](../dispatcher/SKILL.md#notify) the user with title "Board sweep failed" and the script's stderr, on the first failing pass only; stay silent until a pass succeeds again.
2. **Apply outcomes.** For each entry in `outcomes` (an agent's marker comment on an `in-progress` card with no running agent), apply it as the dispatcher's [Outcomes](../dispatcher/SKILL.md#outcomes) section describes, and notify.
3. **Release.** When `release` is not null, follow the dispatcher's [release.md](../dispatcher/release.md) with `release.open` and `release.finished`.
4. **Pick up.** Free slots = 3 minus the agents doing work in your in-flight list, the release agent included. Take entries from the top of `eligible`, up to the free slots; board order is priority. The script has already dropped items that are blocked, assigned to someone else, or in flight. For each, [claim](../dispatcher/SKILL.md#claim) the card and launch an agent with the dispatcher's [brief](../dispatcher/brief.md), marked as resumed work when the card has comments from an earlier agent.
5. **Report.** When `drift.changed` is true and `drift.lines` is not empty, notify: title "Board drift", the first line as the message, the file path as the link. Log one line in the dispatcher session for any pass that added, moved, removed, claimed or launched anything; a pass that changed nothing ends silently.

The pass is done when every outcome is applied, the release step is handled, and every free slot holds an eligible item or `eligible` has none left.

## The script's JSON

| Key | Holds |
| --- | ----- |
| `added` | Cards added: PRs (draft → `in-progress`, ready → `in-review`) and sub-issues (→ `needs-triage`). |
| `moved` | Terminal moves made, with `from`, `to` and `reason`. |
| `eligible` | Open `ready-for-agent` issues and PRs, in board order: `url`, `type`, `title`, `moved_at` (the card's last move). |
| `outcomes` | `url`, `outcome`, `comment` and `at` for each marker outcome newer than its card's last move. |
| `release` | `open`: the release PR's `number`, `url` and `head_sha`, or null. `finished`: open release issues whose PR has merged or closed, with `issue`, `pr` and `state`. Null when `workspace.toml` has no `[release]`. |
| `worktrees_removed` | Worktrees removed, with their branch and PR. |
| `drift` | `file`, `changed` and `lines` of `<root>/scratchpad/board-drift.md`. |

`--dry-run` reports the same JSON and changes nothing: no board writes, no worktree removal, no drift file.

## Drift

Drift is expected, and the report lists it instead of fixing it. Each line names a card or worktree whose facts and lane disagree, with one line of evidence: an `in-progress` card with no running agent and no activity for 2 hours, a `needs-info` or `ready-for-human` card with a reply newer than the hand-back (waiting for the user to move it to `ready-for-agent`), an `in-review` PR with changes requested or failed checks since its move, a `ready-for-agent` item assigned to someone else or still a draft, a parent whose sub-issues have all closed, and a worktree with no PR, unpushed commits, or one `git worktree remove` refused. The user acts on it; the sweep moves nothing listed there.
