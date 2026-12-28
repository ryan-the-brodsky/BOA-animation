"""How far a joint of a healthy grown-up goes, in degrees, and what to do when a pose asks for more. The usual ranges of the clinics (AAOS), a little more where weight presses or both joints of a chain help; from memory.
0 is the person standing with hanging arms, palms to the thighs, looking straight on."""
import copy
import time
import numpy as np
from body import SIDES, unit, twist_of

#        motion: (words when too far one way, limit), (words the other way, limit)
TABLE = {
    'raised': (('upper arm raised', 178), ('', 999)), 'behind': (('upper arm drawn back', 57), ('', 999)), 'turn': (('upper arm turned out', 88), ('upper arm turned in', 102)),       # turned out: 66 when raised to the side, 50 above the head
    'elbow': (('elbow bent', 150), ('elbow bent backwards', 3)), 'forearm': (('palm turned down and out', 92), ('palm turned up and out', 92)),
    'bend': (('hand bent to the palm', 80), ('hand bent back', 72)), 'side': (('hand bent to the thumb', 24), ('hand bent to the little finger', 38)),                                 # bent back 92 when the palm presses on something
    'hip': (('thigh raised', 130), ('thigh drawn back', 25)), 'hip out': (('thigh to the side', 50), ('thigh to the inside', 32)), 'hip turn': (('thigh turned out', 52), ('thigh turned in', 42)),     # raised 95 with a straight knee
    'knee': (('knee bent', 158), ('knee bent backwards', 3)), 'foot': (('foot bent up', 36), ('foot stretched down', 65)),
    'head turn': (('head turned to the left', 78), ('head turned to the right', 78)), 'head nod': (('head nodded', 62), ('head laid back', 62)), 'head tilt': (('head tilted', 45), ('head tilted', 45)),
    'spine bend': (('trunk bent', 95), ('trunk arched', 40)), 'spine lean': (('trunk leaned', 42), ('trunk leaned', 42)), 'spine twist': (('trunk twisted', 52), ('trunk twisted', 52))}


def measured(p):
    """All joints of a posed person: (side or '', motion, degrees, limit one way, limit the other way)."""
    out = []; T = {k: (a[1], b[1]) for k, (a, b) in TABLE.items()}; C = p.G['spine01']
    for x, side in (('L', 'left'), ('R', 'right')):
        a, l, b = p.angles['arm.' + x], p.angles['leg.' + x], p.b; h = p.s.get('hand.' + x, {}); q = 1 if x == 'L' else -1; d = p.G['upperarm02.' + x] @ b.arm[x]['d']; up = np.degrees(np.arccos(np.clip(-d @ C[:, 2], -1, 1)))
        T_ = dict(T); T_['turn'] = (float(np.interp(up, [0, 90, 180], [88, 66, 50])), 102); presses = 'to' in h and not isinstance(h['to'], str) and h.get('palm') is not None and h.get('shape') in ('flat', 'spread') and p.G['wrist.' + x][:, :] @ b.arm[x]['n'] @ [0, 0, 1] < -.8
        if presses: T_['bend'] = (80, 92)
        for k, v in (('raised', up), ('behind', np.degrees(np.arcsin(np.clip(d @ C[:, 1], -1, 1)))), ('turn', a['turn']), ('elbow', a['elbow']), ('forearm', a['forearm']), ('bend', a['bend']), ('side', a['side'])): out.append((side, k, float(v)) + T_[k])
        R = p.G['root']; rel = R.T @ p.G['upperleg02.' + x]; t = rel @ b.leg[x]['d']; k = l['knee']; T_['hip'] = (float(np.interp(k, [10, 80], [98, 130])), 25)
        up = np.degrees(np.arctan2(-t[1], -t[2])); up += 360 * (up < -100)
        for n, v in (('hip', up), ('hip out', np.degrees(np.arcsin(np.clip(q * t[0], -1, 1)))), ('hip turn', -q * float(twist_of(rel, b.leg[x]['d']))), ('knee', k), ('foot', l['foot'])): out.append((side, n, float(v)) + T_[n])
    h, s = p.angles['head'], p.s['spine']
    for n, v in (('head turn', h['turn']), ('head nod', h['nod']), ('head tilt', h['tilt']), ('spine bend', s.get('bend', 0)), ('spine lean', s.get('lean', 0)), ('spine twist', s.get('twist', 0))): out.append(('', n, float(v)) + T[n])
    return out


def broken(p, slack=1.):
    """What is outside: (side, motion, degrees, limit, too far, sentence)."""
    out = []
    for side, k, v, hi, lo in measured(p):
        for w, x, top in ((TABLE[k][0][0], v, hi), (TABLE[k][1][0], -v, lo)):
            if x > top + slack: out.append((side, k, v, top if w == TABLE[k][0][0] else -top, x - top, '%s %.0f degrees, %.0f too far (a person can %.0f)' % ((side + ' ' + w).strip(), abs(x), x - top, top)))
    return out


def gentler(p, spec):
    """The same description, a step nearer to what the joints allow; also what was changed, in words."""
    from pose import key, plain, ARM
    s = {key(k): copy.deepcopy(v) for k, v in spec.items()}; said = {}
    def put(part, name, v): s.setdefault(part, {}); s[part] = dict(s[part]); s[part][name] = v; said[plain(part) if '.' in part else part] = s[part]
    for side, k, v, lim, much, _ in broken(p):
        x = 'L' if side == 'left' else 'R'; q = 1 if x == 'L' else -1; arm, hand, leg, foot = 'arm.' + x, 'hand.' + x, 'leg.' + x, 'foot.' + x; aims = 'to' in p.s.get(hand, {})
        if not side: part, n = k.split(); put({'spine': 'spine', 'head': 'head'}[part], n, round(p.s.get(part, {}).get(n, 0) + (lim - v) * 1.02, 1)); continue
        if k in ('bend', 'side', 'forearm', 'turn', 'behind', 'raised', 'elbow'):
            if not aims:
                a = dict(ARM); a.update(p.s.get(arm, {})); n = {'bend': 'wrist', 'side': 'side', 'forearm': 'palm', 'turn': 'turn', 'elbow': 'bend', 'behind': 'front', 'raised': 'front'}[k]
                if n == 'bend' and n not in a: continue
                step = (lim - v) * 1.03; put(arm, n, round(a.get(n, 0) + (step if k != 'behind' else much * 1.05) * (1 if k != 'raised' else np.sign(a['front'] or 1)), 1)); continue
            h = dict(s.get(hand, p.s[hand])); a = p.b.arm[x]; Gh = p.G['wrist.' + x]; f = p.G['lowerarm01.' + x] @ a['f']; g, n = Gh @ a['g'], Gh @ a['n']
            if h.pop('elbow', None) is not None: s[hand] = h; said[plain(hand)] = h; continue                     # first let the arm find its elbow by itself
            if h.get('exact') or h.get('palm') is None and h.get('fingers') is None and k not in ('bend', 'side', 'forearm'): continue      # exact: it is not turned until it works, somebody has to hear how much is missing
            from body import rot
            axis = {'bend': np.cross(f, n), 'side': n * q, 'forearm': f * q}.get(k)
            if axis is None: axis = unit(p.G['upperarm02.' + x] @ a['d']) * -q
            R = rot(unit(axis), (lim - v) * .6); h['fingers'], h['palm'] = tuple(round(float(c), 2) for c in R @ g), tuple(round(float(c), 2) for c in R @ n); s[hand] = h; said[plain(hand)] = h
        elif k == 'foot' and 'to' in p.s.get(foot, {}) and lim > 0: put(foot, 'heel', round(p.s[foot].get('heel', 0) + much * 1.6, 1)); s[foot] = dict(p.s[foot], **s[foot]); said[plain(foot)] = s[foot]
        elif k == 'knee' and 'to' in p.s.get(foot, {}) and lim > 0: put('hips', 'up', round((p.root[2] - p.floor) / p.k + .02 * max(1, much / 8), 3))
        elif k == 'hip' and 'to' in p.s.get(foot, {}): put('hips', 'tilt', round(p.s['hips'].get('tilt', 0) - float(np.sign(lim)) * much * 1.03, 1))
        elif leg in p.s and 'to' not in p.s.get(foot, {}): n = {'hip': 'front', 'hip out': 'out', 'hip turn': 'turn', 'knee': 'bend', 'foot': 'foot'}[k]; w = p.s[leg].get(n, 0); w = 0 if isinstance(w, str) else w; put(leg, n, round(w + (lim - v) * 1.03, 1)); s[leg] = dict(p.s[leg], **s[leg]); said[plain(leg)] = s[leg]
    return s, said


LONG, ENOUGH = 5, 20                                                  # seconds: after the first the search says what it looks for, after the second it gives up with the best it has found


def nearest(make, spec, tries=9, who=''):
    """The nearest pose that works: (changed parts, True when all joints are inside). make: description -> posed person."""
    said = {}; p = make(spec); begun, told, best = time.time(), False, None; bad = lambda q: sum(o[4] for o in broken(q))

    def late():
        nonlocal told
        t = time.time() - begun
        if t > LONG and not told: told = True; print('  looking for the nearest pose that works%s: %s' % (' for ' + who if who else '', '; '.join(o[5] for o in broken(p)[:3])), flush=True)
        return t > ENOUGH
    for _ in range(tries):
        if not broken(p): return said, True, p
        if best is None or bad(p) < bad(best[1]): best = dict(said), p
        if late(): return best[0], False, best[1]
        new, what = gentler(p, spec)
        if not what: break
        said.update(what); spec = new; p = make(spec)
    for part in ('fingers', 'palm'):                                  # last help: the hand chooses its own turn
        if late(): break
        for side, x in (('left', 'L'), ('right', 'R')):
            if any(o[0] == side and o[1] in ('bend', 'side', 'forearm', 'turn', 'behind', 'elbow') for o in broken(p)) and part in p.s.get('hand.' + x, {}) and not p.s['hand.' + x].get('exact'):
                from pose import key
                spec = {key(k): v for k, v in spec.items()}; h = {k: v for k, v in spec['hand.' + x].items() if k != part}; spec['hand.' + x] = h; said[side + ' hand'] = h; p = make(spec)
    return (said, True, p) if not broken(p) else (said, False, p) if best is None or bad(p) <= bad(best[1]) else (best[0], False, best[1])
