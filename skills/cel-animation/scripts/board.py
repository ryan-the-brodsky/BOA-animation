#!/usr/bin/env python3
"""The storyboard as a form, tested before anything is drawn, and turned into the table of the film machine. Nobody types it twice.

    board.py new NAME [FILM]          an empty form: FILM/boards/NAME.json
    board.py check FILE or FILM ...   cuts without a reason, near-equal pictures, people in a row as on a stage, too many set-ups, restless cameras, dead pictures. FAULT = change it, LOOK = a person decides.
                                      check FILM 3-market, or check FILM 3: only this scene of the film
    board.py film FILM                boards/*.json in the order of their names, and about.json, become film.json. Then it measures the heads in the pictures against the form
    board.py marks FILM [PLACE ...] [movie=FILM.mp4]   what broke stays broken: all shots of one place side by side, in the order of the film, with what has to be seen written under each. FILM/out/marks.
                                      movie: the pictures come out of the printed film, which takes seconds. Without it every shot is painted
    board.py plan FILE                the scene as a list to read aloud: who is seen, how long, why we cut
    board.py set FILM CHANGES.json [write]   a list of changes for finished storyboards, each with the value that stood there. If one of them does not fit any more, nothing is written:
                                      so two people can repair one scene. How such a list looks: change(), below

Rules, reasons and fields: systems/1-cut.md. The ledger of states: systems/2-state.md. Exit 0 = nothing wrong, 1 = faults, 2 = cannot run."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go(must=False)
import ast, difflib, hashlib, json, math, os, re, sys
from pathlib import Path
from heat import HEAT
import limited

REASONS = ('NEW', 'SEE', 'LOOK', 'REACT', 'TURN', 'ACTION', 'WHERE', 'BLOW')
AVERAGE = {'talk': (5, 8), 'quarrel': (4, 7), 'comedy': (4, 7), 'action': (2, 5)}  # seconds a shot
GUESS = 25                                         # drawings of a movement that has no chart yet: the middle of the example film and the trial
STEP, STEP_WITH_ANGLE, ANGLE = 1.5, 1.25, 30      # times larger or smaller; degrees
STAY, SPREAD = .2, .45                             # share of cuts that stay in one painting; standard deviation of the lengths through their average
SMALL_MOVE = 14                                    # pictures that a small event lasts. How long nothing may move: heat.py
KNEE, GROUND = 2.2, .6                             # heads over the floor; heads of floor that must be seen under the middle of a shoe
HEAD, HIGHER, LENS = .23, .3, (1.3, 11)            # metres of a head; metres somebody may stand higher or lower than the others (a kerb, a child, a hat); heads over the floor at which a camera can be, if the painting has no horizon
SAME_SIZE, SAME_SPOT = 1.38, .35                  # two cameras of one painting: less than so many times larger, and moved by less than this part of the width
SCENE = {'scene', 'sentence', 'kind', 'heat', 'people', 'key', 'line', 'fps', 'beats', 'setups', 'lines', 'shots', 'sounds', 'music', 'note', 'states', 'meant', 'lies', 'from the bible', 'places', 'crowds', 'moves'}
SETUP = {'place', 'painting', 'what', 'heads', 'angle', 'master', 'close', 'favours', 'aside', 'line', 'camera', 'people', 'things', 'light', 'blur', 'depth', 'state', 'effects', 'wind', 'still', 'note', 'hands', 'poses', 'crowd', 'near', 'far', 'cut', 'stage', 'picture', 'special', 'detail', 'folds', 'bare'}
SHOT = {'first', 'stop', 'setup', 'reason', 'because', 'alive', 'camera', 'move', 'on', 'who', 'people', 'things', 'to', 'state', 'effects', 'light', 'wind', 'still', 'meant', 'gone', 'note', 'clip', 'hands', 'poses', 'crowd', 'fluid', 'whole', 'picture', 'special', 'detail', 'folds', 'bare', 'strong', 'around'}
TOLD = 'hands', 'poses', 'crowd', 'crowds', 'places', 'fluid', 'neck', 'model', 'near', 'far', 'cut', 'stage', 'whole', 'picture', 'special', 'garment', 'detail', 'folds', 'bare', 'moves', 'strong', 'around'      # what the plan says for whoever draws (owed.py). The film machine never sees it, so a better word there makes no table old and asks no question about the scene again
FLOWS = 24, 120                                    # pictures of a shot that flows
KNEES, WHOLE, CLOSE, PLACE = .17, .125, .3, .06    # a head as a part of the picture. Smaller than this: one sees a grown-up to the knees or farther; the whole person fits in; from here on the picture ends at the waist or nearer; smaller than this: somebody belongs to the place
DEPTH, BODY = 1.35, 7                              # so many times larger is the head of the one who is near; heads from the hair to the shoes
STANDS, ONE_IN = 2.5, 8                            # seconds that a whole person needs to be read; one shot in so many may show somebody whole
IDLE = set('stand stands standing wait waits waiting sit sits sitting listen listens listening watch watches watching look looks looking talk talks talking speak speaks speaking there here nothing'.split())      # no action of a body
DANCE = re.compile(r"\b(danc\w*|waltz\w*|polka|duel\w*|fenc(?:es|ing)|somersaults?|cartwheels?|pirouettes?|acrobat\w*)\b", re.I)


POSTURE = {'stands': (3., 9), 'sits': (1.4, 3.1), 'kneels': (1.4, 3.1), 'crouches': (.8, 3.), 'lies': (-1, 1.3)}   # hips over the ground, in heads


MARKS = ('broken', 'gone', 'moved', 'wet', 'torn', 'bleeding', 'dirty', 'burnt', 'open', 'whole')      # what a thing, a part of the place or a person carries from one shot on. whole: it is repaired, and the marks before it end
QUESTION = 'What is whole again that was broken, or back again that was gone?'


class Wrong(Exception):
    pass


def load(path, raw=False):
    """A file of the film. A storyboard gets a row for everything that lies somewhere, in every shot that shows it (lies.py). raw: as it is written, for whoever writes it again."""
    try:
        b = json.loads(Path(path).read_text(encoding='utf-8'))
        if raw or not (isinstance(b, dict) and b.get('lies') and isinstance(b.get('setups'), dict)): return b
        import lies
        try: return lies.carry(b, Path(path).resolve().parent.parent, Path(path).stem)
        except lies.Wrong as e: raise Wrong(f'{Path(path).name}: {e}')
    except FileNotFoundError:
        raise Wrong(f'there is no {path}')
    except json.JSONDecodeError as e:
        raise Wrong(f'{path}, line {e.lineno}: {e.msg}. Often it is a comma too many or too few on the line before')


def without(b):
    """A storyboard without the words that are meant for whoever draws. Only where they stand: "hands" in the state of a drawing is something else."""
    bare = lambda q: {k: v for k, v in q.items() if k not in TOLD} if isinstance(q, dict) else q
    out = bare(b)
    if isinstance(out.get('setups'), dict): out['setups'] = {k: bare(u) for k, u in out['setups'].items()}
    if isinstance(out.get('shots'), list): out['shots'] = [bare(s) for s in out['shots']]
    if isinstance(out.get('states'), dict) and isinstance(out['states'].get('start'), dict): out['states'] = {**out['states'], 'start': {w: bare(v) for w, v in out['states']['start'].items()}}
    return out


def effect_names():
    """The effects of the film machine, read out of its text: a storyboard is checked without loading a pen."""
    out = set()
    for f in ('effects.py', 'airs.py'):
        for q in ast.parse((Path(__file__).resolve().parent / 'night' / f).read_text(encoding='utf-8')).body:
            if isinstance(q, ast.Assign) and any(getattr(t, 'id', '') == 'USUAL' for t in q.targets): out |= {k.arg for k in q.value.keywords if k.arg}
    return out


def drawn_here(name, own):
    """Does a file of the film draw an effect of this name? The name stands there, or the words it is put together of ("drawer 3")."""
    words = re.findall(r'[^\W\d]+', name)
    return re.search(rf'''["']{re.escape(name)}["']|\b{re.escape(name)}\s*=''', own) or words != [name] and all(w in own for w in words)


def nameless(b, path):
    """Effects without a name, or with one that neither the film machine nor a file of this film draws (ACTS of a place). Else the print stops at that shot, hours later."""
    rows = [(f'set-up {k}', q) for k, u in b['setups'].items() for q in u.get('effects') or ()] + [(f'shot {i}', q) for i, s in enumerate(b['shots'], 1) for q in s.get('effects') or ()]
    if not rows: return []
    known, home, bad = effect_names(), Path(path).resolve().parent.parent, []
    own = ' '.join(f.read_text(encoding='utf-8', errors='replace') for d in ('places', 'toon') for f in sorted((home / d).glob('*.py')))
    for where, q in rows:
        name = q.get('effect') if isinstance(q, dict) else None
        if not name: bad.append(f'{where}: an effect needs its name first: {{"effect": "dust", "at": [x, y]}}')
        elif name not in known and not drawn_here(str(name), own):
            like = difflib.get_close_matches(str(name), known, 1)
            bad.append(f'{where}: no effect is called {name!r}' + (f', did you mean {like[0]!r}?' if like else '') + f" There are: {', '.join(sorted(known))}, and what a place draws by itself (ACTS)")
    return bad


def unknown_words(home, b):
    """Words in "state", "face" and "changes" that the file of a figure does not know (cast field "by", people/NAME.py). Else the print stops there, hours later. [(shot from 0 on, what is wrong)]"""
    words, out = {}, []                                        # who -> {word: the first shot in which it stands}
    for i, s in enumerate(b['shots']):
        for q in rows_of(b['setups'][s['setup']], s, 'people', 'who'):
            for told in (q.get('state'), q.get('face'), *(c[-1] for c in q.get('changes') or ())):
                for w in told if isinstance(told, dict) else (): words.setdefault(q['who'], {}).setdefault(w, i)
    for who, said in words.items():
        f = Path(home) / 'cast' / f'{who}.json'; name = load(f).get('by') if f.is_file() else None
        if not name or not (Path(home) / 'people' / f'{name}.py').is_file(): continue      # drawn by the stage, or nobody has drawn this figure yet
        sys.path[:0] = [str(Path(__file__).resolve().parent)]
        from night import by
        by.film(home)
        for w, i in said.items():
            try: by.Somebody(who, None, {w: 1})
            except by.Wrong as e:
                if all(x != str(e) for _, x in out): out.append((i, str(e)))
    return out


def over_the_cuts(path, b):
    """A word of "state" (a hat, a badge, a mark on a face) that is another one than at the end of the last shot in which one saw this person in this place, also when that was the scene before: nobody has seen it change. "meanwhile" is no answer, the audience does not read it. Numbers are acting and may go on during a cut. [(shot from 0 on, what is wrong)]"""
    path = Path(path).resolve(); home = path.parent.parent; files = sorted(path.parent.glob('*.json')) if path.parent.name == 'boards' else []; named = {}
    def seen(b):                                               # for every shot: who is in it, where, and the words of this person on the first picture and on the last
        out = []
        for s in b['shots']:
            u = b['setups'][s['setup']]; rows = rows_of(u, s, 'people', 'who'); out.append([])
            for who in dict.fromkeys(q['who'] for q in rows):
                mine = [q for q in rows if q['who'] == who]; ends = []
                for q, until in (mine[0], 0), (mine[-1], s['stop'] - s['first'] - 1):
                    ends.append(dict(q.get('state') or {})); named.setdefault(who, set()).update(ends[-1])
                    for n, c in sorted(q.get('changes') or (), key=lambda c: c[0]): ends[-1].update(c if n <= until else {})
                out[-1].append((who, u['place'], *ends))
        return out
    def usual(who, word):                                      # nobody says it: the cast file or the code of the figure does
        sys.path[:0] = [str(Path(__file__).resolve().parent)]
        from night import by
        by.film(home)
        try: q = by.Somebody(who) if by.cast(who).get('by') else None
        except by.Wrong: return None
        return q and q.state.get(word, next((p[word].default for p in q.asks.values() if word in p and p[word].default is not p[word].empty), None))
    show = lambda v: f'"{v}"' if isinstance(v, str) else 'nothing' if v is None else json.dumps(v); before, last, out = [], {}, []
    for f, g in zip(files, files[1:]):
        try: before = seen(load(f)) if g == path else before
        except (Wrong, KeyError, TypeError, ValueError, AttributeError): pass      # that scene is checked by itself
    for scene, shots in (' of the scene before', before), ('', seen(b)):
        for i, people in enumerate(shots):
            for who, place, first, end in people:
                where, then = last.get((who, place), ('', None))
                for k in sorted(named[who]) if then is not None and not scene else ():
                    old, new = (q[k] if k in q else usual(who, k) for q in (then, first))
                    if (old or None) != (new or None) and any(isinstance(v, (str, bool)) for v in (old, new)):
                        out.append((i, f'a word of "state" is another one after the cut: {who}, "{k}", is {show(new)} here and was {show(old)} at the end of {where}, and nobody has seen it change. Let one see it ("changes" in one of the two shots), or say the same in both'))
                last[who, place] = f'shot {i + 1}{scene}', end
    return out


def chosen(rest):
    """What "check" is asked about: (storyboards, films that are meant as a whole). A word after a folder names one of its scenes: 3-market, or only 3."""
    files, scenes, home = [], {}, None
    for p in rest:
        if Path(p).is_dir(): home = p; scenes.setdefault(p, []); continue
        if home is None or Path(p).is_file(): files.append(p); continue
        there = sorted((Path(home) / 'boards').glob('*.json')); hit = [f for f in there if p in (f.stem, f.name, f.stem.split('-')[0])]
        if len(hit) != 1: raise Wrong(f"{p!r} is no file, and {home} has {'more than one scene' if hit else 'no scene'} of this name. There are: {', '.join(f.stem for f in there) or 'none'}")
        scenes[home] += hit
    for home, hit in scenes.items(): files += hit or sorted((Path(home) / 'boards').glob('*.json'))
    return files, [home for home, hit in scenes.items() if not hit]


def shape(b, path):
    """Unknown or missing words, before the rules are asked. All of them at once: nobody wants to hear them one by one."""
    name, bad = Path(path).name, []
    if not isinstance(b, dict): raise Wrong(f'{name}: this is not a storyboard, see board.py new')
    for k in ('setups', 'shots'):
        if not b.get(k): raise Wrong(f'{name}: {k!r} is empty')
    if not isinstance(b['setups'], dict) or not all(isinstance(r, dict) for r in [*b['setups'].values(), *b['shots']]): raise Wrong(f'{name}: "setups" is {{letter: {{…}}}}, "shots" is [{{…}}, {{…}}]')
    told = set()
    for where, rows, known in ('the scene', {'': b}, SCENE), ('set-up', b['setups'], SETUP), ('shot', {i + 1: r for i, r in enumerate(b['shots'])}, SHOT):
        for i, r in rows.items():
            for k in sorted(set(r) - known):
                bad.append(f"{where} {i}".strip() + f": no field is called {k!r}" + ('' if where in told else f". There are: {', '.join(sorted(known))}")); told.add(where)
    for k, v in (b.get('meant') or {}).items() if isinstance(b.get('meant', {}), dict) else (('?', ''),):
        if len(str(v).split()) < 4: bad.append(f'"meant" of the scene is {{"words of the message": "the reason, a sentence of the story or a wish of the client"}}, not {k!r}: {v!r}')
        elif sum(c.isalpha() for c in str(k)) < 6: bad.append(f'"meant" of the scene: the words {k!r} name no message, they would let everything through. Write the words of the one message that is meant, for example "edge cuts the feet"')
    for i, s in enumerate(b['shots'], 1):                      # an event is something one can see or hear, in words of its own: a picture number alone proves nothing
        told_ = [e for e in s.get('alive') or [] if not (isinstance(e, (list, tuple)) and len(e) > 1 and isinstance(e[0], (int, float)) and len(re.findall(r'[^\W\d_]{2,}|\ba\b', str(e[1]))) > 1)]
        if told_: bad.append(f'shot {i}: "alive" is [[picture, "what is new, in at least two words"], ...], not {json.dumps(told_[0], ensure_ascii=False)}. Whom does one see doing what?')
        same = [str(e[1]).strip().lower() for e in s.get('alive') or [] if e not in told_]
        if len(set(same)) < len(same): bad.append(f'shot {i}: two events in "alive" have the same words. What is new the second time?')
    for k in ('sentence', 'kind', 'people', 'beats'):
        if not b.get(k) and not (k == 'people' and b.get(k) == 0): bad.append(f'{k!r} is empty')      # nobody at all: a street, a page of the credits
    bad += nameless(b, path)
    if b.get('heat', 'talk') not in HEAT: bad.append(f"\"heat\" says how warm the scene is: {', '.join(HEAT)}")
    if 'moves' in b and (q := b['moves'].get('is') if isinstance(b['moves'], dict) else b['moves']) not in limited.KINDS: bad.append(f"\"moves\" says how much the bodies of this scene move, in a style of limited animation: {', '.join(limited.KINDS)}")
    if b.get('kind') and b['kind'] not in AVERAGE: bad.append(f"kind is one of {', '.join(AVERAGE)}")
    for i, s in enumerate(b['shots']):
        if s.get('setup') not in b['setups']: bad.append(f"shot {i + 1}: there is no set-up {s.get('setup')!r}")
        if not all(isinstance(s.get(k), (int, float)) for k in ('first', 'stop')): bad.append(f'shot {i + 1}: "first" and "stop" are pictures of the scene, 24 a second')
        elif not s['stop'] > s['first']: bad.append(f"shot {i + 1}: stop must be larger than first")
    for i, s in enumerate(b['shots'], 1):
        c = s.get('camera')
        if c is not None and not (isinstance(c, dict) and isinstance(c.get('kind'), str) and all(isinstance(c.get(k), (int, float)) for k in ('first', 'stop'))): bad.append(f'shot {i}: "camera" of a shot is a movement: {{"kind": "follow", "first": 200, "stop": 300}}. Where it stands belongs to the set-up')
    for n, s in b['setups'].items():
        if 'place' not in s or 'angle' not in s or 'heads' not in s: bad.append(f"set-up {n}: place, angle and heads are needed")
        if not isinstance(s.get('heads', {}), dict): bad.append(f"set-up {n}: \"heads\" says for each person how high the head is, as a part of the picture height: {{\"ann\": 0.13, \"ben\": 0.13}}")
        if not isinstance(s.get('angle', 0), (int, float)): bad.append(f"set-up {n}: \"angle\" is a number of degrees, seen from above: 90 looks at both from the side, 0 to 180 is our side of the line")
    if bad: raise Wrong(f'{name}, ' + '\n  '.join(bad))


def same_piece(p, q):
    """Two cameras [x, y, width] that show nearly the same: (how many times larger, shift as a part of the width), otherwise None."""
    if not (isinstance(p, list) and isinstance(q, list)): return None
    r, d = max(p[2], q[2]) / min(p[2], q[2]), math.hypot(p[0] - q[0], p[1] - q[1]) / max(p[2], q[2])
    return (r, d) if r < SAME_SIZE and d < SAME_SPOT else None


def unknown_aims(home, b):
    """"look": "ben": is there a Ben, or a thing of that name, in the picture or on a mark of its place? [(shot from 0 on, what is wrong)]"""
    out = []
    for i, s in enumerate(b['shots']):
        u = b['setups'][s['setup']]; rows = rows_of(u, s, 'people', 'who'); f = Path(home) / 'places' / f'{painting(u)}.json'; told = load(f) if f.is_file() else {}
        names = {q['who'] for q in rows} | {q.get('name', q['thing']) for q in rows_of(u, s, 'things', 'thing')} | set(told.get('marks') or {}) | set(told.get('singles') or {}) | {'us', 'camera'}
        for t in rows_of(u, s, 'things', 'thing'):             # held or worn by whom?
            whose = {str(t.get('hand') or '')} | {str(x).rpartition(' ')[0] for x in [t.get('worn') or '', *(h[1] for h in t.get('held') or () if len(h) > 1 and isinstance(h[1], str))]}
            for w in sorted(whose - {q['who'] for q in rows} - {''}):
                out.append((i, f"the {t.get('name', t['thing'])} is held or worn by \"{w}\", who is not in this shot. There are: {', '.join(sorted({q['who'] for q in rows})) or 'nobody'}"))
        for q in rows:
            for face in [q.get('face'), *(c[1] for c in q.get('changes') or () if len(c) > 1)]:
                if isinstance(face, dict) and isinstance(face.get('look'), str) and face['look'] not in names:
                    out.append((i, f"{q['who']} looks at \"{face['look']}\", and nobody and nothing is called that here. There are: {', '.join(sorted(names - {q['who']}))}"))
    return out


def painting(setup):
    """The file in places/. A place has several painted sides: "place": "stop", "painting": "stop_ben"."""
    return setup.get('painting') or setup['place']


def lives(home, setup, shot):
    """Does the place move by itself (leaves, water, steam, cars far away)? The painting's own file says what lives in it; "wind": 0 or "still": true stop it."""
    f = Path(home) / 'places' / f'{painting(setup)}.json'
    return bool(f.is_file() and load(f).get('alive')) and not {**setup, **shot}.get('still') and {**setup, **shot}.get('wind') != 0


def large(home, who):
    """How many times higher than those of a grown-up are the drawn head and the knees of this person? 1 and 1, unless a file of the film draws a figure with a large head (cast field "by", scripts/toon/Toon.md)."""
    f = Path(home) / 'cast' / f'{who}.json'
    if not f.is_file() or not (name := load(f).get('by')): return 1., 1.
    sys.path[:0] = [str(Path(__file__).resolve().parent)]
    from night import by
    by.film(home)
    try: return by.large(who), by.knee(who)
    except (by.Wrong, SyntaxError, ValueError) as e: raise Wrong(f'{who} cannot be measured, people/{name}.py: {e}')      # somebody is at work on it


def feet(home, setup, shot):
    """Whose feet does the lower edge cut? Either whole shoes with ground under them, or a cut above the knee. (who, edge over the floor in heads of a grown-up, such a head in points of the painting)"""
    cam = seen_by(setup, shot)
    if not isinstance(cam, list): return []
    out, edge = [], cam[1] + cam[2] * 9 / 32
    for p in {q['who']: q for q in [*setup.get('people', []), *shot.get('people', [])] if 'stands' in q}.values():
        big, knee = large(home, p['who'])
        head = setup['heads'].get(p['who'], 0) * setup['camera'][2] * 9 / 16 / big if isinstance(setup.get('camera'), list) else 0
        if head and -KNEE * knee < (edge - p['stands'][1]) / head < GROUND and abs(p['stands'][0] - cam[0]) < cam[2] / 2: out.append((p['who'], (edge - p['stands'][1]) / head, head))
    return out


def crowns(home, setup, shot):
    """Whose head does the upper edge cut, if this person stands upright? Known before anything is drawn, from "height" in the cast file. Once the take is there, its drawing is measured instead (checks.cut_heads). (who, height, missing part of the head, points the camera has to go up)"""
    cam = seen_by(setup, shot)
    if not isinstance(cam, list): return []
    out, top, metre = [], cam[1] - cam[2] * 9 / 32, None
    for p in rows_of(setup, shot, 'people', 'who'):
        if p.get('take') and (Path(home) / 'takes' / f"{p['take']}.json.gz").is_file(): continue
        f = Path(home) / 'cast' / f"{p['who']}.json"; tall = (load(f).get('body') or {}).get('height') if 'stands' in p and f.is_file() else None
        if not tall: continue
        if metre is None:
            sys.path[:0] = [str(Path(__file__).resolve().parent)]
            try: from night import film as machine; metre = machine.Place(home, painting(setup)).head / .23
            except Exception: metre = 1000.                    # no such place yet: the usual scale
        away = float(p.get('away', 1)); crown = p['stands'][1] - tall * metre / away; head = .23 * metre * large(home, p['who'])[0] / away
        if .12 < (top - crown) / head < .95 and head < .3 * cam[2] * 9 / 16 and abs(p['stands'][0] - cam[0]) < cam[2] / 2: out.append((p['who'], tall, (top - crown) / head, top - crown + .06 * cam[2] * 9 / 16))
    return list({q[0]: q for q in out}.values())


def behind_a_counter(home, setup, shot, who):
    """A counter or a table before somebody hides the legs: then the lower edge of the picture cuts no feet."""
    row = {q['who']: q for q in [*setup.get('people', []), *shot.get('people', [])] if 'stands' in q}[who]
    sys.path[:0] = [str(Path(__file__).resolve().parent)]
    try:
        from night import film as machine
        place = machine.Place(home, painting(setup))
        names = [n for n, _ in place.layers]
        mine = names.index(row['in_front_of']) if row.get('in_front_of') in names else place.last_far
        x, y = row['stands']
        return not place.missing and any(layer in names and names.index(layer) > mine and x0 - place.head < x < x1 + place.head and y1 < y for layer, (x0, x1), (y0, y1) in place.ledges.values())
    except Exception: return False                             # no such place yet: the question stays


def on_the_floor(row, states):
    """Does this person stand on the common floor? Who sits, kneels, lies, flies, or "stands on the stairs" does not."""
    how = str(states.get(row['who'], {}).get('posture', '')).lower()
    return 'stand' in how and (' on ' not in how or 'floor' in how or 'ground' in how)


def head_seen(home, setup, shot, row, k):
    """Is the head of this person in the picture? Of a hand that comes in from below nobody can say on which floor its owner stands. k: a grown-up's head at that place, in points of the painting."""
    f = Path(home) / 'cast' / f"{row['who']}.json"; body = load(f).get('body') if f.is_file() else None
    crown = row['stands'][1] - float((body or {}).get('height') or 1.7) / HEAD * k
    cams = [c for c in (setup.get('camera'), seen_by(setup, shot)) if isinstance(c, list)]
    return not cams or any(abs(row['stands'][0] - c[0]) < c[2] / 2 + k and crown < c[1] + c[2] * 9 / 32 for c in cams)


def floors(home, setup, shot, states):
    """Who stands on the same floor and is about as tall has the eyes at the height of the camera, near or far. So for everybody (feet - horizon) / head is the same number: the height of the camera in heads.
    [(who, metres higher than the others, times too tall, how many stand there)]"""
    rows = [q for q in {q['who']: q for q in reversed(rows_of(setup, shot, 'people', 'who'))}.values() if 'stands' in q and on_the_floor(q, states)]
    if len(rows) < 2: return []
    eye = high = None
    sys.path[:0] = [str(Path(__file__).resolve().parent)]
    try:
        from night import film as machine
        place = machine.Place(home, painting(setup))
        if not place.missing: eye, high = place.eye, place.head
    except Exception: pass                                     # no such place yet, or no packages: then the form alone
    size, cam = {}, setup.get('camera')
    for q in rows:
        k = q.get('size') or (high / float(q.get('away', 1)) if high else setup['heads'].get(q['who'], 0) * cam[2] * 9 / 16 / large(home, q['who'])[0] if isinstance(cam, list) else 0)
        if k and head_seen(home, setup, shot, q, k): size[q['who']] = k
    feet_at = {q['who']: q['stands'][1] for q in rows if q['who'] in size}; who = sorted(size, key=size.get)
    if len(who) < 2: return []
    middle = lambda v: sorted(v)[len(v) // 2] if len(v) % 2 else sum(sorted(v)[len(v) // 2 - 1:len(v) // 2 + 1]) / 2
    if eye is None:                                            # no horizon: is there any camera that could see these people on one floor?
        pairs = [(a, b) for i, a in enumerate(who) for b in who[i + 1:]]; level = 1.6 / HEAD
        fits = lambda a, b: LENS[0] < (feet_at[b] - feet_at[a]) / (size[b] - size[a]) < LENS[1] if size[b] > 1.15 * size[a] else abs(feet_at[a] - feet_at[b]) * HEAD < HIGHER * size[a]
        wrong = [p for p in pairs if not fits(*p)]
        if not wrong: return []
        eyes = {w: feet_at[w] - level * size[w] for w in who}; odd = max(who, key=lambda w: (sum(w in p for p in wrong), -eyes[w]))      # of two, the higher one is asked
        eye = middle([eyes[w] for w in who if w != odd])       # the usual camera: as high as the eyes of the others
    camera = {w: (feet_at[w] - eye) / size[w] for w in who}; left, out = list(who), []
    while len(left) > 1:                                       # the one who fits least is named and taken out, then the others are compared
        usual = {w: middle([camera[v] for v in left if v != w]) for w in left}
        odd = max(left, key=lambda w: abs(camera[w] - (usual[w] if len(left) > 2 else 1.5 / HEAD)))      # of two, the one whom a camera at the usual height does not see like this
        if abs(usual[odd] - camera[odd]) * HEAD <= HIGHER: break
        out.append((odd, (usual[odd] - camera[odd]) * HEAD, usual[odd] / camera[odd] if camera[odd] > .5 else 9, len(who))); left.remove(odd)
    return out


def many(text):
    return len(re.findall(r'[^\W\d_]+', str(text or '')))


def listed(names):
    return ', '.join(names[:-1]) + ' and ' * (len(names) > 1) + ''.join(names[-1:])


def named_in(text, names):
    """Who of these is named in a line of the plan? "ann, her back and the knot of her hair" is Ann."""
    return [w for w in dict.fromkeys(names) if re.search(rf'(?<!\w){re.escape(str(w))}(?!\w)', str(text or ''), re.I)]


def sizes(home, setup, shot):
    """How large is everybody in this shot, as a part of the picture, in heads of a grown-up? Where the camera begins, and where it ends if it goes. Whose head is in the picture and not in the form is reckoned from the others; whoever is smaller than PLACE belongs to the place."""
    away = {q['who'] for q in shot.get('people', ()) if q.get('out')}; cam, to = setup.get('camera'), shot.get('to')
    H = {w: h / large(home, w)[0] for w, h in setup['heads'].items() if w not in away and isinstance(h, (int, float)) and h > 0}
    if isinstance(cam, list):
        rows = {q['who']: q for q in reversed(rows_of(setup, shot, 'people', 'who')) if 'stands' in q}; known = next((w for w in rows if w in H), None)
        for w in set(rows) - set(H) if known else ():
            q = rows[w]; h = H[known] * float(rows[known].get('away', 1)) / float(q.get('away', 1)); high = cam[2] * 9 / 16; crown = q['stands'][1] - 1.7 / HEAD * h * high
            if abs(crown - cam[1]) < high / 2 and abs(q['stands'][0] - cam[0]) < cam[2] / 2: H[w] = h
    out = [H] + ([{w: h * cam[2] / to[2] for w, h in H.items()}] if isinstance(cam, list) and isinstance(to, list) and len(to) > 2 else [])
    return [{w: h for w, h in X.items() if h >= PLACE} for X in out]


def to_the_feet(home, setup, shot, who, head):
    """Does one see this person down to the feet? By the camera and the place of the feet if the form knows both, else whoever is small enough has room for them. A ledge of the painting may hide them, or what stands in "cut"."""
    if head >= WHOLE or named_in(setup.get('cut'), [who]) or len(setup['heads']) == 1 and many(setup.get('cut')) > 2: return False
    row, cam = next((q for q in rows_of(setup, shot, 'people', 'who') if q['who'] == who and 'stands' in q), None), seen_by(setup, shot)
    if not row or not isinstance(cam, list): return True
    return row['stands'][1] < cam[1] + cam[2] * 9 / 32 and abs(row['stands'][0] - cam[0]) < cam[2] / 2 and not behind_a_counter(home, setup, shot, who)


def acts(text, names):
    """Does this line say what a body does? "she stands there and waits" does not."""
    empty = {*' '.join(map(str, names)).lower().split(), *'she he they it both all the a an and is are does do only just still simply'.split()}; W = re.findall(r'[^\W\d_]+', str(text or '').lower())
    first = next((i for i, w in enumerate(W) if w not in empty), None)
    return len(W) > 2 and first is not None and (W[first] not in IDLE or W[first + 1:first + 2] in (['up'], ['down']))


def finished(home, b):
    """The shots that are drawn and stand in film.json as they stand here: the same painting, camera and drawings. A question that came later is told about them and refuses nothing. Another camera, another take or a grey line test: somebody plans or draws them again."""
    import gzip
    home = Path(home); f = home / 'film.json'
    try: table = load(f) if f.is_file() else {}
    except Wrong: return set()                                 # somebody is writing it just now
    key = lambda place, camera, people: json.dumps([place, camera, sorted({f"{q.get('who')} {q.get('take') or q.get('drawing')}" for q in people})], sort_keys=True)
    def drawn(q):
        if not q.get('take'): return bool(q.get('drawing')) or (home / 'people' / f"{q['who']}.py").is_file()
        t = home / 'takes' / f"{q['take']}.json.gz"
        try: return t.is_file() and b'"rough":true' not in gzip.open(t).read(4000).replace(b' ', b'')
        except (OSError, EOFError): return False
    there, out = {key(r.get('place'), r.get('camera'), r.get('people', ())) for r in table.get('shots', ())}, set()
    for i, s in enumerate(b['shots']):
        u = b['setups'][s['setup']]; people = rows_of(u, s, 'people', 'who')
        if key(painting(u), u.get('camera'), people) in there and any((home / 'places' / f'{painting(u)}{e}').is_file() for e in ('.json', '.py', '.png')) and all(map(drawn, people)): out.add(i)
    return out


def depth_said(home, b):
    """What the set-ups say about near and far has to be true, whoever drew them. Returns what is wrong, and the set-ups whose row has a reason of its own."""
    S, bad, reasons = b['setups'], [], {}; names = sorted({str(w) for u in S.values() for w in u['heads']}, key=len, reverse=True)
    bare = lambda t: ' '.join(w for w in re.findall(r'[^\W\d_]+', t.lower()) if w not in {n.lower() for n in names})
    for k in dict.fromkeys(s['setup'] for s in b['shots']):
        u = S[k]; say = lambda text: bad.append((f'set-up {k}', text)); H = sizes(home, u, {})[0]; W = {f: str(u.get(f) or '').strip() for f in ('near', 'far', 'cut', 'stage')}
        if W['stage']:
            twin = next((o for o, t in reasons.items() if difflib.SequenceMatcher(None, t, bare(W['stage'])).ratio() > .85), None)
            if many(W['stage']) < 4: say(f'"stage" says in a sentence why the row itself is the point, not {W["stage"]!r}')
            else: reasons[k] = bare(W['stage'])
            if twin and k in reasons: say(f'the same reason for a row as in set-up {twin}. A reason belongs to one picture: what does this row tell that the other one does not? If nothing, stage it in depth')
        who = {f: named_in(W[f], [*H, *(q['who'] for q in u.get('people', ()))]) for f in ('near', 'far')}; both = sorted(set(who['near']) & set(who['far']))
        for f in who:
            if W[f] and not who[f]: say(f'"{f}" names nobody who is in this picture: {W[f]!r}. There are: {listed(sorted(H)) or "nobody"}')
        near, far = ([H[w] for w in who[f] if w in H] for f in ('near', 'far'))
        if both: say(f'{listed(both)} cannot be near and far in one picture')
        elif near and far and min(near) < DEPTH * max(far): say(f'by the words {listed(who["near"])} is near and {listed(who["far"])} far, by the heads it is {" against ".join(", ".join(f"{u['heads'].get(w, H[w]):.2f}" for w in who[f] if w in H) for f in ("near", "far"))}: whoever is near has a head {DEPTH} times as large and more. Which of the two is wrong?')
        if W['cut'] and many(W['cut']) < 3: say(f'"cut" says in a line which edge or which thing cuts or covers them, not {W["cut"]!r}')
        cam, at = u.get('camera'), {q['who']: q['stands'] for q in u.get('people', ()) if 'stands' in q}
        for w in dict.fromkeys(w for part in re.split(r'[,;.]', W['cut']) if re.search(r'\bedge\b', part, re.I) for w in named_in(part, H) if w in at and isinstance(cam, list)):
            (x, y), k = at[w], H[w] * cam[2] * 9 / 16             # from the hair to the shoes inside the frame: then no edge cuts anything
            if abs(x - cam[0]) + k < cam[2] / 2 and cam[1] - cam[2] * 9 / 32 < y - BODY * k and y < cam[1] + cam[2] * 9 / 32: say(f'by "cut" an edge of the picture cuts {w}, by the camera {w} is whole in it. Go nearer, or to the side')
    return bad, reasons


def staging(home, b):
    """No theatre. Two people whole, side by side and equally far away are the weakest picture one can plan. The same moment in depth, one near, large and cut by the edge, the other far behind something, won 9 to 15 points with judges who did not know
    which was which; a camera that only goes closer won nothing. So the plan says who is near before anybody draws, and whoever is seen from head to foot does something. [(FAULT or LOOK, where, words)]"""
    S, shots, fps = b['setups'], b['shots'], b.get('fps', 24); wrong, reasons = depth_said(home, b); out = [('FAULT', *q) for q in wrong]; free, found_, whole = None, {}, []
    numbered = lambda I: f"shot{'s' * (len(I) > 1)} {listed([str(i + 1) for i in I])}"; level = lambda x: max(x.values()) < DEPTH * min(x.values()); pair = {}
    for i, s in enumerate(shots):
        k, u = s['setup'], S[s['setup']]; X = [x for x in sizes(home, u, s) if x] if not s.get('clip') and s['setup'] not in reasons else []; two = [x for x in X if len(x) > 1]
        row = next((x for x in two if max(x.values()) < KNEES and level(x)), None)
        flat = next((x for x in two if not (min(x.values()) >= CLOSE or u.get('close') and max(x.values()) >= CLOSE) and (level(x) or not all(str(u.get(f) or '').strip() for f in ('near', 'far', 'cut')))), None)
        seen = next((L for x in X if max(x.values()) < WHOLE and (L := sorted(w for w in x if to_the_feet(home, u, s, w, x[w])))), None)
        if side := next((L for x in two if not level(x) and max(x.values()) < KNEES and len(L := sorted(w for w in x if max(x.values()) < DEPTH * x[w])) > 1), None): pair.setdefault(k, side)
        if not (row or flat or seen): continue
        if free is None and u.get('master'): free = i; continue      # the picture that shows the place, once
        if row or flat: found_.setdefault((k, bool(row)), (row or flat, []))[1].append(i)
        if seen and not row: whole.append((i, seen))
    done, told = finished(home, b) if found_ or whole else set(), {}
    for (k, row), (x, I) in found_.items():
        u, new, names = S[k], [i for i in I if i not in done], sorted(x); told.setdefault('a stage' if row else 'two people without near and far', []).extend(i for i in I if i in done)
        if not new: continue
        # who should be near: whom the shot is about, and that is seldom the one who speaks
        speaks = {w: sum(max(0, min(q['stop'], shots[i]['stop']) - max(q['first'], shots[i]['first'])) for q in b.get('lines', ()) if q['who'] == w for i in new) for w in names}
        a = next((w for w in (*(shots[i].get('on') for i in new), u.get('favours')) if w in x), None) or min(names, key=speaks.get); z = listed([w for w in names if w != a])
        at = {q['who']: q['stands'][0] for q in u.get('people', ()) if 'stands' in q}; side = 'right' if any(at.get(a, 0) > at[w] for w in names if w in at) else 'left'
        lacks = [json.dumps(f) for f in ('near', 'far', 'cut') if not str(u.get(f) or '').strip()]; heads = ', '.join(f"{w} {u['heads'].get(w, x[w]):.2f}" for w in names)
        out.append(('FAULT', f'{new[0] + 1} {k}', (f'a stage: {listed(names)} whole, side by side and equally large ({heads})' if row else f'no depth: {listed(names)} are equally large ({heads})' if level(x) else f'no depth said: {listed(names)} are in one picture, and {listed(lacks)} {"are" if len(lacks) > 1 else "is"} missing')
                    + (f', also in {numbered(new[1:])}' if new[1:] else '') + '. One near and large, cut by the edge of the picture: the one whose feeling the shot is about, not the one who speaks. The other far, a third to a half as large, behind a table, a wall, a door. Then the set-up says it: '
                    + f'"near": "{a}", "far": "{z}", "cut": "the {side} edge cuts {a} at the hip, a table covers {z} to the waist", and in "heads" the near one is {DEPTH} times as large and more. '
                    + (('The picture of the whole place may be a stage once in a scene' + (f', and that was shot {free + 1}. ' if free is not None else ' ("master"). ')) if row else f'"close" is a picture with heads of {CLOSE} and more. ' if u.get('close') else '') + 'Is the row itself the point (a parade, a joke, two who hold each other)? "stage": "why"'))
    for i, names in whole:
        s, t = shots[i], (shots[i]['stop'] - shots[i]['first']) / fps
        lazy = s.get('reason') != 'ACTION' and not s.get('fluid') and not acts(s.get('whole'), [w for u in S.values() for w in u['heads']])
        if not lazy and t >= STANDS: continue
        if i in done: told.setdefault('somebody whole who only stands there', []).append(i); continue
        out.append(('FAULT', f"{i + 1} {s['setup']}", f'from head to foot one sees {listed(names)}, ' + ' and '.join([f'for {t:.1f} s: a whole person needs {STANDS} s to be read'] * (t < STANDS) + ['nobody has said what the body does. One clear action: "reason": "ACTION", or "whole": "she swings the case onto the cart"' + (f', not {s["whole"]!r}' if s.get('whole') else '')] * lazy)
                    + '. Or cut above the knee, or let something cover the legs ("cut" of the set-up says what)'))
    if len(whole) > max(1, len(shots) / ONE_IN):
        I = [i for i, _ in whole]; words = f'{len(I)} of {len(shots)} shots show somebody from head to foot ({numbered(I)})'
        if set(I) <= done: told.setdefault('too many whole people', []).extend(I)
        else: out.append(('FAULT', 'scene', f'too many whole people: {words}. One in {ONE_IN} is enough, beside one picture of the whole place. Cut the others above the knee, or let something stand before the legs: of 27 real frames of whole figures 17 show no foot'))
    for k, names in pair.items(): out.append(('LOOK', f'set-up {k}', f'somebody is far away, but {listed(names)} still stand side by side, whole and equally large. Is one of them near enough?'))
    rows = [i for i, s in enumerate(shots) if s['setup'] in reasons]
    if len(rows) > max(2, len(shots) / 4): out.append(('LOOK', 'scene', f'{len(rows)} of {len(shots)} shots are a row with a reason ({numbered(rows)}). Is each of them the point, or has the scene become a stage?'))
    if told := {k: sorted(set(I)) for k, I in told.items() if I}: out.append(('LOOK', 'scene', 'drawn before anybody asked this, so it is only said: ' + '; '.join(f'{numbered(I)}: {k}' for k, I in told.items()) + '. Planned or drawn again they are refused: stage them in depth then (systems/1-cut.md)'))
    return out


def seen_by(setup, shot):
    """Where the camera of a shot ends."""
    return shot.get('to') or setup.get('camera')


def kind_of(text, names):
    """The same message about somebody else, or with other numbers, is the same kind of message: its first four words without names, numbers and what stands in brackets."""
    text = re.sub(r'"[^"]*"|\([^)]*\)', ' ', text)
    if names: text = re.sub(r'\b(' + '|'.join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r')\b', ' ', text)
    return ' '.join(re.findall(r'[^\W\d_]+', text.lower())[:4])


def check(path):
    """The rules of systems/1-cut.md, printed. FAULT: change the board. LOOK: a person decides."""
    head, seen_marks, out = found(path)
    print(head)
    for x in seen_marks: print(x)
    for x in out: print('  %-6s %-9s %s' % x)
    if not out: print('  nothing to object')
    return sum(x[0] == 'FAULT' for x in out)


def found(path):
    """-> (the scene in one line, what must be seen because of the marks, [(FAULT, LOOK or MEANT, where, words)])"""
    b = load(path); shape(b, path); fps = b.get('fps', 24); S = b['setups']; shots = b['shots']; out = []; seen_marks = []
    fault = lambda where, text: out.append(('FAULT', where, text))
    look = lambda where, text: out.append(('LOOK', where, text))
    lines = b.get('lines', []); main = [s for s in shots if not S[s['setup']].get('aside')]
    seconds = lambda s: (s['stop'] - s['first']) / fps; stood = set(); warm = b.get('heat', 'talk'); heat = HEAT[warm]; calm_style = limited.style(Path(path).resolve().parent.parent)

    for i, s in enumerate(shots):
        n = f"{i + 1} {s['setup']}"; new = S[s['setup']]; at = s['first']; t = seconds(s)
        old = S[shots[i - 1]['setup']] if i else None; why = s.get('reason')
        if i and shots[i - 1]['stop'] != at: fault(n, 'gap or overlap with the shot before')
        # 1 the reason, and the proof that goes with it
        if why not in REASONS: fault(n, f'no reason from the list ({why})')
        if not s.get('because'): fault(n, 'the reason has no sentence')
        if why == 'NEW' and old and new['place'] == old['place']: fault(n, 'NEW, but the place is the same')
        if why == 'TURN' and not any(abs(x['first'] - at) <= fps for x in b['beats']): fault(n, 'TURN, but no beat begins here')
        if why == 'ACTION' and not (s.get('move') and s['move'][0] < at < s['move'][1]): fault(n, 'ACTION, but no movement runs over the cut')
        if why == 'WHERE' and not new.get('master'): fault(n, 'WHERE, but this is not a picture of the whole place')
        if why == 'REACT':
            first = [l['first'] for l in lines if l['who'] == s.get('on') and l['stop'] > at]
            if not s.get('on'): fault(n, 'REACT, but on whom?')
            elif first and min(first) - at < fps // 2: fault(n, f"REACT, but {s['on']} speaks at once: this is only 'next speaker'")
        # 2 a clear change of picture
        if old:
            both = set(new['heads']) & set(old['heads'])
            if s['setup'] == shots[i - 1]['setup']: fault(n, 'cut to the same picture')
            elif both and old['place'] == new['place']:
                p, q = (x.get('favours') or max(x['heads'], key=x['heads'].get) for x in (new, old))
                if p == q:
                    r = new['heads'][p] / old['heads'][p]; r = max(r, 1 / r); a = abs(new['angle'] - old['angle'])
                    if not (r >= STEP or (r >= STEP_WITH_ANGLE and a >= ANGLE)):
                        fault(n, f'nearly the same picture of {p}: {r:.2f} times, {a} degrees')
                elif set(new['heads']) == set(old['heads']) and min(new['heads'].values()) > 0 < min(old['heads'].values()):      # the same people again, and only the one who is a little larger has changed: that made it look like another picture
                    far = [max(new['heads'][w] / old['heads'][w], old['heads'][w] / new['heads'][w]) for w in both]; a = abs(new['angle'] - old['angle'])
                    if all(not (r >= STEP or r >= STEP_WITH_ANGLE and a >= ANGLE) for r in far):
                        fault(n, f"nearly the same picture of {listed(sorted(both))}: at most {max(far):.2f} times, {a} degrees. The same people a little closer or from a little beside is a jump, no cut")
            # somebody alone, and after the cut the same person alone: from another side it looks as if they had turned round (references/staging.md)
            if s['setup'] != shots[i - 1]['setup'] and old['place'] == new['place'] and len(both) == 1 and set(new['heads']) == set(old['heads']) == both and why not in ('ACTION', 'BLOW', 'WHERE'):
                look(n, f"from {(w := min(both))} alone to {w} alone. Can the camera follow in one shot, or can somebody or something stand between the two?")
            # the same piece of the same painting, whoever stands in it
            if s['setup'] != shots[i - 1]['setup'] and painting(old) == painting(new) and (r := same_piece(seen_by(old, shots[i - 1]), new.get('camera'))): fault(n, f"nearly the same piece of the painting {painting(new)}: {r[0]:.2f} times, moved by {r[1] * 100:.0f} percent of the width. Go clearly nearer or wider, look elsewhere, or do not cut")
            # 3 the line between the people
            if new['place'] == old['place'] and new.get('line') == old.get('line'):
                if not (0 <= new['angle'] <= 180 and 0 <= old['angle'] <= 180): fault(n, 'the camera crosses the line')
        for who, high, head in feet(Path(path).resolve().parent.parent, new, s):
            if behind_a_counter(Path(path).resolve().parent.parent, new, s, who): continue
            fault(n, f'the lower edge cuts the {"feet" if high > -.6 else "shin"} of {who}. Show whole shoes with ground under them (look lower, for example "camera": [{seen_by(new, s)[0]:g}, {seen_by(new, s)[1] + (GROUND - high) * head + 3:.0f}, {seen_by(new, s)[2]:g}], or wider), or cut above the knee')
        for who, up, tall, more in floors(Path(path).resolve().parent.parent, new, s, ledger(b)[1](at + 2)) + floors(Path(path).resolve().parent.parent, new, s, ledger(b)[1](s['stop'] - 1)):
            if (who, s['setup']) in stood: continue
            stood.add((who, s['setup'])); others = 'the others' if more > 2 else 'the other'; times = f'{tall:.1f} times as tall' if tall < 5 else 'far too tall'
            look(n, f'{who} stands {up:.1f} m higher than {others} or is {times}: is there something under these feet? If yes, say so in "states": "posture": "stands on the stairs". If not, change "stands" or "away"' if up > 0 else
                 f'{who} stands {-up:.1f} m lower than {others} or is only {tall:.1f} times as tall: does the floor go down there? If yes, say so in "states": "posture": "stands on the lower step". If not, change "stands" or "away"')
        for who, tall, part, up in crowns(Path(path).resolve().parent.parent, new, s):
            if 'stands' in str(ledger(b)[1](at + 2).get(who, {}).get('posture', 'stands')): look(n, f'the upper edge cuts {100 * part:.0f} % of the head of {who}, who stands upright and is {tall:g} m tall. Camera {up:.0f} points higher (y smaller), or wider. If {who} bends or ducks here, say so in "states"')
        # 5 length; 6 inside a sentence
        if t < 2 and why not in ('BLOW', 'LOOK', 'ACTION'): fault(n, f'{t:.1f} s is under 2 s')
        for l in lines:
            if l['first'] + 6 < at < l['stop'] - 6:
                if why not in ('LOOK', 'REACT', 'TURN', 'ACTION', 'SEE', 'BLOW'): fault(n, 'cut inside a sentence without a reason that allows it')
                if any(w[1] < at < w[2] for w in l.get('words', [])): look(n, 'cut inside a word')
        # 7 is it alive, and one thing at a time
        ev = [at] + sorted(e[0] for e in s.get('alive', [])) + [s['stop']]
        if any(not at <= e <= s['stop'] for e in ev): fault(n, 'an event lies outside the shot')
        heard_too = sorted([*ev, *(min(s['stop'], max(at, l[k])) for l in lines for k in ('first', 'stop') if l['stop'] > at and l['first'] < s['stop'])]) if calm_style else ev      # limited animation: while somebody talks, everything else may stand
        gap = max(y - x for x, y in zip(heard_too, heard_too[1:])) / fps
        if gap > heat['gap']: fault(n, f"nothing new for {gap:.1f} s, with the heat \"{warm}\" at most {heat['gap']}")
        if any(y - x < fps // 3 for x, y in zip(ev[1:], ev[2:-1])): look(n, 'two events within 8 pictures')
        # a body that flows is a treat: short, once in a scene, and the shots beside it are calm
        long, dance = s['stop'] - at, next((m[0] for e in s.get('alive', []) for m in [DANCE.search(str(e[1]))] if m), None)
        if s.get('fluid') and not FLOWS[0] <= long <= FLOWS[1]: fault(n, f'it flows for {long} pictures, from {FLOWS[0]} to {FLOWS[1]} are right. ' + ('Make it two shots: first near and calm, then the room and the turns' if long > FLOWS[1] else 'Nobody sees it in so short a time'))
        if s.get('fluid') and i and shots[i - 1].get('fluid'): fault(n, 'two shots that flow lie side by side. Between them one is calm: a face, a hand, those who watch')
        if not s.get('fluid') and dance and long > FLOWS[1]: look(n, f'"{dance}" for {long} pictures. A movement that flows is {FLOWS[0]} to {FLOWS[1]} pictures long ("fluid": "why"). Longer ones become two: first near and calm, then the room and the turns')
        # 8 the camera
        c = s.get('camera')
        if c:
            if 'to' in c: fault(n, '"to" stands inside "camera". It belongs beside it, as a field of the shot')
            elif c['kind'] == 'follow' and not c.get('who') and len({q['who'] for q in rows_of(new, s, 'people', 'who')}) != 1: fault(n, 'whom does the camera follow? "camera": {"kind": "follow", "who": "ann", "first": ..., "stop": ...}. It goes as fast as this person, and stops with them')
            elif c['kind'] == 'reveal' and not s.get('to'): fault(n, f'a camera that {c["kind"]}s needs "to": [x, y, width], a field of the shot beside "camera": where the picture ends')
            if c['kind'] not in ('follow', 'reveal', 'push'): fault(n, f"camera move without a kind ({c['kind']})")
            if i and shots[i - 1].get('camera'): fault(n, 'two moving cameras in a row')
            if c['kind'] == 'push':
                if (c['stop'] - c['first']) / fps < 3: fault(n, 'push faster than 3 s')
                if c.get('percent', 99) > 15: fault(n, 'push larger than 15 percent')
                if c['first'] - at < fps // 2 or s['stop'] - c['stop'] < fps // 2: fault(n, 'push without half a second of stillness at both ends')
                if why != 'TURN' and not any(abs(x['first'] - c['first']) <= fps * 8 for x in b['beats']): look(n, 'push without a turn')

    for x in ledger(b)[0]: fault('states', x)
    for i, x in unknown_aims(Path(path).resolve().parent.parent, b): fault(f"{i + 1} {shots[i]['setup']}", x)
    for i, x in unknown_words(Path(path).resolve().parent.parent, b): fault(f"{i + 1} {shots[i]['setup']}", x)
    for i, x in over_the_cuts(path, b): look(f"{i + 1} {shots[i]['setup']}", x)
    for level, i, text in marked(path, b):
        if level == 'SEE': seen_marks.append(f"  must be seen in {i + 1} {shots[i]['setup']}: {text}")
        else: (fault if level == 'FAULT' else look)(f"{i + 1} {shots[i]['setup']}" if i is not None else 'marks', text)
    # what somebody holds is where this person is
    drawn = {q.get('name', q['thing']) for s in shots for q in rows_of(S[s['setup']], s, 'things', 'thing')}; then = ledger(b)[1]
    for x, line in by_hand(b, Path(path).resolve().parent.parent): look('scene', f'the {x} has an x and y of its own in several paintings: one of them is wrong soon, or it is forgotten in a shot. Say its spot once, and every shot that shows it has it: "lies": [{line}] (scripts/lies.py)')
    for i, s in enumerate(shots):
        there = {q.get('name', q['thing']) for q in rows_of(S[s['setup']], s, 'things', 'thing')}; people = {q['who'] for q in rows_of(S[s['setup']], s, 'people', 'who')}; n = f"{i + 1} {s['setup']}"; both = [{(w, v[k]) for w, v in then(f).items() for k in ('left hand', 'right hand') if v.get(k) in drawn} for f in (s['first'] + 2, s['stop'] - 1)]
        for w, x in sorted(both[0] & both[1]):
            if x in there and w not in people: look(n, f'the {x} is in this picture, but by the states it is in the hand of {w}, who is not. Put {w} in, or let {w} lay it down')
            if x not in there and w in people and not S[s['setup']].get('close'): look(n, f'{w} holds the {x} by the states, but the shot has no row for it in "things": {{"thing": "{x}", "held": [[0, "{w} left"]]}}')
    # how did they get there? Whoever comes, a door that opens, a thing that is suddenly there: somebody must have SEEN it
    HOW = 'How did that happen? If nobody has SEEN it: one more shot, a line, or a sound that tells it (then say so in "meant")'
    names = lambda s: ({q['who'] for q in rows_of(S[s['setup']], s, 'people', 'who') if not q.get('out')} | set(S[s['setup']]['heads'])) - {q['who'] for q in s.get('people', []) if q.get('out')}
    whole = {}                                                 # painting -> who was in the last picture of the whole place, and on which picture it ended
    for i, s in enumerate(shots):
        new, n = S[s['setup']], f"{i + 1} {s['setup']}"; seen = names(s)
        if (old := whole.get(new['place'])):
            for w in sorted(seen - old[0]):
                if i and w not in told_of(b, old[1], s['first'] + 12, w): look(n, f'{w} is here, but not in the last picture of the whole place. {HOW}')
        whole.setdefault(new['place'], None)
        if new.get('master'): whole[new['place']] = (seen, s['stop'])
        elif whole.get(new['place']): whole[new['place']] = (whole[new['place']][0] | seen, whole[new['place']][1])
    shown = lambda s: names(s) | {x for q in rows_of(S[s['setup']], s, 'things', 'thing') for x in (q['thing'], q.get('name'))}
    for c in (b.get('states') or {}).get('changes', ()):
        i = next((i for i, s in enumerate(shots) if s['first'] <= c.get('at', -1) < s['stop']), None)
        if i is None or c['who'] in shown(shots[i]) or c['who'] in told_of(b, c['at'] - 48, c['at'] + 48, c['who']): continue
        after = next((s for s in shots[i + 1:] if c['who'] in shown(s)), None)
        if after: look(f"{shots.index(after) + 1} {after['setup']}", f"{c['who']}: {c['what']} is \"{c.get('to')}\" now, and it changed on picture {c['at']}, where one does not see {c['who']}. {HOW}")
    # 9 how much of the time something moves, as far as the plan can tell: a movement, a mouth, a small event, a camera, weather
    calm = []
    for i, s in enumerate(shots):
        new, a, z = S[s['setup']], s['first'], s['stop']; on = set()
        if s.get('effects') or new.get('effects') or lives(Path(path).resolve().parent.parent, new, s): on = set(range(a, z))
        seen = {q['who'] for q in rows_of(new, s, 'people', 'who')} | set(new['heads'])
        for x, y in ([s['move'][:2]] if s.get('move') else []) + [(e[0], e[0] + SMALL_MOVE) for e in s.get('alive', [])] + [(l['first'], l['stop']) for l in lines if l['who'] in seen] + ([(s['camera']['first'], s['camera']['stop'])] if {'first', 'stop'} <= set(s.get('camera') or {}) else []): on |= set(range(max(a, int(x)), min(z, int(y))))
        calm.append((1 - len(on) / max(1, z - a), i, z - a))
    rest = sum(c * n for c, _, n in calm) / max(1, sum(n for *_, n in calm))
    if calm_style:
        import limited_plan
        out += limited_plan.board(b, Path(path).resolve().parent.parent, calm_style)
    elif rest > heat['plan']: look('scene', f"by this plan nothing moves for {100 * rest:.0f} % of the time, with the heat \"{warm}\" at most {100 * heat['plan']:.0f} (professional films 4 to 14 %, a quiet talk up to 55). Stillest: " + ', '.join(f"{i + 1} {shots[i]['setup']} ({100 * c:.0f} %)" for c, i, _ in sorted(calm, reverse=True)[:3]) + '. Give people small movements with a cause (in "alive": the weight goes onto the other foot, a breath, a look), and wide pictures something of their own (wind, rain, light, somebody far away)')
    out += staging(Path(path).resolve().parent.parent, b)
    # the scene as a whole
    total = sum(map(seconds, main)); mean = total / len(main); lo, hi = AVERAGE[b['kind']]
    stay = sum(painting(S[a['setup']]) == painting(S[z['setup']]) for a, z in zip(shots, shots[1:]) if z['reason'] != 'ACTION')
    if stay > max(1, STAY * (len(shots) - 1)): look('scene', f'{stay} of {len(shots) - 1} cuts stay in the same painting (professional films: 1 in 20). Paint the other side of the place for one of the set-ups ("painting")')
    spread = (sum((seconds(s) - mean) ** 2 for s in main) / len(main)) ** .5 / mean
    if len(main) >= 6 and spread < SPREAD: look('scene', f'all shots are about equally long (spread {spread:.2f}, professional films .62 to .83). Let one picture stand and others be short')
    used = [s['setup'] for s in main]; letters = sorted(set(used)); back = sum(u in used[:k] for k, u in enumerate(used) if k)
    if not lo <= mean <= hi: (look if mean > hi or len(main) < 9 and .8 * lo <= mean else fault)('scene', f"average shot {mean:.1f} s, for {b['kind']} {lo} to {hi}. " + ('Too many cuts: put both faces in one picture, or let the answer come in the picture that stands already' if mean < lo else 'Long pictures are no fault as long as something new comes in them. But is there a moment when we need the other face?'))
    allowed = min(8, 2 + b['people'] - (b['people'] > 2) + round(total / 45) + (2 if b['people'] < 3 else 1))
    if len(letters) > allowed: look('scene', f'{len(letters)} set-ups, expected at most {allowed}')
    if total > 40 and back / max(1, len(main) - 1) < .4: fault('scene', f'only {back} of {len(main) - 1} cuts come back to a picture we know. Use fewer set-ups')
    if total > 60 and max(map(seconds, main)) < 8: fault('scene', 'no picture stands for 8 s')
    if not any(S[u].get('master') for u in used[:3]): fault('scene', 'the whole place is not seen in the first three shots')
    for k in range(len(shots) - 4):
        five = {s['setup'] for s in shots[k:k + 5]}
        if len(five) == 2 and not any(S[u].get('aside') for u in five): fault(f'{k + 1} to {k + 5}', 'five pictures of ping-pong')
    if sum(bool(s.get('camera')) for s in shots) > max(1, len(shots) / 8): fault('scene', 'more than one moving camera in eight shots')
    if sum(s.get('camera', {}).get('kind') == 'push' for s in shots) > 1: fault('scene', 'more than one push')
    if sum(bool(s.get('fluid')) for s in shots) > max(1, total / 90): look('scene', 'more than one shot that flows: a treat that comes often is none')
    if sum(s['reason'] == 'BLOW' for s in shots) > max(1, total / 60): fault('scene', 'too many cuts meant to be felt')
    close = [s for s in main if S[s['setup']].get('close')]
    if len(close) > max(2, total / 40): fault('scene', f'{len(close)} close shots: they lose their value')
    length = sorted(map(seconds, main))
    head = (f"\n{b['scene']}: {len(shots)} shots, {(shots[-1]['stop'] - shots[0]['first']) / fps:.1f} s, average {(shots[-1]['stop'] - shots[0]['first']) / fps / len(shots):.1f} s"
          f" (without cutaways {len(main)} shots, average {mean:.1f}, middle {length[len(length) // 2]:.1f}, {length[0]:.1f} to {length[-1]:.1f}), "
          f"{len(letters)} set-ups, {back} of {len(main) - 1} cuts come back, {sum(bool(s.get('camera')) for s in shots)} moving cameras")
    names_ = {str(x) for u in S.values() for x in [*u.get('heads', {}), u.get('place'), u.get('painting'), *(q.get('thing') for q in u.get('things', ()))]} | {str(q[k]) for s in shots for q in [*s.get('people', ()), *s.get('things', ())] for k in ('who', 'thing', 'name') if k in q}
    for k, reason in (b.get('meant') or {}).items():           # an exception has a reason, and it is printed every time
        hit = [i for i, x in enumerate(out) if k.lower().strip() in f'{x[1]} {x[2]}'.lower()]
        kinds = {kind_of(out[i][2], names_) for i in hit}
        if len(kinds) > 1: out.append(('FAULT', 'meant', f'the words "{k}" would let through {len(kinds)} different messages ({"; ".join(sorted(kinds)[:3])} ...). Name one of them')); continue
        if not hit: out.append(('LOOK', 'meant', f'no message has the words "{k}" any more. Take the row away'))
        for i in hit: out[i] = ('MEANT', out[i][1], f'{out[i][2]} BECAUSE: {reason}')
    return head, seen_marks, out


def told_of(b, first, stop, who):
    """[who] if a line or a sound between these pictures names this person or thing, or belongs to them; otherwise []."""
    said = [q for q in b.get('lines', ()) if first <= q['first'] < stop and (q['who'] == who or who.lower() in str(q.get('text', '')).lower())]
    heard_ = [q for q in b.get('sounds', ()) if who.lower() in f"{q.get('sound')} {q.get('how')} {q.get('at')}".lower() and (not isinstance(q.get('at'), (int, float)) or first <= q['at'] < stop)]
    return [who] if said or heard_ else []


def ledger(b, before=None):
    """Who has what, in which posture, at every moment. Returns what is wrong, and a function: picture -> states."""
    q, bad = b.get('states') or {}, []
    now = {w: dict(v) for w, v in (q.get('start') or {}).items()}; history = [(-1, json.loads(json.dumps(now)))]
    if not now:
        if any(s.get('people') for s in b['setups'].values()): bad.append('"states" is empty: who stands, sits or lies, and what is in each hand at the start? (systems/2-state.md)')
        return bad, lambda f: {}
    for w, v in (before or {}).items():
        for k in v:
            if w in now and k in now[w] and now[w][k] != v[k] and not (k in TOLD and '' in (v[k], now[w][k])) and not str(q.get('meanwhile', '')).strip(): bad.append(f'{w}, {k}: "{v[k]}" at the end of the scene before, "{now[w][k]}" here. Say in "meanwhile" what happened, or repair one of them')
    def hands(f):
        held = {}
        for w, v in now.items():
            for k in ('left hand', 'right hand'):
                x = v.get(k, 'empty')
                if x not in ('empty', '-', ''): held.setdefault(x, []).append((w, k))
        for x, where in held.items():
            if len({w for w, _ in where}) > 1: bad.append(f'picture {f}: {x} is in two hands: ' + ' and '.join(f'{w}, {k}' for w, k in where) + '. Whoever gives it away has an empty hand afterwards')
    hands(0); last = 0
    for c in sorted(q.get('changes', ()), key=lambda c: c.get('at', 0)):
        miss = [k for k in ('at', 'who', 'what', 'from', 'to', 'because') if str(c.get(k, '')).strip() == '']
        if miss: bad.append(f'a change at {c.get("at", "?")}: {", ".join(miss)} missing'); continue
        if c['at'] != last: hands(last); last = c['at']
        old = now.setdefault(c['who'], {}).get(c['what'])
        if old is None: bad.append(f'picture {c["at"]}: {c["who"]} has no "{c["what"]}" at the start of the scene')
        elif old != c['from']: bad.append(f'picture {c["at"]}: {c["who"]}, {c["what"]} is "{old}", but the change says from "{c["from"]}"')
        now[c['who']][c['what']] = c['to']; history.append((c['at'], json.loads(json.dumps(now))))
    hands(last)
    for w in {who for s in b['setups'].values() for who in s.get('heads', {})} - set(now): bad.append(f'{w} is in the picture, but not in "states"')
    return bad, lambda f: [s for a, s in history if a <= f][-1]


def own_marks(b):
    """The marks of one storyboard: those in "states": "marks", and every change of the ledger whose end is such a word ("from": "whole", "to": "broken"). (shot from 0 on, mark), what is wrong."""
    q, out, bad = b.get('states') or {}, [], []; shots = b.get('shots', ()); S = b.get('setups', {}); there = lambda i: S.get(shots[i].get('setup'), {}).get('place')
    for m in q.get('marks', ()):
        if not isinstance(m, dict) or not all(str(m.get(k, '')).strip() for k in ('what', 'is', 'from', 'because')): bad.append(f'a mark is {{"what": "window", "is": "broken", "from": 5, "because": "the hammer"}}, not {json.dumps(m)}'); continue
        if m['is'] not in MARKS: bad.append(f"the mark of {m['what']}: \"is\" is one of {', '.join(MARKS)}, not {m['is']!r}. More words belong into \"how\""); continue
        if not isinstance(m['from'], int) or not 1 <= m['from'] <= len(shots): bad.append(f"the mark of {m['what']}: \"from\" is the number of the shot in this scene from which on it holds, 1 to {len(shots)}, not {m['from']!r}"); continue
        out.append((m['from'] - 1, {**m, 'place': m.get('place') or there(m['from'] - 1)}))
    for c in q.get('changes', ()):
        i = next((i for i, s in enumerate(shots) if s['first'] <= c.get('at', -1) < s['stop']), None)
        if i is not None and c.get('to') in MARKS and c['to'] != 'open': out.append((i, {'what': c['who'], 'is': c['to'], 'from': i + 1, 'because': c.get('because', ''), 'place': there(i)}))
    return sorted(out, key=lambda x: x[0]), bad


def in_story(files):
    """The storyboards in the order of the story, not of the film. A scene that goes back in time says before which one it plays: "states": {"before": "1-ball"}."""
    out = []
    for f in files:
        try: name = (load(f).get('states') or {}).get('before')
        except Wrong: name = None                              # that scene is checked by itself
        out.insert(next((i for i, g in enumerate(out) if g.stem == name), len(out)), f)
    return out


def marks_at(path, b):
    """For every shot of a scene: the marks that hold there, those of earlier scenes too. [[mark, ...], ...]. A mark holds on a person everywhere, on a thing in its place."""
    path = Path(path); now, S = {}, b['setups']                # (place or None for a person, what) -> {word: mark}
    persons = lambda x: {w for u in x.get('setups', {}).values() for w in u.get('heads', {})} | {q.get('who') for u in x.get('setups', {}).values() for q in u.get('people', ())}
    def put(m, who, scene):
        k = (None if m['what'] in who else m['place'], m['what'])
        if m['is'] == 'whole': now.pop(k, None)
        else: now.setdefault(k, {})[m['is']] = {**m, 'scene': scene}
    every = set(persons(b)); files = in_story(sorted(path.parent.glob('*.json'))) if path.parent.name == 'boards' else []
    for f in files:
        if f.name == path.name: break
        try: x = load(f); every |= persons(x); [put(m, every, f.stem) for _, m in own_marks(x)[0]]
        except (Wrong, KeyError, TypeError, AttributeError): continue      # that scene is checked by itself
    out, mine = [], own_marks(b)[0]
    for i, s in enumerate(b['shots']):
        for j, m in mine:
            if j == i: put(m, every, '')
        u = S[s['setup']]; here = set(u.get('heads', {})) | {q['who'] for q in rows_of(u, s, 'people', 'who')}
        out.append([m for (place, what), words in now.items() for m in words.values() if (what in here if place is None else place == u['place'])])
    return out


def said_of(m):
    return f"{m['what']} {'has been moved' if m['is'] == 'moved' else m['is']}" + (f" ({m['how']})" if m.get('how') else '')


def marked(path, b):
    """What must be seen in every later shot, and what the programs can know about it: [(SEE, FAULT or LOOK, shot, words)]. They know names of drawings, states and places; everything else is a question for the eye."""
    out, S, shots = [('FAULT', None, x) for x in own_marks(b)[1]], b['setups'], b['shots']; asked = set()
    if back := (b.get('states') or {}).get('before'):
        shown = sorted(f.stem for f in Path(path).parent.glob('*.json') if f.name < Path(path).name)
        if back not in shown: out.append(('FAULT', None, f'"before": {json.dumps(back, ensure_ascii=False)} is no scene that the film has shown by then. There are: {", ".join(shown) or "none"}'))
    begins = {}
    for i, L in enumerate(marks_at(path, b)):
        s, u = shots[i], S[shots[i]['setup']]
        if not L: continue
        out.append(('SEE', i, '; '.join(said_of(m) + (f" since shot {m['from']}" + (f" of {m['scene']}" if m['scene'] else '')) + f": {m['because']}" for m in L)))
        for m in L:
            what, word = m['what'], m['is']; key = (what, word); first = not m['scene'] and m['from'] - 1 == i
            things = [q for q in rows_of(u, s, 'things', 'thing') if what in (q['thing'], q.get('name'))]; people = [q for q in rows_of(u, s, 'people', 'who') if q['who'] == what and not q.get('out')]
            state = {**u.get('state', {}), **s.get('state', {})} if isinstance(u.get('state', {}), dict) and isinstance(s.get('state', {}), dict) else {}
            tells = lambda v: word in json.dumps(v, ensure_ascii=False).lower() or str(m.get('how') or '-').lower() in json.dumps(v, ensure_ascii=False).lower()
            begins.setdefault(key, i)
            if first: continue                                 # here it happens
            since = f"it is {word} since shot {m['from']}{' of ' + m['scene'] if m['scene'] else ''}"
            if word == 'gone':
                if things or people: out.append(('FAULT', i, f'{what} is back in the picture, but {since}. Take the row out ({{"{"who" if people else "thing"}": "{what}", "out": true}}), or bring it back with a mark "is": "whole" and a reason'))
                elif not tells(state) and word not in painting(u): out.append(('ASK', i, f'{what} is gone'))
            elif word == 'moved':
                spot = lambda q: json.dumps([q.get(k) for k in ('on', 'x', 'y', 'at', 'stands', 'held', 'hand')])
                old = [spot(q) for t in shots[:max(0, m['from'] - 1)] if not m['scene'] and S[t['setup']]['place'] == u['place'] for q in rows_of(S[t['setup']], t, 'things', 'thing') if what in (q['thing'], q.get('name'))]
                if any(spot(q) in old for q in things): out.append(('FAULT', i, f'{what} stands where it stood before, but {since}'))
                elif not things: out.append(('ASK', i, f'{what} is not at its old place'))
            elif things or people:
                rows = things or people
                if any(tells(q) or tells(state) for q in rows): continue
                if things: out.append(('FAULT', i, f'{what} is drawn as before, but {since}. Give the row a drawing or a state that says so: "state": {{"{word}": true}}'))
                else: out.append(('ASK', i, f'{what} is {word}'))
            else:                                              # a part of the painting
                same = next((k + 1 for k, t in enumerate(shots[:0 if m['scene'] else m['from'] - 1]) if painting(S[t['setup']]) == painting(u) and {**S[t['setup']].get('state', {}), **t.get('state', {})} == state), None)
                if tells(state) or word in painting(u).lower(): continue
                if same: out.append(('FAULT', i, f'the painting {painting(u)} is the same as in shot {same}, where {what} was still whole, but {since}. Paint this side once more ("painting": "{painting(u)}_{word}"), or lay a thing over the place: {{"thing": "{what}-{word}", ...}}' if not laid_over(u, s, what, word) else ''))
                elif not laid_over(u, s, what, word): out.append(('ASK', i, f'{what} is {word}'))
    ask = {}
    for level, i, text in out:
        if level == 'ASK': ask.setdefault(text, []).append(f"{i + 1} {shots[i]['setup']}")
    out = [x for x in out if x[0] != 'ASK' and x[2]]
    if ask: out.append(('LOOK', None, 'the programs cannot see this, so look (board.py marks FILM lays the shots side by side): ' + '; '.join(f"{t}? in {', '.join(n)}" for t, n in ask.items())))
    return out


def laid_over(setup, shot, what, word):
    """A thing of its own that shows the mark: "window-broken" over the painted window."""
    return any(what.lower() in n and word in n + json.dumps(q.get('state', {})) for q in rows_of(setup, shot, 'things', 'thing') for n in [f"{q['thing']} {q.get('name', '')}".lower()])


def printed(movie, shots, wide, high):
    """Pictures out of a printed film: a function (shot, picture of it) -> picture. The film must be this storyboard, to the picture."""
    import cv2
    from night.drawing import sk
    if not Path(movie).is_file(): raise Wrong(f'there is no film {movie}')
    film, at, n = cv2.VideoCapture(str(movie)), {}, 0
    for s in shots: at[s.name] = n; n += s.n
    if (there := int(film.get(cv2.CAP_PROP_FRAME_COUNT))) != n: raise Wrong(f'{movie} has {there} pictures, the storyboard {n}. Print it again, or leave movie= out')
    def picture(s, f):
        film.set(cv2.CAP_PROP_POS_FRAMES, at[s.name] + f); ok, a = film.read()
        if not ok: raise Wrong(f'{movie}: picture {at[s.name] + f} cannot be read')
        return sk.Image.fromarray(cv2.cvtColor(cv2.resize(a, (wide, high), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGBA), sk.ColorType.kRGBA_8888_ColorType)
    return picture


def marks(home, places=(), wide=600, across=4, down=5, movie=None):
    """All shots of one place on one sheet, with the marks under each. A reader sees in one look what no single picture shows."""
    home = Path(home).resolve(); files = sorted((home / 'boards').glob('*.json')); by = {}
    if not files: raise Wrong(f'there are no boards in {home / "boards"}')
    if not (home / 'film.json').exists(): raise Wrong(f'there is no {home / "film.json"}. First: board.py film {home}')
    for number, f in enumerate(files, 1):
        b = load(f); shape(b, f)
        for i, (s, L) in enumerate(zip(b['shots'], marks_at(f, b)), 1): by.setdefault(b['setups'][s['setup']]['place'], []).append((f'{number}{i:02d}', L, ', '.join(m['what'] for m in L if not m['scene'] and m['from'] == i)))
    if bad := set(places) - set(by): raise Wrong(f"no shot is in the place {', '.join(sorted(bad))}. There are: {', '.join(by)}")
    sys.path[:0] = [str(Path(__file__).resolve().parent)]
    from night import film as machine
    from night.drawing import font, sk, surface
    try: F = machine.Film(home)
    except machine.Wrong as e: raise Wrong(str(e))
    here = {s.name: s for s in F.shots}; made = []; high = round(wide * F.h / F.w); seen = printed(movie, F.shots, wide, high) if movie else lambda s, f: s.picture(f, wide / F.w); room = 104; out = home / 'out' / 'marks'; out.mkdir(parents=True, exist_ok=True)
    line = lambda c, text, x, y, size, colour: c.drawString(text, x, y, font(size), sk.Paint(AntiAlias=True, Color=colour))
    chosen = list(places) or [p for p, L in by.items() if any(m for _, m, _ in L)]
    if not chosen: print('OK no storyboard has a mark. Did nothing break, vanish or get wet in this film? If something did: "marks" in "states" (systems/2-state.md)'); return 0
    for place in chosen:
        L = [q for q in by[place] if q[0] in here]
        if len(L) < len(by[place]): print(f'  LOOK   {place}: film.json does not know all its shots. Run board.py film again')
        for page, a in enumerate(range(0, len(L), across * down), 1):
            some = L[a:a + across * down]; lines = -(-len(some) // across); q = surface(across * (wide + 10) + 10, lines * (high + room) + 10); c = q.getCanvas(); c.clear(0xfffafaf7)
            for k, (name, M, happens) in enumerate(some):
                x, y = 10 + k % across * (wide + 10), 10 + k // across * (high + room); s = here[name]
                i = seen(s, s.n - 1 if happens else s.n // 2); s.forget(); c.drawImageRect(i, sk.Rect.MakeXYWH(x, y, wide, high), sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear))
                line(c, name + (f'   here it happens: {happens}' if happens else ''), x, y + high + 22, 18, 0xff202020)
                words, rows, letters = '; '.join(map(said_of, M)) or 'nothing yet', [''], font(17)
                for w in words.split():
                    if letters.measureText(f'{rows[-1]} {w}') > wide - 8: rows.append('')
                    rows[-1] = f'{rows[-1]} {w}'.strip()
                if len(rows) > 3: rows = rows[:3]; rows[-1] += ' ...'
                for n, t in enumerate(rows): line(c, t, x, y + high + 44 + 20 * n, 17, 0xffb01818 if M else 0xff808080)
            f = out / (f'{place}.jpg' if len(L) <= across * down else f'{place}-{page}.jpg')
            try: f.write_bytes(bytes(q.makeImageSnapshot().encodeToData(sk.kJPEG, 92))); made.append(f)      # not .save(): that says nothing when the disk is full, and a sheet is announced that is not there
            except OSError as e: raise Wrong(f'this sheet could not be saved: {e}')
    print(f"OK {len(made)} sheets: " + ' '.join(map(str, made)) + f'\nLook at them yourself, then give them to somebody who has not seen the film, with one question: "{QUESTION}"'); return 0


def by_hand(b, home):
    """Things that are laid by hand into two paintings of one place, though a floor plan knows where they are: [(name, the row for "lies")]"""
    from night import plan
    found = {}
    for u in b.get('setups', {}).values():
        f = Path(home) / 'places' / f"{painting(u)}.json"; told = load(f) if f.is_file() else {}
        for q in [*u.get('things', ()), *(r for s in b.get('shots', ()) if b['setups'].get(s.get('setup')) is u for r in s.get('things', ()))]:
            if 'x' in q and 'y' in q and q.get('on') and plan.camera(told) and (at := plan.metres(told, q['x'], q['y'], told.get('high', {}).get(q['on'], 0.))):
                found.setdefault((u.get('place'), q.get('name', q['thing'])), {})[painting(u)] = {**{k: q[k] for k in ('thing', 'name') if k in q}, 'on': q['on'], 'spot': at}
    return [(x, json.dumps(next(iter(v.values())))) for (_, x), v in found.items() if len(v) > 1]


def rows_of(setup, shot, what, name):
    """The rows of the set-up, with what this shot changes. A row with the same name is completed, a new one is added, {"who": "ann", "out": true} takes it away."""
    rows = [dict(r) for r in setup.get(what, ())]; mine = list(rows); called = lambda q: q.get('name', q[name])      # mine: rows of the set-up that no row of the shot has completed yet. A second row for the same thing (in a hand, then on the counter) is a row of its own
    for r in shot.get(what, ()):
        old = next((q for q in mine if called(q) == called(r)), None) or next((q for q in mine if q[name] == r[name] and 'name' not in r), None)
        if old is not None: mine = [q for q in mine if q is not old]
        if r.get('out'): rows = [q for q in rows if q is not old]
        elif old: old.update(r)
        else: rows.append(dict(r))
    return [q for r in rows for q in one_after_the_other(r)]


def one_after_the_other(r):
    """"then": [[60, "ben-leans"], [140, "ben-nods"]]: the takes that follow in the same shot, each with the picture on which it begins. One row for each of them.
    What is different from then on stands behind the name: [140, "ben-nods", {"stands": [1450, 1340]}]."""
    out = [{k: v for k, v in r.items() if k != 'then'}]
    for at, take, *own in sorted(r.get('then', ()), key=lambda q: q[0]):
        out[-1]['leaves'] = int(at); out.append({**out[-1], **(own[0] if own else {}), 'take': take, 'from': int(at), 'enters': int(at)}); out[-1].pop('leaves')
    if len(out) > 1 and 'leaves' in r: out[-1]['leaves'] = r['leaves']
    return out


HELPERS = ('checkers', 'begun', 'mode', 'modes', 'approved', 'scenes', 'watch', 'ears', 'screening', 'about', 'special', 'movie', 'style', 'bible', 'plan', 'from the bible')      # settings in about.json, and words of a storyboard, for those who work on the film. The film machine does not know them


UNREAD = 'cannot be read'


def stamps(home):
    """What the table of the film was made from: a fingerprint for every storyboard, and one for about.json. It stands in film.json as "made_of", so that a changed board is noticed, whatever the clock of its file says."""
    def one(f):
        try: v = load(f)
        except Wrong: return UNREAD                            # somebody is writing it just now: that stops nobody
        return hashlib.sha1(json.dumps({k: x for k, x in without(v).items() if k not in ('note', *HELPERS)} if isinstance(v, dict) else v, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
    home = Path(home); about = home / 'about.json'
    return {**{f.stem: one(f) for f in sorted((home / 'boards').glob('*.json'))}, 'about.json': one(about) if about.exists() else ''}


def outdated(home):
    """{scene: why} for every storyboard that film.json does not know as it is now. {} if there is no storyboard, or everything is as it was."""
    home = Path(home); files = sorted((home / 'boards').glob('*.json')); f = home / 'film.json'
    if not files or not f.exists(): return {}
    table = load(f); then = table.get('made_of')
    if then is not None:
        now = stamps(home); gone = sorted(set(then) - set(now)); out = {q.stem: f'its storyboard {UNREAD}' if now[q.stem] == UNREAD else 'its storyboard has changed since film.json was made' if q.stem in then else 'film.json does not know this scene yet' for q in files if then.get(q.stem) != now[q.stem]}
        if gone or then.get('about.json') != now['about.json']: out.setdefault(files[0].stem, f"film.json still has the scene {', '.join(gone)}" if gone else 'about.json (voices, rooms, title) has changed since film.json was made')
        return out
    rows = {str(r.get('shot')): r for r in table.get('shots', ())}; out = {}      # a table from before there were fingerprints: compare what one can compare
    for number, q in enumerate(files, 1):
        try: b = load(q)
        except Wrong: out[q.stem] = f'its storyboard {UNREAD}'; continue
        for i, s in enumerate(b.get('shots', ()), 1):
            r, u = rows.get(f'{number}{i:02d}'), b.get('setups', {}).get(s.get('setup'), {}); takes = lambda P: [(p.get('who'), p.get('take')) for p in P]
            if r is None or r.get('frames') != s.get('stop', 0) - s.get('first', 0) or r.get('place') != (u.get('painting') or u.get('place')) or takes(r.get('people', ())) != takes(rows_of(u, s, 'people', 'who')): out[q.stem] = f'shot {number}{i:02d} is another one in film.json'; break
    return out


LIVES = 1.                      # seconds in the picture from which on somebody thinks, breathes in and nods with the own words (night/alive.py)


def film(home):
    home = Path(home); files = sorted((home / 'boards').glob('*.json')); calm_style = limited.style(home); about = load(home / 'about.json') if (home / 'about.json').exists() else {}
    about = {k: v for k, v in about.items() if k not in HELPERS}
    if not files: raise Wrong(f'there are no boards in {home / "boards"}')
    faults, before = sum(check(f) for f in files), None
    for f in files:                                            # one scene hands its people over to the next
        b = load(f); bad, at = ledger(b, before); bad = [x for x in bad if 'scene before' in x] if before else []; before = at(1e9)
        for x in bad: print(f'  FAULT  {f.name}: {x}')
        faults += len(bad)
    if faults:
        print(f'LOOK: film.json is not written, the boards have {faults} faults'); return 1
    table = {**about, 'note': 'Made by board.py from boards/*.json. Change it there, not here.', 'made_of': stamps(home), 'shots': []}; planned = {}
    for number, f in enumerate(files, 1):
        b = load(f); start = b['shots'][0]['first']; noises, tunes = heard(b, f); holds = marks_at(f, b)
        for i, s in enumerate(b['shots'], 1):
            u = b['setups'][s['setup']]; at, n = s['first'], s['stop'] - s['first']; name = f'{number}{i:02d}'
            if 'camera' not in u: raise Wrong(f"{f.name}, set-up {s['setup']}: \"camera\" is missing: [x, y, width] in the painting, or {{\"on\": \"ann\", \"head\": .3}}")
            row = dict(shot=name, place=painting(u), frames=n, camera=u['camera'], note=f"{s['setup']}. {s['reason']}: {s['because']}", **({'heat': b['heat']} if b.get('heat') else {}))
            for k in ('light', 'blur', 'depth', 'state', 'effects', 'wind', 'still', 'meant', 'gone', 'clip'):
                v = {**u.get(k, {}), **s.get(k, {})} if isinstance(s.get(k, u.get(k)), dict) else s.get(k, u.get(k))
                if v or k == 'wind' and v == 0: row[k] = v
            left = [m['what'] for m in holds[i - 1] if m['is'] == 'gone']      # night.py check need not ask where it is
            if left: row['gone'] = list(dict.fromkeys([*row.get('gone', ()), *left]))
            if n < 2 * b.get('fps', 24) and s['reason'] in ('LOOK', 'ACTION', 'BLOW'): row['meant'] = {'quick': s['reason'], **row.get('meant', {})}
            for k, id_ in ('people', 'who'), ('things', 'thing'):
                v = rows_of(u, s, k, id_)
                if k == 'people': v = [{'lives': True, **q} if not calm_style and 'take' in q and n >= LIVES * table.get('fps', 24) and not row.get('still') else q for q in v]      # whoever is seen may answer and breathe in before the words, unless the storyboard says "lives": false (somebody dead, a picture that stands still)
                if k == 'people': v = [{**q, 'posture': how} if (how := ledger(b)[1](at + 2).get(q['who'], {}).get('posture')) and ('take' in q or 'stands' in q) else q for q in v]
                if v: row[k] = v
            c = s.get('camera')
            if c:
                row['ease'] = [c['first'] - at, c['stop'] - at]; to = s.get('to') or (None if c['kind'] == 'follow' else pushed(u['camera'], c, f, i))
                if to: row['to'] = to
                if c['kind'] == 'follow': row['follow'] = c.get('who') or row['people'][0]['who']
            says = [dict({k: v for k, v in q.items() if k in ('who', 'file', 'loud', 'pan', 'near')}, says=q['text'], at=q['first'] - at) for q in b.get('lines', ()) if at <= q['first'] < s['stop']]
            if says: row['says'] = says
            for k, v in ('sounds', noises), ('music', tunes):
                v = [{**q, 'at': q['at'] - at} for q in v if at <= q['at'] < s['stop']]
                if v: row[k] = v
            table['shots'].append(row); planned[name] = u['heads'], f.name, s['setup'], ledger(b)[1](at + 2), ledger(b)[1](s['stop'] - 1), {q['first'] - at: q['stop'] - q['first'] for q in b.get('lines', ()) if at <= q['first'] < s['stop']}
    one = lambda v: json.dumps(v, ensure_ascii=False)
    (home / 'film.json').write_text('{\n' + ''.join(f' "{k}": {one(v)},\n' for k, v in table.items() if k != 'shots') + ' "shots": [\n  ' + ',\n  '.join(one(r) for r in table['shots']) + ']}\n', encoding='utf-8')
    print(f"\n{home / 'film.json'}: {len(table['shots'])} shots, {sum(r['frames'] for r in table['shots']) / table.get('fps', 24):.0f} seconds"); return measure(home, planned)


def steps_of(b, f, who):
    """The pictures of the scene on which the feet of somebody land, in every shot in which this person walks or runs."""
    from night import takes
    home, out = Path(f).resolve().parent.parent, set()
    for s in b['shots']:
        for p in rows_of(b['setups'][s['setup']], s, 'people', 'who'):
            if p['who'] != who or not takes.file_of(home, p.get('take', '-')).exists(): continue
            first = s['first'] + int(p.get('from', 0))
            out |= {first + k for k in takes.take(home, p['take']).get('lands', {}).get(who, ()) if s['first'] <= first + k < s['stop'] and int(p.get('enters', 0)) <= first + k - s['first'] < int(p.get('leaves', 10 ** 9))}
    if not out: print(f'  LOOK   {Path(f).name}: "at": "feet of {who}", but no take of {who} knows yet when a foot lands. First chart.py make (a "walk" or a "run"), then board.py film again')
    return sorted(out)


def moment_of(b, f, text):
    """The pictures of the scene on which one sees a moment of a real clip, "touch of jump-2". "touch of jump-2 + 2": two pictures later. The clip's folder knows its moments (toon/screen.py)."""
    q, here, out = re.fullmatch(r'(.+?) of (\S+)(?: *([+-]) *(\d+))?', text.strip()), Path(f).name, []
    if not q: raise Wrong(f'{here}: "at" is a picture of the scene, a list of them, "feet of ann", or "touch of jump-2" for a moment of a clip, not {text!r}')
    sys.path[:0] = [str(Path(__file__).resolve().parent)]
    from night import film as machine
    home = Path(f).resolve().parent.parent
    for s in b['shots']:
        if not s.get('clip'): continue
        try: out += [s['first'] + k for k in machine.screens(home).when(s['stop'] - s['first'], q[2], q[1], home=home, **s['clip'])]
        except (LookupError, SystemExit) as e: raise Wrong(f'{here}, "at": {text!r}: {e}')
    if not out: raise Wrong(f'{here}, "at": {text!r}: no shot of this scene shows this moment. Is the clip in "clip" of a shot, and does it run long enough?')
    return [k + int((q[3] or '+') + (q[4] or '0')) for k in out]


def when(b, f, a):
    """The pictures of the scene that an "at" means: one picture, a list of them, "feet of ann", or "touch of jump-2"."""
    if not isinstance(a, str): return a if isinstance(a, list) else [a]
    return steps_of(b, f, a.removeprefix('feet of ').strip()) if a.startswith('feet of ') else moment_of(b, f, a)


def hits_of(b, f, q):
    """The hits of a piece of music: [(picture of the scene, what happens there or None), ...]."""
    return [(p, h[1] if isinstance(h, list) else None) for h in q.get('hits', ()) for p in when(b, f, h[0] if isinstance(h, list) else h)]


def heard(b, f):
    """Noises and music of a scene, each with the picture on which it begins. "at" as in when()."""
    noises = [{**q, 'at': a} for q in b.get('sounds', ()) for a in when(b, f, q['at'])]
    tunes = [{**{k: v for k, v in q.items() if k not in ('from', 'to')}, 'at': q['from'], 'for': q['to'] - q['from'], 'hits': [[p - q['from'], how] if how else p - q['from'] for p, how in hits_of(b, f, q)]} for q in b.get('music', ())]
    first, stop = b['shots'][0]['first'], b['shots'][-1]['stop']
    for q in noises + tunes:
        if not first <= q['at'] < stop: raise Wrong(f"{Path(f).name}: {q.get('sound') or q.get('music')} begins on picture {q['at']}, the scene has the pictures {first} to {stop}")
        if q.get('for', 1) < 1: raise Wrong(f"{Path(f).name}: the music {q.get('music')} must end after it begins")
    return noises, tunes


def pushed(camera, c, f, i):
    if c['kind'] != 'push': raise Wrong(f"{f.name}, shot {i}: a camera that reveals needs \"to\": where it ends")
    k = 1 + c['percent'] / 100
    return {**camera, 'head': round(camera.get('head', .22) * k, 4)} if isinstance(camera, dict) else [camera[0], camera[1], round(camera[2] / k, 1)]


def measure(home, planned):
    """The heads in the pictures must be as large as the form says. Without this the form is only a promise."""
    sys.path[:0] = [str(Path(__file__).resolve().parent)]
    from night import checks, film as machine
    try: m = machine.Film(home)
    except machine.Wrong as e: raise Wrong(str(e))
    bad, done = 0, set()
    for s in m.shots:
        heads, f, letter, first, last, spoken = planned[s.name]
        for q in s.lines:
            want, real = spoken.get(q.get('at', 0)), len(q['loud_at'])
            if want and abs(want - real) > max(8, .2 * want): bad += 1; print(f"  FAULT  shot {s.name}: \"{q['says']}\" is {real} pictures long, the form says {want}{'' if q['recorded'] else ' (measured with the mumbling voice, there is no recording yet)'}")
        try: s.layout(.25)
        except machine.Wrong as e: print(f'  LOOK   {letter} of {f}: cannot be measured yet: {e}'); bad += 1; continue
        if abs(getattr(s, 'drift', 0)) * s.camera.k > .06 * m.w: print(f"  LOOK   shot {s.name}: the camera goes {abs(s.drift):.0f} points {'farther' if s.drift * s.camera.go[0] > 0 else 'less far'} than {s.row['follow']}, who drifts through the picture. Leave \"to\" out, then both go equally far")
        for g, text in checks.joins(s):
            if 'join' not in s.row.get('meant', {}): bad += 1; print(f'  FAULT  shot {s.name}, picture {g}: {text}')
        for _, _, kind, text in checks.cut_heads(s):           # the form asks how large a head is; whether it is whole, only the picture knows
            if kind not in s.row.get('meant', {}): bad += 1; print(f'  FAULT  shot {s.name}: {text}')
        for p in s.persons:
            for line in filter(None, (trembles(s, p), outside(s, p))): print(f'  LOOK   shot {s.name}: {line}')
            for words, frame, when in ((first, 0, 'begins'), (last, s.n - 1, 'ends')) if hasattr(p, 'hips_high') else ():
                if not p.there(frame): continue               # the take that comes later in the shot is judged there, not on the first picture
                want, high = words.get(p.who, {}).get('posture', ''), p.hips_high(frame); a, z = next((v for k, v in POSTURE.items() if k in want), (-9, 99))
                if not a <= high <= z: bad += 1; print(f'  FAULT  shot {s.name} {when}: "states" says {p.who} {want}, but in the drawing the hips are {high:.1f} heads over the ground')
        if (f, letter) in done: s.forget(); continue
        done.add((f, letter)); real = {}
        for p in s.persons:
            for g in (0, s.n // 2, s.n - 1):                  # who walks into the picture is measured where one sees them
                if not p.there(g): continue
                x, y, k = checks.head_of(s, p, g)
                if checks.inside(x, y, k, m.w, m.h) > .5: real[p.who] = k / m.h; break
        for who in sorted(set(heads) | set(real)):
            a, z = heads.get(who), real.get(who)
            if a is None or z is None or not .85 < z / a < 1.18: bad += 1; print(f"  FAULT  {letter} of {f}: the head of {who} is {'not in the form' if a is None else f'{a:.2f} in the form'} and {'not in the picture' if z is None else f'{z:.2f} in the picture'}")
        s.forget()
    for line in turned_away(home) + silent(home): print(f'  LOOK   {line}')
    print('OK: heads, postures and lines are as in the form' if not bad else f'LOOK: {bad} differences. Change the camera or the form'); return int(bool(bad))


def silent(home):
    """A noise or a piece of music of a storyboard that neither the film nor the kit has: otherwise only the print would say it, in the middle of the night."""
    from night import music, sound, soundkit
    said = []
    for f in sorted((home / 'boards').glob('*.json')):
        b = load(f); fps = b.get('fps', 24)
        for q in b.get('music', ()):
            try:
                music.mood_of(q['music'], home), music.said_of(q.get('how', ''), q.get('leave', 'ring'))
                for _, how in hits_of(b, f, q): music.hit_of(q['music'], how, home)
                if (e := music.misfit(home, q['music'], (q['to'] - q['from']) / fps, [(p - q['from']) / fps for p, _ in hits_of(b, f, q)])): said.append(f"{f.name}, music from {q['from']}: {e}")
            except music.Unknown as e: said.append(f"{f.name}, music from {q.get('from')}: {e}")
        for q in b.get('sounds', ()):
            if sound.own(home, q['sound']) is not None: continue
            try: soundkit.sort(q['sound'], q.get('how', ''))
            except soundkit.Unknown as e: said.append(f"{f.name}, noise at {q.get('at')}: {e}")
    return list(dict.fromkeys(said))


def outside(s, p):
    """Drawings that nobody sees: the person is still, or already, outside the picture."""
    if 'take' not in p.row or not hasattr(p, 'head_now'): return None
    from night import checks
    def gone(g):
        x, y, k = checks.head_of(s, p, g); return x < -4 * k or x > s.film.w + 4 * k
    here = [not gone(g) for g in range(0, s.n, 2)]
    if not any(here): return f"{p.who} is never in the picture"
    a, z = here.index(True) * 2, here[::-1].index(True) * 2
    if a > 8: return f"{p.who} is outside the picture for the first {a} pictures. Let the walk begin nearer (\"way\"), or the shot later: nobody sees these drawings"
    if z > 24: return f"{p.who} is outside the picture for the last {z} pictures. The take may end there"
    return None


def trembles(s, p):
    """The camera has a new place on every picture. Who goes along with it on drawings that stay for two pictures jumps to and fro in the frame, by half a step each time."""
    if not (s.row.get('to') or s.row.get('follow')) or not hasattr(p, 'head_now') or 'take' not in p.row: return None
    a, z = s.row.get('ease') or [0, s.n]; f = [g for g in range(int(a) + 1, min(int(z), s.n) - 1) if p.there(g)]
    if len(f) < 12: return None
    way = [p.head_now(g)[0] for g in f]; steps = [abs(q - w) for w, q in zip(way, way[1:])]
    steps = steps[:max((i for i, d in enumerate(steps) if d > 1e-6), default=0) + 1]; still = sum(d < 1e-6 for d in steps) / len(steps)
    if abs(way[-1] - way[0]) < 2 * p.size or not .3 < still < .7: return None
    return f"{p.who} moves on every second picture, the camera on every one: {p.who} will tremble in the frame. A walk or a run that the camera follows is drawn on ones: \"on\": 1 in \"walk\" or \"run\""


def turned_away(home):
    """Somebody stands left of the other and looks to the left. It may be meant, so it is a question and no fault."""
    said = []
    for f in sorted((home / 'boards').glob('*.json')):
        b = load(f); rows = [(s, q) for s, u in b['setups'].items() for q in u.get('people', ()) if 'take' in q and 'stands' in q]
        at = {q['who']: q['stands'][0] for _, q in rows}
        for s, q in rows:
            chart = home / 'charts' / f"{q['take']}.json"; others = [x for w, x in at.items() if w != q['who']]
            if not chart.exists() or not others: continue
            c = load(chart); turn = (c.get('seen') or {}).get('looks', 40) * (-1 if q.get('mirror') else 1); there = min(others, key=lambda x: abs(x - q['stands'][0])) - q['stands'][0]
            if c.get('kind') in ('pose', 'gesture', 'talk_accent', 'point') and abs(turn) > 15 and turn * there < 0: said.append(f"{f.name}, {s}: {q['who']} looks to the {'right' if turn > 0 else 'left'}, but the nearest other person is on the {'right' if there > 0 else 'left'}. Meant? If not: \"looks\": {-turn:g} in charts/{q['take']}.json")
    return list(dict.fromkeys(said))


def plan(path):
    b = load(path); shape(b, path); fps = b.get('fps', 24); print(f"{b['scene']}: {b['sentence']}"); at = ledger(b)[1]; tell = lambda f: '; '.join(f"{w}: " + ', '.join(v if k in ('posture', 'where') else f'{k} {v}' for k, v in q.items() if k not in TOLD) for w, q in at(f).items())
    holds = marks_at(path, b)
    for i, s in enumerate(b['shots'], 1):
        u = b['setups'][s['setup']]; print(f"{i:>3}  {(s['stop'] - s['first']) / fps:4.1f} s  {s['setup']:<3} {u.get('what', '')}\n        {s['reason']}: {s['because']}" + ''.join(f"\n        {q['who']}: {q['text']}" for q in b.get('lines', ()) if s['first'] <= q['first'] < s['stop']) + f"\n        at the end: {tell(s['stop'] - 1)}" + (f"\n        must be seen: {'; '.join(map(said_of, holds[i - 1]))}" if holds[i - 1] else ''))
    return 0


def new(name, home):
    import bible
    f = Path(home) / 'boards' / f'{name}.json'
    if f.exists(): raise Wrong(f'{f} is there already')
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("""{"scene": "%s", "sentence": "", "kind": "talk", "people": 2, "key": "A", "line": "who stands left, who right, on which side the camera stays",
%s "beats": [{"first": 0, "name": ""}],
 "setups": {
  "A": {"place": "", "what": "everybody and the room", "master": true, "angle": 90, "heads": {}, "near": "", "far": "", "cut": "", "camera": [1920, 1080, 3400], "people": [], "things": []}},
 "states": {"start": {"NAME": {"posture": "stands", "left hand": "empty", "right hand": "empty", "wears": "", "neck": "", "model": ""}},
            "changes": [], "marks": []},
 "places": {}, "lies": [],
 "lines": [],
 "sounds": [],
 "music": [],
 "shots": [
  {"first": 0, "stop": 144, "setup": "A", "reason": "NEW", "because": "", "alive": [], "detail": "", "folds": {}, "bare": "", "hands": {}, "poses": {}}]}
""" % (name, f' {json.dumps(bible.PART)}: {json.dumps(dict.fromkeys(bible.ASKS, ""))},\n' if bible.first_page(home) else ''), encoding='utf-8'); print(f'{f}\nNow fill in: sentence, beats, set-ups (two people in a picture: who is near, who far, what cuts or covers them), lies (what lies where, once, in metres: scripts/lies.py), lines, shots. What hands, bodies and necks do is asked by line.py gate. Then: board.py check {f}'); return 0


def change(home, file, write=False):
    """Several people repair one storyboard. Each hands in a list of changes and never the file, else the second one takes back what the first one did:
    [{"board": "3-market", "shot": 4, "path": ["people", {"who": "ann"}, "state"], "old": {"hat": "red"}, "new": {"hat": "blue"}}, ...]
    "setup": "B" instead of "shot"; without both the path begins at the scene ("lines", "states"). A step of the path is a field, a number from 0 on, or {"who": "ann"}: the first row with this value.
    "old": null, there was nothing. "new": null takes it away. Without "write" it only says what it would do."""
    there = {f.stem: f for f in sorted((Path(home) / 'boards').glob('*.json'))}; todo, boards, bad = load(file), {}, 0; show = lambda v: json.dumps(v, ensure_ascii=False)
    if not isinstance(todo, list) or not all(isinstance(q, dict) for q in todo): raise Wrong(f'{file} is no list of changes: [{{"board": "3-market", "shot": 4, "path": ["note"], "old": null, "new": "rain"}}]')
    def step(x, p):                                            # a field, a number, or the row that has this value; None: there is no such row
        if not isinstance(p, dict): return p
        (k, v), = p.items(); return next((n for n, r in enumerate(x) if isinstance(r, dict) and r.get(k) == v), None)
    for q in todo:
        name = ', '.join([str(q.get('board'))] + [f'{k} {q[k]}' for k in ('shot', 'setup') if k in q] + [' > '.join(' '.join(map(str, *p.items())) if isinstance(p, dict) and len(p) == 1 else str(p) for p in q.get('path') or ['?'])])
        miss = [k for k in ('board', 'path', 'old', 'new') if k not in q or k in ('board', 'path') and not q[k]]
        if miss: bad += 1; print(f'  NOT CLEAR    {name}: {", ".join(miss)} missing. "old" is what stood there when you made this change, null if there was nothing'); continue
        if q['board'] not in there: bad += 1; print(f"  NOT FOUND    {name}. There are: {', '.join(there) or 'no storyboards'}"); continue
        b = boards[q['board']] = boards.get(q['board']) or load(there[q['board']], raw=True)
        try:
            if 'shot' in q and not 1 <= q['shot'] <= len(b['shots']): raise IndexError
            x = b['shots'][q['shot'] - 1] if 'shot' in q else b['setups'][q['setup']] if 'setup' in q else b
            for p in q['path'][:-1]: x = x[step(x, p)]
            k = step(x, q['path'][-1]); now = x.get(k) if isinstance(x, dict) else x[k] if k is not None and k < len(x) else None
        except (KeyError, IndexError, TypeError, ValueError, AttributeError): bad += 1; print(f'  NOT FOUND    {name}'); continue
        if now == q['new']: print(f'  already so   {name}'); continue
        if now != q['old']: bad += 1; print(f'  OTHER VALUE  {name}\n      there now: {show(now)[:300]}\n      "old":     {show(q["old"])[:300]}'); continue
        if q['new'] is None: x.pop(k)
        elif isinstance(x, list) and now is None: x.append(q['new'])      # a row that was not there
        else: x[k] = q['new']
        print(f'  {"set" if write else "would set":12s} {name} = {show(q["new"])[:110]}')
    if bad: print(f'\nLOOK: {bad} of {len(todo)} changes do not fit. Nothing is written'); return 1
    for n, b in boards.items(): shape(b, there[n])             # before the first file is touched
    if write:
        from boardtime import write as save
        for n, b in boards.items():
            if b != load(there[n], raw=True): save(b, there[n])
    print(f'\nOK {len(todo)} changes fit' + ('. Now board.py check ' + str(home) if write else '. Nothing is written yet: once more with the word "write" at the end')); return 0


def cost(home):
    """How many drawings the film needs, and how long this computer draws at them. Said before the first one is made."""
    home = Path(home); names, seconds = {}, 0
    for f in sorted((home / 'boards').glob('*.json')):
        b = load(f); seconds += (b['shots'][-1]['stop'] - b['shots'][0]['first']) / b.get('fps', 24) if b.get('shots') else 0
        for s in b.get('shots', ()):
            for p in rows_of(b['setups'].get(s.get('setup'), {}), s, 'people', 'who'):
                if p.get('take'): names.setdefault(p['take'], f.name)
    if not names: return []
    speed = home / 'takes' / 'kept' / 'speed.json'; one = load(speed)['seconds'] if speed.exists() else None
    count, unknown, done = {}, [], 0
    for n in names:
        c = home / 'charts' / f'{n}.json'; t = home / 'takes' / f'{n}.json.gz'
        if not c.exists(): unknown.append(n); count[n] = GUESS; continue
        k = load(c); whole = 0
        for q in [k] + list(k.get('and', ())):
            if 'run' in q and not q.get('drawings'): whole += q['run'].get('for', 0) // q['run'].get('on', 2) + 1
            elif 'walk' in q and not q.get('drawings'):
                way = q['walk'].get('way', [[0, 0], [0, -4]]); whole += round(sum(math.dist(a, z) for a, z in zip(way, way[1:])) / 1.2 * 24 / q['walk'].get('on', 2)) + 4
            else: whole += len(q.get('drawings', ())) + (4 if len(q.get('drawings', ())) > 2 else 0)
        count[n] = whole
        if t.exists() and t.stat().st_mtime >= c.stat().st_mtime and b'"rough":true' not in __import__('gzip').decompress(t.read_bytes())[:4000]: done += whole
    n = sum(count.values()); left = n - done; minutes = left * (one or 8) / 60
    said = [f"Drawings: about {n} for {seconds:.0f} seconds of film, {done} are made, {left} are left: about {minutes:.0f} minutes at {one or 8:g} s for one ({'measured here' if one else 'a guess: make one take, then it is measured'})"
            + (f'. Not planned yet, counted with {GUESS} each: {", ".join(unknown)}' if unknown else '')]
    if minutes > 60:
        most = sorted(count, key=count.get)[::-1][:3]
        said.append(f"LOOK: that is long. Fewer movements before weaker ones: a held drawing costs one. The largest: {', '.join(f'{m} {count[m]}' for m in most)}. A finished drawing is kept, so make may run in the background and be stopped")
    return said


def main(a):
    if not a or a[0] in ('-h', '--help'): print(__doc__); return 0
    word, rest = a[0], a[1:]
    if word not in ('new', 'check', 'film', 'plan', 'marks', 'set') or not rest or word == 'set' and len(rest) < 2: raise Wrong('board.py new NAME [FILM], check FILE or FILM ..., film FILM, plan FILE, marks FILM [PLACE ...] [movie=FILM.mp4], set FILM CHANGES.json [write]')
    if word == 'new': return new(rest[0], rest[1] if len(rest) > 1 else '.')
    if word == 'film': return film(rest[0])
    if word == 'plan': return plan(rest[0])
    if word == 'set': return change(rest[0], rest[1], 'write' in rest[2:])
    if word == 'marks': return marks(rest[0], [x for x in rest[1:] if not x.startswith('movie=')], movie=next((x[6:] for x in rest[1:] if x.startswith('movie=')), None))
    files, whole = chosen(rest)
    if not files: raise Wrong(f'no boards/*.json in {rest[0]}. First board.py new NAME {rest[0]}')
    os.environ.setdefault('TOON_NOW', '1')                     # it reads what places and people look like and paints nothing: no need to wait for a place on the computer (toon/_kit.py)
    n = sum(check(p) for p in files)
    for home in map(Path, whole):
        for line in cost(home): print(f'\n{line}')
    print(f"\n{'LOOK: ' + str(n) + ' faults' if n else 'OK'}"); return int(bool(n))


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    try: sys.exit(main(sys.argv[1:]))
    except Wrong as e: print(f'CANNOT RUN: {e}'); sys.exit(2)
