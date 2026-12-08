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
    NotRunning --> [*]: reply with the launch commands, user runs one and dispatches again
```
