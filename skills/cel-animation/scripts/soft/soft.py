"""The soft renderer: people of the stage as whole painted figures, and the pass that closes the seams between drawn parts. When to take it and what it cannot do: references/soft-renderer.md

    python3 scripts/soft/soft.py sheet OUT.jpg                        proof sheet: two people, and three joints before and after
    python3 scripts/soft/soft.py draw CAST.json POSE OUT.png          one person, 1920 x 1080. POSE: a file, {"pose": "sit", ...} or a rest: "stands, one hand on the hip"
          --looks 20  --high 1.35  --away 4.2  --tall 2.1 (metres in the height of the picture)  --light right  --head plain|none  --face smile
    python3 scripts/soft/soft.py seams OUT.jpg                        only the three joints, large
    python3 scripts/soft/soft.py time                                 seconds and memory for one picture on this computer

In your own program:   import soft;  b = soft.posed(look, pose);  s, c = soft.sheet();  with soft.layer(c, 0, 0, 2): soft.figure(c, b, look, head=soft.cast_head(b, look))"""
import json, math, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [p for p in (str(HERE), str(HERE.parent)) if p not in sys.path]; sys.dont_write_bytecode = True
if __name__ == '__main__': import right_python; right_python.go()      # little memory, and the Python that has the packages
import numpy as np, skia as sk
import soft_figure as S
from soft_brush import *                                      # noqa: F401,F403   draw, fill, ink, wash, layer: for your own tables and rooms
from soft_figure import Body, CannotSew, figure, sewn         # noqa: F401
from soft_heads import cast_head, plain_head                  # noqa: F401
from soft_whole import whole                                  # noqa: F401

_sizes = {}


def posed(look, pose=None, looks=20, high=1.35, away=4.2, tall=None, at=None, light=None, name='person', things=(), camera=None):
    """A person of a cast file in a pose, measured by the stage: a Body for figure().
    look: the words of cast/NAME.json (or its path). pose: as in a chart, {"pose": "sit", "on": .45, "left hand": {...}}, or the name of a rest ("sits, leans back"), or a file with one of them.
    looks: to which side of the picture the person looks, minus is left. high: the eye above the floor, away: metres to the person, tall: so many metres fill the height of the picture, at: the point in its middle.
    camera: instead of these the camera of your set as the stage wants it (dict(at=, to=, lens=) for 1600 x 900): then the person stands exactly in your room."""
    import chart
    look = json.loads(Path(look).read_text(encoding='utf-8')) if isinstance(look, (str, Path)) else look; pose = json.loads(Path(pose).read_text(encoding='utf-8')) if isinstance(pose, Path) or str(pose).endswith('.json') else pose
    G, _, B, _ = chart.stage()
    try: pose = chart.rested(pose or {'pose': 'stand'}, name); spec = {**pose, **chart._who(name, look.get('body', {})), 'name': name}; cast = chart._measured({name: look})
    except chart.Wrong as e: raise ValueError(str(e)) from None
    sit = pose.get('pose') == 'sit' or 'on' in pose; tall = tall or (1.75 if sit else 2.1)
    if camera is None:
        spec.setdefault('face', looks); mid = np.array(at if at is not None else (0, 0, .5 * tall - (.26 if sit else .12)), float); camera = dict(at=(mid[0], mid[1] - away, high), to=tuple(mid), view=2 * math.degrees(math.atan(tall * 16 / 9 / 2 / math.hypot(away, high - mid[2]))))
    sc = G.Scene(dict(people=[spec], things=list(things), camera=camera, light=light or dict(sun='left front', height=48)), cast); sc.build()
    if sc.words: raise ValueError('; '.join(map(str, sc.words)))
    far = [x for x in G.beyond(sc)]
    for x in far: print('LOOK, a joint cannot do this:', x, file=sys.stderr)
    cam = sc.look(); big = dict(cam, W=cam['W'] * 2, H=cam['H'] * 2, f=cam['f'] * 2); buf = G.shoot([big], sc.light, sc.geometry(cam=cam))[0]
    data = dict(size=[cam['W'], cam['H']], camera={k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in cam.items()}, **G.numbers(sc, cam, buf, 2)); person = sc.people[name]; key = id(person.b)
    if key not in _sizes: _sizes[key] = S.measured(person.b, G.JOINTS, B.PARTS)
    b = Body(data, name, _sizes[key]); b.data, b.person = data, person; return b


def sheet(w=1920, h=1080, paper='efe6d2'):
    s = sk.Surface.MakeRasterN32Premul(w, h); c = s.getCanvas(); c.clear(0xffffffff); c.drawPaint(wash(paper, .8, 5)) if paper else None; return s, c


def save(s, file): Path(file).parent.mkdir(parents=True, exist_ok=True); s.makeImageSnapshot().save(str(file), sk.kJPEG if str(file).endswith('jpg') else sk.kPNG, 92); print(file)


def person(c, look, pose=None, x=0., y=0., size=2., head='cast', face={}, side='left', **view):
    """A person on a canvas in one call: posed(), head and figure(). x, y, size: where the picture of 960 x 540 lies."""
    look = json.loads(Path(look).read_text(encoding='utf-8')) if isinstance(look, (str, Path)) else look; sewn(look); view.setdefault('light', dict(sun=f'{side} front', height=48)); b = posed(look, pose, **view); light = (.45 if side == 'left' else -.45, .62)
    own = head if callable(head) or head is None else cast_head(b, look, face, side) if head == 'cast' else plain_head(b, look, light)
    with layer(c, x, y, size): return figure(c, b, look, own, light=light)


COSTUMES = HERE.parents[1] / 'assets' / 'costumes'
SHOWN = (('suit.json', {'pose': 'stand', 'right hand': {'to': 'breastbone', 'shape': 'relaxed'}, 'left hand': {'to': 'left hip', 'shape': 'fist'}}, dict(looks=-20)),
         ('coat.json', 'stands, one hand on the hip', dict(looks=25)))


def _write(c, text, x, y, size, col='4a4038'):
    m = sk.FontMgr(); t = next((t for t in (m.matchFamilyStyle(n, sk.FontStyle()) for n in ('Helvetica', 'Arial', 'DejaVu Sans', 'Liberation Sans', 'Noto Sans')) if t), None)
    if t: c.drawString(text, x, y, sk.Font(t, size), sk.Paint(Color=color(col), AntiAlias=True))


def joints(c, x, y, k, lines=True):
    """The three joints: above as parts, below the same drawing inside whole()."""
    import soft_demo
    for i, (name, kind, f) in enumerate(soft_demo.PAIRS):
        with layer(c, x + i * 560 * k, y, k): f(c)
        with layer(c, x + i * 560 * k, y + 640 * k, k):
            with whole(c, kind) as q: f(q)
        if lines: _write(c, name, x + (i * 560 + 40) * k, y - 8 * k, 26 * k); _write(c, 'the same drawing inside whole()', x + (i * 560 + 40) * k, y + 632 * k, 26 * k)


def main(a):
    given = {a[i][2:]: a[i + 1] for i in range(len(a) - 1) if a[i].startswith('--')}; plain = [v for i, v in enumerate(a) if not v.startswith('--') and not (i and a[i - 1].startswith('--'))]; what = plain[0] if plain else 'help'
    if what == 'sheet' and len(plain) == 2:
        s, c = sheet(2700, 1350)
        for i, (file, pose, view) in enumerate(SHOWN): person(c, COSTUMES / file, pose, i * 660 + 380 - 480 * 2.5, 0, 2.5, tall=2.1, **view)
        joints(c, 1440, 170, .74); save(s, plain[1])
    elif what == 'seams' and len(plain) == 2: s, c = sheet(1920, 1440); joints(c, 60, 80, 1.08); save(s, plain[1])
    elif what == 'draw' and len(plain) == 4:
        pose = json.loads(plain[2]) if plain[2].startswith('{') else plain[2]; s, c = sheet(); view = {k: float(given[k]) for k in ('looks', 'high', 'away', 'tall') if k in given}
        f = person(c, plain[1], pose, head={'none': None}.get(given.get('head'), given.get('head', 'cast')), face=given.get('face', {}), side=given.get('light', 'left'), **view); save(s, plain[3]); f.w['not drawn'] and print('not drawn in this look:', ', '.join(f.w['not drawn']))
    elif what == 'time' and len(plain) == 1:
        import resource
        for n in range(3):
            t = time.time(); look = json.loads((COSTUMES / 'suit.json').read_text(encoding='utf-8')); b = posed(look, SHOWN[0][1]); u = time.time(); h = cast_head(b, look); v = time.time(); s, c = sheet()
            with layer(c, 0, 0, 2): figure(c, b, look, h)
            s.makeImageSnapshot(); print(f"{'first' if not n else 'again':6} pose {u - t:.2f} s   head {v - u:.2f} s   figure and paper {time.time() - v:.2f} s   {'with' if S.F.lib() else 'WITHOUT'} the C program")
        print(f'most memory: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e6 if sys.platform == "darwin" else 1e3):.0f} MB')
    else: print(__doc__); return 0 if what == 'help' else 2


if __name__ == '__main__':
    try: sys.exit(main(sys.argv[1:]))
    except (ValueError, OSError) as e: print('CANNOT DRAW THIS:', e, file=sys.stderr); sys.exit(2)
