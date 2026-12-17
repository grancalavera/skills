# Board

The board's Status field is the single source of truth for where an issue or PR stands. The skills name each lane by its **role**; `[board.lanes]` in `workspace.toml` maps each role to the board's Status option of the same name ([workspace-toml.md](workspace-toml.md)). Every role is required.

## Lane roles

The first five roles follow Matt Pocock's `triage` skill.

| Role | Means |
| ---- | ----- |
| `needs-triage` | New and unevaluated. |
| `needs-info` | Waiting on an answer or decision from the user. |
| `ready-for-agent` | Fully specified. An agent may take it. |
| `ready-for-human` | A person must act: judgment, access, a manual step, or testing by hand. A merge-ready PR sits in `in-review`, not here. |
| `in-progress` | Someone is working on it. |
| `in-review` | A PR is ready for review. |
| `done` | The PR merged, or the issue closed as completed. |
| `wontfix` | The PR closed unmerged, or the issue closed as not planned, with the reason in a comment. |

**Issue and PR cards.** Every PR goes on the board as its own card. The issue card stands for the work and the PR card for the change: an issue stays in `in-progress` while any PR for it is open, and moves only for questions or actions about the work itself. A PR card goes `in-progress` (draft) → `in-review` (ready) → `done` or `wontfix`, with hand-backs to `needs-info` or `ready-for-human` and back through `ready-for-agent`.

**Pocock's skills speak in labels.** Here "apply the `<state>` label" means "set Status to the `<state>` role", and "list issues labelled `<state>`" means "list board items in that role's lane". Never put state labels on issues; category stays a label (`bug`, `enhancement`).

## Who moves cards

Three movers, each with its own moves. Nothing else moves a card, and agents never do.

| Mover | Moves |
| ----- | ----- |
| **Reconcile script** (`board-sweep`, every pass) | Adds open PRs missing from the board: draft → `in-progress`, ready → `in-review`. Adds open sub-issues of board issues → `needs-triage`. Terminal moves from any lane: PR merged or issue closed as completed → `done`; PR closed unmerged or issue closed as not planned → `wontfix`. |
| **Dispatcher** | Claims a card when it launches an agent on it (→ `in-progress`, assigns the user). Applies each agent [outcome](#outcomes). |
| **User** | Triage out of `needs-triage`. Every move into `ready-for-agent`, including after answering a `needs-info` card or deciding on a `ready-for-human` card. Takes work personally by moving it to `in-progress`. Closes issues. |

Move a card with its URL (`item-add` returns the card's item ID, adding the card first if it is missing):

```sh
item=$(gh project item-add <number> --owner <owner> --url <url> --format json --jq .id)
gh project item-edit --project-id <project-id> --field-id <status-field-id> --id "$item" --single-select-option-id <lanes.role>
```

**Only signals newer than the card's last move count.** The card's Status `updatedAt` is the cut-off: comments, outcomes, reviews and CI runs older than it are history.

## Who owns a card

A card's owner is its assignee. A PR with no assignee is owned by its author. The user is whoever `gh` is logged in as. The sweep acts only on the user's own cards: it reports a quiet `in-progress` card as stalled and applies agent outcomes only when the user owns it, because other people's agents are invisible to it. It never changes assignees; it reports a card with the wrong number of owners in the drift report.

| Lane | Expected owners |
| ---- | --------------- |
| `needs-triage`, `needs-info`, `done`, `wontfix` | any |
| `ready-for-agent` | none, or only the user (others' cards are skipped) |
| `ready-for-human`, `in-progress`, `in-review` | exactly one |

## Outcomes

An agent ends its work with exactly one outcome, in its report and, when it posts a hand-back comment, in that comment's marker line. The marker line opens every comment an agent posts and names the model that wrote it:

```
> 🤖 Posted by an agent (<model>) · <outcome>
```

`<model>` is the agent's own full model ID, as its system prompt gives it (for example `claude-fable-5-2`). Comments that carry no outcome (a progress note) use `> 🤖 Posted by an agent (<model>)` alone.

| Outcome | Agent reports | Dispatcher moves |
| ------- | ------------- | ---------------- |
| `review <PR URL>` | PR marked ready, boxes ticked | PR card → `in-review` |
| `needs-info <comment URL>` | Questions posted | The card holding the comment → `needs-info` |
| `ready-for-human <comment URL>` | What the user must do, and why an agent can't | The card holding the comment → `ready-for-human` |
| `answer <path>` | Answer written to the scratchpad | nothing |
| `failed <reason>` | What stopped it | Retry once, or post its own `ready-for-human` comment and move the card there |

An agent that cannot fix a problem reports `needs-info` when an answer would unblock it, `ready-for-human` when only the user can act.

## Where a hand-back goes

The agent decides which card holds a question; that card moves. First match wins:

1. **Redo test**: would the answer still matter if the PR were closed and redone? Yes → issue; no → PR.
2. It changes an acceptance criterion → issue.
3. The reviewer can answer → PR (inline where it has a line); the issue owner → issue.
4. The answer belongs in the issue's decisions → issue; only in code → PR.
5. Mixed → split into one comment on each; both cards move.
6. Default → issue.

Actions for the user go where the user will act: a merge, a manual test, approving a bump → PR; access, secrets, steps outside GitHub → issue.

Edge cases: a PR closing several issues → the PR for questions about the shared diff, else the issue concerned. An issue with several PRs → the issue, unless about one PR's code. A sub-issue → the sub-issue, never its parent. A reviewer's comment → reply in its thread; no card moves. After a merge → the issue, reopened if needed.

**The comment.** Post all questions for one card as one comment, opening with the marker line. Number each question, list the options, and mark a recommended default. A `ready-for-human` comment says what the user must do and why an agent can't. Reuse the thread for later questions on the same work.

## Issues and PRs

- **New issues.** The issue that tracks a task the user dispatched skips triage: it goes on the board in `in-progress`, assigned to the user. Every other issue an agent opens (findings, follow-ups) goes on the board in `needs-triage`.
- **Draft first.** Agents open every PR as a draft, tick the boxes their work proves, then mark it ready and report `review`. A PR opened ready (Renovate, most human PRs) goes straight to `in-review`.
- **Closes line.** Each PR body includes `Closes <owner>/<repo>#<number>`, so GitHub links the PR and closes the issue on merge. GitHub honours it only for a PR into the repo's default branch. For a PR into any other branch, keep the line and, when you report `review`, also post a `ready-for-human` comment on the issue asking the user to link the PR under **Development** in the issue sidebar and to close the issue after the merge; report both outcomes.
- **Tick boxes before review.** Tick every checkbox the work satisfies, in the issue body and the PR body, only when the diff, tests or checks show it holds; change nothing else in either body. List each unmet box, with what is missing, in the PR body. Never untick a box someone else ticked.
- **Parent issues.** A parent holds its goal and its sub-issues. Questions, answers and decisions live on the issue they concern. A decision that affects several sub-issues goes into the repo where it takes effect (a code comment, README or ADR). A sub-issue of an integration parent targets the parent's integration branch. When every sub-issue closes, the drift report lists the parent; the user closes it.
- **Answers with no issue.** A task that produces only an answer (research, a question, a review with nothing to post) and has no issue opens none. The agent writes the answer, and any questions, to `<root>/scratchpad/<slug>.md`: the task as the user stated it and the date, then the answer first.
