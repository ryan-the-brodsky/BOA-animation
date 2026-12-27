#!/usr/bin/env python3
"""handform.py: has anybody such a hand? Every hand of a shot that is longer than 60 points in the finished picture, in every pose that stands, measured against 57 hands of finished films. (In one film three hands were circled by whoever watched: strange, close to a hand and not one. Their fingers were nearly twice as long as the
back of the hand; real ones are usually 1.15 times as long, at most 1.6. Every other question had passed them.) The ruler is that of the main plugin (scripts/stylekit/handforms.py), its ranges stand in ../hands.json; handmap.py cuts the hands out.

  handform.py 104:60 ...      what it says about every hand of these pictures; PICS=FOLDER writes the small maps, too
  check(id)                   the gate's question `handform`, in a process of its own, for the palettes are exchanged while it looks

What a hand does, and so what it is measured against, says the name of its drawing (WHAT) or the drawing itself (HANDS in its file, handmap.py). Three more questions:
  swapped   a left hand on the right arm: the thumb lies where this hand cannot have it. Of posed bodies handside.py asks it; here it is asked of every drawing that is made line by line, as soon as somebody has said which arm that is (whose) and one knows whether one sees the back or the palm
  thin      a thumb thinner than the fingers. One takes it for the little finger, and then the whole hand looks swapped, although the thumb lies on its side
  folded    fingers that are folded away are no short fingers: a closed hand is not measured, and it stays open until somebody has looked at it
It does not see beauty, nor a hand that means nothing: that is asked by the checkers of the line."""
import json, math, os, re, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import cv2, numpy as np
SMALL, MOST = 60, 1.7                                             # points of a picture 1080 high: of a smaller hand nobody sees the fingers; a finger against the back of the hand, open hands
THUMB = (.87, .78)                                               # the thumb against the fingers, at its last joint: 20 of 21 free thumbs of finished films are .87 to 1.91 times as wide, usually 1.14. Under the second number it is refused
RULER = 3                                                         # goes up whenever this file sees or refuses more than before (gate.py). 2: the two questions about the thumb. 3: the comb
BONES, POSED = ('inked', 'grown'), 'comb'                         # hands that are drawn over the joints of a posed body; and what is a fault of these joints and not of the ink
OPEN, THIN, THICK = 'open and relaxed', 'holds a thin thing', 'holds a thick thing'
WHAT = dict(offer=OPEN, tender=OPEN, limp=OPEN, hang=OPEN, back_heel=OPEN, palm=OPEN, flat='lies flat', point='points', fist='fist', fist_side='fist', edge='rests on an edge', rest='rests on an edge', onarm='lies on somebody', clasp='holds another hand',
            pinch=THIN, fanhold=THIN, rod=THIN, rod_heel=THIN, cords=THIN, stem=THIN, cup=THIN, fan_open=THIN, fan_point=THIN, dish=THICK, firm=THICK, grip=THICK)      # what the drawn hands of this kit do, by their names


def ask(d):
    """-> (its numbers, [(weight, measure, sentence, what is allowed)], what it does). Whether it touches a thing is only asked of a drawing that says itself what it holds: in the others a sleeve and a cup look alike to the cutter"""
    F = where.general('stylekit/handforms'); told = d.get('told'); thumb = about_the_thumb(d); kind = told['kind'] if told else WHAT.get(re.sub(r'^s_', '', str(d['pose']))) if d['how'] in ('handwork', 'grasp') else None
    x = F.form(dict(wrist=d['wrist'], joints=d['joints'], kind=kind, seen=(told or {}).get('seen', 'back')), d['map']); x = x if told else dict(x, touch=None, round=None); R = json.loads((where.KIT.parent / 'hands.json').read_text(encoding='utf-8')); return x, [(min(w, 1) if d['how'] in BONES and q[0] != POSED else w, *q) for w, *q in F.verdict(x, R, kind) + thumb], kind      # the bones of a posed hand are right by themselves, only the ink can be wrong: what the ruler says about it is a hint. Of 16 such hands that it wanted to refuse 11 were good fists. How the fingers bend is the pose


def whose(d):
    """(who, 'right' or 'left' or '?', who says so) of a hand. A posed body says it itself. In a drawing made line by line it is the arm whose wrist lies nearest (cast/arms.json), or the only hand that the table names (cast/who_is_in.json), or else whoever has drawn it says it ("left hand", HANDS)"""
    if d.get('person'): return str(d['person']), d['side'], 'the posed body'
    import coverage as V, cut as M, hand_over as H; Q, u, w = d['layer'], d['unit'], d.get('wrist'); st = {k: M._v(v, d['t']) for k, v in Q['state'].items()}; name, _, of = V.source(Q); own = next(iter(re.findall(r'\b(right|left)\b', (d.get('told') or {}).get('name', ''))), None)
    A = [(math.dist((P[2][0] * u[0] + u[2], P[2][1] * u[1] + u[3]), w), who, s) for who, S in H.arms_of(name, st).items() for s, P in (S or {}).items() if P and len(P) > 2 and not isinstance(P[2], str)] if w is not None else []
    if A and min(A)[0] < .6 * max(d['map'].shape): return (*min(A)[1:], 'cast/arms.json')
    T = [(H.same(who), p.split()[0]) for who, P in (V.row(name, st, None, of) or {}).items() for p in P if p.endswith('hand')]; one = T[0] if len(T) == 1 else None
    return (*one, 'cast/who_is_in.json') if one and own in (None, one[1]) else (str(d['figure']), own or (d['side'] if d['side'] in ('right', 'left') else '?'), 'whoever has drawn it')


def free(M, T, one):
    """Does the last joint of the thumb lie in the middle of what one sees of it, a third of its width at least on each side? Else its other half is behind the hand or a thing, and what is left says nothing about how wide it is"""
    wall = where.general('stylekit/handforms').walls(M, one); e = np.subtract(T[3], T[1]); n = np.array([-e[1], e[0]]) / max(1e-6, float(np.hypot(*e))); L = []
    for s in (n, -n):
        k = next((k for k in np.arange(0, 2 * one, .5) for x, y in [np.round(np.add(T[2], s * k)).astype(int)] if not (0 <= x < wall.shape[1] and 0 <= y < wall.shape[0]) or wall[y, x]), 2 * one); L.append(k)
    return min(L) > .33 * sum(L)


def about_the_thumb(d):
    """The two questions about the thumb, as handforms.verdict answers: [(how bad, over 1 is refused; name, in words, what is allowed)]. Whoever sees the back of a right hand whose fingers point up sees its thumb on the left; the palm, the left hand and a drawing that is turned over each change the side"""
    out, J, w = [], {n: P for n, P in d['joints'].items() if P}, d.get('wrist'); T = next((P for n, P in J.items() if n.startswith('thumb') and len(P) == 4), None); F = [P for n, P in J.items() if not n.startswith('thumb')]; K = [p for P in F if (p := next((p for p in P if p is not None), None))]; left = d.get('left')
    if left is None and T is not None and T[1] is not None and w is not None and len(K) > 1:
        a, r = np.mean(K, 0) - w, np.mean(T[:2] if T[0] is not None else T[1:3], 0) - w; x = float(a[0] * r[1] - a[1] * r[0]) / max(1e-6, float(a @ a)); left = x < 0 if abs(x) > .12 else None      # how far the root of the thumb lies beside the line from the wrist to the knuckles, in lengths of the back; under 0 to its left, for y grows downwards
    if left is not None and (seen := d.get('seen')) in ('back', 'palm') and not d.get('person') and (side := whose(d))[1] != '?':
        if left != (((side[1] == 'right') == (seen == 'back')) != bool(d.get('flip'))): out.append((2, 'swapped', f'swapped: the thumb lies on the impossible side of a {side[1]} hand that shows its {seen}. Turn the hand over, or give it to the other arm ({side[2]} says which arm that is)', ''))
    if T is None: return out
    W = where.general('stylekit/handforms').widths(d['map'], d['joints']); q = [v for n, z in W.items() if not n.startswith('thumb') for v in z[:2] if v]; z = next((z[1] for n, z in W.items() if n.startswith('thumb')), None); bone = [math.dist(P[i], P[i + 1]) for P in F for i in (1, 2) if len(P) == 4 and P[i] is not None and P[i + 1] is not None]
    if z and len(q) > 2 and bone and None not in T[1:] and d['pose'] != 'glasses' and free(d['map'], T, float(np.median(bone))) and (v := float(z / np.median(q))) < THUMB[0]: out.append((2 if v < THUMB[1] else 1, 'thin', f'thin thumb: only {v:.2f} times as wide as the fingers, so one takes it for the little finger', f'{THUMB[0]:.2f} to 1.91, usually 1.14; refused under {THUMB[1]:.2f}'))      # a hand that takes hold of a pair of glasses points away from us with its thumb. At the middle joint the cut would run into the palm
    return out


def folded(d):
    """Are its fingers folded away, or does one see less than half of a posed hand? Then their lengths say nothing: a closed hand has no short fingers. Folded is a finger whose tip lies hardly farther from the wrist than its middle joint; in a drawing made line by line the tip has to come back as well, or a stump would count as folded"""
    posed, told = d['how'] in BONES, (d.get('told') or {}).get('kind')
    if d.get('wrist') is None or told in where.general('stylekit/handforms').CLOSED: return False
    F = [[math.dist(p, d['wrist']) for p in P] for n, P in d['joints'].items() if not n.startswith('thumb') and len(P) == 4 and all(p is not None for p in P)]; shut = sum(r[3] < 1.06 * r[1] and (posed or r[3] < r[2]) for r in F)
    if F and shut >= len(F) / 2 or not posed: return bool(F) and shut >= len(F) / 2
    Q = np.array([p for P in d['joints'].values() for p in P if p is not None] + [d['wrist']], np.float32); return (d['map'] >= 60).sum() < .5 * float(cv2.contourArea(cv2.convexHull(Q)))


def look(id):
    """Every pose that stands in a shot -> what the gate wants to know. of: whose hands were measured; small: those that are too small or out of focus for it. The most doubtful drawing of every hand, or else the largest, is laid down for the line of the main plugin, as a small picture with its joints: FILM/out/gate/parts/ID-hands.json (hand_over.py)"""
    import cut as M, moments, handmap as HM; T = M.table(id); n = T.n; F = where.general('stylekit/handforms'); B, asked, of, small, dumb, K = {}, 0, set(), set(), {}, {}; d_ = f'{FILM}/out/gate/parts/{id}-hands'; shutil.rmtree(d_, ignore_errors=True); os.makedirs(os.path.dirname(d_), exist_ok=True)
    def lay(d, who, side, p, w, kind): k = who, side; q = (w, d['long']); K[k] = (q, d, p, kind) if k not in K or q > K[k][0] else K[k]
    for p in moments.of(T, way=False):
        for d in HM.maps(T, p):
            who, side, _ = whose(d)
            if d['long'] < SMALL or d['blur'] >= 3: small.add((who, side)); lay(d, who, side, p, 0, None); continue
            shut = folded(d); asked += not shut; x, V, kind = ({}, about_the_thumb(d), 'fist') if shut else ask(d); lay(d, who, side, p, max((w for w, *_ in V), default=0), kind)
            if shut or x['fingers'] is None and x['narrow'] is None and kind not in F.CLOSED: dumb.setdefault((who, side), (p + 1, 'it is closed, or something hides more than half of it' if shut else 'nobody has said where its joints are')); V = [v for v in V if v[1] == 'swapped']      # nobody can measure its fingers, but on which side its thumb lies one sees all the same
            else: of.add((who, side))
            for w, m, say, allowed in V:
                k = who, side, m
                if w > B.get(k, (0,))[0]: B[k] = (w, dict(who=who, what=f'{side} hand: {say}', real=allowed, picture=p + 1, pictures=n, side=side))
    L = []; K and os.makedirs(d_)
    for n_, ((who, side), (_, d, p, kind)) in enumerate(sorted(K.items())):
        f = f'{d_}/{n_}.png'; cv2.imwrite(f, d['map']); L.append(dict(who=who, side=side, picture=p, box=d['box'], large=round(d['long'] if d['blur'] < 3 else 0, 1), mask=os.path.relpath(f, FILM), wrist=d['wrist'], joints=d['joints'], kind=kind, seen=(d.get('told') or {}).get('seen', 'back'), posed=d['how'] in BONES))
    json.dump(L, open(d_ + '.json', 'w'), default=lambda v: v.item()); return dict(asked=asked, of=sorted(of), small=sorted(small), found=[f for w, f in B.values() if w > 1], near=[f for w, f in B.values() if w == 1] + [dict(who=w, what=f'{s} hand: painted, and this question could not measure it: {why}', real='', picture=p, side=s, blind=True) for (w, s), (p, why) in dumb.items() if (w, s) not in of])


def check(id):
    import meanwhile; r = meanwhile.answer('handform', id); l = next((l for l in r.stdout.splitlines() if l.startswith('@@')), None)
    if l is None: return {'pass': False, 'limit': MOST, 'asked': 0, 'of': [], 'small': [], 'found': [dict(who='?', what='nobody could measure the hands: ' + (r.stderr.strip().splitlines() or ['no answer'])[-1][:160], picture=1, pictures=1, real='')], 'near': []}
    q = json.loads(l[2:]); return {'pass': (not q['found']) if q['of'] or q['found'] else None, 'limit': MOST, **q}


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(print(__doc__) or 2)
    import cut as M, handmap as HM; M.load(); bad = 0
    if sys.argv[1] == 'json': sys.exit(print('@@' + json.dumps(look(sys.argv[2]), default=lambda v: v.item())))
    for a in sys.argv[1:]:
        id, _, p = a.partition(':'); T = M.table(id)
        for i, d in enumerate(sorted(HM.maps(T, min(T.n - 1, int(p or T.n // 2))), key=lambda d: -d['long'])):
            who, side, _ = whose(d)
            if folded(d): print(f"NOT ASKED {a} {who} {side}: closed, or more than half hidden, {d['long']:.0f} points"); continue
            x, V, kind = ask(d); no = any(w > 1 for w, *_ in V); bad += no and d['long'] >= SMALL; print(('REFUSED ' if no else 'passes  ') + f"{a} {who} {side}: {d['how']} {d['pose']} ({kind}), {d['long']:.0f} points" + (', too small for this question' if d['long'] < SMALL else '')); print('      ' + '  '.join(f'{k} {w:.2f}' for k, w in x.items() if isinstance(w, (int, float))))
            for w, _, say, allowed in V: print('      ' + ('' if w > 1 else 'only outside: ') + f'{say}. {allowed}')
            if os.environ.get('PICS'): cv2.imwrite(f"{os.environ['PICS']}/{id}_{p or T.n // 2}_{i}.png", d['map'])
    sys.exit(bool(bad))
