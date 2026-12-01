# dispatcher

Starts `dispatcher-<workspace>`, a long-lived router session that hands every task to a background sub-agent, claims board cards, applies agent outcomes and runs the `board-sweep` skill every 5 minutes. Workspace facts come from `workspace.toml` (see the `workspace` skill).

## Workflow

```mermaid
stateDiagram-v2
    [*] --> CheckMarker: skill invoked
    CheckMarker --> Router: DISPATCHER_SESSION=1, no parent session
    CheckMarker --> DoTask: DISPATCHER_SESSION=1, sub-agent
    CheckMarker --> CheckRunning: marker unset
    DoTask --> [*]

    CheckRunning --> AlreadyRunning: dispatcher-<workspace> in ListAgents
    CheckRunning --> AskLaunch: not running
    AlreadyRunning --> [*]: "Dispatcher already running."
    AskLaunch --> Ghostty: window or split
    AskLaunch --> ManualSteps: user launches it
    Ghostty --> [*]: script exits 0, "Dispatcher started."
    Ghostty --> ManualSteps: script fails
    ManualSteps --> [*]

    state Router {
        [*] --> FirstSweep: board in workspace.toml
        [*] --> Waiting: no board
        FirstSweep --> Waiting: /board-sweep, then /loop 5m /board-sweep
        Waiting --> Claim: task arrives
        Waiting --> Status: status request
        Status --> Waiting: answer from in-flight list
        Claim --> Launch: card moved to in-progress, assigned to user
        Claim --> Waiting: card held by someone else, tell user
        Launch --> Waiting: background sub-agent tracked
        Waiting --> Outcome: sub-agent reports
        Outcome --> Waiting: move card, notify user
    }
```
