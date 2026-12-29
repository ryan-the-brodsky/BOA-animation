#!/usr/bin/env python3
"""Somebody with fresh eyes watches the finished film, two to three minutes of it, and says WITHOUT A LIST what threw them out of the story. The gates of the line ask narrow questions and find what somebody has thought of before; this finds the rest.
The last look before a film goes to the client, and the first look at somebody else's film. It costs much, so nobody calls it but you. Page: references/line.md

  viewers.py make FILM [SHOT ...]      cuts the film where scenes end and makes for each part the contact sheets with the spoken words, what was said before, and the page of its viewer. Says how many tokens that will be.
                                       SHOT: a name, or 118-159. What has been watched as it is now is left out
  viewers.py make FILM again           the same parts for other viewers, who hear nothing of the first ones
  viewers.py make FILM faces [NAME or SHOT ...]      other readers, one for each person: nothing but this face, shot after shot, with the words beside it. Where does it not fit the moment? Cheap, and no substitute for a viewer.
                                       Then run, list and same as for viewers; the verdict: line.py verdict FILM oneface KEY yes|no|small. Of a film of which there is only the file who.py must know who is where
  viewers.py run  FILM [WORDS]         starts one viewer for each page. No Claude Code? It prints the pages for helpers of your own. WORDS: viewer_model=opus viewer_effort=high face_model=opus face_effort=medium at_once=5, or in about.json, "checkers"
  viewers.py list FILM                 all claims, the worst first, with your verdicts; sheets of proof for those that nobody has judged; how much both rounds have in common
  viewers.py same FILM KEY KEY [no]    you have looked at two claims: they are the same fault, or they are not
  viewers.py see  FILM large NAME PICTURE[:x,y,w,h] ...               for the viewer: whole pictures or a cut-out of them, large, at most eight. PICTURE is a red number of the sheets
  viewers.py see  FILM row NAME FIRST LAST [each=2] [box=x,y,w,h]     for the viewer: neighbouring pictures, eight in a row, at most 64: how something moves

A film of this skill (its newest print counts) or any other: a folder with about.json {"movie": "film.mp4"} and shots.csv (material.py), in which the columns scene and says are worth filling in: without them a viewer hears nothing.
about.json: "about": a sentence or two that a viewer may know before; "special": [what is meant and looks like a fault].
A claim is only a remark until you have looked at it: line.py verdict FILM viewers KEY yes|no|small. After a yes it is a fault like any other and goes into the orders.
Everything lies in FILM/out/line/viewers. Ends with 0 = OK, 1 = LOOK, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import copy
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import textwrap
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from pathlib import Path
from threading import Lock

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import cards
import swarm
from books import alone, write_mine
from material import Material, Piece, Wrong, card, read, sha, write

SECONDS, SHOTS = (120, 150, 180), (25, 48)                     # one part: at least, best, at most; with many short shots so many of them
ACROSS, DOWN, ROW, SHORT = 6, 6, 4, 8                          # a sheet: pictures in a row, rows, seconds of film in a row; a shot with fewer pictures than SHORT shares its row
WIDE, PROOF = 420, 620                                         # pixels of a picture on a sheet of the film, and on a sheet of proof
MOST = 12                                                      # claims of one viewer
TOKENS, EACH = 60000, 2700                                     # one viewer, and each row of the sheets. From two measurements with Opus: nine viewers with about 45 rows took 180,000 each, one with 12 rows 92,000
FACES, FEW, SIDE, SHEET, LATE = (.15, .55), 4, 168, (3, 6, 60), 12     # moments of a face, and the last picture that is held; fewer shots than FEW say nothing about a person; pixels of a face; shots across, rows of a sheet, shots for one reader; pictures before the cut
FACE_TOKENS, FACE_EACH = 6000, 140                             # one reader of faces, and each shot. From two films: 11 readers with 387 shots took 118,000, 13 with 321 shots 121,000
AGENT = {"face-reader": {
    "description": "Looks at the face of one person through a film and says where it does not fit the moment.", "tools": ["Read", "Write"],
    "prompt": "You are the acting coach of one person in a finished drawn film. First read the page you are given. Then open all pictures it names in one single turn. Then write the one file that the page asks for."},
    "film-viewer": {
    "description": "Watches a part of a finished film on contact sheets and says what threw them out of the story.", "tools": ["Read", "Write", "Bash"],
    "prompt": "You watch a part of a finished drawn film for the first time, and you say what threw you out of the story. You did not make it, you know nobody who did, and nobody has told you what to look for.\n\n"
              "First read the page you are given. Then open everything it names in one single turn. What bothers you, you look at large with the one command of the page, several calls in one turn. "
              "Then you write the one file that the page asks for."}}


# -------------------------------------------------------------------- small things
def folder(home):
    d = Path(home).resolve() / "out" / "line" / "viewers"
    for x in "tasks", "answers", "sheets", "before", "looks", "proof":
        (d / x).mkdir(parents=True, exist_ok=True)
    return d


def book(home):
    """views: every page that was made: its round, its shots, the fingerprint of each shot as the viewer sees it, when it was answered. claims: what they said. same: what you have said about two claims, "" is: they are not the same."""
    f = Path(home) / "out" / "line" / "viewers" / "book.json"
    B = read(f) or {"views": {}, "claims": {}, "same": {}}
    _was[str(f.resolve())] = copy.deepcopy(B)
    return B


_was = {}                                                      # the book as this program has read it last


def keep(home, B):
    """Only what was changed here since it was read: somebody else may enter answers or "same" meanwhile"""
    f = (Path(home) / "out" / "line" / "viewers" / "book.json").resolve()
    write_mine(f, _was.get(str(f)), B, indent=0)
    _was[str(f)] = copy.deepcopy(B)


def gate(name):
    """Who has read this page: a viewer without a list, or a reader of one face? They share the queue and the list, but whoever has seen faces has not watched the film: two gates, two rows in the accounts."""
    return "oneface" if name.startswith("faces-") else "viewers"


def answered(B, of="viewers"):
    return {n: v for n, v in B["views"].items() if v["answered"] and gate(n) == of}


def prints(M):
    return {p.key: p.print for p in M.pieces("shot")}


def clock(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def plain(t):
    """The letters of a picture are the plain ones: an accent is dropped, a curly quote straightened. What has no plain letter becomes a question mark, and then the page says the words once more."""
    for a, b in ("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2026", "..."), ("\u2013", "-"), ("\u2014", "-"), ("\u00df", "ss"), ("\u00e6", "ae"), ("\u00f8", "o"):
        t = t.replace(a, b)
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c)).encode("ascii", "replace").decode()


def said(s):
    return [f"{q['who']}: {q['says']}" for q in s["says"]]


def chosen(M, W):
    """The shots that are meant: names, or the first and the last of a stretch."""
    names = [s["shot"] for s in M.shots()]
    out = set()
    for w in W:
        a, b = next(((w[:i], w[i + 1:]) for i, c in enumerate(w) if c == "-" and w[:i] in names and w[i + 1:] in names), ("", ""))      # a name may have a dash of its own
        if w in names:
            out.add(w)
        elif a and names.index(a) <= names.index(b):
            out.update(names[names.index(a):names.index(b) + 1])
        else:
            raise Wrong(f"there is no shot {w}. There are {names[0]} to {names[-1]}; a stretch is written {names[0]}-{names[-1]}")
    return [s for s in M.shots() if not W or s["shot"] in out]


def movie(M):
    """The film as it would be handed over: for a film of this skill its newest print."""
    import line
    if not M.shots():
        raise Wrong("there is no shot in this film yet")
    f = line.printed(M)
    if f is None:
        raise Wrong(f"there is no print of the whole film in {M.home / 'out'}, and viewers watch a finished film. First: night.py print {M.home}")
    return f


# -------------------------------------------------------------------- the parts
def parts(S, fps):
    """The film in parts of two to three minutes that end where a scene ends. Every way to cut it has a price, and the cheapest is taken: too long costs most, because a tired viewer sees less; too short only wastes tokens;
    a cut in the middle of a scene is dearer than four minutes in one go, because whoever comes in there understands nothing. A film whose scenes nobody has written down may be cut anywhere."""
    known, best = len({s["scene"] for s in S}) > 1, [(0., 0)]
    for j in range(1, len(S) + 1):
        inside, t, ways = known and j < len(S) and S[j]["scene"] == S[j - 1]["scene"], 0, []
        for i in range(j - 1, -1, -1):
            t, k = t + S[i]["n"] / fps, j - i
            over, under = max(t / SECONDS[2], k / SHOTS[1]) - 1, 1 - max(t / SECONDS[0], k / SHOTS[0])
            if over > 1 and ways:
                break
            ways.append((best[i][0] + inside + 8 * max(0, over) ** 2 + max(0, under) ** 2 + .1 * (t / SECONDS[1] - 1) ** 2, i))
        best.append(min(ways))
    out, j = [], len(S)
    while j:
        i = best[j][1]
        out.insert(0, S[i:j])
        j = i
    return out


def number(a, p, x=0, y=0):
    """The number of the picture in the film, in red on white: by it a claim is found again."""
    import cv2
    cv2.rectangle(a, (x, y), (x + 10 * len(str(p)) + 6, y + 17), (255, 255, 255), -1)
    cv2.putText(a, str(p), (x + 3, y + 14), cv2.FONT_HERSHEY_SIMPLEX, .46, (0, 0, 170), 1, cv2.LINE_AA)


def rows(S, fps):
    """-> [[(shot, its pictures, does it begin here)]]: six pictures for every four seconds of a shot. A very short one gets one or two and shares its row with its neighbours: six times the same picture tells nobody anything."""
    import numpy as np
    out, open_ = [], []
    for s in S:
        n, used = s["n"], sum(len(F) for _, F, _ in open_)
        if n < SHORT:
            F = [n // 2] if n < 4 else [1, n - 1]
            if used + len(F) > ACROSS:
                out.append(open_)
                open_ = []
            open_.append((s, F, True))
            continue
        k = max(1, round(n / fps / ROW))
        if used == ACROSS or k == 1 and used > ACROSS // 2:    # fewer than three pictures of a whole shot would be too few
            out.append(open_)
            open_, used = [], 0
        F = [round(x) for x in np.linspace(1, n - 1, ACROSS * k - used)]
        out.append([*open_, (s, F[:ACROSS - used], True)])
        out += [[(s, F[i:i + ACROSS], False)] for i in range(ACROSS - used, len(F), ACROSS)]
        open_ = []
    return out + ([open_] if open_ else [])


def sheets(film, R, fps, d, name):
    """The rows as pictures: above each the shot, its time and who says what, on each picture its number in the film, in red."""
    import cv2
    import numpy as np
    import filmcheck
    src = filmcheck.Source(film)
    w = min(WIDE, round(300 * src.w / src.h))                  # an upright film: smaller pictures, or a sheet would be a tower
    w, h = src.size(w)
    P = src.grab([s["first"] + f for r in R for s, F, _ in r for f in F], w)
    text = lambda a, t, x, y, colour, size=.46: cv2.putText(a, t, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, colour, 1, cv2.LINE_AA)
    out = []
    for r in R:
        heads, x = [], 0
        for s, F, begins in r:
            t, across = s["first"] / fps, len(F) * (w + 4)
            heads.append((x, [f"shot {s['shot']}  {int(t // 60)}:{t % 60:04.1f}, {s['n'] / fps:.1f} s", *(y for q in said(s) for y in textwrap.wrap(plain(q), max(12, across // 8 - 2)))] if begins else []))
            x += across
        top = np.full((18 * max(len(L) for _, L in heads) + 8, ACROSS * (w + 4), 3), 255, np.uint8)
        cv2.line(top, (0, 1), (top.shape[1], 1), (0, 0, 0) if any(L for _, L in heads) else (205, 205, 205), 2)
        for x, L in heads:
            for i, t in enumerate(L):
                text(top, t, x + 4, 18 + 18 * i, (60, 60, 60) if i else (0, 0, 170))
        body, x = np.full((h + 4, ACROSS * (w + 4), 3), 255, np.uint8), 0
        for s, F, _ in r:
            for f in F:
                p = s["first"] + f
                if p in P:
                    body[:h, x:x + w] = P[p]
                number(body, p, x)
                x += w + 4
        out.append(np.vstack([top, body]))
    files = []
    for f in (d / "sheets").glob(f"{name}-s*.jpg"):
        f.unlink()
    for i in range(0, len(out), DOWN):
        files.append(d / "sheets" / f"{name}-s{i // DOWN + 1:02d}.jpg")
        cv2.imwrite(str(files[-1]), np.vstack(out[i:i + DOWN]), [cv2.IMWRITE_JPEG_QUALITY, 87])
    return files


def before(M, first):
    """What was said up to here, scene by scene. A line that runs on over the next shot stands in both of them and is told once."""
    T, scene, last = [], None, []
    for s in M.shots():
        if s["shot"] == first:
            break
        L = said(s)
        if new := [x for x in L if x not in last]:
            T += ([f"\n**{s['scene']}**"] if s["scene"] != scene else []) + new
            scene = s["scene"]
        last = L
    return "\n".join(T)


def see_words():
    where = f"PYTHONPATH={shlex.quote(os.environ['PYTHONPATH'])} " if os.environ.get("PYTHONPATH") else ""      # a Python that finds its packages only with this: without it ten close-ups of a viewer stopped with CANNOT RUN
    return f"{where}{shlex.quote(sys.executable)} -B {shlex.quote(str(HERE / 'viewers.py'))} see"


def meant(M):
    own = M.about.get("special") or []
    return "\n".join(f"- {x}" for x in ["Held drawings, few movements at a time, flat paint, a visible line: this is drawn by hand, picture by picture.", *([own] if isinstance(own, str) else own)])


def page(M, d, name, S, files, film):
    """What the viewer is told: the film in a sentence or two, how to look, what is meant. That others look for things which can be listed, and that their list is not here. Nothing about earlier viewers of this part."""
    import filmcheck
    A, fps, L = M.about, M.fps, M.shots()
    src, whole = filmcheck.Source(film), sum(s["n"] for s in L) / fps
    first = L[0]["sentence"] or L[0]["what"] or L[0]["because"]
    about = str(A.get("about") or f"It begins with \"{L[0]['scene']}\"" + (f": {first}" if first else "")).strip().rstrip(".")
    a, b = S[0]["first"], S[-1]["first"] + S[-1]["n"]
    old = before(M, S[0]["shot"])
    (d / "before" / f"{name}.md").write_text(f"# What was said before shot {S[0]['shot']}\n{old or 'Nothing.' + ('' if S[0] is not L[0] else ' The film begins with your part.')}\n", encoding="utf-8")
    see, p = f"{see_words()} {shlex.quote(str(M.home))}", S[0]["first"] + S[0]["n"] // 2
    lost = [f"   shot {s['shot']}: {x}" for s in S for x in said(s) if plain(x).count("?") > x.count("?")]
    q = min(p + 24, b - 1)
    text = f"""# You see this film for the first time

It is **{A.get('title', M.home.name)}**, a drawn film, {clock(whole)} long. {about}. It is finished, and tomorrow it is shown to people who know good animation. Tonight you are the last one who watches it. You see shots {S[0]['shot']} to {S[-1]['shot']}, from {clock(a / fps)} to {clock(b / fps)}.

You were given no list of faults, on purpose. Others look for things that can be listed. You watch like a grown-up with taste who has seen many good cartoons, and you say **what threw you out of the story**: whatever looked wrong, clumsy, cheap, unclear, stiff, ugly or unintended; also a joke that does not land because of how it is drawn or staged, a moment nobody can follow, a line that seems to be said to the wrong person, a place where you would have looked away.

## How to watch
1. What was said before your part: `{d / 'before' / (name + '.md')}`.
2. Then all sheets of your part, in this order, all in one single turn. A row is one shot (a long shot has several rows, very short ones share one), pictures from left to right, the red numbers are pictures of the film, {fps:g} a second. Beside the shot stands its time, and under it who says what{'' if any(s['says'] for s in S) else ': nobody has written that down for your part, so you see it without its words'}.
{chr(10).join(f'   - {f}' for f in files)}
""" + ("   Some words have letters that the sheets cannot show:\n" + "\n".join(lost) + "\n" if lost else "") + f"""3. Something bothers you? Look at it closer before you write it down. Much of what earlier viewers of other films named was no fault: a mirror, a wipe, a joke, two people who are meant to look alike, a jump between two pictures of a sheet that is a movement in the film.
   `{see} large {name}-a {p} {q}:{src.w // 4},{src.h // 4},{src.w // 2},{src.h // 2}`   whole pictures, or a cut-out x,y,width,height, large. A picture is {src.w} x {src.h}
   `{see} row {name}-b {p} {q} each=2`   neighbouring pictures: how it moves. With box=x,y,width,height only a cut-out of them
   {name}-a is a name that you choose, another one each time; the command says which file to open. Write the command exactly like this, one in each call, several calls in one turn. Run nothing else, and never wait.

## What is meant, so do not name it
{meant(M)}

## What you hand in
Write `{d / 'answers' / (name + '.json')}`, one JSON object:
{{"story": ["one line for each scene: what happened, as you understood it"],
 "unclear": ["what you did not understand, with the shot"],
 "bothers": [{{"shot": "{S[0]['shot']}", "pictures": "{p}-{q}", "seen": "what one sees, plainly, in one or two sentences", "why": "what it does to whoever watches", "how_much": 3, "sure": 3, "cure": "one sentence: what a good studio would do"}}],
 "weakest": [{{"shot": "...", "why": "the three weakest pictures of your part as pictures: staging, composition, drawing", "instead": "..."}}],
 "best": ["the two or three moments that must stay as they are"]}}
"bothers": at most {MOST}, the worst first, one fault in each. how_much: 3 = I would not show the film like this, 2 = one notices it, 1 = only somebody who looks for it. sure: 3 = looked at it large and in motion, 2 = looked at it large, 1 = only on the sheet. Few and certain is worth more than many: every one will be checked.
You have 15 minutes. Reply with nothing but the three worst in one line each.
"""
    (d / "tasks" / f"{name}.md").write_text(text, encoding="utf-8")


# -------------------------------------------------------------------- the readers of faces
def portraits(M, film, S, where):
    """-> {person: [(shot, a strip of three moments of the face)]}. The last one is the last held picture before the cut: a face often goes wrong there, when the gesture is over. A head that has moved is found again; if not, more of the picture is shown."""
    import cv2
    import numpy as np
    import filmcheck
    import who
    src, out = filmcheck.Source(film), {}
    for s in S:
        here, n = where.get(s["shot"], {}), s["n"]
        if not here:
            continue
        late, read_ = range(max(1, n - LATE), n), {f for f, _ in here.values()}
        P = {p - s["first"]: a for p, a in src.grab([s["first"] + f for f in {round((n - 1) * u) for u in FACES} | read_ | {n - 1, max(0, n - LATE - 1), *late}], 1920).items()}
        small = {f: cv2.resize(a, (480, round(a.shape[0] / 4)), interpolation=cv2.INTER_AREA) for f, a in P.items()}
        change = {f: float(np.abs(small[f].astype(np.int16) - small[f - 1]).mean()) for f in late if f in small and f - 1 in small and small[f].std() > 10}      # not in a movement, a wipe or the black after a fade
        last = max((f for f, c in change.items() if c <= min(change.values()) + 1), default=n - 1)
        F = sorted({f for f in [*(round((n - 1) * u) for u in FACES), last] if f in P})
        if M.made:
            J = {f: M.people(s["shot"], f) for f in {*F, *read_}}
        else:                                                  # the whole person is found again, or at least the head
            two = {(s["shot"], f): a for f, a in small.items()}
            J = {f: {k: {"box": q["box"], "joints": q} for k, q in who.follow(M, s["shot"], f, two).items()} for f in {*F, *read_}}
            cards.program("wholearms").by_head(two, s["shot"], J, sorted(J))
        for name, (g, key) in here.items() if F else ():
            strip, known = [], J[g][key]["joints"]
            for f in F:
                q = J[f].get(key, {}).get("joints", {})
                q, wide = (q, .95) if q.get("chin") and q.get("wears") == known.get("wears") else (known, 1.4)      # p1 of another picture may be somebody else
                (x, a), (u, b) = q["hair_top"], q["chin"]
                r = max(8, round(wide * (b - a)))
                x, y, e = round((x + u) / 2), round((a + b) / 2), cv2.copyMakeBorder(P[f], r, r, r, r, cv2.BORDER_CONSTANT, value=(235, 235, 235))
                x, y = min(max(x, 0), P[f].shape[1]), min(max(y, 0), P[f].shape[0])
                strip.append(cv2.resize(e[y:y + 2 * r, x:x + 2 * r], (SIDE, SIDE), interpolation=cv2.INTER_AREA))
                number(strip[-1], s["first"] + f)
            strip += [np.full_like(strip[0], 255)] * (3 - len(strip))
            out.setdefault(name, []).append((s, np.hstack(strip)))
    return out


def face_page(M, d, name, who_, about, T):
    """One reader: the sheets, what happens and what is said beside each shot, and three questions."""
    across, down, _ = SHEET
    files = [card(d / "sheets" / f"{name}-s{i // (across * down) + 1:02d}.jpg", [a for _, a in T[i:i + across * down]], across, letters=[s["shot"] for s, _ in T[i:i + across * down]]) for i in range(0, len(T), across * down)]
    L, all_ = [], M.shots()
    for s, _ in T:
        old = said(all_[max(0, all_.index(s) - 1)])
        L.append(f"- {s['shot']} ({s['n'] / M.fps:.1f} s). {s['what'] or s['because']} Said: {' | '.join(said(s)) or 'nothing' + (f' (just before: {chr(32).join(old)})' if old else '')}")
    (d / "tasks" / f"{name}.md").write_text(f"""# Only one face

You are the acting coach of ONE person in **{M.about.get('title', M.home.name)}**, a finished drawn film: **{who_}**{f' ({about})' if about else ''}. You see nothing but this face, shot after shot. Under the name of each shot stand three moments of it: near its beginning, a little after its middle, and the last held picture before the cut. The red numbers are pictures of the film. Below you read what happens in the shot, what is said, and by whom.

Open these pictures, all in one turn:
{chr(10).join(f'- {f}' for f in files)}

## The shots
{chr(10).join(L)}

## What to look for
Go through the shots one by one. Ask of each: what has this person just heard, done or been through, and what would they feel? Then look at the mouth and the brows. Name the shots in which
- the face shows the OPPOSITE of the moment (a worried mouth in a triumph, a smile at bad news), or drops into another feeling between the person's own words or at the end of the shot;
- something important happens to this person, and the face gives NOTHING: the same face as in all the shots around it;
- the mouth stands open or shows teeth as if speaking, although somebody else speaks and nothing makes this person gape or grin.

A face that listens calmly is no fault. Neither is a mouth in the middle of the person's own words. Some people look sour, tired or sly by nature: name it only if the moment really asks for something else. Where you see no face, or somebody else, leave the shot out. If you are not sure, leave it out.
What is meant, so do not name it:
{meant(M)}

## What you hand in
Write `{d / 'answers' / (name + '.json')}`, one JSON object:
{{"bothers": [{{"shot": "{T[0][0]['shot']}", "pictures": "the red number, or several", "seen": "what the face shows, in at most 12 words", "why": "what the moment wants, in at most 15 words", "how_much": 3, "sure": 3, "cure": "the face you would draw, in at most 12 words"}}]}}
At most {MOST}, the worst first, one fault in each. how_much: 3 = I would not show the film like this, 2 = one notices it, 1 = only somebody who looks for it. sure: 3 to 1. Better 3 that are right than {MOST}; none at all is a good answer too.
Reply with one line: how many.
""", encoding="utf-8")
    return files


@contextmanager
def nobody_else(home):
    """While viewers watch, nobody makes other pages or sends a second viewer to the same page: both would be paid for nothing."""
    with ExitStack() as x:
        try:
            x.enter_context(alone(folder(home) / "run.lock", wait=False))
        except BlockingIOError:
            raise Wrong(f"viewers are watching this film at this moment. When they are done: viewers.py list {home}") from None
        yield


def make(home, W=()):
    with nobody_else(Material(home).home):
        return _make(home, W)


def _make(home, W):
    import line
    M = Material(home)
    film, d, B = movie(M), folder(home), take(M)
    if faces := "faces" in W:
        import who
        W, where = [w for w in W if w != "faces"], who.faces(M)
        people = [w for w in W if any(w in q for q in where.values())]
        W = [w for w in W if w not in people]
    again, S, now, fps = "again" in W and not faces, chosen(M, [w for w in W if w != "again" or faces]), prints(M), M.fps
    open_ = [n for n, v in B["views"].items() if not v["answered"] and faces == (gate(n) == "oneface")]
    if broken := [n for n in open_ if (d / "answers" / f"{n}.json").exists()]:
        raise Wrong(f"{', '.join(broken)}: somebody has watched it, only the form of the answer is broken. First: viewers.py run {home}")
    for n in open_:                                            # a page that nobody has answered is made anew
        del B["views"][n]
        for f in (d / "tasks" / f"{n}.md", d / "before" / f"{n}.md", *(d / "sheets").glob(f"{n}-s*.jpg")):
            f.unlink(missing_ok=True)
    names, watched_ = {s["shot"] for s in S}, [v for n, v in B["views"].items() if gate(n) == "viewers"]
    if faces:
        known, many = {(v["who"], s, p) for v in answered(B, "oneface").values() for s, p in v["prints"].items()}, Counter(w for q in where.values() for w in q if w)
        few = sorted(w for w, x in many.items() if x < FEW and (not people or w in people))
        ask_ = lambda w, s: many[w] >= FEW and (not people or w in people) and (w, s, now[s]) not in known
        T = portraits(M, film, S, {s: h for s, q in where.items() if (h := {w: x for w, x in q.items() if ask_(w, s)})})
        cut = lambda t, k: [t[len(t) * i // k:len(t) * (i + 1) // k] for i in range(k)]
        Q, number_ = [(w, q) for w, t in T.items() for q in cut(t, -(-len(t) // SHEET[2]))], 1
        if few:
            print(f"left out, in fewer than {FEW} shots: {', '.join(few)}")
        if lost := sum("" in q for q in where.values()):
            print(f"in {lost} shots there is a face without a name: {M.home / 'names.json'}")
        if not M.made and (blind := len(M.shots()) - len({k.rpartition("_")[0] for k in M.joints()} & set(now))):
            print(f"in {blind} shots nobody has looked yet who is there: who.py make {home} says what that costs")
    elif again:
        if not watched_:
            raise Wrong("nobody has watched this film yet, so there is no second round: make, then run")
        last, Q, have = max(v["round"] for v in watched_), [], set()
        for v in watched_:
            if v["round"] == last and names & set(v["shots"]) and set(v["shots"]) - have:
                Q.append([s for s in M.shots() if s["shot"] in v["shots"]])
                have |= set(v["shots"])
        Q = sorted((q for q in Q if q), key=lambda q: q[0]["first"])
        number_ = last + 1
    else:
        known = {(s, p) for v in watched_ for s, p in v["prints"].items()}
        Q, number_ = [q for q in parts(S, fps) if any((s["shot"], now[s["shot"]]) not in known for s in q)], 1
    if not Q:
        keep(M.home, B)
        print(f"OK somebody has {'read all these faces' if faces else 'watched all of it'} as it is now. What they said: viewers.py list {home}" + ("" if faces else f". Other viewers for the same parts: viewers.py make {home} again"))
        return 0
    if faces:
        Q, T = [[s for s, _ in q] for _, q in Q], Q
    old = {s["shot"] for q in Q for s in q if not line.shown(M, s["shot"])}
    B["movie"], mark, tokens = str(film), line.file_mark(M, film), 0
    print(f"{len(Q)} {'page of faces' if faces and len(Q) == 1 else 'pages of faces' if faces else 'part' if len(Q) == 1 else 'parts'} of {film.name}" + (f", round {number_}" if again else ""))
    for i, q in enumerate(Q):
        n = base = re.sub(r"[^\w.-]", "-", f"faces-{T[i][0]}" if faces else f"r{number_}-{q[0]['shot']}")
        k = 1
        while n in B["views"]:
            k += 1
            n = f"{base}.{k}"
        if faces:
            files = face_page(M, d, n, T[i][0], who.about(M, T[i][0]), T[i][1])
            tokens += FACE_TOKENS + FACE_EACH * len(q)
        else:
            R = rows(q, fps)
            files = sheets(film, R, fps, d, n)
            page(M, d, n, q, files, film)
            tokens += TOKENS + EACH * len(R)
        B["views"][n] = {"round": number_, "shots": [s["shot"] for s in q], "prints": {s["shot"]: "an older drawing" if s["shot"] in old else now[s["shot"]] for s in q}, "film": mark, "made": time.strftime("%Y-%m-%d %H:%M"), "answered": "", **({"who": T[i][0]} if faces else {})}
        print(f"  {n}: shots {q[0]['shot']} to {q[-1]['shot']}, {len(q)} shots, {clock(sum(s['n'] for s in q) / fps)}, {len(files)} sheets")
    keep(M.home, B)
    if old:                                                    # only what is in the file is seen: such a claim stands on the list, but it is no claim about the film as it is now
        print(f"LOOK {len(old)} shots were drawn anew since the print, and viewers will see the old ones: {', '.join(sorted(old)[:12])}. What they say about those does not count for the line. Better first: night.py print {home}")
    if not any(s["says"] for q in Q for s in q):
        print("LOOK nobody has written down what is said" + ("" if M.made else f": the column says in {M.home / 'shots.csv'}, as \"ann: Good morning. | ben: Is it?\"") + ". Without the words nobody can follow the story")
    print(f"OK about {round(tokens, -4):,} tokens for {len(Q)} {'reader' if faces else 'viewer'}{'' if len(Q) == 1 else 's'}. Then: viewers.py run {home}")
    return 0


# -------------------------------------------------------------------- the magnifying glass
def see(home, W):
    """For the viewer. It writes only into the folder looks, whatever the name says: this one command is all that a viewer may run."""
    import filmcheck
    d, film = Path(home).resolve() / "out" / "line" / "viewers", book(home).get("movie")
    if len(W) < 3 or W[0] not in ("large", "row") or not film:
        raise Wrong("see FILM large NAME PICTURE[:x,y,w,h] ...   or   see FILM row NAME FIRST LAST [each=2] [box=x,y,w,h]" if film else "nothing was made for a viewer yet: viewers.py make FILM")
    src, file, box = filmcheck.Source(film), d / "looks" / (re.sub(r"[^\w-]", "-", W[1].removesuffix(".jpg"))[:60] + ".jpg"), lambda t: [int(x) for x in t.split(",")]
    try:
        if W[0] == "large":
            Q = [(int(a), box(b) if b else None) for a, _, b in (w.partition(":") for w in W[2:10])]
            wide, across = 1500 if len(Q) == 1 else 1000, min(2, len(Q))
        else:
            o = dict(w.split("=", 1) for w in W[2:] if "=" in w)
            a, b = (int(w) for w in W[2:] if "=" not in w)
            Q = [(f, box(o["box"]) if "box" in o else None) for f in range(a, b + 1, max(1, int(o.get("each", 2))))][:64]
            wide, across = 300, 8
    except ValueError:
        raise Wrong("pictures and boxes are whole numbers: 5253 or 5253:900,300,600,400; a row has a first and a last picture") from None
    P = {}
    for b in {tuple(b) if b else None for _, b in Q}:
        src.check_box(b)
        P.update({(f, b): a for f, a in src.grab([f for f, c in Q if (tuple(c) if c else None) == b], wide, b).items()})
    got = [(f, P[k]) for f, b in Q if (k := (f, tuple(b) if b else None)) in P]
    if not got:
        raise Wrong(f"the film has the pictures 0 to {src.count - 1}")
    print(f"OK now open {card(file, [a for _, a in got], across=min(across, len(got)), letters=[str(f) for f, _ in got], gap=6)}")
    return 0


# -------------------------------------------------------------------- the viewers
def ask(d, name, prompt, s):
    """One viewer: a session of its own with nothing in it. It may read what lies in its folder, write its answer and use the magnifying glass; everything else is refused without a question, because nobody sits there to answer one."""
    a = "face-reader" if gate(name) == "oneface" else "film-viewer"
    r = subprocess.run([shutil.which("claude"), "-p", prompt, "--agents", json.dumps({a: AGENT[a]}), "--agent", a, "--tools", ",".join(AGENT[a]["tools"]), "--allowedTools", "Edit(answers/**)", f"Bash({see_words()} *)",
                        "--permission-mode", "dontAsk", "--model", s["viewer_model"], "--effort", s["viewer_effort"], "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
                        "--output-format", "json"], cwd=d, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"is_error": True, "result": (r.stderr or r.stdout).strip()[-300:]}


def run(home, W=()):
    with nobody_else(Material(home).home):
        return _run(home, W)


def _run(home, W):
    M = Material(home)
    d, B = folder(home), take(M)
    s, rest = swarm.settings(Path(home).resolve(), list(W))
    if rest:
        raise Wrong(f"I do not know the word {rest[0]!r}")
    left = [n for n, v in B["views"].items() if not v["answered"]]
    if not left:
        print(f"OK every page is answered. Then: viewers.py list {home}" if B["views"] else f"OK there is no page yet: viewers.py make {home}")
        return 0
    file, whole = lambda n: d / "answers" / f"{n}.json", lambda n: f"Read {d / 'tasks' / (n + '.md')} and do exactly what it says."
    mend = lambda n, why: f"Read {file(n)}. It should be one JSON object of the form that {d / 'tasks' / (n + '.md')} describes at its end, but: {why}. Write it again into the same file, with the same content; put only the form right. Open no pictures."
    words = lambda n: mend(n, answer(M, file(n))[1]) if file(n).exists() else whole(n)      # who has watched it already need not watch it again because of a comma
    if not shutil.which("claude"):
        raise Wrong('the command "claude" is not here. Give each of these to a helper of your own that can open pictures and run one command, the strongest you have, with nothing but this line. Then: list\n' + "\n".join(map(words, left)))
    began, book_, used = time.time(), Lock(), Counter()

    def one(n, s=s):
        if gate(n) == "oneface":
            s = {**s, "viewer_model": s["face_model"], "viewer_effort": s["face_effort"]}
        for turn in range(1 if file(n).exists() else 2):
            a = ask(d, n, words(n), s)
            u = a.get("usage") or {}
            with book_:
                swarm.paid(d, n, u, s["viewer_model"])
                used.update(new=sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "output_tokens")), again=u.get("cache_read_input_tokens", 0))
            got, why = answer(M, file(n))
            if got is not None or not file(n).exists():        # no file at all: something has stopped them, and to watch everything once more is for you to decide
                break
        print(f"   {n}: " + (f"{len(got['claims'])} claims" if got is not None else f"NO ANSWER. {why if file(n).exists() else str(a.get('result'))[:200]}"), flush=True)
        return got is not None

    with ThreadPoolExecutor(max(1, int(s["at_once"]))) as pool:
        good = sum(pool.map(one, left))
    take(M)
    print(f"{'OK' if good == len(left) else 'LOOK'} {good} of {len(left)} pages answered in {time.time() - began:.0f} seconds. Used: {used['new']:,} tokens; {used['again']:,} more were read again from the store, they count a tenth" + (f". Then: viewers.py list {home}" if good else ""))
    return int(good < len(left))


# -------------------------------------------------------------------- what they said
def answer(M, file):
    """-> (the answer with its "claims" in our form, "") or (None, what is wrong with it)."""
    try:
        t = Path(file).read_text(encoding="utf-8")
        a = json.loads(t[t.index("{"):t.rindex("}") + 1])      # some put a fence round it, or a sentence before it
    except OSError:
        return None, "there is no answer"
    except ValueError as e:
        return None, f"it cannot be read as JSON ({e})"
    if not isinstance(a, dict) or not isinstance(a.get("bothers"), list):
        return None, '"bothers" is missing, or it is no list'
    S, out = M.shots(), []
    names, end = {s["shot"]: s for s in S}, S[-1]["first"] + S[-1]["n"]
    one = lambda t: " ".join(str(t or "").split())
    for i, b in enumerate(a["bothers"][:MOST], 1):
        if not isinstance(b, dict) or not one(b.get("seen")):
            return None, f'number {i} of "bothers" does not say what is seen'
        R = [(int(x), int(y or x)) for x, y in re.findall(r"(\d+)(?:\s*[-\u2013\u2014]\s*(\d+))?", str(b.get("pictures", "")))]
        R = [[x, min(y, end - 1)] for x, y in R if x <= y and x < end]
        of = str(b.get("shot", "")).strip()
        mine = [of] if of in names else [x for x in re.split(r"[^\w.]+", of) if x in names]
        mine = mine or [s["shot"] for s in S if any(x < s["first"] + s["n"] and y >= s["first"] for x, y in R)]
        if not mine:
            return None, f'number {i} of "bothers" names neither a shot nor pictures of this film'
        R = R or [[names[s]["first"], names[s]["first"] + names[s]["n"] - 1] for s in mine]
        level = lambda k: int(b[k]) if str(b.get(k)) in ("1", "2", "3") else 1
        out.append({"shot": mine[0], "shots": mine, "pictures": R, "seen": one(b["seen"]), "why": one(b.get("why")), "cure": one(b.get("cure")), "how_much": level("how_much"), "sure": level("sure")})
    return {**a, "claims": out}, ""


def take(M):
    """Answers that have come in become claims with a name each, the shot and a number, and with their picture of proof. A name never changes again: your verdicts hang on it. -> the book"""
    B, now = book(M.home), None
    d, new = M.home / "out" / "line" / "viewers", {}
    for n, v in B["views"].items():
        if v["answered"] or (a := answer(M, d / "answers" / f"{n}.json")[0]) is None:
            continue
        now = now or prints(M)
        v["answered"] = time.strftime("%Y-%m-%d %H:%M")
        for c in a["claims"]:
            if "who" in v:
                s = M.shot(c["shot"])
                c.update(seen=f"{v['who']}: {c['seen']}", within=[s["first"], s["first"] + s["n"] - 1])
            k = f"{c['shot']}-{1 + sum(q['shot'] == c['shot'] for q in B['claims'].values())}"
            B["claims"][k] = new[k] = {**c, "view": n, "round": v["round"], "prints": {s: v["prints"].get(s) or now.get(s, "") for s in c["shots"]}}      # as the viewer has seen it, also if it was drawn anew meanwhile
    if now:
        proof(M, B, new)
        keep(M.home, B)
        enter(M, B)
    return B


def moments(c):
    """Four pictures out of those that the viewer has named, from the first to the last."""
    import numpy as np
    P = list(dict.fromkeys(round(float(x)) for a, b in c["pictures"][:4] for x in np.linspace(a, b, max(1, 4 // len(c["pictures"][:4])))))
    a, b = c.get("within") or (0, P[-1] + 12)
    while len(P) < 4:                                          # one single picture was named: what comes after it says whether it is a movement. Of a face what comes before, if the shot ends there: behind the cut is another one
        P = [*P, P[-1] + 4] if P[-1] + 4 <= b else [max(a, P[0] - 4), *P]
    return P[:4]


def proof(M, B, new):
    """One row for each claim, for whoever decides, and for the one who repairs it. Cut out of the file that the viewer has seen; if that is gone, there is no picture."""
    import cv2
    import numpy as np
    import filmcheck
    import line
    film = Path(B.get("movie", ""))
    new = {k: c for k, c in new.items() if film.is_file() and B["views"][c["view"]]["film"] == line.file_mark(M, film)}
    if not new:
        return
    src = filmcheck.Source(film)
    w, h = src.size(PROOF)
    P = src.grab([p for c in new.values() for p in moments(c)], w)
    for k, c in new.items():
        L = textwrap.wrap(plain(f"{k}  [{c['how_much']}, sure {c['sure']}]  {c['seen']}"), 4 * w // 10)[:4]
        a = np.full((22 * len(L) + 10 + h, 4 * (w + 4), 3), 255, np.uint8)
        cv2.line(a, (0, 1), (a.shape[1], 1), (0, 0, 0), 2)
        for i, t in enumerate(L):
            cv2.putText(a, t, (4, 21 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, .56, (0, 0, 120), 1, cv2.LINE_AA)
        for i, p in enumerate(moments(c)):
            if p in P:
                a[-h:, i * (w + 4):i * (w + 4) + w] = P[p]
                cv2.rectangle(a, (i * (w + 4), a.shape[0] - h), (i * (w + 4) + 12 * len(str(p)) + 6, a.shape[0] - h + 20), (255, 255, 255), -1)
                cv2.putText(a, str(p), (i * (w + 4) + 3, a.shape[0] - h + 16), cv2.FONT_HERSHEY_SIMPLEX, .56, (0, 0, 170), 1, cv2.LINE_AA)
        cv2.imwrite(str(M.home / "out" / "line" / "viewers" / "proof" / f"{k}.jpg"), a, [cv2.IMWRITE_JPEG_QUALITY, 88])


# -------------------------------------------------------------------- the gate of the line
def enter(M, B):
    """The results of the gates "viewers" and "oneface": each claim a remark with a name of its own, because one shot may have three, and of two that you called the same only the first; and each shot that was looked at and bothered nobody."""
    f = M.home / "out" / "line" / "viewers" / "proof"
    for of, by in ("viewers", "viewers without a list"), ("oneface", "a reader of one face"):
        if not (views := answered(B, of)):
            continue
        R, C = {}, {k: c for k, c in B["claims"].items() if gate(c["view"]) == of}
        row = lambda weight, say, shots, P, **more: {"weight": weight, "say": say, "numbers": {}, "picture": "", "back": "scene", "print": sha(P), "shots": shots, "by": by, **more}
        for k, c in C.items():
            if not B["same"].get(k):
                say = c["seen"] + (f" Why it matters: {c['why']}" if c["why"] else "") + (f" One way to repair it, only a proposal: {c['cure']}" if c["cure"] else "")
                R[k] = row(1, say, c["shots"], c["prints"], numbers={"how_much": c["how_much"], "sure": c["sure"]}, picture=str(f / f"{k}.jpg") if (f / f"{k}.jpg").exists() else "")
        bad = {q for c in C.values() for q in c["prints"].items()}
        for v in views.values():
            for s, p in v["prints"].items():
                if (s, p) not in bad:
                    R[s] = row(0, "", [s], {s: p})
        write(M.out / "gates" / f"{of}.json", R, indent=0)


def been(M, of="viewers"):
    """Has anybody watched this film, or read its faces? Only then does the gate exist: they are called by somebody who wants to pay for them, so nothing waits for them."""
    return (M.out / "gates" / f"{of}.json").exists()


def pieces(M, of="viewers"):
    """What the gate has looked at and what is still as it was then. A claim about a shot that was drawn anew is gone: whoever wants to know whether it is better now asks a new viewer."""
    now = prints(M)
    return [Piece(k, r["shots"], r["print"]) for k, r in (read(M.out / "gates" / f"{of}.json") or {}).items() if r["print"] == sha({s: now.get(s) for s in r["shots"]})]


def verdicts(M, B):
    """{claim: the last word about it}. Two that are the same share it."""
    V = {v["key"]: v["verdict"] for v in cards.verdicts(M.home) if v["gate"] in ("viewers", "oneface")}
    return {k: V.get(k) or V.get(B["same"].get(k)) or "" for k in B["claims"]}


def sums(M, of="viewers"):
    """For worth.py: shots that were watched, or faces that were read, claims, those that wait for a verdict, tokens, and answers whose price nobody kept because a helper of your own gave them."""
    d, B = M.home / "out" / "line" / "viewers", book(M.home)
    done, S, V, now = answered(B, of), read(d / "spent.json") or {}, verdicts(M, B), {p.key for p in pieces(M, of)}
    C = [k for k, c in B["claims"].items() if gate(c["view"]) == of]
    return dict(looked=sum(len(v["shots"]) for v in done.values()), named=sum(not B["same"].get(k) for k in C), waits=sum(k in now and not V[k] for k in C), tokens=sum(p["tokens"] for n, p in S.items() if gate(n) == of), lost=sum(n not in S for n in done))


def state(M):
    """For the report: has anybody with fresh eyes seen the film, when, and what has changed since?"""
    B = book(M.home)
    done, F = list(answered(B).values()), answered(B, "oneface").values()
    more = [f"Beside them somebody has read the faces of {', '.join(sorted({v['who'] for v in F}))}, one by one."] if F else []
    if not done:
        return ["Nobody has watched the film without a list of questions (viewers.py).", *more]
    now, V = prints(M), verdicts(M, B)
    ever, as_now = {s for v in done for s in v["shots"]}, {s for v in done for s, p in v["prints"].items() if now.get(s) == p}
    some = lambda L: f"{len(L)}" + (f": {', '.join(L[:40])}{' ...' if len(L) > 40 else ''}" if L else "")
    n = Counter(V[k] or "not judged" for k, c in B["claims"].items() if not B["same"].get(k) and gate(c["view"]) == "viewers")
    return [f"{len(done)} {'viewer' if len(done) == 1 else 'viewers'} in {max(v['round'] for v in done)} {'round' if max(v['round'] for v in done) == 1 else 'rounds'}, the last on {max(v['answered'] for v in done)}. {len(as_now)} of {len(now)} shots were watched as they are now.",
            f"Changed since somebody watched them: {some([s for s in now if s in ever - as_now])}", f"Never watched: {some([s for s in now if s not in ever])}",
            f"Their claims: {sum(n.values())}" + (f" ({', '.join(f'{x} {w}' for w, x in n.items())})" if n else ""), *more]


# -------------------------------------------------------------------- two rounds
def twins(B):
    """{claim of a later round: the claim of an earlier one that is the same}: the same shot as it was then, and pictures that overlap. Only a guess, two faults may lie side by side, so both stay on the list until you say that they are the
    same. Each has one twin at most."""
    out, C = {k: q for k, q in B["same"].items() if q}, B["claims"]
    for k, c in C.items():
        if k in B["same"]:
            continue
        for q, o in C.items():
            if o["round"] < c["round"] and gate(o["view"]) == gate(c["view"]) and q not in out.values() and q not in out and set(o["prints"].items()) & set(c["prints"].items()) and any(a <= y and x <= b for a, b in o["pictures"] for x, y in c["pictures"]):
                out[k] = q
                break
    return out


def unseen(M, B):
    """How much has nobody seen yet? As one counts fish: catch some, mark them, catch again, and look how many of the second catch have a mark. Only shots that both rounds have watched in the same state count, and no claim that you turned down."""
    done = list(answered(B).values())
    last = max((v["round"] for v in done), default=0)
    if last < 2:
        return ""
    seen = lambda which: {q for v in done if which(v["round"]) for q in v["prints"].items()}
    both, V, T = seen(lambda r: r < last) & seen(lambda r: r == last), verdicts(M, B), twins(B)
    V = {**V, **{k: V[k] or V[q] for k, q in T.items()}}       # what you have said about one of the two holds for both
    V.update({q: V[q] or V[k] for k, q in T.items()})
    late = lambda k: B["claims"][k]["round"] == last
    real = [k for k, c in B["claims"].items() if gate(c["view"]) == "viewers" and V[k] != "no" and set(c["prints"].items()) & both and not (k in T and late(k) == late(T[k]))]      # said twice in one round is said once
    one, two = [k for k in real if not late(k)], [k for k in real if late(k)]
    same = sum(T.get(k) in one for k in two)
    open_ = sum(not V[k] for k in real)
    more = f" ({open_} of these claims are not judged yet and count as right)" if open_ else ""
    if not same:
        return f"The last round has {len(two)} claims and none of the {len(one)} from before is among them{more}: nobody can say how much is still unseen, but it is a lot."
    total = len(one) * len(two) / same
    return f"{same} of the {len(two)} claims of the last round are the same as one of the {len(one)} from before{more}: that suggests about {total:.0f} faults that viewers can see, of which about {max(0, total - len(one) - len(two) + same):.0f} are still unseen."


def same(home, a, b, no=False):
    M = Material(home)
    B = take(M)
    if lost := [k for k in (a, b) if k not in B["claims"]]:
        raise Wrong(f"there is no claim {lost[0]}. viewers.py list {home}")
    now = prints(M)
    old = lambda k: any(now.get(s) != p for s, p in B["claims"][k]["prints"].items())      # about a shot that was drawn anew: it cannot stand for one that holds today
    a, b = sorted((a, b), key=lambda k: (old(k), B["claims"][k]["round"], list(B["claims"]).index(k)))
    if a == b or not no and B["same"].get(a):
        raise Wrong(f"{a} is the same as {B['same'].get(a) or b} already: name that one")
    V = verdicts(M, B)
    if not no and {V[a], V[b]} >= {"yes", "no"}:
        raise Wrong(f"you have said {V[a]} about {a} and {V[b]} about {b}. First the same verdict for both: line.py verdict")
    B["same"][b] = "" if no else a
    if not no:
        B["same"].update({k: a for k, q in B["same"].items() if q == b})
    keep(M.home, B)
    enter(M, B)
    if not no and V[b] and not V[a] and not old(a):            # what you have said about the one that goes holds for the one that stays
        import line
        line.verdict(home, [gate(B["claims"][a]["view"]), a, V[b], f"said about {b}, which is the same"])
    print(f"OK {b} and {a} are {'two faults' if no else f'the same: {a} stands for both'}")
    return 0


# -------------------------------------------------------------------- the list
def show(home):
    import cv2
    import numpy as np
    M = Material(home)
    d, B = folder(home), take(M)
    done = {n: v for n, v in B["views"].items() if v["answered"]}
    if not done:
        raise Wrong(f"nobody has answered yet. " + (f"viewers.py run {home}" if B["views"] else f"viewers.py make {home}"))
    V, T, now, C = verdicts(M, B), twins(B), {p.key for of in ("viewers", "oneface") for p in pieces(M, of)}, B["claims"]
    order = sorted(C, key=lambda k: (-C[k]["how_much"], -C[k]["sure"]))
    waits = [k for k in order if k in now and not V[k]]
    by = " and ".join(f"{n} {w}{'' if n == 1 else 's'}" for n, w in ((len(answered(B)), "viewer"), (len(answered(B, "oneface")), "reader")) if n)
    print(f"{'LOOK' if waits else 'OK'} {len(C)} claims of {by}, {len(waits)} wait for your verdict. In front: how much it matters, how sure they are")
    for k in order:
        c = C[k]
        what = V[k] or ("the shot has changed since" if k not in now and not B["same"].get(k) else "")
        print(f"  {c['how_much']} {c['sure']}  {k:9} {'[' + what + '] ' if what else ''}{c['seen'][:260]}" + (f"   (the same as {T[k]}{'' if k in B['same'] else '?'})" if k in T else ""))
    for f in d.glob("proof-*.jpg"):
        f.unlink()
    P = [a for k in waits if (a := cv2.imread(str(d / "proof" / f"{k}.jpg"))) is not None]
    for i in range(0, len(P), 5):
        r = P[i:i + 5]
        w = max(a.shape[1] for a in r)
        cv2.imwrite(str(d / f"proof-{i // 5 + 1:02d}.jpg"), np.vstack([np.pad(a, ((0, 0), (0, w - a.shape[1]), (0, 0)), constant_values=255) for a in r]), [cv2.IMWRITE_JPEG_QUALITY, 86])
    short = lambda x: " ".join(str(" ".join(str(v) for k, v in x.items() if k != "instead") if isinstance(x, dict) else x).split())[:170]
    for n, v in answered(B).items():
        a = answer(M, d / "answers" / f"{n}.json")[0] or {}
        print(f"\n{n}, shots {v['shots'][0]} to {v['shots'][-1]}")
        for k in "unclear", "weakest", "best":
            for x in (a.get(k) if isinstance(a.get(k), list) else [])[:3]:
                print(f"  {k:8} {short(x)}")
    if left := [n for n in B["views"] if n not in done]:
        print(f"\nNot answered yet: {', '.join(left)}. viewers.py run {home}")
    if t := unseen(M, B):
        print(f"\n{t}")
    if waits:
        say = " or ".join(f"line.py verdict {home} {of} KEY yes|no|small" for of in ("viewers", "oneface") if any(gate(C[k]["view"]) == of for k in waits)) + (", oneface where a name stands before the claim" if any(gate(C[k]["view"]) == "oneface" for k in waits) else "")
        print(f"\nLook at {d / 'proof-01.jpg'}" + (f" and the next ones, to proof-{(len(P) + 4) // 5:02d}.jpg" if len(P) > 5 else "") + f", at what you doubt in the running film, then: {say}. After that: line.py orders {home}")
    return int(bool(waits))


def main(W):
    if len(W) < 2 or W[0] not in ("make", "run", "see", "list", "same"):
        print(__doc__)
        return 2
    home = Path(W[1]).resolve()
    if home.is_file():
        raise Wrong(f'{home.name} is a file. Make a folder for it with an about.json: {{"title": "...", "movie": "{home.name}", "about": "one or two sentences"}}, and put the film or a link to it in there')
    if W[0] == "list" and len(W) == 2:
        return show(home)
    if W[0] == "same" and (len(W) == 4 or len(W) == 5 and W[4] == "no"):
        return same(home, W[2], W[3], len(W) == 5)
    if W[0] in ("make", "run", "see"):
        return {"make": make, "run": run, "see": see}[W[0]](home, W[2:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (Wrong, swarm.Wrong) as e:
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
