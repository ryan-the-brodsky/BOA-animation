#!/usr/bin/env python3
"""address.py: does the plan of a shot say where the drawing goes, before anybody draws it? One place gets the lines, everything else stays empty. And every group of folds has something that pulls it. Both stand beside the words of the shot:

  @cut('104', 3.0, [], 'He shows her the letter.', detail='the hand: the letter shakes in it', folds={'elbow': 'the arm is bent and holds the letter up', 'waist': 'he leans over the table'})
  @cut('105', 2.0, [], 'She reads.', detail='the eyes: they stop at one word', folds='none: one sees only her head')

  address.py SHOT ... | all     ends with 1 if one is refused

detail: ONE place, a colon, and why there. folds: what pulls, and why; or "none: " and why. Defined in scripts/detail.py of the main plugin. A shot without a person needs neither. A shot that stood in the film before the question came is only told (few.py, simple.json).
The gate asks it of every shot, and before a shot is filmed for good: without an address nothing is drawn (gate.before)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
RULER = 1
D = where.general('detail'); FORM, faults = D.FORM, D.faults                       # the words and the rules stand once, in the main plugin (scripts/detail.py): its storyboard asks the same


def check(id, T=None, used=None, path=None, eyes=None):
    """The gate's question"""
    where.film(); import cut as M, few; T = T or M.table(id); who = sorted({L['who'] if isinstance(L['who'], str) else getattr(L['who'], '__name__', 'somebody') for L in T.layers if L['kind'] == 'figure'})
    if not who: return {'pass': None, 'limit': 0, 'asked': 0, 'found': [], 'near': []}
    F = [dict(who='the plan', what=w, real='', picture=1) for w in faults(M.CUTS.get(str(id), {}))]; F, H = ([], F[:1]) if F and few.old(id) else (F, []); return {'pass': not F, 'limit': 0, 'asked': 1, 'of': who, 'found': F, 'near': H}


proof = D.proof


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: sys.exit(print(__doc__) or 2)
    if A == ['proof']: sys.exit(proof())
    where.film(); import cut as M; M.load(); bad = 0
    for i in M.ORDER if A == ['all'] else A: q = check(i); bad += q['pass'] is False; print(i, {None: 'nobody in it', True: 'passes', False: 'REFUSED'}[q['pass']], *['\n     ' + w['what'] for w in q['found'] + q['near']]); q['found'] and print('     ' + FORM)
    sys.exit(bool(bad))
