"""The scooping hand: one hand held before the belly, palm up, elbow at the waist. natural.py asks it of a pose, chart.py of a movement. Needs nothing but Python."""
import math

SCOOP = dict(level=25, near=.8, up=.35, elbow=35, pictures=6)          # the scooping hand: forearm within so many degrees of level, hand so many heads from the middle of the belly, palm this far up (1 = quite), upper arm so close to the trunk, longer than so many pictures
OUT = 'a hand scoops before the belly, palm up, elbow at the waist. That is what a program draws when somebody "explains". The hand goes OUT from the shoulder, or it stays down'


def scooping(j, palms, head=None):
    """Sides whose hand scoops before the belly in this pose. j: {joint: [x, y, z]} in metres, z up; palms: {side: where the palm looks, or None: then the palm does not count}. head: its height in metres."""
    V = lambda k: [float(x) for x in j[k]]; sub = lambda a, b: [x - y for x, y in zip(a, b)]; dot = lambda a, b: sum(x * y for x, y in zip(a, b)); size = lambda a: dot(a, a) ** .5 or 1e-9; one = lambda a: [x / size(a) for x in a]; mid = lambda k: [(x + y) / 2 for x, y in zip(V('left ' + k), V('right ' + k))]
    hips, chest = mid('hip'), mid('shoulder'); up = one(sub(chest, hips)); across = one(sub(V('left shoulder'), V('right shoulder'))); front = [up[1] * across[2] - up[2] * across[1], up[2] * across[0] - up[0] * across[2], up[0] * across[1] - up[1] * across[0]]; head = head or .46 * size(sub(chest, hips)); out = []
    for s in ('left', 'right'):
        S, E, W = (V('%s %s' % (s, k)) for k in ('shoulder', 'elbow', 'wrist')); fore, arm = one(sub(W, E)), one(sub(E, S)); hand = [w + .35 * head * x for w, x in zip(W, fore)]; d = sub(hand, [h + .36 * (c - h) for h, c in zip(hips, chest)]); palm = (palms or {}).get(s)
        if abs(math.degrees(math.asin(max(-1, min(1, fore[2]))))) <= SCOOP['level'] and math.hypot(dot(d, up), dot(d, across)) <= SCOOP['near'] * head and abs(dot(d, front)) > .3 * head and -dot(arm, up) >= math.cos(math.radians(SCOOP['elbow'])) and (palm is None or palm[2] / size(palm) >= SCOOP['up']): out.append(s)
    return out
