"""The numbers of a gesture, for one arm: the same for a drawn pose and for a recorded person."""
import numpy as np
import figure
from shape import unit
UP = np.array([0, 0, 1.])
angle = lambda a, b: float(np.degrees(np.arccos(np.clip(unit(a) @ unit(b), -1, 1))))
WORDS = {'elbow': 'elbow bent (degrees)', 'wrist': 'hand bent against the forearm', 'reach': 'how far the arm is stretched (1 = straight)', 'below': 'elbow below the line from shoulder to fingertip (cm)', 'outside': 'elbow outside that line (cm)', 'out': 'arm to the side of where the chest points',
         'high': 'arm above the horizontal', 'twist': 'chest turned against the hips, to the side of the arm', 'bend': 'trunk bent forward', 'lean': 'trunk leaned to the side of the arm', 'eyes': 'face away from the direction of the hand', 'other': 'the other upper arm away from hanging', 'upper': 'upper arm away from hanging',
         'hand forward': 'hand in front of the hips (cm)', 'hand aside': 'hand beside the middle (cm)', 'hand high': 'hand above the hips (cm)', 'mouth': 'hand to mouth (cm)', 'nod': 'face down', 'hands apart': 'between the hands (cm)', 'other elbow': 'the other elbow bent', 'shoulder over hand': 'shoulder in front of the hand (cm)'}


def arm(f, s):
    """f: blocks of numbers (k,) of one pose; s: 'left ' or 'right '. Centimetres are those of a man of 1.75."""
    f = {k: np.asarray(v, float).reshape(-1) for k, v in f.items() if k != 'known'}; p = figure.points(f); q = 1 if s == 'left ' else -1; o = 'right ' if s == 'left ' else 'left '; C = figure.frame(f['chest'], np.arctan2(*f['twist'])); sh, el, wr, tip = (p[s + x] for x in ('shoulder', 'elbow', 'wrist', 'tip'))
    v = tip - sh; line = unit(v); e = el - sh; off = e - (e @ line) * line; side = unit(np.cross(UP, line)); loc = C.T @ v; face = C @ f['face']; flat = lambda a: np.array([a[0], a[1], 0]); mouth = p['head'] + face * .10 - (C @ f['crown']) * .055
    return {'elbow': angle(e, wr - el), 'wrist': angle(wr - el, tip - wr) if np.isfinite(f[s + 'hand']).all() else float('nan'), 'reach': float(np.linalg.norm(v)) / (figure.L['upper'] + figure.L['fore'] + figure.L['hand']), 'below': -off[2] * 100, 'outside': q * float(off @ side) * 100 * (-1 if loc[1] > 0 else 1), 'out': q * float(np.degrees(np.arctan2(loc[0], -loc[1]))), 'high': float(np.degrees(np.arcsin(line[2]))),
            'twist': q * float(np.degrees(np.arctan2(*f['twist']))), 'bend': float(np.degrees(np.arctan2(-f['chest'][1], f['chest'][2]))), 'lean': q * float(np.degrees(np.arctan2(f['chest'][0], f['chest'][2]))), 'eyes': angle(flat(face), flat(line)), 'other': angle(-UP, p[o + 'elbow'] - p[o + 'shoulder']), 'upper': angle(e, -UP),
            'hand forward': -wr[1] * 100, 'hand aside': q * wr[0] * 100, 'hand high': wr[2] * 100, 'mouth': float(np.linalg.norm(wr + unit(tip - wr) * .09 - mouth)) * 100, 'nod': -float(np.degrees(np.arcsin(np.clip(face[2], -1, 1)))), 'hands apart': float(np.linalg.norm(wr - p[o + 'wrist'])) * 100, 'other elbow': angle(p[o + 'elbow'] - p[o + 'shoulder'], p[o + 'wrist'] - p[o + 'elbow']), 'shoulder over hand': -(sh - wr)[1] * 100}
