"""streamer.py: cloth that streams from a point: the ends of a sash, a hair ribbon, a sword knot, a curtain cord, a pennant. Anime draws it like this because it makes a run look fast: narrow at the knot, one S that runs through it from drawing to drawing, the end arrives last, it turns over and shows its shadow side, the end is notched or cut at a slant.

    flies(c, eye, way, t, P, 'ribbon', root=..., long=.80, wide=.058, to=(.45, .10, -.30), end='notch')

    eye     throws a point of the room on the picture: at(points), metre(point), c['fwd']: every body.Body can do that
    way     function: picture (any number, also before the first one) -> the place that pulls the cloth (hips, head, hilt), in metres of the room. The end follows it `lag` pictures late. along({1: place, 13: place}) makes one from the places of a few pictures
    t       this picture
    P       the palette. The name after it needs four tones: 'ribbon', 'ribbon2', 'ribbon3', 'ribbon_' (light, shadow, dark, line)
    root    where the knot sits in this picture; without it: way(t)
    to      metres from the knot to where the end would like to fly (wind, weight). The run itself pulls the cloth back in addition, by the lag
    swing   how far the S goes to either side (metres); beat: pictures in which one S runs through (12: two steps of a run); turns: how often it turns over on its length; seed: no two ends fly alike
    end     'notch' (swallow's tail) or 'slant'

On a posed body in a film: a drawing of your own that lays the cloth under or over posed.draw, with b = posed.bodies(shot, pic)['lady'], way=along({p: posed.bodies(shot, p)['lady'].J3['left hip'] for p in key_poses}).
line(...) gives the middle line alone, in metres of the room: for a check, or for somebody who paints differently. outline(...) the painted shape in the picture."""
import bisect, math
import numpy as np
from body import *
N_ = 34


def along(places):
    """{picture: a place in the room} -> a function for any picture between them. Before the first and after the last one it goes on as it went there: whoever comes running in has run before"""
    T = sorted(places); Q = np.array([places[t] for t in T], float)
    def at(t):
        if len(T) == 1: return Q[0]
        i = min(max(bisect.bisect_right(T, t) - 1, 0), len(T) - 2); return Q[i] + (Q[i + 1] - Q[i]) * (t - T[i]) / (T[i + 1] - T[i])
    return at


def line(eye, way, t, root=None, long=.80, to=(.45, .10, -.30), swing=.085, lag=2., beat=12., seed=0., n=N_):
    """The middle line in this picture. The cloth keeps its length whatever the wind does."""
    U = np.linspace(0, 1, n); to = np.asarray(to, float); now = np.asarray(way(t), float); root = now if root is None else np.asarray(root, float); f = np.asarray(eye.c['fwd'], float); d = to / max(1e-6, np.linalg.norm(to)); s = np.cross(f, d); s /= max(1e-6, np.linalg.norm(s))      # s: across the cloth, in the plane of the picture, so that one sees the S
    P = np.array([root + (np.asarray(way(t - lag * u), float) - now) * u ** .5 + to * (u ** 1.12, u, u ** .86) + s * swing * u ** 1.05 * (1.25 - .3 * u) * math.sin(2 * math.pi * (t / beat - .95 * u) + seed) + f * swing * .5 * u * math.cos(2 * math.pi * (t / beat - .8 * u) + seed) for u in U]); Q = [P[0]]; l = long / (n - 1)
    for a, b in zip(P, P[1:]): v = b - a; Q.append(Q[-1] + v / max(1e-6, np.linalg.norm(v)) * l)
    return np.array(Q)


def shape_(eye, L, t, wide, turns, beat, seed, end):
    """The two edges in the picture, which side one sees (+ the lit one), and the end."""
    U = np.linspace(0, 1, len(L)); k = eye.at(L); m = np.array([eye.metre(p) for p in L]); d = np.gradient(k, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]; n = np.stack([-d[:, 1], d[:, 0]], 1); f = np.cos(2 * math.pi * (turns * (U - .06) - .5 * t / beat) + seed * 1.7); w = (wide / 2 * m * np.interp(U, (0, .10, .34, 1), (.34, .46, .88, 1.)) * np.maximum(.13, np.abs(f) ** .55))[:, None]; A, B = k + n * w, k - n * w; W = float(w[-1, 0]); tip = k[-1]; v = d[-1]
    T = [tip + v * W * 1.1 + n[-1] * W, tip - v * W * .75, tip + v * W * 1.35 - n[-1] * W] if end == 'notch' else [tip + v * W * 1.9 + n[-1] * W * .96, tip - v * W * .1 - n[-1] * W * .98]; return k, A, B, f, T


def outline(eye, way, t, wide=.058, turns=.85, end='notch', beat=12., seed=0., **k): L = line(eye, way, t, beat=beat, seed=seed, **k); _, A, B, f, T = shape_(eye, L, t, wide, turns, beat, seed, end); return np.concatenate([A, T, B[::-1]])


def flies(c, eye, way, t, P, m='ribbon', wide=.058, turns=.85, end='notch', beat=12., seed=0., **k):
    L = line(eye, way, t, beat=beat, seed=seed, **k); K, A, B, f, T = shape_(eye, L, t, wide, turns, beat, seed, end); lit, sh, dk, ln = P[m], P[m + '2'], P[m + '3'], P[m + '_']; n = len(K); cut = [0] + [i for i in range(1, n) if (f[i] > 0) != (f[i - 1] > 0)] + [n - 1]; light = np.array(pen.LIGHT)
    for i, j in zip(cut, cut[1:]):                                                                           # piece by piece from the knot to the end: where it turns over one sees its other side, in shadow
        i0 = max(0, i - 1)
        if j - i0 < 1: continue
        last = j == n - 1; front = f[(i + j) // 2] > 0; S = [(*p, 0) for p in A[i0:j + 1]] + ([(*p, 1) for p in T] if last else []) + [(*p, 0) for p in B[i0:j + 1][::-1]]; S[0], S[j - i0] = (*S[0][:2], 1), (*S[j - i0][:2], 1); e = len(S) - (j - i0) - 1; S[e], S[-1] = (*S[e][:2], 1), (*S[-1][:2], 1); area(c, S, lit if front else sh)
        with inside(c, R0(S)):                                                                              # the edge that lies away from the light is darker, and darker still just before it turns over
            low = B if float(np.mean((A[i0:j + 1] - B[i0:j + 1]) @ light)) > 0 else A; q = K[i0:j + 1] * .45 + low[i0:j + 1] * .55; far_ = low[i0:j + 1] * 1.6 - K[i0:j + 1] * .6; end_ = [(*(far_[-1] + (K[-1] - K[-2]) * 6), 1), (*(q[-1] + (K[-1] - K[-2]) * 6), 1)] if last else []
            area(c, [(*p, 0) for p in q] + end_[::-1] + [(*p, 0) for p in far_[::-1]], sh if front else dk)
        con(c, [(*p, 0) for p in A[i0:j + 1]], ln, CON * .92, .03, .03); con(c, [(*p, 0) for p in B[i0:j + 1]], ln, CON * .92, .03, .03)
        if last: con(c, [(*A[-1], 1)] + [(*p, 1) for p in T] + [(*B[-1], 1)], ln, CON * .92, .03, .03)
        if front and j - i0 > 8: g = slice(i0 + 2, j - 2); inn(c, [(*p, 0) for p in (K[g] * .8 + (A if low is B else B)[g] * .2)[::3]], ln, INN * .9, .3, .5)
