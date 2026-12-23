"""See drawings side by side. This is how you work: draw, look, change, look again.

    python look.py OUT.jpg [w=640] [cols=3] [box=x,y,w,h] WHAT …

WHAT    sprout@24         frame 24 of the shot called sprout
        sprout@0:84:12    every 12th frame from 0 up to 84
        120               film frame 120, whatever shot that is
        hand:stem@0       ONE hand, palm and back, and the line of code that draws it: w=700 is large. @1: it comes from the viewer's right
        hands@0 hands@1 hands@2 uses@0 uses@1 arms@0 cast@0    the reference sheets: all hands, people who use them, arms, people
        Which hand do I need?   python hands.py find "she holds a glass"
w       width of one picture.  box: look closely at a part of the field, in its own 1920 x 1080 units"""
import math
import sys
from pathlib import Path


def wanted(words):
    """The list of (shot, frame) that the words ask for."""
    import film
    out = []
    for q in words:
        name, _, r = q.rpartition("@")
        v = [int(x) for x in r.split(":")]
        for f in range(*v) if len(v) > 1 else v:
            if name.startswith("hand:"):
                film.load()
                import hands
                import sheets
                if name[5:] not in hands.HANDS:
                    raise SystemExit(f"no hand called {name[5:]}. There are: {' '.join(hands.HANDS)}")
                s, g = sheets.one_hand(name[5:]), f
                print(hands.how(name[5:]))
            else:
                s, g = (film.find(name), f) if name else film.where(f)
            if not 0 <= g < s.n:
                raise SystemExit(f"{s.name} has frames 0 to {s.n - 1}, not {g}")
            out.append((s, g))
    return out


def sheet(out, todo, w=640, cols=3, box=None, tag=True):
    """Draw the frames and write them to one picture."""
    import cv2
    import film
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)                               # a drawing that fails must not leave yesterday's picture behind
    tiles = []
    for s, f in todo:
        a, holes, _ = film.frame(s, f, w, box or getattr(s, "box", None))
        a = a.copy()
        if tag:
            t = f"{s.name}@{f}"
            cv2.rectangle(a, (0, 0), (12 + 9 * len(t), 20), (20, 14, 22), -1)
            cv2.putText(a, t, (5, 15), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 238, 150), 1, cv2.LINE_AA)
        if holes:
            print(f"not painted everywhere: {s.name}@{f}, {holes} pixels")
        tiles.append(a)
    join(out, tiles, cols)


def join(out, tiles, cols):
    """Write pictures of one size to one picture."""
    import cv2
    import numpy as np
    cols = min(cols, len(tiles))
    h, w = (max(a.shape[i] for a in tiles) for i in (0, 1))
    im = np.full((math.ceil(len(tiles) / cols) * (h + 6) - 6, cols * (w + 6) - 6, 3), 24, "u1")
    for j, a in enumerate(tiles):
        y, x = j // cols * (h + 6), j % cols * (w + 6)
        im[y:y + a.shape[0], x:x + a.shape[1]] = a
    cv2.imwrite(str(out), im[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"{out}  {im.shape[1]} x {im.shape[0]}, {len(tiles)} pictures")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or not a[0].lower().endswith((".jpg", ".png")):
        raise SystemExit(__doc__)
    opt = dict(v.split("=") for v in a[1:] if "=" in v)
    todo = wanted([v for v in a[1:] if "=" not in v])
    if len(todo) > 48:
        raise SystemExit("48 pictures at most in one look")
    sheet(a[0], todo, int(opt.get("w", 640)), int(opt.get("cols", 3)), tuple(float(v) for v in opt["box"].split(",")) if "box" in opt else None)
