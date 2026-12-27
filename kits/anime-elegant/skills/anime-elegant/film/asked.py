#!/usr/bin/env python3
"""asked.py: in how many shots of this film was each question really put? A question that finds nothing to ask passes everything. (In one film the ruler for necks ran over forty portraits, had no neck to ask in any of them, and all of them counted as passed. Of two episodes of one series,
the questions about bodies had something to ask in 77 of 99 shots of the first and in 4 of 91 of the second; the second was the one in which the client found the arms.)

  asked.py        every question: put in so many shots, of so many in which its thing is painted, by whomever; ends with 1 if one is refused
  check()         the same for gate.py film

What is painted is known from the camera that draws in names (coverage.py), from the notes of the pen (which arms) and from the figures that traced.py has seen, not from the questions themselves. It does not matter how it was drawn: a man drawn line by line has arms, and if no ruler can measure them, that is what this question is for.
A single shot stays open as long as somebody painted was neither measured nor looked at (gate.py, `unmeasured`). Here it is about the film: whatever has been looked at is right for once, but a question that was put in fewer than LEAST of the shots that show its thing does not guard this film.
Then its ruler has gone blind, or the people are drawn so that nothing can measure them: draw them over a posed body with the shared functions of the kit.
Meant so? FILM/meant.json: {"asked handform": "everybody wears gloves in this film"}."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
LEAST = .25                                                       # between the two episodes above there is much room
SHOWS = {**dict.fromkeys(('joints', 'limbs', 'shoulders', 'gestures', 'seams', 'traced'), 'an arm'), **dict.fromkeys(('hands', 'handform'), 'a hand'), **dict.fromkeys(('necks', 'portraits'), 'a neck'), 'collars': 'a head large enough', 'facelight': 'a face large enough'}      # what has to be painted, so that this question has something to ask. The others need nothing (movement, coverage, drawn, cut), or say themselves whom they need (neckform, faces, cards, speaks, holes)
EITHER = {'necks': 'portraits', 'portraits': 'necks'}             # the neck of a posed body and the neck of a portrait: one of the two asks each of them


def things(id, c):
    """What is painted in this shot, in the words of SHOWS"""
    import gate, traced; q = c['coverage']; P = [p[1] for p in q.get('pieces', ())] + [f['part'] for f in q.get('found', ())]; big = any(f['chest'] and f['tall'] >= traced.TALL for f in q.get('figures', ()))
    large = lambda k: k in c and bool(c[k].get('asked') or c[k].get('unread'))                    # these two say themselves whom they have seen and could not read
    return {t for t, there in (('a head large enough', large('collars')), ('a face large enough', large('facelight')), ('a hand', any('hand' in p for p in P)), ('a neck', any('neck' in p for p in P)), ('an arm', big or any('arm' in p for p in P) or gate.on_picture(id, None, True))) if there}


def count():
    """{question: [shots in which it measured something, shots that show its thing or None, those of them in which it, or the one that shares its thing, measured something]}"""
    import cut as M, gate; N = {}; put = lambda c, k: k in c and bool(c[k].get('asked') or c[k].get('of') or c[k].get('built') or c[k].get('straight') or k == 'movement')
    for id in M.ORDER:
        f = f'{gate.folder()}/{id}.json'
        if not os.path.exists(f): continue
        c = json.load(open(f))['checks']; T = things(id, c) if 'coverage' in c else set()
        for k in c:
            q = N.setdefault(k, [0, 0 if k in SHOWS else None, 0]); q[0] += put(c, k)
            if SHOWS.get(k) in T: q[1] += 1; q[2] += put(c, k) or put(c, EITHER.get(k))
    return N


def check():
    import cutfit; N, F, R = count(), [], []; meant = cutfit.meant()
    for k, (n, m, both) in N.items():
        no = bool(m) and both < LEAST * m; why = meant.get(f'asked {k}'); R.append(f"{'meant   ' if no and why else 'REFUSED ' if no else 'ok      '}{k}: put in {n} shot{'s' * (n != 1)}" + (f"; {m} show{'s' * (m == 1)} {SHOWS[k]}, and in {both} of them somebody has measured it" if m else ''))
        if no and not why: F.append(f"the question {k} was put in {both} of {m} shot{'s' * (m > 1)} that show{'s' * (m == 1)} {SHOWS[k]}: it does not guard this film")
    return {'pass': (not F) if N else None, 'asked': len(N), 'found': F, 'rows': R}


if __name__ == '__main__':
    import cut as M; M.load(); r = check(); print('\n'.join(r['rows'])); print({None: 'NOTHING HAS BEEN ASKED: film the shots first', True: 'PASSES', False: 'REFUSED'}[r['pass']]); sys.exit(r['pass'] is not True)
