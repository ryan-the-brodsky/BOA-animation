"""Packs the free MakeHuman body (CC0) into body.npz, the only data the stage needs.
Only needed again if you want other body types:  python make_body.py FOLDER
FOLDER holds base.obj, default.mhskel, default_weights.mhw and targets/*.target."""
import json, sys
from pathlib import Path
import numpy as np

SIDED = ['pelvis', 'eye', 'clavicle', 'shoulder01', 'upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist',
         'metacarpal1', 'metacarpal2', 'metacarpal3', 'metacarpal4', 'upperleg01', 'upperleg02', 'lowerleg01', 'lowerleg02', 'foot', 'toes'] \
        + ['finger%d-%d' % (f, k) for f in range(1, 6) for k in range(1, 4)]
BONES = ['root', 'spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01', 'neck02', 'neck03', 'head', 'jaw'] \
        + [n + s for s in ('.L', '.R') for n in SIDED]


def main(folder):
    folder = Path(folder)
    V, F, g = [], {}, None
    for l in open(folder / 'base.obj'):
        if l.startswith('v '): V.append([float(a) for a in l.split()[1:4]])
        elif l.startswith('g '): g = l[2:].strip()
        elif l.startswith('f '): F.setdefault(g, []).append([int(a.split('/')[0]) - 1 for a in l.split()[1:]])
    V = np.array(V)
    faces = [np.array(F[k]) for k in ('body', 'helper-l-eye', 'helper-r-eye')]
    kind = np.concatenate([np.full(len(f), i) for i, f in enumerate((faces[0], np.concatenate(faces[1:3])))])
    faces = np.concatenate(faces)
    keep = np.unique(faces); new = np.full(len(V), -1); new[keep] = np.arange(len(keep))
    sk = json.load(open(folder / 'default.mhskel')); sb, sj = sk['bones'], sk['joints']
    W = json.load(open(folder / 'default_weights.mhw'))['weights']

    def home(b):
        if b[:-2].startswith('toe') and b[-2] == '.': return 'toes' + b[-2:]
        while b not in BONES: b = sb[b]['parent']
        return b
    dense = np.zeros((len(keep), len(BONES)))
    for b, rows in W.items():
        for i, w in rows:
            if new[i] >= 0: dense[new[i], BONES.index(home(b))] += w
    dense /= dense.sum(1, keepdims=True); dense[dense < .004] = 0; dense /= dense.sum(1, keepdims=True)
    vi, bi = np.nonzero(dense)

    def joints(P):
        out = []
        for b in BONES:
            if b.startswith('toes'):
                s = b[-2:]
                h = np.mean([P[sj[sb['toe%d-1' % k + s]['head']]].mean(0) for k in (1, 2, 3)], 0)
                t = np.mean([P[sj[sb['toe%d-%d' % (k, 2 if k == 1 else 3) + s]['tail']]].mean(0) for k in (1, 2, 3)], 0)
            else: h, t = (P[sj[sb[b][e]]].mean(0) for e in ('head', 'tail'))
            out += [h, t]
        return np.array(out)
    z = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]) / 10.           # decimetres, y up  ->  metres, z up, facing -y
    names, dv, dj = [], [], []
    for f in sorted((folder / 'targets').glob('*.target')):
        D = np.zeros_like(V)
        for l in open(f):
            a = l.split()
            if len(a) == 4 and a[0] != '#': D[int(a[0])] = [float(x) for x in a[1:]]
        if not D.any(): continue
        names.append(f.stem.replace('universal-', '').replace('averagemuscle-', '').replace('-averageweight', ''))
        dv.append(D[keep] @ z); dj.append(joints(D) @ z)
    np.savez_compressed(Path(__file__).parent / 'body.npz', bones=np.array(BONES), verts=(V[keep] @ z).astype('f4'),
        faces=new[faces].astype('u2'), kind=kind.astype('u1'), joints=(joints(V) @ z).astype('f4'),
        types=np.array(names), dverts=np.round(np.array(dv) * 2e4).astype('i2'), djoints=np.array(dj).astype('f4'),
        wv=vi.astype('u2'), wb=bi.astype('u1'), ww=np.round(dense[vi, bi] * 65535).astype('u2'))
    print(names, len(keep), 'vertices', len(vi), 'weights')


if __name__ == '__main__': main(sys.argv[1])
