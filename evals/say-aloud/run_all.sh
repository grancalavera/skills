#!/usr/bin/env bash
# Run every say-aloud eval against two versions of the skill, in parallel, then grade.
#
# Usage: run_all.sh <iteration_dir> <new_skill_dir> [old_skill_dir]
#   new_skill_dir  the version under test (usually skills/say-aloud)
#   old_skill_dir  optional baseline, e.g. a copy of the previous version
#
# Each run is a fresh headless `claude -p` session with the fake `say` on PATH,
# so nothing plays aloud. Results land in
#   <iteration_dir>/eval-<id>-<name>/<config>/run-1/outputs/{transcript.md,turns.json}
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
it="$1"; new="$2"; old="${3:-}"
evals="$here/evals.json"

configs=("new_skill:$new")
[ -n "$old" ] && configs+=("old_skill:$old")

for row in $(jq -r '.evals[] | "\(.id):\(.name)"' "$evals"); do
  id="${row%%:*}"; name="${row#*:}"
  dir="$it/eval-$id-$name"
  mkdir -p "$dir"
  jq --argjson id "$id" '.evals[] | select(.id == $id) | {eval_id: .id, eval_name: .name, prompt: (.turns | join("\n\n---\n\n")), assertions: []}' "$evals" > "$dir/eval_metadata.json"
  for c in "${configs[@]}"; do
    cfg="${c%%:*}"; skill="${c#*:}"
    run="$dir/$cfg/run-1"; mkdir -p "$run"
    python3 "$here/run_eval.py" "$evals" "$id" "$skill" "$run" > "$run/run.log" 2>&1 &
  done
done
wait
python3 "$here/grade.py" "$evals" "$it"
