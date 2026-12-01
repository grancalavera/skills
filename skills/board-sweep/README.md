# board-sweep

One pass of the dispatcher's board sweep, run every 5 minutes with `/loop 5m /board-sweep`. The stateless `scripts/reconcile` (Python 3.11+, stdlib only, shells out to `gh`) reads `workspace.toml`, keeps the board in step with GitHub, removes finished worktrees, writes `scratchpad/board-drift.md`, and prints JSON the dispatcher acts on.

## Workflow

```mermaid
stateDiagram-v2
    [*] --> Reconcile: timer fires
    Reconcile: scripts/reconcile --in-flight ...
    Reconcile --> Failed: exit 1 or 2, or timeout
    Failed --> [*]: notify once, skip pickups
    Reconcile --> Outcomes: exit 0
    Outcomes: apply marker outcomes on unheld in-progress cards
    Outcomes --> Release
    Release: launch release agent on a new head SHA or finished release
    Release --> PickUp
    PickUp: claim and launch eligible ready-for-agent items, up to 3 agents
    PickUp --> Report
    Report: notify on changed drift, log any change
    Report --> [*]
```
