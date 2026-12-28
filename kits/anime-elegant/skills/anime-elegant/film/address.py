#!/usr/bin/env python3
"""address.py: does the plan of a shot say where the drawing goes, before anybody draws it? One place gets the lines, everything else stays empty. And every group of folds has something that pulls it. Both stand beside the words of the shot:

  @cut('104', 3.0, [], 'He shows her the letter.', detail='the hand: the letter shakes in it', folds={'elbow': 'the arm is bent and holds the letter up', 'waist': 'he leans over the table'})
  @cut('105', 2.0, [], 'She reads.', detail='the eyes: they stop at one word', folds='none: one sees only her head')

  address.py SHOT ... | all     ends with 1 if one is refused

detail: ONE place, a colon, and why there. folds: what pulls, one of PULLS, and why; or "none: " and why. A shot without a person needs neither. A shot that stood in the film before the question came is only told (few.py, simple.json).
The gate asks it of every shot, and before a shot is filmed for good: without an address nothing is drawn (gate.before)."""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
RULER = 1
PULLS = 'elbow armpit shoulder waist breast neckline cuff wrist hand hip knee seat hem lean belt button'.split()      # what pulls cloth: a joint that bends, a band that gathers, a body that leans or sits, a hand that holds
FORM = "detail='the hand: the letter shakes in it', folds={'elbow': 'the arm is bent and holds it up'} or folds='none: one sees only the head'"
many = lambda t: len(re.findall(r"[^\W_]+", str(t or '')))


def faults(d):
    """What is missing in the plan of one shot, in words. d: its row of the shot table"""
    F, D, C = [], d.get('detail'), d.get('folds')
    if not D: F.append('which one place gets the drawing? It does not say')
    else:
        place, _, why = str(D).partition(':')
        if not isinstance(D, str) or many(why) < 3: F.append(f'"{str(D)[:50]}" names no reason: a place, a colon, and why there')
        elif re.search(r',|;|/|&|\band\b|\beverything\b|\bwhole\b|\ball\b', place, re.I) or not 0 < many(place) < 6: F.append(f'"{place[:50]}" is not one place')
    if not C: F.append('what pulls the cloth into folds? It does not say')
    elif isinstance(C, str):
        if not re.match(r'\s*none\s*:', C, re.I) or many(C) < 4: F.append(f'"{C[:50]}" is no reason for folds, nor for none')
    elif not isinstance(C, dict): F.append('folds are {what pulls: why}')
    else:
        for k, why in C.items():
            if not any(p in str(k).lower() for p in PULLS): F.append(f'folds at "{str(k)[:30]}": nothing pulls there. What does: {", ".join(PULLS)}')
            elif many(why) < 3: F.append(f'folds at the {k}: nobody has said why')
    return F


def check(id, T=None, used=None, path=None, eyes=None):
    """The gate's question"""
    where.film(); import cut as M, few; T = T or M.table(id); who = sorted({L['who'] if isinstance(L['who'], str) else getattr(L['who'], '__name__', 'somebody') for L in T.layers if L['kind'] == 'figure'})
    if not who: return {'pass': None, 'limit': 0, 'asked': 0, 'found': [], 'near': []}
    F = [dict(who='the plan', what=w, real='', picture=1) for w in faults(M.CUTS.get(str(id), {}))]; F, H = ([], F[:1]) if F and few.old(id) else (F, []); return {'pass': not F, 'limit': 0, 'asked': 1, 'of': who, 'found': F, 'near': H}


def proof():
    ok = True
    def say(good, what): nonlocal ok; ok &= bool(good); print(('  ' if good else '  WRONG ') + what)
    eyes, cloth = 'the eyes: they stop at one word', {'elbow': 'the arm is bent and holds the letter'}
    for d, right in ((dict(detail=eyes, folds=cloth), 1), (dict(detail=eyes, folds='none: one sees only her head'), 1), ({}, 0), (dict(detail=eyes), 0), (dict(folds=cloth), 0), (dict(detail='the eyes and the hands: both matter very much', folds=cloth), 0), (dict(detail='the eyes', folds=cloth), 0), (dict(detail=eyes, folds={'sleeve': 'it looks richer with more folds'}), 0), (dict(detail=eyes, folds={'elbow': 'yes'}), 0), (dict(detail=eyes, folds='none'), 0)):
        F = faults(d); say(bool(right) == (not F), f"{d}: {'; '.join(F) or 'passes'}")
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: sys.exit(print(__doc__) or 2)
    if A == ['proof']: sys.exit(proof())
    where.film(); import cut as M; M.load(); bad = 0
    for i in M.ORDER if A == ['all'] else A: q = check(i); bad += q['pass'] is False; print(i, {None: 'nobody in it', True: 'passes', False: 'REFUSED'}[q['pass']], *['\n     ' + w['what'] for w in q['found'] + q['near']]); q['found'] and print('     ' + FORM)
    sys.exit(bool(bad))
