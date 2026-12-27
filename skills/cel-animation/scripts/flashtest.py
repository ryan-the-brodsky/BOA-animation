"""Does the film flash more than somebody with photosensitive epilepsy can bear?   flashtest.py FILM [FILM ...]

The rule of the broadcasters (ITU-R BT.1702) and of the web (WCAG 2.3.1), simplified: a FLASH is a pair of opposite changes of brightness, each at least a tenth of full brightness, the darker
side below .8 of it. More than three flashes in one second over more than a quarter of the picture is too much; strong red is tested on its own. Blows, lightning, alarms and strobe light are the
usual places. It says for each film the worst second, how many flashes and how much of the picture, and ends with 1 if one is too much.
Weaken it by making the area smaller or the change slower, not by cutting the light: a bolt in a quarter of the picture reads as well.
A place only counts where its surroundings, an eighth of the picture wide, change with it, because the rule means light that changes together. A camera that glides past window bars makes every narrow strip dark and bright in turn, and nobody sees a flash.
A home-made test. Before a film is broadcast a certified one has to follow, and a warning at the beginning costs nothing. Needs ffmpeg and numpy, about 300 MB for five minutes."""
import os, subprocess, sys
import numpy as np

FF = os.environ.get("FFMPEG", "ffmpeg")
W, H, FPS, STEP, DARK, MOST, AREA = 64, 36, 24, .10, .80, 3, .25


def pictures(film):
    """pictures x fields x 3, linear light from 0 to 1"""
    raw = subprocess.run([FF, "-v", "error", "-i", str(film), "-vf", f"fps={FPS},scale={W}:{H}:flags=area", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.uint8).reshape(-1, H * W, 3).astype(np.float32) / 255
    return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)


def areas(y, h=H, w=W):
    """Each field as the mean of its surroundings, an eighth of the picture wide. y: pictures x fields"""
    r = max(1, w // 16); z = np.pad(y.reshape(len(y), h, w), ((0, 0), (r, r), (r, r)), mode="edge"); k = 2 * r + 1
    for ax in (1, 2): c = np.cumsum(z, ax, dtype=np.float64); c = np.concatenate([np.zeros_like(np.take(c, [0], ax)), c], ax); z = (np.take(c, range(k, c.shape[ax]), ax) - np.take(c, range(c.shape[ax] - k), ax)) / k
    return z.reshape(len(y), -1).astype(np.float32)


def signed(y):
    """1 or -1 where, in this picture, a rise or a fall of a field is complete, in the other direction than its last one"""
    n, m = y.shape; out = np.zeros((n, m), np.int8); low, high, way = y[0].copy(), y[0].copy(), np.zeros(m, np.int8)
    for f in range(1, n):
        v = y[f]; low, high = np.minimum(low, v), np.maximum(high, v)
        up = (v - low >= STEP) & (low < DARK) & (way != 1); down = (high - v >= STEP) & (v < DARK) & (way != -1) & ~up
        out[f] = np.where(up, 1, np.where(down, -1, 0)); way = np.where(up, 1, np.where(down, -1, way))
        low, high = np.where(up | down, v, low), np.where(up | down, v, high)
    return out


def turns(y, h=H, w=W):
    """1 where a change of a field is complete and its surroundings go the same way at the same time, give or take two pictures: then it is light, and not a strip of the drawing that glides by"""
    own, wide = signed(y), signed(areas(y, h, w)); keep = np.zeros_like(own)
    for s in (1, -1):
        c = np.concatenate([np.zeros((1, own.shape[1]), np.int32), np.cumsum(wide == s, 0)]); f = np.arange(len(own)); near = c[np.minimum(f + 3, len(own))] > c[np.maximum(f - 2, 0)]; keep[(own == s) & near] = s
    out, way = np.zeros(own.shape, np.int32), np.zeros(own.shape[1], np.int8)
    for f in range(len(own)): new = (keep[f] != 0) & (keep[f] != way); out[f] = new; way = np.where(new, keep[f], way)
    return out


def spans(x, fps=FPS, start=0):
    """[(first picture, last, flashes, share of the picture, light or red)]: every place where it is too much. x: small pictures, blue green red, 0 to 255; in pieces, so that a long film fits into the memory. start: the pictures before it are only the past"""
    out, span, n = [], round(fps), len(x)
    for at in range(start, n, 1500):
        a = max(0, at - 2 * span); z = x[a:at + 1500].reshape(min(n, at + 1500) - a, -1, 3)[..., ::-1].astype(np.float32) / 255
        z = np.where(z <= .04045, z / 12.92, ((z + .055) / 1.055) ** 2.4)
        for name, y in (("light", z @ np.array([.2126, .7152, .0722], np.float32)), ("red", np.clip(z[..., 0] - z[..., 1:].max(-1), 0, 1))):
            t = turns(y, *(x.shape[1:3] if x.ndim == 4 else (H, W))); c = np.concatenate([np.zeros((1, t.shape[1]), np.int32), np.cumsum(t, 0)])
            for f in range(at - a, len(t)):
                k = (c[f + 1] - c[max(0, f + 1 - span)]) // 2; share = float((k > MOST).mean())
                if share >= AREA:
                    many = int(np.sort(k)[int(len(k) * (1 - AREA))]); q = next((q for q in out if q[4] == name and a + f - q[1] <= span), None)
                    if q: q[1], q[2], q[3] = a + f, max(q[2], many), max(q[3], share)
                    else: out.append([max(0, a + f - span), a + f, many, share, name])
    return out


def worst(y):
    """(flashes in the worst second, its last picture, share of the picture)"""
    t = turns(y); c = np.concatenate([np.zeros((1, t.shape[1]), np.int32), np.cumsum(t, 0)]); best = (0, 0, 0.)
    for f in range(len(t)):
        k = (c[f + 1] - c[max(0, f + 1 - FPS)]) // 2
        for many in range(int(k.max()), 0, -1):
            a = float((k >= many).mean())
            if a >= AREA:
                best = max(best, (many, f, a)); break
    return best


def test(film):
    x = pictures(film); light = x @ np.array([.2126, .7152, .0722], np.float32); red = np.clip(x[..., 0] - x[..., 1:].max(-1), 0, 1)
    return max((worst(z) + (name,) for name, z in (("light", light), ("red", red))), key=lambda q: q[0])


if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    bad = 0
    for film in sys.argv[1:]:
        many, f, a, name = test(film); bad += many > MOST
        print(f"{'TOO MUCH' if many > MOST else 'fine    '} {os.path.basename(film)}: at most {many} flashes ({name}) in the second before {f / FPS:.2f} s, over {a:.0%} of the picture", flush=True)
    raise SystemExit(bool(bad))
