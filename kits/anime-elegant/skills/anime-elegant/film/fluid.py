#!/usr/bin/env python3
"""fluid.py: a shot may be fluid once in a while, a dance, a run, a leap. Is it fluid the way anime is, or has it become a western film, or is it only limited animation? The page for whoever draws it: fluid.md

  fluid.py ID ...                       finished shots: the row of drawings, the numbers, and one word:
                                        FLUID like the archive | LIMITED | WESTERN | HOPS (enough drawings, but wide and tiny steps take turns) | NOT MEASURED, each with its reason
  fluid.py MOVIE [FIRST-LAST]           the same of any movie, as one shot
  fluid.py strip ID OUT.jpg             its drawings in a row, for the eye
  fluid.py proof                        the rows of fluid.md are FLUID, and four rows that were spoilt on purpose are not

The Mac itself (Vision, figure.swift beside this file) says where the figures are. Inside of them two neighbouring pictures are laid onto each other in three ways: as they are, moved like the ground (the camera), moved like the figure; the best one counts. So a held drawing stays a held drawing under any camera.
  new drawing   so much of the lines of the figure are drawn anew: BODY; PART is hair, a hem, a hand
  step          the way of the outline from one drawing to the next, in hundredths of the height of the figure, without the way of the camera
  even          the shorter of two neighbouring steps through the longer one
  ones          the longest row of pictures with a new drawing on every single one

HOW FAR TO BELIEVE IT. The limits were read off 47 shots of 12 Japanese clips and 18 shots of 5 western films. Then six clips that it had not seen: no WESTERN among 33 Japanese shots, but only 5 of 25 western ones were known. So WESTERN is to be believed, and FLUID is no proof: whoever draws like Disney on twos passes. It measures time, not drawing; a body like rubber
only the eye sees. It finds nobody who is smaller than a tenth of the picture or stands in the dark. Without a Mac there is no Vision: then it says NOT MEASURED, and for the gate that is a hint and no fault."""
import hashlib, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
import cv2, numpy as np
M = where.general('stylekit/motion'); HERE = os.path.dirname(os.path.abspath(__file__))
WIDTH, BODY, PART, STAND = 640, .15, .05, 4                       # points of the pictures that are compared; shares of the lines that are new; a drawing that lies so many pictures stands
ONES = 30                                                         # pictures in a row on ones: none of the 47 Japanese shots (dances 12 at most, a running man 24, tapping feet 27), 8 of 18 western ones
HALF, SLOW = .65, 1.20                                            # so much of the time on ones, and the slowest third of the way on ones, too
SWIM = .80                                                        # hundredths: the body never rests and hardly goes, a held pose that swims
FEW, STILL = 8.5, .30                                             # fewer drawings a second, or more of the time in drawings that stand: limited
HOP = .50                                                         # the least even of the Japanese shots has .60
SAME, K3 = np.float64([[1, 0, 0], [0, 1, 0]]), np.ones((3, 3), np.uint8)
warp = lambda im, T, how=cv2.INTER_LINEAR: cv2.warpAffine(im, T, (im.shape[1], im.shape[0]), flags=how, borderMode=cv2.BORDER_REPLICATE)


# ---- pictures and figures ---------------------------------------------------------------------------------------------------------
def tool():
    """The little program that asks Vision, built once"""
    if sys.platform != 'darwin': raise OSError('without a Mac there is no Vision')
    src = HERE + '/figure.swift'; d = os.path.join(tempfile.gettempdir(), 'anime-elegant'); os.makedirs(d, exist_ok=True); exe = f"{d}/figure-{hashlib.md5(open(src, 'rb').read()).hexdigest()[:8]}"; me = f'{exe}.{os.getpid()}'
    if not os.path.exists(exe): subprocess.run(['swiftc', '-O', src, '-o', me], check=True, capture_output=True); os.replace(me, exe)
    return exe


def look(path, first=0, last=10 ** 9):
    """-> (pictures, WIDTH wide; for each the mask of the figures)"""
    exe = tool()
    with tempfile.TemporaryDirectory(prefix='fluid-') as d:
        cut = f'select=between(n\\,{first}\\,{last}),setpts=N/24/TB,scale=960:-2'; subprocess.run([os.environ.get('FFMPEG', 'ffmpeg'), '-v', 'error', '-y', '-i', path, '-an', '-vf', cut, '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', d + '/n.mp4'], check=True, capture_output=True)
        n, w, h = map(int, subprocess.run([exe, d + '/n.mp4', d + '/f', '320'], check=True, capture_output=True, text=True).stdout.split()); film, L = cv2.VideoCapture(d + '/n.mp4'), []; masks = np.fromfile(d + '/f.mask', np.uint8).reshape(n, 2, h, w)
        while (q := film.read())[0]: L.append(cv2.resize(q[1], (WIDTH, int(round(q[1].shape[0] * WIDTH / q[1].shape[1] / 2)) * 2), interpolation=cv2.INTER_AREA))
    F = []
    for m in masks[:len(L)]:                                      # subject and person together, only the large pieces
        f = (cv2.resize(np.maximum(m[0], m[1]), (WIDTH, L[0].shape[0])) > 127).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(f); F.append(np.isin(lab, 1 + np.nonzero(st[1:, 4] >= .15 * st[1:, 4].max())[0]).astype(np.uint8) if n > 2 else f)
    return L[:len(F)], F


# ---- from one picture to the next -------------------------------------------------------------------------------------------------
def moved(p, q):
    """The movement that takes the marks p to q (shift, turn, size), and how many of them agree"""
    if p is None or len(p) < 8: return None, 0.
    T, fits = cv2.estimateAffinePartial2D(p, q, method=cv2.RANSAC, ransacReprojThreshold=.7, maxIters=300, confidence=.99); return (T, float(fits.mean())) if T is not None else (None, 0.)


def slope(im): g = M.most(im); return cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(g, cv2.CV_32F, 0, 1, scale=.125))


def pair(A, B, fa, fb):
    """Two neighbouring pictures -> {'line': share of the lines of the figure that are new, 'camera': the way of the ground, 'agree', 'lost': the figure is not to be found again}"""
    a, b = (cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (A, B)); ground = 1 - cv2.dilate(fa, K3, iterations=6); own, _ = moved(*M.ways(a, b, mask=cv2.erode(fa, K3, iterations=2) * 255)) if fa.any() else (None, 0.); p, q = M.ways(a, b, mask=ground * 255) if ground.mean() > .08 else (None, None); cam, agree = moved(p, q); best = None
    if p is not None and len(p) >= 8 and np.median(np.hypot(*(q - p).T)) < .12: cam, agree = SAME, 1.
    for T in (SAME, own, cam):
        if T is None or abs(np.hypot(T[0, 0], T[1, 0]) - 1) > .25: continue
        A2, f = (A, fa) if T is SAME else (warp(A, T), warp(fa, T, cv2.INTER_NEAREST)); m = cv2.erode(f & fb, K3)
        if m.sum() < .2 * max(1, fa.sum()): continue
        d = M.most(cv2.absdiff(A2, B)).astype(np.float32) - (0 if T is SAME else M.SLIP * cv2.dilate(slope(B), K3)); d[m == 0] = 0; new = M.spots(d - M.T); lines = ((slope(A2) > 7) | (slope(B) > 7)).astype(np.uint8) & m; s = float(new.sum() / max(1, m.sum()))
        if best is None or s < best[0]: best = s, float((cv2.dilate(new.astype(np.uint8), K3) & lines).sum() / max(1, lines.sum()))
    return dict(line=best[1] if best else 1., camera=cam, agree=agree, lost=best is None)


def way(fa, fb, T):
    """How far the outline of the figure travels, both ways, in points; T: the way of the camera"""
    def edge(f): e = f - cv2.erode(f, K3); e[:2] = e[-2:] = 0; e[:, :2] = e[:, -2:] = 0; return e
    out = []
    for t in [SAME] + ([T] if T is not None else []):
        a, b = edge(warp(fa, t, cv2.INTER_NEAREST)), edge(fb)
        if min(a.sum(), b.sum()) >= 30: far = lambda e: cv2.distanceTransform(1 - e, cv2.DIST_L2, 3); out.append((float(far(a)[b > 0].mean()) + float(far(b)[a > 0].mean())) / 2)
    return min(out) if out else None


def camera(R, i, j):
    """The way of the ground from picture i to picture j, or None if one step of it is not known"""
    T = np.eye(3)
    for r in R[i + 1:j + 1]:
        if r['camera'] is None or r['agree'] < .3: return None
        T = np.vstack([r['camera'], [0, 0, 1]]) @ T
    return T[:2]


# ---- the shot ---------------------------------------------------------------------------------------------------------------------
def drawings(L, F):
    """-> dict(n, kind: for every picture 0 the old drawing, 1 a part of it is new, 2 the body is new; at, hold: where a new body begins and how long it stands; rest: how long nothing at all is new; step, in hundredths of the height; lost)"""
    R = [None] + [pair(L[k - 1], L[k], F[k - 1], F[k]) for k in range(1, len(L))]; n = len(L); v = [0.] + [r['line'] for r in R[1:]] + [0.]
    kind = [0] + [0 if v[i] < PART or v[i] < .4 * max(v[i - 1], v[i + 1]) and v[i] < .6 else 2 if v[i] >= BODY else 1 for i in range(1, n)]      # under a quick camera a held drawing keeps a rest: then it is what lies between two higher ones
    rows = lambda least: (at := [0] + [i for i in range(1, n) if kind[i] >= least], [b - a for a, b in zip(at, at[1:] + [n])]); at, hold = rows(2); high = [int(np.ptp(y)) + 1 for i in at if len(y := np.nonzero(F[i].any(1))[0])]; H = float(np.median(high or [1]))
    return dict(n=n, kind=kind, at=at, hold=hold, rest=rows(1)[1], step=[None if (s := way(F[a], F[b], camera(R, a, b))) is None else 100 * s / H for a, b in zip(at, at[1:])], lost=float(np.mean([r['lost'] for r in R[1:]] or [1.])))


def row_of(hold, most):
    """The longest stretch, in pictures, in which every drawing stands at most so long"""
    best = run = 0
    for h in hold: run = run + h if h <= most else 0; best = max(best, run)
    return best


def numbers(S):
    h, n = np.array(S['hold'], float), S['n']; go = sorted((x / t, t, x) for x, t in zip(S['step'], h) if x); part = np.cumsum([t for _, t, _ in go]) if go else [0]; slow = [t for (_, t, _), c in zip(go, part) if c <= .36 * part[-1]]; q = [min(a, b) / max(a, b) for a, b in zip(S['step'], S['step'][1:]) if a and b]
    return dict(n=n, a_second=round(24 * (len(h) - 1) / n, 1), on1=float(h[h == 1].sum() / n), stands=float(h[h >= STAND].sum() / n), stop=int(max(S['rest'])), ones=row_of(S['hold'], 1), twos=row_of(S['hold'], 2), even=float(np.median(q)) if q else None, step=float(np.median([x for _, _, x in go])) if go else None, slow=float(np.mean(slow)) if slow else None, lost=S['lost'])


def word(q):
    """(word, [reasons])"""
    if q['lost'] > .15 or q['step'] is None: return 'NOT MEASURED', ['the program does not find the figures: too small, too dark, or nobody is there']
    W = []
    if q['ones'] >= ONES: W.append(f"a new drawing on every picture for {q['ones']} pictures in a row; Japanese dances stop at 12, western films go on for 23 to 195")
    if q['on1'] > HALF and (q['slow'] or 9) < SLOW: W.append(f"{100 * q['on1']:.0f} % of the time on ones, and the slow places, too; in the archive a slow drawing stands two pictures or longer")
    if q['step'] < SWIM and q['twos'] >= 36 and q['stop'] <= 3: W.append(f"the body never rests and hardly goes ({q['step']:.1f} hundredths of its height a step): a held pose that swims. Let it stand")
    if W: return 'WESTERN', W
    if q['a_second'] < FEW: W.append(f"{q['a_second']} new drawings of the body a second; the archive has {FEW} and more, the middle 12.9")
    if q['stands'] > STILL: W.append(f"{100 * q['stands']:.0f} % of the time a drawing stands for {STAND} pictures or longer; the archive at most 24 %")
    if W: return 'LIMITED', W
    if q['even'] is not None and q['even'] < HOP: return 'HOPS', [f"enough drawings, {q['a_second']} a second, but a step is only {q['even']:.2f} of its neighbour: wide, tiny, wide. Take out whatever is nearly a copy of the drawing before it, twos are left; two people who dance are one drawing"]
    return 'FLUID', [f"{q['a_second']} new drawings of the body a second, {q['ones']} pictures in a row on ones" + (f", neighbouring steps {q['even']:.2f}" if q['even'] else '')]


def ask(path, first=0, last=10 ** 9):
    """-> (word, [reasons], numbers or None, drawings or None). Whatever goes wrong is said, and then the word is NOT MEASURED"""
    try: S = drawings(*look(path, first, last)); q = numbers(S); return (*word(q), q, S)
    except (OSError, ValueError, subprocess.CalledProcessError) as e: return 'NOT MEASURED', [f'{type(e).__name__}: {(getattr(e, "stderr", None) or str(e))[-160:]}'], None, None


def piece(id): import cut as K; return id if os.path.exists(id) else f'{where.film()}/out/proof/{id}.mp4'
def row(S): k = S['kind']; at = [0] + [i for i in range(1, S['n']) if k[i]]; return ' '.join(f"{b - a}{'p' * (k[a] == 1)}" for a, b in zip(at, at[1:] + [S['n']]))


def strip(path, out, across=16):
    """Every drawing once: its picture, how long it stands, its step to the next one"""
    L, F = look(path); S = drawings(L, F); step = dict(zip(S['at'], S['step'])); I = []
    for a, h in zip(S['at'], S['hold']): im = cv2.resize(L[a], (240, int(240 * L[a].shape[0] / WIDTH)), interpolation=cv2.INTER_AREA); t = f"{a} x{h}" + (f" {step[a]:.1f}" if step.get(a) else ''); [cv2.putText(im, t, (3, 13), 0, .42, (v,) * 3, w, cv2.LINE_AA) for v, w in ((0, 3), (255, 1))]; I.append(im)
    I += [np.zeros_like(I[0])] * (-len(I) % across); cv2.imwrite(out, np.vstack([np.hstack(I[i:i + across]) for i in range(0, len(I), across)]), [1, 88]); print(out)


ROWS = {'a turn': ([6] + [2] * 6 + [1] * 8 + [2] * 6 + [3] * 4 + [6], [1, 2, 3, 5, 8, 10] + [4] * 8 + [5, 3, 1, 2.5, 2, 1.6, 1.3, 1, .8, .6, .5], 'FLUID'), 'a leap': ([2] * 4 + [4] + [2] * 3 + [2, 3, 3] + [2, 2, 2, 1, 2] + [1, 1, 1, 2] + [2] * 8 + [4], [3, 4, 5, 4, 7, 8, 6, 3, 2, 1, 10, 9, 5, 6, 15, 2, 1, 1, 2, 3, 3, 4, 4, 4, 3, 3, 2, 1], 'FLUID'), 'a run': ([2] * 24, ([3, 3.6, 4, 3.4] * 6)[:23], 'FLUID'),
        'a new drawing on every picture for two seconds': ([1] * 48 + [6], [2.] * 48, 'WESTERN'), 'a pose that swims on twos': ([2] * 24, [.4] * 23, 'WESTERN'), 'threes, and it stands': ([3, 3, 3, 12, 3, 3, 3, 14], [4, 5, 3, 1, 4, 5, 2], 'LIMITED'), 'wide, tiny, wide': ([2] * 24, [6, 1] * 11 + [6], 'HOPS')}      # how long each drawing stands, and the steps between them


def made(hold, step): return dict(n=sum(hold), at=[int(x) for x in np.cumsum([0] + hold[:-1])], hold=hold, step=step, rest=hold, lost=0., kind=[])


def proof():
    ok = True
    for name, (hold, step, want) in ROWS.items(): got = word(numbers(made(hold, step)))[0]; ok &= got == want; print(('  ' if got == want else '  WRONG ') + f'{name}: {got}')
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: sys.exit(print(__doc__) or 2)
    if A == ['proof']: sys.exit(proof())
    if A[0] == 'strip': sys.exit(strip(piece(A[1]), A[2]))
    J = [(A[0], *(map(int, A[1].split('-')) if len(A) > 1 else ()))] if os.path.exists(A[0]) else [(piece(a),) for a in A]
    for j in J:
        w, why, q, S = ask(*j); print(f"{os.path.basename(j[0])}: {w}. {'; '.join(why)}")
        if S: print('   each drawing stands', row(S)); print('   steps', ' '.join('-' if s is None else f'{s:.0f}' for s in S['step'])); print('   ' + ', '.join(f'{k} {v:.2f}' if isinstance(v, float) else f'{k} {v}' for k, v in q.items()))
