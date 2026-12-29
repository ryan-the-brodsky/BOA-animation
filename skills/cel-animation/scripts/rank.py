#!/usr/bin/env python3
"""Which shots of this film are the weakest? One picture of every shot, judged in blind pairs: "which of the two is the better picture?" Between the first rough cut and the orders for the second round of repairs, because the next hour of drawing belongs to the
shot that loses against all others. Whoever looks for faults in people walks past a badly painted room; a ranking does not. A round of the line makes it by itself as soon as the film is printed (line.py round), within the tokens of the round.

    rank.py FILM                 the last ranking, weakest first
    rank.py make FILM [again]    takes the pictures out of the print, makes the pairs and the pages, says how many tokens that will be. again: also if there is a ranking already
    rank.py run  FILM [WORDS]    starts the lookers and works out the order. WORDS: rank_model=opus rank_effort=low at_once=5, or in about.json, "checkers". rank_by=judges, or the name of one: the judges of critics.json look instead (critics.Judges, any maker, the
                                 next one takes over when an allowance is used up); so do they by themselves where there is no Claude Code. Neither? It prints the pages for helpers of your own

The measure: the best few shots of an earlier film lie among the pairs, and nobody is told so. It is found by itself in the folder beside this one, or named in about.json (or once for a series in the line.json above): "measure": "../first-film"; "no, and why" there: none.
A film that has a ranking keeps its best shots for the next one: FILM/out/line/rank/best. No picture of anybody else is ever needed.
What it says is a hint: line.py verdict FILM weakest SHOT yes|small|no. After a yes it goes into the orders. Ends with 0 = OK, 1 = LOOK, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import math
import random
import re
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import sharp
import swarm
from material import Material, Wrong, card, decided, read, sha, write

GATE = "weakest"
LEAST, LOOKS, FEWER = 8, 4, 2                                  # shots of a film that can be ranked; how often each is seen, and at least, if the tokens do not reach further
WIDE, PAIRS, BEST = 640, 12, 5                                 # points of a picture for a looker; pairs on one page; shots that are kept as the measure for the next film
WHEN = .3, .8                                                  # the moment of a shot, by lot between these parts of it, and the same one in every ranking
CHANGED = .33                                                  # so much of the film is new since the last ranking: then the line makes another one
SHOWN, LOST = (3, 8), .6                                       # at least and at most so many are named, a tenth of the film; whoever has lost fewer of the pairs than this is not
CHANCE = " It was seen fewer times than usual, and a fifth of such an order is chance: look at it beside two others before anybody spends an hour on it."
SAME = 3, .6                                                   # so many shots of one place among the weakest quarter, and so much of all its shots: then the place is the cause
KINDS = {"people": "drawing", "place": "place", "picture": "plan"}      # what costs the weaker one most, and the station at which that is repaired
ASK = """# Two pictures, one question

Each card shows two pictures, A on the left and B on the right, out of drawn films. They belong to different moments and have nothing else to do with each other. Nobody tells you who drew them.
**Which of the two is the better picture?** Judge what a chief animation director judges: weight and anatomy of the people, heads, faces, hands, cloth; how sure the line is; the shape of the shade; the painted ground and its perspective; whether people and ground sit in one picture under one light; where the eye goes. A simple picture that is drawn surely stands above a rich one with mistakes. A picture without people is judged by its ground.
Leave out: how dark the scene is, letters, black bars, what the story may be, what you like.

Open all cards in one single turn. Then write this one JSON object with the Write tool into {file}, one entry for each card:
{{"1": ["B", 2, "people", "the hand on the table is a mitten without a thumb"]}}
The better one, A or B; how sure you are, 1 to 3; what costs the WEAKER one most: people, place (ground, room, things, light) or picture (staging, where people stand, empty); and what that is, plainly, in at most 14 words: what one sees, not what one should do.
Then reply with one line: how many cards.

## The cards
{cards}
"""


def folder(M):
    d = M.out / "rank"
    for x in ("tasks", "answers", "cards", "stills"):
        (d / x).mkdir(parents=True, exist_ok=True)
    return d


def book(M):
    return read(M.out / "rank" / "book.json") or {}


def prints(M):
    return {p.key: p.print for p in M.pieces("shot")}


def measure(M):
    """[pictures] of the best shots of an earlier film: the one that is named, else the newest beside this one. And its name."""
    said, f = decided(M.home, "measure")
    if isinstance(said, str) and re.match(r"\s*no\b", said, re.I):
        return [], ""
    D = [f.parent / Path(said).expanduser()] if isinstance(said, str) and said.strip() else sorted((q for q in M.home.parent.iterdir() if q.is_dir() and q != M.home), key=lambda q: -(q / "out/line/rank/best").stat().st_mtime if (q / "out/line/rank/best").is_dir() else 0)
    for d in D:
        if P := sorted((d / "out" / "line" / "rank" / "best").glob("*.jpg"))[:BEST]:
            return P, d.name
    if isinstance(said, str) and said.strip():
        raise Wrong(f"about.json, \"measure\": {said!r} has no ranking whose best shots were kept (out/line/rank/best). First: rank.py make and run there")
    return [], ""


def due(M):
    """Is it time for a ranking? The film is printed, it has shots enough, and a third of it was never ranked as it is now, or the tokens did not reach for all of it the last time."""
    import line
    S = M.shots()
    if len(S) < LEAST or line.printed(M) is None:
        return False
    now, B = prints(M), book(M)
    seen = B.get("seen", {})
    return bool(set(B.get("left", ())) & set(now)) or sum(seen.get(s["shot"]) != now[s["shot"]] for s in S) >= CHANGED * len(S)


def stills(M, d):
    """One picture of every shot out of the print, always the same moment of it. {shot: file}"""
    import cv2
    import filmcheck
    import line
    film, out = line.printed(M), {}
    if film is None:
        raise Wrong(f"there is no print of the whole film. First: night.py print {M.home}")
    at = {s["shot"]: s["first"] + min(s["n"] - 1, int(random.Random(sha(M.home.name, s["shot"])).uniform(*WHEN) * s["n"])) for s in M.shots() if line.shown(M, s["shot"])}
    P = filmcheck.Source(film).grab(sorted(at.values()), WIDE)
    for s, f in at.items():
        if (a := P.get(f)) is not None and a.std() > 5:        # black, or a fade
            out[s] = d / "stills" / f"{s}.jpg"
            cv2.imwrite(str(out[s]), a, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return out


def pairs(names, others, alike, looks, seed):
    """Everybody meets `looks` different ones, by lot, and nobody one that shows the same (alike). others: the measure, which meets our shots only."""
    r, out, met = random.Random(seed), [], set()
    for _ in range(looks):
        L = [*names, *others]
        for _ in range(400):
            r.shuffle(L)
            P = [tuple(L[i:i + 2]) for i in range(0, len(L) - 1, 2)]
            bad = sum(frozenset(p) in met or p[0] in others and p[1] in others or alike(*p) for p in P)
            if not bad:
                break
        for p in P:
            if frozenset(p) not in met and not (p[0] in others and p[1] in others):
                met.add(frozenset(p))
                out.append(p)
    return out


def make(M, tokens=None, again=False):
    """-> how many pages. tokens: at most so many. Then everybody is seen less often, but twice at least; and if that is still too much, those come first that nobody has ranked yet and that stand longest."""
    import cv2
    d, now = folder(M), prints(M)
    if not again and book(M).get("order") and not due(M):
        print("OK there is a ranking of the film as it is now: rank.py FILM. Another one: rank.py make FILM again")
        return 0
    P = stills(M, d)
    if len(P) < LEAST:
        raise Wrong(f"{len(P)} shots can be seen in the print, and a ranking needs {LEAST}")
    best, whose = measure(M)
    files = {**P, **{f"measure {i}": f for i, f in enumerate(best, 1)}}
    S = {s["shot"]: s for s in M.shots()}
    view = lambda n: (S[n]["place"], S[n]["setup"]) if n in S else n
    alike = lambda a, b: view(a) == view(b) and view(a) != (None, None) and bool(view(a)[1])
    first = cv2.imread(str(next(iter(P.values()))))
    each = (2 * first.shape[1] + 42) * (first.shape[0] + 58) // 750 + 60
    more = 3 if M.made or M.limbs_known() else 1               # what controls() lays between them
    price = lambda n: round(1.05 * (math.ceil(n / PAIRS) * (swarm.SMALL + 700) + (n + more * (n >= sharp.LEAST)) * each), -3)
    looks = next((k for k in range(LOOKS, FEWER - 1, -1) if tokens is None or price(k * len(files) / 2) <= tokens), 0)
    whole, seen = len(P), book(M).get("seen", {})
    if not looks:
        looks, L = FEWER, sorted(P, key=lambda s: (seen.get(s) == now[s], -S[s]["n"]))
        n = next((n for n in range(whole, 0, -1) if price(FEWER * (n + len(best)) / 2) <= tokens), 0)
        if n < LEAST:
            print(f"   the ranking of the shots waits: it needs about {price(FEWER * (LEAST + len(best)) / 2):,.0f} tokens at least, and {tokens:,} are left in this round")
            return 0
        P = {s: P[s] for s in sorted(L[:n])}
        files = {n: f for n, f in files.items() if n in P or n.startswith("measure ")}
    L = pairs(list(P), [n for n in files if n not in P], alike, looks, sha(M.home.name, sorted(now.items()), time.time() if again else 0))
    for f in [*(d / "tasks").glob("*.md"), *(d / "answers").glob("*.json"), *(d / "cards").glob("*.jpg")]:
        f.unlink()
    pages, held = {}, {}
    C = controls(M, d, P, S, first, sha(M.home.name, len(L), time.time() if again else 0)) if len(L) >= sharp.LEAST else []
    for k in range(0, len(L), PAIRS):
        name, T = f"rank-{k // PAIRS + 1}", []
        for i, (a, b) in enumerate(L[k:k + PAIRS], 1):
            f = card(d / "cards" / f"{sha(name, i)[:8]}.jpg", [cv2.imread(str(files[x])) for x in (a, b)], letters=["A", "B"], tall=first.shape[0])      # a name that says nothing
            T.append(f"- {i}: {f}")
        held[name] = C[k // PAIRS::math.ceil(len(L) / PAIRS)]  # spread over the pages
        T += [f"- {len(T) + n}: {f}" for n, (_, _, f) in enumerate(held[name], 1)]
        (d / "tasks" / f"{name}.md").write_text(ASK.format(file=d / "answers" / f"{name}.json", cards="\n".join(T)), encoding="utf-8")
        pages[name] = L[k:k + PAIRS]
    write(d / "book.json", {**book(M), "asked": {"pages": pages, "controls": held, "prints": {s: now[s] for s in P}, "measure": whose, "looks": looks, "left": [s for s in now if s not in P and s not in seen] if len(P) < whole else [], "stills": {n: str(f) for n, f in files.items()}}}, indent=0)
    print(f"OK {len(P)} {f'of {whole} ' if len(P) < whole else ''}shots{f' and the {len(best)} best of {whose}' if best else ''}, {len(L)} pairs on {len(pages)} pages, everybody is seen {looks} times. About {price(len(L)):,.0f} tokens")
    return len(pages)


def controls(M, d, P, S, first, seed):
    """[(what it is, the one that should win, card)]: one picture beside itself, and one or two beside the same picture with a planted fault (sharp.py). Only a film that knows its arms can have the second kind."""
    import cv2
    dice, out, L = random.Random(seed), [], sorted(P)
    dice.shuffle(L)

    def add(truth, good, other):
        turn = truth != "same" and dice.random() < .5
        f = card(d / "cards" / f"{sha('control', seed, len(out))[:8]}.jpg", [other, good] if turn else [good, other], letters=["A", "B"], tall=first.shape[0])
        out.append([truth, "B" if turn else "A", str(f)])
    im = cv2.imread(str(P[L[0]]))
    add("same", im, im)
    if M.made or M.limbs_known():
        for s in L[1:7]:
            if len(out) > 2:
                break
            im, f = cv2.imread(str(P[s])), min(S[s]["n"] - 1, int(random.Random(sha(M.home.name, s)).uniform(*WHEN) * S[s]["n"]))
            try:
                Q = M.people(s, f)
            except Exception:                                  # a drawing at which somebody is at work: then without this one
                continue
            k = im.shape[1] / 1920
            for q in Q.values():
                a = {n: {j: v and [v[0] * k, v[1] * k] for j, v in p.items()} if isinstance(p, dict) else [p[0] * k, p[1] * k] if isinstance(p, (list, tuple)) else None for n, p in (q.get("joints") or {}).items() if n in ("chin", "hair_top", "left", "right")}
                if side := next((w for w in ("left", "right") if sharp.can(a, w, im.shape[1], im.shape[0])), None):
                    add("sleeve", im, sharp.plant(im, a, side, "sleeve"))
                    break
    return out


def strengths(results):
    """{name: how strong}, from who has won against whom: the one order that makes these results likeliest, held a little towards the middle, because four looks are few"""
    import numpy as np
    N = sorted({x for r in results for x in r[:2]})
    at, v = {n: i for i, n in enumerate(N)}, np.zeros(len(N))
    W, L, k = (np.array(q) for q in ([at[r[0]] for r in results], [at[r[1]] for r in results], [(.6, 1., 1.4)[r[2] - 1] for r in results]))
    for _ in range(400):
        p = k / (1 + np.exp(v[W] - v[L]))
        g = np.bincount(W, p, len(N)) - np.bincount(L, p, len(N)) - .35 * v
        v += .35 * g
    return {n: float(v[i]) for n, i in at.items()}


def take(M):
    """The answers -> the order of the film, a sheet of it, the best shots for the next film, and the hints of the line. False: too few answers."""
    import cv2
    d, B = folder(M), book(M)
    if not (Q := B.get("asked")):
        return False
    R, why, all_ = [], {}, 0
    for page, L in Q["pages"].items():
        A = read(d / "answers" / f"{page}.json") or {}
        for i, (a, b) in enumerate(L, 1):
            all_ += 1
            q = A.get(str(i)) if isinstance(A, dict) else None
            if not (isinstance(q, list) and len(q) > 3 and str(q[0]).strip().upper()[:1] in ("A", "B")):
                continue
            won, lost = (a, b) if str(q[0]).strip().upper()[0] == "A" else (b, a)
            sure = int(q[1]) if str(q[1]) in ("1", "2", "3") else 1
            R.append((won, lost, sure))
            why.setdefault(lost, []).append((sure, q[2] if q[2] in KINDS else "people", " ".join(str(q[3]).split())[:140]))
    q = dict(planted=0, found=0, twins=0, same=0)              # a looker who is sure that one of two identical pictures is better is guessing elsewhere too
    for page, C in Q.get("controls", {}).items():
        A = read(d / "answers" / f"{page}.json") or {}
        for i, (truth, right, _) in enumerate(C, len(Q["pages"][page]) + 1):
            if isinstance(a := A.get(str(i)) if isinstance(A, dict) else None, list) and len(a) > 1 and str(a[0]).strip():
                one, two = ("twins", "same") if truth == "same" else ("planted", "found")
                q[one] += 1
                q[two] += str(a[1]).strip() == "1" if truth == "same" else str(a[0]).strip().upper()[0] == right
    write(d / "sharp.json", q)
    if say := sharp.told(q):
        print(f"   {say}")
    if len(R) < .7 * all_:
        print(f"   only {len(R)} of {all_} pairs have an answer: no ranking. rank.py run {M.home}")
        return False
    V = strengths(R)
    ours = sorted((n for n in V if n in Q["prints"]), key=V.get)
    lost, seen = Counter(r[1] for r in R), Counter(x for r in R for x in r[:2])
    other = [r for r in R if (r[0] in Q["prints"]) != (r[1] in Q["prints"])]
    B = {"when": time.strftime("%Y-%m-%d %H:%M"), "order": [[n, round(V[n], 2), lost[n], seen[n]] for n in ours], "why": {n: sorted(L, key=lambda q: -q[0]) for n, L in why.items() if n in Q["prints"]}, "prints": Q["prints"], "seen": {**B.get("seen", {}), **Q["prints"]}, "measure": Q["measure"], "left": Q["left"],
         "against": [sum(r[0] in Q["prints"] for r in other), len(other)], "stills": {n: Q["stills"][n] for n in ours}}
    shutil.rmtree(d / "best", ignore_errors=True)
    (d / "best").mkdir()
    for i, n in enumerate(ours[::-1][:BEST], 1):
        shutil.copy(Q["stills"][n], d / "best" / f"{i}.jpg")
    P = [cv2.resize(cv2.imread(Q["stills"][n]), (384, 216), interpolation=cv2.INTER_AREA) for n in ours]
    card(d / "sheet.jpg", P, across=5, letters=[f"{n}  lost {lost[n]} of {seen[n]}" for n in ours], gap=8)
    write(d / "book.json", B, indent=0)
    enter(M, B)
    return True


def causes(M, B):
    """[(place, its shots among the weakest quarter, all its shots)]: one badly painted room made four shots the weakest of a film, and nobody had seen it, because everybody was looking for faults in people"""
    O, out = [q[0] for q in B["order"]], []
    weak, room = set(O[:max(SAME[0], round(len(O) / 4))]), {s["shot"]: s["room"] for s in M.shots()}
    for r in dict.fromkeys(room[n] for n in O if room.get(n)):
        mine = [n for n in O if room.get(n) == r]
        if len(low := [n for n in mine if n in weak]) >= SAME[0] and len(low) >= SAME[1] * len(mine) and len(mine) < len(O):
            out.append((r, low, mine))
    return out


def enter(M, B):
    """The results as those of any other gate: the weakest are hints, and a place that drags all its shots down is one of its own"""
    now, N, rows = B["prints"], len(B["order"]), {}
    row = lambda weight, say, shots, **more: {"weight": weight, "say": say, "numbers": {}, "picture": "", "back": "drawing", "print": sha({s: now[s] for s in shots}), "shots": shots, "by": "blind pairs", **more}
    named = min(max(round(N / 10), SHOWN[0]), SHOWN[1])
    for i, (n, v, lost, seen) in enumerate(B["order"]):
        W = B["why"].get(n, [])
        bad = i < named and lost >= LOST * seen
        kind = Counter(q[1] for q in W).most_common(1)[0][0] if W else "people"
        rows[n] = row(int(bad), f"Shot {n} is number {i + 1} from the bottom of {N}: it lost {lost} of {seen} blind pairs. What cost it most: {'; '.join(dict.fromkeys(q[2] for q in W[:3]))}.{CHANCE if seen < LOOKS else ''}" if bad else "", [n], back=KINDS[kind], picture=B["stills"][n] if bad else "", numbers={"lost": lost, "of": seen})
    for r, low, mine in causes(M, B):
        rows[f"place-{r}"] = row(1, f"{len(low)} of the {len(mine)} shots that play in {r} are among the weakest quarter of the film ({', '.join(low)}): so look at the place first and not at the people. Paint it anew once, and all of them rise.", low, back="place", picture=str(folder(M) / "sheet.jpg"))
    old = read(M.out / "gates" / f"{GATE}.json") or {}         # of a long film that was ranked in parts
    write(M.out / "gates" / f"{GATE}.json", {**{k: r for k, r in old.items() if k not in rows and not k.startswith("place-") and not set(r["shots"]) & set(now)}, **rows}, indent=0)


def run(M, W=()):
    d = folder(M)
    s = swarm.settings(M.home, list(W))[0]
    L = [f.stem for f in (d / "tasks").glob("*.md")]
    if not L:
        raise Wrong(f"there is no page yet: rank.py make {M.home}")
    if judges(M, d, L, s):
        return take(M)
    s = {**s, "readers": {n: {"model": s["rank_model"], "effort": s["rank_effort"]} for n in L}}
    swarm.run(d, s)
    return take(M)


def judges(M, d, pages, s):
    """The same pages for the judges of critics.json, if the film says so or there is nobody else. A choice between two pictures has no scale, so several of them may share the pages. False: the swarm looks"""
    f = next((q / "critics.json" for q in (M.home, *M.home.parents) if (q / "critics.json").is_file()), None)
    if s["rank_by"] == "swarm" and (shutil.which("claude") or f is None):
        return False
    if f is None:
        raise Wrong("rank_by wants the judges of a critics.json, and there is none in this folder or above it: reading.py critics init")
    from concurrent.futures import ThreadPoolExecutor

    import critics
    J = critics.Judges(f, None if s["rank_by"] in ("swarm", "judges") else s["rank_by"])

    def one(n):
        if read(d / "answers" / f"{n}.json") is not None:
            return True
        t = (d / "tasks" / f"{n}.md").read_text(encoding="utf-8")
        cards_, at = re.findall(r"^- \d+: (\S.*\.jpg)$", t, re.M), d / "asked" / n
        t = re.sub(r"Open all cards in one single turn\. Then write this one JSON object .*?, one entry for each card:", "Card 1 is the first picture, card 2 the second, and so on. Answer with this one JSON object and nothing else, one entry for each card:", t.partition("## The cards")[0], flags=re.S)
        while c := J.now():
            (at / c["name"]).mkdir(parents=True, exist_ok=True)
            a, why = J.ask(c, at / c["name"], t.replace("Then reply with one line: how many cards.", ""), cards_)
            if a is not None:
                write(d / "answers" / f"{n}.json", a, indent=0)
                return True
            if why != "no quota":
                print(f"   {n}: NO ANSWER. {why[:200]}", flush=True)
                return False
        return False
    c = J.now()
    print(f"   {len(pages)} pages go to {c['name']} ({c['maker']})" if c else "   nobody of critics.json can be asked", flush=True)
    with ThreadPoolExecutor(max(1, (c or {}).get("at_once", 2))) as pool:
        list(pool.map(one, pages))
    for w in J.out.values():
        print("   " + w)
    return True


def in_a_round(M, W, left):
    """What line.py round calls: is it time, and do the tokens reach? Then everything in one go."""
    if not swarm.ROUNDS[swarm.settings(M.home, list(W))[0]["level"]] or not due(M):
        return False
    try:
        return bool(make(M, left)) and run(M, W)
    except (Wrong, swarm.Wrong) as e:
        print(f"   no ranking of the shots: {e}")
        return False


def state(M):
    """For the report of the line"""
    B = book(M)
    if not B.get("order"):
        return []
    import critics
    now = prints(M)
    new = sum(B["prints"].get(s) != p for s, p in now.items())
    put = critics.put_together([q[2] for L in B["why"].values() for q in L])
    return [f"The shots were ranked in blind pairs on {B['when']}. The weakest: {', '.join(q[0] for q in B['order'][:6])}." + (f" Against the best of {B['measure']} they won {B['against'][0]} of {B['against'][1]} pairs." if B["against"][1] else " No earlier film lay among them, so this says nothing about how good the film is.") + (f" {new} shots have changed since." if new else ""), *([put] if put else [])]


def sums(M):
    """For worth.py, in the words of viewers.sums"""
    B, S = book(M), read(M.out / "rank" / "spent.json") or {}
    R = read(M.out / "gates" / f"{GATE}.json") or {}
    return dict(looked=len(B.get("order", ())), named=sum(r["weight"] > 0 for r in R.values()), waits=0, tokens=sum(q["tokens"] for q in S.values()), lost=0)


def show(M):
    B = book(M)
    if not B.get("order"):
        raise Wrong(f"nobody has ranked the shots of this film: rank.py make {M.home}, then run" + (". Pages wait for an answer: run" if B.get("asked") else ""))
    print("\n".join(state(M)))
    for i, (n, v, lost, seen) in enumerate(B["order"], 1):
        print(f"  {i:3}  {n:8} lost {lost} of {seen}   " + "; ".join(dict.fromkeys(q[2] for q in B["why"].get(n, [])[:2])))
    for r, low, mine in causes(M, B):
        print(f"LOOK {len(low)} of the {len(mine)} shots in {r} are among the weakest quarter: look at the place first")
    print(f"All of them on one sheet, the weakest first: {M.out / 'rank' / 'sheet.jpg'}")
    return 0


def main(W):
    if not W or W[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if W[0] == "make" and len(W) in (2, 3):
        make(Material(W[1]), again=W[2:] == ["again"])
        return 0
    if W[0] == "run" and len(W) > 1:
        M = Material(W[1])
        return show(M) if run(M, W[2:]) else 1
    if len(W) == 1:
        return show(Material(W[0]))
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (Wrong, swarm.Wrong) as e:
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
