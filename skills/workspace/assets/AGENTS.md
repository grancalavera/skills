# {workspace} workspace

This directory holds several Git repositories that share one GitHub project board ([{owner}/{number}]({board_url})).

`CLAUDE.md` is a symlink to this file. Edit `AGENTS.md`.

## Facts and process

`workspace.toml` holds this workspace's facts: every project (its remote, default branch and notes), the board's IDs, and the map from lane roles to the board's Status options. The `workspace` skill holds the process: the `workspace.toml` schema, worktree names, the scripts below, and `board.md` (lane roles, who moves cards, agent outcomes, where questions go, issue and PR conventions). The `dispatch`, `dispatcher` and `board-sweep` skills route tasks to background agents and keep the board current.

Read `workspace.toml` and the `workspace` skill's `board.md` before any work tied to the board.

## Layout

```
{workspace}/
├── AGENTS.md            conventions (this file)
├── CLAUDE.md -> AGENTS.md
├── workspace.toml       projects and board facts
├── mise.toml            tools the skills need: Python, terminal-notifier (gh installed separately)
├── scratchpad/          git-ignored; scratch files, agent answers, board-drift.md
├── projects/<name>/     main clone of each project, kept on its default branch
└── worktrees/<folder>/  one worktree per repo per issue, named by the workspace skill
```

`projects/`, `worktrees/` and `scratchpad/` are git-ignored: if this directory is itself a Git repo, it versions only the conventions and `workspace.toml`.

## Projects

Run these from anywhere inside the workspace. `<skills>` is the directory that holds the `workspace` skill.

- **Add a project**: `<skills>/workspace/scripts/add <owner/repo | remote> [name]`. Give a GitHub repo as `owner/repo`: the script picks SSH or HTTPS from `gh`'s `git_protocol` for github.com. It checks the remote has the default branch (`main`, or `--branch <name>`), appends `[projects.<name>]` to `workspace.toml` and clones it into `projects/<name>`. Add `board = false` to its entry by hand to keep its PRs off the board, and a `description` for anything special about it.
- **Remove a project**: `<skills>/workspace/scripts/remove <name>`. It refuses while the project has worktrees, or its clone has uncommitted changes, stashes, or a branch with no upstream or ahead of it, and lists them; finish or discard that work first. Then it deletes `[projects.<name>]` from `workspace.toml` and the clone. Cards and PRs on the board stay as they are.
- **Sync**: `<skills>/workspace/scripts/sync` clones missing projects and fast-forwards each clone to its default branch.

Commit `workspace.toml` after adding or removing a project, if this directory is a Git repo.

## Board

- Manage it with the GitHub CLI (`gh project …`, `gh issue …`, `gh pr …`). The token needs the `project` scope: `gh auth refresh -s project`.
- Its Status field has one option per lane role, named after it. Never rename or drop a lane: the skills require all eight. After changing lane options on GitHub, rerun `<skills>/workspace/scripts/init`, which reports every ID in `workspace.toml` that no longer matches.

## Dispatcher

Say "dispatch <task>" in any session. Run `mise trust && mise install` once in the workspace root; the dispatcher skill's **Notify** section gives the one-time macOS setup for terminal-notifier. To launch the dispatcher by hand, open a new terminal at the workspace root and run:

```sh
DISPATCHER_SESSION=1 claude -n dispatcher-{workspace} 'be the dispatcher'
```

To run it in an existing Docker sandbox instead, run this on the host, not inside a sandbox (`<sandbox>` is the sandbox's name, from `sbx ls`):

```sh
sbx run --name <sandbox> -e DISPATCHER_SESSION=1 -- -n dispatcher-{workspace} 'be the dispatcher'
```

Inside the sandbox, macOS notifications do not show and the host's `gh` login is absent.
