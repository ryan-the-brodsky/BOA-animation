#!/usr/bin/env python3
"""The things of a film (FILM/things) on one sheet, as they are at this moment, and what a picture does not show of them. Quick: the real ink without the tooth of the paper, some tenths of a
second for each. Like every program that draws, it waits until there is a place on the computer (wait_turn.py).

    python3 scripts/toon/thingsheet.py FILM hat 'sign:{"text": "BACK AT FIVE"}' 'sign:{"text": "NO"}'      -> FILM/out/things.png
    python3 scripts/toon/thingsheet.py FILM --used sign hat     every state of them that the storyboards (FILM/boards) ask for, or the print (FILM/film.json), each once. Without names: all things
    ... --out PICTURE.png    --cell 420x420    --cols 6     where, how large, how many in a row
    ... --box=-80,-200,80,0                                 only this part of the things, large (in their own points)
    ... --fine                                              as in the film: with the paper, and with painted pieces (toon/gouache.py) in full size instead of a quarter

It names, for each thing, and with --used also the first shot that asks for it:
    stops         it cannot be drawn in this state. The print would end there
    never read    a word of the state that the drawing asks for in none of these pictures: misspelt, or meant for another thing. The film machine shows nothing of it, and says nothing.
                  (A word that only another word silences is no fault: the back of a sheet does not ask what is drawn on its front. With --used the tool sees all states and knows the difference)
    other size    the drawing is not equally high in all states in which it comes into a shot. The film machine takes HEADS for the height of the state a row begins with, whatever that is:
                  a lid that begins open is drawn smaller than one that begins shut. Draw an empty frame round it that is the same in every state (frame in toon/brush.py)
    slow          more than 2 s of computing for one drawing

Ends with 0 if there is nothing to say, 1 if there is, 2 if it cannot run."""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; right_python.go()
    del sys.path[1]                                            # this folder itself: its files are toon.rig, toon.pen ... and never plain names
import json
import os
import sys
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
SLOW = 2.


class Asked(dict):
    """The state of a thing, which remembers what the drawing wanted to know."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.read = set()

    def _all(self):
        self.read |= {*super().keys()}

    def get(self, k, other=None): self.read.add(k); return super().get(k, other)
    def pop(self, k, *other): self.read.add(k); return super().pop(k, *other)
    def __getitem__(self, k): self.read.add(k); return super().__getitem__(k)
    def __contains__(self, k): self.read.add(k); return super().__contains__(k)
    def __iter__(self): self._all(); return super().__iter__()
    def keys(self): self._all(); return super().keys()
    def values(self): self._all(); return super().values()
    def items(self): self._all(); return super().items()


def used(film, names=()):
    """{thing: {state as text: [does a row begin with it?, the first shot that asks for it]}}, out of everything in the boards, or the print, that has a "thing"."""
    files, out = sorted((film / "boards").glob("*.json")) or [film / "film.json"], {}

    def look(q, where):
        if isinstance(q, dict):
            if isinstance(q.get("thing"), str) and (not names or q["thing"] in names):
                state, mine = dict(q.get("state") or {}), out.setdefault(q["thing"], {})
                for i, change in enumerate([{}] + [c[1] for c in sorted(q.get("changes") or [], key=lambda c: c[0])]):
                    state.update(change)
                    row = mine.setdefault(json.dumps(state, sort_keys=True), [False, where])
                    row[0] = row[0] or not i
            for v in q.values():
                look(v, where)
        elif isinstance(q, list):
            for v in q:
                look(v, where)
    for f in files:
        film_ = json.loads(f.read_text(encoding="utf-8"))
        for i, shot in enumerate(film_["shots"]):
            look([film_.get("setups", {}).get(shot.get("setup")), shot], f"{f.stem} shot {shot.get('shot', i + 1)}")      # what stands in every shot of a camera is written with the camera
    return out


def ask(film, name, states, zoom=1.):
    """[(state, its drawing or None, seconds, what is wrong with it), ...]. A drawing is what night/drawing.py makes of it: ops, box, places."""
    from night.drawing import Drawing, find, open_code
    file, out = find(film, "things", name), []
    for s in states:
        state, bad, d, t = Asked(s), {}, None, time.process_time()
        try:
            if file.suffix == ".py":
                m = open_code(file, film)
                d = Drawing(film, "things", name, paint=lambda c: m.draw(c, state), zoom=zoom)
                if not hasattr(m, "HEADS"):
                    bad["stops"] = "it does not say how high it is: HEADS = ..."
            else:
                d = Drawing(film, "things", name, s, zoom=zoom)
        except Exception as e:                                 # whatever it is: the print would stop here
            bad["stops"] = f"{type(e).__name__}: {e}"
        t = time.process_time() - t
        if t > SLOW:
            bad["slow"] = f"{t:.1f} s"
        out.append((s, d, t, bad, state.read if d and file.suffix == ".py" else {*s}))
    known = set().union(*(q[4] for q in out))
    for s, d, _, bad, _ in out:
        lost = [k for k in s if d and k not in known]
        if lost:
            bad["never read"] = ", ".join(lost)
    return [q[:4] for q in out]


def short(s):
    return ", ".join(f"{k} {v if not isinstance(v, str) or len(v) < 19 else v[:17] + '..'}" for k, v in s.items())


def main(a):
    if not a or {"-h", "--help"} & set(a):
        print(__doc__)
        return 0 if a else 2

    def option(name, other):
        for i, q in enumerate(a):
            if q == name or q.startswith(name + "="):
                v = q.partition("=")[2] or (a.pop(i + 1) if i + 1 < len(a) else "")
                a.pop(i)
                return v
        return other
    try:
        w, h = (int(v) for v in option("--cell", "420x420").split("x"))
        cols, part = int(option("--cols", 6)), option("--box", "")
        part = [float(v) for v in part.split(",")] if part else None
        assert part is None or len(part) == 4 and part[0] < part[2] and part[1] < part[3]
    except (ValueError, AssertionError):
        print("CANNOT RUN: --cell 420x420, --cols 6, --box=LEFT,TOP,RIGHT,BOTTOM")
        return 2
    film, out = Path(a[0]).absolute(), option("--out", "")
    fine, boards = "--fine" in a, "--used" in a
    names = [q for q in a[1:] if q not in ("--fine", "--used")]
    odd = [q for q in names if q.startswith("--")]
    if odd or not (film / "things").is_dir() or not (boards or names):
        print(f"CANNOT RUN: {'no such word: ' + ', '.join(odd) if odd else f'{film} has no folder things' if not (film / 'things').is_dir() else 'which things? Or --used'}")
        return 2
    try:
        if boards:
            todo = used(film, names)
        else:
            todo = {}
            for q in names:
                n, _, s = q.partition(":")
                todo.setdefault(n, {})[json.dumps(json.loads(s) if s else {})] = [True, ""]
    except (ValueError, KeyError, FileNotFoundError) as e:     # a state that is no JSON, a storyboard without shots, or no boards and no print
        print(f"CANNOT RUN: {type(e).__name__}: {e}")
        return 2
    lost = [n for n in [*todo, *(names if boards else ())] if n not in todo or not any((film / "things" / f"{n}{e}").exists() for e in (".py", ".png"))]
    if lost and not boards:
        print(f"CANNOT RUN: {film.name}/things has no {', '.join(lost)}")
        return 2
    for n in lost:
        print(f"{n:16s} " + ("has no drawing yet: the film shows a grey box" if n in todo else "is not used"))
        todo.pop(n, None)
    n = sum(map(len, todo.values()))
    if not n:
        print("CANNOT RUN: nothing to draw")
        return 2
    if not fine:
        # Painted pieces: small ones, kept under a name of their own. The look itself is never changed for a quick picture:
        # it is part of the name of every painted piece, so all of them would be painted again, and the good ones thrown away
        os.environ.setdefault("DRAFT", ".25")
    if (film / "look.json").exists():
        os.environ.setdefault("KIT_LOOK", str(film / "look.json"))
    sys.path.append(str(film))                                 # before anything of toon is loaded: a film may have a folder toon of its own
    from night.drawing import Canvas, play
    from toon import pen
    from toon.sheet import sheet
    pen.wash(Canvas(), pen.box(0, 0, 9, 9), "ink")            # the clouds in the paint are made once, some seconds: they are nobody's fault
    cells, wrong = [], 0
    for name, states in todo.items():
        first = ask(film, name, [json.loads(next(iter(states)))])[0][1]      # how large it is, so that its lines are drawn for the size they are seen in
        k = min(w * .9 / max(first.box.width(), 1), (h - 34) * .9 / max(first.box.height(), 1)) if first else 1.
        rows = ask(film, name, [json.loads(s) for s in states], k)
        boxes = [d.box for _, d, _, _ in rows if d]
        x0, y0, x1, y1 = part or ((min(b.left() for b in boxes), min(b.top() for b in boxes), max(b.right() for b in boxes), max(b.bottom() for b in boxes)) if boxes else (0, 0, 1, 1))
        k = min(w * .92 / max(x1 - x0, 1), (h - 34) * .92 / max(y1 - y0, 1))
        for (s, d, t, bad), (_, where) in zip(rows, states.values()):
            if bad:
                wrong += 1
                print(f"{name:16s} {short(s) or 'no words'}: " + "; ".join(f"{q} {v}" for q, v in bad.items()) + (f"   ({where})" if where else ""))

            def one(c, d=d, k=k, x=w / 2 - k * (x0 + x1) / 2, y=h / 2 + 15 - k * (y0 + y1) / 2):
                if d:
                    c.translate(x, y)
                    c.scale(k, k)
                    play(c, d.ops + d.front)
            cells.append(("! " * bool(bad) + f"{name}  {short(s)}"[:max(8, w // 10)], one))
        high = [(d.box.height(), (short(s) or "no words") + (f" ({where})" if where else "")) for (s, d, _, _), (begins, where) in zip(rows, states.values()) if d and begins]
        if high and max(high)[0] > 1.03 * min(high)[0]:
            wrong += 1
            print(f"{name:16s} other size: {min(high)[0]:.0f} high with {min(high)[1]}, {max(high)[0]:.0f} with {max(high)[1]}")
    out = Path(out) if out else film / "out" / "things.png"
    sheet(out, cells, w, h, min(cols, len(cells)), paper=fine)
    print(f"{'LOOK' if wrong else 'OK'} {n} picture{'s' * (n > 1)} of {len(todo)} thing{'s' * (len(todo) > 1)}" + (f", {wrong} remark{'s' * (wrong > 1)}" if wrong else ""))
    return int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
