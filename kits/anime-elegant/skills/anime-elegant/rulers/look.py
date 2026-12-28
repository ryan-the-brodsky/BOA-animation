#!/usr/bin/env python3
"""look.py : draws every picture of a file once and lets all rulers look over the pen's shoulder.

  look.py FILE.py [NAME ...] [--json OUT.json] [-v]     asks everything; one line for each fault; ends with 1 if a ruler refuses, with 2 if there was nothing to ask
  look.py proof                                         the proofs of all rulers, one after the other: planted faults must be refused, right drawings must pass; then four faults that were really drawn once, drawn again with the code of that day

FILE.py holds PICTURES = {name: f}. f(c) paints one picture on a skia canvas, in points of a frame of 1920 x 1080, with the drawing code of this kit (kit/demo_people.py is such a file). A picture that is painted by other means leaves no notes, and then these rulers say NOT ASKED, never "fine".

What it asks, and which ruler knows more about it:
  joints      the posable figure itself: no joint more than 3 degrees beyond what a person can
  necks       neckcheck.py      width, foot and corner of a bare neck, no hump; of a man in a collar neckfit.py: it begins under the chin, is wide enough and does not point backwards
  neckform    neckcheck.py      how its two lines run: the throat down from behind the chin, the nape only wider and never in again, no knee
  limbs       limbcheck.py      how wide an arm is, no steps, an elbow with a corner; no arm that begins with a cut in the middle of the body
  shoulders   shouldercheck.py  a sleeve begins at the strap and rises from the line of the shoulder; it does not lie on it like a part of its own
  hands       handside.py       palm or back, thumb on the right side, pointing where the posed hand points. `built`: hands inked from the joints of the posed body cannot be wrong in this; what they look like is asked on the line of the main plugin (handform)
  gestures    would.py          does anybody hold an arm like that? Asked of the recorded arms of real people
  faces       facefree.py       nobody's arm lies across the mouth, nose or eyes of somebody else
  seams       seamcheck.py      no joint shows that it was put together from parts
  few         fewcheck.py       no row of strokes that are alike and evenly spaced; how many folds, strokes of hair and shapes of shade there are is counted and only a hint

The answer in OUT.json: {"pass", "pictures": {name: {ruler: {"pass", "asked", "found", "near"}}}}. `found` refuses. `of`: whom this question has measured. `near`: somebody was painted and the question could not measure it (blind), or it lies outside the real frames, but not clearly: the ranges come from 17 necks and 11 arms, and in a sample as small as that every seventh new real neck would lie outside, too. So a refusal needs a quarter of the range beyond its end. pass null: nothing of that kind was drawn, which is not the same as right.
What no ruler here sees: whether it is a good drawing. Look at it large."""
import importlib.util, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), 'kit')) if p not in sys.path]; sys.dont_write_bytecode = True
if __name__ == '__main__': import where; where.python()
import numpy as np
ASKED = ('joints', 'necks', 'neckform', 'limbs', 'shoulders', 'hands', 'gestures', 'faces', 'seams', 'few')
JOINT = 3.                                                                 # degrees beyond the range of a person: so much is the error of the model
NEEDS = dict(upper=(0, 1), elbow=(1,), fore=(1, 2), wrist=(2,))            # which joints of an arm (shoulder, elbow, wrist) must be on the picture for this width to be seen
MARGIN = 60                                                                # pixels: so far outside the picture nothing of it is seen
SMALL = 70                                                                 # pixels from crown to chin: a head smaller than this has a neck of a few pixels, and a ruler for close-ups says nothing about it
ROD = 75                                                                   # degrees a fist may stand off its forearm in the picture
STILL = 24                                                                 # pictures: a still is looked at for as long as one likes
NOBODY = 'painted, and this question could not measure it: '
BROAD = {}                                                                 # {name in people.PEOPLE: 1.12}: somebody big may have arms and shoulders so much wider than those of the real frames, which show ordinary people


def wider(allowed, f):
    """"0.61 to 0.84" for somebody who is f times as broad: the upper end goes up."""
    if not f or ' to ' not in str(allowed): return allowed
    lo, hi = allowed.split(' to '); return f'{lo} to {float(hi) * f:.2f}'


def clear(v, allowed):
    """Is this far enough outside to refuse a picture? A quarter of the range beyond its end; what is nearer is noted under `near`."""
    if v is None or not allowed: return True
    if allowed.startswith('at least'): return v < .75 * float(allowed.split()[-1].rstrip('%')) / 100
    lo, hi = (float(x) for x in allowed.split(' to ')); w = .25 * (hi - lo); return v < lo - w or v > hi + w


class Eyes:
    """Every bare neck, every arm, every sleeve and every hand is noted while it is painted, and measured. with Eyes() as E: draw; E.look(); then E.result(). A film looks through a camera (film/gate.py): there `picture` and `zoom` are others."""
    zoom = 1.
    def __init__(s): s.F = {k: {} for k in ('necks', 'neckform', 'limbs', 'hands', 'shoulders')}; s.asked = dict.fromkeys(s.F, 0); s.of = {k: set() for k in s.F}; s.dumb = {}; s.built = set(); s.painted = set(); s.told = []      # of: whom each question has measured, (who, side); dumb: whom it could not measure, and why; built: hands that are inked from their own joints and cannot be on the wrong side

    def __enter__(s):
        import wear, body, coats, sewn, tube, throat, give, neckcheck, neckfit, limbcheck, handside, shouldercheck
        s.wear, s.body, s.coats, s.sewn, s.tube, s.throat, s.give, s.NC, s.NF, s.LC, s.HS, s.SC = wear, body, coats, sewn, tube, throat, give, neckcheck, neckfit, limbcheck, handside, shouldercheck; handside.watch()
        throat.NOTES, wear.NOTES, wear.STARTS, body.LIMBS, coats.STARTS, sewn.NOTES, handside.SEEN, give.GIVEN = [], [], [], [], [], [], [], []; return s

    def __exit__(s, *a): s.throat.NOTES = s.wear.NOTES = s.wear.STARTS = s.body.LIMBS = s.coats.STARTS = s.sewn.NOTES = s.HS.SEEN = s.give.GIVEN = None

    def picture(s, b, D):
        """Points of the drawing -> points of the finished picture, 1920 wide"""
        return [(float(1920 - p[0] if getattr(b, 'mirror', False) else p[0]), float(p[1])) for p in D]

    def onto(s, b, D): return np.array([0 < x < 1920 and 0 < y < 1080 for x, y in s.picture(b, D)], bool)

    def sees(s, b, side, need=(0, 1, 2), over=MARGIN):
        """Is one of these joints on the picture, or at most so many pixels beside it?"""
        if not hasattr(b, 'J'): return True
        Q = s.picture(b, [b.J[side + e] for e in (' shoulder', ' elbow', ' wrist')]); return any(-over < Q[i][0] < 1920 + over and -over < Q[i][1] < 1080 + over for i in need)

    def say(s, k, key, words, allowed, v=None):
        w = s.F[k].setdefault(key, dict(who=key[0], what=words, real=allowed, clear=False)); far = clear(v, allowed)
        if far and not w['clear']: w.update(what=words, real=allowed, clear=True)

    def measured(s, k, who, side=''): s.asked[k] += 1; s.of[k].add((who, side)); s.dumb.pop((k, who, side), None)
    def cannot(s, k, why, who, side=''): (who, side) in s.of[k] or s.dumb.setdefault((k, who, side), why)

    def look(s):
        """Everything that was drawn since the last look."""
        NC, LC, HS, SC = s.NC, s.LC, s.HS, s.SC; show = lambda t: ' '.join(f'{k} {v:.2f}' for k, v in t.items() if isinstance(v, (int, float)) and not isinstance(v, bool))
        s.painted |= {(d['who'], d['side']) for d in s.body.LIMBS if s.onto(d['b'], [d['b'].J[d['side'] + e] for e in (' elbow', ' wrist')]).all()}
        for d in s.wear.NOTES:
            if 'blind' in d: s.cannot('necks', d['blind'], d['who']); continue
            if d['who'] not in s.tube.MODEL: s.cannot('necks', 'nobody has said where the chin of this head is (tube.MODEL)', d['who']); continue
            if s.zoom * float(np.hypot(*(np.asarray(d['H'](0, 138), float)[:2] - np.asarray(d['H'](0, -98), float)[:2]))) < SMALL: s.cannot('necks', 'too small for this question', d['who']); continue
            t, tilt = NC.number(d); s.measured('necks', d['who']); s.told.append(f'neck {d["who"]}: {show(t)}')
            for words, allowed, k in NC.faults(t, '34', tilt, d.get('lift', 0), d.get('raised')): s.say('necks', (d['who'], k), words, allowed, t[k])
            q, roll = NC.lines(d); s.measured('neckform', d['who']); s.told.append(f'its lines: {show(q)}')      # the places were right in necks that were refused at one glance; this asks how the two lines run
            for words, allowed, k in NC.course(q, '34', roll, d.get('lift', 0), d.get('raised')): s.say('neckform', (d['who'], k), words, allowed, q[k])
        for d in s.throat.NOTES:                                             # a man's neck between jaw and collar
            if s.zoom * d['u'] * 236 < SMALL: s.cannot('necks', 'too small for this question', d['who']); continue
            q = s.NF.outlined(d); s.measured('necks', d['who']); s.told.append(f'neck {d["who"]}: {show(q)}')
            for words in s.NF.faults(q, '34'): s.say('necks', (d['who'], words[:18]), words, '')
        for d in s.body.LIMBS:
            t = LC.number(d)
            if t is None: s.cannot('limbs', LC.blind(d), d['who'], d['side']); continue
            s.measured('limbs', d['who'], d['side']); s.told.append(f'arm {d["who"]}, {d["side"]}, {d["what"]}: {show(t)}')
            for words, allowed, k in LC.faults(t, d['what']):
                if LC.hangs(d, t, k): continue
                if s.sees(d['b'], d['side'], NEEDS.get(k, (0, 1, 2)), -.4 * float(t[k]) * 104 * d['b'].u * s.zoom if k in NEEDS else MARGIN): s.say('limbs', (d['who'], d['side'], k), f'{d["side"]}: {words}', wider(allowed, BROAD.get(d['who'])) if k in NEEDS else allowed, t[k])
        for d in HS.SEEN:
            q = HS.numbers(d['b'], d['side']); s.measured('hands', getattr(d['b'], 'who', '?'), d['side']); s.told.append(f'hand {d["side"]} ({d["pose"]}): {show(q)}, drawn {d["turn"]:.0f}')
            if not s.sees(d['b'], d['side'], (2,)): continue
            for words, k in HS.faults(q, d['back'], d['flip'], d['turn'], d['free']):
                if k == 'way' and 'rod' in d['pose']:                      # a fist round a fan or a stick is drawn the way the stick goes; what one sees is whether it sits on its forearm like a hand
                    e, w = (np.asarray(d['b'].J[d['side'] + j][:2], float) for j in (' elbow', ' wrist')); off = abs((d['turn'] - np.degrees(np.arctan2(w[0] - e[0], e[1] - w[1])) + 180) % 360 - 180)
                    if off <= ROD: continue
                    words = f'the fist stands {off:.0f} degrees off its forearm; a wrist bends {ROD}'
                s.say('hands', (getattr(d['b'], 'who', '?'), d['side'], k), f'{d["side"]} ({d["pose"]}): {words}', '')
        for d in s.give.GIVEN: s.built.add((d['who'], d['side'])) if d['inked'] else (d['who'], d['side']) in s.of['hands'] or s.cannot('hands', 'a function of its own draws it', d['who'], d['side'])
        for d in s.coats.STARTS:
            b = d['b']; who = getattr(b, 'who', '?')
            if 'end' in d:                                                 # a sleeve that ends at the elbow because the hand is said to be behind the back
                if not d['near'] or s.zoom * 236 * b.u < SMALL or not s.onto(b, [d['end']])[0]: continue
                if d['back'] > .03: s.say('limbs', (who, d['side'], 'stop'), f'{d["side"]}: the sleeve stops at the elbow as if the hand were behind the back, but the pose lets the arm hang', '')
                elif d['on']: s.say('limbs', (who, d['side'], 'stop'), f'{d["side"]}: the arm goes behind the back and its sleeve stops in the middle of the coat', '')
            elif d['inside'] > .5 and s.sees(b, d['side'], (1,)): s.say('limbs', (who, d['side'], 'start'), f'{d["side"]}: the forearm begins with a cut in the middle of the body', '')
        for d in {(id(d['b']), d['side']): d for d in s.wear.STARTS}.values():      # a lady's far arm comes round the edge of the gown, never out of its middle: no other ruler sees that
            v = LC.begins(d, [q['shape'] for q in s.body.LIMBS if q['b'] is d['b'] and q['side'] == d['side']], lambda D, b=d['b']: s.onto(b, D))
            if v > LC.BEGINS: s.say('limbs', (d['who'], d['side'], 'start'), f'{d["side"]}: the arm begins with a cut in the middle of the gown', '')
        for d in s.sewn.NOTES:
            b, kind = d.get('b'), d.get('kind', 'puff')
            if b is not None and hasattr(b, 'u') and (s.zoom * 236 * b.u < SMALL or not s.sees(b, d['side'], (0,), 0)): continue
            t = SC.number(d); s.measured('shoulders', d['who'], d['side']) if t else s.cannot('shoulders', SC.blind(d), d['who'], d['side']); t and s.told.append(f'shoulder {d["who"]}, {d["side"]}, {kind}: {show(t)}')
            for words, allowed, k in SC.faults(t, kind): s.say('shoulders', (d['who'], d['side'], k), f'{d["side"]}: {words}', wider(allowed, BROAD.get(d['who'])) if k == 'broad' else allowed, t[k])
        for L in (s.throat.NOTES, s.wear.NOTES, s.wear.STARTS, s.body.LIMBS, s.coats.STARTS, s.sewn.NOTES, HS.SEEN, s.give.GIVEN): L.clear()

    def result(s):
        clean = lambda L: [{k: v for k, v in w.items() if k != 'clear'} for w in L]; blind = lambda k: [dict(who=w, what=f"{side + ': ' if side else ''}{NOBODY}{why}", real='', picture=1, side=side, blind=True) for (q, w, side), why in s.dumb.items() if q == k]
        R = {k: {'pass': (not any(w['clear'] for w in s.F[k].values())) if s.asked[k] or any(w['clear'] for w in s.F[k].values()) else None, 'asked': s.asked[k], 'found': clean(w for w in s.F[k].values() if w['clear']), 'near': clean(w for w in s.F[k].values() if not w['clear']) + blind(k), 'of': sorted(s.of[k])} for k in s.F}; R['hands']['built'] = sorted(s.built); return R


def joints(used):
    """used: body.USED, what the posable figure said about every scene that was asked for: [who, picture, side, motion, degrees, limit, too far]."""
    n = sum(len(u['pictures']) for u in used.values()); worst = {}
    for u in used.values():
        for who, pic, side, motion, deg, limit, over in u.get('beyond') or []:
            k = (who, f'{side} {motion}'.strip())
            if over > JOINT and over > worst.get(k, {}).get('beyond', 0): worst[k] = dict(who=who, what=f'{k[1]} {deg:.0f} degrees, {over:.0f} too far', real=f'a person can {limit:.0f}', beyond=round(float(over), 1))
    return {'pass': (not worst) if n else None, 'asked': n, 'found': sorted(worst.values(), key=lambda w: -w['beyond']), 'near': []}


def ask(name, paint, only=ASKED):
    """Draws one picture and asks. -> ({ruler: answer}, [all numbers in words], the drawing)"""
    import skia, body, pen
    seams, ear, S = 'seams' in only, None, None; body.USED.clear(); f = skia.Surface(1920, 1080); c = f.getCanvas(); c.clear(0)
    import contextlib, fewcheck; few = fewcheck.Watch() if 'few' in only else contextlib.nullcontext()
    with Eyes() as E, few as W:
        if W: W.canvas = c
        pen.PAPER, pen.BASE = True, 1.0                                    # as kit/body.py paints a still
        try:
            if seams:
                import seamcheck
                with seamcheck.Ear() as ear: paint(c)
                S = ear.S
            else: paint(c)
        finally: pen.PAPER = False
        E.look(); R = E.result()
    im = f.toarray(colorType=skia.kRGBA_8888_ColorType); used = dict(body.USED); R['joints'] = joints(used)
    if 'gestures' in only: import would; R['gestures'] = would.check(name, used, E.painted)
    if 'faces' in only: import facefree; R['faces'] = facefree.check(name, used, STILL)
    if W: R['few'] = fewcheck.verdict(fewcheck.count(W))
    if seams: R['seams'] = seamcheck.verdict(im, S, ear.wrong)
    return {k: R[k] for k in ASKED if k in only and k in R}, E.told, im


def line(w): return f"{w.get('who', '?')}, {w['what']}" + (f" (real ones {w['real']})" if w.get('real') else '')


def load(file):
    """The PICTURES of a file."""
    p = os.path.abspath(file); sys.path.insert(0, os.path.dirname(p)); s = importlib.util.spec_from_file_location('pictures_to_look_at', p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m.PICTURES


def main(argv, only=ASKED):
    A = list(argv); loud = '-v' in A; A = [a for a in A if a != '-v']; out = None
    if '--json' in A: i = A.index('--json'); out = A[i + 1]; del A[i:i + 2]
    if not A: print(__doc__); return 0
    P = load(A[0]); wrong = [n for n in A[1:] if n not in P]
    if wrong: print(f"CANNOT RUN: {A[0]} has no picture '{wrong[0]}'. It has: {', '.join(P)}"); return 2
    t0, R, bad = time.time(), {}, 0
    for n in A[1:] or P:
        r, told, _ = ask(n, P[n], only); R[n] = r; no = [k for k in r if r[k]['pass'] is False]; bad += bool(no); some = any(r[k]['pass'] is not None for k in r)
        print(f"{'REFUSED  ' if no else 'passes   ' if some else 'NOT ASKED'} {n}   ({', '.join(f'{k} ' + (str(q['asked']) if q['pass'] is not None else 'not asked') for k, q in r.items())})", flush=True)
        for k, q in r.items():
            for w in q['found']: print(f'   {k}: {line(w)}')
            for w in q['near']: (loud or w.get('blind')) and print(f"   {'NOT ASKED' if w.get('blind') else 'near'}, {k}: {line(w)}")
            if q.get('missing'): print(f"   {k}: {q['missing']}")
        if loud: print('\n'.join('      ' + x for x in told))
    asked = any(q['pass'] is not None for r in R.values() for q in r.values()); d = {'pass': (not bad) if asked else None, 'pictures': R}
    if out: json.dump(d, open(out, 'w', encoding='utf-8'), indent=1, default=float)
    print(f"{'LOOK' if bad else 'OK' if asked else 'NOT ASKED'}: {len(R)} pictures, {bad} refused, {time.time() - t0:.0f} s"); return 1 if bad else 0 if asked else 2


def one(names, proof, doc):
    """What a single ruler does when somebody starts it by hand."""
    A = sys.argv[1:]
    if not A: print(doc); return 0
    return proof() if A == ['proof'] else main(A, names)


KNOWN = (('tube', ('necks', 'neckform'), 'the neck like a vase', 'lady, three-quarter view'), ('sewn', ('shoulders',), 'the sleeve like an egg', 'lady, three-quarter view'), ('whole', ('seams',), 'arm and hand as two parts', 'lady, three-quarter view'), ('join', ('seams',), 'a bite out of the outline at the wrist', 'lady, long gloves and a fan'))      # the switch in parts.OLD, who has to refuse, what it was, in which picture of kit/demo_people.py


def known():
    """Faults that were really drawn once: three in a film, the last one in this kit's own demo sheet. The code that drew them is still here: drawn with it, the lady must be refused; drawn as she is now, she must pass."""
    import demo_people as D, parts, seamcheck
    was, bad = parts.OLD, 0
    for switch, only, what, name in KNOWN:
        parts.OLD = set(was) | {switch}; paint = seamcheck.nearer(name, 'left') if switch == 'whole' else D.PICTURES[name]
        try: old = ask(name, paint, only)[0]
        finally: parts.OLD = was
        now = ask(name, paint, only)[0]; F = [line(w) for q in old.values() for w in q['found']]; G = [line(w) for q in now.values() for w in q['found']]; bad += not F or bool(G)
        print(f"{'found ' if F else 'MISSED'}  {what}, drawn again (BOA_OLD={switch}): {'; '.join(F[:2]) or 'passes'}"); print(f"{'right ' if not G else 'ALARM '}  as it is drawn now: {'; '.join(G) or 'passes'}", flush=True)
    print('PROOF OK' if not bad else 'PROOF FAILED'); return 1 if bad else 0


def bent():
    """What the posable figure says about joints: 84 degrees too far must be refused, 2 are the error of the model, and nobody posed is nothing asked."""
    U = lambda over: {'x': dict(pictures=[1], beyond=[['he', 1, 'left', 'hand bent back', 72 + over, 72, over]] if over else [])}; bad = 0
    for what, used, want in (('a hand bent back 84 degrees too far', U(84), False), ('two degrees too far', U(2), True), ('no joint beyond', U(0), True), ('nobody is posed', {}, None)):
        got = joints(used)['pass']; ok = got is want; bad += not ok; print(f"  {'' if ok else 'WRONG '}{what}: {({True: 'passes', False: 'refused', None: 'nothing to ask'})[got]}")
    print('PROOF OK' if not bad else 'PROOF FAILED'); return 1 if bad else 0


def proofs():
    import neckcheck, limbcheck, shouldercheck, handside, would, facefree, seamcheck, fewcheck
    bad = []
    for m in (neckcheck, limbcheck, shouldercheck, handside, would, facefree, seamcheck, fewcheck): print(f'--- {m.__name__}', flush=True); m.proof() and bad.append(m.__name__)
    print('--- joints'); bent() and bad.append('joints')
    print('--- faults that were really drawn once'); known() and bad.append('known faults')
    print('ALL PROOFS OK' if not bad else 'PROOF FAILED: ' + ', '.join(bad)); return 1 if bad else 0


if __name__ == '__main__': import look; sys.exit(look.proofs() if sys.argv[1:] == ['proof'] else look.main(sys.argv[1:]))
