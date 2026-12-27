"""Cards for the question "coversentence": the shots over which a narrator speaks, with the shot before and the one after, each as what one sees and hears in it (and one picture, if it is drawn), and below, apart, the narrator's sentence. Cover the
sentence and look at the picture: if nothing is missing, the sentence goes. Only for films with a narrator (material.narrated).
Why it exists: a reader who knew nothing wrote down for each of 35 texts of a narrator what they would have missed without it. For 26 of them it was nothing: they had just seen it. "The voice talks into the one place that should be silent."
What the plan quotes of the narrator is taken out of the shots, or the checker would read the sentence twice."""
import re

import pictures as Q

WIDE, SMALL, MOST = 900, 300, 9                                # points of a card and of a picture on it; so many shots, a longer text shows its first ones
GONE = "[...]"

plain = lambda t: " ".join(re.findall(r"[^\W_]+", t.lower().replace("'", "").replace("\u2019", "")))


def without(text, words):
    """The text of a shot without what it quotes of the narrator."""
    said = f" {plain(words)} "
    return re.sub(r'["\u201c]([^"\u201c\u201d]+)["\u201d]', lambda q: GONE if plain(q[1]) and f" {plain(q[1])} " in said else q[0], text)


def tells(s, who, words):
    """What one sees and hears in a shot, in its order. The planner's reason is left out: the audience does not hear it either."""
    E = sorted([(e[0], str(e[1])) for e in s["alive"] if isinstance(e, (list, tuple)) and len(e) > 1] + [(q["at"] + .5, f"{q['who'].replace('_', ' ').capitalize()} says: \"{q['says']}\"") for q in s["says"] if q["who"] != who], key=lambda q: q[0])
    L = [t.strip().rstrip(".") for t in [s["what"], *(t for _, t in E)] if t.strip()]
    return without(" ".join(t[:1].upper() + t[1:] + "." * (t[-1:] not in '"!?') for t in L), words)


def sheet(file, rows, words):
    """rows: [(a word for the shot, what one sees and hears, picture or None)]. With five more shots before them the checkers found no more, and called three good sentences needless instead of two."""
    L = [Q.text(["*What one sees and hears"], WIDE, 18)]
    for mark, text, p in rows:
        t = Q.text([f"{mark}: {text or '(nobody has written down what one sees here)'}"], WIDE - (SMALL + 10 if p is not None else 0), 18)
        L.append(Q.beside([Q.fit(p, SMALL), t]) if p is not None else t)
    return Q.save(file, Q.below([*L, Q.text(["*And over it a narrator says", f"\"{words}\""], WIDE, 20, ground=(226, 232, 226))], 12))


def cards(m, pieces, d):
    out, name = [], {s["shot"]: s for s in m.shots()}
    title = set(plain(str(m.about.get("title", ""))).split())
    drawn = lambda s: not m.made or bool(s["every"]) and all(m.take_file(t).exists() for _, t in s["every"])
    want = [(p, p.about["near"][:MOST + 2]) for p in pieces if set(plain(p.about["says"]).split()) - title]      # the title, spoken once: nobody asks whether it is needed
    P = m.pictures(list(dict.fromkeys((k, name[k]["n"] // 2) for _, K in want for k in K if drawn(name[k]))), 480) if want else {}
    for p, K in want:
        rows, n = [], 0
        for k in K:
            over = k in p.shots
            n += over
            rows.append((f"shot {n}" if over else "the shot after it" if n else "the shot before", tells(name[k], p.about["who"], p.about["says"]), P.get((k, name[k]["n"] // 2))))
        if any(t or q is not None for _, t, q in rows):
            out.append(dict(key=p.key, shot=p.shots[0], seconds=p.seconds, file=sheet(d / f"cover-{p.key}.jpg", rows, p.about["says"])))
    return out


# little films for the exam: the shot before, the shots under the sentence, the one after, the sentence, and what is right: "n" nothing is missing, "p" a part is needed, "" it is needed
FILMS = [
    ("A street in the rain. A girl waits for the tram", ["She looks up at the clock over the shop: ten past eight. She looks down the empty street"], "The tram comes round the corner", "She looked at the clock, and she looked down the street.", "n"),
    ("A street in the rain. A girl waits for the tram", ["She looks up at the clock over the shop. She looks down the empty street"], "The tram comes round the corner", "It was the last tram that would ever run on this line.", ""),
    ("A kitchen. Two brothers eat soup", ["The older one puts down his spoon", "The younger one goes red in the face, takes his plate and smashes it on the floor"], "The older one looks at the pieces", "The younger one was so angry that he broke his plate.", "n"),
    ("A kitchen. Two brothers eat soup", ["The younger one goes red in the face, takes his plate and smashes it on the floor"], "The older one looks at the pieces", "It was the plate their mother had eaten from.", ""),
    ("A farm in the morning. Ella feeds the hens", ["Close: the hens pick up the grain, one of them jumps at her sleeve"], "Ella laughs", "Ella laughed. The hens were hungry this morning.", "n"),
    ("A farm in the morning. Ella feeds the hens", ["A letter sticks out of the pocket of her apron. She touches it and does not take it out"], "She goes on feeding the hens", "In three days she would be gone, and she had told nobody.", ""),
    ("A harbour at night", ["A man in a long coat runs along the quay. The ship is already ten metres away from it"], "He stands at the edge and gets his breath back", "He ran, but the ship had left.", "n"),
    ("A harbour at night", ["A man in a long coat stands at the edge of the quay and looks after the ship"], "The lights of the ship, very small", "He had waited eleven years for this ship, and he had come ten minutes late.", ""),
    ("A classroom. Thirty children bend over their books", ["The teacher walks along the rows. At the last desk he stops and lifts the lid. A frog looks at him"], "Thirty children do not breathe", "Then the teacher found the frog, and the whole class held its breath.", "n"),
    ("A classroom. Thirty children bend over their books", ["At the last desk the teacher lifts the lid. A frog looks at him"], "The teacher shuts the lid again and walks on", "Mr Hall had once been a boy himself. He had only never mentioned it.", ""),
    ("A mountain path. Two hikers under heavy packs", ["Snow begins to fall. They pull their hoods over their heads and go on, bent forward"], "Their footprints fill with snow", "It began to snow. They pulled up their hoods and went on.", "n"),
    ("A mountain path. Two hikers under heavy packs", ["Snow begins to fall. They pull their hoods over their heads and go on"], "Their footprints fill with snow", "The hut was four hours away. They had food for one day.", ""),
    ("A shop full of clocks", ["The old clockmaker winds one clock after another. All of them show the same time but one"], "He stands before that one and does not wind it", "Every evening he wound his clocks, one after the other.", "n"),
    ("A shop full of clocks", ["The old clockmaker stands before one clock that has stopped, and does not wind it"], "He puts out the light", "It had stopped on the day his wife died.", ""),
    ("A dance hall, full of people", ["A boy crosses the whole floor, stops in front of a girl and opens his mouth. Nothing comes out"], "The girl waits, politely", "He crossed the floor to her, and then he could not say a word.", "n"),
    ("A dance hall, full of people", ["A boy crosses the whole floor, stops in front of a girl and opens his mouth. Nothing comes out"], "The girl waits, politely", "He had prepared four sentences. All four had gone home without him.", ""),
    ("A railway station", ["A woman reads a telegram. She sits down on her suitcase, slowly, and holds a hand before her mouth"], "People walk round her", "She read the telegram, and it was bad news.", "n"),
    ("A railway station", ["A woman reads a telegram. She sits down on her suitcase, slowly, and holds a hand before her mouth"], "People walk round her", "Her brother Tom was alive. He had been alive all the time.", ""),
    ("A big empty flat. Boxes stand along the wall", ["A man sits down on the floor in the middle of the room and eats an apple"], "Evening. He is still sitting there", "Summer 1961. He was thirty-four years old, and for the first time nobody was waiting for him.", ""),
    ("A garden behind a high wall", ["A boy climbs an apple tree, a branch breaks, he falls into the grass"], "He lies there and looks at the sky", "The boy fell out of the tree. He was never to climb one again.", "p"),
    ("A garden behind a high wall", ["A boy climbs an apple tree, a branch breaks, he falls into the grass"], "He lies there and looks at the sky", "The branch broke, and he fell down into the grass, as one falls from a tree.", "n"),
    ("A lighthouse in a storm", ["The keeper climbs the stairs with a lamp in his hand, step by step"], "The great light goes on", "He climbed the stairs with his lamp. There were two hundred and twelve of them, and he had counted them nine thousand times.", "p"),
]


def planted(d):
    out = []
    for k, (before, under, after, words, right) in enumerate(FILMS, 1):
        rows = [("the shot before", before, None), *((f"shot {i}", t, None) for i, t in enumerate(under, 1)), ("the shot after it", after, None)]
        out.append((dict(key=f"n{k:02d}", shot=f"n{k:02d}", seconds=5, file=sheet(d / f"n{k:02d}.jpg", rows, words)), {"n": {"missing": [4]}, "p": {"missing": "either"}}.get(right, {})))
    return out
