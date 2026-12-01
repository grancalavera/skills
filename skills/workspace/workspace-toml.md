# workspace.toml

One file at the workspace root holds every fact the `workspace`, `dispatch`, `dispatcher` and `board-sweep` skills need. Keys use kebab-case. Only `[projects.*]` is required; a workspace with no board omits `[board]`, and one with no release PR omits `[release]`.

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
| `[board.lanes]` | with `[board]` | Maps each lane role in [board.md](board.md) to a Status option ID, from the same `field-list` output. Two roles may share one option. A role left out means every move into it is skipped. |
| `[release]` | no | A long-lived release PR (Changesets, release-please) whose post-release checks the dispatcher tracks in one issue. |
| `release.project` | with `[release]` | Project that holds the release PR. |
| `release.branch` | with `[release]` | Head branch of the release PR, for example `changeset-release/main`. |
| `release.title` | with `[release]` | Title of the post-release checks issue; `{pr}` stands for the release PR number. |
| `release.checks` | with `[release]` | Checks every release needs, one string each; they open the issue as checkboxes. |

## Example: team board with every lane

```toml
[projects.ai-toolkit]
remote = "git@github.com:weareadaptive/ai-toolkit.git"
description = "Claude plugins, skills, and the SBX sandbox kits"

[projects.onboarding]
remote = "git@github.com:weareadaptive/onboarding.git"

[board]
owner = "weareadaptive"
number = 16
project-id = "PVT_kwDOBWwM5M4BsCDo"
status-field-id = "PVTSSF_lADOBWwM5M4BsCDozhqSAbM"

[board.lanes]
needs-triage = "f75ad846"
needs-info = "44db3c2e"
ready-for-agent = "61e4505c"
ready-for-human = "f7f29e70"
in-progress = "47fc9ee4"
in-review = "df73e18b"
done = "98236657"
wontfix = "269cbf7e"

[release]
project = "ai-toolkit"
branch = "changeset-release/main"
title = "Marketplace release (#{pr}): post-release checks"
checks = [
  "marketplace.json `source.path` and `ref` are correct in the Renovate bump PR",
  "Plugin install works for every plugin",
]
```

## Example: personal board with shared lanes and no wontfix

The board's own lanes are Triage, Blocked on me, Ready, In progress, In review and Done. `needs-info` and `ready-for-human` share "Blocked on me". With no `wontfix`, an issue closed as not planned or a PR closed unmerged keeps whatever lane it sits in (the board's "Item closed" workflow moves it to Done).

```toml
[projects.skills]
remote = "git@github.com:grancalavera/skills.git"

[projects.tts-poc]
remote = "git@github.com:grancalavera/tts-poc.git"

[board]
owner = "grancalavera"
number = 3
project-id = "PVT_kwHOAASX5s4Brn0Z"
status-field-id = "PVTSSF_lAHOAASX5s4Brn0Zzhp5rtM"

[board.lanes]
needs-triage = "36f54aef"     # Triage
needs-info = "f7947263"       # Blocked on me
ready-for-human = "f7947263"  # Blocked on me
ready-for-agent = "a69e1ae2"  # Ready
in-progress = "a76715ae"      # In progress
in-review = "a5c2d9e5"        # In review
done = "98236657"             # Done
```
