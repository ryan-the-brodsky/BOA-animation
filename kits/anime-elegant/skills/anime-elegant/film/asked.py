#!/usr/bin/env python3
"""asked.py: in how many shots of this film was each question really put? A question that finds nothing to ask passes everything. (In one film the ruler for necks ran over forty portraits, had no neck to ask in any of them, and all of them counted as passed. Of two episodes of one series,
the questions about bodies had something to ask in 77 of 99 shots of the first and in 4 of 91 of the second; the second was the one in which the client found the arms.)

  asked.py        every question: put in so many shots, of so many in which its thing is painted; ends with 1 if one is refused
  check()         the same for gate.py film

What is painted is known from the camera that draws in names (coverage.py) and from the notes of the pen (which arms), not from the questions themselves. A single shot stays open as long as somebody painted was neither measured nor looked at (gate.py, `unmeasured`); here it is about the film: whatever has been looked at by eye
or by the checkers is right for once, but a question that was put in fewer than LEAST of the shots that show its thing does not guard this film. Then its ruler has gone blind, or these people are drawn so that nothing can measure them: draw them over a posed body with the shared functions of the kit.
Meant so? FILM/meant.json: {"asked handform": "everybody wears gloves in this film"}."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
LEAST = .25                                                       # between the two episodes above there is much room
BODY = 'the posed body'
SHOWS = {'joints': 'a posed body', 'traced': 'a posed body', 'necks': 'the neck of a posed body', 'portraits': 'a portrait', 'limbs': 'the arm of a posed body', 'shoulders': 'the arm of a posed body', 'gestures': 'the arm of a posed body', 'seams': 'the arm of a posed body', 'hands': 'the hand of a posed body', 'handform': 'the hand of a posed body'}      # what has to be painted, so that this question has something to ask. The others need nothing (movement, coverage, drawn, cut), or say themselves whom they need (faces, cards, neckform, speaks)


def things(id, c):
    """What is painted in this shot, in the words of SHOWS"""
    import gate; P = c['coverage'].get('pieces', ()); out = {BODY.replace('the', 'a', 1)} if any(by == BODY for *_, by, _ in P) else set()
    for who, part, by, _ in P: out |= {'the neck of a posed body'} if (part, by) == ('neck', BODY) else {'a portrait'} if by == 'its M' else {'the hand of a posed body'} if by == BODY and part.endswith('hand') else set()
    return out | ({'the arm of a posed body', 'a posed body'} if gate.on_picture(id, None, True) else set())


def count():
    """{question: [shots in which it measured something, shots that show its thing or None, those of them in which it measured something]}"""
    import cut as M, gate; N = {}
    for id in M.ORDER:
        f = f'{gate.folder()}/{id}.json'
        if not os.path.exists(f): continue
        c = json.load(open(f))['checks']; T = things(id, c) if 'coverage' in c else set()
        for k in c:
            q, put = N.setdefault(k, [0, 0 if k in SHOWS else None, 0]), bool(c[k].get('asked') or c[k].get('of') or c[k].get('built') or c[k].get('straight') or k == 'movement'); q[0] += put
            if k in SHOWS and SHOWS[k] in T: q[1] += 1; q[2] += put
    return N


def check():
    import cutfit; N, F, R = count(), [], []; meant = cutfit.meant()
    for k, (n, m, both) in N.items():
        no = bool(m) and both < LEAST * m; why = meant.get(f'asked {k}'); R.append(f"{'meant   ' if no and why else 'REFUSED ' if no else 'ok      '}{k}: put in {n} shots" + (f', in {both} of the {m} that show {SHOWS[k]}' if m else ''))
        if no and not why: F.append(f"the question {k} was put in {both} of {m} shot{'s' * (m > 1)} that show{'s' * (m == 1)} {SHOWS[k]}: it does not guard this film")
    return {'pass': (not F) if N else None, 'asked': len(N), 'found': F, 'rows': R}


if __name__ == '__main__':
    import cut as M; M.load(); r = check(); print('\n'.join(r['rows'])); print({None: 'NOTHING HAS BEEN ASKED: film the shots first', True: 'PASSES', False: 'REFUSED'}[r['pass']]); sys.exit(r['pass'] is not True)
