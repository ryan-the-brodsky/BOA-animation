"""How real people stand, reach and sit: a book of gestures, and a check for a pose.
    natural.py list                              the gestures in the book
    natural.py show GESTURE                      ONE gesture: what the body does and in which order, how long it takes, numbers, what goes wrong, its picture
    natural.py find "she takes the cup"          which gesture is that?
    natural.py POSE.json [MORE.json ...]         would a real person stand like this? Compares a pose with 55,000 recorded moments
               [--picture OUT.jpg]               the pose beside the nearest real moment
               [--as GESTURE] [--side left|right] [--target X,Y,Z]      also: is it THIS gesture, does the finger point at the target?
               [--who NAME] [--short]
POSE.json: what the 3D stage writes, or {"joints": {"left shoulder": [x, y, z], ...}} in metres with z up (needed: shoulders, elbows, wrists, hips; better also neck, knees, ankles). "look": [x, y, z] beside "joints" = where the face points.
The number: how many of 100 recorded moments (of people who are not in the table) are less strange. From 90 on it speaks, from 98 on it says nobody. So 10 of 100 real poses are named too: a hint, not a verdict. Ends with 1 when it speaks. A quiet check is no proof: look at the picture."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go(must=False)
import argparse, json, os, re, sys
from scoop import OUT, SCOOP, scooping
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = HERE if os.path.exists(os.path.join(HERE, 'gestures.json')) else os.path.normpath(os.path.join(HERE, '..', 'assets', 'natural')); sys.path.insert(0, DATA); sys.dont_write_bytecode = True


def need():
    """Only the check needs numpy; the book opens without it."""
    global np, compare, figure, measure, pose_file
    try: import numpy as np
    except ImportError: print('CANNOT RUN: the check needs numpy (and opencv-python for --picture). The book (list, show, find) works without.'); raise SystemExit(2)
    import compare, figure, measure, pose_file


STRANGE, NOBODY = 90., 98.
SAYS = {'chest': 'the slope of the trunk', 'twist': 'the turn of the chest against the hips', 'face': 'where the face points', 'crown': 'the tilt of the head', 'look': 'the head against the hips', 'upper': 'the upper arm', 'fore': 'the forearm', 'hand': 'the hand (wrist)', 'palm': 'the palm', 'plumb': 'how the arm hangs', 'thigh': 'the thigh', 'shin': 'the shin'}
_real = None


def real():
    global _real
    _real = _real or compare.Real(os.path.join(DATA, 'real.npz')); return _real


def check(pose, who=None):
    """pose: a path or the dictionary. Back: {person: dict(worst=0..100, parts={part: dict(rare, degrees, nearest, seconds, said, index, cause)})}"""
    R = real(); d = json.load(open(pose)) if isinstance(pose, (str, os.PathLike)) else pose; out = {}
    for n, f in pose_file.people(d, R.T).items():
        if who and n != who: continue
        parts = {}
        for p in compare.PARTS:
            if p == 'head' and not f['known']['head']: continue
            D = R.distances(p, f); far, first = R.near(D); i = first[0]; gap = {b: float(np.degrees(np.linalg.norm(f[b][0] - R.f[b][i]))) * np.sqrt(w) for b, w in compare.WEIGHTS[p].items() if np.isfinite(f[b]).all()}; b = max(gap, key=gap.get)
            parts[p] = dict(rare=round(R.rare(p, far), 1), degrees=round(far, 1), index=int(i), nearest=R.names[R.rec[i]], second=round(float(R.second[i]), 1), said=R.said[R.rec[i]], mirrored=bool(R.mirror[i]), cause=((b.split()[0] + ' ') if b.startswith(('left', 'right')) else '') + SAYS[b.split()[-1]])
        w = max(parts, key=lambda p: parts[p]['rare']); out[n] = dict(worst=round(R.whole(parts[w]['rare']), 1), part=w, parts=parts, features=f)
    return out


def gestures(): return json.load(open(os.path.join(DATA, 'gestures.json')))


ONE_WAY = {'eyes', 'wrist', 'mouth'}                                   # nobody minds less of it


def as_gesture(f, name, side=None, target=None, joints=None):
    """Which numbers of the gesture lie where hardly a recorded person has them. Back: (side, [(what, here, usual from, middle, usual to)], sentence about the target)."""
    g = gestures()[name]; best = None; high = {s: measure.arm(f, s)['hand high'] for s in ('left ', 'right ')}      # not told: the hand that is busy, the higher one
    for s in ([side + ' '] if side else [max(high, key=high.get)]):
        m = measure.arm(f, s); bad = []
        for k, (lo, a, mid, b, hi) in g['numbers'].items():
            slack = .03 if k == 'reach' else 3
            if np.isfinite(m[k]) and (m[k] > hi + slack or m[k] < lo - slack and k not in ONE_WAY): bad.append((k, m[k], a, mid, b))
        size = sum(max(x[1] - x[4], x[2] - x[1]) / max(x[4] - x[2], 1e-3) for x in bad)
        if best is None or size < best[0]: best = (size, s, bad)
    say = ''
    if target is not None and joints:
        s = best[1]; j = {k: np.array(v, float) for k, v in joints.items()}; t = j.get(s + 'index 3', j[s + 'wrist']); a = j.get(s + 'index 1', j[s + 'elbow']); off = measure.angle(t - a, np.array(target, float) - t); say = 'the finger points %.0f degrees beside the target' % off if off > 12 else ''
    return best[1].strip(), best[2], say


def picture(path, results, w=300, h=400):
    """One row per pose: the pose from two sides, beside it the nearest real moment of its strangest part."""
    import cv2; R = real(); rows = []
    for title, r in results:
        q = r['parts'][r['part']]; f, g = r['features'], R.one(q['index']); ims = [figure.draw(x, w, h, t) for x in (f, g) for t in (30, -60)]
        figure.label(ims[0], title, 'as drawn: %s %.0f' % (r['part'], r['worst'])); figure.label(ims[2], 'nearest real: ' + q['said'][:30], '%s at %.1f s%s' % (q['nearest'], q['second'], ', mirrored' if q['mirrored'] else '')); bar = np.full((h, 6, 3), 120, 'u1'); rows.append(np.hstack([ims[0], ims[1], bar, ims[2], ims[3]]))
    cv2.imwrite(path, np.vstack(rows), [1, 90])


# ---- the book ---------------------------------------------------------------------------------------------------------------------------------------
SAY = {'elbow': 'elbow bent (degrees)', 'wrist': 'hand bent against the forearm', 'reach': 'arm stretched (1 = straight)', 'below': 'elbow below the line shoulder to fingertip (cm)', 'outside': 'elbow outside that line (cm)', 'out': 'arm to the side of where the chest points', 'twist': 'chest turned against the hips', 'bend': 'trunk inclined forward', 'lean': 'trunk leaned to the side of the arm', 'eyes': 'face beside the target', 'nod': 'face down', 'high': 'line shoulder to fingertip above level (degrees)', 'upper': 'upper arm away from hanging', 'other': 'other upper arm away from hanging',
       'other elbow': 'other elbow bent', 'hand forward': 'hand in front of the hips (cm)', 'hand aside': 'hand beside the middle (cm)', 'hand high': 'hand above the hips (cm)', 'mouth': 'fingertips from the mouth (cm)', 'hands apart': 'hands apart (cm)', 'shoulder over hand': 'shoulder in front of the hand (cm)'}


def cards():
    """{name: dict(title, words, range, do, time, wrong, call, from, picture)} in the order of the folder."""
    out, folder = {}, os.path.join(DATA, 'cards')
    for p in sorted(os.listdir(folder)):
        if not p.endswith('.md'): continue
        L = open(os.path.join(folder, p), encoding='utf-8').read().splitlines(); c = dict(title=L[0].split('|', 1)[1].strip()); k = None
        for t in L[1:]:
            m = re.match(r'(words|range|do|time|wrong|call|from|picture): ?(.*)', t)
            if m: k = m[1]; c[k] = m[2]
            elif k: c[k] += '\n' + t
        out[p[:-3]] = c
    return out


def card_named(name):
    C, n = cards(), re.sub(r'[^a-z]+', '-', name.lower()).strip('-')
    if n in C: return n
    hit = [k for k, c in C.items() if n in k or n.replace('-', ' ') in c.get('range', '')] or find(name)[:1]
    if not hit: print("CANNOT RUN: there is no gesture '%s'. There are: %s." % (name, ', '.join(C))); raise SystemExit(2)
    return hit[0]


def find(text):
    stem = lambda w: re.sub(r'(ing|es|s|ed)$', '', w); W = {stem(w) for w in re.findall(r'[a-z]+', text.lower()) if len(w) > 2} - {'the', 'and', 'she', 'his', 'her', 'with', 'him', 'at'}; score = {}
    for k, c in cards().items():
        a, b = {stem(w) for w in re.findall(r'[a-z]+', k)}, {stem(w) for w in c.get('words', '').split()}; n = 2 * len(W & a) + len(W & b)
        if n: score[k] = n
    return sorted(score, key=lambda k: (-score[k], len(k)))


def show(name):
    k = card_named(name); c = cards()[k]; pic = os.path.join(DATA, 'pictures', k + '.jpg'); G = gestures(); out = ['%s: %s' % (k, c['title'])]
    if os.path.exists(pic): out.append(('picture (top: natural, below: unnatural): ' if c.get('range', '').strip() else 'picture: ') + pic + ('\n  ' + c['picture'] if c.get('picture') else ''))
    out += ['what the body does:' + c['do'], 'time: ' + c['time'], 'what goes wrong:' + c['wrong']]
    for r in [x.strip() for x in c.get('range', '').split(',') if x.strip() in G]:
        out.append('measured, %s (low, middle, high; 80 of 100 moments lie between low and high): ' % r + '; '.join('%s %s' % (SAY.get(q, q), ' '.join(('%.2f' if q == 'reach' else '%.0f') % x for x in v[1:4])) for q, v in G[r]['numbers'].items()))
    out += ['with the 3D stage: ' + c['call'] if c.get('call') else '', 'from: ' + c['from'] + '. Sentences without a number are craft, not measured.']; t = '\n'.join(x for x in out if x); print(t); print('(about %d tokens. Look at the picture, then draw. Afterwards: natural.py POSE.json --as "%s")' % (round(len(t) / 40) * 10, c.get('range', k).split(',')[0])); return 0


def book(words):
    if words[0] in ('list', 'gestures'): print('\n'.join('%-34s %s' % (k, c['title']) for k, c in cards().items())); return 0
    if len(words) < 2: print(__doc__); return 2
    if words[0] == 'show': return show(' '.join(words[1:]))
    hit = find(' '.join(words[1:])); print('\n'.join('%-34s %s' % (k, cards()[k]['title']) for k in hit[:3]) if hit else 'Nothing in the book is like that. `list` shows what there is.'); return 0 if hit else 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ('list', 'gestures', 'show', 'find'): return book(sys.argv[1:])
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('pose', nargs='+'); a.add_argument('--picture'); a.add_argument('--as', dest='gesture'); a.add_argument('--side', choices=['left', 'right']); a.add_argument('--target'); a.add_argument('--who'); a.add_argument('--short', action='store_true'); q = a.parse_args(); bad = 0; pics = []
    need()
    if q.gesture and q.gesture not in gestures():                       # the name of a card will do, too
        k = card_named(q.gesture); q.gesture = cards()[k]['range'].split(',')[0].strip()
        if not q.gesture: print('CANNOT RUN: nobody recorded %s. Ask without --as, and look at its picture: natural.py show %s' % (k, k)); return 2
    for p in q.pose:
        d = json.load(open(p))
        for n, r in check(d, q.who).items():
            t = os.path.basename(p)[:-5] + ('' if len(d.get('people', {})) < 2 else ' ' + n); w = r['worst']; word = 'nobody stands like this' if w >= NOBODY else 'unusual' if w >= STRANGE else 'people do this'; pics.append((t, r))
            print('%-24s %3.0f  %-24s %s' % (t, w, word, '' if w < STRANGE else 'because of: ' + r['part'] + ', ' + r['parts'][r['part']]['cause'])); bad += w >= STRANGE
            if not q.short:
                for k, v in r['parts'].items(): print('      %-20s %3.0f   %4.1f degrees from: %s (%s, second %.1f%s)' % (k, v['rare'], v['degrees'], v['said'][:56], v['nearest'], v['second'], ', mirrored' if v['mirrored'] else ''))
            e = (d.get('people') or {}).get(n, {}); hands = e.get('hands in the room') or {}; j = e.get('joints in the room', d.get('joints', d)); full = [s for s in ('left', 'right') if (hands.get(s + ' hand') or {}).get('shape') == 'hold']
            for s in scooping(j, {s: (hands.get(s + ' hand') or {}).get('palm') for s in ('left', 'right')}):
                if s not in full: print('      the %s arm: %s' % (s, OUT)); bad += 1
            if q.gesture:
                e = (d.get('people') or {}).get(n, {}); s, no, say = as_gesture(r['features'], q.gesture, q.side, [float(x) for x in q.target.split(',')] if q.target else None, e.get('joints in the room', d.get('joints')))
                print('      as "%s" with the %s hand: %s' % (q.gesture, s, 'like the recorded people' if not no and not say else 'NOT like the recorded people')); bad += bool(no or say)
                for k, v, lo, mid, hi in no: print('        %s: %s, people %s to %s, mostly %s' % (measure.WORDS[k], *(('%.2f' if k == 'reach' else '%.0f') % x for x in (v, lo, hi, mid))))
                if say: print('        ' + say)
    if q.picture: picture(q.picture, pics[:6]); print(q.picture)
    return 1 if bad else 0


if __name__ == '__main__': sys.exit(main())
