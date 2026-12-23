"""Heads for the soft look. figure(head=...) takes any function(c) that draws in the units of the drawing; these two are ready:

    cast_head(b, look)      the head of the cast file as the ink renderer of scripts/stage draws it (hair, face words, beard, glasses), laid down again with pigment and brush. face='smile', ('anger', .5), ('calm', 'A') with the mouth of a sound, or a table of wardrobe.FACE. head.look(face) changes only the face
    plain_head(b, look)     one plain example to copy from: a head built only from the places the stage gives (crown, chin, eyes, nose, mouth, ear)"""
import json
import numpy as np, skia as sk
from soft_brush import LINE, draw, fill, ink, layer, mixed, oval, part, path, skin, tone, wash
from soft_figure import U, curve, even, form, unit

HEAD = {'face', 'eye1', 'eye-1', 'iris1', 'iris-1', 'brow1', 'brow-1', 'mouth', 'hair', 'beard', 'glasses', 'hat'}
PLACE = {'eye1': 'eye', 'eye-1': 'eye', 'iris1': 'iris', 'iris-1': 'iris', 'brow1': 'brow', 'brow-1': 'brow', 'glasses': 'hair', 'hat': 'hair', 'beard': 'face'}      # what the Canvas of the film machine calls them


_worn = {}                                                    # everybody is dressed once


class cast_head:
    def __init__(s, b, look, face={}, side='left', fine=3.):
        """b: a Body made by soft.posed() (it still knows the person of the stage). side: where the light comes from. fine: points of the sheet for one unit of the drawing."""
        import ink as thin, wardrobe                          # of scripts/stage
        p = b.person; key = id(p.b), json.dumps(look, sort_keys=True); o, k = _worn[key] = _worn.get(key) or wardrobe.person(look, p.b); st = wardrobe.still(o, p, 1 if (look.get('hair') or {}).get('style', 'short') in ('short', 'bald', 'crop', 'bob') else 4); cam = b.data['camera']; view = thin.View(cam['at'], cam['right'], cam['up'], cam['fwd'], cam['f'] * b.Q, *b.mid); at = np.array([b.p['head'][n][:2] for n in ('crown', 'chin', 'nose tip', 'nape', 'left ear', 'right ear')]) * b.Q; h = np.linalg.norm(at[0] - at[1])
        body = view(st['V'])[:, :2]; lo, hi = np.floor(np.minimum(body.min(0), at.min(0) - .5 * h)) - 8, np.ceil(np.maximum(body.max(0), at.max(0) + .5 * h)) + 8; fine = min(fine, 330 / max(20, h)); W, H = (int(v) for v in (hi - lo) * fine)
        light = np.array(cam['right']) * (-.55 if side == 'left' else .55) - np.array(cam['fwd']) * .62 + np.array([0, 0, .80]); paint = wardrobe.draw(k, st, view.scaled(fine, *lo), W, H, fine * .62, face, sun=light); flesh, dark = wardrobe.two(look.get('skin', 'efc4a7'))[:2]; nose, h = (np.array(b.p['head']['nose tip'][:2]) * b.Q - lo) * fine, h * fine; s.lo, s.fine, s.k, s.paint = lo, fine, b.per_metre('skull on neck'), paint
        s.known = flesh, dark, (b.at('neck') * .45 + b.at('skull on neck') * .55 - lo) * fine, nose, h, (look.get('face') or {}).get('cheek') == 'hollow'; s._take()

    def look(s, face):
        """The same head with another mouth or other eyes: for somebody who speaks. Nothing is measured again."""
        s.paint.look(face); s._take(); return s

    def _take(s):
        flesh, dark, neck, nose, h, hollow = s.known; names = s.paint.sheet.names; ops = [(names.get(id(q), 'body'), q) for q in s.paint.shapes()]; s.ops, s.back = [], []
        cut = next((i for i, (n, q) in enumerate(ops) if n == 'body' and q[0] == 'fill' and q[2] == flesh and q[1].contains(*neck)), 0)
        for i, (n, q) in enumerate(ops):
            box = q[2].computeTightBounds() if q[0] == 'clip' and n == 'face' and q[3] == dark else None      # the plane of shade under a cheekbone looks cut out in this soft light: left away
            cheek = box is not None and max(box.left() - nose[0], nose[0] - box.right()) > .055 * h and -.13 * h < box.centerY() - nose[1] < .30 * h
            if n in HEAD and (hollow or not cheek): (s.back if i < cut and n == 'hair' else s.ops).append((n, q))

    def lay(s, c, ops):
        with layer(c, *s.lo, 1 / s.fine):
            for n, q in ops: _one(c, n, q, s.fine, s.k)

    def behind(s, c): s.lay(c, s.back)
    def __call__(s, c): s.lay(c, s.ops)


def _one(c, n, q, fine, k):
    big = max(1.6, 3.3 * (k / U) ** .6) * fine                # the brush of the body, in points of this sheet
    if q[0] == 'group':
        c.save(); c.clipPath(q[1], sk.ClipOp.kIntersect, True); [_one(c, n, r, fine, k) for r in q[2]]; c.restore(); return
    clip, q = (q[1], ('fill' if q[0] == 'clip' else 'line', *q[2:])) if q[0] in ('clip', 'clipline') else (None, q)
    with part(c, PLACE.get(n, n)):
        if clip is not None: c.save(); c.clipPath(clip, sk.ClipOp.kIntersect, True)
        if q[0] == 'fill': draw(c, q[1], wash(q[2], 1.) if n in ('face', 'hair', 'beard', 'hat') and len(str(q[2]).lstrip('#')) == 6 else q[2])
        else: ink(c, q[1], min(big, max(big * .42, float(q[2]) * 1.05)), q[3] if len(q) > 3 and isinstance(q[3], str) else LINE)
        if clip is not None: c.restore()


class plain_head:
    """Copy this one and make it a character: the places come from the stage, so whatever you draw on them turns, tilts and nods with the pose."""

    def __init__(s, b, look, light=(.45, .62)): s.b, s.look, s.light = b, look, light

    def __call__(s, c):
        b, look = s.b, s.look; h = {n: np.array(v[:2]) * b.Q for n, v in b.p['head'].items()}; hidden = set(b.p.get('head hidden', ())); k = b.per_metre('skull on neck'); lw = max(1.6, 3.3 * (k / U) ** .6); main, dark = skin(look.get('skin', 'efc4a7')); hair = (look.get('hair') or {}).get('colour', '4a3428'); down = unit(h['chin'] - h['crown']); own = b.outlines('head')
        if not own: return
        o = even(max(own, key=len), 1.); shape = form([o], 3); near = 1 if s.light[0] > 0 else -1
        with part(c, 'face'):
            draw(c, shape, wash(main, 1.02))
            with layer(c, clipper=shape):
                for q in b.outlines('head', 'shadow'): draw(c, form([even(q, 2.)], 3), wash(dark, .69))
            ink(c, path(np.concatenate([o[::6], o[:1]]), False), lw)
        for sd in ('left ', 'right '):
            if sd + 'eye outer' in hidden or sd + 'eye inner' in hidden: continue
            a, z = h[sd + 'eye outer'], h[sd + 'eye inner']; m, w = (a + z) / 2, np.linalg.norm(a - z) * .62 + 1e-6; v = (z - a) / 2; eye = np.concatenate([curve([a - v * .1, m - down * w * .52, z + v * .1]), curve([z + v * .1, m + down * w * .40, a - v * .1])])
            with part(c, 'eye'): draw(c, eye, 'f7efe0')
            with part(c, 'iris'), layer(c, clipper=eye): oval(c, *(m - down * w * .04), w * .40, w * .46, look.get('eyes', '5a4030')); oval(c, *(m - down * w * .04), w * .19, w * .22, '241a1c')
            with part(c, 'face'): ink(c, eye[:15], lw * .95); ink(c, eye[-11:-3], lw * .4, dark)
            with part(c, 'brow'): ink(c, curve([a - v * .35 - down * w * .80, m - down * w * 1.30, z + v * .1 - down * w * 1.02]), lw * 1.5, tone(hair, .8))
        with part(c, 'face'):
            side = np.sign((h['nose tip'] - (h['left ear'] + h['right ear']) / 2)[0]) or 1; ink(c, curve([h['nose bridge'] + down * .02 * k + (side * .004 * k, 0), h['nose tip'] + (side * .004 * k, 0), h['nose base'] + (-side * .002 * k, 0)]), lw * .75, mixed(dark, LINE, .5))
        with part(c, 'mouth'): ink(c, curve([h['left mouth corner'], h['mouth'] + down * .002 * k, h['right mouth corner']]), lw * .85, '6b2f2a')
        with part(c, 'hair'):                                 # everything of the head above a line from ear to ear over temples and hairline, a little larger than the skull
            u = np.array([-down[1], down[0]]); seen = lambda n: n not in hidden; mid = (h['crown'] + h['back of head']) / 2; big = form([mid + (o - mid) * 1.055 - down * .006 * k], 3)
            line = sorted([h['hairline'], *(h[n] + down * .004 * k for n in ('left temple', 'right temple') if seen(n)), *(h[n] - down * .018 * k for n in ('left ear', 'right ear') if seen(n))], key=lambda p: p @ u); a, z = line[0] - u * .3 * k, line[-1] + u * .3 * k; line = np.concatenate([[a], curve(line), [z]])
            hair_ = sk.Op(big, path(np.concatenate([line, [z - down * .6 * k, a - down * .6 * k]])), sk.PathOp.kIntersect_PathOp)
            if hair_ and not hair_.isEmpty(): fill(c, hair_, hair, lw)
