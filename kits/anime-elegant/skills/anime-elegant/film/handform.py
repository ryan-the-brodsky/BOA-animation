#!/usr/bin/env python3
"""handform.py: has anybody such a hand? Every hand of a shot that is longer than 60 points in the finished picture, in every pose that stands, measured against 57 hands of finished films. (In one film three hands were circled by whoever watched: strange, close to a hand and not one. Their fingers were nearly twice as long as the
back of the hand; real ones are usually 1.15 times as long, at most 1.6. Every other question had passed them.) The ruler is that of the main plugin (scripts/stylekit/handforms.py), its ranges stand in ../hands.json; handmap.py cuts the hands out.

  handform.py 104:60 ...      what it says about every hand of these pictures; PICS=FOLDER writes the small maps, too
  check(id)                   the gate's question `handform`, in a process of its own, for the palettes are exchanged while it looks

What a hand does, and so what it is measured against, says the name of its drawing (WHAT) or the drawing itself (HANDS in its file, handmap.py). It does not see beauty, nor a thumb on the wrong side (handside.py), nor a hand that means nothing: that is asked by the checkers of the line."""
import json, math, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import cv2, numpy as np
SMALL, MOST = 60, 1.7                                             # points of a picture 1080 high: of a smaller hand nobody sees the fingers; a finger against the back of the hand, open hands
BONES = 'inked', 'grown'                                         # hands that are drawn over the joints of a posed body
OPEN, THIN, THICK = 'open and relaxed', 'holds a thin thing', 'holds a thick thing'
WHAT = dict(offer=OPEN, tender=OPEN, limp=OPEN, hang=OPEN, back_heel=OPEN, palm=OPEN, flat='lies flat', point='points', fist='fist', fist_side='fist', edge='rests on an edge', rest='rests on an edge', onarm='lies on somebody', clasp='holds another hand',
            pinch=THIN, fanhold=THIN, rod=THIN, rod_heel=THIN, cords=THIN, stem=THIN, cup=THIN, fan_open=THIN, fan_point=THIN, dish=THICK, firm=THICK, grip=THICK)      # what the drawn hands of this kit do, by their names


def ask(d):
    """-> (its numbers, [(weight, measure, sentence, what is allowed)], what it does). Whether it touches a thing is only asked of a drawing that says itself what it holds: in the others a sleeve and a cup look alike to the cutter"""
    F = where.general('stylekit/handforms'); told = d.get('told'); kind = told['kind'] if told else WHAT.get(re.sub(r'^s_', '', str(d['pose']))) if d['how'] in ('handwork', 'grasp') else None
    x = F.form(dict(wrist=d['wrist'], joints=d['joints'], kind=kind, seen=(told or {}).get('seen', 'back')), d['map']); x = x if told else dict(x, touch=None, round=None); R = json.loads((where.KIT.parent / 'hands.json').read_text(encoding='utf-8')); return x, [(min(w, 1) if d['how'] in BONES else w, *q) for w, *q in F.verdict(x, R, kind)], kind      # the bones of a posed hand are right by themselves, only the ink can be wrong: what the ruler says about it is a hint. Of 16 such hands that it wanted to refuse 11 were good fists


def folded(d):
    """Are the fingers of a posed hand closed, or does one see less than half of it? Then their lengths say nothing"""
    if d['how'] not in BONES or d.get('wrist') is None: return False
    F = [P for n, P in d['joints'].items() if not n.startswith('thumb') and len(P) == 4 and all(p is not None for p in P)]; shut = sum(math.dist(P[3], d['wrist']) < 1.06 * math.dist(P[1], d['wrist']) for P in F)
    Q = np.array([p for P in d['joints'].values() for p in P if p is not None] + [d['wrist']], np.float32); hull = float(cv2.contourArea(cv2.convexHull(Q))); return bool(F) and shut >= len(F) / 2 or (d['map'] >= 60).sum() < .5 * hull


def look(id):
    """Every pose that stands in a shot -> what the gate wants to know. of: whose hands were measured; small: those that are too small or out of focus for it. The most doubtful drawing of every hand, or else the largest, is laid down for the line of the main plugin, as a small picture with its joints: FILM/out/gate/parts/ID-hands.json (hand_over.py)"""
    import cut as M, moments, handmap as HM; T = M.table(id); n = T.n; F = where.general('stylekit/handforms'); B, asked, of, small, dumb, K = {}, 0, set(), set(), {}, {}; d_ = f'{FILM}/out/gate/parts/{id}-hands'; shutil.rmtree(d_, ignore_errors=True); os.makedirs(os.path.dirname(d_), exist_ok=True)
    def lay(d, who, side, p, w, kind): k = who, side; q = (w, d['long']); K[k] = (q, d, p, kind) if k not in K or q > K[k][0] else K[k]
    for p in moments.of(T, way=False):
        for d in HM.maps(T, p):
            who, side = str(d.get('person') or d['figure']), str((d.get('told') or {}).get('name') or d['side']).split(' ')[0]
            if d['long'] < SMALL or d['blur'] >= 3: small.add((who, side)); lay(d, who, side, p, 0, None); continue
            if folded(d): lay(d, who, side, p, 0, 'fist'); dumb.setdefault((who, side), (p + 1, 'it is closed, or something hides more than half of it')); continue
            asked += 1; x, V, kind = ask(d); lay(d, who, side, p, max((w for w, *_ in V), default=0), kind)
            if x['fingers'] is None and x['narrow'] is None and kind not in F.CLOSED: dumb.setdefault((who, side), (p + 1, 'nobody has said where its joints are')); continue
            of.add((who, side))
            for w, m, say, allowed in V:
                k = who, side, m
                if w > B.get(k, (0,))[0]: B[k] = (w, dict(who=who, what=f'{side} hand: {say}', real=allowed, picture=p + 1, pictures=n, side=side))
    L = []; K and os.makedirs(d_)
    for n_, ((who, side), (_, d, p, kind)) in enumerate(sorted(K.items())):
        f = f'{d_}/{n_}.png'; cv2.imwrite(f, d['map']); L.append(dict(who=who, side=side, picture=p, box=d['box'], large=round(d['long'] if d['blur'] < 3 else 0, 1), mask=os.path.relpath(f, FILM), wrist=d['wrist'], joints=d['joints'], kind=kind, seen=(d.get('told') or {}).get('seen', 'back'), posed=d['how'] in BONES))
    json.dump(L, open(d_ + '.json', 'w'), default=lambda v: v.item()); return dict(asked=asked, of=sorted(of), small=sorted(small), found=[f for w, f in B.values() if w > 1], near=[f for w, f in B.values() if w == 1] + [dict(who=w, what=f'{s} hand: painted, and this question could not measure it: {why}', real='', picture=p, side=s, blind=True) for (w, s), (p, why) in dumb.items() if (w, s) not in of])


def check(id):
    r = subprocess.run([sys.executable, '-B', os.path.abspath(__file__), 'json', str(id)], capture_output=True, text=True); l = next((l for l in r.stdout.splitlines() if l.startswith('@@')), None)
    if l is None: return {'pass': False, 'limit': MOST, 'asked': 0, 'of': [], 'small': [], 'found': [dict(who='?', what='nobody could measure the hands: ' + (r.stderr.strip().splitlines() or ['no answer'])[-1][:160], picture=1, pictures=1, real='')], 'near': []}
    q = json.loads(l[2:]); return {'pass': (not q['found']) if q['of'] else None, 'limit': MOST, **q}


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(print(__doc__) or 2)
    import cut as M, handmap as HM; M.load(); bad = 0
    if sys.argv[1] == 'json': sys.exit(print('@@' + json.dumps(look(sys.argv[2]), default=lambda v: v.item())))
    for a in sys.argv[1:]:
        id, _, p = a.partition(':'); T = M.table(id)
        for i, d in enumerate(sorted(HM.maps(T, min(T.n - 1, int(p or T.n // 2))), key=lambda d: -d['long'])):
            if folded(d): print(f"NOT ASKED {a} {d.get('person') or d['figure']} {d['side']}: closed, or more than half hidden, {d['long']:.0f} points"); continue
            x, V, kind = ask(d); no = any(w > 1 for w, *_ in V); bad += no and d['long'] >= SMALL; print(('REFUSED ' if no else 'passes  ') + f"{a} {d.get('person') or d['figure']} {d['side']}: {d['how']} {d['pose']} ({kind}), {d['long']:.0f} points" + (', too small for this question' if d['long'] < SMALL else '')); print('      ' + '  '.join(f'{k} {w:.2f}' for k, w in x.items() if isinstance(w, (int, float))))
            for w, _, say, allowed in V: print('      ' + ('' if w > 1 else 'only outside: ') + f'{say}. {allowed}')
            if os.environ.get('PICS'): cv2.imwrite(f"{os.environ['PICS']}/{id}_{p or T.n // 2}_{i}.png", d['map'])
    sys.exit(bool(bad))
