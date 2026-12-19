# workspace.toml

One file at the workspace root holds every fact the `workspace`, `dispatch`, `dispatcher` and `board-sweep` skills need. Keys use kebab-case. Only `[projects.*]` is required; a workspace with no board omits `[board]`.

| Key | Required | Meaning |
| --- | -------- | ------- |
| `[projects.<name>]` | yes, one per repo | A project. `<name>` is its folder under `projects/` and the `<repo>` part of worktree names. |
| `projects.<name>.remote` | yes | Git remote URL. A GitHub remote (`git@github.com:owner/repo.git` or `https://github.com/owner/repo`) puts the repo's PRs on the board. |
| `projects.<name>.branch` | no, default `main` | Default branch: the base for worktrees and for `sync`. |
| `projects.<name>.board` | no, default `true` | `false` keeps the repo's PRs off the board, for a repo another board tracks (a personal repo in a team workspace). |
| `projects.<name>.description` | no | One line on what the repo holds and any rule special to it (a personal account, a different commit email). |
| `[board]` | no | The GitHub Projects (v2) board that tracks the work. |
| `board.owner` | with `[board]` | Organization or user login that owns the board. |
| `board.number` | with `[board]` | Project number, as in its URL. |
| `board.project-id` | with `[board]` | Project node ID (`PVT_…`): `gh project view <number> --owner <owner> --format json --jq .id`. |
| `board.status-field-id` | with `[board]` | Status field ID (`PVTSSF_…`): `gh project field-list <number> --owner <owner> --format json`. |
| `[board.lanes]` | with `[board]` | Maps every lane role in [board.md](board.md) to its own Status option ID. All eight roles are required, each with a distinct option; the reconcile script refuses a file that lacks one. |

## Building the board

The skills assume a board whose Status field has one option per lane role, named exactly after the role.

**The quick way:** from the workspace root, run the `workspace` skill's `scripts/create-board <owner> [title]` (the title defaults to the directory's name). It creates a new board with the eight lanes in order and prints the `init` command to run next; it refuses when the owner already has a board with that title. Then do step 4 below. It never edits an existing board, so use the manual steps to fit one you already have.

To set one up by hand:

1. **Create or pick a GitHub Projects (v2) board** owned by the user or organization that owns the repos: `gh project create --owner <owner> --title "<title>"`. The `gh` token needs the `project` scope (`gh auth refresh -s project`).
2. **Give its Status field the eight lanes**, in this order, named exactly: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `in-progress`, `in-review`, `done`, `wontfix`. Rename or add options in the board's settings, or with the GraphQL `updateProjectV2Field` mutation. Pass each existing option's `id` in that mutation: an option sent without its `id` is new, and every item in a dropped option loses its Status.
3. **Keep one option per role.** No two roles share an option, and the board has no option without a role.
4. **Point the board's built-in workflows at the role lanes.** "Item closed" and "Pull request merged" set `done`, or stay off: the reconcile script makes the terminal moves to `done` and `wontfix` itself, and moves a not-planned closure out of `done` on its next pass.
5. **Run the `workspace` skill's `scripts/init <owner> <number>`** from the workspace root. It checks the lanes and writes `[board]` with every ID. To write the file by hand instead, copy the template below and fill in the IDs as its steps say.

## Template

Replace every `<…>` placeholder. Add one `[projects.<name>]` per repo.

```toml
[projects.<name>]
remote = "git@github.com:<owner>/<repo>.git"

[board]
owner = "<owner>"
number = <number>
project-id = "<PVT_…>"
status-field-id = "<PVTSSF_…>"

[board.lanes]
needs-triage = "<option id>"
needs-info = "<option id>"
ready-for-agent = "<option id>"
ready-for-human = "<option id>"
in-progress = "<option id>"
in-review = "<option id>"
done = "<option id>"
wontfix = "<option id>"
```

Fill in the IDs:

1. `owner` and `number` come from the board's URL: `github.com/orgs/<owner>/projects/<number>` or `github.com/users/<owner>/projects/<number>`.
2. `project-id`: `gh project view <number> --owner <owner> --format json --jq .id`.
3. `status-field-id` and every lane's option ID: `gh project field-list <number> --owner <owner> --format json --jq '.fields[] | select(.name == "Status") | {id, options}'`. The `id` is `status-field-id`; each option's `name` is a role, and its `id` goes on that role's line.
4. Check the result: run the `board-sweep` skill's `scripts/reconcile --dry-run` from the workspace root. It exits 1 and names the problem when a role is missing or two roles share an option.
