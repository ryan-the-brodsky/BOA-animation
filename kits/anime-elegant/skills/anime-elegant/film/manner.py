#!/usr/bin/env python3
"""manner.py: is the film as a whole still in this style? ../profile.json holds the numbers, read from real series, and the main plugin compares (scripts/stylekit/stylekit.py). Each drawing can be right while the film moves like another style.

  manner.py          every number of this film beside the real ones; ends with 1 if one that refuses lies outside, or more than half of all: then it is another style
  check(kind)        the same for gate.py film

time    a body moves, only a face, only the camera, nothing; new drawings a second; cuts a minute. gate.py reads them off every piece while it is filmed; here they are only added up
print   line, edge, grain, colour, light: two pictures each of at most 24 shots, spread over the film
loud    the room leaves (a graphic ground, one flat colour) or a blow shakes the picture: how long from one such moment to the next, and how long does one last? Shots less than 1.5 seconds apart are one moment
What is MEANT so stands in FILM/meant.json with its reason: {"style film.body": "the ball is one long dance", "loud 101": "the title"}. A graphic ground that is calm says so in its own file: CALM = {"petals"}
Not asked here: flashes. The line of the main plugin looks for them in the joined film (gate lights)."""
import importlib, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import numpy as np
import cut as M, cutfit
JOIN, HIT, MANY = 1.5, 10, 24                                     # seconds between two loud shots that are still one moment; pixels of shake that are a blow; shots whose print is measured


def time():
    """The numbers of the time, and how much of the film they are read from"""
    L = []
    for id in M.ORDER:
        try: L.append(json.load(open(f'{M.OUT}/gate/{id}.json'))['checks']['movement']['piece'])
        except (OSError, ValueError, KeyError, TypeError): pass
    n = sum(s['n'] for s in L if s); L = [s for s in L if s]
    if not L: return {}, 0.
    T = where.general('stylekit/bodyshare').total(L); N = {'film.body': T['body'], 'film.face': T['face'], 'film.camera': T['camera'], 'film.nothing': T['nothing'], 'film.drawings': T['a_second']}
    if len(L) > 3: N['film.cuts'] = 60 * M.FPS * len(L) / n                                                               # a few shots have no rhythm
    return N, n / M.starts()[1]


def prints(SK, kind):
    F = [f for id in M.ORDER[::max(1, len(M.ORDER) // MANY)] if os.path.exists(f := f'{M.OUT}/{kind}/{id}.mp4')]; A = [SK.some_pictures(f, 0, 10 ** 9, 2) for f in F]; return {k: float(np.median(v)) for k in {k for a in A for k in a} if (v := [a[k] for a in A if k in a])}


def loud():
    """The loud moments one after the other: [{'at', 'to' in seconds, 'shots', 'why'}]"""
    import stage; S, _ = M.starts(); out = []
    for id in M.ORDER:
        if cutfit.meant().get(f'loud {id}'): continue
        T, W = M.table(id), []
        for L in T.layers:
            if L['kind'] != 'ground' and L.get('mode') != 'whole': continue
            name, src = getattr(L['src'], 'graphic', None), L['src']
            if name: m, _ = stage._find(name, ('graphic', *M.STYLE.get('graphic', ()))); W += [] if name in getattr(importlib.import_module(m), 'CALM', ()) else [name]
            elif isinstance(src, np.ndarray) and np.ptp(src[::90, ::160, :3].astype(float), axis=(0, 1)).max() < (5 if src.dtype == np.uint8 else .02): W.append('one flat colour')
        if any(z >= HIT for _, _, z in T.shakes): W.append('a blow')
        a = S[id] / M.FPS; b = a + T.n / M.FPS
        if W and out and a - out[-1]['to'] <= JOIN: out[-1].update(to=b, shots=out[-1]['shots'] + [id], why=list(dict.fromkeys(out[-1]['why'] + W)))
        elif W: out.append(dict(at=a, to=b, shots=[id], why=list(dict.fromkeys(W))))
    return out


def check(kind='proof'):
    """-> {'pass', 'asked', 'found': what refuses, 'look': what somebody should know why, 'rows': all of it in words, 'body', 'measured': share of the film}"""
    SK = where.general('stylekit/stylekit'); P = SK.load(where.KIT.parent); Q, meant = SK.by_id(P), cutfit.meant(); N, seen = time(); N.update(prints(SK, kind)); total = M.starts()[1]; rows, found, see = [], [], []
    most = sum(M.CUTS[i]['n'] * ((M.STYLE.get('limits', {}).get(i[0]) or {}).get('film') or SK.limits(Q['film.body'])[1]) for i in M.ORDER) / max(1, total)                # a battle may move more than a talk: style.json, "limits"
    for m in P['measures']:
        if N.get(m['id']) is None or m['rule'] == 'aim' or m.get('mid') is None: continue
        m = dict(m, limit=[None, most]) if m['id'] == 'film.body' else m; x, (a, b), why = N[m['id']], SK.limits(m), meant.get('style ' + m['id']); ok = SK.inside(m, x)
        w = f"{m['what']}: {SK.number(x)}, in this style {SK.number(a)} to {SK.number(b)} ({m['unit']})"; rows.append(('ok      ' if ok else 'meant   ' if why else 'REFUSED ' if m['rule'] == 'refuse' else 'look    ') + w)
        if not ok and not why: (found if m['rule'] == 'refuse' else see).append(w)
    asked = len(rows)
    if asked > 5 and 2 * (len(found) + len(see)) > asked: found.append(f'{len(found) + len(see)} of {asked} numbers lie outside: this is another style')
    apart, longest, last = SK.limits(Q['loud.apart'])[0], SK.limits(Q['loud.longest'])[1], None
    for m in loud():
        gap, long = m['at'] - (last['at'] if last else -1e9), m['to'] - m['at']; why = ([f"only {gap:.0f} seconds after the one in {' '.join(last['shots'])}, at least {apart:.0f}"] if gap < apart else []) + ([f'{long:.0f} seconds long, at most {longest:.0f}'] if long > longest else [])
        w = f"a loud moment in {' '.join(m['shots'])} ({', '.join(m['why'])})"; rows.append(('REFUSED ' if why else 'ok      ') + w + ': ' + ('; '.join(why) or f'{long:.1f} seconds')); asked += 1; last = m
        if why: found.append(f"{w}: {'; '.join(why)}")
    return {'pass': (not found) if N else None, 'asked': asked, 'found': found, 'look': see, 'rows': rows, 'body': N.get('film.body', 0.), 'measured': round(seen, 3)}


if __name__ == '__main__': M.load(); r = check(); print('\n'.join(r['rows'])); print(f"{'PASSES' if r['pass'] else 'REFUSED' if r['pass'] is False else 'NOTHING IS MEASURED: film the shots first'}: {r['asked']} numbers and loud moments, {len(r['look'])} to look at; the time is read from {100 * r['measured']:.0f} % of the film"); sys.exit(0 if r['pass'] else 1)
