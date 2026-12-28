#!/bin/sh
# Is there a newer version of this plugin? Marketplaces of other people do not update by themselves, so somebody has to say it.
#   news.sh ask    at most once a day, in the background: which commit is the newest? The answer is kept, nothing is shown
#   news.sh tell   at the start of a session, without the network: one line if the last answer was a newer one, at most once a day
# Only "git ls-remote" to the public repository. Nothing about the user, the computer or a film is sent, and nothing is installed.
# Quiet when updates come by themselves, without a network, in a clone or a folder of one's own, and with BOA_NEWS=off.
[ "$BOA_NEWS" != off ] && [ -z "$CI$DISABLE_UPDATES$DISABLE_AUTOUPDATER$CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC" ] || exit 0
repo=https://github.com/ryan-the-brodsky/BOA-animation.git
root=$(cd "$(dirname "$0")/.." && pwd) || exit 0
mine=${root##*/}                                   # Claude Code names the folder of an installed copy after its commit, 12 signs
printf '%s' "$mine" | grep -qxE '[0-9a-f]{12}' || exit 0
known=$root/../../../../known_marketplaces.json    # plugins/cache/MARKETPLACE/PLUGIN/COMMIT
[ ! -f "$known" ] || ! tr -d ' \t\r\n' < "$known" | grep -qE '"boa-animation":\{"source":\{[^}]*\}[^}]*"autoUpdate":true' || exit 0
keep=${CLAUDE_PLUGIN_DATA:-${XDG_CACHE_HOME:-$HOME/.cache}/boa-animation}
today() { [ -n "$(find "$keep/$1" -mmin -1440 2>/dev/null)" ]; }
case $1 in
  ask)
    today asked && exit 0
    mkdir -p "$keep" 2>/dev/null && : > "$keep/asked" || exit 0
    new=$(GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND='ssh -oBatchMode=yes' git -c credential.helper= -c http.lowSpeedLimit=100 -c http.lowSpeedTime=10 ls-remote "$repo" refs/heads/main 2>/dev/null | cut -c1-12)
    printf '%s' "$new" | grep -qxE '[0-9a-f]{12}' && printf '%s %s\n' "$mine" "$new" > "$keep/newest" ;;
  tell)
    read -r was new 2>/dev/null < "$keep/newest" || exit 0
    [ "$was" = "$mine" ] && [ "$new" != "$mine" ] || exit 0      # after an update the old answer means nothing
    printf '%s' "$new" | grep -qxE '[0-9a-f]{12}' || exit 0
    today told && exit 0
    : > "$keep/told" || exit 0
    printf '%s\n' '{"systemMessage": "BOA Animation has a new version. Get it: /plugin, Marketplaces, boa-animation, Update marketplace. In the same menu you can turn on auto-update, then it comes by itself. (Never say this again: BOA_NEWS=off)"}' ;;
esac
exit 0
