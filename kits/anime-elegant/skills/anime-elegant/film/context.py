#!/usr/bin/env python3
"""context.py: does every spoken line have a reason, and does somebody who has never heard of the story know by then who is meant? (In one film a man suddenly complained about his sons: nothing had caused it, nobody answered, and nothing came of it. It had passed every check there was. This one refuses it.)

  context.py          checks FILM/context.json against the shots and lines as they stand now -> FILM/out/gate/context.json, ends with 1 if something is missing

FILM/context.json: who / things: {id: {name, by: line or shot that introduces it, late: why the audience has to wait, care: why we should care, extra: why nobody has to know him, plants: the later part that needs it}}
  lines: {line: {means: [ids], prompt: line or shot that causes it, answer: line or shot that answers at once, leads: what it brings about later, why, plants}}; pictures: the same for a shot without words that tells a fact
Refused: a line without an entry, an entry without its line; a person or thing that is meant and not introduced; introduced after it was needed, without `late`, or more than WAIT seconds late; no prompt, or a prompt that comes later; neither answer nor
consequence; an answer that takes longer than SOON seconds; a prompt further back than FAR seconds without a `why`; a person we get no reason to care for; a person who is introduced and then never meant again, without `plants`."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
WAIT, SOON, FAR = 120., 14., 75.        # seconds


def film():
    """{line: (start, end, cut)}, {cut: (start, end)} of the film as it stands."""
    import cut as M
    M.CUTS or M.load(); S = M.starts()[0]; cuts = {i: (S[i] / 24, (S[i] + M.CUTS[i]['n']) / 24) for i in M.ORDER}; lines = {}
    for i in M.ORDER:
        for l, a in M.CUTS[i]['lines']: t = cuts[i][0] + a; lines[l] = (t, t + M.LINES[l]['seconds'], i)
    return lines, cuts


def judge(D, lines, cuts, words=None):
    """The found faults, as a list of {id, what, words}."""
    F = []; say = lambda id, what, text: F.append({'id': id, 'what': what, 'words': text}); at = lambda r: lines[r][0] if r in lines else cuts[r][0] if r in cuts else None; ALL = {**D.get('things', {}), **D['who']}; meant = {}
    for l in lines:
        if l not in D['lines']: say(l, 'no entry', f'nobody has asked why this is said: {(words or {}).get(l, "")[:80]}')
    for kind, E in (('line', D['lines']), ('cut', D.get('pictures', {}))):
        for l, e in E.items():
            if at(l) is None: say(l, 'stale', f'there is no such {kind} in the film any more'); continue
            t = at(l); end = lines[l][1] if l in lines else cuts[l][1]
            for w in e.get('means', []):
                meant.setdefault(w, []).append(l); d = ALL.get(w)
                if d is None: say(l, 'unknown', f'means "{w}", and nobody has said who or what that is'); continue
                if d.get('extra'): continue
                b = at(d['by']) if d.get('by') else None
                if b is None: say(l, 'not introduced', f'{d["name"]}: introduced by {d.get("by")}, which is not in the film'); continue
                late = b - t
                if late > .05 and not d.get('late'): say(l, 'too late', f'{d["name"]} is meant here and introduced {late:.0f} seconds later')
                elif late > WAIT: say(l, 'too late', f'{d["name"]} is introduced {late:.0f} seconds later, at most {WAIT:.0f} even with a reason')
            p = e.get('prompt'); q = at(p) if p else None
            if q is None: say(l, 'unprompted', 'nothing in the film causes it' if not p else f'its cause {p} is not in the film')
            elif q > t + .05: say(l, 'unprompted', f'its cause {p} comes {q - t:.0f} seconds later')
            elif t - (lines[p][1] if p in lines else cuts[p][1]) > FAR and not e.get('why'): say(l, 'far', f'its cause {p} is {t - q:.0f} seconds back, and nobody says why we should still think of it')
            a, z = e.get('answer'), e.get('leads'); x, y = at(a) if a else None, at(z) if z else None
            if a and x is None: say(l, 'no answer', f'its answer {a} is not in the film')
            elif a and (x < t - .05 or x - end > SOON): say(l, 'no answer', f'its answer {a} comes {x - end:.0f} seconds after it')
            if z and y is None: say(l, 'leads to nothing', f'its consequence {z} is not in the film')
            elif z and y < t - .05: say(l, 'leads to nothing', f'its consequence {z} comes before it')
            if not a and not z: say(l, 'leads to nothing', 'nobody answers, and nothing comes of it')
    for w, d in D['who'].items():
        if not (d.get('care') or d.get('extra')): say(w, 'no reason to care', f'{d["name"]}: why should we care?')
        if not d.get('extra') and len(meant.get(w, [])) < 2 and not d.get('plants'): say(w, 'forgotten', f'{d["name"]} is introduced and never meant again, and nothing later needs it')
    return F


def check(D=None, save=True):
    path = FILM + '/context.json'
    if D is None and not os.path.exists(path): return {'check': 'context', 'pass': None, 'found': [], 'missing': 'nobody has written context.json'}
    import cut as M
    D = D or json.load(open(path)); lines, cuts = film(); F = judge(D, lines, cuts, {l: M.LINES[l]['text'] for l in lines}); r = {'check': 'context', 'pass': not F, 'lines': len(lines), 'limit': {'introduced late': WAIT, 'answer': SOON, 'cause': FAR}, 'found': F,
        'late on purpose': [f"{d['name']}: {d['late']}" for d in D['who'].values() if d.get('late')], 'planted': [f"{k}: {d['plants']}" for E in (D['who'], D['lines'], D.get('pictures', {})) for k, d in E.items() if d.get('plants')]}
    if save:
        f = M.OUT + '/gate/context.json'; os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(r, open(f + '.part', 'w'), indent=1, ensure_ascii=False); os.replace(f + '.part', f)
    return r


if __name__ == '__main__':
    r = check(); print('context:', {True: 'passes', False: 'REFUSED', None: r.get('missing')}[r['pass']], f"({r.get('lines')} lines)"); [print('  ', f['id'], f['what'] + ':', f['words']) for f in r['found']]; sys.exit(0 if r['pass'] else 1)
