#!/bin/sh
# Opens a new Ghostty window, or a split next to the focused terminal, and starts
# the workspace dispatcher in it, in the workspace root.
# DISPATCHER_SESSION=1 marks the new session as the dispatcher; the skill checks it.
# The session is named dispatcher-<workspace>, after the workspace root directory.
# Usage: open-ghostty.sh [window|left|right|up|down|top|bottom] <workspace-root>
# Needs Ghostty 1.3+ on macOS (AppleScript); a split also needs this shell to run inside Ghostty.
set -eu

usage="usage: $0 [window|left|right|up|down|top|bottom] <workspace-root>"
case "${1:-}" in
  window|left|right|up|down) target="$1"; shift ;;
  top) target=up; shift ;;
  bottom) target=down; shift ;;
  *) target=window ;;
esac
[ $# -eq 1 ] || { echo "$usage" >&2; exit 2; }
directory="$(cd "$1" && pwd)"
name="dispatcher-$(basename "$directory")"

if ! open -Ra Ghostty 2>/dev/null; then
  echo "Ghostty is not installed" >&2
  exit 3
fi
if [ "$target" != window ] && [ "${TERM_PROGRAM:-}" != ghostty ]; then
  echo "a split needs this session to run inside Ghostty; open a window instead" >&2
  exit 3
fi

osascript - "$target" "$directory" "$name" <<'APPLESCRIPT'
on run argv
  set target to item 1 of argv
  set workDir to item 2 of argv
  set sessionName to item 3 of argv
  tell application "Ghostty"
    set cfg to new surface configuration
    set initial working directory of cfg to workDir
    set initial input of cfg to "DISPATCHER_SESSION=1 claude -n " & sessionName & " 'be the dispatcher'" & linefeed
    if target is "window" then
      new window with configuration cfg
    else
      set currentTerm to focused terminal of selected tab of front window
      if target is "left" then
        split currentTerm direction left with configuration cfg
      else if target is "right" then
        split currentTerm direction right with configuration cfg
      else if target is "up" then
        split currentTerm direction up with configuration cfg
      else
        split currentTerm direction down with configuration cfg
      end if
    end if
  end tell
end run
APPLESCRIPT
