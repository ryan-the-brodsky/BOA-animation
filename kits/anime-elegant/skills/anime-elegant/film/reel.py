#!/usr/bin/env python3
"""reel.py: joins the shots and the sound to a film.   reel.py proof|make OUT.mp4 [SOUND.wav [SCENES]]     SCENES like 12: the first two scenes only. Without a sound it is mixed first (sound.py)
Only what has passed the gate (gate.py) is released: `make` joins nothing at all as long as one shot, or the film as a whole, is refused, and there is no switch for it.
`proof` is a copy for looking at: a refused shot stays in it, because whoever judges has to see it, but it carries the reason on the picture from its first to its last frame, so that nobody mistakes it for finished: "104 not finished: fingers too short". A few plain words (PLAIN), for the director reads them on a telephone.
The numbers of the rulers stand beside the film in OUT-open.json, for whoever repairs it, and so does what only waits for a second look.
What the line of the main plugin has found counts like the gate of this kit (line_state.py).
FILM/known.json {"104": "her hand is being drawn anew"}: a fault that somebody has seen and that no program knows. It stands on the picture until the row is taken out."""
import sys, os, re, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import cut as M


# For every question of the gate: what one reads on the picture. The first row whose words stand in the sentence of the ruler; the last row is for whatever else this question finds, and no two questions have the same. Fewer than nine words, and no number
PLAIN = dict(joints=[('', 'a joint is bent too far')], movement=[('not fluid', 'a dance that does not flow'), ('steady beat', 'somebody moves like a clock'), ('', 'somebody moves too much')], gestures=[('', 'nobody holds an arm like that')], faces=[('', 'an arm covers a face')], cards=[('', 'a title covers a face')], portraits=[('', 'a neck does not fit its head')], coverage=[('', 'nobody has looked at this yet')], speaks=[('one open mouth', 'an open mouth stands still while somebody speaks'), ('', 'the mouth does not move')],
    necks=[('swells out|hump', 'a neck has a hump'), ('', 'a neck has the wrong width')], neckform=[('vase', 'a neck like a vase'), ('', 'a neck leans or bends the wrong way')], shoulders=[('', 'a sleeve sits wrong on its shoulder')], drawn=[('empty card', 'an empty card, nothing is drawn yet'), (' cannot ', 'a drawing cannot do what it should'), ('', 'something is not drawn yet')],
    limbs=[('begins with a cut', 'an arm grows out of the body'), ('sleeve stops', 'a sleeve stops where no arm ends'), ('jumps by|wider again|an edge turns', 'an arm has bumps'), ('at the corner', 'an elbow has no corner'), ('', 'an arm has the wrong width')],
    hands=[('is drawn on the', 'a thumb on the wrong side'), ('drawn from', 'a hand shows the wrong side'), ('', 'a hand points the wrong way')], cut=[('slides', 'somebody slides as one piece'), ('', 'the picture jumps at the cut')], seams=[('^seams ', 'nobody has checked the seams'), (r'(left|right) (\w+): a seam', r'a seam at the \1 \2'), ('', 'a seam shows')],
    handform=[('too long:', 'fingers too long'), ('too short', 'fingers too short'), ('thin thumb', 'a thumb is too thin'), ('swapped.* right hand', 'a left hand on the right arm'), ('swapped', 'a right hand on the left arm'), ('thumb is as long', 'a thumb is too long'), ('sausages', 'fingers like sausages'), ('comb|gaps are alike', 'fingers like a comb'), ('noodles', 'fingers like noodles'), ('patches of light', 'light on the knuckles'),
        ('long lines|line across', 'too many lines on a hand'), ('hardly touches|reach round', 'a hand does not hold its thing'), ('fingers and a thumb', 'a hand has too many fingers'), ('', 'a hand looks wrong')],
    traced=[('posed body', 'a flat figure without a body under it'), ('turntable', 'turns like a figure on a turntable'), ('', 'moves like somebody who was filmed')], holes=[('two pieces', 'somebody is in two pieces'), ('head floats', 'a head floats above its body'), ('lock of hair', 'a lock of hair lies on a hat'), ('', 'one sees the room through somebody')], twice=[('', 'a drawing jumps when it comes back')], collars=[('pillow', 'a collar bulges like a pillow'), ('', 'a collar stands too far off its neck')], facelight=[('', 'a face is lit like a mask')], few=[('', 'the same stroke again and again')], address=[('', 'nobody planned where the drawing goes')])
LINE = [('stands in the storyboard, but', 'something planned is not in the picture'), ('^has not been before the gate', 'nobody has checked it yet'), ('^glides: ', 'this does not move like the style')]      # sentences of others whose first words alone say too little


def plain(w, k=None):
    """A reason in a few plain words. w: as the ruler or a checker says it; k: the question of the gate, if it is one. Of a sentence that nobody has thought of here one reads the beginning"""
    if 'nobody could ' in w: return 'a program could not look at it'
    if '[handform ' in w: k = 'handform'                           # the line of the main plugin asks hands with the same ruler
    if k in PLAIN: return next(m.expand(b) for a, b in PLAIN[k] if (m := re.search(a, w)))
    if w.startswith('known: '): return w[7:]
    if b := next((b for a, b in LINE if re.search(a, w)), None): return b
    w = re.sub(r'\s*\[[^\]]*\]$|\([^)]*\)', '', re.sub(r'^the checkers: (Shot \S+: )?', '', w)); w = re.sub(r'^[^:;.]*: ', '', w) if re.match(r'[^:;.]*\b(arm|hand|neck)[^:;.]*: ', w) else w      # "lady, left arm and hand: ..."
    w = re.sub(r'\b(for |by |in |at |on |of )?\d[\d.,]*( (%( of the (time|film|picture))?|s|cm|m|dB|degrees|points|pixels|times|pictures?|seconds?)(?!\w))? ?', '', re.split(r'[:;.]\s', w + ' ')[0]); w = w.split(', ')[0] if len(w.split()) > 8 else w; W = (w[:1].lower() + w[1:]).split(); return (' '.join(W[:8]).strip(' .,') or 'somebody has found a fault') + ' ...' * (len(W) > 8)


def label(i, W):
    """What stands on the picture of shot i: the first of its reasons W, and whether there are others"""
    import gate; f = f'{gate.folder()}/{i}.json'; Q = {w: k for k, w in gate.reasons(json.load(open(f))['checks'])} if os.path.exists(f) else {}; S = list(dict.fromkeys(plain(w, Q.get(w)) for w in W)); return f"{i} not finished: {S[0]}{', and more' * (len(S) > 1)}"


def labelled(no, d, tmp):
    """Each refused piece is packed once more with a painted label that says why it is held back. -> {shot: file}"""
    import skia; from concurrent.futures import ThreadPoolExecutor
    os.makedirs(tmp, exist_ok=True); im = M.cv2.VideoCapture(f'{d}/{next(iter(no))}.mp4'); W, H = int(im.get(3)), int(im.get(4))
    def one(i):
        w = label(i, no[i]); f = skia.Font(skia.Typeface('Helvetica', skia.FontStyle.Bold()), H / 42)
        while f.measureText(w) > W - 60: w = w[:-6].rstrip(' .') + ' ...'
        S = skia.Surface(W, H); c = S.getCanvas(); c.clear(0); hi = H / 42; c.drawRect(skia.Rect.MakeXYWH(10, H - 24 - hi * 1.5, f.measureText(w) + 20, hi * 1.5 + 8), skia.Paint(Color=skia.Color(125, 20, 40, 210))); c.drawString(w, 20, H - 20 - hi * .35, f, skia.Paint(Color=skia.ColorWHITE, AntiAlias=True)); S.makeImageSnapshot().save(f'{tmp}/{i}.png', skia.kPNG)
        subprocess.run([M.FFMPEG, '-v', 'error', '-y', '-i', f'{d}/{i}.mp4', '-i', f'{tmp}/{i}.png', '-filter_complex', '[0:v][1:v]overlay=0:0:format=auto,format=yuv420p', '-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-threads', '2', f'{tmp}/{i}.mp4'], check=True); return i, f'{tmp}/{i}.mp4'
    with ThreadPoolExecutor(3) as p: return dict(p.map(one, no))


def glides(d, W):
    """limited.py of the main plugin over all pieces: does each shot, and each scene, move like this style? -> ({shot: [words]}, [words about a scene]). What meant.json allows ("motion 103": why) is printed every time"""
    r = subprocess.run([sys.executable, '-B', str(where.skill() / 'scripts/limited.py'), 'pass', M.FILM, *(f'{d}/{i}.mp4' for i in W)], capture_output=True, text=True); one, all_ = {}, []
    for w in r.stdout.splitlines():
        if w.startswith('MEANT '): print('  moves so on purpose,', w[6:])
        elif w.startswith('ASKED '): print('  glides, look at it:', w[6:])
        elif q := re.match(r'REFUSED shot (\S+), (.*)', w): one.setdefault(q[1], []).append('glides: ' + q[2])
        elif w.startswith('REFUSED '): all_.append(w[8:])
    if r.returncode not in (0, 1): all_.append('nobody could measure how it moves: ' + (r.stdout + r.stderr).strip()[-200:])
    return one, all_


def main():
    import gate; M.load(); kind, out = sys.argv[1:3]; d = f'{M.OUT}/{"cuts" if kind == "make" else kind}'; ORDER = [i for i in M.ORDER if len(sys.argv) < 5 or i[0] in sys.argv[4]]; miss = [i for i in ORDER if not os.path.exists(f'{d}/{i}.mp4')]
    if kind not in ('proof', 'make'): sys.exit('a draft is not joined to a film: it has not been before the gate')
    if miss: sys.exit('not made yet: ' + ' '.join(miss))
    J = {i: gate.released(i, kind) for i in ORDER}; no = {i: w for i, (ok, w) in J.items() if not ok}; F = gate.film(kind) if len(sys.argv) < 5 else None
    one, stiff = glides(d, ORDER); [no.__setitem__(i, (no.get(i) or []) + w) for i, w in one.items() if i in J]
    k = f'{M.FILM}/known.json'; [no.__setitem__(i, ['known: ' + w] + (no.get(i) or [])) for i, w in (json.load(open(k, encoding='utf-8')) if os.path.exists(k) else {}).items() if i in J]
    import line_state; L = line_state.state()                # the line of the main plugin: what its programs and its checkers have found and nobody has repaired, and what nobody has been asked
    for i, q in L['shots'].items():
        w = ['the checkers: ' + x for x in q['faults']] + [gate.OPEN + x for x in q['open'] if not x.startswith('the gate: ')]
        if i in J and w: no[i] = [x for x in no.get(i, []) if not gate.only_open([x])] + w + [x for x in no.get(i, []) if gate.only_open([x])]
    wait = {i: w for i, w in no.items() if gate.only_open(w)}; bad = {i: [x for x in w if not gate.only_open([x])] for i, w in no.items() if i not in wait}
    for i, w in bad.items(): print(f'  held back {i}:', '; '.join(w[:3]))
    for i, w in wait.items(): print(f'  waits for a second look {i}:', '; '.join(w[:2])[:150])
    json.dump(dict(shots=len(ORDER), faults=bad, waiting=wait), open(os.path.splitext(out)[0] + '-open.json', 'w'), indent=0)
    if F: [print('  the whole film:', w) for w in F['why']]
    [print('  the movement:', w) for w in stiff]; [print('  the line:', w) for w in L['film']]
    if kind == 'make' and (no or stiff or F and F['why'] or L['film']): sys.exit(f'NOT RELEASED: {len(no)} of {len(ORDER)} shots are refused, by this gate or by the line of the main plugin')
    new = labelled(bad, d, d + '/labelled') if bad else {}; snd = sys.argv[3] if len(sys.argv) > 3 else M.OUT + '/sound.wav'
    open(d + '/list.txt', 'w').write(''.join(f"file '{new.get(i) or d + '/' + i + '.mp4'}'\n" for i in ORDER))
    if len(sys.argv) < 4: subprocess.run([sys.executable, '-B', where.source('sound'), snd], check=True)
    subprocess.run([M.FFMPEG, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', d + '/list.txt', '-i', snd, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', out], check=True); print(out, os.path.getsize(out) // 1024, 'KB,', len(ORDER) - len(no), 'of', len(ORDER), 'shots pass the gate;', len(bad), 'have a known fault,', len(wait), 'wait for a second look')


if __name__ == '__main__': main() if len(sys.argv) > 2 else sys.exit(print(__doc__) or 2)
