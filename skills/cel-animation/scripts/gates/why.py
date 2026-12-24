"""Cards for the question "why", for films of this skill before they are drawn (whyseen.py asks the pictures): the plan of a scene as plain text, up to one shot, before anything is drawn. Does something that came before give the reason for what happens now, and how did it get there?
The planner's own "because" is left out: the audience does not hear it either."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pictures as Q
from plans import Scene

MOST = 10                                                      # so many shots before this one are written down


def tells(m, s, scene=None, i=None):
    """What happens in a shot, as the audience will get it: who is there, what happens, what is said."""
    who = ", ".join(w.capitalize() for w in dict.fromkeys(s["people"])) or "nobody"
    E = [(e[0], str(e[1])) for e in s["alive"]]
    E += [(q["at"] + .5, f"{q['who'].capitalize()} says \"{q['says']}\"") for q in s["says"]]
    if scene is not None:
        a, z = scene.shots[i]["first"], scene.shots[i]["stop"]
        E += [(c["at"] - a, f"{c['who'].capitalize()}, {c['what']}: now \"{c['to']}\"") for c in (scene.b.get("states") or {}).get("changes", ()) if a <= c.get("at", -1) < z and c.get("what") not in ("posture",)]
    if s["because"] and not m.made:                            # shots.csv of a foreign film: what is seen there. It counts also where somebody speaks
        E = [(-1, s["because"].rstrip(". "))] + E
    place = scene.setup(i).get("place") if scene is not None else s["place"] or s["scene"]      # the place itself, not its painted side
    return f"Place: {place or '?'}. In the picture: {who}. " + "; ".join(t for _, t in sorted(E, key=lambda q: q[0])) + ".", bool(E)


def sheet(file, before, now):
    L = ["*What the audience has seen so far"] + ([f"{k}. {t}" for k, t in before] or ["Nothing. The film begins here."]) + ["", "*What happens now", now]
    return Q.save(file, Q.text(L, 860, 17))


def cards(m, pieces, d):
    if not m.made:                                             # of a finished film the words are not the audience's: whyseen asks the pictures
        return []
    S, T, out = m.shots(), {}, []
    for f in dict.fromkeys(s["scene"] for s in S):
        c = Scene(m, f) if m.made else None
        c = c if c is not None and c.ok else None
        mine = [s for s in S if s["scene"] == f]
        for i, s in enumerate(mine):
            T[s["shot"]] = tells(m, s, c, i)
    if not m.made:                                             # a line that runs on over the next cut stands in both rows of shots.csv: it is said once
        for a, b in zip(S, S[1:]):
            old = {(q["who"], q["says"]) for q in a["says"]}
            if a["scene"] == b["scene"] and old & {(q["who"], q["says"]) for q in b["says"]}:
                T[b["shot"]] = tells(m, {**b, "alive0": 0, "says": [q for q in b["says"] if (q["who"], q["says"]) not in old]})
    names, want = [s["shot"] for s in S], {p.key: p for p in pieces}
    for k, s in enumerate(S):
        if s["scene"] not in want or not T[s["shot"]][1] or not k:
            continue
        before = [(names[j], T[names[j]][0]) for j in range(max(0, k - MOST), k)]
        out.append(dict(key=f"{s['scene']}-{s['shot']}", piece=s["scene"], shot=s["shot"], seconds=s["n"] / m.fps, file=sheet(d / f"why-{s['shot']}.jpg", before, T[s["shot"]][0])))
    return out


# little stories for the exam: what came before, what happens now, and what is wrong: "r" no reason, "h" nobody knows how it got there
STORIES = [
    (["Street, rain. A girl waits for a tram, her sleeves are wet", "A baker looks out of his shop and sees her"], "Street. The baker comes out and gives the girl an umbrella", ""),
    (["Street, sun. A girl waits for a tram", "A baker comes out of his shop. They nod to each other"], "Street. The baker takes his jacket off and gives it to the girl", "r"),
    (["Kitchen. Two brothers eat soup", "The older one tells a joke, both laugh"], "Kitchen. The younger one stands up and smashes his plate on the floor", "r"),
    (["Kitchen. Two brothers eat soup", "The older one says \"I have sold your boat\""], "Kitchen. The younger one stands up and smashes his plate on the floor", ""),
    (["Office, day. Mr Hall signs a letter at his desk", "Close: his pen, the name on the paper"], "Harbour, night. Mr Hall stands on a ship and shouts at the captain", "rh"),
    (["Office, day. Mr Hall reads a telegram: \"The ship leaves tonight without the crates\"", "He takes his hat and runs out of the door"], "Harbour, night. Mr Hall stands on the ship and shouts at the captain", ""),
    (["Waiting room. Old Meg sits in the armchair and knits", "Close: her hands, the wool"], "Waiting room. Meg stands at the window on the other side of the room and looks out. The knitting is nowhere to be seen", "h"),
    (["Waiting room. Old Meg sits in the armchair and knits", "A car stops outside. She puts the knitting down, gets up and goes to the window"], "Waiting room. Meg stands at the window and looks out", ""),
    (["Workshop. Tom looks at a stone that is too heavy for him", "He kicks it and hurts his foot"], "Workshop. Tom swings a hammer that is as large as a house", "h"),
    (["Workshop. Tom looks at a stone that is too heavy for him", "He draws a giant hammer, saws wood, melts iron. The hammer stands in the yard, as large as a house"], "Workshop. Tom swings the giant hammer at the stone", ""),
    (["Park. Lea and Jon sit on a bench and are silent", "Lea looks at the ducks"], "Park. A policeman stands between them and writes something down", "h"),
    (["Park. Lea and Jon sit on a bench. Jon throws a bottle into the pond", "A policeman on the path turns round and walks up to them"], "Park. The policeman stands before them and writes something down", ""),
    (["School yard. Children play with a ball", "The ball rolls to Ida, who sits alone"], "School yard. Ida kicks the ball back and smiles", ""),
    (["Attic, night. Sam hears steps on the stairs", "The handle of the door moves"], "Attic. Sam blows the candle out and creeps under the bed", ""),
    (["Attic, night. Sam reads a book by a candle", "He turns a page"], "Attic. Sam blows the candle out and creeps under the bed, trembling", "r"),
    (["Shop. A customer pays for a clock and says thank you", "The shopkeeper gives him the change"], "Shop. The shopkeeper pulls the customer over the counter by his collar", "r"),
    (["Shop. A customer puts a clock under his coat, he thinks nobody sees it", "The shopkeeper sees it in the mirror"], "Shop. The shopkeeper pulls the customer back by his collar", ""),
    (["Farm, morning. Ella feeds the hens", "Her brother calls \"The horse is out!\" from the gate"], "Road. Ella runs along the road with a rope in her hand", ""),
    (["Farm, morning. Ella feeds the hens", "Close: the hens pick up the grain"], "Theatre, evening. Ella sits in the first row in a long dress", "h"),
    (["Farm, morning. Ella feeds the hens, a theatre ticket sticks out of her apron", "Title: That evening"], "Theatre, evening. Ella sits in the first row in a long dress", ""),
]


def planted(d):
    out = []
    for k, (before, now, wrong) in enumerate(STORIES, 1):
        t = {q: [3] for q, x in (("reason", "r"), ("how", "h")) if x in wrong}
        out.append((dict(key=f"w{k:02d}", shot=f"w{k:02d}", seconds=5, file=sheet(d / f"w{k:02d}.jpg", list(enumerate(before, 1)), now)), t))
    return out
