# dispatch

Sends a task verbatim to the workspace's long-running `dispatcher-<workspace>` session so this session stays free. Results reach the user through notifications and the board, never through this session.

## Workflow

```mermaid
stateDiagram-v2
    [*] --> Send: user says "dispatch ..."
    Send: SendMessage to dispatcher-<workspace>, verbatim
    Send --> Dispatched: send succeeds
    Send --> NotRunning: send fails or dispatcher missing
    Dispatched --> [*]: reply "Dispatched."
    NotRunning --> StartDispatcher: "Start a dispatcher" (dispatcher skill)
    StartDispatcher --> Send: dispatcher shows in ListAgents
    StartDispatcher --> [*]: user launches it later
```
