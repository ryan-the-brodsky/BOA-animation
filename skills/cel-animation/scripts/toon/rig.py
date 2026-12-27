"""One posed body of the stage, as a cartoon needs it: joints and directions, no shapes. What you draw on them is yours.

    from toon.rig import Rig, load
    r = load("stand")                one of the seventeen poses to try a drawing on. load() gives them all, {name: Rig}. A sheet of them: toon.py sheet OUT.png bench
    r = Rig(G, P, cam, body)         any pose: places of the joints P and rotations of the bones G as the stage has them (metres; x to the person's own left, y backwards,
                                     z up; at rest the person looks to -y), the camera of the take, the body (its height H, joints at rest J, ends of the bones T)

    r.see(X)          points of the room (n, 3) -> points of the drawing (n, 2), y goes down.  r.see(r.P["wrist.R"]) is the right wrist in the picture
    r.far(X)          how far away in metres. Larger is further: this decides what lies in front
    r.turn("head")    how a bone is turned, 3 x 3: its own directions (x to the right when it faces us, y down, z out of the front to us) -> those of the picture
    r.way(v)          a direction of the room in the picture: right, down, towards us
    r.tip("toes.L")   where a bone ends, in metres
    r.around(90)      the same pose seen from another side: the camera goes round the person
    r.k               points of the drawing for one HEAD UNIT. A line round a figure is about 1.5 to 2 * r.k wide
    r.m(units)        head units -> metres
    r.seed            the same for the same pose: for small irregularities that must not boil

A cartoon has a larger head, larger hands and larger feet than the body of the stage. So nothing is measured in heads of the body, but in HEAD UNITS: 100 is the drawn head
from crown to chin. HEAD says how high that head is, as a part of the height of the body. .L and .R, left and right, are always the person's own."""
import copy
import gzip
import json
import math
from pathlib import Path

import numpy as np

HEAD = .245                                                    # a person of four drawn heads. A child of seven carries it well: the body of most cartoons (cast file: "age": 7, "drawn_from": 1.22)
FLIP = np.array([[1., 0, 0], [0, 0, -1.], [0, -1., 0]])        # (right, down, to us) of somebody who faces us -> the axes of the stage at rest
BENCH = Path(__file__).with_name("bench.json.gz")


class Rig:
    def __init__(self, G, P, cam, body, head=HEAD):
        self.G, self.P = {k: np.asarray(v, float) for k, v in G.items()}, {k: np.asarray(v, float) for k, v in P.items()}
        self.eye, self.f = np.asarray(cam["at"], float), float(cam["f"])
        self.C = np.stack([np.asarray(cam["right"], float), -np.asarray(cam["up"], float), -np.asarray(cam["fwd"], float)])
        body = body if isinstance(body, dict) else dict(H=body.H, J=body.J, T=body.T)
        self.H, self.J, self.T = float(body["H"]), *({k: np.asarray(v, float) for k, v in body[q].items()} for q in "JT")
        self.unit = head * self.H / 100                        # metres for one head unit
        self.k = self.f / self.far(self.P["spine01"])[0] * self.unit
        self.seed = int(abs(sum(float(np.round(v, 3).sum()) for v in self.P.values())) * 1000) % 100003

    @property
    def cam(self):
        return dict(at=self.eye, right=self.C[0], up=-self.C[1], fwd=-self.C[2], f=self.f)

    def m(self, units):
        return units * self.unit

    def far(self, X):
        return -(np.atleast_2d(np.asarray(X, float)) - self.eye) @ self.C[2]

    def see(self, X):
        q = (np.asarray(X, float) - self.eye) @ self.C.T
        return self.f * q[..., :2] / np.maximum(-q[..., 2:3], .05)

    def turn(self, bone):
        return self.C @ self.G[bone] @ FLIP

    def way(self, v):
        return self.C @ np.asarray(v, float)

    def tip(self, bone):
        return self.P[bone] + self.G[bone] @ (self.T[bone] - self.J[bone])

    def around(self, degrees):
        r = copy.copy(self)
        a = math.radians(degrees)
        R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        o = self.P["root"] * [1, 1, 0]
        r.eye, r.C = o + R @ (self.eye - o), self.C @ R.T
        r.k = r.f / r.far(r.P["spine01"])[0] * r.unit
        return r


# ------------------------------------------------------------------ poses to draw on
def load(name=None, file=None):
    """The poses of a bench file: {name: Rig}, or one of them. make_bench.py makes more."""
    q = json.loads(gzip.decompress(Path(file or BENCH).read_bytes()))
    if name is not None and name not in q["poses"]:
        raise KeyError(f"no pose called {name!r}. There are: {', '.join(q['poses'])}")
    named = lambda v, *shape: dict(zip(q["bones"], np.reshape(v, (-1, *shape))))
    body = dict(q["body"], **{k: named(q["body"][k], 3) for k in "JT"})
    out = {n: Rig(named(p["turns"], 3, 3), named(p["places"], 3), p["cam"], body) for n, p in q["poses"].items() if name in (None, n)}
    return out if name is None else out[name]


def save(file, rigs):
    """Writes a bench file. rigs: {name: Rig}, all of the same body."""
    first, flat = next(iter(rigs.values())), lambda v: np.asarray(v, float).ravel().tolist()
    if any(r.H != first.H for r in rigs.values()):
        raise ValueError("a bench has poses of ONE body")
    bones = list(first.P)
    out = dict(bones=bones, body=dict(H=first.H, J=flat([first.J[b] for b in bones]), T=flat([first.T[b] for b in bones])),
               poses={n: dict(turns=flat(np.round([r.G[b] for b in bones], 6)), places=flat(np.round([r.P[b] for b in bones], 6)), cam={k: np.asarray(v).tolist() for k, v in r.cam.items()}) for n, r in rigs.items()})
    Path(file).parent.mkdir(parents=True, exist_ok=True)
    Path(file).write_bytes(gzip.compress(json.dumps(out, separators=(",", ":")).encode(), 9, mtime=0))
