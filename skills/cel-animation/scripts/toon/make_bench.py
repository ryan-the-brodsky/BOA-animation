"""New poses to draw on, straight from the stage: words go in, Rigs come out (rig.py). About two seconds for each.

    from toon.make_bench import poses
    rigs = poses({"proud": {"pose": "stand", "right hand": {"to": "breastbone", "shape": "flat"}, "left hand": {"to": "left hip", "shape": "fist"}}}, looks=24)
    rigs = poses({"walks": {"walk": {"mood": "brisk", "way": [[0, 0], [0, -4]]}}}, looks=62, at=(24, 30, 36))      # three pictures of a walk: "walks 24", "walks 30", "walks 36"
    poses({...}, save="out/bench-hands.json.gz")                    # keep them for the next time: rig.load(file="out/bench-hands.json.gz")

The words of a pose are those of a chart: systems/3-body.md, all of them in scripts/stage/Stage.md. A resting pose has a name: "sits, leans back".
looks: to which side of the picture the person looks; 0 at us, 90 to the right, minus is left. high, away: the camera, in metres. body: the words of a cast file.
A pose that nobody can take is not made. The sentence that says why is printed."""
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

from .rig import Rig
from .rig import save as keep

BODY = {"sex": "m", "age": 7, "height": 1.22, "kg": 26, "build": .6}      # a sturdy child of seven: large head, short legs, the proportions of most cartoon figures


def poses(wanted, looks=24, high=1., at=(0,), save=None, body=BODY, away=6.):
    """{name: Rig}. at: which pictures of a walk."""
    if (p := str(Path(__file__).resolve().parents[1])) not in sys.path:
        sys.path.append(p)
    import chart
    G, _, _, _ = chart.stage()
    a, rigs = math.radians(-looks), {}
    cast, who = chart._measured({"one": {"body": body}}), {**chart._who("one", body), "name": "one"}
    for name, p in wanted.items():
        try:
            pose = {"pose": "stand"} if "walk" in p else chart.squared(chart.rested({"pose": "stand", **p} if isinstance(p, dict) else p, name))
            sc = G.Scene(dict(people=[{**who, **pose}], camera=dict(at=(math.sin(a) * away, -math.cos(a) * away, high), to=(0, 0, .9))), cast)
            sc.build()
            if (no := [str(w) for w in sc.words] or G.beyond(sc)):
                raise chart.Wrong("; ".join(no))
            one = sc.people["one"]
            if "walk" in p:
                with tempfile.TemporaryDirectory() as home:
                    (Path(home) / "cast").mkdir()
                    (Path(home) / "cast" / "one.json").write_text(json.dumps({"body": body}))
                    walk = chart.walked({"who": "one", "walk": p["walk"]}, Path(home))["one"]
                got = {name + (f" {t}" if len(at) > 1 else ""): walk.pose(t) for t in at}
            else:
                got = {name: (one.G, one.P)}
        except (chart.Wrong, SystemExit) as e:
            print("NOT", name + ":", e)
            continue
        cam, V, b = sc.look(), one.mesh(), one.b
        cam["f"] = 110. * float((-np.array(cam["at"])) @ cam["fwd"]) / float(np.linalg.norm(V[b.marks["crown"]] - V[b.marks["chin"]]))      # as large as in a take
        rigs.update({n: Rig(g, q, cam, b) for n, (g, q) in got.items()})
    if save and rigs:
        keep(save, rigs)
    return rigs
