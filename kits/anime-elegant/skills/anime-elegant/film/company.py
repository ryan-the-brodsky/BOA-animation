#!/usr/bin/env python3
"""company.py: whoever stood here a moment ago is still here, and left stays left. (In one film the friend beside the speaker had not been drawn, to save a drawing, although his place lay inside the frame. Whoever watched asked where he had gone.)

  company.py look SHOT ... | all     who stands where in the first, the middle and the last picture of a shot, asked of the staged shot without painting it: FILM/out/gate/parts/SHOT-people.json
  company.py ask [-v]                every two neighbouring shots: FILM/out/gate/company.json, ends with 1 if somebody is gone or was not there a moment ago

gate.py asks it for the whole film (gate.film), and writes the people of every shot it checks. Where does somebody of the first shot stand in the second?
  two or more people are in both shots  their places in both give the turn of the camera, and his place beside them follows from it
  one is in both                        his place beside that one. If that one is turned by more than 50 degrees and another wall stands behind them, the camera has gone round; before the same wall he has only turned himself
  nobody is in both                     the same wall stands behind both shots: then the places of the room are the same
Asked is only what one would see: at least LEAST of his 44 cm inside the frame, his face above the lower edge. Not asked: who would stand so near the camera that it looks with his eyes; a back in front of us when the next picture is closer (the camera has gone past him); who is hidden behind somebody
else; a cut to a picture without a room (an idea). What the story wants stands with its reason in FILM/meant.json: {"gone 103>104 guest": "she has sent him out", "crossed 105>106": "the camera goes round them while he speaks"}. One person under two names: style.json "same": {"tim_wet": "tim"}."""
import json, math, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
import numpy as np
where.film()
import cutfit
LEAST, WIDE, NEAR, FACING, CLOSER, TURNED, BACK, HEAD, CROWN = .35, .44, .55, .85, 1.2, 50., .27, .16, .30      # share of him inside the frame; metres from shoulder to shoulder; nearer than this share of the distance of the others = the camera stands where he stands, and FACING the same when it has gone round: a reverse angle looks with the eyes of the one it leaves out; so much larger = the camera has come closer; degrees; metres that somebody covers to each side of his neck; metres from the neck to the middle of the face, and to the crown
APART, BETWEEN = 110, 2      # pixels of 1920 between two necks, from which one of them is seen to stand left of the other; so many shots may lie between two pictures of the same two people


# ---- who stands where -----------------------------------------------------------------------------------------------------------
class Enough(Exception): pass


def look(id):
    """The people of a cut in its first, middle and last picture: their places in the metres of the stage, on the finished picture, the camera; head: turned how far to the left of the picture, and how large, in units of a portrait."""
    import cut as M, body, lively, shade, stage; SAME = M.STYLE.get('same', {})
    kept = dict(body.USED), list(lively.LAID); seen, walls, room, on, start = [], [], stage._place, shade.on_people, body.Body.__init__
    def init(s, *a, **k): start(s, *a, **k); seen.append(s)
    def stop(*a, **k): raise Enough()
    def wall(m, f, v, *a, **k): walls.append(f'{f} {v}'); return room(m, f, v, *a, **k)
    changed = [(m, a, f) for m in list(sys.modules.values()) for a, f in (('on_people', on), ('_place', room)) if getattr(m, a, None) is f]
    body.Body.__init__ = init; [setattr(m, a, stop if a == 'on_people' else wall) for m, a, _ in changed]
    try:
        T = M.table(id); n = T.n; F = [L for L in T.layers if L['kind'] == 'figure']; names = sorted({SAME.get(v, v) for L in F for v in (L.get('src'), L.get('who')) if isinstance(v, str)}); rows = []
        plain = not walls and not any(L['kind'] == 'ground' and hasattr(L.get('src'), 'shape') for L in T.layers)                  # no painted room and no painted sky: an idea
        for p in sorted({0, n // 2, n - 1}):
            seen.clear(); body.USED.clear(); lively.LAID.clear(); C = M.Camera(T, .1)
            try: C.shot(p, grain=False)
            except Enough: pass
            z, x, y, r = C.cam(p); m = C.matrix(z, x, y, r, 1.); W = {}
            for b in seen:
                who = SAME.get(b.who, b.who)
                if who in W and abs(W[who]['pic'] - (p + 1)) <= abs(float(b.pic) - (p + 1)): continue
                a, c = b.J['neck'][:2]; q = m.mapXY(float(1920 - a if b.mirror else a), float(c))
                W[who] = dict(pic=float(b.pic), neck=[round(float(v), 3) for v in b.J3['neck']], shoulders=[[round(float(v), 3) for v in b.J3[s + ' shoulder']] for s in ('left', 'right')], px=[round(q.x() / C.s), round(q.y() / C.s)],
                              metre=round(float(b.metre(b.J3['neck'])) * z, 1), head=[round(-float(b.d['head']['right'])), round(float(b.u * z), 2)], cam={k: (np.round(v, 4).tolist() if isinstance(v, np.ndarray) else v) for k, v in b.c.items()})
            rows.append(dict(p=p, zoom=round(float(z), 4), people=W))
    finally: body.Body.__init__ = start; [setattr(m, a, f) for m, a, f in changed]; body.USED.clear(); body.USED.update(kept[0]); lively.LAID[:] = kept[1]
    return dict(cut=id, n=n, wall=walls[0] if walls else None, idea=bool(plain), names=names, rows=rows)


def folder(): d = where.film() + '/out/gate'; os.makedirs(d + '/parts', exist_ok=True); return d


def keep(f, d, **k): json.dump(d, open(f + '.part', 'w'), **k); os.replace(f + '.part', f); return d


def fresh(id, piece=None):
    """The people of this cut; asked again when the piece of film is newer than the answer."""
    f = f'{folder()}/parts/{id}-people.json'
    if not os.path.exists(f) or piece and os.path.exists(piece) and os.path.getmtime(f) < os.path.getmtime(piece): keep(f, look(id))
    return json.load(open(f))


# ---- the comparison ------------------------------------------------------------------------------------------------------------
def on_picture(P, row):
    """Where a point of the stage lies on the finished picture of this row: (x, y), pixels a metre there, metres from the camera. Scale and shift of the film camera are taken from the largest person on it."""
    w = max(row['people'].values(), key=lambda w: w['metre']); c = {k: np.array(v, float) if isinstance(v, list) else v for k, v in w['cam'].items()}
    def eye(q): q = np.asarray(q, float) - c['at']; f = q @ c['fwd']; return (np.array([c['f'] * (q @ c['right']) / f, -c['f'] * (q @ c['up']) / f]) if f > .3 else None), f
    a, _ = eye(w['neck']); b, f = eye(P)
    if a is None or b is None: return None, None, f
    return np.array(w['px'], float) + (b - a) * row['zoom'], c['f'] / f * row['zoom'], f


def away(w): c = w['cam']; return float((np.array(w['neck']) - c['at']) @ np.array(c['fwd']))
def facing(w): l, r = (np.array(v) for v in w['shoulders']); v = l - r; return math.degrees(math.atan2(v[1], v[0]))
def facing_us(w):
    """0: he looks at the camera, 180: he has his back to it."""
    l, r = (np.array(v) for v in w['shoulders']); c = w['cam']; v = l - r; return abs(math.degrees(math.atan2(float(v @ np.array(c['fwd'])), float(v @ np.array(c['right'])))))


def low(y, m): return y - HEAD * m > 1080 - .02 * m
def visible(w): m = w['metre']; return -.10 * m < w['px'][0] < 1920 + .10 * m and -.1 * m < w['px'][1] and not low(w['px'][1], m)
def share(x, m): h = WIDE / 2 * m; return max(0., min(x + h, 1920) - max(x - h, 0)) / (2 * h)
def turned(v, deg): k = math.radians(deg); return np.array([v[0] * math.cos(k) - v[1] * math.sin(k), v[0] * math.sin(k) + v[1] * math.cos(k), v[2]])


def turn(A, B, ra, rb, both):
    """By how much the camera has gone round between the two cuts, in degrees, and how we know."""
    if len(both) > 1:
        a, b = (np.array([r['people'][w]['neck'][:2] for w in both]) for r in (ra, rb)); a, b = a - a.mean(0), b - b.mean(0); s, c = float((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()), float((a * b).sum()); return math.degrees(math.atan2(s, c)), f'{len(both)} people are in both'
    t = (facing(rb['people'][both[0]]) - facing(ra['people'][both[0]]) + 180) % 360 - 180
    return (t, 'the camera has gone round') if abs(t) >= TURNED and A['wall'] != B['wall'] else (0., 'beside ' + both[0])


def missing(A, B, last=True):
    """Who is seen in the last picture of A (last=False: in the first) and would, from his place, be seen at the beginning of B (its end) without being drawn."""
    ra = A['rows'][-1 if last else 0]; out = []
    for rb in B['rows'] if last else B['rows'][::-1]:
        if not rb['people'] or not ra['people']: return out, 'nobody with a body in one of the two'
        both = [w for w in ra['people'] if w in rb['people'] and visible(ra['people'][w])]
        if not both and not (A['wall'] and A['wall'] == B['wall']): return out, 'nobody is in both, and another wall'
        deg, how = turn(A, B, ra, rb, both) if both else (0., 'the same wall behind both'); nearest = min(away(w) for w in rb['people'].values()); big = max(rb['people'][w]['metre'] / ra['people'][w]['metre'] for w in both) if both else 1.
        for who, w in ra['people'].items():
            if who in rb['people'] or who in B['names'] or not visible(w): continue
            best = None
            for x in both or [None]:
                o = np.array(w['neck']) - (np.array(ra['people'][x]['neck']) if x else 0.)
                if x and abs(facing_us(w) - facing_us(ra['people'][x])) > 90: o[1] = np.clip(o[1], -.35, .35)      # one looks at us, the other has his back to us: over a shoulder the depth is a trick of the stage, they stand face to face
                q, m, f = on_picture(turned(o, deg) + (np.array(rb['people'][x]['neck']) if x else 0.), rb)
                if q is None or f < (FACING if abs(deg) >= TURNED else NEAR) * nearest: continue                                                         # the camera looks with his eyes
                if both and big >= CLOSER and away(w) < min(away(ra['people'][v]) for v in both) - .35: continue      # a back in front of us: the camera has gone past him
                if low(q[1], m) or share(q[0], m) < LEAST: continue
                if any(away(v) < f - .15 and abs(v['px'][0] - q[0]) < BACK * v['metre'] and v['px'][1] - CROWN * v['metre'] < q[1] - HEAD * m for v in rb['people'].values()): continue       # somebody stands in front of him, and high enough to cover his face
                d = dict(who=who, how=how, at=[round(float(q[0])), round(float(q[1]))], inside=round(share(q[0], m), 2), picture=rb['p'], metre=round(m)); best = d if best is None or d['inside'] > best['inside'] else best
            if best: out.append(best)
        if out: break
    return out, None


def ask(D):
    """D: {cut: people} in the order of the film. An idea without a room is left out: whoever stood there before it is still there after it."""
    ids = [i for i in D if not D[i]['idea']]; found, excused, open_, n, why_ = [], [], [], 0, cutfit.meant()
    for a, b in zip(ids, ids[1:]):
        for word, x, y, last in (('gone', a, b, True), ('not there before', b, a, False)):
            L, why = missing(D[x], D[y], last)
            if why:
                if word == 'gone': open_.append([a, b, why])
                continue
            n += word == 'gone'
            for w in L: k = f"gone {a}>{b} {w['who']}"; (excused if k in why_ else found).append(dict(cuts=[a, b], what=word, **w, **({'why': why_[k]} if k in why_ else {})))
    known = {(c, f['who']) for f in found + excused for c in f['cuts']}; back = 0
    for k, a in enumerate(ids):                                                                                          # and when this view comes back after a look at somebody else (fresh readers find that more often than anything): the same wall, one or two shots in between, somebody who is in both
        for b in ids[k + 2:k + 2 + BETWEEN]:
            if b[0] != a[0]: break
            if not D[a]['wall'] or D[a]['wall'] != D[b]['wall'] or not D[a]['rows'] or not D[b]['rows'] or not set(D[a]['rows'][-1]['people']) & set(D[b]['rows'][0]['people']): continue
            for word, x, y, last in (('gone', a, b, True), ('not there before', b, a, False)):
                L, why = missing(D[x], D[y], last)
                if why: continue
                back += word == 'gone'
                for w in L:
                    k_ = f"gone {a}>{b} {w['who']}"
                    if (a, w['who']) in known or (b, w['who']) in known: continue                                     # said already
                    (excused if k_ in why_ else found).append(dict(cuts=[a, b], what=word, back=True, **w, **({'why': why_[k_]} if k_ in why_ else {})))
    return {'pass': not found if n + back else None, 'asked': n, 'asked across': back, 'found': found, 'excused': excused, 'not asked': open_}




def sides(D):
    """Left stays left. Two people who are seen beside each other keep their sides in the next picture that shows both, also across one or two short shots: the camera does not cross the line between them. (Three ladies changed places on a cut, and changed them back two shots later; a stranger saw it.)
    Whoever changes sides inside a shot has walked: compared is the last picture of the one with the first picture of the other. A new scene begins anew."""
    ids = [i for i in D if not D[i]['idea']]; found, excused, n, why = [], [], 0, cutfit.meant()
    for k, a in enumerate(ids):
        A = D[a]['rows'][-1]['people']; todo = {(u, v) for u in A for v in A if u < v and visible(A[u]) and visible(A[v]) and abs(A[u]['px'][0] - A[v]['px'][0]) > APART}
        for b in ids[k + 1:k + 2 + BETWEEN]:
            if b[0] != a[0] or not todo: break
            B = D[b]['rows'][0]['people']; seen = {(u, v) for u, v in todo if u in B and v in B and visible(B[u]) and visible(B[v])}; todo -= seen; n += len(seen)
            bad = sorted((u, v) for u, v in seen if (A[u]['px'][0] - A[v]['px'][0]) * (B[u]['px'][0] - B[v]['px'][0]) < 0 and abs(B[u]['px'][0] - B[v]['px'][0]) > APART)
            if bad: k_ = f'crossed {a}>{b}'; (excused if k_ in why else found).append(dict(cuts=[a, b], what='changed sides', who=[list(w) for w in bad], **({'why': why[k_]} if k_ in why else {})))
    return {'pass': not found if n else None, 'asked': n, 'found': found, 'excused': excused}


def side_words(f): return f"{f['cuts'][0]} to {f['cuts'][1]}: " + ', '.join(f'{u.capitalize()} and {v.capitalize()}' for u, v in f['who']) + ' have changed sides: the camera has crossed the line between them'


def words(f):
    how = 'when this view comes back ' if f.get('back') else ''
    return f"{f['cuts'][0]} to {f['cuts'][1]}: {how}{f['who'].capitalize()} " + ('is gone, although the place lies inside the picture' if f['what'] == 'gone' else 'was not there before, although the place lay inside the picture' if how else 'was not there a moment ago, although the place lay inside the picture') + f" ({f['how']}, {100 * f['inside']:.0f} % inside)"


def film(kind='proof'):
    import cut as M
    D = {i: fresh(i, f'{M.OUT}/{"cuts" if kind == "make" else kind}/{i}.mp4') for i in M.ORDER}; return keep(folder() + '/company.json', {**ask(D), 'sides': sides(D)}, indent=1)


def main():
    A = sys.argv[1:]
    if not A: print(__doc__); return 0
    import cut as M; M.load()
    if A[0] == 'look':
        for i in M.ORDER if A[1:] == ['all'] else A[1:]:
            t0 = time.time(); d = keep(f'{folder()}/parts/{i}-people.json', look(i)); print(i, d['wall'], 'idea' if d['idea'] else '', [sorted(r['people']) for r in d['rows']], f'{time.time() - t0:.0f} s', flush=True)
        return 0
    d = film(); print(f"{d['asked']} cuts asked, {d['asked across']} more across a short look at something else, {len(d['not asked'])} cannot be asked, {len(d['excused'])} excused with a reason, {len(d['found'])} found"); [print('  LOOK', words(f), f['at'], 'picture', f['picture']) for f in d['found']]
    s = d['sides']; print(f"{s['asked']} pairs asked whether they keep their sides, {len(s['excused'])} excused with a reason, {len(s['found'])} found"); [print('  LOOK', side_words(f)) for f in s['found']]
    if '-v' in A: [print('  excused', words(f), '|', f['why']) for f in d['excused']]; [print('  not asked', *q) for q in d['not asked']]
    return 0 if d['pass'] and s['pass'] else 1


if __name__ == '__main__':
    import company; sys.exit(company.main())
