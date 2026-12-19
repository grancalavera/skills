---
name: workspace
description: Sets up a workspace around a GitHub board, creating a new board when the user asks, finds its root, projects, board and worktree names from its `workspace.toml`, and syncs, adds or removes its projects. Use when the user says "set up a workspace", "sync the workspace", "add a project" or "remove a project", when you start work in a worktree, or when another skill needs a workspace fact.
compatibility: Requires Python 3.11+ and Git; setup, and `scripts/add` with `owner/repo`, also need the GitHub CLI (`gh`).
---

# Workspace

A **workspace** is a directory that holds several Git repositories (its **projects**) and, optionally, one GitHub project board that tracks their work. Its **root** is the nearest directory, walking up from the current one, that holds `workspace.toml`. That file holds every fact about the workspace; the skills hold the process. Its schema, the board's requirements and a template live in [workspace-toml.md](workspace-toml.md); the board's lane roles and who moves cards live in [board.md](board.md).

Layout under the root:

```
<root>/
├── AGENTS.md              the workspace's conventions
├── CLAUDE.md -> AGENTS.md
├── workspace.toml
├── mise.toml              tools the skills need
├── projects/<name>/        main clone of each project, kept clean on its default branch
├── worktrees/<folder>/     one worktree per repo per piece of work (see Worktrees)
└── scratchpad/             git-ignored scratch files and agent answers
```

## Set up

Setup needs a GitHub board with a Status option named after each lane role ([workspace-toml.md](workspace-toml.md#building-the-board)). The user names the board: its owner and number, or its URL (`https://github.com/orgs/<owner>/projects/<number>`, or `/users/<owner>/…`). If they have not, ask which board to use and offer to create a new one, then stop until they answer. Never search for a board or pick an existing one yourself, even one whose lanes fit.

If the user wants a new board, ask only for its **owner**: the organization or user that owns the workspace's repos. Don't guess it. The **title** defaults to the workspace directory's name; pass another only if the user asks for one. From the directory that becomes the root, run:

```bash
<this skill's dir>/scripts/create-board <owner> [title]
```

It checks that `gh` has the `project` scope, refuses when the owner already has a board with that title, creates the board, gives its Status field the eight lanes in board order, and prints the board's URL, its number and the `init` command to run next. It only ever creates a board; it never edits an existing one. On exit 1, report its message.

With the board's owner and number, from the directory that becomes the root, run:

```bash
<this skill's dir>/scripts/init <owner> <number>
```

It checks that `gh` has the `project` scope and that the board has all eight lanes, and never creates a board or changes its lanes. Then it creates whatever is missing: `workspace.toml` with `[board]` and `[board.lanes]` filled in, `projects/`, `worktrees/`, `scratchpad/`, `.gitignore` lines that ignore those three folders, `AGENTS.md` from [assets/AGENTS.md](assets/AGENTS.md) (the workspace's conventions: layout, facts and process, adding and removing projects, the board, the dispatcher), a `CLAUDE.md` symlink to it, and `mise.toml` with Python. It needs Git and `gh` on the path already, logged in; `mise.toml` names `gh` in a comment but doesn't pin it, because mise's `gh` install fails its signature check, and prints the step it cannot do: `mise trust && mise install`. When a lane is missing, it names it and stops without writing anything. Rerun it, with or without the arguments, to check an existing workspace: it reports any `[board]` value that differs from GitHub and leaves `workspace.toml` unchanged, never overwrites `AGENTS.md` or `mise.toml`, reports tools `mise.toml` lacks, and reports a `CLAUDE.md` that is not a symlink to it. Done when it exits 0; on exit 1, report each listed problem. Then add each repo with `scripts/add`.

## Sync, add and remove projects

Run the scripts beside this file from anywhere inside the workspace. All need Python 3.11+ and Git.

- `scripts/sync` clones each project in `workspace.toml` that `projects/` lacks and fast-forwards each clone to its default branch. It skips and lists any clone it cannot update safely (wrong branch, uncommitted changes, diverged), and any folder in `projects/` that `workspace.toml` lacks. Done when it exits 0; on exit 1, report each listed problem.
- `scripts/add <owner/repo | remote> [name]` takes a GitHub repo as `owner/repo` or any remote Git accepts. For `owner/repo` it builds the github.com URL with the protocol from `gh config get git_protocol -h github.com`, so prefer the shorthand for GitHub repos. It checks the remote has the default branch (`main`, or `--branch <name>`), appends `[projects.<name>]` to `workspace.toml` and clones it. The name defaults to the repository name. It leaves committing `workspace.toml` to the user.
- `scripts/remove <name>` refuses, listing what it found, while the project has worktrees (registered, or folders under `worktrees/` tied to its clone), or its clone has uncommitted changes, stashes, or a local branch with no upstream or ahead of it. It also refuses a name `add` would reject (letters, digits, `-` and `_` only; both scripts read the rule from `scripts/project_name.py`) and a `projects/<name>` that is a symlink or resolves outside `projects/`. Otherwise it deletes `[projects.<name>]` from `workspace.toml` and the clone. Never delete a clone by hand to get around a refusal; report the list.

## Worktrees

All code changes happen in worktrees under `worktrees/`; the clones in `projects/` stay on their default branch and only serve as the source. One rule names every worktree:

- **Branch**: `<issue-repo>-<number>-<slug>`, where `<issue-repo>` is the project holding the issue, `<number>` its issue number and `<slug>` 2–4 lowercase words. Work with no issue uses just `<slug>`.
- **Folder**: `worktrees/<repo>-<branch>/` for the repo the worktree checks out, shortened to `worktrees/<branch>/` when that repo is the issue's repo. An issue in `api` that also touches `web` gets `worktrees/api-42-login-flow/` and `worktrees/web-api-42-login-flow/`, both on branch `api-42-login-flow`.

Start work, from the root:

```sh
git -C projects/<repo> fetch origin
git -C projects/<repo> worktree add ../../worktrees/<folder> -b <branch> origin/<default-branch>
```

To resume work, reuse the worktree and branch that already exist for the issue; create one only when none does.

The `board-sweep` skill removes a worktree once its PR merges or closes. To finish one by hand, run `git -C projects/<repo> worktree remove ../../worktrees/<folder>`, then `git -C projects/<repo> branch -D <branch>` only after confirming its PR merged or closed: squash merges leave the branch unmerged in Git's eyes. `git worktree remove` refuses when the worktree has uncommitted changes; resolve them rather than forcing it.
