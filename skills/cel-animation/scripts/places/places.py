#!/usr/bin/env python3
"""Rooms and streets from a floor plan in metres, painted as layers for the film machine. How to write a plan: Places.md

  places.py shelf                            the ready plans
  places.py new NAME LIKE FILM               a plan to change, copied from the shelf          -> FILM/places/NAME.plan.json
  places.py plan NAME FILM                   the floor plan drawn, with marks and cameras     -> FILM/places/looks/NAME-plan.jpg
  places.py views NAME FILM [HOUR]           eight cameras, small and grey, with grey people  -> FILM/places/looks/NAME-views.jpg
  places.py paint NAME VIEW FILM [HOUR]      one painting; VIEW may be "all"                  -> FILM/places/NAME_VIEW.json and its layers
  places.py words                            every thing, material and hour that a plan can name

The hour stands in the plan; another one makes one more painting, NAME_VIEW_HOUR. "small" at the end paints at half size, to look only."""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; sys.path.pop(0); right_python.go()
import json, math, os, re, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import places_life as life_
import places_things as T
from places_mesh import DRY, NOLINE, NOSUN, SHELL, Chance, Mesh, rgb

WALLS = {'north': 0, 'south': 180, 'east': -90, 'west': 90}
STYLE = HERE / 'places_style.json'


def style(file=None, more=None):
    s = json.loads(STYLE.read_text())
    for x in ([json.loads(Path(file).read_text())] if file else []) + ([more] if more else []):
        for k, v in x.items():
            if k in ('paint', 'hours'): [s[k].__setitem__(a, {**s[k].get(a, {}), **b}) for a, b in v.items()]
            elif isinstance(v, dict): s[k] = {**s.get(k, {}), **v}
            else: s[k] = v
    return s


def fault(t): raise SystemExit('PLAN: ' + t)


def kind_of(row, known):
    for k in row:
        if k in known: return k
    fault(f'nothing in {json.dumps(row)[:120]} names a thing. There are: {", ".join(sorted(known))}')


# ---------------------------------------------------------------- a room
def room(m, plan):
    W, D, H = plan['size']; th = plan.get('thick', .22); rows = plan.get('things', []); known = set(T.ROOM) | T.ON_WALL; names = {}
    for t in rows:
        k = kind_of(t, known); names[k] = names.get(k, 0) + 1; t['kind'], t['where'] = k, t[k]; t.setdefault('name', k if names[k] == 1 else f'{k} {names[k]}'); t['thick'], t['ceiling'] = th, H
    if len({t['name'] for t in rows}) < len(rows): fault('two things have the same name')
    spot = {'north': lambda a: (a, D), 'south': lambda a: (a, 0), 'east': lambda a: (W, a), 'west': lambda a: (0, a)}; long = dict(north=W, south=W, east=D, west=D); along = {'north': lambda a: a, 'south': lambda a: W - a, 'east': lambda a: D - a, 'west': lambda a: a}
    w = {'wall': 'wall', 'floor': 'boards', 'ceiling': 'ceiling', **plan.get('of', {})}; own = lambda q, d: m.mat(d, col=q) if isinstance(q, str) and q not in m.style['paint'] else m.mat(q or d)
    m.begin('floor', 'floor', layer='ground'); m.flat(own(w['floor'], 'boards'), 0, 0, W, D, 0, flag=NOLINE | (T.ACROSS if plan.get('boards') == 'away' else 0)); m.flat('hollow', -th, -th, W + th, D + th, -.02, flag=NOLINE)
    m.begin('ceiling', 'shell', wall='up'); m.flat(own(w['ceiling'], 'ceiling'), 0, 0, W, D, H, flag=SHELL); m.flat('hollow', -th, -th, W + th, D + th, H + .05, flag=NOLINE | SHELL)
    [m.box('wooddark', 0, y, H - .16, W, .14, .16) for y in np.arange(.9, D, 1.4)] if plan.get('beams') else None
    for side, deg in WALLS.items():
        L = long[side]; x0, y0 = {'north': (0, D), 'south': (W, 0), 'east': (W, D), 'west': (0, 0)}[side]; holes, gaps = [], []; m.begin(side + ' wall', 'shell', wall=side)
        for t in rows:
            if t['where'] != side or t['kind'] not in ('door', 'window', 'hatch'): continue
            a = along[side](t.get('at', L / 2)); q = T.size(t, *dict(door=(.9, 2.05), window=(1.2, 1.4), hatch=(1.1, .8))[t['kind']]); u = 0 if t['kind'] == 'door' else t.get('up', .9 if t['kind'] == 'window' else 1.0); holes.append((a - q[0] / 2, a + q[0] / 2, u, u + q[1]))
            if a - q[0] / 2 < 0 or a + q[0] / 2 > L or u + q[1] > H: fault(f'{t["name"]} does not fit into the {side} wall ({L} x {H} metres)')
            if t['kind'] == 'door': gaps.append((a - q[0] / 2 - .09, a + q[0] / 2 + .09))
        with m.here(x0, y0, 0, deg):
            mine = plan.get('walls', {}).get(side, {}); mine = {'wall': mine} if isinstance(mine, str) else mine; q = {**w, **mine}; low = q.get('low'); lh = q.get('low_high', 1.1 if low else 0); m.wall(own(q['wall'], 'wall'), 0, L, H, th, holes, low=(lh, own(low, 'wainscot')) if low else None, flag=SHELL, outer='hollow' if not plan.get('outside') else own(plan.get('house'), 'render') if plan.get('house') else 'render'); X = [0]
            for a, b in sorted(gaps): X += [a, b]
            X.append(L)
            for a, b in zip(X[::2], X[1::2]):
                if b - a > .01: m.box(own(q.get('skirting'), 'skirting'), a, -.022, 0, b - a, .022, q.get('skirting_high', .13)); m.box(own(q.get('skirting'), 'skirting'), a, -.012, q.get('skirting_high', .13), b - a, .012, .02, tone=.08)
            if low:
                for a, b in cut(0, L, [(h[0] - .1, h[1] + .1) for h in holes if h[2] < lh]): m.box(own(q.get('rail'), 'trim'), a, -.035, lh - .02, b - a, .035, .05)
            if q.get('cornice', True): m.run(own(q.get('cornice') if isinstance(q.get('cornice'), str) else None, 'trim'), [(0, H - .13), (-.02, H - .13), (-.025, H - .07), (-.07, H - .03), (-.08, H - .001), (0, H - .001)], 0, L)
            m.box('hollow', -th, th, -.3, L + 2 * th, .02, 0.29, flag=NOLINE | SHELL)
    for t in rows:
        k, at = t['kind'], t['where']; R = m.begin(t['name'], k, wall=at if k in T.ON_WALL and isinstance(at, str) else None, **({'layer': t['layer']} if 'layer' in t else {}), floor=k == 'rug'); f = getattr(T, k)
        if isinstance(at, str):
            if at not in WALLS: fault(f'{t["name"]}: "{at}" is no wall. There are north (far), south (near), east (right), west (left), or a spot [x, y]')
            x, y = spot[at](t.get('at', long[at] / 2)); d = 0 if k in T.ON_WALL else depth_of(k, t) / 2 + .015; n = {'north': (0, -1), 'south': (0, 1), 'east': (-1, 0), 'west': (1, 0)}[at]; place = (x + n[0] * d, y + n[1] * d, 0, WALLS[at] + t.get('turn', 0))
        elif k in T.ON_WALL: fault(f'{t["name"]} hangs on a wall: say which, for example {{"{k}": "north", "at": 2.0}}')
        else: place = (at[0], at[1], at[2] if len(at) > 2 else 0, t.get('turn', 0))
        with m.here(*place): f(m, t, R)


DEEP = dict(table=.8, desk=.75, counter=.65, chair=.5, stool=.36, armchair=.85, sofa=.9, bed=2.05, cupboard=.5, sideboard=.45, shelf=.3, wallshelf=.24, fridge=.62, stove=.6, sink=.6, kitchen=.6, wallunit=.34, bench=.6, plant=.4, floorlamp=.42, bin=.3, boxes=.5, coatstand=.5, parcel=.4, piano=.75, box=.5, workbench=.7, barrel=.6, ladder=.5, planks=.45, trainseat=.6)
def depth_of(k, t): s = t.get('size'); return float(s[1]) if isinstance(s, (list, tuple)) and len(s) > 1 and k != 'shelf' else float(s[1]) if k == 'shelf' and s else DEEP.get(k, .5)


def cut(a, b, out):
    """what is left of a .. b without the pieces in out"""
    r = [(a, b)]
    for p, q in out: r = [z for x, y in r for z in ((x, min(y, p)), (max(x, q), y)) if z[1] - z[0] > .01]
    return r



def weather(plan):
    """"weather": "rain" or "snow", at any hour: wet or white ground, no sun, and it falls outside every window. {"wet": .4} is a street after the rain."""
    w = plan.get('weather') or {}; w = {w: 1.} if isinstance(w, str) else dict(w); w = {{'rain': 'wet'}.get(k, k): float(v) for k, v in w.items()}
    if bad := set(w) - {'wet', 'snow'}: fault(f'"weather" knows "rain" and "snow", not {", ".join(sorted(bad))}')
    return w

# ---------------------------------------------------------------- the whole place
class Place:
    def __init__(s, plan, look=None, people=True, shadows=True):
        """people: grey bodies on the marks, only to look at. shadows: whether they throw any; never in a painting for the film, where the film machine gives everybody a shadow"""
        s.plan = plan = json.loads(json.dumps(plan)); s.name = plan.get('name', 'place'); s.style = style(look, plan.get('style')); m = s.mesh = Mesh(s.style); s.kind = plan.get('kind', 'room'); s.marks = {k: (v if isinstance(v, dict) else dict(at=v[:2], **({'faces': v[2]} if len(v) > 2 else {}))) for k, v in plan.get('people', {}).items()}
        if s.kind == 'room': room(m, plan); s.size = plan['size'][:2]; s.box = (0, 0, *s.size)
        if s.kind != 'room' or plan.get('outside'):
            import places_town; s.box = places_town.build(m, plan, s) or s.box
        s.solid = m.thing + 1
        if people and s.marks: people_in(m, s.marks)
        s.G = m.done(); th = s.G['things']; cloth = np.array([q['kind'] == 'cloth' for q in s.G['mats']])[s.G['mat']]; s.G['cast'] = np.array([t.get('casts', not (s.kind == 'room' and t['kind'] in ('plant', 'lamp', 'floorlamp', 'picture', 'coatstand', 'hooks'))) for t in th])[s.G['thing']] & ~(cloth & np.array([t['kind'] == 'window' for t in th])[s.G['thing']]) & (shadows | np.array([t['kind'] != 'person' for t in th])[s.G['thing']]); s.G['inside'] = np.array([not t.get('outside') for t in th])[s.G['thing']]; s.G['flag'] = s.G['flag'] | (DRY * (s.G['inside'] & (s.kind == 'room'))).astype(s.G['flag'].dtype); s.scenes = {}
        T_, V = s.G['T'], s.G['V']; s.lo, s.hi = np.full((len(th), 3), 1e9), np.full((len(th), 3), -1e9); P = V[T_]; np.minimum.at(s.lo, s.G['thing'], P.min(1)); np.maximum.at(s.hi, s.G['thing'], P.max(1)); s.index = {t['name']: i for i, t in enumerate(th)}

    def spot(s, p):
        if isinstance(p, str):
            if p in s.marks: return np.array(s.marks[p]['at'][:2], float)
            if p in s.index: i = s.index[p]; return (s.lo[i] + s.hi[i])[:2] / 2
            fault(f'a camera looks at "{p}", but nobody and nothing has this name. There are: {", ".join([*s.marks, *s.index])}')
        return np.array(p[:2], float)

    # ------------------------------------------------------------ cameras
    def camera(s, view, W=3840, H=2160):
        """A level camera: uprights stay upright. One metre at the distance of the people is 3840 / wide points. "goes": 7: the picture is seven metres longer, to the right (-7: to the left), seen from the middle of the way."""
        v = dict(s.plan.get('views', {}).get(view, {})) if isinstance(view, str) else dict(view)
        if not v: fault(f'no view is called "{view}". There are: {", ".join(s.plan.get("views", {}))}')
        at = s.spot(v['from']); to = s.spot(v.get('to', [(s.box[0] + s.box[2]) / 2, (s.box[1] + s.box[3]) / 2])); f = to - at; f = f / (np.linalg.norm(f) or 1); r = np.array([f[1], -f[0]]); high = float(v.get('high', 1.35)); D = float(v.get('distance', (to - at) @ f)); wide = float(v.get('wide', 0)) or (D * 36 / v['lens'] if 'lens' in v else 3.84); px = W / wide; go = float(v.get('goes', 0)); one = W; W = 2 * round(W * (1 + abs(go) / wide) / 2); at = at + r * go / 2; hz = v.get('horizon'); cy = min(max(H * 1950 / 2160 - high * px, H * .278), H * .52)
        for n, m in s.marks.items():                                 # nobody whom the camera looks at loses the top of the head
            q = s.spot(n) - at; z = q @ f
            if z > .6 * D and abs(q @ r) < (wide + abs(go)) * z / D * .5: cy = max(cy, H * .075 + (s.tall(n) - high) * px * D / z)
        cy = hz * H if hz else min(cy, H * .66)
        import places_paint as P; e = P.eye((*at, high), (*r, 0), (0, 0, 1), (*f, 0), px * D, W * v.get('middle', .5), cy, W, H)
        return dict(eye=e, at=at, f=f, r=r, high=high, D=D, wide=wide, px=px, W=W, H=H, one=one, goes=go, view=v, hour=v.get('hour', s.plan.get('hour', 'day')))

    def tall(s, n):
        """how high the top of the head of a mark is"""
        m = s.marks[n]; i = list(s.marks).index(n); return (m['at'][2] if len(m['at']) > 2 else 0) + {'sits': -.44, 'lies': -1.1}.get(m.get('posture'), 0) + float(m.get('tall', 1.80 if m.get('who', 'man' if i % 2 else 'woman') == 'man' else 1.70))

    def put(s, c, p):
        """a spot in metres -> points of the painting and how far it is"""
        q = np.array([*(p[:2] - c['at']), (p[2] if len(p) > 2 else 0) - c['high']]); z = q[:2] @ c['f']; k = c['px'] * c['D'] / max(z, .05); return np.array([c['eye'].cx + q[:2] @ c['r'] * k, c['eye'].cy - q[2] * k, z])

    def scene(s, hour, focus, state=None):
        import places_paint as P
        st = state or {}; k = hour, tuple(np.round(focus, 1)), json.dumps(st, sort_keys=True)
        if k not in s.scenes:
            if hour not in s.style['hours']: fault(f'no hour is called "{hour}". There are: {", ".join(s.style["hours"])}')
            H = s.style['hours'][hour]; w = weather(s.plan); H = {**H, 'sunny': False} if w else H; w = {**H.get('weather', {}), **w}; o = s.plan.get('outside'); there = o.get('hour') if isinstance(o, dict) else None
            if there and there not in s.style['hours']: fault(f'"outside": no hour is called "{there}". There are: {", ".join(s.style["hours"])}')
            s.scenes.clear(); s.scenes[k] = P.Scene(s.G, s.style, hour, s.kind != 'room', (*focus, 0), beyond=s.style['hours'].get(there), reach=max(6., min(max(s.box[2] - s.box[0], s.box[3] - s.box[1]) * .75, 11.)), sun=s.sun(H), wet=float(w.get('wet', 0)) * .5, snow=float(w.get('snow', 0)), light={**({'sunny': False} if H.get('sunny') is False else {}), **({'lamps': float(s.plan['lamps'])} if 'lamps' in s.plan else {}), **s.plan.get('colours', {})})
        return s.scenes[k]

    def sun(s, H):
        L = s.plan.get('light', {}); L = {'from': L} if isinstance(L, (str, int, float)) else L; a = L.get('from'); high = L.get('high', H.get('high', 40)); comp = dict(south=-90, southeast=-45, east=0, northeast=45, north=90, northwest=135, west=180, southwest=-135)
        if a is None and s.kind == 'room':
            w = next((t for t in s.plan.get('things', []) if t.get('kind') == 'window'), None)
            if not w: return None
            a = comp[w['where']] + (32 if w.get('at', 0) < {'north': s.box[2], 'south': s.box[2]}.get(w['where'], s.box[3]) / 2 else -32) * (1 if w['where'] in ('south', 'east') else -1); high = min(max(high, 16), 42)
        a = comp.get(a, a) if a is not None else -125; a = np.radians(float(a)); h = np.radians(high); return -np.array([np.cos(a) * np.cos(h), np.sin(a) * np.cos(h), np.sin(h)])

    def seen_depth(s, c, i, mid):
        """how far a long thing is, in the middle of the piece that is in the picture. A thing outside of it lies at the back, where it costs no layer"""
        q = s.G['V'][s.G['T'][np.flatnonzero(s.G['thing'] == i)]]; q = q[::max(1, len(q) // 1500)]; w = np.array([(a, b, 14 - a - b) for a in range(15) for b in range(15 - a)]) / 14 if len(q) < 60 else np.array([(1, 1, 1)]) / 3; p = np.einsum('ka,iad->ikd', w, q)[..., :2].reshape(-1, 2) - c['at']; z = p @ c['f']; z = z[(z > .3) & (np.abs(p @ c['r']) * c['px'] * c['D'] < c['W'] * .5 * np.maximum(z, .3))]
        return float(np.median(z)) if len(z) else 1e3

    # ------------------------------------------------------------ who lies before whom
    def layers(s, c):
        """The layer of each thing: -1 not seen, or a name. A wall between the camera and the room is taken away with everything on it."""
        th = s.G['things']; n = len(th); hide = set(c['view'].get('hide', ())); away = {}; own = {}; gone = set(); at = c['at']
        if s.kind == 'room': W, D = s.size; gone = {w for w, out in (('north', at[1] > D - .02), ('south', at[1] < .02), ('east', at[0] > W - .02), ('west', at[0] < .02)) if out}; gone |= {'up'} if c['high'] > s.plan['size'][2] else set()
        dep = lambda i: sorted((np.array([x, y]) - at) @ c['f'] for x in (s.lo[i, 0], s.hi[i, 0]) for y in (s.lo[i, 1], s.hi[i, 1])); who = {k: (s.spot(k) - at) @ c['f'] for k in s.marks}; inview = {k: d for k, d in who.items() if d > .4 and abs(s.put(c, s.spot(k))[0] - c['W'] / 2) < c['W'] * .6}; last = max(inview.values(), default=c['D']); rows = {t['name']: t for t in s.plan.get('things', [])}; out = ['back'] * n; front = []; seat = {}
        for k, m in s.marks.items():                                 # the seat of somebody lies behind them when they look to the camera, else before them
            if m.get('posture') in ('sits', 'lies'):
                p = s.spot(k); q = [i for i, t in enumerate(th) if t['kind'] in SEATS and (s.lo[i, :2] - .25 < p).all() and (p < s.hi[i, :2] + .25).all()]
                if q: i = min(q, key=lambda i: np.linalg.norm((s.lo[i] + s.hi[i])[:2] / 2 - p)); seat[i] = who[k] + (.13 if abs(looks(s.facing(m), c)) <= 105 else -.13)
        for i, t in enumerate(th):
            d = dep(i); mid = seat.get(i, (d[0] + d[-1]) / 2); row = rows.get(t['name'], {})
            if i not in seat and max(s.hi[i, 0] - s.lo[i, 0], s.hi[i, 1] - s.lo[i, 1]) > 3: mid = s.seen_depth(c, i, mid)      # a long wall counts where the camera sees it, not in its middle
            if t['kind'] in ('person', 'passer'): out[i] = 'people' if t['kind'] == 'person' else None; continue
            if t['name'] in hide or t.get('wall') in gone or (isinstance(row.get('where'), str) and row['where'] in gone) or d[-1] < .1: out[i] = None; continue
            if t.get('layer') == 'ground' or t.get('floor'): out[i] = 'ground'; continue
            if t.get('layer') == 'far' or t.get('outside') and s.kind == 'room': out[i] = 'far'; continue
            if t['kind'] == 'shell' or t.get('wall'): continue
            if s.kind != 'room' and mid > max(4.2 * c['D'], 24) and d[0] > 1.6 * c['D']: out[i] = 'far'; continue
            if t.get('layer') or mid < last - .12: front.append((mid, i, t.get('layer')))
        front.sort(key=lambda q: -q[0]); groups = []                 # things that stand together, with nobody in between, share a layer
        for mid, i, name in front:
            g = groups[-1] if groups else None
            if g and not name and not g[2] and g[0] - mid < .55 and not any(mid < d < g[0] for d in inview.values()): g[1].append(i); g[0] = mid
            else: groups.append([mid, [i], name])
        for g in groups:
            size = lambda i: float(np.prod((s.hi[i] - s.lo[i])[[0, 2]]) + (s.hi[i] - s.lo[i])[1]); nm = (g[2] or th[max(g[1], key=size)]['name']).replace(' ', '_'); d = float(np.mean([seat.get(i, (lambda q: (q[0] + q[-1]) / 2)(dep(i))) for i in g[1]])); own[nm] = d; [out.__setitem__(i, nm) for i in g[1]]
        return out, own, who

    # ------------------------------------------------------------ paint
    def paint(s, view, size=(3840, 2160), ss=2, people=False, say=True, hour=None, focus=None, life=False):
        """{layer: picture}, and what the film machine must know. life: also what moves, in s.life: the layers without it, and its phases (or a function that saves them)."""
        import cv2, places_paint as P
        t0 = time.time(); c = s.camera(view, *size); hour = hour or c['hour']; c['hour'] = hour; e = c['eye']; k = c['one'] / 3840; keep_ = life.layer if hasattr(life, 'layer') else lambda n, im: im; to = c['at'] + c['f'] * c['D']; sc = s.scene(hour, to if focus is None else np.array(focus, float)); sc.unit = c['one'] / 1920 if c['goes'] else None; lay, own, who = s.layers(c); use = lambda *n: np.array([x in n for x in lay])[s.G['thing']]; H = sc.hour; out = {}; order = []
        out['sky'] = P.sky(e, {**H, **(sc.beyond or {})}, s.plan.get('sky', s.name)); order.append(('sky', 9.)); t1 = time.time()
        if s.kind != 'room' and (sc.L.wet > 0 or any(t['kind'] in ('water', 'pond', 'fountain') and lay[i] for i, t in enumerate(s.G['things']))): sc.reflect(e, use('back', 'far', *own, *(['people'] if people else [])), out['sky'])
        else: sc.L.mirror = None
        out['sky'] = keep_('sky', out['sky'])
        if use('far').any(): out['far'] = keep_('far', sc.paint(e, use('far'), ss, calm=s.heads(c, .42))); order.append(('far', 4.5 if s.kind == 'room' else 5.))
        g = np.array([x == 'ground' for x in lay]); calm = s.heads(c, .42); im = sc.paint(e, use('back', 'ground'), ss, calm=calm); q = P.eye(e.at, e.r, e.u, e.f, e.k, e.cx, e.cy, e.W, e.H); far_, tid = sc.who(q, use('back', 'ground')); floor = (tid >= 0) & g[s.G['thing'][tid.clip(0)]]; r = max(3, round(7 * k)) | 1; keep = cv2.erode(floor.astype('u1'), np.ones((r, r), 'u1'))
        near = far_ < c['D'] * 1.55; soft = cv2.GaussianBlur((keep * near).astype('f4'), (0, 0), 1.2 * k + .3); gr = im.copy(); gr[:, :, 3] = (gr[:, :, 3] * soft).astype('u1'); gr[cv2.dilate(gr[:, :, 3], np.ones((9, 9), 'u1')) == 0] = 0;      # nothing is stored where nothing is seen
        mid = np.median(far_[(tid >= 0) & ~floor]) / c['D'] if ((tid >= 0) & ~floor).any() else 1.4; out['back'] = keep_('back', im); order.append(('back', round(float(np.clip(mid, 1.08, 2.6)), 2))); out['ground'] = keep_('ground', gr); order.append(('ground', 1.)); c['beyond'] = {}; del im, gr, keep, near, soft, far_, floor
        if people: out.update(s.grey(c, sc, ss))
        for nm, d in sorted(own.items(), key=lambda q: -q[1]):
            a_ = round(float(np.clip(d / c['D'], .2, .99)), 3); more = round(.7 * (1 / max(a_, .3) - 1) * abs(c['goes']) * c['px'])      # what is near slides faster: it needs a longer picture, where the way ends
            a = sc.paint(P.window(e, -more if c['goes'] < 0 else 0, 0, c['W'] + more, c['H']) if more else e, use(nm), ss)
            if (a[:, :, 3] > 40).mean() > .0004:
                order.append((nm, a_)); out[nm] = keep_(nm, a)
                if more: c['beyond'][nm] = [-more if c['goes'] < 0 else 0, c['W'] + more]
            del a
        facts = s.facts(c, order, who, sc, lay); facts.update({'beyond': c['beyond']} if c['beyond'] else {}); s.last = c, lay, out, facts; s.life = {}, []
        if life and not s.plan.get('still'):
            def ground(b):                                           # the ground lies over the back: it needs the same places without trees and grass
                g_ = np.array([x == 'ground' for x in lay]); alive = np.zeros(len(s.G['T']), bool); [alive.__setitem__(slice(*a['t']), True) for a in s.G['alive']]; f_, t_ = sc.who(q, use('back', 'ground') & ~alive); keep = cv2.erode(((t_ >= 0) & g_[s.G['thing'][t_.clip(0)]]).astype('u1'), np.ones((r, r), 'u1')); soft = cv2.GaussianBlur((keep * (f_ < c['D'] * 1.55)).astype('f4'), (0, 0), 1.2 * k + .3); b[:, :, 3] = (b[:, :, 3] * soft).astype('u1'); b[cv2.dilate(b[:, :, 3], np.ones((9, 9), 'u1')) == 0] = 0; return b
            bare, rows = life_.paint(s, c, sc, lay, out, order, ss, ground, life if callable(life) else None)
            s.life = bare, rows; facts['effects'] = facts.get('effects', []) + life_.stirs(s, c, sc, lay, out, order)
        for t in [*s.quiet(c, out, facts, tid), *s.covered(c, out, facts)] if say else (): print('  LOOK ' + t, flush=True)
        if say: print(f'{s.name} {view if isinstance(view, str) else ""} {hour}: {s.solid} things, {len(s.G["T"])} triangles, layers {", ".join(n for n, _ in order)}; {time.time() - t0:.1f} s', flush=True)
        return out, facts

    def grey(s, c, sc, ss=2): return {'people ' + n: sc.paint(c['eye'], s.G['thing'] == s.index[n], ss) for n in s.marks}

    def heads(s, c, r=.42):
        """where the heads of the marks lie in the painting: middle and half size, r metres"""
        out = []
        for n, m in s.marks.items():
            q = s.put(c, (*s.spot(n), {'sits': 1.2, 'lies': .3}.get(m.get('posture'), 1.55) + (m['at'][2] if len(m['at']) > 2 else 0)))
            if q[2] > .5: k = c['px'] * c['D'] / q[2]; out.append((q[0], q[1], r * k, r * k))
        return out

    def quiet(s, c, out, facts, tid):
        """Behind a head it must be quiet: contrast and lines round each mark, without the people."""
        import cv2
        W, H = c['W'], c['H']; im = cv2.cvtColor(flat({k: v for k, v in out.items() if not k.startswith('people')}, {**facts, 'marks': {}}), cv2.COLOR_RGB2GRAY); far = cv2.resize(im, (960, 960 * H // W), interpolation=cv2.INTER_AREA).astype('f4'); f = 960 / W; say = []; s.noise = {}
        for (n, m), (x, y, r, _) in zip([q for q in s.marks.items() if (s.spot(q[0]) - c['at']) @ c['f'] > .5], s.heads(c, .30)):
            if n not in facts['marks'] or not (0 < x < W and 0 < y < H): continue
            a, b, d, e = [int(v * f) for v in (x - r, x + r, y - r, y + r)]; a, d = max(a, 0), max(d, 0); q = far[d:e, a:b]
            if q.size < 60: continue
            k = 24. / max(q.shape); q = cv2.resize(q, (max(4, round(q.shape[1] * k)), max(4, round(q.shape[0] * k))), interpolation=cv2.INTER_AREA); con = float(np.percentile(q, 92) - np.percentile(q, 8)); gx, gy = np.abs(np.diff(q, axis=1)), np.abs(np.diff(q, axis=0)); lines = float((gx > 14).mean() + (gy > 14).mean()); s.noise[n] = round(con), round(lines, 2)
            if lines > .47 or con > 100 and lines > .4:
                t = tid[max(0, int(y - r)):int(y + r), max(0, int(x - r)):int(x + r)]; t = t[t >= 0]; names = [s.G['things'][i]['name'] for i, _ in sorted(zip(*np.unique(s.G['thing'][t], return_counts=True)), key=lambda q: -q[1])[:3]] if t.size else []; say.append(f'{n}: it is not quiet behind the head (contrast {con:.0f}, better below 100; lines {lines:.2f}, better below .4). There: {", ".join(names) or "far things"}. Move the camera, the mark or the thing')
        return say

    def covered(s, c, out, facts):
        """How much of a person disappears behind the things in front: somebody behind a counter is right, a lamp post before a face is not."""
        say = []
        for n, m in facts['marks'].items():
            for o, w in facts['marks'].items():
                g = c['px'] / w['away']
                if o != n and .15 < w['away'] < m['away'] - .1 and abs(m['head'][0] - w['stands'][0]) < .27 * g and 0 < m['head'][0] < c['W'] and s.tall(o) > c['high']: say.append(f'{n}: {o} stands before the face. Move the camera to the side')
            x, y0 = m['head']; y1 = m['stands'][1]; k = c['px'] * c['D'] / (m['away'] * c['D']); front = [q for q, a in facts['layers'] if a < 1 and a < m['away'] - .01 and q in out]; z = out['sky'].shape[1] / c['W']; far0 = lambda q: c['beyond'].get(q, [0])[0]
            for part, (a, b, d, e) in dict(head=(x - .13 * k, x + .13 * k, y0 - .17 * k, y0 + .17 * k), body=(x - .2 * k, x + .2 * k, y0 + .2 * k, y1)).items():
                a, b, d, e = max(0, int(a)), min(c['W'], int(b)), max(0, int(d)), min(c['H'], int(e))
                if b - a < 4 or e - d < 4: continue
                for q in front:
                    v = float((out[q][int(d * z):int(e * z) + 1, int((a - far0(q)) * z):int((b - far0(q)) * z) + 1, 3] > 128).mean())
                    if v > (.12 if part == 'head' else .8): say.append(f'{n}: {q} covers {v:.0%} of the {part}. Move the camera or the mark, or write "hide": ["{q.replace("_", " ")}"] into the view')
        return say

    def facts(s, c, order, who, sc, lay):
        """The words of the film machine for this painting."""
        W, H = c['W'], c['H']; names = [n for n, _ in order]; led, singles, tall, tops = {}, {}, {'ground': 0}, {}; k = lambda p: s.put(c, np.array(p, float))
        for i, t in enumerate(s.G['things']):
            for l in t.get('ledges', []):
                if lay[i] not in names: continue
                q = np.array([k(p) for p in l['corners']])
                if (q[:, 2] < .3).any(): continue
                y0, y1 = q[:, 1].min(), q[:, 1].max(); ym = (y0 + y1) / 2; o = np.argsort(q[:, 0]); x0, x1 = (q[o[0], 0] + q[o[1], 0]) / 2, (q[o[2], 0] + q[o[3], 0]) / 2
                if x1 < 0 or x0 > W or y1 < 0 or y0 > H: continue
                led[l['name'].replace(' ', '_')] = [lay[i], [round(max(0, x0)), round(min(W, x1))], [round(y0), round(max(y1, y0 + 6))]]; tall[l['name'].replace(' ', '_')] = round(float(np.mean([p[2] for p in l['corners']])), 3)
                tops[l['name'].replace(' ', '_')] = [[round(float(v), 3) for v in p[:2]] for p in l['corners']]      # its corners on the floor plan
        led['ground'] = ['ground', [0, W], [round(c['eye'].cy + c['high'] * c['px'] * .93), round(min(H - 8, c['eye'].cy + c['high'] * c['px'] * 1.1))]]
        for i, t in enumerate(s.G['things']):
            if t['kind'] in ('lamp', 'floorlamp', 'lamppost', 'picture', 'clock', 'tree', 'plant', 'sign', 'coatstand') and lay[i] in names:
                q = np.array([k((x, y, z)) for x in (s.lo[i, 0], s.hi[i, 0]) for y in (s.lo[i, 1], s.hi[i, 1]) for z in (s.lo[i, 2], s.hi[i, 2])])
                if (q[:, 2] > .4).all() and q[:, 0].max() > 0 and q[:, 0].min() < W: singles[t['name'].replace(' ', '_')] = [lay[i], *[round(float(x)) for x in (q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max())]]
        sun = -sc.sun if sc.sun is not None else np.array([-.5, -.5, .7]); up, right = sun[2], sun[:2] @ c['r']; hr = sc.hour; angle = float(np.clip(np.degrees(np.arctan2(up, -right)), 0, 180)); marks = {}
        lift = lambda h, a: '%02x%02x%02x' % tuple(int(255 * (x + (1 - x) * a)) for x in rgb(h))
        for n, d in who.items():
            if d < .3: continue
            p = s.marks[n]; f = k((*p['at'][:2], p['at'][2] if len(p['at']) > 2 else 0)); face = p.get('faces'); hd = k((*p['at'][:2], {'sits': 1.18, 'lies': .5}.get(p.get('posture'), 1.52))); row = dict(stands=[round(float(f[0])), round(float(f[1]))], head=[round(float(hd[0])), round(float(hd[1]))], away=round(float(d / c['D']), 3))
            nearer = [n_ for n_, a in order if a < 1 and a * c['D'] > d + .05]
            if nearer: row['in_front_of'] = nearer[-1]
            if face is not None: row['seen'] = dict(looks=looks(s.facing(p), c), high=c['high'], away=round(float(d), 2))
            marks[n] = row
        fx = []                                                      # what falls: the film machine draws it anew on every second frame
        for w, n_ in (('rain', 'wet'), ('snow', 'snow')):
            if c['hour'] == w or float(getattr(sc.L, n_)) > .3 and s.plan.get('falls', True):
                if s.kind != 'room': fx = [dict(effect=w, layer='back', area=[0, 0, W, H], size=.6, amount=130), dict(effect=w, layer=names[-1], area=[0, 0, W, H])]
                elif 'far' in names:                                 # in every window, and as large as one sees it through a pane, not over the whole wall behind them
                    for i, t in enumerate(s.G['things']):
                        if t['kind'] != 'window' and not (t['kind'] == 'door' and t.get('glass')): continue
                        q = [k(v) for v in s.G['V'][np.unique(s.G['T'][s.G['thing'] == i])]]; q = [v for v in q if v[2] > .3]
                        if not q: continue
                        x0, y0, x1, y1 = max(0, min(v[0] for v in q)), max(0, min(v[1] for v in q)), min(W, max(v[0] for v in q)), min(H, max(v[1] for v in q))
                        if x1 - x0 > .01 * W and y1 - y0 > .01 * W: fx.append(dict(effect=w, layer='far', area=[round(float(v)) for v in (x0, y0, x1, y1)], size=round(float(np.clip(300 / (.23 * c['px']) * W / 3840, .5, 3)), 2) if w == 'rain' else .6, amount=240, **({'alpha': 1., 'colour': 'd6e5f8'} if w == 'rain' else {})))
        return dict(size=[W, H], head=round(.23 * c['px'], 1), eye=round(c['eye'].cy), layers=[[n, a] for n, a in order], ledges=led, high=tall, tops=tops, singles=singles, **({'effects': fx} if fx else {}), light=dict(warm=lift(hr['light'], .45), cold=lift(hr['shade'], .25), angle=round(angle), strength=.55), marks=marks, made=dict(by='places.py', place=s.name, hour=c['hour'], camera=dict(at=[round(float(x), 3) for x in (*c['at'], c['high'])], to=[round(float(x), 3) for x in (*(c['at'] + c['f'] * c['D']), c['high'])], distance=round(c['D'], 3), points_for_a_metre=round(c['px'], 1), **({'goes': c['goes']} if c['goes'] else {}))))

    def facing(s, p):
        f = p.get('faces', 'south'); f = {'south': 0, 'east': 90, 'north': 180, 'west': 270}.get(f, f)
        if isinstance(f, (str, list, tuple)): d = s.spot(f) - np.array(p['at'][:2], float); return float(np.degrees(np.arctan2(d[0], -d[1])))      # a name, or a point of the plan
        return float(f)


SEATS = ('chair', 'sofa', 'armchair', 'bench', 'bed', 'stool', 'trainseat')
def looks(turn_, c):
    """to which side somebody looks on the screen: 0 the viewer, 90 the right edge"""
    a = np.radians(turn_); d = np.array([np.sin(a), -np.cos(a)]); return round(float(np.degrees(np.arctan2(d @ c['r'], -(d @ c['f'])))))


# ---------------------------------------------------------------- grey people on their marks, only for looking
def people_in(m, marks):
    """The bodies of scripts/stage if they are there, else a simple doll."""
    G = bodies(marks)
    for i, (n, p) in enumerate(marks.items()):
        at = p['at']; f = p.get('faces', 0); f = {'south': 0, 'east': 90, 'north': 180, 'west': 270}.get(f, f)
        if isinstance(f, str): q = marks.get(f, {}).get('at', at); f = float(np.degrees(np.arctan2(q[0] - at[0], -(q[1] - at[1]))))
        m.begin(n, 'person'); col = ('b9bcc2', 'c4b8ae', 'b4c0b4', 'c2b4bf')[i % 4]; h = p.get('tall', 1.72 if i % 2 else 1.66); skin = m.mat('person', kind='plain', col='cfc6bd', vary=0., warm=0.); body = m.mat('person', kind='plain', col=col, vary=0., warm=0.); legs = m.mat('person', kind='plain', col='8d9098', vary=0., warm=0.)
        if G: [m.add(c, V, F, flag=1 | 2, part=-1 - i) for c, (V, F) in zip((skin, body, legs), G[n])]; continue
        with m.here(at[0], at[1], at[2] if len(at) > 2 else 0, f): doll(m, h, skin, body, legs, p.get('posture', 'stands'))


def bodies(marks):
    """{name: three meshes, in the room}: skin, shirt, trousers"""
    home = next((p for p in (HERE.parent / 'stage', HERE, HERE.parent / 'cel-animation' / 'scripts' / 'stage') if (p / 'stage.py').exists() and (p / 'body.npz').exists()), None)
    if not home: return None
    try:
        sys.path.insert(0, str(home)); import stage as S, body as B
        row = []
        for i, (n, p) in enumerate(marks.items()):
            f = p.get('faces', 0); f = {'south': 0, 'east': 90, 'north': 180, 'west': 270}.get(f, f)
            if isinstance(f, str): q = marks.get(f, {}).get('at', p['at']); f = float(np.degrees(np.arctan2(q[0] - p['at'][0], -(q[1] - p['at'][1]))))
            row.append(dict(who=p.get('who', 'man' if i % 2 else 'woman'), name=n, at=tuple(p['at'][:2]), face=f, pose={'sits': 'sit', 'lies': 'lie on the back'}.get(p.get('posture'), 'stand')))
        sc = S.Scene(dict(people=row), {}); sc.build(); V, N, F, O, _ = sc.geometry(levels=0); out = {}
        for i, (n, p) in enumerate(marks.items()): z = np.array([0, 0, p['at'][2] if len(p['at']) > 2 else 0.]); own = O - S.FOLK - 32 * i; out[n] = [(lambda u: (V[u[0]] + z, u[1].reshape(-1, 3)))(np.unique(F[(own >= 0) & (own < 32) & (S.CLOTH[own.clip(0, len(S.CLOTH) - 1)] == k)], return_inverse=True)) for k in (0, 1, 2)]
        return out
    except Exception as e: print('grey people are dolls:', type(e).__name__, e, file=sys.stderr); return None


def doll(m, h, skin, body, legs, posture):
    k = h / 1.7; sit = posture == 'sits'; hip = .50 if sit else .90 * k; top = hip + .52 * k; a = m.new(); b = m.new(); c = m.new()
    m.lathe(body, [(.13, 0), (.155, .06), (.135, .22), (.165, .40), (.15, .48), (.06, .545)], 0, 0, hip, 16, squash=.62, part=a); m.lathe(skin, [(.05, 0), (.048, .10)], 0, .005, top, 10, part=c); m.ball(skin, 0, -.015, top + .20 * k, (.077 * k, .095 * k, .118 * k), n=16, part=c); m.ball(m.mat('person', kind='plain', col='77706c', vary=0., warm=0.), 0, .015, top + .235 * k, (.085 * k, .098 * k, .098 * k), n=14)
    for x in (-1, 1):
        if sit: m.tube(legs, [(x * .09, 0, hip + .03), (x * .10, -.42, hip + .02), (x * .10, -.45, hip - .06)], [.085, .065, .055], 10); m.tube(legs, [(x * .10, -.44, hip), (x * .10, -.42, .07)], [.058, .04], 10)
        else: m.tube(legs, [(x * .085, 0, hip + .04), (x * .09, -.01, .48 * k), (x * .095, .01, .07)], [.088, .058, .042], 10)
        f = -.42 if sit else 0; m.ball(legs, x * .10, f - .05, .035, (.045, .125, .04), n=10); m.tube(body, [(x * .165, 0, top - .07), (x * .21, .03, top - .33 * k), (x * .2, -.05 if not sit else -.2, top - .56 * k if not sit else top - .40)], [.05, .04, .03], 9); m.ball(skin, x * .2, (-.06 if not sit else -.23), (top - .62 * k if not sit else top - .42), (.03, .04, .055), n=9)


# ---------------------------------------------------------------- files
def flat(layers, facts):
    """all layers and the grey people, one over the other, as the film machine lays them"""
    import places_paint as P
    im = layers['sky'][:, :, :3]; order = [n for n, _ in facts['layers']]; last = max(i for i, (_, a) in enumerate(facts['layers']) if a >= 1); after = {}
    for n, q in sorted(facts['marks'].items(), key=lambda t: -t[1]['away']): after.setdefault(q.get('in_front_of') or order[last], []).append('people ' + n)
    for n in order:
        if n != 'sky':
            q = layers[n]; w = im.shape[1]; a = facts.get('beyond', {}).get(n)
            if a: x = round(-a[0] * w / facts['size'][0]); q = q[:, x:x + w]
            im = P.over(im, q)
        for q in after.get(n, []): im = P.over(im, layers[q]) if q in layers else im
    return im


def save(file, im, small=None):
    import cv2
    if small: im = cv2.resize(im, small, interpolation=cv2.INTER_AREA)
    c = im[:, :, [2, 1, 0]] if im.shape[2] == 3 else im[:, :, [2, 1, 0, 3]]; Path(file).parent.mkdir(parents=True, exist_ok=True); beside = Path(file).with_name(f'.{os.getpid()}.{Path(file).name}'); cv2.imwrite(str(beside), c, {'.jpg': [cv2.IMWRITE_JPEG_QUALITY, 92], '.webp': [cv2.IMWRITE_WEBP_QUALITY, 92]}.get(Path(file).suffix, [cv2.IMWRITE_PNG_COMPRESSION, 4])); os.replace(beside, file)      # never half a picture for whoever prints at this moment


# ---------------------------------------------------------------- cameras that nobody has written yet
def guesses(p):
    """Eight cameras round the people of a place: wide, two together, over each shoulder, each alone, the other side, a corner."""
    x0, y0, x1, y1 = p.box; room_ = p.kind == 'room'; own = p.plan.get('views', {}); out = {k: dict(v) for k, v in own.items()}; M = {k: np.array(v['at'][:2], float) for k, v in p.marks.items()}; r2 = lambda a: [round(float(q), 2) for q in a]
    if not M: M = {'middle': np.array([(x0 + x1) / 2, (y0 + y1) / 2])}
    names = sorted(M, key=lambda k: M[k][0]); a, b = names[0], names[-1]; A, B = M[a], M[b]; mid = (A + B) / 2; ax = B - A if a != b else np.array([1., 0]); gap = float(np.linalg.norm(ax)) if a != b else 1.2; ax = ax / (np.linalg.norm(ax) or 1); side = np.array([ax[1], -ax[0]]); side = side if side[1] < 0 else -side; keep = lambda q: np.clip(q, (x0 - 3, y0 - 3), (x1 + 3, y1 + 3)) if room_ else q
    way = lambda q, d: keep(q + d); extra = {'wide': dict({'from': r2(way(mid, side * max(5.2, gap * 1.6 + 2.4))), 'to': r2(mid), 'wide': round(max(5.6, gap * 1.7 + 2.6), 1), 'high': 1.45}), 'two': {'from': r2(way(mid, side * max(3.8, gap + 2.4))), 'to': r2(mid), 'wide': round(max(3.6, gap * 1.35 + 1.4), 1)}}
    if a != b:
        for u, v in ((a, b), (b, a)): d = M[u] - M[v]; d = d / (np.linalg.norm(d) or 1); extra[f'over {v}'] = {'from': r2(M[v] - d * 1.25 + side * .85), 'to': r2(M[u] - side * .1), 'wide': 3.0 if gap < 2.4 else 3.6}
        for u, v in ((a, b), (b, a)): d = M[v] - M[u]; d = d / (np.linalg.norm(d) or 1); extra[f'{u} alone'] = {'from': r2(M[u] + (d * .75 + side * .66) * 2.2), 'to': u, 'wide': 2.2}
    else:
        for n_, t in (('left', 40), ('right', -40), ('near', 0)): q = np.radians(t); d = np.array([side[0] * np.cos(q) - side[1] * np.sin(q), side[0] * np.sin(q) + side[1] * np.cos(q)]); extra[n_] = {'from': r2(way(mid, d * 3.2)), 'to': r2(mid), 'wide': 3.}
    extra['other side'] = {'from': r2(way(mid, -side * max(4., gap + 2.4))), 'to': r2(mid), 'wide': round(max(4.2, gap * 1.5 + 1.8), 1)}; c = np.array([x0 + .4, y0 + .4]) if room_ else mid + side * 6 - ax * 5; extra['corner'] = {'from': r2(c), 'to': r2(mid), 'wide': round(max(5.5, float(np.linalg.norm(mid - c)) * 1.05), 1), 'high': 1.9}
    for k, v in extra.items():
        if len(out) >= 8: break
        out.setdefault(k, v)
    return dict(list(out.items())[:8])


def label(im, text, x, y, size=17, col=(255, 255, 255), back=(40, 36, 44)):
    import skia
    q = np.dstack([im, np.full(im.shape[:2], 255, 'u1')]).copy(); c = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(q.shape[1], q.shape[0], skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), q).getCanvas(); f = skia.Font(skia.Typeface(''), size); w = f.measureText(text)
    if back: c.drawRect(skia.Rect.MakeXYWH(x, y, w + 10, size * 1.35), skia.Paint(Color=skia.Color(*back, 215)))
    c.drawString(text, x + 5, y + size * 1.02, f, skia.Paint(AntiAlias=True, Color=skia.Color(*col))); im[:] = q[:, :, :3]


def sheet_views(p, file, hour=None):
    """eight cameras, small and grey"""
    import cv2
    row = []; W, H = 800, 450; pts = [p.spot(k) for k in p.marks] or [np.array([(p.box[0] + p.box[2]) / 2, (p.box[1] + p.box[3]) / 2])]; focus = np.mean(pts, 0)
    for k, v in guesses(p).items():
        im, f = p.paint(v, (W, H), 1, people=True, say=False, hour=hour, focus=focus); q = flat(im, f); g = cv2.cvtColor(q, cv2.COLOR_RGB2GRAY)[:, :, None].astype('f4'); q = np.ascontiguousarray((g * .72 + q * .28).astype('u1')); own = k in p.plan.get('views', {}); label(q, k + ('' if own else '  (a guess)'), 8, 8); row.append(q); c, lay, out, facts = p.last; tid = p.scenes[next(iter(p.scenes))].who(c['eye'], np.array([x in ('back', 'ground') for x in lay])[p.G['thing']])[1]
        print(json.dumps(k) + ': ' + json.dumps(v)); [print('    LOOK ' + t) for t in [*p.quiet(c, out, facts, tid), *p.covered(c, out, facts)]]
    while len(row) % 2: row.append(np.zeros_like(row[0]))
    save(file, np.vstack([np.hstack(row[i:i + 2]) for i in range(0, len(row), 2)])); print(file)


def sheet_plan(p, file):
    """the floor from above: things, marks with the way they look, cameras with what they see"""
    import cv2, places_paint as P
    x0, y0, x1, y1 = p.box; pad = 1.; cams = {k: p.camera(k) for k in p.plan.get('views', {})}; pts = np.array([[x0, y0], [x1, y1]] if p.kind == 'room' else [[x0, y0], [x1, y1]], float)
    if p.kind != 'room': q = np.array([*[p.spot(k) for k in p.marks], *[c['at'] for c in cams.values()]] or [[0, 0]]); m = q.mean(0); r = max(9., np.abs(q - m).max() + 4); pts = np.array([np.maximum(pts[0], m - r), np.minimum(pts[1], m + r)])
    pts = np.vstack([pts, *[c['at'][None] for c in cams.values()]]); lo, hi = pts.min(0) - pad, pts.max(0) + pad; k = min(1500 / (hi - lo)[0], 1100 / (hi - lo)[1]); W, H = [int(v) for v in (hi - lo) * k]; e = P.eye((lo[0], hi[1], 30), (1, 0, 0), (0, 1, 0), (0, 0, -1), k, 0, 0, W, H, 1)
    f = np.mean([p.spot(n) for n in p.marks] or [(lo + hi) / 2], 0); sc = p.scene('grey', f); z = p.G['V'][p.G['T']][:, :, 2]; kinds = np.array([t['kind'] in ('tree', 'person', 'wires', 'lamp') for t in p.G['things']])[p.G['thing']]; im = P.over(np.full((H, W, 3), 236, 'u1'), sc.paint(e, (z.min(1) < 2.0) & (z.max(1) < (2.35 if p.kind == 'room' else 40)) & ~kinds, 2)); im = np.ascontiguousarray((im * .62 + 90).astype('u1')); at = lambda q: (int((q[0] - lo[0]) * k), int((hi[1] - q[1]) * k))
    for v in range(int(np.ceil(lo[0])), int(hi[0]) + 1): cv2.line(im, at((v, lo[1])), at((v, hi[1])), (170, 168, 176), 1); label(im, str(v), at((v, 0))[0] - 6, H - 20, 12, (60, 56, 70), None)
    for v in range(int(np.ceil(lo[1])), int(hi[1]) + 1): cv2.line(im, at((lo[0], v)), at((hi[0], v)), (170, 168, 176), 1); label(im, str(v), 0, at((0, v))[1] - 8, 12, (60, 56, 70), None)
    for i, t in enumerate(p.G['things']):
        q = (p.lo[i] + p.hi[i]) / 2
        if t['kind'] in ('shell', 'floor', 'person', 'wires') or t.get('outside') and p.kind == 'room' or not (lo < q[:2]).all() or not (q[:2] < hi).all(): continue
        x, y = at(q); label(im, t['name'], x - 4 * len(t['name']), y - 8, 12, (30, 26, 36), (250, 248, 240))
    for n, c in cams.items():
        far = min(c['D'] * 1.1, 14); a = at(c['at']); w = c['wide'] / c['D'] / 2; L, R = [at(c['at'] + (c['f'] + c['r'] * s_ * w) * far) for s_ in (-1, 1)]; o = im.copy(); cv2.fillPoly(o, [np.array([a, L, R])], (90, 140, 220)); im = cv2.addWeighted(o, .09, im, .91, 0); im = np.ascontiguousarray(im); cv2.line(im, a, L, (50, 90, 190), 1, cv2.LINE_AA); cv2.line(im, a, R, (50, 90, 190), 1, cv2.LINE_AA); cv2.circle(im, a, 7, (40, 80, 190), -1, cv2.LINE_AA); label(im, n, a[0] + 9, a[1] - 10, 15, (255, 255, 255), (40, 80, 190))
    for n, m_ in p.marks.items():
        a = at(m_['at']); t = np.radians(p.facing(m_)); d = (np.sin(t), -np.cos(t)); cv2.circle(im, a, int(.24 * k), (205, 70, 50), -1, cv2.LINE_AA); cv2.arrowedLine(im, a, at((m_['at'][0] + d[0] * .6, m_['at'][1] + d[1] * .6)), (140, 30, 20), 3, cv2.LINE_AA, 0, .35); label(im, n, a[0] + 12, a[1] + 8, 15, (255, 255, 255), (190, 55, 40))
    save(file, im); print(file)


# ---------------------------------------------------------------- the command
def words(file=None):
    import places_town as O
    s = style(file); say = lambda f: ' '.join((f.__doc__ or '').split()); print('THINGS OF A ROOM. On a wall: {"door": "north", "at": 2.0}. On the floor: {"table": [x, y], "turn": 30} or at a wall: {"shelf": "west", "at": 1.5}')
    for k in sorted(T.ON_WALL): print(f'  {k:12} on a wall. {say(getattr(T, k))}')
    for k in sorted(set(T.ROOM) - set(T.ON_WALL)): print(f'  {k:12} {say(getattr(T, k))}')
    print('THINGS OUTSIDE: {"tree": [x, y], "like": "tall"}'); [print(f'  {k:12} {say(getattr(O, k))}') for k in sorted(O.OUT)]
    print('ON A TABLE, SHELF OR COUNTER ("with": [...]):', ', '.join(sorted({*T.SMALL, *T.MANY}))); print('MATERIALS (or any colour as "8a5a44"):', ', '.join(sorted(s['paint']))); print('HOURS:', ', '.join(s['hours'])); print('LINE ("style": {"drawing": {"line": ...}}): ink, thin, bold, none')


def shelf(): return {f.stem: json.loads(f.read_text()) for f in sorted((HERE / 'shelf').glob('*.json'))}


def find(name, film):
    f = Path(film) / 'places' / f'{name}.plan.json'
    if not f.exists(): raise SystemExit(f'There is no {f}. Begin with: places.py new {name} LIKE {film}. LIKE is one of: {", ".join(shelf())}')
    try: plan = json.loads(f.read_text())
    except json.JSONDecodeError as e: raise SystemExit(f'PLAN: {f.name}, line {e.lineno}: {e.msg}')
    plan['name'] = plan.get('name') or name; look = f.with_name('style.json'); return plan, look if look.exists() else None


def main(a):
    if not a or a[0] in ('-h', '--help', 'help'): print(__doc__); return
    what, a = a[0], a[1:]; small = 'small' in a[2:]; a = [q for i, q in enumerate(a) if i < 2 or q != 'small']; need = dict(new=3, plan=2, views=2, paint=3)
    if what == 'words': return words()
    if what == 'shelf': return [print(f'{k:10} {p.get("about", "")}  Views: {", ".join(p.get("views", {}))}') for k, p in shelf().items()]
    if what not in need or len(a) < need[what]: raise SystemExit(f'places.py {what}: that is not a whole command.\n{__doc__}')
    if what == 'new':
        name, like, film = a[:3]; f = Path(film) / 'places' / f'{name}.plan.json'; src = HERE / 'shelf' / f'{like}.json'
        if not src.exists(): raise SystemExit(f'"{like}" is not on the shelf. There are: {", ".join(shelf())}')
        if f.exists(): raise SystemExit(f'{f} is there already. Delete it yourself if it may go')
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(src.read_text().replace(f'"name": "{like}"', f'"name": "{name}"')); print(f); return
    film = Path(a[2 if what == 'paint' else 1]); plan, look = find(a[0], film); rest = a[3 if what == 'paint' else 2:]; hour = rest[0] if rest else None; looks_ = film / 'places' / 'looks'
    if (said := re.search(r'\b(rain|snow)', str(plan.get('about', '')).lower())) and not weather(plan) and (hour or plan.get('hour')) not in ('rain', 'snow'): print(f'  LOOK "about" speaks of {said[1]}, but none falls: "weather": "{said[1]}" goes with every hour')
    p = Place(plan, look, shadows=what == 'views'); name = a[0]
    if what == 'plan': return sheet_plan(p, looks_ / f'{name}-plan.jpg')
    if what == 'views': return sheet_views(p, looks_ / f'{name}-views.jpg', hour)
    import cv2
    for view in (list(plan.get('views', {})) if a[1] == 'all' else [a[1]]):
        nm = '_'.join([name, view.replace(' ', '_'), *([hour] if hour and hour != plan.get('hour') else [])]); d = film / 'places'; None if small else [q.unlink() for e in ('png', 'webp') for q in d.glob(f'{nm}.*.{e}')]
        size = (1920, 1080) if small else (3840, 2160); out, facts = p.paint(view, size, hour=hour, life=False if small else life_.Saver(d, nm, save)); c = p.camera(view, 1920, 1080); out.update(p.grey(c, next(iter(p.scenes.values()))))
        save(looks_ / f'{nm}.jpg', flat(out, facts))
        if small: print(looks_ / f'{nm}.jpg'); continue
        life_.save(d, nm, p, facts, save)
        (d / f'{nm}.json').write_text(json.dumps(facts, indent=1)); print(f'{d / nm}.json: in the board "place": "{name}", "painting": "{nm}", in the film table "place": "{nm}". Marks: ' + '; '.join(f'{k} stands {m["stands"]}, away {m["away"]}' + (f', in front of {m["in_front_of"]}' if 'in_front_of' in m else '') for k, m in facts['marks'].items()))


if __name__ == '__main__': main(sys.argv[1:])
