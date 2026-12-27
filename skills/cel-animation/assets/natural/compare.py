"""How far a pose is from everything that was recorded. Distances are root mean squares in degrees."""
import numpy as np
from shape import SIDES, mirrored
WEIGHTS = {                                                           # how much each block counts in the comparison of one part of the body
    'trunk': {'chest': 1.2, 'twist': 1., 'left thigh': .4, 'right thigh': .4, 'left shin': .15, 'right shin': .15},
    'head': {'face': 1., 'crown': .5, 'look': .3},
    'left arm': {'left upper': 1., 'left fore': 1., 'left hand': .5, 'left palm': .15, 'left plumb': .3, 'chest': .3},
    'right arm': {'right upper': 1., 'right fore': 1., 'right hand': .5, 'right palm': .15, 'right plumb': .3, 'chest': .3},
    'everything together': {'chest': 1., 'twist': .8, 'face': .5, 'look': .5, 'left thigh': .2, 'right thigh': .2, **{s + n: w for s in SIDES for n, w in (('upper', .8), ('fore', .8), ('hand', .3))}}}
PARTS = list(WEIGHTS)


class Real:
    """The table, and its mirror image: whatever a person does with the left hand somebody does with the right."""
    def __init__(self, path, quick=.6):
        T = self.T = np.load(path); self.blocks = [str(b) for b in T['blocks']]; w = T['widths']; A = T['moments'].astype('f4') / 127; e = np.r_[0, np.cumsum(w)]; f = {b: A[:, e[i]:e[i + 1]] for i, b in enumerate(self.blocks)}
        self.rec, self.second, self.names, self.said = T['recording'], T['second'], [str(x) for x in T['names']], [str(x) for x in T['said']]; self.subject = np.array([n.split('_')[0] for n in self.names])[self.rec]
        going = np.array(['walk' in s.lower() for s in self.said])[self.rec]; ok = (T['speed'] < quick) | going; self.n = int(ok.sum()); self.index = np.flatnonzero(ok)
        f = {k: v[ok] for k, v in f.items()}; g = mirrored(f); self.f = {k: np.concatenate([f[k], g[k]]).astype('f4') for k in f}
        self.rec, self.second, self.subject = (np.concatenate([a[ok]] * 2) for a in (self.rec, self.second, self.subject)); self.mirror = np.r_[np.zeros(self.n, bool), np.ones(self.n, bool)]
        self.scale = {k: T['scale ' + k] for k in PARTS} if 'scale trunk' in T.files else None; self.M = {}

    def matrix(self, part):
        if part not in self.M: self.M[part] = np.concatenate([self.f[b] * np.sqrt(w) for b, w in WEIGHTS[part].items()], 1).astype('f4')
        return self.M[part]

    def row(self, part, f):
        v = np.concatenate([np.asarray(f[b][0]) * np.sqrt(w) for b, w in WEIGHTS[part].items()]).astype('f4'); return v, np.isfinite(v)

    def distances(self, part, f, but=None):
        """To every real moment. but: leave this subject out."""
        v, ok = self.row(part, f); M = self.matrix(part); w = sum(x for b, x in WEIGHTS[part].items() if np.isfinite(f[b]).all()); D = np.degrees(np.sqrt(((M[:, ok] - v[ok]) ** 2).sum(1) / w))
        if but is not None: D = np.where(self.subject == but, 1e3, D)
        return D

    def near(self, D, k=2):
        """The k-th nearest recording (a single strange recording proves nothing), and the moments in order."""
        o = np.argpartition(D, 400)[:400]; o = o[np.argsort(D[o])]; seen, first = [], []
        for i in o:
            if self.rec[i] not in seen: seen.append(self.rec[i]); first.append(i)
            if len(seen) >= max(k, 3): break
        return float(D[first[min(k, len(first)) - 1]]), first

    def rare(self, part, d):
        """Of 100 real moments of a person who is not in the table, how many are less unusual than this."""
        return float(np.interp(d, self.scale[part], np.linspace(0, 100, len(self.scale[part]))))

    def whole(self, worst):
        """Of 100 real moments, how many have a strangest part that is less strange than this."""
        return float(np.interp(worst, self.T['scale worst'], np.linspace(0, 100, len(self.T['scale worst']))))

    def one(self, i): return {k: v[i:i + 1] for k, v in self.f.items()}


def calibrate(path, many=2500, seed=1):
    """Asks for a few thousand real moments how far they are from all other people, and writes that into the table."""
    R = Real(path); g = np.random.default_rng(seed); S = np.unique(R.subject); pick = np.concatenate([g.choice(np.flatnonzero((R.subject[:R.n] == s)), min(int((R.subject[:R.n] == s).sum()), many // len(S) + 20), replace=False) for s in S]); T = dict(R.T)
    A = np.array([[R.near(R.distances(p, R.one(i), but=R.subject[i]))[0] for p in PARTS] for i in pick]); every = np.linspace(0, 100, 201)
    for k, p in enumerate(PARTS): T['scale ' + p] = np.percentile(A[:, k], every).astype('f4')
    worst = np.max([np.interp(A[:, k], T['scale ' + p], every) for k, p in enumerate(PARTS)], 0); T['scale worst'] = np.percentile(worst, every).astype('f4')          # a pose has five chances to be strange: how strange the strangest part of a real moment is
    np.savez_compressed(path, **T); return {p: np.round(T['scale ' + p][[100, 160, 180, 190, 196, 198]], 1).tolist() for p in PARTS}


if __name__ == '__main__':
    import sys
    for p, q in calibrate(sys.argv[1]).items(): print('%-20s half, 80, 90, 95, 98, 99 of 100 are nearer than' % p, q)
