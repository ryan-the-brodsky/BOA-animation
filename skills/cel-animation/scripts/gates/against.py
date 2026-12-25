"""What has the new print lost against the one before it? Nobody looks at every shot again because three were repaired. But a shared part was changed, a strip does not fit the one beside it, or a movement was
written over by the next one: then something stands still or jumps in a shot that nobody has touched. measured.py keeps every picture of the last two prints in small; here they are laid beside each other.

Tried on seven new versions of a film of 22 minutes and 344 shots: of 50 to 214 shots that had changed it named 2 to 17, among them all snaps that we then repaired. A difference may be meant. So it is a fault
only where nobody has changed the shot itself; where somebody has, it is a remark: was that wanted?"""
import numpy as np

from material import read
from measured import edges, kept
from printed import Film, result

SAME = .5                      # grey levels: below it two prints of a shot are the same, and only the packing differs
MOVED = 2., .4                 # a second in which something moved (mean of the field that changes most, 8 x 6 pixels of 64 x 36), and the part of it that is left when it stands still now. GUESS, few named in seven versions
LESS = 1., .7                  # the same for a whole shot
SNAP = 1.6, 2.2, .6            # a jump: so many grey levels over the whole picture, so many times the second strongest around it, and the last print had less than this part of it there


def steps(x):
    """(over the whole picture, in the field that changes most) for every picture against the one before it"""
    d = np.abs(np.diff(x.astype(np.int16), axis=0)).mean(3).astype(np.float32)
    n, h, w = d.shape
    if not n:
        return np.zeros(1), np.zeros(1)
    g = d[:, :h - h % 6, :w - w % 8].reshape(n, h // 6, 6, w // 8, 8).mean((2, 4)).max((1, 2))
    return np.r_[0, d.mean((1, 2))], np.r_[0, g]


def before(K):
    """What measured.py has kept of the print before this one, or None"""
    D = sorted((q for q in K.root.iterdir() if q.is_dir() and q.name != "shots" and q != K.d and (q / "shots.json").exists()), key=lambda q: -q.stat().st_mtime)
    return next((I for q in D if (I := read(q / "shots.json")) and all((K.root / "shots" / f).exists() for f in I["files"].values())), None)


def snaps(d, e):
    """Pictures of the new print at which something jumps that did not jump there before. d, e: steps of the old and the new one"""
    out = []
    for t in range(2, len(e) - 1):
        near = sorted((e[i] for i in range(max(1, t - 6), min(len(e), t + 7)) if i != t), reverse=True)
        was = d[max(1, t - 1):t + 2].max() if len(d) > 1 and t - 1 < len(d) else 0
        if e[t] > SNAP[0] and len(near) > 1 and e[t] > SNAP[1] * near[1] and was < SNAP[2] * e[t]:
            out.append(t)
    return sorted(out, key=lambda t: -e[t])


def stopped(p, q, fps):
    """[(first picture, seconds)] of what moved in the old print and stands still in the new one, second by second"""
    w, n = max(6, round(fps)), min(len(p), len(q))
    quiet = [i for i in range(1, n - w // 2, w) if p[i:i + w].mean() > MOVED[0] and q[i:i + w].mean() < MOVED[1] * p[i:i + w].mean()]
    out = []
    for i in quiet:
        if out and i == out[-1][0] + out[-1][1] * w:
            out[-1][1] += 1
        else:
            out.append([i, 1])
    return [(i, k) for i, k in out]


def lost(M, P):
    K = kept(M)
    now, was = K.measure(), before(K)
    if not was:                                                # the first print has nothing to be compared with
        return {}
    F, out, want = Film(M), {}, {p.key: p for p in P}
    for s, a, b in edges(M):
        if s not in want or s not in was["files"] or now["files"][s] == was["files"][s] or b - a < 6:
            continue
        (d, p), (e, q) = (steps(K.shot(I["files"][s], "small")["small"]) for I in (was, now))
        if len(p) == len(q) and np.abs(p - q).max() < SAME:
            continue
        made = was.get("prints", {}).get(s)                    # what the shot was made from at the last print. Of a film of which there is only the file nobody knows it
        say, see = [], []
        if J := snaps(d, e):
            say.append(f"something jumps at picture {J[0]} ({F.at(s, J[0])}){f', and at {len(J) - 1} more' if len(J) > 1 else ''}, where the last print went on")
            see += [(s, J[0] - 1), (s, J[0])]
        if Q := stopped(p, q, M.fps):
            say.append(f"nothing much moves for {sum(k for _, k in Q)} s from picture {Q[0][0]} on ({F.at(s, Q[0][0])}), where something moved in the last print")
            see += [(s, Q[0][0]), (s, Q[0][0] + round(Q[0][1] * M.fps / 2)), (s, Q[0][0] + round(Q[0][1] * M.fps) - 1)]
        elif len(p) == len(q) and p.mean() > LESS[0] and q.mean() < LESS[1] * p.mean():
            say.append(f"it moves less than in the last print, {100 * q.mean() / p.mean():.0f} % of it")
            see += [(s, (b - a) // 4), (s, (b - a) // 2), (s, 3 * (b - a) // 4)]
        if say:
            tail = "Nobody has changed this shot itself, so a shared part, a strip or a table has done it: find it, and look what else it has touched." if made == want[s].print else f"{'This shot was worked on. ' * bool(made)}Was that wanted? If not, bring it back."
            out[s] = result(2 if made == want[s].print else 1, f"Against the last print: {'; '.join(say)}. {tail}", F.look("lost", s, see[:5]), jumps=len(J), seconds=sum(k for _, k in Q), left_pct=round(100 * float(q.mean()) / max(.01, float(p.mean()))))
    return out
