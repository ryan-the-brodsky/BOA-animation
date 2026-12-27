#!/usr/bin/env python3
"""speech.py: from a recorded line to its sounds and to the mouths, as an animator writes a line into the sheet.

  speech.py align [A2 ...]    which sound is heard when                       -> FILM/sounds/voice/phones.json
  speech.py sheet A2 ...      the sheet of a line: picture, mouth, length, sound, word
  speech.py check             all lines in numbers (m b p shut, openings a syllable, begin and end, shortest mouth)

What it reads, in FILM/sounds/voice: A2.wav, and lines.json: {"A2": {"who": "A", "text": "But how do you do?", "seconds": 1.9, "words": [["But", .06, .21], ["how", .21, .40], ...]}}, the seconds in which each word begins and ends
(a transcription with word times knows them; recordings.py of the main skill cuts the takes). A line that nobody has recorded yet stands in script.md only and gets a likely length and a mumbling voice (cut.py, track.py).

1. SOUNDS. Every word becomes sounds with a pronouncing dictionary. A search over the recording (loudness, sharpness, nasal murmur, every 5 ms) finds the borders between them. The word times only guide it.
2. SHEET. One opening for each syllable, its size from the vowel, the stress and the loudness. Lips meet on m, b, p. A pause closes the mouth. No drawing is shorter than three pictures. The mouth comes a picture before the sound.
Loudness alone never decides: it opens the mouth twice in one long vowel and leaves it open on m, b, p.

The dictionary is that of Carnegie Mellon, free to use; it is not in this kit. One command brings it (4 MB): curl -L -o FILM/sounds/cmudict https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict
A name that is not in it: FILM/sounds/voice/say.json, {"mortimer": ["M AO1 R T AH0 M ER0"]}"""
import sys, os, re, json, wave, functools
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
import numpy as np
SOUNDS = where.film() + '/sounds'; VOICE = SOUNDS + '/voice'; PHONES = f'{VOICE}/phones.json'; FPS = 24; HOP = .005
VOWELS = 'AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW'.split()
#            loudness, sharpness, murmur, usual length in ms
KIND = dict(open=(.93, .22, .42, 125), close=(.82, .26, .55, 85), liquid=(.72, .20, .60, 60), nasal=(.62, .14, .88, 65), voiced=(.36, .25, .70, 50), stop=(.10, .45, .45, 70), hiss=(.52, .88, .12, 95), soft=(.40, .55, .40, 60), still=(.0, .40, .50, 0))
OF = {**{v: 'open' for v in 'AA AE AO AW AY EH EY OW OY AH'.split()}, **{v: 'close' for v in 'ER IH IY UH UW'.split()}, **{c: 'liquid' for c in 'L R W Y'.split()}, **{c: 'nasal' for c in 'M N NG'.split()}, **{c: 'voiced' for c in 'B D G'.split()},
      **{c: 'stop' for c in 'P T K'.split()}, **{c: 'hiss' for c in 'S Z SH ZH CH JH'.split()}, **{c: 'soft' for c in 'F V TH DH HH'.split()}}


@functools.lru_cache(1)
def book():
    F = [f for f in (os.environ.get('CMUDICT', ''), SOUNDS + '/cmudict', os.path.expanduser('~/nltk_data/corpora/cmudict/cmudict')) if os.path.exists(f)]; D = {}
    if not F: raise SystemExit('CANNOT RUN: there is no pronouncing dictionary. ' + __doc__[__doc__.index('One command brings it'):].split('\n')[0].replace('FILM', os.path.dirname(SOUNDS)))
    for l in open(F[0], encoding='latin-1'):
        p = l.split('#')[0].split()
        if len(p) > 1: D.setdefault(re.sub(r'\(\d+\)$', '', p[0]).lower(), []).append(' '.join(p[2:] if p[1].isdigit() else p[1:]))
    own = VOICE + '/say.json'; D.update(json.load(open(own, encoding='utf-8')) if os.path.exists(own) else {}); return D


@functools.lru_cache(1)
def lines(): f = f'{VOICE}/lines.json'; return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}


def say(word):
    """All pronunciations of a word, as lists of sounds."""
    s = re.sub("[^a-z']", '', word.lower().replace('’', "'")).strip("'"); B = book()
    for t in (s, s.replace("'", ''), s.rstrip('s').rstrip("'")):
        if t in B: return [p.split() for p in B[t]][:3]
    raise SystemExit(f'CANNOT RUN: nobody knows how to say {word!r}. Write it into {VOICE}/say.json: {{"{s}": ["M AO1 R ..."]}}')


@functools.lru_cache(64)
def heard(id):
    """Loudness, sharpness and murmur of the recording, every 5 ms, 0 to 1."""
    with wave.open(f'{VOICE}/{id}.wav') as f: r, c, w = f.getframerate(), f.getnchannels(), f.getsampwidth(); a = np.frombuffer(f.readframes(f.getnframes()), {2: np.int16, 4: np.int32}[w]).reshape(-1, c).mean(1) / float(2 ** (8 * w - 1))
    W, H = int(r * .022), int(r * HOP); a = np.concatenate([np.zeros(W // 2), a, np.zeros(W)]); n = (len(a) - W) // H; win = np.hanning(W)
    F = np.abs(np.fft.rfft(np.stack([a[i * H:i * H + W] for i in range(n)]) * win, axis=1)) ** 2; q = np.fft.rfftfreq(W, 1 / r); B = lambda lo, hi: F[:, (q >= lo) & (q < hi)].sum(1) + 1e-9; db = lambda x: 10 * np.log10(x)
    L = db(B(80, 9000)); top, low = np.percentile(L, 96), max(np.percentile(L, 3), np.percentile(L, 96) - 46); e = np.clip((L - low) / (top - low), 0, 1.05)
    s = np.clip((db(B(3500, 9500)) - db(B(150, 3000)) + 34) / 40, 0, 1); m = np.clip((db(B(100, 600)) - db(B(800, 3200)) + 6) / 30, 0, 1); return e, s, m


def align(id):
    """[[sound, begin, end, number of the word], ...] in seconds; pauses are left out."""
    L = lines()[id]; e, s, m = heard(id); N = len(e); X = np.stack([e, s, m], 1); sure = np.clip(e / .35, 0, 1); lift = np.stack([np.full(N, 5.0), 3.2 * sure, 1.6 * sure], 1)              # in near silence sharpness and murmur mean nothing
    cost = {k: np.concatenate([[0], np.cumsum((((X - np.array(v[:3])) ** 2) * lift).sum(1))]) for k, v in KIND.items()}; cost['still'] = np.concatenate([[0], np.cumsum(np.where(e < .12, .02, 1.2 * e + .25))])
    T = np.arange(N + 1) * HOP; D = np.full(N + 1, 1e9); D[0] = 0; back = []                                          # D[t]: cheapest way to have everything so far finished at t

    def step(D, kind, mean, begin=None, end=None, longest=90, shortest=5, optional=False):
        C = cost[kind]; A = D - C + (0 if begin is None else 260 * (T - begin) ** 2); R = np.full(N + 1, 1e9); P = np.zeros(N + 1, int)
        if optional: R, P = D.copy(), np.zeros(N + 1, int)
        for d in range(shortest, min(longest, N) + 1):
            c = A[:N + 1 - d] + (0 if not mean else 1.5 * np.log(d * HOP * 1000 / mean) ** 2); q = R[d:]; b = c + C[d:] < q; q[b] = (c + C[d:])[b]; P[d:][b] = d
        return (R if end is None else R + 160 * (T - end) ** 2), P

    for i, (w, a, b) in enumerate(L['words']):
        D, P = step(D, 'still', 0, longest=700, shortest=1, optional=True); back.append(('-', i, P)); tries = []
        for sounds in say(w):
            E, B = D, []
            for j, p in enumerate(sounds):
                q = p.rstrip('012'); k = OF[q]; stress = p[-1] in '12'; mean = KIND[k][3] * (1.25 if stress else .72 if q in VOWELS else 1) * (1.35 if j == len(sounds) - 1 and i + 1 < len(L['words']) and L['words'][i + 1][1] - b > .12 else 1)
                E, P = step(E, k, mean, begin=a if j == 0 else None, end=b if j == len(sounds) - 1 else None); B.append((p, i, P))
            tries.append((E.min(), len(tries), E, B))
        _, _, D, B = min(tries, key=lambda x: x[:2]); back += B
    D, P = step(D, 'still', 0, longest=900, shortest=1, optional=True); back.append(('-', len(L['words']), P)); t = N; out = []
    for p, i, P in reversed(back):
        d = int(P[t])
        if p != '-': out.append([p, round((t - d) * HOP, 3), round(t * HOP, 3), i])
        t -= d
    return out[::-1]


@functools.lru_cache(1)
def phones(): return json.load(open(PHONES))


# ---------------------------------------------------------------------------------------------------------------- the sheet
# How a Japanese animator writes a line: three mouths (shut, half, open), three pictures each, never less; the phrase begins on the half mouth a picture before the sound;
# lips meet on m, b, p, whatever else is written there; shut is common (30 to 40 % of a phrase); open and half change at most three or four times before a shut one, or the mouth looks stuck open and smears;
# at the end open, half, shut. A crew that had drawn separate consonant mouths on twos for English voices threw them away, because they flapped.
RULE = dict(lead=1.0, cell=(3, 4, 5, 6, 7, 8, 9, 10), extra=(0, .6, 1.2, 1.6, 1.9, 2.2, 2.5, 2.8), rest=6, shut=.10, run=(0, 0, 0, 0, 0, .6, 2.5))
SIZE = dict(AA=1.0, AE=1.0, AO=.95, AW=1.0, AY=1.0, AH=.82, EH=.80, EY=.76, ER=.55, IH=.50, IY=.52, OW=.92, OY=.92, UH=.50, UW=.45)
KINDS = dict(OW='o', OY='o', AO='o', UH='u', UW='u', W='u', IH='i', IY='i', EY='i', ER='u'); LIPS = {'M', 'B', 'P'}; TEETH = {'F', 'V'}; HISS = {'S', 'Z', 'SH', 'ZH', 'CH', 'JH'}
LIGHT = set("a an the of to and in is are was were at as for from that this it its it's he she his her him you your i my me we us our be been by but or than then do does did have has had not with on if i'm would should could can will".split())
OPEN = (0.0, .30, .62); RANK = dict(shut=0, small=1, pout=1, half=2, round=2.6, open=3, wide=4, laugh=3)


def loudest(id, a, b):
    e, _, _ = heard(id); x = e[int(a / HOP):max(int(a / HOP) + 1, int(b / HOP))]; return float(np.percentile(x, 80)) if len(x) else 0.0


def wanted(id, lead):
    """For every picture: how far open (0 to 1), how much it matters, which vowel, is it shouted; and the phrases (first, last picture)."""
    L = lines()[id]; P = phones()[id]; n = int(np.ceil(P[-1][2] * FPS)) + 8; want, care, kind, loud = np.full(n, .12), np.full(n, .30), [''] * n, np.zeros(n, bool); ph = [[P[0][1] * FPS - lead, None]]
    many = {}
    for p, a, b, i in P: many[i] = many.get(i, 0) + (p[-1].isdigit())
    for (p, a, b, i), nxt in zip(P, P[1:] + [None]):
        q = p.rstrip('012'); w = re.sub("[^A-Za-z']", '', L['words'][i][0]); shout = len(w) > 1 and w.isupper(); A, B = a * FPS - lead, b * FPS - lead
        if q in SIZE:
            strong = p[-1] == '1' or (many[i] == 1 and w.lower() not in LIGHT); k = 1.0 if strong else .88 if p[-1] == '2' else .62
            if w.lower() in LIGHT and not shout: k = min(k, .70)
            v, c, d = min(1.15, SIZE[q] * k * (.60 + .45 * loudest(id, a, b)) * (1.2 if shout else 1)), 3.2 if strong else 1.7, KINDS.get(q, 'a')
        elif q in LIPS: v, c, d = 0.0, 16.0, 'm'; A -= .3; B = max(B, A + 1.8)
        elif q in TEETH: v, c, d = .22, 1.0, 'f'
        elif q == 'W': v, c, d = .30, .9, 'u'
        elif q in HISS: v, c, d = (.42, 2.6, 'i') if B - A >= 4.5 else (.16, .40, 'i')          # a long s holds the teeth, one sound keeps one mouth
        else: v, c, d = .12, .30, ''
        for t in range(max(0, int(np.floor(A + .5))), min(n, max(int(np.floor(A + .5)) + 1, int(np.floor(B + .5))))):
            if d == 'm' or care[t] < 6: want[t], care[t], loud[t] = v, c, shout; kind[t] = d
        if nxt is None or (nxt[1] - b) * FPS >= RULE['rest']: ph[-1][1] = B; ph += [[nxt[1] * FPS - lead, None]] if nxt else []
    return want, care, kind, loud, ph, n


def written(want, care, first, last, beta, end):
    """The cheapest row of cells for one phrase: [(picture, length, 0 shut 1 half 2 open)]. Search over picture, mouth and the number of cells since the lips last met."""
    C = [np.concatenate([[0], np.cumsum(care * (want - o) ** 2)]) for o in OPEN]; cells, extra, run = RULE['cell'], RULE['extra'], RULE['run']; best = {(first, 0, 0, 0): (0.0, None)}
    todo = {first: [(first, 0, 0, 0)]}
    for t in range(first, end):
        for key in todo.pop(t, ()):
            c0 = best[key][0]; _, s, r, h = key          # h: how many openings in a row were only half ones
            for L, x in zip(cells, extra):
                if t + L > end: continue
                for z in (0, 1, 2):
                    if z == s and t > first: continue
                    if t == first and z == 0: continue
                    r2 = 0 if z == 0 else r + 1; h2 = 0 if z == 2 else min(4, h + 1) if (s, z) == (1, 0) and r == 1 else h; c = c0 + C[z][t + L] - C[z][t] + x * (.45 if z == 2 else 1.0) + run[min(r2, 6)] - (beta if z == 0 else 0) + (.10 if (s, z) == (0, 2) else 0) + (.35 if t == first and z == 2 else 0) + (.25 if (s, z) == (2, 0) and t + L >= last else 0) + (0, 0, .30, .55, .55)[h2] * (h2 != h)
                    k = (t + L, z, r2, h2)
                    if k not in best or c < best[k][0] - 1e-9:
                        if k not in best: todo.setdefault(t + L, []).append(k)
                        best[k] = (c, key)
    ends = [k for k in best if k[0] >= last - .5 and k[1] == 0] or [k for k in best if k[0] >= last - 3]; k = min(ends, key=lambda k: best[k][0] + .10 * abs(k[0] - last)); row = []
    while best[k][1] is not None: j = best[k][1]; row.append((j[0], k[0] - j[0], k[1])); k = j
    return row[::-1]


@functools.lru_cache(512)
def sheet(id, lead=RULE['lead'], shut=RULE['shut']):
    """[(picture, length, mouth, what is heard), ...] from the beginning of the recording: shut, half, pout (u, w), open, round (o), wide (shouted)."""
    want, care, kind, loud, phrases, n = wanted(id, lead); G = []
    for A, B in phrases:
        first, last = max(0, int(np.floor(A + .5))), int(np.floor(B + .5)); b = first                                   # a phrase that begins on m, b, p begins shut: the first opening comes after it
        while b < last and want[b] == 0 and care[b] > 6: b += 1
        end = min(n, last + 7); row = []
        for beta in np.arange(0, 1.9, .1):
            row = written(want, care, b, last, beta, end); inside = [c for c in row if c[0] + c[1] <= last + 1]; k = sum(l for _, l, z in inside if z == 0) / max(1, sum(l for _, l, z in inside))
            if k >= shut - .03 or len(row) < 4: break
        G += row
    S = [[0, G[0][0], 'shut', '']] if G[0][0] else []
    for t, l, z in G:
        if S and S[-1][0] + S[-1][1] < t: S.append([S[-1][0] + S[-1][1], t - S[-1][0] - S[-1][1], 'shut', ''])
        x = kind[t:t + l]; w = [care[t + i] * (k not in ('', 'm')) for i, k in enumerate(x)]; k = x[int(np.argmax(w))] if any(w) else ''; name = 'shut' if z == 0 else ('pout' if k in 'ou' and k else 'half') if z == 1 else 'wide' if loud[t:t + l].any() and want[t:t + l].max() > .95 else 'round' if k == 'o' else 'open'
        S.append([t, l, name, ''.join(k)])
    out = []
    for r in S:
        if out and out[-1][2] == r[2] == 'shut': out[-1][1] += r[1]
        else: out.append(list(r))
    if out[-1][2] != 'shut': out.append([out[-1][0] + out[-1][1], 3, 'shut', ''])
    return tuple(tuple(r) for r in out)


def digits(S): return ' '.join(str(dict(shut=1, half=2, pout=2, small=2).get(k, 3)) + ('' if l == 3 else f'({l})') for _, l, k, _ in S)


def numbers(id, S=None, lead=RULE['lead']):
    """Is it good? m b p shut, share of shut mouths, openings against syllables, loudness, begin and end, shortest mouth."""
    S = S or sheet(id); n = S[-1][0] + S[-1][1]; m = np.zeros(n); e, _, _ = heard(id); H = dict(shut=0, small=16, pout=22, half=30, round=56, open=62, wide=112, laugh=80); P = phones()[id]
    for r in S: m[r[0]:r[0] + r[1]] = H.get(r[2], 30)
    deaf = [m[max(0, int(round(a * FPS - lead))):max(1, int(round(b * FPS - lead)) + 1)].max(initial=0) == 0 for p, a, b, i in P if p[-1] == '1']; seal = [m[max(0, int(round(a * FPS - lead)) - 1):max(1, int(round(b * FPS - lead)) + 1)].min(initial=9) == 0 for p, a, b, i in P if p in LIPS]; E = np.array([e[int(t / FPS / HOP):max(int(t / FPS / HOP) + 1, int((t + 1) / FPS / HOP))].mean() if int(t / FPS / HOP) < len(e) else 0 for t in range(n)])
    _, _, _, _, ph, _ = wanted(id, lead); inside = np.zeros(n, bool)
    for a, b in ph: inside[max(0, int(a + .5)):int(b + .5)] = True
    h = [H.get(r[2], 30) for r in S]; peaks = sum(1 for a, b, c in zip([0] + h, h, h[1:] + [0]) if b > a and b > c); run, longest = 0, 0
    for r in S: run = 0 if r[2] == 'shut' else run + 1; longest = max(longest, run)
    return dict(seal=(sum(seal), len(seal)), deaf=(sum(deaf), len(deaf)), shut=float((m[inside] == 0).mean()), half=float(((m[inside] > 0) & (m[inside] < 45)).mean()), open=float((m[inside] >= 45).mean()), peaks=peaks, syllables=sum(p[-1].isdigit() for p, *_ in P), corr=float(np.corrcoef(m, E)[0, 1]), first=next(r[0] for r in S if r[2] != 'shut') - P[0][1] * FPS, last=S[-1][0] - P[-1][2] * FPS,
                holds=[r[1] for r in S[1:-1]], seconds=inside.sum() / FPS, run=longest)


def report(N, title):
    from collections import Counter
    H = np.array([h for x in N for h in x['holds']]); a, b = (sum(x['seal'][k] for x in N) for k in (0, 1)); w = np.array([x['seconds'] for x in N]); av = lambda k: float((np.array([x[k] for x in N]) * w).sum() / w.sum())
    print(f"{title}: m b p shut {100 * a / b:.0f} % of {b} | stressed vowels through shut lips {sum(x['deaf'][0] for x in N)} of {sum(x['deaf'][1] for x in N)} | shut {100 * av('shut'):.0f} half {100 * av('half'):.0f} open {100 * av('open'):.0f} % | longest row without a shut mouth: {np.median([x['run'] for x in N]):.0f} cells, at most {max(x['run'] for x in N)} | openings a syllable {sum(x['peaks'] for x in N) / sum(x['syllables'] for x in N):.2f} | with loudness {av('corr'):.2f} | begins {np.mean([x['first'] for x in N]):+.1f}, ends {np.mean([x['last'] for x in N]):+.1f} pictures | {len(H) / w.sum():.1f} changes a second | lengths", {int(k): f'{100 * v / len(H):.0f}' for k, v in sorted(Counter(np.minimum(H, 9)).items())})


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in ('align', 'sheet', 'check'): sys.exit(print(__doc__) or 2)
    cmd, ids = sys.argv[1], sys.argv[2:]
    if cmd == 'align':
        old = json.load(open(PHONES)) if os.path.exists(PHONES) and ids else {}
        for i in ids or lines(): old[i] = align(i)
        json.dump(old, open(PHONES + '.new', 'w')); os.replace(PHONES + '.new', PHONES); print(len(old), 'lines,', sum(map(len, old.values())), 'sounds')
    elif cmd == 'sheet':
        for i in ids: print(i, lines()[i]['text']); print('  ', digits(sheet(i))); print('  ', '  '.join(f"{t}:{k}" + (f' x{l}' if l != 3 else '') for t, l, k, _ in sheet(i)))
    elif cmd == 'check': report([numbers(i) for i in ids or lines()], 'sheet')
