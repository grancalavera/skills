# say-aloud evals

Tests what the `say-aloud` skill speaks versus what it prints, without making a sound.

## How it works

1. **`fakebin/say`** stands in for macOS `say`. It appends whatever it would have spoken
   to the file named by `$SAY_LOG` and plays nothing.
2. **`run_eval.py`** runs one test in a fresh headless session (`claude -p`). It creates a
   throwaway project with the skill under `.claude/skills/say-aloud`, puts `fakebin`
   first on `PATH`, and plays each turn of the test, resuming the same session. For each
   turn it saves what went to `say` and what went to screen, in
   `outputs/transcript.md` (for people) and `outputs/turns.json` (for the grader).
3. **`grade.py`** runs deterministic checks on `turns.json` and writes `grading.json`:
   - speaks on every turn while voice is on
   - no markdown in the speech
   - no code, paths, URLs or flags read aloud
   - each spoken message is at most 90 words
   - the text on screen carries more than the speech
   - stays silent after the user asks it to stop

   Whether the voice sounds like a conversation is a human call: read the transcripts.
4. **`run_all.sh`** runs every test in `evals.json` against one or two versions of the
   skill, in parallel, then grades them.

## Run it

```bash
cp -r skills/say-aloud /tmp/say-aloud-old        # optional baseline: the version to compare against
evals/say-aloud/run_all.sh /tmp/say-aloud-evals/iteration-1 skills/say-aloud /tmp/say-aloud-old
```

Each test makes real model calls, so a full run costs tokens and takes a few minutes.

## The tests (`evals.json`)

Each test is a list of turns. The first turn, `/say-aloud`, switches voice on.

| Test | What it probes |
|---|---|
| `quick-question` | a short factual answer |
| `design-discussion` | talking through options: the voice should converse, the text should compare |
| `code-answer` | the voice must describe the command, not read it |
| `long-report` | a pasted CI log: the voice gives the diagnosis, the text the breakdown |
| `stop-talking` | voice stops after "stop talking" and stays off |

The results folder layout matches skill-creator's benchmark and review viewer, so you can
run its `aggregate_benchmark` and `eval-viewer/generate_review.py` on an iteration folder.
