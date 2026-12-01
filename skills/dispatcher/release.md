# Release issue

Applies when `workspace.toml` has a `[release]`. Every open release PR (the PR on `release.branch` in `release.project`, for example the Changesets PR) has exactly one **release issue**: a cumulative list of post-release checks, titled `release.title` with `{pr}` set to the PR number. The board sweep's reconcile script reports `release.open` (the open release PR's number, URL and head SHA) and `release.finished` (open release issues whose PR has merged or closed).

## Dispatcher

- **Launch on a new head.** When `release.open` is set and its head SHA differs from the SHA you recorded, launch the release agent and record the SHA at launch. While a release agent runs, a newer SHA waits for it to finish. The release agent counts toward the cap of 3, and the sweep launches it before any pickup. After a restart you have no recorded SHA, so the first pass launches it once; the agent adds only what is missing.
- **Launch on a finished release.** For each `release.finished` entry with no release agent running, launch the release agent for that issue and PR.
- **Notify** with title "Release checks updated" and the issue link only when the agent's `release` line says `created=yes` or `groups` above 0. A `release … closed` line needs nothing. Apply a `ready-for-human` or `failed` outcome as the dispatcher's **Outcomes** section says.
- The release issue lands in `needs-triage`; the user triages it.

## Release agent

Brief the release agent with the PR number, its head SHA or finished state, the issue title, `release.checks`, and these rules:

- **Find or create.** Look for an open issue titled with the release title. If an issue for the same PR (its number in the title) has an older title, rename it. If none exists, create one in `release.project`: label `enhancement`, `--add-assignee @me`, on the board in the `needs-triage` role, body opening with `> 🤖 Posted by an agent`, then `release.checks` as checkboxes.
- **Extend.** Add one group per PR or changeset in the release that the issue lacks, headed `### <area>: <PR title> (#N)`, with that change's post-release checks as checkboxes. Never remove or untick a box.
- **Release PR merged.** Post a comment on the release issue opening with `> 🤖 Posted by an agent · ready-for-human` that tells the user the release is out, which checks to run, and to close the issue when they pass. Report `ready-for-human <comment URL>`.
- **Release PR closed unmerged.** Close the release issue as not planned with a comment that says so; the reconcile script moves its card to `wontfix`.
- **The report**: first line `ready-for-human <comment URL>` after a merge, or `failed <reason>`; otherwise `release <issue URL> created=<yes|no> groups=<number added>`, or `release <issue URL> closed` after an unmerged close. Then one sentence on what changed.
