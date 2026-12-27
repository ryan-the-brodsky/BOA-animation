#!/usr/bin/env python3
"""stills.py: what a single picture says about its style, in numbers. A frame of a film you admire and a drawing of your own are read in the same way.

  stills.py PICTURE|FOLDER ... [--box x0:y0:x1:y1] [--json OUT.json]          the box in parts of the picture (0 to 1)

line.width    middle width of the drawn lines, in pixels of a picture 1080 lines high, as one sees them at 480 lines: a pen of 2.4 reads as about 3
line.dark     how much darker a line is than what lies on both sides of it (lightness 0 to 100)
print.edge    how many pixels an edge needs from one side to the other, in a picture 768 wide: 1.5 is razor sharp, 3 is a photographed drawing
print.grain   how restless a flat area is (lightness)
colour.mid    strength of colour, middle of the picture's dots
colour.high   strength of colour, the strongest tenth
colour.one    percent of the colour that lies within 40 degrees of the picture's main hue: how much one colour rules
light.low, light.mid, light.high    lightness: the dark quarter, the middle, the light quarter
light.black   percent of the picture that is nearly black
flat          percent of the picture that is perfectly flat paint

A single picture says little. Ranges come from thirty pictures and more (stylekit.py measure). What cannot be read is left out, never written as 0.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys
    from pathlib import Path
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
    import right_python; right_python.go()
import json
import sys
from pathlib import Path

import cv2
import numpy as np

cv2.setNumThreads(1)
LINES = 480
KINDS = (".png", ".jpg", ".jpeg", ".webp")
KEYS = ("line.width", "line.dark", "print.edge", "print.grain", "colour.mid", "colour.high", "colour.one", "light.low", "light.mid", "light.high", "light.black", "flat")


def lab(im):
    return cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)


def lines(im, most=6000):
    """(widths, depths) of the drawn lines: a cut across every ridge. Width = where the line has half of its depth, in pixels of a picture 1080 lines high.
    A small picture shows a thin line too wide. So every picture is brought to 480 lines first, and one that has fewer gives no answer."""
    if im.shape[0] < .95 * LINES:
        return np.array([]), np.array([])
    k = LINES / im.shape[0]
    L = lab(cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im)[..., 0]
    L = cv2.resize(L, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    fine = 3 * LINES / 1080                                    # samples to a pixel of the picture of 1080 lines
    G = cv2.GaussianBlur(L, (0, 0), .67 * fine)
    s = lambda a, b: cv2.Sobel(G, cv2.CV_32F, a, b, ksize=5)
    xx, yy, xy = s(2, 0), s(0, 2), s(1, 1)
    bend = (xx + yy) / 2 + np.sqrt(((xx - yy) / 2) ** 2 + xy ** 2)
    ys, xs = np.nonzero(bend > max(1e-3, float(np.quantile(bend[::3, ::3], .93))))
    if len(ys) > 4 * most:
        q = np.random.default_rng(1).choice(len(ys), 4 * most, False)
        ys, xs = ys[q], xs[q]
    way = .5 * np.arctan2(2 * xy[ys, xs], xx[ys, xs] - yy[ys, xs])
    nx, ny, deep = np.cos(way), np.sin(way), bend[ys, xs]
    del xx, yy, xy, bend
    top = np.abs(s(1, 0)[ys, xs] * nx + s(0, 1)[ys, xs] * ny) / deep < .6                    # only the middle of a line, not its flanks
    ys, xs, nx, ny = ys[top][:most], xs[top][:most], nx[top][:most], ny[top][:most]
    if not len(ys):
        return np.array([]), np.array([])
    far, near, mid = 12, 8, 2
    r = np.arange(-far, far + 1)
    cuts = cv2.remap(L, (xs[:, None] + nx[:, None] * r).astype(np.float32), (ys[:, None] + ny[:, None] * r).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    W, D = [], []
    for q in cuts:
        m = far - mid + int(np.argmin(q[far - mid:far + mid + 1]))
        d = min(q[max(0, m - near):m].max(), q[m + 1:m + near + 1].max()) - q[m]
        if d < 9:
            continue
        half, i, j = q[m] + d / 2, m, m
        while i > 0 and q[i] < half:
            i -= 1
        while j < 2 * far and q[j] < half:
            j += 1
        if i > 0 and j < 2 * far:                              # where exactly, between two samples
            left, right = i + (q[i] - half) / max(1e-6, q[i] - q[i + 1]), j - (q[j] - half) / max(1e-6, q[j] - q[j - 1])
            W.append(float(right - left) / fine)
            D.append(float(d))
    return np.array(W), np.array(D)


def blocks(x, n=8):
    h, w = (d // n * n for d in x.shape[:2])
    return x[:h, :w].reshape(h // n, n, w // n, n).swapaxes(1, 2)


def numbers(im, box=None):
    """{name: value} of one picture (BGR)."""
    if box:
        h, w = im.shape[:2]
        im = im[int(box[1] * h):int(box[3] * h), int(box[0] * w):int(box[2] * w)]
    out = {}
    W, D = lines(im)
    if len(W) > 150:
        out["line.width"], out["line.dark"] = float(np.median(W)), float(np.median(D))
    k = 768 / max(im.shape[:2])
    s = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    A = lab(s)
    L, C = A[..., 0], np.hypot(A[..., 1], A[..., 2])
    g = np.hypot(cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3)) / 8
    seven, three = np.ones((7, 7), np.uint8), np.ones((3, 3), np.uint8)
    step = cv2.dilate(L, seven) - cv2.erode(L, seven)
    peak = (g == cv2.dilate(g, three)) & (step > 25) & (g > 1)
    if peak.sum() > 100:
        out["print.edge"] = float(np.median(step[peak] / np.maximum(g[peak], .1)))
    sd = blocks(L).std((2, 3))
    fine = blocks(L - cv2.GaussianBlur(L, (0, 0), 1.5)).std((2, 3))
    out["print.grain"] = float(np.median(fine[sd <= np.quantile(sd, .3)]))
    out["colour.mid"], out["colour.high"] = float(np.median(C)), float(np.percentile(C, 90))
    hue, w = np.arctan2(A[..., 2], A[..., 1]), C * (C > 5)
    if w.sum() > 100:
        main = np.angle((w * np.exp(1j * hue)).sum())
        out["colour.one"] = float(100 * w[np.abs(np.angle(np.exp(1j * (hue - main)))) < np.radians(40)].sum() / w.sum())
    out["light.low"], out["light.mid"], out["light.high"] = (float(v) for v in np.percentile(L, (25, 50, 75)))
    out["light.black"], out["flat"] = float(100 * (L < 20).mean()), float(100 * (sd < .8).mean())
    return out


def again(im):
    """The same picture as another copy would show it: a tenth smaller, pressed again. The difference is the reading error."""
    b = cv2.resize(im, None, fx=.9, fy=.9, interpolation=cv2.INTER_AREA)
    return cv2.imdecode(cv2.imencode(".jpg", b, [cv2.IMWRITE_JPEG_QUALITY, 85])[1], 1)


def pictures(names):
    """All picture files among the names, folders opened."""
    out = []
    for n in names:
        p = Path(n)
        out += sorted(q for q in p.rglob("*") if q.suffix.lower() in KINDS) if p.is_dir() else [p]
    return out


def read(path):
    im = cv2.imread(str(path))
    if im is None:
        print(f"CANNOT RUN: '{path}' is no picture that can be opened.")
        raise SystemExit(2)
    return im


def main(argv):
    box = out = None
    names = list(argv)
    for flag in ("--box", "--json"):
        if flag in names:
            i = names.index(flag)
            value = names[i + 1]
            del names[i:i + 2]
            box, out = ([float(v) for v in value.split(":")], out) if flag == "--box" else (box, value)
    files = pictures(names)
    if not files:
        print(__doc__)
        return 2
    all_ = {}
    print(f"{'':28s}" + "".join(f"{k.split('.')[0][:5] + '.' + k.split('.')[-1][:5] if '.' in k else k:>12s}" for k in KEYS))
    for f in files:
        N = all_[str(f)] = numbers(read(f), box)
        print(f"{f.name[:27]:28s}" + "".join(f"{N[k]:12.2f}" if k in N else f"{'-':>12s}" for k in KEYS))
    if len(files) > 1:
        print(f"{'middle of ' + str(len(files)):28s}" + "".join((lambda v: f"{np.median(v):12.2f}" if v else f"{'-':>12s}")([N[k] for N in all_.values() if k in N]) for k in KEYS))
    if out:
        Path(out).write_text(json.dumps(all_, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
