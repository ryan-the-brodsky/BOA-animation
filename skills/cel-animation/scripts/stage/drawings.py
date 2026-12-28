"""A scene with `moves`: numbers and a line picture for every drawing, one sheet for all of them."""
import json, time
import cv2, numpy as np
import blend, body as B, plain as R
from move import Move, soft

BATCH = 8                                                             # drawings that Blender makes in one go
TRACKS = (('head', 'skull on neck', (40, 60, 210)), ('hips', 'hips middle', (190, 90, 20)), ('left hand', 'left wrist', (30, 140, 40)), ('right hand', 'right wrist', (170, 40, 160)))


def thing_at(G, t, frame, people):
    """A thing that moves by itself (`moves`) or goes with a hand (`with` = (who, 'left hand', from picture, to picture))."""
    t = dict(t); m = t.pop('moves', None); w = t.pop('with', None)
    if m:
        k = sorted(m); a = max([f for f in k if f <= frame], default=k[0]); z = min([f for f in k if f >= frame], default=k[-1]); u = float(soft((frame - a) / max(1e-6, z - a))); q = dict(t, **m[a]); e = dict(t, **m[z])
        for n in ('at', 'turn', 'tip'):
            if n in q or n in e: q[n] = tuple(np.array(q.get(n, 0), float) * (1 - u) + np.array(e.get(n, 0), float) * u) if n == 'at' else q.get(n, 0) * (1 - u) + e.get(n, 0) * u
        t = q
    r = G.thing(t)
    if w and frame >= w[2]:
        mv = people[w[0]]; b = 'wrist.' + ('L' if w[1].startswith('left') else 'R'); p, q = mv.at(w[2]), mv.at(min(frame, w[3] if len(w) > 3 else 1e9)); T = q.G[b] @ p.G[b].T; r = dict(r, P=(r['P'] - p.P[b]) @ T.T + q.P[b], R=T @ r['R'], at=T @ (r['at'] - p.P[b]) + q.P[b])
    return r


def run(G, d, out, stem, cast, blender=None, quick=False, only=False):
    """quick: every second drawing and the poses, half as large, without Blender. only: the numbers of every drawing in one small file, no picture."""
    t0 = time.time(); quick = quick and not only; blender = None if quick or only else blender; specs = d['people']; base = G.Scene(dict(d, people=[{k: v for k, v in s.items() if k != 'moves'} for s in specs], things=[]), cast); cam_ = d.get('camera', {}); eye = cam_.get('at', (0, -5, 1.5)); eye = eye if not isinstance(eye[0], str) else None
    first = [dict({k: v for k, v in s.items() if k != 'moves'}, **{k: v for k, v in (sorted(((m['frame'], m) for m in s['moves']), key=lambda q: q[0]) if isinstance(s['moves'], list) else sorted(s['moves'].items()))[0][1].items() if k not in ('frame', 'hold', 'stop', 'first', 'overlap', 'stays', 'late')}) if 'moves' in s else s for s in specs]
    base.build(first); moves = {n: Move(base.body(s), s, camera=eye, others={k: v for k, v in base.people.items() if k != n}) for n, s in zip(base.names, specs) if 'moves' in s}; still = {n: p for n, p in base.people.items() if n not in moves}
    no = ['%s, pose %d: %s' % (n, k['frame'], x[5]) for n, m in moves.items() if hasattr(m.b, 'goal') for k in m.keys if not k['dense'] for x in G.limits.broken(k['p'], 1.5)]      # a pose that a joint cannot do
    stop = no and G.BEYOND == 'refused' and G.strict(base, {n.split(',')[0] for n in no})
    if no: print('%s: %s' % (stem, 'NOT DRAWN, a joint cannot do this.' if stop else 'a joint cannot do this.')); [print('  !', n) for n in no]
    if stop: return moves, [], None
    lo, hi = min(m.keys[0]['frame'] for m in moves.values()), max(m.keys[-1]['frame'] for m in moves.values()); a, z = d.get('frames', (int(lo), int(hi))); step = d.get('on', 2); frames = list(range(a, z + 1, step)); marks = {int(round(k['frame'])) for m in moves.values() for k in m.keys if not k['dense']}
    if quick: poses = [min(frames, key=lambda f: abs(f - m)) for m in marks]; frames = sorted(set(frames[::2] + poses))
    folder = out / (stem + '-drawings'); (out if only else folder).mkdir(parents=True, exist_ok=True); scenes = []
    for f in frames:
        sc = G.Scene(dict(d, people=specs, things=[]), cast); sc.people = {n: moves[n].at(f) if n in moves else still[n] for n in sc.names}; sc.things = [thing_at(G, t, f, moves) for t in d.get('things', [])]; sc.frame = f; sc.words = []; scenes.append(sc)
    if 'to' not in cam_: P = np.concatenate([p.P['root'][None] for s in scenes for p in s.people.values()]); d = dict(d, camera=dict(cam_, to=tuple(P.mean(0) + [0, 0, .1]))); scenes[0].d = d
    cam = scenes[0].look(); res = dict(size=[cam['W'], cam['H']], pictures_per_second=d.get('fps', 24), poses=sorted(marks), camera={k: ([round(float(x), 6) for x in v] if isinstance(v, np.ndarray) else v) for k, v in cam.items()}, light={k: v for k, v in scenes[0].light.items() if k in ('sun', 'lamp')}, drawings={}, warnings=G.vocabulary.check(d)); small, notes, box = [], {}, None; size = .5 if quick else 1; view = dict(cam, W=int(cam['W'] * size), H=int(cam['H'] * size), f=cam['f'] * size)
    for i in range(0, len(scenes), BATCH):
        part = scenes[i:i + BATCH]; i and G.turn.next_please(); shots = [(s.geometry(cam=cam, tall=1e9 if quick else 500), [view]) for s in part]; bufs = blend.run(blender, shots, scenes[0].light) if blender else None
        if bufs is None: bufs = [G.shoot(c, None if only else s.light, g) for s, (g, c) in zip(part, shots)]
        del shots
        for s, (b,) in zip(part, bufs):
            say = G.warnings(s, moving=True) + (G.looks_wrong(s, cam, b, size) if any(abs(s.frame - m) < step for m in marks) else []); q = G.numbers(s, cam, b, size, light=not only); q['warnings'] = say; res['drawings'][str(s.frame)] = q
            for w in say: notes.setdefault(w.split(' goes ')[0] + ' goes into ' + w.split(' into ', 1)[1] if ' goes ' in w and ' into ' in w else ''.join(c for c in w if not c.isdigit()), []).append((s.frame, w))
            if only: s.skins = {}; continue
            e = G.contour(b, True); ink = np.where(e, 0, np.where(G.dark(b) & (b['owner'] >= 0), 225, 255)).astype('u1'); cv2.imwrite(str(folder / ('%04d.png' % s.frame)), ink, [cv2.IMWRITE_PNG_COMPRESSION, 5]); im = G.two_tone(s, b); m = b['owner'] >= G.FOLK; ys, xs = np.nonzero(m)
            if len(xs): q = np.array([xs.min(), ys.min(), xs.max(), ys.max()]); box = q if box is None else np.r_[np.minimum(box[:2], q[:2]), np.maximum(box[2:], q[2:])]
            small.append(im)
    (out / (stem + '.json')).write_text(json.dumps(res, separators=(',', ':'))); says = ['%s: %s' % (('picture %d' % v[0][0] if len(v) == 1 else 'pictures %d to %d' % (v[0][0], v[-1][0])), max(v, key=lambda q: len(q[1]))[1]) for v in notes.values()]; lost = res['warnings']
    if only: print('%s: %s, %d drawings, %.1f seconds' % (stem, out / (stem + '.json'), len(frames), time.time() - t0)); [print('  !', n) for n in says]; B.keep(G.BODIES.values()); return moves, scenes, res
    sheet(G, scenes, cam, small, box, marks, lost + says, out / (stem + '-sheet.jpg'), stem); film(small, out / (stem + '.mp4'), frames, d.get('fps', 24)); print('%s: %s, %d drawings, %.0f seconds' % (stem, out / (stem + '-sheet.jpg'), len(frames), time.time() - t0))
    for n in says: print('  !', n)
    B.keep(G.BODIES.values()); return moves, scenes, res


def film(ims, path, frames, fps):
    """Every drawing stays until the next one comes."""
    v = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'mp4v'), fps, (ims[0].shape[1] // 2 * 2, ims[0].shape[0] // 2 * 2))
    for im, n in zip(ims, np.diff(frames + [2 * frames[-1] - frames[-2]])):
        for _ in range(n): v.write(im[:im.shape[0] // 2 * 2, :im.shape[1] // 2 * 2])
    v.release()


def sheet(G, scenes, cam, ims, box, marks, says, path, title):
    W = 1400; H_, W_ = ims[0].shape[:2]; x0, y0, x1, y1 = box if box is not None else (0, 0, W_, H_); m = 40; x0, y0, x1, y1 = max(0, x0 - m), max(0, y0 - m), min(W_, x1 + m), min(H_, y1 + m); n = len(ims); r = (y1 - y0) / (x1 - x0)
    cols = min(range(3, 13), key=lambda c: abs(-(-n // c) * (W / c) * r - 900)); w = W // cols; h = int(round(w * r)); rows = []
    for a in range(0, n, cols):
        row = []
        for s, im in zip(scenes[a:a + cols], ims[a:a + cols]):
            q = cv2.resize(im[y0:y1, x0:x1], (w - 4, h - 4), interpolation=cv2.INTER_AREA); k = s.frame in [min((t.frame for t in scenes), key=lambda x: abs(x - f)) for f in marks]; cv2.putText(q, str(s.frame) + (' pose' if k else ''), (5, 15), 0, .45, (0, 0, 200) if k else (0, 0, 0), 1, cv2.LINE_AA); row.append(cv2.copyMakeBorder(q, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(255,) * 3))
        row = np.hstack(row); rows.append(cv2.copyMakeBorder(row, 0, 0, 0, W - row.shape[1], cv2.BORDER_CONSTANT, value=(255,) * 3))
    P = np.concatenate([np.array(list(p.P.values())) for s in scenes for p in s.people.values()]); lo, hi = P.min(0) - .15, P.max(0) + .22; lo[2] = 0; mid = (lo + hi) / 2; span = hi - lo; panels = []
    for name, way, a in (('front', (0, -1, 0), 0), ('from the left of the front', (1, 0, 0), 1)):
        w, h = W // 2 - 4, 420; c = R.camera(mid + np.array(way) * 12., mid, (w, h), wide=max(span[a], span[2] * w / h)); im = np.full((h, w, 3), 255, 'u1'); pt = lambda v: (int(v[0]), int(v[1])); g = R.project(c, np.array([[mid[0], mid[1], 0.]]))[0]; cv2.line(im, (0, int(g[1])), (w, int(g[1])), (150, 150, 150), 1)
        for t in scenes[-1].things + scenes[0].things:
            q = R.project(c, t['P'])
            for f in t['F']: cv2.polylines(im, [q[f][:, :2].astype('i4')], True, (225, 225, 225), 1, cv2.LINE_AA)
        for i, s in enumerate(scenes):
            key_ = s.frame in marks
            for p in s.people.values():
                q = {j: R.project(c, p.P[b]) for j, b in G.JOINTS.items() if j[-1] not in '123'}
                for a_, b_ in G.BONES:
                    if a_ in q and b_ in q: cv2.line(im, pt(q[a_]), pt(q[b_]), (120, 120, 120) if key_ else (215, 215, 215), 1, cv2.LINE_AA)
        for n_ in scenes[0].people:
            for label, j, col in TRACKS:
                q = np.array([R.project(c, s.people[n_].P[G.JOINTS[j]] + (s.people[n_].G['head'] @ [0, -.03, .08] if label == 'head' else 0))[:2] for s in scenes]); cv2.polylines(im, [np.round(q).astype('i4')], False, col, 1, cv2.LINE_AA)
                for s, v in zip(scenes, q): cv2.circle(im, pt(v), 4 if s.frame in marks else 2, col, -1, cv2.LINE_AA)
        cv2.putText(im, name + ': one dot for each drawing, large = pose', (6, 16), 0, .45, (0, 0, 0), 1, cv2.LINE_AA)
        for i, (label, _, col) in enumerate(TRACKS): cv2.putText(im, label, (6, 36 + 17 * i), 0, .42, col, 1, cv2.LINE_AA)
        panels.append(cv2.copyMakeBorder(im, 6, 0, 2, 2, cv2.BORDER_CONSTANT, value=(255,) * 3))
    text = np.full((26 + 19 * max(1, len(says)), W, 3), 255, 'u1'); cv2.putText(text, title + ('   no warnings' if not says else '   warnings:'), (8, 18), 0, .5, (0, 0, 0), 1, cv2.LINE_AA)
    for i, n in enumerate(says): cv2.putText(text, n, (20, 38 + 19 * i), 0, .45, (0, 0, 190), 1, cv2.LINE_AA)
    low = np.hstack(panels); low = cv2.copyMakeBorder(low, 0, 0, 0, W - low.shape[1], cv2.BORDER_CONSTANT, value=(255,) * 3); cv2.imwrite(str(path), np.vstack(rows + [low, text]), [1, 80])
