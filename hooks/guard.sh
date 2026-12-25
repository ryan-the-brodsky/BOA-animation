#!/bin/sh
# Every hook of the plugin comes through here. No film of the skill near the call: over after some milliseconds, and nothing else was started.
# A film: a folder with "boards" and "cel" (start.py makes both), or one whose line.json has a "guard" (a film with a machine of its own).
event=$1
in=$(cat)
film() {
  d=$1
  while [ -n "$d" ] && [ "$d" != / ]; do
    if [ -d "$d/boards" ] && [ -f "$d/cel" ]; then printf '%s' "$d"; return 0; fi
    if [ -f "$d/line.json" ] && grep -q '"guard"' "$d/line.json"; then printf '%s' "$d"; return 0; fi
    case $d in */*) d=${d%/*} ;; *) return 1 ;; esac
  done
  return 1
}
value() { printf '%s' "$in" | grep -oE "\"$1\" ?: ?\"[^\"]*\"" | head -1 | sed -e 's/^[^:]*: *"//' -e 's/"$//'; }
cwd=$(value cwd)
found=$(film "$(value file_path)") || found=$(film "$cwd") || {
  # a command that works in a film from outside: /somewhere/film/cel line round /somewhere/film
  IFS='
'
  for p in $(printf '%s' "$in" | grep -oE '[^] "'"'"'\\;|&()<>$*?=[]*/(cel|line\.json|charts|boards|cast|places|things|takes|out/line)([^A-Za-z0-9_][^ "\\;|&()<>]*)?' | head -12); do
    case $p in /*) ;; *) p=$cwd/$p ;; esac
    found=$(film "$p") && break
  done
}
[ -n "$found" ] || exit 0
here=$(cd "$(dirname "$0")" && pwd)
py=$found/.venv/bin/python
[ -x "$py" ] || py=$(command -v python3) || exit 0
printf '%s' "$in" | "$py" -B "$here/../skills/cel-animation/scripts/guard.py" "$event" "$found"
exit 0
