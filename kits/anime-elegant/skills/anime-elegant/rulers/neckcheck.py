"""neckcheck.py: every bare neck that is really drawn, measured with the ruler of real frames (neckruler.py, 17 stills). Necks that bulge at the back, and necks whose places are right and whose lines run wrong.
Two questions, and look.py wants an answer to both: `necks`, are the PLACES right (width, foot, corner, hump)? `neckform`, is the COURSE right: does the throat run down from behind the chin instead of outwards, does the nape only widen and never come in again, has neither side a knee?

  neckcheck.py FILE.py [NAME ...] [--json OUT] [-v]     every bare neck of these pictures (what FILE.py has to hold: look.py). Ends with 1 if one is refused
  neckcheck.py men [-v]                                 the bust of gentlemen.py: how far the neck reaches behind the chin
  neckcheck.py proof                                    it must refuse four necks that were really drawn once, and accept what is drawn now

The outlines are taken before they become ink. What it cannot see: collars, cravats and hair that hide the neck; whether the shadow is right.
Each of the 17 traced frames asked against the other 16: 7 would get a remark, 3 would be refused. So a refusal needs a quarter of the range beyond its end (far_out), and what is nearer is only noted."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), 'kit')) if p not in sys.path]; sys.dont_write_bytecode = True
if __name__ == '__main__': import where; where.python()
import numpy as np
import neckruler as R
import tube
from pen import row
SUNK = .25                                                                                                              # from here on the chin covers the place at which width and side of the neck are measured: the ruler would hit the shoulder
LIMIT = R.ranges(); SAY = dict(near='the near side of the neck stands {} from the chin', far='the far side of the neck stands {} from the chin', width='the neck is {} wide', corner='the outline turns into the shoulder {} below the chin', bulge='the neck swells out by {}', lobe='the neck leaves the head {} behind the ear lobe', slope='the shoulder line falls by {} degrees')
FORM = R.form_ranges(); SAYS = dict(throat_first='the throat leaves the chin {:.0f} degrees outwards', throat_lean='from chin to shoulder the throat runs {:.0f} degrees outwards', throat_knee='the throat has a knee of {:.2f}', nape_first='the nape leaves the head {:.0f} degrees outwards', nape_lean='from head to shoulder the nape runs {:.0f} degrees outwards', nape_knee='the nape has a knee of {:.2f}', nape_waist='below the head the neck comes in again by {:.2f}, a vase', start='the throat begins {:.2f} on the near side of the tip of the chin')


def head(who):
    """Chin, eyes and ear lobe of this head, in units of the head. tube.MODEL knows whose head is on which body."""
    m = tube.MODEL[who]; u = lambda x, y: (x * .236 - 50, y * .236 - 98); c = max(((x, y) for x, y, _ in row(m['contour'])), key=lambda p: p[1]); x0, y0, x1, y1 = m['ear']
    return u(*c), [u(*m[e]['iris'][:2]) for e in ('near', 'far')], (x0 * .55 + x1 * .45, y1)


def faults(t, view='34', tilted=0., lift=0., raised=None):
    """What lies outside the real range. A head that bends far to one side may stand .12 nearer to one shoulder; an arm that is raised takes the shoulder up with it (lift 1: .10), the traced women all let theirs hang."""
    out, sunk = [], t.get('sunk', 0.)
    for k in ('near', 'far', 'width', 'corner', 'bulge', 'lobe', 'slope'):
        if t.get(k) is None or (view, k) not in LIMIT: continue
        if sunk > SUNK and k in ('near', 'width'): continue
        if raised is not None and raised[1] and k in ('bulge', 'slope', 'corner'): continue                             # the near shoulder goes up: the line that these ask is the shoulder, not the neck
        lo, hi, mid, n = LIMIT[view, k]; w = min(.12, abs(tilted) * .008) if k in ('near', 'far', 'corner') else min(.06, abs(tilted) * .004) if k == 'width' else 0
        if k == 'far' or k == 'lobe': lo = -9
        if k == 'corner': lo -= .10 * lift
        if k == 'corner' and sunk > .05: v = np.clip(mid, t[k] + .5 * sunk, t[k] + sunk); lo, hi = (lo, hi) if v < lo - w or v > hi + w else (-9, 9)      # with a leaning head the corner comes up by about half of what the shoulder does, with a bowed one by all of it
        if t[k] < lo - w or t[k] > hi + w: out.append((SAY[k].format(f'{t[k]:.2f}' if k != 'slope' else f'{t[k]:.0f}'), f'{max(lo, -.5) - w:.2f} to {hi + w:.2f}', k))
    return out


def turned_by(eyes, up):
    """How far the head leans to the side, against its trunk, in degrees: more than 0 = its crown leans to the back."""
    n, f = (np.asarray(p, float) for p in eyes); d = n - f; up = np.asarray(up, float) / np.hypot(*up); side = np.array([up[1], -up[0]]) * (-1); side = side if d @ side > 0 else -side; return float(np.degrees(np.arctan2(-(d @ up), d @ side)))


def course(t, view='34', roll=0., lift=0., raised=None):
    """What is wrong with the course of the two lines (t: neckruler.form). roll: how far the head leans against its trunk; the neck goes with it by about a quarter. raised: is the far, is the near shoulder drawn up? It covers the root of the neck on its side: there only the first stretch is asked, and only if one sees .16 E of it."""
    out = []; w = min(8., .25 * abs(roll)); up = dict(zip(('throat', 'nape'), raised if raised is not None else (lift > .3, lift > .3)))
    for k in R.FORM:
        lo, hi, mid, n = FORM[view, k]; what = k.split('_')[-1]
        part = k.split('_')[0] if '_' in k else 'throat'
        if t.get(k) is None or up[part] and (what in ('lean', 'knee', 'waist') or t[part + '_free'] < .16): continue
        if t[k.split('_')[0] + '_long' if '_' in k else 'throat_long'] < .16 and what in ('first', 'lean', 'knee', 'waist'): continue      # the chin hangs down to the shoulder: too short a piece to have a course
        v = w if what in ('first', 'lean') else 0.
        if t[k] < lo - v or t[k] > hi + v: out.append((SAYS[k].format(t[k]), f'{lo - v:.2f} to {hi + v:.2f}' if what not in ('first', 'lean') else f'{lo - v:.0f} to {hi + v:.0f}', k))
    return out


def far_out(f):
    """The gate refuses only what lies a quarter of the range beyond its end (gate.clear)."""
    lo, hi = (float(v) for v in f[1].split(' to ')); v = float([w for w in f[0].replace(',', '').split() if w.replace('.', '', 1).lstrip('-').isdigit()][0]); return v < lo - .25 * (hi - lo) or v > hi + .25 * (hi - lo)


def lines(d):
    """neckruler.form for one noted neck, in the frame of its trunk; and how far the head leans against the trunk."""
    c, e, _ = head(d['who']); H = d['H']; b = d.get('b'); up = np.asarray(b.up, float) if b is not None else np.array([0., -1.]); e = [H(*p) for p in e]; return R.form(H(*c), e, d['near'], d['far'], up), turned_by(e, up)


def number(d):
    c, e, l = head(d['who']); H = d['H']; up = np.asarray(d['b'].up, float) if d.get('b') is not None else np.array([0., -1.]); up = up / np.hypot(*up); M = np.array([[-up[1], up[0]], [-up[0], -up[1]]]); on = lambda P: [tuple(M @ np.asarray(q[:2], float)) for q in P]      # in the frame of the trunk, which is upright in the real frames: a lady who leans back takes neck and shoulder with her
    d = dict(d, near=on(d['near']), far=on(d['far'])); (c,), e, (l,) = on([H(*c)]), on([H(*p) for p in e]), on([H(*l)]); m = np.mean(e, 0); up = np.degrees(np.arctan2(*(np.asarray(c) - m))); t = R.measure('34', c, e, l, d['near'], d['far'])
    c0, e0, _ = head(d['who']); t['sunk'] = max(0., (234 - c0[1]) / float(np.hypot(*(np.asarray(c0) - np.mean(e0, 0)))) - t['seen']) if t.get('seen') is not None else 0.      # how much nearer the chin has come to the point of the near shoulder than on an upright head
    return t, float(up)


def men(loud):
    """The bust of gentlemen.py, large, in flat colours: on a line just below the chin the skin (lit and in shadow) is followed from the chin to the near side until it ends. A collar that hides the neck ends it too, so the number can only be too small, never too large."""
    import skia, gentlemen as m; from parts import Pal; M_ = m.M
    u = lambda x, y: (x * .236 - 50, y * .236 - 98); chin = u(*max(((x, y) for x, y, _ in row(M_['contour'])), key=lambda p: p[1])); eyes = [u(*M_[e]['iris'][:2]) for e in ('near', 'far')]; E = float(np.hypot(*(np.asarray(chin) - np.mean(eyes, 0))))
    z, w = 2.5, 1000; sf = skia.Surface(w, w); c = sf.getCanvas(); c.clear(0xff00ff00); c.translate(w / 2 - 60, 420); c.scale(z, z); P = Pal(m.GENTLEMAN, 'room'); m.bust(c, P, tilt=0, lean=0, dx=0, dy=0)
    a = sf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3].astype(int); S = [np.array([int(str(P[k])[i:i + 2], 16) for i in (1, 3, 5)]) for k in ('skin', 'skin2', 'skin3') if k in P]; ok = np.min([np.abs(a - q).sum(2) for q in S], 0) < 40; best = None
    for dy in (-24, -18, -12, -7, 3, 6, 9, 12):                                                                         # also just above the chin: the neckcloth covers what lies below, and the nape runs nearly straight
        y = int(420 + (chin[1] + dy) * z); x0 = int(w / 2 - 60 + (chin[0] + 6) * z); r = ok[y, x0:]; hit = np.nonzero(r)[0]
        if not len(hit) or hit[0] > 12 * z: continue                                                                    # the skin has to begin at the chin
        gap = np.nonzero(np.diff(hit) > 5 * z)[0]; x1 = hit[gap[0]] if len(gap) else hit[-1]; v = (x0 + x1 - (w / 2 - 60 + chin[0] * z)) / z / E; best = v if best is None else max(best, v)
    if best is None: print('no skin below the chin (collar): not asked'); return 1
    lo, hi = R.MEN_LIMIT; bad = int(best > hi); (bad or loud) and print(f"{'LOOK  ' if bad else ''}the neck reaches {best:.2f} behind the chin; real men {lo:.2f} to {hi:.2f}"); print(f'1 man, {bad} faults'); return bad


PLANTED = [      # outlines of our own drawings, as wear.py noted them: refused (False) or passed (True)
    ('a neck like a vase, large', dict(who='lady', chin=(743.1, 674.4), eyes=((821.7, 488.6), (698.2, 471.6)), lobe=(943.2, 578.9), near=((921.2, 588.6), (903.1, 619.2), (888.1, 651.3), (876.8, 680.6), (884.9, 711.7), (901.1, 737.9), (929.4, 758.6), (971.4, 773.9), (1035.6, 785.1), (1115.6, 799.0)), far=((755.0, 646.9), (735.0, 672.6), (710.7, 698.5), (708.3, 730.3), (698.0, 756.0), (675.5, 777.8), (650.1, 793.2), (622.1, 810.8)), up=(-0.0535, -0.9986), lift=0.0), False),
    ('a neck like a vase, from the side of the ear', dict(who='lady', chin=(1053.7, 644.6), eyes=((1157.4, 478.8), (1041.8, 443.6)), lobe=(1259.9, 583.9), near=((1237.3, 589.8), (1210.0, 620.4), (1184.8, 653.6), (1164.2, 684.6), (1163.3, 715.3), (1171.7, 743.0), (1193.7, 768.2), (1232.1, 791.4), (1295.0, 815.6), (1370.0, 845.2)), far=((1069.3, 620.1), (1039.2, 638.5), (1005.1, 655.9), (994.6, 684.7), (979.3, 705.4), (957.6, 719.0), (939.5, 726.7), (920.4, 735.9)), up=(0.2274, -0.9738), lift=0.0), False),
    ('a neck like a vase, a third one', dict(who='lady', chin=(1581.3, 418.1), eyes=((1633.1, 238.1), (1526.8, 234.0)), lobe=(1733.5, 305.1), near=((1718.3, 317.1), (1704.5, 349.6), (1693.3, 384.2), (1685.3, 415.8), (1690.3, 442.9), (1702.7, 466.4), (1727.2, 486.4), (1768.3, 502.9), (1833.4, 517.9), (1907.4, 536.5)), far=((1582.2, 379.9), (1564.4, 401.0), (1543.0, 422.1), (1539.1, 449.1), (1528.5, 470.7), (1507.2, 488.6), (1482.8, 501.1), (1455.6, 515.5)), up=(0.0147, -0.9999), lift=0.0), False),
    ('the first one as it is drawn now', dict(who='lady', chin=(743.2, 674.4), eyes=((821.7, 488.6), (698.1, 471.6)), lobe=(943.2, 578.7), near=((898.9, 585.7), (901.2, 633.7), (906.1, 681.7), (916.1, 711.4), (923.4, 723.7), (931.8, 733.1), (957.5, 751.9), (997.0, 766.3), (1035.6, 783.0), (1115.6, 799.0)), far=((756.2, 657.4), (758.6, 696.0), (760.9, 733.8), (763.0, 766.7), (754.6, 768.6), (721.3, 778.1), (686.7, 786.8), (650.4, 796.1), (622.1, 810.8)), up=(-0.0532, -0.9986), lift=0.0), True),
    ('a bowed head', dict(who='lady', chin=(1040.7, 521.8), eyes=((1078.0, 447.3), (1033.6, 436.3)), lobe=(1115.8, 485.7), near=((1110.0, 488.3), (1105.8, 510.6), (1102.4, 533.0), (1103.5, 543.7), (1105.4, 547.8), (1107.9, 551.3), (1116.2, 559.9), (1130.6, 568.3), (1139.8, 576.8), (1168.6, 588.8)), far=((1046.1, 516.0), (1044.2, 527.5), (1043.1, 535.3), (1041.5, 544.8), (1038.5, 543.8), (1026.5, 540.3), (1014.2, 535.9), (1001.3, 530.2), (991.6, 528.7)), up=(0.2009, -0.9796), lift=1.0), True),
    ('a raised arm', dict(who='lady', chin=(1016.1, 625.4), eyes=((1133.1, 482.0), (1042.2, 436.7)), lobe=(1196.6, 583.5), near=((1171.9, 584.3), (1163.5, 628.8), (1157.1, 673.6), (1162.2, 683.6), (1168.6, 677.8), (1175.4, 676.1), (1194.0, 686.7), (1225.2, 693.8), (1235.1, 707.3), (1300.7, 711.4)), far=((1030.7, 615.6), (1024.3, 649.5), (1016.8, 689.4), (1010.7, 721.5), (1003.2, 723.5), (973.1, 733.0), (943.9, 743.0), (917.3, 757.9), (900.2, 775.4)), up=(0.1821, -0.9833), lift=1.0), True),
]


def planted():
    """The same as notes of a drawing, for the gate's own proof."""
    import types
    for name, d, right in PLANTED:
        c, e, l = head(d['who']); K = {tuple(np.round(q, 6)): p for q, p in zip((c, *e, l), (d['chin'], *d['eyes'], d['lobe']))}
        yield name, dict(who=d['who'], pic=0, H=lambda x, y, K=K: np.array(K[tuple(np.round((x, y), 6))], float), near=d['near'], far=d['far'], b=types.SimpleNamespace(up=np.array(d['up'])), lift=d['lift']), right


def proof():
    """Outlines that our own drawings really had: the bad ones are refused, the good ones pass."""
    import ladies; tube.MODEL.setdefault('lady', ladies.M); ok = True
    I = lambda x, y: np.array([x, y + 0.], float); low = lambda P: [(x, y) for x, y in P]
    old = dict(near=[(63, 117), (66, 138), (69, 158), (76, 172), (93, 185), (120, 200), (146, 214), (166, 234)], far=[(-20, 131), (-20, 149), (-20, 166), (-25, 185), (-41, 199), (-60, 209), (-80, 224)]); HEAD_ = dict(zip([tuple(np.round(q, 6)) for q in (lambda c, e, l: (c, *e, l))(*head('lady'))], ((-24.3, 146.7), (-.9, 43.1), (-59.2, 43.1), (57.7, 79.)))); H = lambda x, y: np.array(HEAD_[tuple(np.round((x, y), 6))]) + (0, 9.)      # her head of that day: the fault stays one when the lady gets another face
    t, _ = number(dict(who='lady', H=H, near=low(old['near']), far=low(old['far']))); f = faults(t); print('an old neck with a hump:', ' '.join(f'{k} {v:.2f}' for k, v in t.items() if v is not None)); [print('   refused:', w, '; real frames', a) for w, a, _ in f]; ok &= bool(f)
    eyes, lobe, near, far = ((50, -89), (-4, -105)), (94, -40), ((86, -38), (74, -23), (62, -7), (53, 8), (53, 22), (56, 36), (66, 49), (82, 61), (107, 74), (140, 91)), ((7, -23), (-5, -20), (-19, -17), (-24, -4), (-31, 5), (-42, 8), (-52, 8), (-64, 9))
    for by, good in ((0, True), (10, False)):                                                                           # an arm goes up and the puffed sleeve stands beside the chin: a good neck, and the same one with a tenth of E more on either side
        t = R.measure('34', (0, 0), eyes, lobe, [(x + by, y) for x, y in near], [(x - by, y) for x, y in far]); f = [w for w, _, k in faults(t, '34', -13., 1.) if k == 'width']; ok &= good != bool(f); print(f"{'right' if good != bool(f) else 'WRONG'}   a raised arm, the neck {t['width']:.2f} wide: {f[0] if f else 'passes'}")
    # ---- the course of the lines
    hard = lambda f: [q for q in f if far_out(q)]
    for name, d, right in planted():
        t, roll = lines(d); f = hard(course(t, '34', roll, d['lift'])); good = right != bool(f); ok &= good; print(f"{'right' if good else 'WRONG'}   {name}: {'; '.join(f'{w} (real frames {a})' for w, a, _ in f[:3]) if f else 'passes'}")
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    if sys.argv[1:2] == ['men']: sys.exit(1 if men('-v' in sys.argv) else 0)
    import look; sys.exit(look.one(('necks', 'neckform'), proof, __doc__))
