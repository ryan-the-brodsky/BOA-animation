"""What the narrow questions about the story need: a cut as two pictures, a person with a mark, words under a picture, a text as a picture; and the example film with changes that nobody can miss, for the exams. Not a gate."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cv2
import numpy as np
import plans                                                   # noqa: F401  it finds the other programs
from attempts import side_by_side
from material import Material, card, sudden


def text(lines, wide, size=22, ground=(255, 255, 255)):
    """Lines of text as a picture. A line that is too long goes on below; one that begins with * is large."""
    import skia as sk
    from night.drawing import font
    out = []
    for line in lines:
        k = size * 1.15 if line.startswith("*") else size
        f, now = font(k), ""
        for w in (line.lstrip("*") or " ").split(" "):
            if now and f.measureText(f"{now} {w}") > wide - 24:
                out.append((now, k))
                now = "    " + w
            else:
                now = f"{now} {w}" if now else w
        out.append((now, k))
    s = sk.Surface(int(wide), int(sum(k * 1.42 for _, k in out) + size))
    with s as c:
        c.clear(sk.Color(*ground))
        y = size * .3
        for t, k in out:
            y += k * 1.42
            c.drawString(t, 12, y - k * .35, font(k), sk.Paint(AntiAlias=True, Color=sk.Color(20, 20, 20)))
    return np.array(s.makeImageSnapshot().toarray(colorType=sk.ColorType.kBGRA_8888_ColorType))[:, :, :3].copy()


def fit(p, wide):
    return cv2.resize(p, (wide, round(p.shape[0] * wide / p.shape[1])), interpolation=cv2.INTER_AREA)


def beside(P, gap=10):
    h = max(p.shape[0] for p in P)
    return np.hstack([q for p in P for q in (np.vstack([p, np.full((h - p.shape[0], p.shape[1], 3), 255, np.uint8)]), np.full((h, gap, 3), 255, np.uint8))][:-1])


def below(P, gap=8):
    w = max(p.shape[1] for p in P)
    return np.vstack([q for p in P for q in (np.hstack([p, np.full((p.shape[0], w - p.shape[1], 3), 255, np.uint8)]), np.full((gap, w, 3), 255, np.uint8))][:-1])


def save(f, p):
    f = Path(f)
    f.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(f), p, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return str(f)


def pair(file, a, b, wide=600):
    """A cut: the last picture before and the first after."""
    return str(card(file, [fit(a, wide), fit(b, wide)], letters=["1  before the cut", "2  after the cut"]))


def corners(p, box, colour=(30, 30, 235)):
    """Four red corners round somebody."""
    p, k = p.copy(), p.shape[1] / 1920
    x0, y0, x1, y1 = (int(max(4, min(m - 4, v * k))) for v, m in zip(box, (p.shape[1], p.shape[0]) * 2))
    n, t = max(10, (x1 - x0) // 5), max(3, p.shape[1] // 160)
    for x, y, dx, dy in (x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1):
        cv2.line(p, (x, y), (x + dx * n, y), colour, t)
        cv2.line(p, (x, y), (x, y + dy * n), colour, t)
    return p


def cuts(m, pieces, name, d):
    """The cards of a question about cuts. Between two scenes everything may change: nobody is asked. A film without scenes in its shots.csv is asked everywhere, the questions have an answer for another place."""
    P = [p for p in pieces if p.about["same scene"]]
    if not m.made:                                             # a list of shots that somebody else has made: is there a cut?
        x, first = m.small(), {s["shot"]: s["first"] for s in m.shots()}
        P = [p for p in P if sudden(x, first[p.about["to"]], set(first.values()))]
    want = {p.key: ((p.about["from"], m.shot(p.about["from"])["n"] - 1), (p.about["to"], 0)) for p in P}
    G = m.pictures([x for w in want.values() for x in w], 600) if want else {}
    return [dict(key=p.key, shot=p.shots[0], seconds=p.seconds, file=pair(d / f"{name}-{p.key}.jpg", *(G[x] for x in want[p.key]))) for p in P if all(x in G for x in want[p.key])]


# -------------------------------------------------------------------- for the exams
class Stage:
    """The example film with more shots than it has, and with changes in the finished pictures."""
    def __init__(self):
        self.home = Path(tempfile.mkdtemp(prefix="stage-")) / "film"
        shutil.copytree(plans.HERE.parent.parent / "assets" / "example-film", self.home)
        self.table = side_by_side(json.loads((self.home / "film.json").read_text()))
        R = {r["shot"]: r for r in self.table["shots"]}
        ann, ben, up = R["101"]["people"][0], R["101"]["people"][1], R["104"]["people"][0]
        away = {**ben, "mirror": True}
        sit = {k: v for k, v in ann.items() if k not in ("from", "changes")}
        self.add("away", R["101"], [ann, away])                # he looks out of the picture while she speaks
        self.add("away2", R["104"], [up, away])
        self.add("watch", R["101"], [{**sit, "from": 9999}, {**ben, "take": "ben-reads-watch", "from": 8}])
        self.add("lonely", R["104"], [{**sit, "from": 9999, "mirror": True}, R["104"]["people"][1], R["104"]["people"][2]])
        self.reload()

    def reload(self):
        """After add: the film with the new shots."""
        (self.home / "film.json").write_text(json.dumps(self.table))
        self.m = Material(self.home)

    def add(self, name, like, people):
        self.table["shots"].append({**{k: v for k, v in like.items() if k not in ("says", "sounds")}, "shot": name, "people": people})

    def get(self, wanted):
        self.P = self.m.pictures(wanted, 1920)
        return self.P

    def close(self):
        shutil.rmtree(self.home.parent)


def near(p, x, y, w):
    """A nearer picture out of a large one: middle and width as parts of the width."""
    H, W = p.shape[:2]
    a, b = int(w * W), int(w * W * 9 / 16)
    x0, y0 = int(min(max(0, x * W - a / 2), W - a)), int(min(max(0, y * W - b / 2), H - b))
    return p[y0:y0 + b, x0:x0 + a]


def dyed(p, to, hue=(5, 14), strong=150):
    """The red jumper in another colour (hue 0 to 180)."""
    h = cv2.cvtColor(p, cv2.COLOR_BGR2HSV)
    M = cv2.inRange(h, (hue[0], strong, 60), (hue[1], 255, 255))
    M = cv2.morphologyEx(M, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    h[..., 0][M] = to
    return cv2.cvtColor(h, cv2.COLOR_HSV2BGR)


def bag(p, hand, k=1., colour=(60, 90, 150)):
    """A bag that hangs from this place."""
    p, (x, y), s = p.copy(), (int(hand[0]), int(hand[1])), 95 * k
    cv2.ellipse(p, (x, int(y + .5 * s)), (int(.35 * s), int(.55 * s)), 0, 180, 360, (30, 40, 60), max(3, int(.07 * s)), cv2.LINE_AA)
    q = np.array([[x - .75 * s, y + .5 * s], [x + .75 * s, y + .5 * s], [x + .85 * s, y + 1.6 * s], [x - .85 * s, y + 1.6 * s]], np.int32)
    cv2.fillPoly(p, [q], colour, cv2.LINE_AA)
    cv2.polylines(p, [q], True, (25, 25, 30), max(2, int(.03 * s)), cv2.LINE_AA)
    return p
