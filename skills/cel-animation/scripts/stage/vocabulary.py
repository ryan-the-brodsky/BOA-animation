"""Every word that a scene may use, on every level. A word the stage does not know is told, never passed over in silence."""
import difflib

ANGLES = 'bend lean twist'
LEVELS = dict(
    person='who name at face pose side phase step on look eyes mouth floor soft shrug body moves short head spine hips', move='frame hold stop first stays overlap late',
    head='turn nod tilt look eyes mouth', spine=ANGLES, hips='tilt lean turn drop shift up', hand='to off at shape hold along slant end palm fingers elbow exact', arm='front out bend turn palm wrist side on toward exact',
    foot='to off toe heel roll way knee pointed', leg='front out bend turn foot own', shrug='left right', thing='name at turn tip box cylinder along plane flat moves with',
    camera='at to lens view wide roll size', light='sun height lamp', scene='people things camera light size crop on fps frames')
LEVELS = {k: v.split() for k, v in LEVELS.items()}; LEVELS['scene'].append('open walls')
LIMBS = ('hand', 'arm', 'foot', 'leg'); QUIET = ('carry', 'moving', 'settle', 'seat', 'lying', 'leaning', 'own bend')                # words of the stage itself
PERSON = LEVELS['person'] + [a + ' ' + b for a in ('left', 'right') for b in LIMBS]
OTHER = {'gaze': 'look', 'eye': 'look', 'eyeline': 'look', 'position': 'at', 'pos': 'at', 'place': 'at', 'location': 'at', 'rotation': 'turn', 'rotate': 'turn', 'yaw': 'turn', 'pitch': 'nod', 'facing': 'face', 'direction': 'face', 'fov': 'view', 'focal': 'lens',
         'target': 'to', 'aim': 'to', 'goal': 'to', 'grip': 'hold', 'grasp': 'hold', 'radius': 'cylinder', 'forward': 'front', 'sideways': 'out', 'seat': 'on', 'height': 'box', 'down': 'drop', 'lift': 'heel', 'torso': 'spine', 'back': 'spine', 'trunk': 'spine', 'neck': 'head', 'pelvis': 'hips', 'shoulders': 'shrug', 'azimuth': 'sun', 'elevation': 'height'}
WAYS = 'up down forward back left right in out'.split(); SUN = 'left right front back'.split(); SHOW = {'person': 'the person', 'move': 'a pose of `moves`', 'thing': 'things'}


def lift(spec):
    """look, eyes and mouth may stand in head=dict(...) or directly with the person: here they are brought to the person."""
    h = spec.get('head')
    if not isinstance(h, dict) or not any(k in h for k in ('look', 'eyes', 'mouth')): return spec
    return {**{k: v for k, v in spec.items() if k != 'head'}, **{k: v for k, v in h.items() if k in ('look', 'eyes', 'mouth')}, 'head': {k: v for k, v in h.items() if k not in ('look', 'eyes', 'mouth')}}


def nearest(word, own, level):
    w = str(word).lower().replace('_', ' ').replace('-', ' ').strip(); low = {k.lower(): k for k in own}
    if w in low: return 'write "%s"' % low[w]
    if OTHER.get(w) in own: return 'do you mean "%s"?' % OTHER[w]
    m = difflib.get_close_matches(w, list(low), 1, .7)
    if m: return 'do you mean "%s"?' % low[m[0]]
    at = [k for k, v in LEVELS.items() if k != level and w in v and k not in ('scene', 'shrug')]
    if at: return '"%s" belongs to %s' % (w, ' or '.join(SHOW.get(k, k) for k in at[:4]))
    m = difflib.get_close_matches(w, list(low), 1, .5); return ('the nearest is "%s"; ' % low[m[0]] if m else '') + 'known here: ' + ', '.join(own)


def check(d):
    """All unknown words of a scene, one sentence each."""
    import pose as P
    out = []; say = lambda where, text: out.append('%s: %s' % (where, text))

    def level(where, e, own, name, quiet=()):
        if not isinstance(e, dict): say(where, 'must be dict(...) with %s' % ', '.join(own)); return {}
        for k in e:
            if k not in own and k not in quiet and not str(k).startswith('_'): say(where, 'the stage does not know the word "%s", it does nothing: %s' % (k, nearest(k, own, name)))
        return e

    def one(where, what, v, known):
        """A value that is a word, or a direction of several words."""
        if isinstance(v, str):
            for w in ([v] if known is not WAYS and known is not SUN else v.replace('-', ' ').replace(' and ', ' ').split()):
                if w not in known and not (known is WAYS and w == 'camera'): say(where, '%s="%s": "%s" is not known: %s' % (what, v, w, nearest(w, list(known), '')))

    def person(where, s, more=(), common=None):
        """common: what stands outside of `moves`; then s is one pose."""
        s = {P.plain(P.key(k)): v for k, v in level(where, {P.plain(P.key(k)): v for k, v in s.items()}, PERSON + list(more), 'person', QUIET).items()}; whole = {**{P.plain(P.key(k)): v for k, v in (common or {}).items()}, **s}; pose = whole.get('pose', 'stand')
        one(where, 'side', s.get('side'), ('left', 'right', 'L', 'R')); one(where, 'first', s.get('first'), ('hips', 'chest', 'head'))
        for part in ('head', 'spine', 'hips'):
            if part in s: level(where + ', ' + part, s[part], LEVELS[part], part)
        if isinstance(s.get('shrug'), dict): level(where + ', shrug', s['shrug'], LEVELS['shrug'], 'shrug')
        if isinstance(s.get('late'), dict): level(where + ', late', s['late'], ('left', 'right', 'left hand', 'right hand'), 'move')
        for side in ('left ', 'right '):
            for limb in LIMBS:
                n = side + limb
                if n not in s: continue
                at = where + ', ' + n; e = level(at, s[n], LEVELS[limb], limb, ('lift',)); [one(at, k, e.get(k), WAYS) for k in ('palm', 'fingers', 'elbow', 'toward', 'way')]
                if limb == 'foot': one(at, 'knee', e.get('knee'), WAYS)
                if limb == 'leg': one(at, 'foot', e.get('foot'), ('tucked', 'pointed'))
                if limb == 'hand':
                    if e.get('shape') and e['shape'] not in P.SHAPES: import wardrobe      # it brings the hands that hold a cup, a phone, a tray, a book
                    one(at, 'shape', e.get('shape'), P.SHAPES); one(at, 'at', e.get('at'), ('palm', 'grip', 'tip', 'pinch', 'knuckles', 'wrist', 'back'))
                    lost = [k for k in ('elbow', 'palm', 'fingers', 'at', 'off') if k in e]
                    if lost and 'to' not in e and (side + 'arm' in whole or pose not in ('sit', 'all fours')) and common is None and 'moves' not in s: say(at, '%s without `to` does nothing: say where the hand is, or turn the arm with "%sarm"' % (', '.join(lost), side))
                if limb == 'arm' and 'to' in (s.get(side + 'hand') or {}) and e: say(at, 'does nothing, because "%shand" has a place (`to`): use its elbow, palm, fingers' % side)
                if limb == 'leg' and 'to' in (s.get(side + 'foot') or {}) and e: say(at, 'does nothing, because "%sfoot" has a place (`to`): use its knee, toe, heel' % side)
        if common is None and 'moves' not in s:
            for k, poses in (('phase', ('walk',)), ('step', ('walk',)), ('on', ('sit', 'kneel', 'all fours', 'lie on the back', 'lie on the side'))):
                if k in s and pose not in poses: say(where, '"%s" does nothing in the pose "%s"' % (k, pose))
    if '__name__' not in d and '__builtins__' not in d: level('scene', d, LEVELS['scene'], 'scene', ('scene', 'scenes', 'title', 'name'))
    for i, s in enumerate(d.get('people', [])):
        n = str(s.get('name', s.get('who', 'person %d' % (i + 1)))); person(n, s); mv = s.get('moves')
        if mv: common = {k: v for k, v in s.items() if k != 'moves'}; [person('%s, pose %s' % (n, f), m, LEVELS['move'], common) for f, m in (((m.get('frame'), m) for m in mv) if isinstance(mv, list) else mv.items())]
    for i, t in enumerate(d.get('things', [])):
        n = str(t.get('name', 'thing %d' % (i + 1))) if isinstance(t, dict) else 'thing %d' % (i + 1); level(n, t, LEVELS['thing'], 'thing')
        if isinstance(t, dict) and not any(k in t for k in ('box', 'cylinder', 'plane')): say(n, 'has no form: box=(wide, deep, high), cylinder=(diameter, length) or plane=(wide, high)')
        if isinstance(t, dict) and isinstance(t.get('moves'), dict): [level('%s at %s' % (n, f), m, LEVELS['thing'], 'thing') for f, m in t['moves'].items()]
    if d.get('camera'): level('camera', d['camera'], LEVELS['camera'], 'camera')
    if d.get('light'): one('light', 'sun', level('light', d['light'], LEVELS['light'], 'light').get('sun'), SUN)
    return out
