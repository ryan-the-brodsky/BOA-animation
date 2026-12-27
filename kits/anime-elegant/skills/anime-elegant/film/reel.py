#!/usr/bin/env python3
"""reel.py: joins the shots and the sound to a film.   reel.py proof|make OUT.mp4 [SOUND.wav [SCENES]]     SCENES like 12: the first two scenes only. Without a sound it is mixed first (sound.py)
Only what has passed the gate (gate.py) is released: `make` joins nothing at all as long as one shot, or the film as a whole, is refused, and there is no switch for it.
`proof` is a copy for looking at: a refused shot stays in it, because whoever judges has to see it, but it carries the reason on the picture from its first to its last frame, so that nobody mistakes it for finished. What only waits for a second look stands in OUT-open.json.
What the line of the main plugin has found counts like the gate of this kit (line_state.py).
FILM/known.json {"104": "her hand is being drawn anew"}: a fault that somebody has seen and that no program knows. It stands on the picture until the row is taken out."""
import sys, os, re, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import cut as M


def labelled(no, d, tmp):
    """Each refused piece is packed once more with a painted label that says why it is held back. -> {shot: file}"""
    import skia; from concurrent.futures import ThreadPoolExecutor
    os.makedirs(tmp, exist_ok=True); im = M.cv2.VideoCapture(f'{d}/{next(iter(no))}.mp4'); W, H = int(im.get(3)), int(im.get(4))
    def one(i):
        w = f'{i} held back: ' + re.sub(r' \(picture [\d.]+\)', '', no[i][0]) + (f', and {len(no[i]) - 1} more' if len(no[i]) > 1 else ''); f = skia.Font(skia.Typeface('Helvetica', skia.FontStyle.Bold()), H / 42)
        while f.measureText(w) > W - 60: w = w[:-6].rstrip(' .') + ' ...'
        S = skia.Surface(W, H); c = S.getCanvas(); c.clear(0); hi = H / 42; c.drawRect(skia.Rect.MakeXYWH(10, H - 24 - hi * 1.5, f.measureText(w) + 20, hi * 1.5 + 8), skia.Paint(Color=skia.Color(125, 20, 40, 210))); c.drawString(w, 20, H - 20 - hi * .35, f, skia.Paint(Color=skia.ColorWHITE, AntiAlias=True)); S.makeImageSnapshot().save(f'{tmp}/{i}.png', skia.kPNG)
        subprocess.run([M.FFMPEG, '-v', 'error', '-y', '-i', f'{d}/{i}.mp4', '-i', f'{tmp}/{i}.png', '-filter_complex', '[0:v][1:v]overlay=0:0:format=auto,format=yuv420p', '-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-threads', '2', f'{tmp}/{i}.mp4'], check=True); return i, f'{tmp}/{i}.mp4'
    with ThreadPoolExecutor(3) as p: return dict(p.map(one, no))


def main():
    import gate; M.load(); kind, out = sys.argv[1:3]; d = f'{M.OUT}/{"cuts" if kind == "make" else kind}'; ORDER = [i for i in M.ORDER if len(sys.argv) < 5 or i[0] in sys.argv[4]]; miss = [i for i in ORDER if not os.path.exists(f'{d}/{i}.mp4')]
    if kind not in ('proof', 'make'): sys.exit('a draft is not joined to a film: it has not been before the gate')
    if miss: sys.exit('not made yet: ' + ' '.join(miss))
    J = {i: gate.released(i, kind) for i in ORDER}; no = {i: w for i, (ok, w) in J.items() if not ok}; F = gate.film(kind) if len(sys.argv) < 5 else None
    k = f'{M.FILM}/known.json'; [no.__setitem__(i, ['known: ' + w] + (no.get(i) or [])) for i, w in (json.load(open(k, encoding='utf-8')) if os.path.exists(k) else {}).items() if i in J]
    import line_state; L = line_state.state()                # the line of the main plugin: what its programs and its checkers have found and nobody has repaired, and what nobody has been asked
    for i, q in L['shots'].items():
        w = ['the checkers: ' + x for x in q['faults']] + [gate.OPEN + x for x in q['open'] if not x.startswith('the gate: ')]
        if i in J and w: no[i] = [x for x in no.get(i, []) if not gate.only_open([x])] + w + [x for x in no.get(i, []) if gate.only_open([x])]
    wait = {i: w for i, w in no.items() if gate.only_open(w)}; bad = {i: [x for x in w if not gate.only_open([x])] for i, w in no.items() if i not in wait}
    for i, w in bad.items(): print(f'  held back {i}:', '; '.join(w[:3]))
    for i, w in wait.items(): print(f'  waits for a second look {i}:', '; '.join(w[:2])[:150])
    json.dump(dict(shots=len(ORDER), n={i: M.CUTS[i]['n'] for i in ORDER}, faults=bad, waiting=wait), open(os.path.splitext(out)[0] + '-open.json', 'w'), indent=0)
    if F: [print('  the whole film:', w) for w in F['why']]
    [print('  the line:', w) for w in L['film']]
    if kind == 'make' and (no or F and F['why'] or L['film']): sys.exit(f'NOT RELEASED: {len(no)} of {len(ORDER)} shots are refused, by this gate or by the line of the main plugin')
    new = labelled(bad, d, d + '/labelled') if bad else {}; snd = sys.argv[3] if len(sys.argv) > 3 else M.OUT + '/sound.wav'
    open(d + '/list.txt', 'w').write(''.join(f"file '{new.get(i) or d + '/' + i + '.mp4'}'\n" for i in ORDER))
    if len(sys.argv) < 4: subprocess.run([sys.executable, '-B', where.source('sound'), snd], check=True)
    subprocess.run([M.FFMPEG, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', d + '/list.txt', '-i', snd, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', out], check=True); print(out, os.path.getsize(out) // 1024, 'KB,', len(ORDER) - len(no), 'of', len(ORDER), 'shots pass the gate;', len(bad), 'have a known fault,', len(wait), 'wait for a second look')


if __name__ == '__main__': main() if len(sys.argv) > 2 else sys.exit(print(__doc__) or 2)
