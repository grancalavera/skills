---
name: workspace
description: Finds a workspace's root, projects, board and worktree names from its `workspace.toml`, and syncs or adds its projects. Use when the user says "sync the workspace" or "add a project", when you start work in a worktree, or when another skill needs a workspace fact.
compatibility: Requires Python 3.11+ and Git.
---

# Workspace

A **workspace** is a directory that holds several Git repositories (its **projects**) and, optionally, one GitHub project board that tracks their work. Its **root** is the nearest directory, walking up from the current one, that holds `workspace.toml`. That file holds every fact about the workspace; the skills hold the process. Its schema and two examples live in [workspace-toml.md](workspace-toml.md); the board's lane roles and who moves cards live in [board.md](board.md).

Layout under the root:

```
<root>/
├── workspace.toml
├── projects/<name>/        main clone of each project, kept clean on its default branch
├── worktrees/<folder>/     one worktree per repo per piece of work (see Worktrees)
└── scratchpad/             git-ignored scratch files and agent answers
```

## Sync and add projects

Run the scripts beside this file from anywhere inside the workspace. Both need Python 3.11+ and Git.

- `scripts/sync` clones each project in `workspace.toml` that `projects/` lacks and fast-forwards each clone to its default branch. It skips and lists any clone it cannot update safely (wrong branch, uncommitted changes, diverged), and any folder in `projects/` that `workspace.toml` lacks. Done when it exits 0; on exit 1, report each listed problem.
- `scripts/add <remote> [name]` checks the remote has the default branch (`main`, or `--branch <name>`), appends `[projects.<name>]` to `workspace.toml` and clones it. The name defaults to the repository name. It leaves committing `workspace.toml` to the user.

## Worktrees

All code changes happen in worktrees under `worktrees/`; the clones in `projects/` stay on their default branch and only serve as the source. One rule names every worktree:

- **Branch**: `<issue-repo>-<number>-<slug>`, where `<issue-repo>` is the project holding the issue, `<number>` its issue number and `<slug>` 2–4 lowercase words. Work with no issue uses just `<slug>`.
- **Folder**: `worktrees/<repo>-<branch>/` for the repo the worktree checks out, shortened to `worktrees/<branch>/` when that repo is the issue's repo. An issue in `ai-toolkit` that also touches `onboarding` gets `worktrees/ai-toolkit-149-capital-markets/` and `worktrees/onboarding-ai-toolkit-149-capital-markets/`, both on branch `ai-toolkit-149-capital-markets`.

Start work, from the root:

```sh
git -C projects/<repo> fetch origin
git -C projects/<repo> worktree add ../../worktrees/<folder> -b <branch> origin/<default-branch>
```

To resume work, reuse the worktree and branch that already exist for the issue; create one only when none does.

The `board-sweep` skill removes a worktree once its PR merges or closes. To finish one by hand, run `git -C projects/<repo> worktree remove ../../worktrees/<folder>`, then `git -C projects/<repo> branch -D <branch>` only after confirming its PR merged or closed: squash merges leave the branch unmerged in Git's eyes. `git worktree remove` refuses when the worktree has uncommitted changes; resolve them rather than forcing it.
