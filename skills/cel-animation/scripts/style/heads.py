#!/usr/bin/env python3
"""heads.py: where eyes, nose, mouth, chin and hair sit in the heads of a style. A grid is laid over stills that were kept, points are read by eye, the program makes ranges of them.
Your own heads are read through the same grid and held against the ranges, so it does not matter which program drew them.

  heads.py grid KIT PICTURE OUT.jpg --view 34|front|side --kind m|w --eyes x,y,x,y --chin x,y [--top x,y] [--flip] [--own]
                                     first a guess in pixels: the middles of both eyes, chin, top of the hair. --flip: the face looks right. --own: it is your own drawing
  heads.py grid KIT PICTURE OUT.jpg --plain        the picture with its pixels, for the guess
  heads.py grid KIT PICTURE OUT.jpg --again 1      another scale, place and slant of the grid: a second reading that cannot copy the first
  heads.py store KIT READINGS.txt [--again 1]      one line a picture, pixels of the grid picture:  frame12: top 510,45; en1 1497,295; j 1445,1085 1520,1030; - neck lies in the collar
  heads.py ranges KIT                writes KIT/heads.json: low, middle, high, number of stills, reading error
  heads.py check KIT [NAME ...]      your own heads against the ranges; ends with 1 if something lies outside

Units: 0 = top of the hair, 1 = chin. Across, 0 = inner corner of the far eye (34), middle between the eyes (front), tip of the nose (side). Faces look left.
Points (n = near eye, or right in the picture; f = far, or left):
  top, hair (hairline)   en1 en2 en3 en4, ef1 ... (eye: inner corner, outer corner without lashes, highest point of the opening, lowest)   bn1 bn2 bn3, bf1 ... (brow: inner end, highest, outer end)
  nt nb (nose: tip, lowest point)   m1 m2 m3 (mouth: left, right, middle)   chin   j (contour of the near jaw, several points from the chin up; jl: the other side of a front face)
  c1 (contour beside the far eye)   e1 e2 (ear: top, bottom; in profile also e3 e4: front, back)   k1 k2 (neck just under the chin)   profile: br nr cf bk (brow ridge, root of the nose, front of the chin, back of the head)
  dome (outline of the hair left and right of a cut, if the picture cuts the top of the hair; instead of top)       What cannot be read is left out, with the reason after "- "
Pictures and readings of other people's stills stay in KIT/bench. KIT/heads.json holds only ranges.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys
    from pathlib import Path
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
    import right_python; right_python.go()
import argparse
import json
import math
import sys
import zlib
from pathlib import Path

import cv2
import numpy as np

cv2.setNumThreads(1)
JAW = (.03, .06, .09, .12, .16, .22, .30)                      # heights above the chin at which the contour of the jaw is read
NAMES = {"34": "three-quarter", "front": "front", "side": "profile"}
WIN = {"34": ((-.40, -.06, .72, 1.16), (-.17, .36, .36, .69), (-.15, .64, .38, .97)),                    # the whole head, then twice as large: eyes and nose, mouth
       "front": ((-.54, -.06, .54, 1.16), (-.30, .36, .30, .69), (-.22, .64, .22, .97)),
       "side": ((-.12, -.06, 1.04, 1.16), (-.03, .36, .42, .69), (-.05, .64, .40, 1.03))}
K = 820                                                        # pixels to a head in the grid picture
ENOUGH = 6                                                     # stills a range needs before it may call somebody outside
T95 = {2: 12.71, 3: 4.30, 4: 3.18, 5: 2.78, 6: 2.57, 7: 2.45, 8: 2.37, 9: 2.31, 10: 2.26, 12: 2.20, 15: 2.15, 20: 2.09, 30: 2.05}
HEIGHTS = ("eyes: height", "hairline", "mouth: height", "nose: base height", "ear: top", "ear: bottom")   # do not change when the head turns: a view with few stills borrows them


def stop(text):
    print("CANNOT RUN: " + text)
    raise SystemExit(2)


class Frame:
    """Head units <-> pixels. o: pixel of 0,0. k: pixels to a head. roll: lean of the head, degrees clockwise. flip: the face looks right and is mirrored."""
    def __init__(s, o, k, roll=0., flip=False):
        s.o, s.k, s.roll, s.flip = [float(v) for v in o], float(k), float(roll), bool(flip)

    def mat(s):
        c, n, f = math.cos(math.radians(s.roll)) * s.k, math.sin(math.radians(s.roll)) * s.k, -1 if s.flip else 1
        return np.array([[c * f, -n, s.o[0]], [n * f, c, s.o[1]]])

    def px(s, P):
        P = np.atleast_2d(np.asarray(P, float))
        return P @ s.mat()[:, :2].T + s.mat()[:, 2]

    def un(s, Q):
        m = s.mat()
        return (np.atleast_2d(np.asarray(Q, float)) - m[:, 2]) @ np.linalg.inv(m[:, :2]).T

    def view(s, a, box, k):
        """The head upright: the box (u0, v0, u1, v1) at k pixels to a head."""
        u0, v0, u1, v1 = box
        m = s.mat()
        M = np.column_stack([m[:, :2] / k, m[:, :2] @ [u0 + .5 / k, v0 + .5 / k] + m[:, 2] - .5])
        return cv2.warpAffine(a, M, (round((u1 - u0) * k), round((v1 - v0) * k)), flags=cv2.WARP_INVERSE_MAP | (cv2.INTER_CUBIC if k > s.k else cv2.INTER_AREA), borderValue=(128, 128, 128))

    def dump(s):
        return dict(o=[round(v, 4) for v in s.o], k=round(s.k, 4), roll=round(s.roll, 3), flip=s.flip)


def compose(S, f):
    return Frame(S.px([f.o])[0], S.k * f.k, S.roll - f.roll if S.flip else S.roll + f.roll, S.flip)


def guess(eyes, chin, top=None, eye=.55, flip=False, view="34"):
    """A first frame from a few pixels."""
    a, b, c = np.array(eyes[:2], float), np.array(eyes[2:], float), np.array(chin, float)
    a, b = (a, b) if a[0] < b[0] else (b, a)
    roll = math.atan2(b[1] - a[1], b[0] - a[0])
    ex, ey, m = np.array([math.cos(roll), math.sin(roll)]), np.array([-math.sin(roll), math.cos(roll)]), (a + b) / 2
    k = float((c - np.array(top, float)) @ ey) if top is not None else float((c - m) @ ey) / (1 - eye)
    z = (b if flip else a) + ex * k * (-.05 if flip else .05) if view == "34" else m
    return Frame(z + ey * float((c - z) @ ey) - ey * k, k, math.degrees(roll), flip)


def dome(D, ex, ey):
    """Height of the top of the hair where the picture cuts it: top of the circle through points of its outline left and right of the cut. Tried on six heads whose top can be seen: right to .02 of a head."""
    D = np.array(D, float)
    x, y = D @ ex, D @ ey
    a, b, c = np.linalg.lstsq(np.stack([2 * x, 2 * y, np.ones(len(x))], 1), x * x + y * y, rcond=None)[0]
    return b - math.sqrt(c + a * a + b * b)


def fit(P, view, eye=None):
    """The frame of a head from its points. It stands upright when both eyes lie on one level; a profile, when root of the nose and front of the chin lie on one vertical. The same rule for stills and for your own."""
    A = lambda k: np.array(P[k], float)
    level = lambda e: np.mean([A(e + i) for i in "134"], 0)
    d = A("cf") - A("nr") if view == "side" else level("en") - level("ef")
    roll = math.atan2(-d[0], d[1]) if view == "side" else math.atan2(d[1], d[0])
    ex, ey, c = np.array([math.cos(roll), math.sin(roll)]), np.array([-math.sin(roll), math.cos(roll)]), A("chin")
    e = (A("en1") + A("en2")) / 2 if view == "side" else (level("en") + level("ef")) / 2
    k = float((c - A("top")) @ ey) if P.get("top") is not None else float(c @ ey - dome(P["dome"], ex, ey)) if P.get("dome") else float((c - e) @ ey) / (1 - (eye or .55))
    z = A("nt") if view == "side" else A("ef1") if view == "34" else (A("en1") + A("ef1")) / 2
    return Frame(c - ey * k + ex * float((z - c) @ ex), k, math.degrees(roll))


def head(P, view, eye=None):
    """The same points in head units. The contour of the jaw becomes its distance across at the heights JAW."""
    f = fit(P, view, eye)
    Q = {k: tuple(f.un(v)[0]) for k, v in P.items() if v is not None and k not in ("j", "jl", "dome")}
    for s in ("j", "jl"):
        if P.get(s):
            g = sorted((f.un(p)[0] for p in P[s]), key=lambda p: -p[1])
            y, x = np.array([1 - p[1] for p in g]), np.array([p[0] for p in g])
            Q[s] = [float(np.interp(h, y, x)) if y.min() - .012 <= h <= y.max() + .012 else None for h in JAW]
    return Q


def measures(Q, view):
    """{name: value} in head units. What cannot be read is not there."""
    M = {}
    u, v = lambda k: Q[k][0], lambda k: Q[k][1]

    def put(name, need, f):
        if all(k in Q for k in need.split()):
            M[name] = float(f())
    put("hairline", "hair top", lambda: v("hair"))
    put("ear: top", "e1", lambda: v("e1"))
    put("ear: bottom", "e2", lambda: v("e2"))
    put("neck: width", "k1 k2", lambda: abs(u("k2") - u("k1")))
    put("nose: base height", "nb", lambda: v("nb"))
    if view == "front":
        def both(name, need, g):                               # the mean of both halves, or the one that can be read
            X = [g(s, d) for s, d in (("n", 1), ("f", -1)) if all(k.replace("*", s) in Q for k in need.split())]
            if X:
                M[name] = float(np.mean(X))
        both("eyes: height", "e*1 e*2 top", lambda s, d: (v(f"e{s}1") + v(f"e{s}2")) / 2)
        both("eye: width", "e*1 e*2", lambda s, d: d * (u(f"e{s}2") - u(f"e{s}1")))
        both("eye: opening", "e*3 e*4", lambda s, d: v(f"e{s}4") - v(f"e{s}3"))
        both("eye: outer corner higher by", "e*1 e*2", lambda s, d: v(f"e{s}1") - v(f"e{s}2"))
        both("brow: length", "b*1 b*3", lambda s, d: d * (u(f"b{s}3") - u(f"b{s}1")))
        both("brow: inner end lower by", "b*1 b*2", lambda s, d: v(f"b{s}1") - v(f"b{s}2"))
        both("brow above the lid", "b*2 e*3", lambda s, d: v(f"e{s}3") - v(f"b{s}2"))
        put("between the eyes", "en1 ef1", lambda: u("en1") - u("ef1"))
        put("between the eyes : eye, width", "en1 en2 ef1 ef2", lambda: 2 * (u("en1") - u("ef1")) / (u("en2") - u("en1") + u("ef1") - u("ef2")))
        put("mouth: height", "m3", lambda: v("m3"))
        put("mouth: width", "m1 m2", lambda: u("m2") - u("m1"))
        for i, a in enumerate(JAW):
            if Q.get("j") and Q.get("jl") and None not in (Q["j"][i], Q["jl"][i]):
                M[f"face: width {a:.2f} above the chin"] = Q["j"][i] - Q["jl"][i]
        return M
    near, brow = ("near eye", "near brow") if view == "34" else ("eye", "brow")
    put(f"{near}: width", "en1 en2", lambda: u("en2") - u("en1"))
    put(f"{near}: opening", "en3 en4", lambda: v("en4") - v("en3"))
    put(f"{near}: outer corner higher by", "en1 en2", lambda: v("en1") - v("en2"))
    put(f"{brow}: inner end across", "bn1", lambda: u("bn1"))
    put(f"{brow}: outer end across", "bn3", lambda: u("bn3"))
    put(f"{brow} above the lid", "bn2 en3", lambda: v("en3") - v("bn2"))
    put("nose: tip height", "nt", lambda: v("nt"))
    put("chin: across", "chin", lambda: u("chin"))
    for i, a in enumerate(JAW):
        if Q.get("j") and Q["j"][i] is not None:
            M[f"jaw: {a:.2f} above the chin"] = Q["j"][i]
    if view == "34":
        put("eyes: height", "en1 en2 ef1 ef2 top", lambda: (v("en1") + v("en2") + v("ef1") + v("ef2")) / 4)
        put("between the eyes", "en1", lambda: u("en1"))
        put("far eye: width", "ef2", lambda: -u("ef2"))
        put("far eye: opening", "ef3 ef4", lambda: v("ef4") - v("ef3"))
        put("far eye : near eye, width", "ef2 en1 en2", lambda: -u("ef2") / (u("en2") - u("en1")))
        put("skin outside the far eye", "c1 ef2", lambda: u("ef2") - u("c1"))
        put("nose: tip across", "nt", lambda: u("nt"))
        put("nose: base below the tip", "nt nb", lambda: v("nb") - v("nt"))
        put("mouth: height", "m3", lambda: v("m3"))
        put("mouth: middle across", "m1 m2", lambda: (u("m1") + u("m2")) / 2)
        put("mouth: width", "m1 m2", lambda: u("m2") - u("m1"))
        return M
    put("eyes: height", "en1 en2 top", lambda: (v("en1") + v("en2")) / 2)
    put("eye: front edge behind the tip", "en1", lambda: u("en1"))
    put("nose: root behind the tip", "nr", lambda: u("nr"))
    put("nose: root height", "nr", lambda: v("nr"))
    put("brow ridge behind the tip", "br", lambda: u("br"))
    put("mouth: height", "m1 m2", lambda: (v("m1") + v("m2")) / 2)
    put("mouth: front behind the tip", "m1", lambda: u("m1"))
    put("ear: front edge", "e3", lambda: u("e3"))
    put("head: depth", "bk", lambda: u("bk"))
    return M


# ---------------------------------------------------------------- the grid
def text(a, s, p, z=.36, c=(255, 255, 255)):
    cv2.putText(a, s, p, 0, z, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(a, s, p, 0, z, c, 1, cv2.LINE_AA)


def lay(a, box, k, thin, thick):
    """Grid over an upright head. The colour changes at every thick line, so that nobody slips by a line."""
    u0, v0, u1, v1 = box
    o, (h, w), n = a.copy(), a.shape[:2], lambda x: int(round(x / thin))
    colour = lambda i: (0, 0, 255) if i in (0, n(1)) else (255, 60, 255) if i % n(thick) == 0 else (255, 255, 0)
    for i in range(n(u0), n(u1) + 1):
        x = int(round((i * thin - u0) * k))
        cv2.line(o, (x, 0), (x, h), colour(i) if i else (0, 0, 255), 1)
    for i in range(n(v0), n(v1) + 1):
        y = int(round((i * thin - v0) * k))
        cv2.line(o, (0, y), (w, y), colour(i), 1)
    t, f = cv2.addWeighted(o, .34, a, .66, 0), lambda x: f"{x:.2f}".replace("0.", ".") if abs(x) > 1e-6 else "0"
    for i in range(math.ceil(u0 / thick - 1e-6), math.floor(u1 / thick + 1e-6) + 1):
        for y in (10, h // 2, h - 4):
            text(t, f(i * thick), (int((i * thick - u0) * k) - 9, y), .34, (255, 200, 255))
    for i in range(math.ceil(v0 / thick - 1e-6), math.floor(v1 / thick + 1e-6) + 1):
        for x in (1, w // 2, w - 26):
            text(t, f(i * thick), (x, int((i * thick - v0) * k) + 4), .34, (200, 255, 255))
    return t


def shake(f, name, n):
    """Another frame, for a reading that must not remember the first one."""
    a = np.random.RandomState((zlib.crc32(name.encode()) + 7919 * n) % 2 ** 31).uniform(-1, 1, 4)
    a = np.sign(a) * (.4 + .6 * np.abs(a))
    return compose(f, Frame((.03 * a[0], .03 * a[1]), 1 + .06 * a[2], 2.6 * a[3]))


def units(x, y, view):
    """Pixel of a grid picture -> head units of its grid."""
    a, b, c = WIN[view]
    wide, high, x, y = round((a[2] - a[0]) * K) + 6, round((b[3] - b[1]) * 2 * K), x + .5, y + .5
    if x < wide:
        return a[0] + x / K, a[1] + y / K
    q, y = (b, y) if y < high + 3.5 else (c, y - high - 6)
    return q[0] + (x - wide) / (2 * K), q[1] + y / (2 * K)


# ---------------------------------------------------------------- what was read
def book(kit):
    f = Path(kit) / "bench" / "heads.json"
    return f, json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def write(f, M):
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in M.items()) + "\n}\n", encoding="utf-8")


def frame_of(m):
    S = Frame(**m["frame"])
    return compose(S, fit(m["p"], m["view"], m.get("eye"))) if m.get("p") else S


def grid(a):
    im, name = cv2.imread(a.picture), Path(a.picture).stem
    if im is None:
        stop(f"'{a.picture}' is no picture that can be opened.")
    f, M = book(a.kit)
    if a.plain:
        k = min(1500 / im.shape[1], 1000 / im.shape[0])
        t = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        for v in range(0, max(im.shape[:2]), 50):
            q = int(v * k)
            cv2.line(t, (q, 0), (q, 2000), (255, 60, 255), 1), cv2.line(t, (0, q), (2000, q), (255, 60, 255), 1)
            text(t, str(v), (q - 9, 10)), text(t, str(v), (0, q + 4))
        cv2.imwrite(a.out, t)
        return 0
    n = lambda s: [float(x) for x in s.split(",")] if s else None
    if a.eyes:
        if not (a.chin and a.view and a.kind):
            stop("the first guess needs --view, --kind, --eyes and --chin (and --top, if one sees the top of the hair).")
        if name in M and M[name].get("p"):
            stop(f"'{name}' has been read already, and its grid would move. Take it out of {f} first, or read it again with --again 1.")
        M[name] = dict(view=a.view, kind=a.kind, own=a.own, frame=guess(n(a.eyes), n(a.chin), n(a.top), flip=a.flip, view=a.view).dump())
        write(f, M)
    if name not in M:
        stop(f"'{name}' is not known yet. Give a first guess: --view --kind --eyes --chin --top. --plain shows the pixels.")
    view, F = M[name]["view"], frame_of(M[name])
    F = shake(F, name, a.again) if a.again else F
    b = WIN[view]
    A, R = lay(F.view(im, b[0], K), b[0], K, .02, .1), [lay(F.view(im, q, 2 * K), q, 2 * K, .01, .05) for q in b[1:]]
    T = np.full((max(A.shape[0], sum(r.shape[0] for r in R) + 6), A.shape[1] + 6 + max(r.shape[1] for r in R), 3), 30, np.uint8)
    T[:A.shape[0], :A.shape[1]], y = A, 0
    for r in R:
        T[y:y + r.shape[0], A.shape[1] + 6:A.shape[1] + 6 + r.shape[1]] = r
        y += r.shape[0] + 6
    text(T, f"{name} {NAMES[view]}" + (f" reading {a.again + 1}" if a.again else ""), (4, T.shape[0] - 16), .5, (0, 255, 255))
    cv2.imwrite(a.out, T, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(f"{a.out}: read the points and store them (heads.py store {a.kit} READINGS.txt" + (f" --again {a.again})" if a.again else ")"))
    return 0


def store(a):
    (f, M), n = book(a.kit), 0
    for line in Path(a.picture).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line[0] == "#":
            continue
        name, said = (x.strip() for x in line.split(":", 1))
        m, P = M.get(name) or stop(f"'{name}' has no grid yet."), {}
        for part in (p.split() for p in said.split(";")):
            if not part:
                continue
            if part[0] == "-":
                m["left out"] = " ".join(part[1:])
                continue
            q = [[round(v, 4) for v in units(*map(float, p.split(",")), m["view"])] for p in part[1:]]
            P[part[0]] = q if part[0] in ("j", "jl", "dome") else q[0]
        lost = [k for k in (("chin", "nr", "cf", "nt", "en1", "en2") if m["view"] == "side" else ("chin", *(e + i for e in ("en", "ef") for i in "134"))) if k not in P]
        if lost:
            stop(f"'{name}': without {', '.join(lost)} nobody knows how the head stands.")
        if a.again:
            m["again"] = dict(frame=shake(frame_of(m), name, a.again).dump(), p=P)
        elif m.get("p") and m["p"] != P:
            stop(f"'{name}' has been read already and its grid has moved since. Store a second reading with --again 1.")
        else:
            m["p"] = P
        n += 1
    write(f, M)
    print(f"{n} readings stored in {f}")
    return 0


# ---------------------------------------------------------------- ranges
def signed(k):
    return any(w in k for w in ("across", "higher by", "lower by"))                                       # these can fall below 0, everything else is a length


def group(k):
    return "jaw" if k[:4] in ("jaw:", "face") else "ratio" if " : " in k else "point"


def errors(M):
    """The reading error of every measure from the heads that were read twice: half of the mean square difference. Few are read twice, so three pairs' worth of all measures of the same kind are mixed into each one."""
    D, S = {}, {}
    for m in M.values():
        if m.get("again") and m.get("p"):
            a, b = (measures(head(p, m["view"], m.get("eye")), m["view"]) for p in (m["p"], m["again"]["p"]))
            for k in a:
                if k in b:
                    D.setdefault(k, []).append(b[k] - a[k])
                    S.setdefault(group(k), []).append(b[k] - a[k])
    S = {k: float(np.mean(np.square(d)) / 2) for k, d in S.items()}
    return lambda k: math.sqrt((sum(x * x for x in D.get(k, [])) / 2 + 3 * S.get(group(k), 0.)) / (len(D.get(k, [])) + 3)) if S.get(group(k)) else None


def span(v, err, length):
    """low, mid, high, n, err, and fence: between which values ANOTHER kept still would lie in 19 of 20 cases (wide when there are few)."""
    v = np.sort(np.array(v, float))
    r = dict(low=v[0], mid=float(np.median(v)), high=v[-1], n=len(v), err=err)
    if len(v) > 1:
        w = np.log(v) if length and v[0] > 0 else v
        q = T95[max(k for k in T95 if k <= len(v))] * w.std(ddof=1) * math.sqrt(1 + 1 / len(v))
        a, b = min(w[0], w.mean() - q), max(w[-1], w.mean() + q)
        a, b = (math.exp(a), math.exp(b)) if length and v[0] > 0 else (a, b)
        r["fence"] = [round(a - (err or 0), 4), round(b + (err or 0), 4)]
    return {k: round(float(x), 4) if isinstance(x, (float, np.floating)) else x for k, x in r.items()}


def ranges(a):
    f, M = book(a.kit)
    real = {k: m for k, m in M.items() if not m.get("own") and m.get("p")}
    if len(real) < 3:
        stop(f"{len(real)} heads of real stills have been read. Below {ENOUGH} of one view and kind a range decides nothing.")
    E, V = errors(M), {}
    for m in real.values():
        for k, x in measures(head(m["p"], m["view"], m.get("eye")), m["view"]).items():
            for view, kind in [(m["view"], m["kind"]), (m["view"], "both")] + [("any", m["kind"])] * (k in HEIGHTS):
                V.setdefault(view, {}).setdefault(kind, {}).setdefault(k, []).append(x)
    R = {view: {kind: {k: span(v, E(k), not signed(k)) for k, v in sorted(X.items())} for kind, X in Y.items()} for view, Y in V.items()}
    twice = sum(bool(m.get("again")) for m in M.values())
    R["_"] = dict(heads=len(real), read_twice=twice, unit="share of the height of the head: 0 = top of the hair, 1 = chin")
    lines = json.dumps(R, ensure_ascii=False, indent=1)
    (Path(a.kit) / "heads.json").write_text(lines + "\n", encoding="utf-8")
    print(f"{len(real)} heads, {twice} of them read twice" + ("" if twice else ". Read three of them again (--again 1): without a reading error nobody knows what a difference is worth"))
    print(f"written: {Path(a.kit) / 'heads.json'}")
    return 0


def where(R, view, kind, k):
    """The range that judges: own view and kind; with too few stills the same kind over all views (heights), then both kinds."""
    C = [(R.get(v, {}).get(g, {}).get(k), t) for v, g, t in ((view, kind, ""), ("any", kind, "all views"), (view, "both", "men and women"))]
    C = [c for c in C if c[0] and "fence" in c[0]]
    return next((c for c in C if c[0]["n"] >= ENOUGH), max((c for c in C if c[0]["n"] >= 3), key=lambda c: c[0]["n"], default=(None, "")))


def verdict(x, r):
    """in: between the lowest and the highest still. edge: beyond them, but another kept still might lie there. out: beyond the fence too."""
    d, e = max(r["low"] - x, x - r["high"], 0.), r.get("err") or 0.
    return "in" if d <= 0 else "out" if d > 2 * e and r["n"] >= ENOUGH and not r["fence"][0] <= x <= r["fence"][1] else "edge"


def load(kit):
    p = Path(kit) / "heads.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else stop(f"there is no {p}. Make it with: heads.py ranges {kit}")


def check(a):
    M, R = book(a.kit)[1], load(a.kit)
    mine = {k: m for k, m in M.items() if m.get("own") and m.get("p") and (not a.names or k in a.names)}
    if not mine:
        stop("none of your own heads has been read yet (heads.py grid KIT PICTURE OUT.jpg --own ...).")
    out, lean = 0, {}
    for name, m in mine.items():
        rows = []
        for k, x in measures(head(m["p"], m["view"], m.get("eye")), m["view"]).items():
            r, whose = where(R, m["view"], m["kind"], k)
            if not r:
                continue
            v = verdict(x, r)
            lean.setdefault(k, []).append((x - r["mid"]) / max(1e-6, r["high"] - r["low"]))
            if v != "in":
                rows.append(f"{'OUTSIDE' if v == 'out' else 'edge   '} {k:32s} {x:.3f}, the stills {r['low']:.3f} to {r['high']:.3f}, middle {r['mid']:.3f}, of {r['n']}" + (f" ({whose})" if whose else ""))
            out += v == "out"
        print(f"{name} ({NAMES[m['view']]}): " + (f"{sum(r.startswith('OUT') for r in rows)} outside, {sum(r.startswith('edge') for r in rows)} at the edge" if rows else "all inside"))
        print("".join("  " + r + "\n" for r in sorted(rows, reverse=True)), end="")
    same = [(k, float(np.mean(d))) for k, d in lean.items() if len(d) >= 4 and abs(np.mean(d)) > .3 and min(np.sign(d)) == max(np.sign(d))]
    for k, d in same:                                          # each one inside, and yet all on the same side: that is a habit of the kit, not of one person
        print(f"LOOK: all {len(lean[k])} of your heads lie on the {'high' if d > 0 else 'low'} side in '{k}'. That sits in the shared construction, not in one person.")
    return 1 if out else 0


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["grid", "store", "ranges", "check"])
    p.add_argument("kit")
    p.add_argument("picture", nargs="?")
    p.add_argument("names", nargs="*")
    for k in ("eyes", "chin", "top"):
        p.add_argument("--" + k)
    p.add_argument("--view", choices=list(NAMES))
    p.add_argument("--kind", choices=["m", "w"], help="men and women have ranges of their own; use the two letters for any two builds")
    p.add_argument("--flip", action="store_true")
    p.add_argument("--own", action="store_true")
    p.add_argument("--plain", action="store_true")
    p.add_argument("--again", type=int, default=0)
    a = p.parse_intermixed_args(argv)
    if a.what == "check":
        a.names = [n for n in [a.picture, *a.names] if n]
    elif a.what == "grid":
        a.out = a.names[0] if a.names else stop("where shall the grid picture go? heads.py grid KIT PICTURE OUT.jpg ...")
    elif a.what == "store" and not a.picture:
        stop("which file has the readings? heads.py store KIT READINGS.txt")
    return dict(grid=grid, store=store, ranges=ranges, check=check)[a.what](a)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
