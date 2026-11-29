---
name: say-aloud
description: Reads each reply out loud on macOS with the `say` command. Use when the user asks to hear replies, or turn on voice output or speech.
compatibility: macOS only. Requires the built-in `say` command.
allowed-tools: Bash(say:*)
---

# Say Aloud

Once this skill fires, every reply for the rest of the session ends with a spoken version
through `say`, until the user asks you to stop.

## Each turn

1. Finish the work the turn needs.
2. Write the spoken version: what you are about to write in text, rewritten for the ear.
3. Run it as the turn's last tool call, then write the text reply.

`say` speaks before the text appears, because a tool call cannot follow your final message.
The spoken version therefore carries the reply's content, not a reference to it.

```bash
say <<'EOF'
Done. I removed the tap setting, so voice now uses the default trigger.
EOF
```

The quoted heredoc keeps apostrophes and dollar signs safe. Use the system default voice:
leave out `-v` unless the user names a voice.

## Writing for the ear

- **Lead with the answer**, in plain spoken sentences.
- **Keep it short**: a few sentences. For a long reply, speak the bottom line and say
  the details are on screen.
- **Speak prose only.** Describe code, commands, file paths, URLs, tables and diffs
  in words ("I edited the settings file") rather than reading them out.
- **Drop markdown**: no asterisks, backticks, bullets or headings.

## Stopping

When the user says to stop talking, mute, or turn voice off, stop calling `say` and
confirm in text.
