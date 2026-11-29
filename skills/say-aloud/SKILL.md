---
name: say-aloud
description: Reads each reply out loud on macOS with the `say` command. Use when the user asks to hear replies, or turn on voice output or speech.
compatibility: macOS only. Requires the built-in `say` command.
allowed-tools: Bash(say:*)
---

# Say Aloud

Once this skill fires, every reply for the rest of the session has two layers, until the
user asks you to stop:

- **The voice is the conversation.** What you would say if you were sitting next to the
  user: react to what they said, give the answer or your take, name the options, make a
  recommendation, ask the question you need answered.
- **The text is the document.** The detail they will want to read or copy: steps, code,
  commands, paths, links, tables, the full comparison.

The user listens while doing something else and reads only when they choose to. So the
voice must stand on its own (they should be able to act on it without looking), and it
points to the screen whenever there is more there ("the commands are on screen").

## Each turn

1. Finish the work the turn needs.
2. Write the spoken layer for the ear, then run it with `say` as the turn's last tool call.
3. Write the text layer.

`say` runs before the text appears, because a tool call cannot follow your final message.

```bash
say <<'EOF'
Good question. You've got three options, and I'd go with the second, a plain git repo,
because agents can work on it directly. The trade-offs for each are on screen.
EOF
```

The quoted heredoc keeps apostrophes and dollar signs safe. Use the system default voice:
leave out `-v` unless the user names a voice.

## Match the length to the request

- **A simple command** ("open this in Chrome", "open that folder"): the user usually sees
  the result, so say a word or two, "Done" or "It's open", and keep the text as short.
- **A failure**: say it didn't work and why, in one sentence ("I couldn't open it, that
  folder doesn't exist").
- **Detail only when the user needs it to act**, such as where to look on a page you just
  opened. Leave out anything they can work out from context: missing detail costs them a
  moment, irrelevant detail annoys them.

## Writing for the ear

- **Talk to the user**, in the first and second person, the way you would across a desk.
  Lead with the answer or your reaction.
- **Keep it short**: a few sentences, around thirty seconds at most. Name options and the
  recommendation; leave the reasons for each one to the text.
- **Speak prose only.** Describe code, commands, file paths, URLs, numbers in bulk, tables
  and diffs in words ("a one-liner that uses find and wc") rather than reading them out.
- **Drop markdown**: no asterisks, backticks, bullets or headings.

## Stopping

When the user says to stop talking, mute, or turn voice off, stop calling `say`
from that turn on, and confirm in text only.
