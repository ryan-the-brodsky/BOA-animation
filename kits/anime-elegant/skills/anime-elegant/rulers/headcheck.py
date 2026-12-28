#!/usr/bin/env python3
"""headcheck.py: three things for which blind judges have taken marks from the head of a portrait, whoever drew it. kit/skull.py does none of them by itself; a new person can bring them back.

patch    hair with a blurred edge or a gradient. The side hair of a bald man was drawn as many fine streaks with a soft edge: named in every round, "a grey patch, pasted on the skull", and it alone ate up what the new heads of three episodes had won. Hair is drawn, in locks with an edge, or it is not there
turn     a head in three-quarter view whose far eye is as wide as the near one, or whose far outline runs down without brow, socket and cheekbone: "the features float on a mask, they do not turn with the skull"
mirror   a head from the front whose two halves are the same: "a rigid frontal mask". The parting off the middle, other hair on the other side, one half a little narrower

  headcheck.py                 the heads of this kit, and each fault planted in them
  faults(module, view, light)  -> what is wrong, in words. neckfit.py asks it of every portrait of a film (the gate's question `portraits`), so nobody calls it"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), 'kit')) if p not in sys.path]; sys.dont_write_bytecode = True
if __name__ == '__main__': import where; where.python()
import inspect, cv2, numpy as np
import labels as L
from pen import row
BOX = (-260, -190, 330, 420)
SOFT, NARROW, SOCKET, SAME = .012, .86, 7., 5.      # so much of the hair may lie in slow gradients; the far eye against the near one, at most (real ones .43 to 1.08, the middle .77); how far the far outline goes in between brow and cheekbone, at least, thousandths of the head; how far the two halves of a front view differ on an average, at least


def patch(draw, light='room', scale=3., **state):
    """How much of the hair is a slow gradient: a line and a flat tone have none. The drawing itself is asked, not its photograph"""
    import skia; from pen import surface
    names, _ = L.sheet(draw, BOX, scale, light, **state); s = surface(names.shape[1], names.shape[0]); c = s.getCanvas(); c.clear(skia.ColorSetRGB(128, 128, 128)); c.scale(scale, scale); c.translate(-BOX[0], -BOX[1]); draw(c, light, **state)
    grey = cv2.cvtColor(s.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType)[..., :3].copy(), cv2.COLOR_BGR2GRAY).astype(np.float32); hair = cv2.morphologyEx((names == L.N['hair']).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); g = np.hypot(cv2.Sobel(grey, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(grey, cv2.CV_32F, 0, 1) / 8)
    slow = cv2.morphologyEx(((g > .7) & (g < 7.) & (hair > 0)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); return float(slow.sum() / max(1, hair.sum()))


def turns(M):
    """Three-quarter view -> (the far eye against the near one, how far the outline goes in at the socket)"""
    w = lambda e: abs(row(M[e]['up'])[-1][0] - row(M[e]['up'])[0][0]); C = row(M['contour']); i = max(range(len(C)), key=lambda k: C[k][1]); C = C[:i + 1]; y = (M['near']['iris'][1] + M['far']['iris'][1]) / 2; part = lambda a, b: [p[0] for p in C if a <= p[1] - y < b]
    brow, eye, cheek = part(-190, -45), part(-45, 28), part(28, 170); return w('far') / max(1., w('near')), (max(eye) - max(min(brow), min(cheek))) if brow and eye and cheek else None


def halves(M):
    """From the front: how far the two halves differ, thousandths of the head: outline, eyes, brows"""
    d = [abs(abs(a[0]) - abs(b[0])) + abs(a[1] - b[1]) for l, r in ((M['left'], M['right']), (M['lefteye']['up'], M['righteye']['up']), tuple(M['brows'][:2])) for a, b in zip(row(l), row(r))]; return float(np.mean(d))


def faults(m, view='34', light='room', **state):
    F, M = [], getattr(m, 'M', None); ok = inspect.signature(m.draw).parameters; some = any(p.kind == p.VAR_KEYWORD for p in ok.values()); v = patch(m.draw, light, **{k: x for k, x in state.items() if k in ok or some})
    if v > SOFT: F.append(f"hair with a blurred edge: {100 * v:.1f} % of it is a slow gradient, a patch pasted on the skull. Hair is drawn, in three to five locks with an edge (kit/skull.py, comb='locks')")
    if not isinstance(M, dict): return F
    if view == '34' and 'near' in M:
        eyes, goes_in = turns(M)
        if eyes > NARROW: F.append(f'the head turns and its features do not: the far eye is {eyes:.2f} times as wide as the near one, right is up to {NARROW}')
        if goes_in is not None and goes_in < SOCKET: F.append(f'the far outline runs down without a face behind it: it goes in by {max(0., goes_in):.0f} thousandths of the head between brow and cheekbone, right is {SOCKET:.0f} and more')
    if view == 'front' and 'left' in M and (d := halves(M)) < SAME: F.append(f'a mirror: the two halves of this face differ by {d:.1f} thousandths of the head, right is {SAME:.0f} and more. Turn it by a few degrees, take the parting off the middle')
    return F


def proof():
    import types, gentlemen as G, ladies as D, facefront as FF, skia; from parts import oval, col; ok = True
    def streaks(c, light='room', **k): G.draw(c, light); P = G.Pal(G.GENTLEMAN, light); p = skia.Paint(AntiAlias=True, Color=col(P['hair_'])); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 7.)); c.drawPath(oval(66, -40, 30, 38), p)
    made = lambda M, draw=G.draw: types.SimpleNamespace(M=M, draw=draw); flat = lambda s, x: ' '.join(f'{x if 440 < b < 720 else a:.0f},{b:.0f}' for a, b, _ in row(s)); same = dict(FF.MAN, right=FF.MAN['left'].replace('-', ''), righteye=dict(FF.MAN['righteye'], up=FF.MAN['lefteye']['up'].replace('-', '')), brows=(FF.MAN['brows'][0], FF.MAN['brows'][0].replace('-', '')))
    for what, m, view, word in (('the lady', D, '34', None), ('the gentleman', G, '34', None), ('she from the front', made(D.FRONT, D.draw_front), 'front', None), ('he from the front', made(G.FRONT, G.draw_front), 'front', None), ('a blurred patch at his temple', made(G.M, streaks), '34', 'blurred'), ('two eyes of one width', made(dict(G.M, far=dict(G.M['far'], up="22,563 -14,538 -58,523 -102,524 -126,543"))), '34', 'as wide'), ('a far cheek like a ruler', made(dict(G.M, contour=flat(G.M['contour'], -118))), '34', 'without a face'), ('two halves that are one', made(same), 'front', 'a mirror')):
        F = faults(m, view); good = not F if word is None else len(F) == 1 and word in F[0]; ok &= good; print(('  ' if good else '  WRONG ') + f"{what}: {'; '.join(F)[:130] or 'passes'}")
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__': sys.exit(proof())
