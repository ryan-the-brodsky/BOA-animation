#!/usr/bin/env python3
"""heard.py: does one really hear the noises that lie under the film? (An outside viewer who listens said about one film: "A horse pulls a wooden carriage across an open stone city square for over five seconds with no sound of hooves, harness, or rolling wheels". The hooves lay in the mix, at their place, and nobody could hear them:
all noises lay 15 to 25 dB below the voices, every one of them right in relation to the others.)

  heard.py              every noise that is lost, and how many dB more would bring it out; ends with 1 if there is one       heard.py all: every noise       heard.py proof
  noises(v, talk)       all noises for the mix, each lifted to where one hears it; sound.py and mix.py take them from here
  check()               for the whole film: gate.py film

A noise is one of three kinds, and says so in effects.json, "kind" (mix.py). The mix brings the quiet ones up more than the loud ones, so that their order stays:
  act     something that happens in the picture (a step, a glass, a door): three fifths of the way to 11 dB below the voices
  main    the one thing that this shot is about (hooves under a cab, a crash): to 8 dB below the voices
  far     a room, wind, whatever lies behind the picture: stays where it is, but never above 9 dB below the voices, or the wind covers everything
Then every noise is held against everything else that sounds at that moment, in 21 bands of the ear:
  clear   share of its own loud moments (within 12 dB of its loudest) in which at least BANDS bands stand above all the rest
  loud    its loudest quarter of a second, in dB against the voices of the film
Lost is an act that is not clear, or softer than ACT; a main thing that is not clear, or softer than MAIN; something far of which one hears nothing at all. A room is not asked. Cure: more "gain", another place than under a word, or another noise.
No program hears whether it sounds good."""
import hashlib, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import numpy as np
BANDS, CLEAR, FAINT, ACT, MAIN, R = 2, .20, .05, -19., -10., 48000   # bands of 21; share of its loud moments, and of something far; dB against the voices
HOP, WIN, EDGES = 1200, 2400, 100 * 2 ** (np.arange(22) / 3)      # 25 and 50 ms; third octaves from 100 Hz to 12.8 kHz


def kind(e): return e.get('kind') or ('far' if 'until' in e or 'room' in e else 'act')


def voices():
    """The voices as they lie in the mix, and where somebody speaks"""
    import sound as SO; v, talk = SO.voices(); return SO.up(v, -17), talk


def height(v): w = v[np.abs(v).max(1) > .01]; return 10 * np.log10((w ** 2).mean()) if len(w) else -20.      # how loud the voices are; in a film without words, as if there were some
def level(a, ref): w = min(R // 4, len(a)); s = np.convolve((a ** 2).mean(1), np.ones(w) / w, 'valid'); return float(10 * np.log10(s.max() + 1e-12) - ref)


def lift(e, a, ref):
    """So many dB the mix brings a noise up, or down"""
    x = level(a, ref); return {'main': max(0., -8. - x), 'far': min(0., -9. - x), 'act': max(0., .6 * (-11. - x))}[kind(e)]


def each(v, talk):
    """Every noise as it lies in the mix: under somebody who speaks 3 dB lower, and lifted -> [(its row, where it begins, its sound)]"""
    import mix as FX, sound as SO; g, ref = SO.duck(talk, 3.0) * 10 ** (-3 / 20), height(v); return [(e, i, a * 10 ** (lift(e, a, ref) / 20)) for e, i, a in ((e, i, a * g[i:i + len(a)]) for e, i, a in FX.each()) if len(a) > 480]


def noises(v, talk):
    out = np.zeros_like(v)
    for _, i, a in each(v, talk): out[i:i + len(a)] += a
    return out


def bands(x):
    """Energy of a sound in the bands: (moments, bands)"""
    x = x.mean(1); x = np.pad(x, (0, max(0, WIN - len(x)))); n = 1 + (len(x) - WIN) // HOP; P = np.abs(np.fft.rfft(np.stack([x[k * HOP:k * HOP + WIN] for k in range(n)]) * np.hanning(WIN), axis=1)) ** 2; f = np.fft.rfftfreq(WIN, 1 / R); return np.stack([P[:, (f >= a) & (f < b)].sum(1) for a, b in zip(EDGES, EDGES[1:])], 1) + 1e-9


def ask(more=0.):
    """[{'cut', 'name', 'at', 'kind', 'why', 'clear', 'loud', 'need': so many dB more would bring it out}] of all noises that are no rooms. more: every one of them so many dB louder"""
    import sound as SO; v, talk = voices(); E = each(v, talk); y = v + SO.music() * SO.duck(talk, 8.0); out, ref = [], height(v)
    for _, i, a in E: y[i:i + len(a)] += a
    for e, i, a in E:
        if 'room' in e or 'until' in e: continue
        n = min(len(a), 8 * R); a = a[:n]; mine = a * 10 ** (more / 20); X, Y = bands(mine), bands(y[i:i + n] - a); T = X.sum(1); on = T > T.max() * 10 ** -1.2; over = 10 * np.log10(X / Y)[on]; k, least = kind(e), {'act': ACT, 'main': MAIN}.get(kind(e), -99.)
        clear, loud, need = float(((over > 0).sum(1) >= BANDS).mean()), level(mine, ref), float(np.quantile(-np.sort(over, 1)[:, -BANDS], FAINT if k == 'far' else CLEAR)); lost = clear < (FAINT if k == 'far' else CLEAR) or loud < least
        out.append(dict(cut=e['cut'], name=e.get('noise') or e.get('file'), at=e.get('at', 0), kind=k, why=e.get('why', ''), clear=round(clear, 2), loud=round(loud, 1), need=round(max(need, least - loud) + .5, 1) if lost else 0.))
    return out


def check():
    """For the film as a whole. The answer is kept as long as no sound, no line and no length has changed"""
    import cut as M; f = FILM + '/out/gate/heard.json'; files = [os.path.join(d, n) for d, _, F in os.walk(FILM + '/sounds') for n in sorted(F)]; me = hashlib.md5(json.dumps([[p, os.path.getsize(p), int(os.path.getmtime(p))] for p in sorted(files)] + [M.LINES, [[i, M.CUTS[i]['n'], M.CUTS[i]['lines']] for i in M.ORDER], open(__file__, encoding='utf-8').read()]).encode()).hexdigest()
    d = json.load(open(f)) if os.path.exists(f) else {}
    if d.get('of') != me: d = dict(of=me, noises=ask()); os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(d, open(f + '.part', 'w'), indent=1); os.replace(f + '.part', f)
    L = [q for q in d['noises'] if q['need']]; return {'pass': (not L) if d['noises'] else None, 'asked': len(d['noises']), 'found': [f"{q['cut']}: nobody hears the noise {q['name']} ({q['why'] or q['kind']}): {q['need']:.0f} dB more, or another place" for q in L]}


def proof():
    up, down = ask(40.), ask(-60.); a, b = (np.mean([bool(q['need']) for q in L]) if L else -1 for L in (up, down)); ok = a == 0 and b == 1; print(f'{len(up)} noises. 40 dB louder: lost {100 * a:.0f} of 100; 60 dB softer: lost {100 * b:.0f} of 100'); print('PROOF OK' if ok else 'PROOF FAILED'); return not ok


if __name__ == '__main__':
    if sys.argv[1:] == ['proof']: sys.exit(proof())
    if sys.argv[1:] not in ([], ['all']): sys.exit(print(__doc__) or 2)
    L = ask(); lost = [q for q in L if q['need']]; print(len(L), 'noises,', len(lost), 'that nobody hears')
    for q in L if sys.argv[1:] else lost: print(f"{q['cut']:5} {q['name']:14} {q['kind']:5} clear {q['clear']:.2f}  loud {q['loud']:6.1f} dB  " + (f"needs {q['need']:4.1f} dB more" if q['need'] else 'is heard          ') + f"  {q['why'][:70]}")
    sys.exit(bool(lost))
