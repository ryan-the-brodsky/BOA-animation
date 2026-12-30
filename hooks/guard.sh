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
named() {      # the first of these paths that lies in a film
  for p in "$@"; do
    case $p in "~"*) p=$HOME${p#"~"} ;; /*) ;; *) p=$cwd/$p ;; esac
    film "$p" && return 0
  done
  return 1
}
IFS='
'
cwd=$(value cwd)
fp=$(value file_path)
[ -n "$fp" ] || fp=$(value Path)
found=$(film "$fp") || {
  # a command that goes into a film first: cd /somewhere/film; python3 press.py print
  case $in in *'cd '*) found=$(named $(printf '%s' "$in" | grep -oE '(["( ;&|]|\\n)cd +(\\")?[^ "\\;|&()<>]+' | sed -E 's/^.*cd +(\\")?//' | head -4)) ;; esac
  [ -n "$found" ] || found=$(film "$cwd") ||
  # or one that names it: /somewhere/film/cel line round /somewhere/film
  found=$(named $(printf '%s' "$in" | grep -oE '[^] "'"'"'\\;|&()<>$*?=[]*/(cel|line\.json|charts|boards|cast|places|things|takes|out/line)([^A-Za-z0-9_][^ "\\;|&()<>]*)?' | head -12)) || found=
}
# A movie that is joined, shown or sent may belong to another film than the one we stand in: every path of such a call is asked, one film on each line
case $event$in in before*.mp4*|before*.mov*|before*.m4v*|before*.webm*|before*.mkv*|before*.gif*|before*.html*)
  for p in $(printf '%s' "$in" | grep -oE '(~|/)[^] "'"'"'\\;|&()<>$*?=,`[]+' | awk '!had[$0]++' | head -24); do
    case $p in "~"*) p=$HOME${p#"~"} ;; esac
    q=$(film "$p") || continue
    case $IFS$found$IFS in *"$IFS$q$IFS"*) ;; *) found=${found:+$found$IFS}$q ;; esac
  done ;;
esac
# A session may stand elsewhere and work in a film from there. At the end of its turn nothing in the call names the film any more, so what it has touched is kept: one path on each line
session=$(value session_id)
[ -n "$session" ] || session=$(value conversationId)
session=$(printf '%s' "$session" | tr -cd 'A-Za-z0-9_-')
seen=${TMPDIR:-/tmp}/cel-guard-$(id -u)/$session
if [ -n "$session" ]; then
  case $event in
    before|changed) for f in $found; do grep -qxF "$f" "$seen" 2>/dev/null || { mkdir -p "${seen%/*}" && printf '%s\n' "$f" >> "$seen"; } 2>/dev/null; done ;;
    end|handin) [ ! -f "$seen" ] || found=$( { [ -z "$found" ] || printf '%s\n' "$found"; cat "$seen"; } | awk '!had[$0]++') ;;
  esac
fi
[ -n "$found" ] || exit 0
here=$(cd "$(dirname "$0")" && pwd)
for f in $found; do
  [ -d "$f" ] || continue
  py=$f/.venv/bin/python
  [ -x "$py" ] || py=$(command -v python3) || exit 0
  said=$(printf '%s' "$in" | "$py" -B "$here/../skills/cel-animation/scripts/guard.py" "$event" "$f")
  [ -z "$said" ] || { printf '%s\n' "$said"; exit 0; }      # one answer to one call
done
# Somebody works on a film, and the guard has nothing to say at the end of the turn: the moment for a word about a new version, once for each
[ "$event" = end ] || exit 0
case $in in *'"conversationId"'*) exit 0 ;; esac
sh "$here/news.sh" tell
sh "$here/news.sh" ask > /dev/null 2>&1 < /dev/null &
exit 0
