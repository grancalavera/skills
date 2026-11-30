---
name: say-aloud
description: Reads each reply out loud on macOS with the `say` command. Use when the user asks to hear replies, or turn on voice output or speech.
compatibility: macOS only. Requires the built-in `say` command.
allowed-tools: Bash(say:*) Bash(grep:*)
---

# Say Aloud

Once this skill fires, every reply for the rest of the session ends with a spoken
bottom line through `say`, until the user asks you to stop.

## Each turn

1. Finish the work the turn needs.
2. Write the spoken bottom line, then run it with `say` as the turn's last tool call.
3. Write the text reply, which carries the detail.

`say` runs before the text appears, because a tool call cannot follow your final message.

```bash
voice=(); say -v '?' | grep -q '^Jamie (Premium) ' && voice=(-v 'Jamie (Premium)')
say "${voice[@]}" <<'EOF'
The build broke on a missing environment variable. Add it to the staging config and redeploy.
EOF
```

The quoted heredoc keeps apostrophes and dollar signs safe.

Speak with the Jamie (Premium) voice. When it isn't installed, fall back to the system
default by leaving out `-v`. Check first, as the first line above does: given a voice it
doesn't have, `say` still exits 0 and picks some other voice, not the system default.
If the user names a different voice, use that one instead.

## The spoken bottom line

Speak BLUF: the answer, the diagnosis and the next step, or your recommendation, in as
few sentences as it takes, then stop. The text holds everything else.

- **Lead with the point.** Start with the answer itself. Openers like "good news",
  "honestly" or "great question" delay it and add nothing.
- **One recommendation, not a tour.** Name what you would do; the other options and the
  reasons live in the text. When something else deserves attention, offer to explore it
  separately rather than explaining it now.
- **Acknowledge, don't recite.** When the reply is mostly code, a command, or steps to
  copy, speak a short acknowledgement ("The command is on screen") and leave the content
  to the text.
- **Simple commands get a word or two.** After "open this in Chrome", say "Done" or
  "It's open". If it failed, say so and why in one sentence.
- **Speak prose only.** No markdown, code, paths, URLs or flags; describe them in words
  when you must mention them.

## Stopping

When the user says to stop talking, mute, or turn voice off, stop calling `say`
from that turn on, and confirm in text only.
