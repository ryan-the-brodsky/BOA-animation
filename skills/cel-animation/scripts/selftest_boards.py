"""Plants faults in a storyboard and in a timing chart and proves that board.py and chart.py find each of them. A few seconds; with "draw" it also draws a take.

    python3 scripts/selftest_boards.py [draw]"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib, copy, io, json, math, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import attempts, board, chart

FILM = HERE.parent / "assets" / "example-film"
bad = []


def ok(what, good, more=""):
    print(f"  {'ok ' if good else 'BAD'}  {what}" + ("" if good else f": {str(more)[:300]}"))
    if not good:
        bad.append(what)


def words(b, folder):
    f = Path(folder) / "b.json"
    f.write_text(json.dumps(b), encoding="utf-8")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            board.check(f)
        except board.Wrong as e:
            print("REFUSED", e)
    return out.getvalue()


def floor(clean, home):
    """Everybody on one floor: near and far, with the horizon of a painting and without, and the exceptions."""
    (home / "boards").mkdir(parents=True); (home / "places").mkdir()
    up = clean["states"]["start"]["ben"]

    def said(with_place, *people, **states):
        for f in (home / "places").glob("*.json"): f.unlink()
        if with_place: shutil.copy(FILM / "places" / "stop_wide.json", home / "places")
        b = copy.deepcopy(clean); a = b["setups"]["A"]; b["states"] = {"start": {w: {**up, "posture": states.get(w, "stands")} for w in ("ann", "ben", *(q[0] for q in people))}, "changes": []}
        a["people"] = [{"who": w, "take": w, "stands": [1000 + 700 * i, y], "away": away} for i, (w, y, away) in enumerate(people)]; a["heads"] = {w: 204.9 / away / (3780 * 9 / 16) for w, _, away in people}
        for s in b["shots"]: s.pop("people", None)
        return [x for x in words(b, home / "boards").splitlines() if "stands 0" in x or "stands 1" in x or "stands 2" in x]
    far = lambda away, lift=0: round(702 + 1203 / away - lift * 204.9 / .23 / away)      # the floor of this painting, "away" times as far; lift in metres
    for place in (True, False):
        how = "with the horizon of the painting" if place else "without a horizon"
        ok(f"near and far on one floor, {how}: no word", not said(place, ("ann", 1905, 1), ("ben", far(2), 2), ("cleo", far(1.4), 1.4)), said(place, ("ann", 1905, 1), ("ben", far(2), 2), ("cleo", far(1.4), 1.4)))
        q = said(place, ("ann", 1905, 1), ("ben", far(1.5, .9), 1.5), ("cleo", 1905, 1), ("dora", 1890, 1)); ok(f"found, {how}: one of four stands 0.9 m higher", len(q) == 1 and "ben stands 0.9 m higher than the others" in q[0] and "3.0 times as tall" in q[0] or not place and len(q) == 1 and "ben stands" in q[0] and "higher" in q[0], q)
        q = said(place, ("ann", 1905, 1), ("ben", 1905 - 700, 1)); ok(f"found, {how}: one of two, equally large", len(q) == 1 and "ben stands 0.8 m higher than the other " in q[0], q)
    q = said(True, ("ann", 1905, 1), ("ben", 1905, 2)); ok("found: somebody far away with the feet of somebody near", len(q) == 1 and "ben stands" in q[0] and "lower" in q[0], q)
    for how in ("sits", "kneels", "stands on the stairs", "flies"): ok(f"who {how} is not asked", not said(True, ("ann", 1905, 1), ("ben", 1205, 1), ben=how), said(True, ("ann", 1905, 1), ("ben", 1205, 1), ben=how))
    ok("who stands on the floor is asked", len(said(True, ("ann", 1905, 1), ("ben", 1205, 1), ben="stands on the floor")) == 1)
    ok("a hand that comes in from below: nobody asks where its owner stands", not said(True, ("ann", 1905, 1), ("ben", 4300, 1)) and len(said(True, ("ann", 1905, 1), ("ben", 3000, 1))) == 1, (said(True, ("ann", 1905, 1), ("ben", 4300, 1)), said(True, ("ann", 1905, 1), ("ben", 3000, 1))))


def upright(folder):
    """A head that the upper edge cuts, known from the height in the cast file before anybody is drawn."""
    home = Path(folder) / "upright"; (home / "cast").mkdir(parents=True); (home / "boards").mkdir()
    (home / "cast" / "ben.json").write_text(json.dumps({"body": {"who": "man", "height": 1.8}}), encoding="utf-8")
    b = json.loads((FILM / "boards" / "1-stop.json").read_text(encoding="utf-8")); attempts.one_picture(b); u = b["setups"]["A"]; x, y = next(q["stands"] for q in u["people"] if q["who"] == "ben")
    crown = y - 1800; u["camera"] = [x, crown + 115 + 3600 * 9 / 32, 3600]; said = words(b, home / "boards"); ok("found: the upper edge cuts half a head", "upper edge cuts 50 % of the head of ben" in said, said)
    up = float(said.split("Camera ")[1].split(" points")[0]) if "Camera " in said else 0
    u["camera"][1] -= up; ok("the camera that the program proposes shows the whole head", up and "upper edge" not in words(b, home / "boards"))
    u["camera"][1] += up; b["states"]["start"]["ben"]["posture"] = "sits"; ok("whoever sits is not measured like somebody who stands", "upper edge" not in words(b, home / "boards"))
    b["states"]["start"]["ben"]["posture"] = "stands"; (home / "cast" / "ben.json").write_text(json.dumps({"body": {"who": "man"}}), encoding="utf-8"); ok("without a height in the cast file it says nothing", "upper edge" not in words(b, home / "boards"))
    (home / "cast" / "ben.json").write_text(json.dumps({"body": {"who": "man", "height": 1.8}}), encoding="utf-8"); before = words(b, home / "boards"); (home / "takes").mkdir(); (home / "takes" / f"{next(q['take'] for q in u['people'] if q['who'] == 'ben')}.json.gz").write_bytes(b""); some = words(b, home / "boards")
    [(home / "takes" / f"{q['take']}.json.gz").write_bytes(b"") for s in b["shots"] for q in board.rows_of(b["setups"][s["setup"]], s, "people", "who")]; said = words(b, home / "boards")
    (home / "people").mkdir(); (home / "people" / "own.py").write_text("def head(:", encoding="utf-8"); (home / "cast" / "ann.json").write_text('{"by": "own"}', encoding="utf-8"); broken = words(b, home / "boards")
    ok("a figure at whose own file somebody is at work just now: one sentence, and it names the file", "REFUSED ann cannot be measured, people/own.py" in broken and "Traceback" not in broken, broken)
    ok("once a take is there its drawing is measured, and the plan asks only where nobody has drawn yet", before.count("upper edge") > some.count("upper edge") > said.count("upper edge") == 0, before + some + said)


def boards(folder):
    example = json.loads((FILM / "boards" / "1-stop.json").read_text(encoding="utf-8")); clean = copy.deepcopy(example); attempts.one_picture(clean)      # in clean the first picture comes back at the end: many of these faults need the same picture twice
    for b in example, clean: ok("the board of the example has no fault" + ", nor with the first picture once more at the end" * (b is clean), "FAULT" not in words(b, folder) and "REFUSED" not in words(b, folder), words(b, folder))
    S = lambda b, i: b["shots"][i]
    plant = {
        "a cut without a reason": (lambda b: S(b, 1).update(reason="VARIETY"), "no reason from the list"),
        "a reason without a sentence": (lambda b: S(b, 1).update(because=""), "no sentence"),
        "NEW in the same place": (lambda b: S(b, 2).update(reason="NEW"), "the place is the same"),
        "TURN without a beat": (lambda b: b["beats"][1].update(first=60), "no beat begins"),
        "a movement that does not run over the cut": (lambda b: S(b, 3).update(move=[470, 500]), "no movement runs"),
        "a reaction of the next speaker": (lambda b: b["lines"][2].update(first=314), "next speaker"),
        "nearly the same picture": (lambda b: (b["setups"]["B"]["heads"].update(ann=.15), b["setups"]["B"].update(angle=80)), "nearly the same picture"),
        "somebody alone, then the same person alone": (lambda b: (b["setups"]["C"].update(heads={"ann": .5}, angle=30), b["setups"]["C"].pop("favours", 0)), "ann alone to ann alone"),
        "nearly the same piece of the same painting": (lambda b: b["setups"]["C"].update(painting="stop_ann", camera=[1700, 1150, 2600]), "nearly the same piece"),
        "the lower edge cuts the shoes": (lambda b: b["setups"]["A"].update(camera=[1960, 1045, 3200]), "feet"),
        "the camera crosses the line": (lambda b: b["setups"]["C"].update(angle=230), "crosses the line"),
        "nothing happens for a long time": (lambda b: S(b, 0).update(alive=[[34, "a bell"]]), "nothing new"),
        "a wild scene in which nothing new comes for three seconds": (lambda b: b.update(heat="wild"), "with the heat \"wild\" at most 2"),
        "a heat that nobody knows": (lambda b: b.update(heat="hot"), "how warm the scene is"),
        "somebody is there who was not in the whole picture": (lambda b: S(b, 2).update(people=[{"who": "cleo", "take": "cleo", "stands": [1, 2]}]), "cleo is here, but not in the last picture"),
        "a door is open, and nobody saw it": (lambda b: (b["states"]["start"].update(door={"is": "shut"}), b["states"]["changes"].append({"at": 330, "who": "door", "what": "is", "from": "shut", "to": "open", "because": "wind"}), b["setups"]["A"].update(things=[{"thing": "door"}])), "changed on picture 330"),
        "a push that is too fast": (lambda b: S(b, 1).update(camera=dict(kind="push", first=182, stop=210, percent=8)), "faster than 3 s"),
        "a push that is too large": (lambda b: S(b, 1).update(camera=dict(kind="push", first=182, stop=290, percent=30)), "larger than 15"),
        "shots that are too short": (lambda b: S(b, 1).update(stop=200) or S(b, 2).update(first=200), "under 2 s"),
        "a gap between two shots": (lambda b: S(b, 2).update(first=320), "gap or overlap"),
        "a word nobody knows": (lambda b: S(b, 2).update(zoom=2), "no field is called"),
        "somebody gets up twice": (lambda b: b["states"]["changes"].append(dict(b["states"]["changes"][0], at=600)), "but the change says"),
        "a change without a cause": (lambda b: b["states"]["changes"][0].update(because=""), "because missing"),
        "one cup in two hands": (lambda b: [b["states"]["start"][w].update({"left hand": "cup"}) for w in ("ann", "ben")], "in two hands"),
        "a cup in the hand of somebody who is not there": (lambda b: (b["states"]["start"]["ann"].update({"left hand": "cup"}), b["setups"]["A"].setdefault("things", []).append({"thing": "cup", "x": 1500, "on": "floor"}), [x.update(people=[q for q in x.get("people", ()) if q["who"] != "ann"]) for x in (b["setups"]["A"], S(b, 0))]), "who is not"),
        "she holds the cup, and the next shot has none": (lambda b: (b["states"]["start"]["ann"].update({"left hand": "cup"}), [b["setups"][k].setdefault("things", []).append({"thing": "cup", "held": [[0, "ann left"]]}) for k in ("A",)]), "has no row for it"),
        "a person without a state": (lambda b: b["states"]["start"].pop("ben"), "not in"),
    }
    for what, (spoil, word) in plant.items():
        b = copy.deepcopy(clean)
        spoil(b)
        got = words(b, folder)
        ok(f"found: {what}", word in got, got)
    b = copy.deepcopy(clean); b["setups"]["B"]["people"][0]["from"] = 9999; b["shots"][1]["alive"] = b["shots"][1]["alive"][:0]; hot, cold = copy.deepcopy(b), copy.deepcopy(b); hot["heat"], cold["heat"] = "tense", "quiet"
    ok("the same quiet shot is a fault in a tense scene and none in a quiet one", words(hot, folder).count("nothing new") > words(cold, folder).count("nothing new"), words(cold, folder))
    ok("a door that one hears is no question", "changed on picture" not in words((lambda b: (b["states"]["start"].update(door={"is": "shut"}), b["states"]["changes"].append({"at": 330, "who": "door", "what": "is", "from": "shut", "to": "open", "because": "wind"}), b["setups"]["A"].update(things=[{"thing": "door"}]), b["sounds"].append({"sound": "door", "at": 330}), b)[-1])(copy.deepcopy(clean)), folder))
    ok("the board of the example leaves no question how somebody got there", "How did that happen" not in words(clean, folder) + words(example, folder), words(example, folder))
    # an exception with a reason, a long picture, a camera that goes along
    b = copy.deepcopy(clean); b["setups"]["A"].update(camera=[1920, 1000, 3300]); said = words(b, folder); number = said.split('"camera": [')[1].split("]")[0] if '"camera": [' in said else "0,0,0"
    low = copy.deepcopy(b); low["setups"]["A"].update(camera=[float(x) for x in number.split(",")]); ok("the camera that the program proposes shows the shoes", "edge cuts" in said and "edge cuts" not in words(low, folder), said)
    b["meant"] = {"edge cuts the feet": "the puddle he stands in is seen in the next picture"}; said = words(b, folder); ok("an exception of the scene with a reason is no fault, and is printed", "MEANT" in said and "FAULT" not in said and "puddle" in said, said)
    b["meant"] = {"edge cuts the feet": "fine"}; ok("\"fine\" is no reason", "REFUSED" in words(b, folder))
    another_hat(clean, Path(folder) / "hat" / "boards")
    no_theatre(example, folder)
    # nobody talks himself past the check: an empty word, one letter, a word that is in every message, an event without words
    spoilt = copy.deepcopy(clean); S(spoilt, 1).update(because="", reason="VARIETY"); S(spoilt, 2).update(stop=330); S(spoilt, 3).update(first=330)
    for key in ("", "a", "the", " .  "):
        ok(f"found: {key!r} in \"meant\" lets nothing through", "REFUSED" in words({**spoilt, "meant": {key: "the client wants it like this"}}, folder))
    said = words({**spoilt, "meant": {"reason": "the client wants it like this"}}, folder); ok("found: words that fit several messages let none of them through", "different messages" in said and "MEANT" not in said and "no reason from the list" in said, said)
    ok("the exact words let one message through", "MEANT" in (said := words({**spoilt, "meant": {"no reason from the list": "the client wants it like this"}}, folder)) and "has no sentence" in said, said)
    for e in ([200, "x"], [200, ""], [200], [200, "3 4"], 200):
        b = copy.deepcopy(clean); S(b, 1)["alive"].append(e); ok(f"found: an event without words, {e}", "at least two words" in words(b, folder))
    b = copy.deepcopy(clean); S(b, 1)["alive"].append([250, "he speaks"]); ok("found: the same event twice", "the same words" in words(b, folder))
    home = Path(folder) / "stamped"; shutil.copytree(FILM, home); ok("the table of the example fits its storyboard", board.outdated(home) == {}, board.outdated(home))
    b = copy.deepcopy(clean); S(b, 1)["stop"] += 10; S(b, 2)["first"] += 10; (home / "boards" / "1-stop.json").write_text(json.dumps(b)); ok("found: a table from before the change, without a fingerprint", "102" in str(board.outdated(home)), board.outdated(home))
    t = json.loads((home / "film.json").read_text()); (home / "boards" / "1-stop.json").write_text(json.dumps(clean)); (home / "film.json").write_text(json.dumps({**t, "made_of": board.stamps(home)})); ok("with a fingerprint: nothing has changed", board.outdated(home) == {})
    b = copy.deepcopy(clean); S(b, 1)["because"] += ", at last"; (home / "boards" / "1-stop.json").write_text(json.dumps(b)); ok("found: one word of the storyboard has changed", "has changed" in str(board.outdated(home)))
    c = chart.load(FILM / "charts" / "ann-turns.json"); c["drawings"][-1].pop("hold"); hold = lambda **w: "needs \"hold\"" in " ".join(chart.check({**c, "without": w}))
    ok("found: an empty \"rest\" in \"without\" lets nothing through, a reason does", hold() and hold(rest="") and hold(rest="  ") and not hold(rest="the next movement begins at once"))
    floor(clean, Path(folder) / "floor")
    b = copy.deepcopy(clean); b.update(meant={"ping-pong": "they really play a game of tennis"}); ok("found: a reason for something that is not there", "Take the row away" in words(b, folder))
    b = copy.deepcopy(clean); f = 3 * [0]
    b["shots"][-1]["stop"] += 24 * 60; b["shots"][-1]["alive"] = [[k, f"she takes step {k}"] for k in range(500, 640 + 24 * 60, 72)]; said = words(b, folder); ok("long pictures in which something happens are no fault", "average shot" in said and not any("average shot" in l and "FAULT" in l for l in said.splitlines()), said)
    b = copy.deepcopy(clean); S(b, 3)["effects"] = [{"effect": "irris", "at": [1, 2]}, {"at": [1, 2]}]; said = words(b, folder); ok("found: a misspelt effect, and one without a name", "did you mean 'iris'?" in said and "needs its name" in said, said)
    ok("every effect of the film machine is known", {"dust", "rain", "iris", "gust", "birds"} <= board.effect_names(), board.effect_names())
    with tempfile.TemporaryDirectory() as own:
        (Path(own) / "places").mkdir(); (Path(own) / "places" / "hall.py").write_text("ACTS = {'door': door, **{f'drawer {i}': drawer for i in range(3)}}\n", encoding="utf-8"); ask = lambda name: board.nameless({"setups": {}, "shots": [{"effects": [{"effect": name}]}]}, Path(own) / "boards" / "b.json")
        ok("what a place draws by itself has a name too", not ask("door") and not ask("drawer 2") and ask("doors") and ask("lamp 2"), (ask("door"), ask("drawer 2"), ask("doors"), ask("lamp 2")))
    with tempfile.TemporaryDirectory() as own:
        home = Path(own); (home / "boards").mkdir(); files = [home / "boards" / n for n in ("1-ball.json", "2-later.json", "2-other.json", "10-end.json")]; [f.write_text("{}", encoding="utf-8") for f in files]; every = sorted(files)
        ok("check FILM: every scene, and the film as a whole", board.chosen([own]) == (every, [own]), board.chosen([own]))
        ok("check FILM 1, check FILM 10-end 1: only these", board.chosen([own, "1"]) == ([files[0]], []) and board.chosen([own, "10-end", "1"]) == ([files[3], files[0]], []) and board.chosen([str(files[1])]) == ([str(files[1])], []), board.chosen([own, "1"]))
        for name, how in (("2", "more than one scene"), ("7-nobody", "no scene")):
            try: said = str(board.chosen([own, name]))
            except board.Wrong as e: said = str(e)
            ok(f"refused: check FILM {name}, with the names there are", how in said and "1-ball" in said, said)
    b = copy.deepcopy(clean); b["people"] = 0; ok("a scene without people is no empty field", "'people' is empty" not in words(b, folder)); b.pop("people"); ok("found: nobody has said how many people", "'people' is empty" in words(b, folder))
    b = copy.deepcopy(clean); S(b, 3).update(camera={"kind": "follow", "first": 480, "stop": 560, "to": [1, 2, 3]}); ok("found: \"to\" inside the camera", "beside it" in words(b, folder), words(b, folder))
    S(b, 3).update(camera={"kind": "follow", "first": 480, "stop": 560}); ok("found: a camera that follows nobody", "whom does the camera follow" in words(b, folder))
    r = {"who": "ann", "take": "a", "stands": [1, 2], "leaves": 200, "then": [[90, "c"], [40, "b"]]}; ok("takes that follow each other in one shot", [(q["take"], q.get("from"), q.get("enters"), q.get("leaves")) for q in board.rows_of({"people": [r]}, {}, "people", "who")] == [("a", None, None, 40), ("b", 40, 40, 90), ("c", 90, 90, 200)], board.rows_of({"people": [r]}, {}, "people", "who"))
    r["then"][0].append({"stands": [7, 8]}); ok("a take that follows can have a place of its own, and the person stays there", [q["stands"] for q in board.one_after_the_other({**r, "then": [*r["then"], [120, "d"]]})] == [[1, 2], [1, 2], [7, 8], [7, 8]], board.one_after_the_other(r))
    from types import SimpleNamespace as N
    run = lambda on, to=1: board.trembles(N(row={"to": to and [1, 2, 3]}, n=60), N(who="leo", row={"take": "leo-runs"}, size=80., there=lambda f: True, head_now=lambda f: (12. * (f // on * on), 0.)))
    ok("found: the camera follows a runner on twos; on ones, and with a camera that stands, nothing", run(2) and "ones" in run(2) and not run(1) and not run(2, 0), (run(2), run(1), run(2, 0)))
    two = copy.deepcopy(clean)
    two["states"]["start"]["ann"]["posture"] = "lies"
    before = board.ledger(clean)[1](1e9)
    ok("found: she stands at the end of one scene and lies at the start of the next", any("scene before" in x for x in board.ledger(two, before)[0]))


def no_theatre(clean, folder):
    """Two people whole and side by side, somebody whole who only stands there, near and far that are not true: planted, and beside each of them the same scene staged well."""
    home = Path(folder) / "staged"; (home / "boards").mkdir(parents=True); f = home / "boards" / "1-stop.json"; wide = {**clean["setups"]["A"], "place": "square", "painting": "square", "master": False}; wide.pop("hands", 0)
    def said(b, where="", level="FAULT"):
        f.write_text(json.dumps(b), encoding="utf-8"); board.shape(b, f); return [f"{x[1]}: {x[2]}" for x in board.staging(home, b) if x[0] == level and where in f"{x[1]}: {x[2]}"]
    def scene(n, **setups):
        """The example, then n shots of four seconds that go to and fro between two faces. E, F: further set-ups, in the shots that name them: E={"shots": {5: {...}}, "heads": ...}"""
        b = copy.deepcopy(clean); at = b["shots"][-1]["stop"]
        for i in range(n): b["shots"].append({"first": at + 96 * i, "stop": at + 96 * (i + 1), "setup": "CB"[i % 2], "reason": "SEE", "because": "the other face", "alive": []})
        for k, u in setups.items():
            u = copy.deepcopy(u); S = u.pop("shots"); b["setups"][k] = {**copy.deepcopy(wide), **u}
            for i, more in S.items(): b["shots"][i - 1].update({"setup": k, **more})
        return b
    ok("the example itself: the whole place once, then faces, then depth", not said(clean), said(clean))
    one = {"heads": {"ben": .1}, "people": [wide["people"][1]]}
    # the stage
    row = lambda **more: scene(4, E={"shots": {6: {}}, **more}); q = said(row(), "a stage"); ok("found: two people whole, side by side, beside the one picture of the whole place", len(q) == 1 and q[0].startswith("6 E") and '"near": "ann", "far": "ben", "cut": "the left edge' in q[0] and "that was shot 1" in q[0], q)
    b = copy.deepcopy(clean); b["shots"][3]["setup"] = "A"; q = said(b, "a stage"); ok("found: the whole place comes back, and they stand there once more", len(q) == 1 and q[0].startswith("4 A"), q)
    ok("one picture of the whole place is no fault", not said(row(heads={"ann": .3, "ben": .1}, near="ann", far="ben", cut="the left edge cuts ann at the chest")), said(row(heads={"ann": .3, "ben": .1}, near="ann", far="ben", cut="the left edge cuts ann at the chest")))
    b = clean | {"setups": {**clean["setups"], "A": {**clean["setups"]["A"], "master": False}}}; ok("found: a stage that is not the whole place, in the first shot", len(said(b, "a stage")) == 1, said(b))
    ok("the one who does not speak is proposed as near, and whom the shot is about before that", '"near": "ben"' in said(b := row() | {"lines": [{"who": "ann", "first": 740, "stop": 800, "text": "So."}]}, "a stage")[0] and '"near": "ann"' in said({**b, "shots": [*b["shots"][:5], {**b["shots"][5], "on": "ann"}, *b["shots"][6:]]}, "a stage")[0], said(b))
    parade = "the guard marches past in step, and only the row is funny"
    ok("a parade with its reason passes", not said(row(stage=parade)), said(row(stage=parade)))
    ok("found: \"fine\" is no reason for a row", len(said(row(stage="fine"), "in a sentence why")) == 1, said(row(stage="fine")))
    two = scene(6, E={"shots": {6: {}}, "stage": parade}, F={"shots": {8: {}}, "stage": "ann and ben march past in step and only the row is funny", "camera": [1900, 1078, 3000]}); ok("found: the same reason under two rows, with other names in it", len(q := said(two)) == 1 and q[0].startswith("set-up F: the same reason for a row as in set-up E"), q)
    three = scene(6, **{k: {"shots": {i: {}}, "stage": w} for k, i, w in (("E", 6, parade), ("F", 8, "the guests wait for the soup and nobody dares to sit"), ("G", 10, "all the children show their teeth to the dentist"))}); ok("asked: three rows in ten shots, each with its reason", not said(three) and len(said(three, "has the scene become a stage", "LOOK")) == 1, (said(three), said(three, level="LOOK")))
    ok("found: somebody tiny on the horizon makes no depth of a stage", len(said(row(heads={"ann": .1, "ben": .1, "carl": .05}), "a stage: ann and ben")) == 1, said(row(heads={"ann": .1, "ben": .1, "carl": .05})))
    q = row(heads={"ann": .1, "ben": .1, "carl": .07}, near="ann, ben", far="carl", cut="the fence covers carl to the waist"); q["shots"][5]["whole"] = "ann and ben lift the trunk onto the cart"; ok("asked: somebody is far away, and the other two still stand side by side", not said(q) and len(said(q, "ann and ben still stand side by side", "LOOK")) == 1, (said(q), said(q, level="LOOK")))
    ok("found: the second head is not in the form, though it is in the picture", said(row(heads={"ann": .1}), "a stage"), said(row(heads={"ann": .1})))
    # depth
    deep = dict(heads={"ann": .25, "ben": .1}, near="ann", far="ben", cut="the left edge cuts ann at the hip, the counter covers ben to the waist"); ok("near and far, and what cuts them: no word", not said(row(**deep)), said(row(**deep)))
    ok("found: by the words she is near, by the heads he is", len(said(row(**{**deep, "heads": {"ann": .1, "ben": .25}}), "whoever is near has a head 1.35 times as large")) == 1, said(row(**{**deep, "heads": {"ann": .1, "ben": .25}})))
    ok("found: near, but hardly larger", said(row(**{**deep, "heads": {"ann": .22, "ben": .2}}), "whoever is near"), said(row(**{**deep, "heads": {"ann": .22, "ben": .2}})))
    ok("found: two people to the waist and nobody has said who is near", said(row(heads={"ann": .25, "ben": .1}), "no depth said: ann and ben are in one picture, and \"near\", \"far\" and \"cut\" are missing"), said(row(heads={"ann": .25, "ben": .1})))
    ok("found: two people to the waist, equally large", said(row(heads={"ann": .24, "ben": .25}), "no depth: ann and ben are equally large"), said(row(heads={"ann": .24, "ben": .25})))
    ok("found: near is somebody who is not there, one who is near and far, and \"yes\" in \"cut\"", said(row(**{**deep, "near": "carl"}), "names nobody") and said(row(**{**deep, "far": "ann"}), "cannot be near and far") and said(row(**{**deep, "cut": "yes"}), "which edge or which thing"))
    ok("found: an edge that cuts her in the words, and by the camera she is whole in the picture", said(row(near="ann", far="ben", cut="the left edge cuts ann at the hip, the counter covers ben to the waist", heads={"ann": .1, "ben": .07}), "by the camera ann is whole in it"), said(row(near="ann", far="ben", cut="the left edge cuts ann at the hip, the counter covers ben to the waist", heads={"ann": .1, "ben": .07})))
    ok("two faces that fill the picture are asked nothing", not said(row(heads={"ann": .5, "ben": .52}, close=True)) and not said(row(heads={"ann": .32, "ben": .34})), said(row(heads={"ann": .5, "ben": .52}, close=True)))
    ok("found: \"close\" over a picture in which one sees them to the knees", said(row(heads={"ann": .2, "ben": .2}, close=True), "\"close\" is a picture with heads of 0.3"), said(row(heads={"ann": .2, "ben": .2}, close=True)))
    ok("a back at the edge that has no head in the picture may be near", not said(row(heads={"ben": .2}, people=[wide["people"][1], {"who": "ann", "take": "ann-back", "stands": [400, 4200], "away": .4}], near="ann, only her shoulder", far="ben", cut="the left edge leaves only the shoulder of ann")))
    # somebody whole
    ok("found: somebody from head to foot who only stands there", len(said(scene(4, E={"shots": {6: {}}, **one}), "6 E: from head to foot one sees ben")) == 1, said(scene(4, E={"shots": {6: {}}, **one})))
    ok("found: \"he stands there and waits\" is no action", said(scene(4, E={"shots": {6: {"whole": "he stands there and waits"}}, **one}), "not 'he stands there and waits'"))
    leap = lambda **more: scene(4, E={"shots": {6: {"whole": "ben leaps over the puddle", **more}}, **one}); ok("a leap passes, and so does a cut on movement and a body that flows", not said(leap()) and not said(scene(4, E={"shots": {6: {"reason": "ACTION"}}, **one})) and not said(scene(4, E={"shots": {6: {"fluid": "he dances for joy"}}, **one})), said(leap()))
    ok("found: a leap of two seconds", said(leap(stop=784), "for 2.0 s: a whole person needs 2.5 s"), said(leap(stop=784)))
    ok("feet below the picture, or behind a wall: nobody asks for an action", not said(scene(4, E={"shots": {6: {}}, **one, "camera": [2600, 500, 3780]})) and not said(scene(4, E={"shots": {6: {}}, **one, "cut": "the wall covers ben to the waist"})), said(scene(4, E={"shots": {6: {}}, **one, "camera": [2600, 500, 3780]})))
    eight = scene(4, E={"shots": {5: {"whole": "ben leaps over the puddle"}, 7: {"whole": "ben slips and falls on his back"}}, **one}); q = said(eight); ok("found: two whole people in eight shots", len(eight["shots"]) == 8 and len(q) == 1 and "too many whole people: 2 of 8 shots" in q[0], q)
    ok("  one in eight, and two in sixteen, pass", not said(leap()) and not said(scene(12, E={"shots": {5: {"whole": "ben leaps over the puddle"}, 7: {"whole": "ben slips and falls on his back"}}, **one})))
    # what was drawn before anybody asked
    old = Path(folder) / "old film"; shutil.copytree(FILM, old, ignore=shutil.ignore_patterns("*.mp4", "out")); b = copy.deepcopy(clean); b["shots"][3]["setup"] = "A"; T = json.loads((old / "film.json").read_text(encoding="utf-8")); a, z = T["shots"][0], T["shots"][3]; z["camera"] = a["camera"]; (old / "film.json").write_text(json.dumps(T), encoding="utf-8")
    told = lambda: [x for x in board.staging(old, b)]; q = told(); ok("drawn before this was asked: one word for the scene, and nothing is refused", len(q) == 1 and q[0][0] == "LOOK" and "shot 4: a stage" in q[0][2], q)
    b["setups"]["A"]["camera"] = [1920, 1078, 3700]; q = told(); ok("  with another camera it is planned again, and refused", [x[0] for x in q] == ["FAULT"], q); b["setups"]["A"]["camera"] = a["camera"]
    (old / "takes" / "ben-looks-up.json.gz").unlink(); q = told(); ok("  and so when a drawing of it is to be made again", [x[0] for x in q] == ["FAULT"], q)


def another_hat(clean, folder):
    """What somebody wears on the head must not be another thing after a cut, and nobody has seen it change."""
    folder.mkdir(parents=True); said = lambda b: [x for _, x in board.over_the_cuts(folder / "2-later.json", b)]
    b = copy.deepcopy(clean); S = b["shots"]; wide, near = (b["setups"][k]["people"][0] for k in "AB")
    wide["state"], near["state"] = {"hat": "red", "wet": False, "tired": .2}, {"hat": "red", "tired": .6}; q = said(b); ok("a hat that stays on, and more of something, are no question", not q, q)
    near["state"] = {"hat": "blue"}; q = said(b); ok("found: another hat after the cut, and the old one again after the next", len(q) == 2 and 'ann, "hat", is "blue" here and was "red" at the end of shot 1,' in q[0] and 'is "red" here and was "blue" at the end of shot 3,' in q[1], q)
    S[2]["people"][0]["changes"] = [[0, {"hat": "red"}], [40, {"hat": "blue"}], [90, {"hat": "red"}]]; q = said(b); ok("a hat that is changed before our eyes is no question", not q, q)
    wide["state"] = {"hat": "red", "wet": True}; q = said(b); ok("found: she is dry after the cut", len(q) == 2 and '"wet", is nothing here and was true at the end of shot 1' in q[0], q)
    ok("whoever it is and whatever has changed: for \"meant\" it is one kind of message", len({board.kind_of(x, {"ann", "ben"}) for x in [*q, q[0].replace("ann", "ben").replace("true", '"red"')]}) == 1, [board.kind_of(x, {"ann", "ben"}) for x in q])
    (folder / "2-later.json").write_text("{}", encoding="utf-8"); first = copy.deepcopy(clean); first["setups"]["A"]["people"][0]["state"] = {"hat": "green"}; (folder / "1-stop.json").write_text(json.dumps(first), encoding="utf-8")
    wide["state"] = near["state"] = {"hat": "red"}; S[2]["people"][0].pop("changes"); b["states"]["meanwhile"] = "an hour has passed"; q = said(b); ok("found: another hat in the next scene, and \"meanwhile\" is no answer", len(q) == 1 and 'is "red" here and was "green" at the end of shot 4 of the scene before' in q[0], q)
    b["setups"]["A"]["place"] = b["setups"]["B"]["place"] = "home"; q = said(b); ok("in another place she may wear another hat", not q, q)
    (folder / "1-stop.json").write_text("{", encoding="utf-8"); q = said(b); ok("a scene before that cannot be read stops nothing", not q, q)


def a_list_of_changes(folder):
    """Two people repair one storyboard. Each hands in what stood there and what shall stand there."""
    home = Path(folder) / "two"; (home / "boards").mkdir(parents=True); f = home / "boards" / "1-stop.json"; f.write_text((FILM / "boards" / "1-stop.json").read_text(encoding="utf-8"), encoding="utf-8")
    old, now = json.loads(f.read_text(encoding="utf-8")), lambda: json.loads(f.read_text(encoding="utf-8"))
    def hand_in(*rows, write=True):
        (home / "changes.json").write_text(json.dumps(rows), encoding="utf-8"); out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try: code = board.main(["set", str(home), str(home / "changes.json"), *["write"] * write])
            except board.Wrong as e: code = 2; print(e)
        return code, out.getvalue()
    ben = dict(board="1-stop", setup="A", path=["people", {"who": "ben"}, "stands"], old=[2633, 1905], new=[2600, 1905]); note = dict(board="1-stop", shot=2, path=["note"], old=None, new="rain")
    q = hand_in(ben, note, write=False); ok("a list of changes: without \"write\" it only says what it would do", q[0] == 0 and "would set" in q[1] and now() == old, q)
    q = hand_in(ben, note); b = copy.deepcopy(old); b["setups"]["A"]["people"][1]["stands"] = [2600, 1905]; b["shots"][1]["note"] = "rain"; ok("with it these two values are new, and nothing else", q[0] == 0 and now() == b, q)
    q = hand_in(ben, note); ok("handed in twice: already so", q[0] == 0 and q[1].count("already so") == 2 and now() == b, q)
    q = hand_in({**note, "old": "rain", "new": "snow"}, {**ben, "new": [2700, 1905]}); ok("refused: somebody else has changed it since then, and of this list nothing is written", q[0] == 1 and "OTHER VALUE" in q[1] and "[2600, 1905]" in q[1] and now() == b, q)
    q = hand_in({**ben, "path": ["people", {"who": "cleo"}, "stands"]}, {**note, "shot": 9}, {**note, "board": "2-nobody"}, {k: v for k, v in note.items() if k != "old"})
    ok("refused: a person, a shot and a scene that are not there, and a change that does not say what was there", q[0] == 1 and q[1].count("NOT FOUND") == 3 and "There are: 1-stop" in q[1] and "old missing" in q[1], q)
    q = hand_in({**note, "path": ["zoom"], "new": 2}); ok("refused: a field that nobody knows", q[0] == 2 and "no field is called 'zoom'" in q[1] and now() == b, q)
    cleo = {"who": "cleo", "take": "cleo-waves", "stands": [900, 1905]}; q = hand_in({**note, "old": "rain", "new": None}, dict(board="1-stop", setup="A", path=["people", {"who": "cleo"}], old=None, new=cleo))
    b["setups"]["A"]["people"].append(cleo); b["shots"][1].pop("note"); ok("null takes a field away, and a person who was not there comes in", q[0] == 0 and now() == b, q)


def even(c):
    """Every way in equal steps."""
    keys = [i for i, r in enumerate(c["drawings"]) if r["is"] in chart.KEYS]
    for a, b in zip(keys, keys[1:]):
        for i in range(a + 1, b):
            c["drawings"][i]["share"] = round((i - a) / (b - a), 3)


def charts():
    clean = chart.load(FILM / "charts" / "ann-stands-up.json")
    ok("the chart of the example has no fault", not chart.check(clean), chart.check(clean))
    key = lambda c, word: next(r for r in c["drawings"] if r["is"] == word)
    drop = lambda c, word: c.update(drawings=[r for r in c["drawings"] if r["is"] != word])
    waits = copy.deepcopy(clean); [r.update(at=r["at"] + 40) for r in waits["drawings"][1:]]; waits["drawings"][0]["hold"] = 40
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "w.json").write_text(json.dumps(waits)); w = chart.load(Path(t) / "w.json"); ok("she waits before she begins: a hold on the first drawing", w["drawings"][0]["at"] == 40 and not chart.check(w), chart.check(w))
    plant = {
        "no cause": (lambda c: c.update(because=""), "because"),
        "no end": (lambda c: c.update(leaves=""), "leaves"),
        "nobody leads": (lambda c: c.pop("leads"), "leads"),
        "everything stops together": (lambda c: c.update(stops={k: 2 for k in c["stops"]}), "stops"),
        "no breakdown": (lambda c: drop(c, "breakdown"), "no breakdown"),
        "no windup": (lambda c: drop(c, "windup"), "no windup"),
        "even steps like a machine": (even, "equal"),
        "ways that go back": (lambda c: next(r for r in c["drawings"] if r["is"] == "between" and r["at"] > 20).update(share=.01), "do not rise"),
        "too fast for a person": (lambda c: [r.update(at=r["at"] / 3) for r in c["drawings"]], "takes"),
        "no rest at the end": (lambda c: c["drawings"][-1].pop("hold"), "hold"),
        "a dead stop": (lambda c: c.update(drawings=[r for r in c["drawings"] if not 36 < r["at"] < c["drawings"][-1]["at"] and r["is"] != "over"]), "dead stop"),
        "one big step between small ones": (lambda c: [r.update(share=s) for r, s in zip([r for r in c["drawings"] if 14 < r["at"] < 38], (.03, .06, .09, .12, .15, .18, .72, .76, .8, .84, .88))], "one big step"),
        "ones, twos and threes in disorder": (lambda c: [r.update(at=r["at"] + (i % 4 == 1)) for i, r in enumerate(c["drawings"][:-1])], "disorder"),
        "a part nobody has": (lambda c: c["follows"].update(tail=2), "no part is called"),
    }
    for what, (spoil, word) in plant.items():
        c = copy.deepcopy(clean)
        spoil(c)
        got = chart.check(c)
        ok(f"found: {what}", any(word in x for x in got), got)
    for name, (m, a, z) in chart.shelf().items():
        c = chart.new(name, "ann")
        c.update(because="a stone", leaves="lies there")
        ok(f"the finished movement {name!r} has a source, fits a grown-up and has no fault", m["source"] and c["drawings"][-1]["at"] > z - a and not chart.check(c), chart.check(c))
    for kind in chart.table():
        c = chart.new(kind, "ann")
        left = [x for x in chart.check(c) if not any(w in x for w in ("is empty", "answer the question", "says nothing", "does not say why"))]
        ok(f"a new chart of the kind {kind} asks only for what the animator knows", not left, left)


def in_a_row():
    """Set down, stand, fetch: three things in one chart."""
    c = chart.new("set_down+30+gesture+reach_take", "ann")
    left = [w for w in chart.check(c) if "is empty" not in w and "answer the question" not in w and "without" not in w]
    ok("three movements in a row: the new chart asks only for what the animator knows", not left, left)
    for r in c["drawings"]:
        r["name"] = "the hand is ahead"
    c.update(because="the bell", leaves="the tray stands there")
    c["without"] = {k: "she has done it a thousand times" for k in c.get("without", {})}
    ends = [i for i, r in enumerate(c["drawings"]) if r["is"] == "rest"]
    ok("and is right when it is filled in", not chart.check(c) and len(ends) == 3 and c["drawings"][ends[0]]["hold"] == 30, chart.check(c))
    q = copy.deepcopy(c)
    q["drawings"] = [r for i, r in enumerate(q["drawings"]) if not ends[1] < i < ends[2] or r["is"] != "contact"]
    for r in q["drawings"][ends[1] + 1:ends[2]]:
        r["share"] = .5
    said = chart.check(q)
    ok("found: a fault in the third of them, and it says in which", said and all(w.startswith("reach_take") for w in said), said)
    q = copy.deepcopy(c)
    q["drawings"][ends[0]]["is"] = "key"
    ok("found: one movement does not come to rest", any("names 3 movements" in w for w in chart.check(q)), chart.check(q))


def walks(folder):
    """A walk is one line: do the steps end where the way ends, and does a standing foot stand?"""
    home = Path(folder) / "walk"
    shutil.copytree(FILM / "cast", home / "cast")
    for mood, way in (("tired", [[0, 0], [0, -3]]), ("hurried", [[0, 0], [0, -2], [2, -4]])):
        c = {**chart.new("walk", "ann"), "because": "the bus", "leaves": "she stands"}
        c["walk"].update(mood=mood, way=way)
        with contextlib.redirect_stdout(io.StringIO()):
            w = chart.walked(c, home)["ann"]
        end = w.steps[-1]["place"]
        ok(f"a {mood} walk arrives at the end of its way", abs(end[0] - way[-1][0]) + abs(end[1] - way[-1][1]) < .3 and not chart.check(c), (end, chart.check(c)))
        slips = []
        for q in c["contacts"]:
            foot = "toes." + ("L" if q["part"].startswith("left") else "R")
            spots = [w.pose(t)[1][foot][:2] for t in range(q["at"], q["until"], 2)]
            slips += [float(abs(a - spots[0]).max()) for a in spots]
        ok(f"no standing foot slides in a {mood} walk", max(slips) < .03, max(slips))


def draws(folder):
    home = Path(folder) / "film"
    shutil.copytree(FILM, home, ignore=shutil.ignore_patterns("out", "takes"))
    with contextlib.redirect_stdout(io.StringIO()) as out:
        code = chart.make(home / "charts" / "ann-turns.json", quick=True)
    ok("a take is drawn", code == 0 and (home / "takes" / "ann-turns.json.gz").exists() and (home / "takes" / "ann-turns.mp4").exists(), out.getvalue())
    from night import takes
    t = takes.take(home, "ann-turns")
    p = t["people"]["ann"]
    ok("every drawing has a head, a top and strokes", all({"head", "top"} <= set(d["shapes"]) and len(d["lines"]) > 5 for d in p["drawings"]))
    f = [d["floor"] for d in p["drawings"]]
    ok("the feet stay on their place", max(abs(a[i][k] - f[0][i][k]) for a in f for i in range(len(f[0])) for k in (0, 1)) < 3, f)


KEPT = """
import sys, time
sys.path[:0] = [{here!r}, {here!r} + "/stage"]
sys.dont_write_bytecode = True
import chart, dressed

class W:
    middle = (0., 0.)
    def ask(self, t):
        def draw():
            if t == {stop}: sys.exit("stopped")
            time.sleep(.12)
            print("drawn", t, flush=True)
            return dict(paths=[], ops=[], t=t)
        return f"{word}{{t}}" if t != {other} else "another", draw
dressed.moved = lambda d, x, y: d
out = chart._drawn(dressed, dict(ann=W()), list(range(12)), {folder!r}, "x", lambda: None)
print("whole", sorted(d["t"] for d in out.values()) == list(range(12)))
"""


def kept(folder):
    """A finished drawing is never drawn twice: after a stop, after one changed key, and when two programs work at once."""
    folder, count = str(Path(folder) / "kept"), lambda s: s.count("drawn")

    def begin(**k):
        code = KEPT.format(**{**dict(here=str(HERE), stop=-1, other=-1, word="a", folder=folder), **k})
        return subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    a = begin(stop=5).communicate()[0]
    b = begin().communicate()[0]
    ok("a stopped run goes on where it stopped", count(a) == 5 and count(b) == 7 and "whole True" in b, a + b)
    c = begin(other=3).communicate()[0]
    ok("one changed drawing: only this one is drawn", count(c) == 1 and "drawn 3" in c and "whole True" in c, c)
    two = [begin(word="b"), begin(word="b")]
    d, e = (p.communicate()[0] for p in two)
    ok("two programs share the drawings", count(d) + count(e) == 12 and min(count(d), count(e)) > 0 and d.count("whole True") + e.count("whole True") == 2, d + e)
    sys.path.insert(0, str(HERE / "stage")); import dressed
    q, there = dressed.Kept(folder), list(Path(folder).iterdir()); q.folder = type("Seen", (), {"iterdir": lambda self: [*there, Path(folder) / "gone.lock"]})(); q.tidy()
    ok("tidying up, a lock that another run takes away in this moment stops nobody", there and all(p.exists() for p in there), there)


def right_python_():
    """A Python without the packages goes on with the one in FILM/.venv, and says the one command when there is none."""
    import os
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "CEL_SECOND_PYTHON")}
    with tempfile.TemporaryDirectory() as t:
        film = Path(t) / "film"; (film / "charts").mkdir(parents=True); run = lambda *a: subprocess.run([sys.executable, "-S", "-B", *map(str, a)], capture_output=True, text=True, env=env, cwd=t)
        r = run(HERE / "chart.py", "test", film / "charts" / "x.json")
        ok("without packages: one command is named", r.returncode == 2 and "machine setup" in r.stderr, r.stderr[-300:])
        q = film / ".venv" / "bin"; q.mkdir(parents=True); (q / "python").write_text('#!/bin/sh\n[ "$1" = -c ] && exit 0\necho SECOND "$@"\n'); (q / "python").chmod(0o755)
        for name, a in (("chart.py", ("test", film / "charts" / "x.json")), ("night/night.py", ("sheet", film)), ("places/places.py", ("shelf",)), ("night/soundkit.py", ("list",))):
            r = run(HERE / name, *a); ok(f"{name} goes on with the Python of the film", "SECOND" in r.stdout and str(a[0]) in r.stdout, r.stdout[-200:] + r.stderr[-300:])


def behind_the_counter():
    """A thing on a counter that is nearer to the camera than the person: the hand goes forward over the counter to it. And everything about words."""
    chart.stage(); import numpy as np, person_words, runs, spots
    G = chart.stage()[0]
    with tempfile.TemporaryDirectory() as t:
        home = Path(t)
        for d in ("places", "boards", "things"): (home / d).mkdir()
        (home / "things" / "cup.py").write_text("from pen import *\nHEADS = .4\ndef draw(c, state): wash(c, box(0, 0, 80, 100), 'd02020')\n")
        (home / "places" / "shop.json").write_text(json.dumps({"size": [3840, 2160], "head": 353.3, "eye": 623, "layers": [["wall", 1.8], ["counter", .8]], "ledges": {"counter": ["counter", [30, 2600], [1167, 1715]]}, "high": {"counter": 1.05},
            "made": {"camera": {"at": [2.7, .9, 1.4], "to": [5.05, 2.75, 1.4], "distance": 2.991, "points_for_a_metre": 1536.}}}))
        (home / "boards" / "1.json").write_text(json.dumps({"setups": {"A": {"place": "shop"}}, "shots": [{"first": 0, "stop": 50, "setup": "A", "people": [{"who": "ann", "take": "ann-takes", "stands": [1920, 2773]}], "things": [{"thing": "cup", "on": "counter", "x": 1985, "y": 1364}]}]}))
        a, mid = np.radians(33), np.zeros(3); eye = np.array([np.sin(a) * 2.99, -np.cos(a) * 2.99, 1.4]); aim = np.array([0, 0, .9])
        s = spots.Spots({"who": "ann", "seen": {"looks": -33}}, "ann-takes", home, eye, aim, mid, G.R.camera(tuple(eye), tuple(aim), (1000, 1000), wide=2.), [])
        x, y, z = s.find("thing:cup"); ok("a thing on a counter is reached over the counter, at its true height", .25 < x < .55 and -.75 < y < -.4 and .95 < z < 1.2, (x, y, z))
        x, y, z = s.find("plan:5.05, 2.75, 1"); ok("a point of the floor plan: where she stands", abs(x) < .12 and abs(y) < .12 and abs(z - 1) < .06, (x, y, z))
        try: s.find("plan:1, 2"); ok("two numbers are no point of a plan", False)
        except spots.NoSpot as e: ok("two numbers are no point of a plan", "three numbers" in str(e))
    q = person_words.wrong({"body": {"who": "man"}, "face": {"nose": "pointed"}, "coats": {}, "tie": "red"}, "ben")
    ok("wrong words of a person are told all at once, with the words there are", len(q) == 3 and any("word for the jaw" in x and "hooked" in x for x in q) and any("'coat'" in x for x in q), q)
    for f in [*(HERE.parent / "assets" / "example-film" / "cast").glob("*.json"), *(HERE.parent / "assets" / "costumes").glob("*.json")]: ok(f"no wrong word in {f.name}", not person_words.wrong(json.loads(f.read_text())), person_words.wrong(json.loads(f.read_text())))
    # a run: the foot that carries stands still, for a child and for a tall man
    import types, wardrobe, pose
    for who in ("girl of 6", "tall slim man"):
        b = wardrobe.body_of({"body": {"who": who}}, {}); C = chart._Curved(pose.Person(b, {"pose": "stand"}), {"run": {"for": 48, "on": 1}}, np); P = [C.at(t).P for t in range(48)]
        slide = [np.linalg.norm(P[i + 1]["toes." + x][:2] - P[i]["toes." + x][:2]) for x in "LR" for i in range(47) if max(P[i]["toes." + x][2], P[i + 1]["toes." + x][2]) < b.J["toes." + x][2] + .012]
        way = abs(P[-1]["root"][1] - P[0]["root"][1]); ok(f"a run of a {who}: the foot that carries stands still, and it gets somewhere", len(slide) > 12 and np.median(slide) < .004 and way > 2, (len(slide), np.median(slide), way))


def a_shoulder(folder):
    """Two people with a take each: the hand of one finds the shoulder of the other in the room, where one camera would see both."""
    import gzip, numpy as np, spots
    G = chart.stage()[0]; home = Path(folder) / "shoulder"
    for d in ("cast", "places", "boards", "takes"): (home / d).mkdir(parents=True)
    looks = {"otto": {"body": {"who": "man"}}, "ann": {"body": {"who": "woman"}}}
    for w, q in looks.items(): (home / "cast" / f"{w}.json").write_text(json.dumps(q))
    eye, at = np.array([-2.5, -5.4, 1.4]), np.array([.55, .25, 0.])
    man = [{**chart._who("otto", {"who": "man"}), "name": "otto", "pose": "stand"}]
    s = G.Scene(dict(things=[], camera=dict(at=tuple(eye), to=(0, 0, .9)), light=dict(sun="left front", height=50), people=man), chart._measured({"otto": looks["otto"]})); s.build(man); p = s.people["otto"]
    # his own take: the camera looks at him alone, from the same side and as far away as in the shot
    own = eye - at; cam = G.R.camera(tuple(own), (0, 0, .9), (1000, 1000), wide=2.); here = lambda P: G.R.project(cam, np.atleast_2d(P))[0]; o = here(np.zeros(3)); head = float(here(.23 * np.array(cam["right"]))[0] - o[0])
    touch = chart._touch(p, here, o, head, own, np)
    (home / "takes" / "otto-stands.json.gz").write_bytes(gzip.compress(json.dumps({"origin": [0, 0], "people": {}, "touch": {"otto": {"0": touch}}}).encode()))
    # the painting: 1000 points for a metre where ann stands
    ahead = -eye * [1, 1, 0] / np.linalg.norm(eye[:2]); D = float(-eye @ ahead); d = float((at - eye) @ ahead); x = 1920 + 1000 * D / d * float((at - eye) @ [ahead[1], -ahead[0], 0]); y = lambda dd: 600 + 1400 * D / dd
    (home / "places" / "yard.json").write_text(json.dumps({"size": [3840, 2160], "head": 230, "eye": 600, "layers": [["wall", 1.8]]}))
    (home / "boards" / "1.json").write_text(json.dumps({"setups": {"A": {"place": "yard", "people": [{"who": "ann", "take": "ann-comforts", "stands": [1920, y(D)]}, {"who": "otto", "take": "otto-stands", "stands": [x, y(d)], "away": d / D}]}}, "shots": [{"first": 0, "stop": 50, "setup": "A"}]}))
    mid = np.zeros(3); aim = np.array([0, 0, .9]); q = spots.Spots({"who": "ann"}, "ann-comforts", home, eye, aim, mid, G.R.camera(tuple(eye), tuple(aim), (1000, 1000), wide=2.), [])
    for part in ("left shoulder", "right shoulder", "back"):
        got, (true, n) = np.array(q.fill({"to": ["otto", part]})["to"]), p.touch(part); ok(f"the {part} of somebody in another take is found", np.linalg.norm(got - (true + .025 * n + at)) < .07, (got, true + at))
    for x, word in ((["otto", "wing"], "There are"), (["ben", "back"], None)):
        try: r = q.fill(x); ok("somebody without a cast file is left to the stage", word is None and list(r) == x, r)
        except spots.NoSpot as e: ok("a place that no body has is named", word and word in str(e), str(e))


def nobody_does_it(folder):
    """What every joint allows and nobody does, or nobody can read: an elbow like a wing, a wrist that looks broken because the forearm swings through the way we look. Measured on the bodies alone, before anything is inked. A real movement: she holds out a letter."""
    import numpy as np
    from body import PARTS
    home = Path(folder) / "nobody"
    for d in ("cast", "charts"):
        (home / d).mkdir(parents=True)
    (home / "cast" / "ann.json").write_text(json.dumps({"body": {"who": "old woman", "height": 1.58}}))
    own = lambda *at, **k: {"to": ["own", *at], "shape": "pinch", **k}
    sits = lambda hand, other, spine, nod, turn: {"pose": "sit", "on": .45, "left hand": hand, "right hand": {"to": ["own", *other], "shape": "relaxed", "palm": "down", "elbow": ["own", -.33, .14, .78]}, "spine": spine, "head": {"nod": nod, "turn": turn},
                                                  "left foot": {"to": [.12, -.34]}, "right foot": {"to": [-.12, -.22]}}
    near = sits(own(.05, .43, .82, elbow=["own", .33, .14, .78]), (-.13, .41, .8), {"bend": 18, "twist": 5}, 19, 6)
    over = sits(own(.26, .24, 1.08, elbow="down"), (-.07, .38, .785), {"bend": 14.1, "twist": 6.2, "lean": .6}, 5.2, 25.2)
    far = sits(own(.40, .35, .88, elbow="down"), (-.07, .38, .785), {"bend": 11.5, "twist": 7, "lean": 1}, -4, 38)
    way = lambda *T: [{"at": t, "is": "breakdown" if len(more) else "between", "share": q, **({"name": more[0]} if more else {})} for t, q, *more in T]
    start, rest = {"at": 0, "is": "start", "name": "bent over the letter", "pose": near}, lambda t: [{"at": t, "is": "rest", "name": "holds it out", "hold": 24, "pose": far}]

    def said(name, rows, **more):
        f = home / "charts" / f"{name}.json"
        f.write_text(json.dumps({"who": "ann", "kind": "gesture", "because": "he asks for the letter", "leaves": "she holds it out", "leads": "eyes", "follows": {"chest": 2, "arm": 2, "hand": 4, "cloth": 6}, "seen": {"looks": -1, "high": 1.3, "away": 3.47},
                                 "without": {"windup": "a test of the way alone", "tail": "a test", "length": "a test", "spacing": "a test"}, "drawings": rows, **more}))
        with contextlib.redirect_stdout(io.StringIO()):
            return {chart.note_of(t) for t in chart.measured(f)["said"]["ann"]}
    short = said("short", [start, *way((2, .1), (4, .22), (6, .41), (8, .57, "the head is up already"), (10, .71), (12, .82), (14, .9), (16, .95), (18, .98)), *rest(20)])
    high = said("over", [start, *way((2, .05), (4, .1), (6, .2), (8, .34, "the elbow is ahead"), (10, .68)), {"at": 12, "is": "key", "name": "over the top", "pose": over}, *way((14, .33), (16, .58, "the hand opens out"), (18, .77), (20, .89), (22, .96), (24, .99)), *rest(25)])
    ok("found: on the shortest way the hand hooks back over its forearm; over the top it does not [hook]", "hook" in short and "hook" not in high, (short, high))
    wing = lambda elbow, **more: said("wing", [{"at": 0, "is": "rest", "pose": {"pose": "stand", "left hand": own(.1, .3, 1.05, **elbow)}}], kind="pose", **more)
    told, free, meant = wing({"elbow": "out out up"}), wing({}), wing({"elbow": "out out up"}, without={"elbow": "she plays a chicken"})
    ok("found: an elbow like a wing; it hangs right where nobody orders it, and with a reason it may stand out [elbow]", "elbow" in told and "elbow" not in free and "elbow" not in meant, (told, free, meant))
    # on the way from pose to pose the stage itself keeps the elbow where people have it; an elbow that a pose orders may stand out on the way there too
    import carried
    ex, ben = HERE.parent / "assets" / "example-film", None
    shutil.copy(ex / "cast" / "ben.json", home / "cast")
    ben = json.loads((ex / "charts" / "ben-reads-watch.json").read_text())

    def farthest(name, **hand):
        rows = copy.deepcopy(ben["drawings"])
        rows[-1]["pose"]["left hand"].update(hand)
        (home / "charts" / f"{name}.json").write_text(json.dumps({**ben, "drawings": rows}))
        with contextlib.redirect_stdout(io.StringIO()):
            got = chart.make(home / "charts" / f"{name}.json", quick=True, whole_way=lambda x: x)["got"]
        joints = lambda P: {k: np.array(P[b], float) for k, b in sys.modules["stage"].JOINTS.items() if b in P}
        return max(a["off"] - max(a["most"], 40) for p in next(iter(got.values())).values() if (a := carried.ask(joints(p.P), "left")))
    import handways, move
    kept, free = carried.keep, move.Move.open_
    move.Move.open_ = lambda *a: False                         # the hand goes close along the body: there an elbow has it hardest
    watch, chicken = farthest("watch"), farthest("chicken", elbow="out up")
    carried.keep = lambda n, *a, **k: n
    was, carried.keep, move.Move.open_ = farthest("was"), kept, free
    ok("on the way to the chest the elbow does not stand out farther than in people; an ordered one may", watch < 10 < 20 < min(chicken, was), (round(watch), round(chicken), round(was)))
    # and the hand swings out in front, as recorded hands do. It was pulled up along the belly
    def ahead(name="watch", bones=False):
        """How far Ben's hand is ahead of the straight line half way to where it goes, in arm lengths. bones: the wrist in the room instead, drawing by drawing"""
        with contextlib.redirect_stdout(io.StringIO()):
            got = next(iter(chart.make(home / "charts" / f"{name}.json", quick=True, whole_way=lambda x: x)["got"].values()))
        if bones:
            return np.array([got[t].P["wrist.L"] for t in sorted(got)], float)
        J, H = [{k: np.array(got[t].P[b], float) for k, b in sys.modules["stage"].JOINTS.items() if b in got[t].P} for t in sorted(got) if t <= 30], []
        for j in J:
            R = carried.chest(j)
            H.append(carried._arm(R.T @ (j["left elbow"] - j["left shoulder"]), R.T @ (j["left wrist"] - j["left elbow"]))[0])
        H = np.array(H)
        H = H[np.argmax(np.linalg.norm(H - H[-1], axis=1)):]   # the windup goes the other way first
        go = np.r_[0, np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))]
        return -float(np.interp(go[-1] / 2, go, H[:, 1]) - (H[0, 1] + H[-1, 1]) / 2)
    rows = copy.deepcopy(ben["drawings"])                      # and he reaches for something far out, free and over a table
    rows[-1]["pose"] = {"pose": "stand", "spine": {"bend": 10, "twist": -8}, "left hand": {"to": ["own", .10, .60, 1.30], "shape": "cup", "palm": "in"}}
    table = {"name": "table", "box": [1.4, .7, .75], "at": [0, -.62]}
    (home / "charts" / "reaches.json").write_text(json.dumps({**ben, "drawings": rows}))
    rows[-1]["pose"]["left hand"]["to"] = ["own", .10, .60, .84]
    (home / "charts" / "table.json").write_text(json.dumps({**ben, "drawings": rows, "things": [table]}))
    now, far = ahead(), ahead("reaches")
    over = ahead("table", True)
    move.Move.open_ = lambda *a: False                         # as if he sat at a table: the old way, close to the body
    close, near, move.Move.open_ = ahead(), ahead("reaches"), free
    ok("on its way to the chest a hand swings out in front, where nothing stands in its way", now > .09 > .06 > close, (round(now, 3), round(close, 3)))      # people: .10 to .16
    ok("far out too: it went up along the body first, and the elbow shot back like a wing", far > .04 > -.05 > near, (round(far, 3), round(near, 3)))
    ok("over a table it does not go through the top", not ((np.abs(over[:, 0]) < .7) & (over[:, 1] < -.27) & (over[:, 1] > -.97) & (over[:, 2] < .76)).any(), over.round(2).tolist())
    q, off, w, who = handways.real()
    near = [i for i in range(len(q) // 2) if q[i, 2] < -.8 and np.linalg.norm(q[i, 3:]) < .66]
    beside = lambda f: float(np.median([np.sqrt((f(i)[1:-1] ** 2).sum(-1).mean()) for i in near]))
    asked, line_ = beside(lambda i: off[i] - handways.beside(q[i, :3], q[i, 3:], who[i])), beside(lambda i: off[i])
    ok("the way asked from the recordings is nearer to people who were left out than the straight line", asked < .8 * line_, (round(asked, 3), round(line_, 3)))
    # an arm that follows late was turned without the bones that help it: the wrist of the drawn body lay 5 cm beside its bone, and that alone looked like a broken wrist
    with contextlib.redirect_stdout(io.StringIO()):
        got, off = chart.make(home / "charts" / "over.json", quick=True, whole_way=lambda x: x)["got"], []
    for p in (p for each in got.values() for p in each.values()):
        V = p.mesh()
        for x in (".L", ".R"):
            for part, a, z in (("forearm", "lowerarm01", "wrist"), ("shin", "lowerleg01", "foot")):
                way_, r, ix = p.b.J[z + x] - p.b.J[a + x], p.P[z + x] - p.P[a + x], np.unique(p.b.faces[np.asarray(p.b.face_part) == PARTS.index(part + x)])
                u = (p.b.V[ix] - p.b.J[a + x]) @ way_ / (way_ @ way_)
                beside = lambda V, P, w: (lambda c: float(np.linalg.norm(c - (c @ w) / (w @ w) * w)))(V[ix[(u > .7) & (u < .95)]].mean(0) - P[a + x])
                off.append(abs(beside(V, p.P, r) - beside(p.b.V, p.b.J, way_)))
    ok("the flesh of an arm that follows late lies on its bone", max(off) < .01, round(max(off), 3))
    # and a take from before that is named, with the command that draws it again
    import gzip
    from types import SimpleNamespace
    sys.path.append(str(HERE / "gates"))
    import bodies_of
    (home / "takes").mkdir()
    (home / "out").mkdir()
    rows, one = sorted(next(iter(got.values()))), SimpleNamespace(key="over", about={"chart": str(home / "charts" / "over.json")})
    film = SimpleNamespace(home=home, out=home / "out", take_file=lambda k: home / "takes" / f"{k}.json.gz", _content=lambda f: Path(f).read_text() if Path(f).exists() else "")

    def drawn(seen):
        film.take_file("over").write_bytes(gzip.compress(json.dumps({"chart": chart.stamp(one.about["chart"]), "people": {"ann": {"look": chart.load(home / "cast" / "ann.json"), "rows": rows, "drawings": [{} for _ in rows]}}, "notes": {"seen": seen, "said": {"ann": []}, "poses": {}}}).encode()))
        return {chart.note_of(t) for t in bodies_of.of(film, one)["said"]["ann"]}
    old, new = drawn(1), drawn(2)
    ok("found: a take from before that repair, its flesh beside the bone; a new take is not asked [flesh]", old == {"flesh"} and not new, (old, new))
    # what only a body can cause was printed, and no gate held anybody to it: in the example film a remark about both feet stood there for days
    take = json.loads(gzip.decompress(film.take_file("over").read_bytes()))

    def told(words, rest):
        film.take_file("over").write_bytes(gzip.compress(json.dumps({**take, "notes": {"seen": 2, "said": {"ann": [words]}, "poses": {}}}).encode()))
        return bodies_of.notes(film, [one], {"hop"}, "The movement in", rest=rest)
    ok("a remark about a body that no gate has claimed is not lost: the movement gate says it", told("something new about a body", True) and not told("something new about a body", False), (told("something new about a body", True),))


def scooping():
    """The hand before the belly: named when it stands, not on its way, and not when it is meant."""
    import scoop
    c = chart.load(FILM / "charts" / "ann-stands-up.json"); told = lambda n, **w: "scoops before the belly" in " ".join(chart.check({**c, "without": {**(c.get("without") or {}), **w}}, {"scoop": {"left": n}}))
    ok("found: a hand that scoops before the belly for longer than six pictures", told(7) and not told(6) and not told(30, scoop="coins are counted into it"))
    G, M, B, D = chart.stage(); sys.path.insert(0, str(HERE.parent / "assets" / "natural")); import poses
    def long(**q):
        sc = G.Scene(dict(people=[dict(poses.talk((.5, -3, 1.6), side="left", **q), name="x")], camera=dict(at=(0, -5, 1.4), to=(0, 0, 1), view=30), light=dict(sun="left front", height=48)), {}); sc.build(); p = sc.people["x"]; return chart._scoop([0, 4, 10], [p, p, p])["left"]
    ok("the gesture of the library goes out from the shoulder; drawn in to the belly it is found", long() == 0 and long(palm="in") == 0 and long(hand=(.03, .30, .20)) > scoop.SCOOP["pictures"], (long(), long(hand=(.03, .30, .20))))


def telephone():
    """The receiver: palm to the cheek, handle between ear and chin, the elbow under the hand, no joint too far; and laid down with the palm down."""
    import numpy as np
    G, M, B, D = chart.stage(); sys.path.insert(0, str(HERE.parent / "assets" / "natural")); import holds, poses
    def body(q):
        sc = G.Scene(dict(people=[dict(q, name="x")], camera=dict(at=(0, -3, 1.5), to=(0, 0, 1.4), view=20), light=dict(sun="left front", height=48)), {}); sc.build(); return sc.people["x"]
    for side in ("right", "left"):
        x, q = side[0].upper(), poses.q_(side); p = body(poses.telephone(side)); f = G.hand_frame(p, x); m = np.array(f["middle_of_the_thing"]); d = poses.receiver_of(side)[0]; ear, chin = p.touch(f"{side} ear")[0], p.touch("chin")[0]
        ok(f"a telephone in the {side} hand: the earpiece at the ear, the mouthpiece before the chin", np.linalg.norm(m - d * .092 - ear) < .07 and np.linalg.norm(m + d * .092 - chin) < .15 and (m + d * .092)[1] < ear[1] - .10, (np.linalg.norm(m - d * .092 - ear), np.linalg.norm(m + d * .092 - chin)))
        ok(f"palm to the cheek, thumb to the ear, elbow lower and outside, no joint too far ({side})", np.array(f["palm"]) @ [-q, 0, 0] > .6 and holds.held(p)[side]["axis"] @ d < -.95 and holds.held(p)[side]["end"] == 1 and p.P["lowerarm01." + x][2] < m[2] - .08 and q * (p.P["lowerarm01." + x][0] - m[0]) > .05 and not G.limits.broken(p, 1.5), (f["palm"], holds.held(p)[side]["axis"] @ d, G.limits.broken(p, 1.5)))
    p = body(poses.hang_up((.12, -.50, .90))); ok("the receiver laid down: the palm looks down", np.array(G.hand_frame(p, "R")["palm"])[2] < -.5 and not G.limits.broken(p, 1.5), G.hand_frame(p, "R")["palm"])


def numbers():
    """The page with the measured numbers says the same as the programs."""
    import csv, movement
    page = (HERE.parent / "references" / "numbers.md").read_text(encoding="utf-8"); lim = {r["name"]: r["value"] for r in csv.DictReader(open(HERE / "chart-limits.csv", encoding="utf-8"))}; kinds = {r["kind"]: r for r in csv.DictReader(open(HERE / "movement-table.csv", encoding="utf-8"))}
    a = board.AVERAGE; span = lambda k: f"{kinds[k]['drawings_min']} to {kinds[k]['drawings_max']}"; two = lambda x: f"{float(x):g}".lstrip("0")
    want = [f"talk {a['talk'][0]} to {a['talk'][1]}, quarrel and comedy {a['comedy'][0]} to {a['comedy'][1]}, action {a['action'][0]} to {a['action'][1]}", f"at least {two(board.SPREAD)}", f"| {board.STAY * 100:.0f} % |", f"nod {span('nod')}, gesture {span('gesture')}, sitting down {span('sit_down')}, fall {span('fall')}",
            f"more than {two(movement.LIMITS['pushed_way']['value'])} of a head", f"| {float(lim['largest']) * 100:.0f} %, not", f"| {lim['still']}; aim", f"| {lim['odd_holds']} in a movement", f"turn {lim['trunk']} degrees"]
    from heat import HEAT; H = [HEAT[k] for k in ("quiet", "talk", "tense", "wild")]
    want += ["| Nothing moves, plan / film, % | " + " | ".join(f"{100 * h['plan']:.0f} / {100 * h['film']:.0f}" for h in H) + " |", "| New drawings a second | " + " | ".join(str(h["drawings"]) for h in H) + " |", "| Nothing new, seconds | " + " | ".join(str(h["gap"]) for h in H) + " |"]
    ok("the page with the numbers says what the programs do", a["quarrel"] == a["comedy"] and movement.LIMITS["largest"]["high"] == float(lim["largest"]) and movement.LIMITS["rest"]["high"] == float(lim["still"]) and not [w for w in want if w not in page], [w for w in want if w not in page])


def lives(t):
    """Whoever is seen breathes, unless the storyboard says no."""
    home = Path(t) / "lives"; shutil.copytree(FILM, home); f, quiet = home / "boards" / "1-stop.json", io.StringIO()
    for want in (None, False):
        b = json.loads(f.read_text(encoding="utf-8"))
        for u in [*b["setups"].values(), *b["shots"]]:
            for q in u.get("people", ()) or ():
                q.pop("lives", None)
                if want is not None: q["lives"] = want
        f.write_text(json.dumps(b), encoding="utf-8")
        with contextlib.redirect_stdout(quiet): board.film(home)
        P = [q for r in json.loads((home / "film.json").read_text(encoding="utf-8"))["shots"] for q in r["people"] if "take" in q]
        ok("everybody with a take breathes by default" if want is None else "but not where the storyboard says no", P and all(bool(q.get("lives")) == (want is None) for q in P), P)


def goes_on(folder):
    """ "begins": the next movement starts with the body in which the walk has ended, and the feet stay."""
    import gzip, numpy as np
    from types import SimpleNamespace
    home = Path(folder) / "goes-on"
    for d in ("cast", "charts"): (home / d).mkdir(parents=True)
    (home / "cast" / "leo.json").write_text(json.dumps({"body": {"who": "old man"}}))
    (home / "charts" / "leo-walks.json").write_text(json.dumps({"who": "leo", "kind": "walk", "because": "he is late", "leaves": "he stands there", "seen": {"looks": 80}, "walk": {"mood": "hurried", "way": [[0, 0], [0, -3]], "stop": True}}))
    row = lambda at, is_, **p: {"at": at, "is": is_, "name": "x", "pose": {"pose": "stand", **p}}
    (home / "charts" / "leo-bends.json").write_text(json.dumps({"who": "leo", "kind": "gesture", "because": "a coin", "leaves": "he looks at it", "leads": "chest", "follows": {"head": 2, "hand": 4}, "stops": {"head": 2, "hand": 4}, "seen": {"looks": 80}, "begins": "leo-walks",
        "without": {k: "a test" for k in ("windup", "breakdown", "tail", "length", "spacing")}, "drawings": [row(0, "start"), *[{"at": k, "is": "between", "share": s} for k, s in ((2, .06), (4, .16), (6, .32))], {**row(8, "breakdown", spine={"bend": 14}, head={"nod": 4}), "share": .45}, *[{"at": k, "is": "between", "share": s} for k, s in ((10, .58), (12, .7), (14, .81), (16, .9), (18, .96))], row(20, "extreme", spine={"bend": 31}, head={"nod": 22}), {"at": 22, "is": "between", "share": .5}, {"at": 24, "is": "between", "share": .8}, {**row(26, "rest", spine={"bend": 29}, head={"nod": 19}), "hold": 14}]}))
    got, old = {}, chart._beyond
    class Enough(Exception): pass
    def catch(m, *a): got["m"] = m; raise Enough
    chart._beyond = catch
    try: chart.make(home / "charts" / "leo-bends.json", True)
    except Enough: pass
    finally: chart._beyond = old
    c = chart.load(home / "charts" / "leo-walks.json"); w = chart.walked(c, home)["leo"]; n = c["drawings"][-1]["at"]
    lands = chart._landings(SimpleNamespace(at=lambda t: SimpleNamespace(P=w.pose(t)[1], b=w.b)), n, np); real = [q["lands"] for q in w.steps if 0 < q["lands"] <= n]; ok("the program knows when the feet of a walk land", len(lands) >= len(real) - 1 and all(min(abs(a - z) for z in real) <= 2 for a in lands), (lands, real))
    (home / "takes").mkdir(); (home / "takes" / "leo-walks.json.gz").write_bytes(gzip.compress(json.dumps({"people": {}, "lands": {"leo": [4, 14, 24]}}).encode())); b = {"setups": {"A": {"people": [{"who": "leo", "take": "leo-walks", "from": 10}]}, "B": {"people": []}}, "shots": [{"first": 0, "stop": 50, "setup": "B"}, {"first": 50, "stop": 80, "setup": "A"}], "sounds": [{"sound": "step", "at": "feet of leo"}]}
    ok("every step sounds, in the shot in which one sees it", [q["at"] for q in board.heard(b, home / "boards" / "1.json")[0]] == [64, 74], board.heard(b, home / "boards" / "1.json")[0]); G, P = w.pose(c["drawings"][-1]["at"]); far = lambda t, k, b="root": np.linalg.norm((got["m"].at(t).bones[1][k] - got["m"].at(t).bones[1][b]) - (P[k] - P[b]))
    ok("the next movement begins with the body in which the walk ended", max(far(0, k) for k in ("head", "wrist.L", "wrist.R", "foot.L", "foot.R")) < .01 and max(far(0, k) for k in ("lowerleg01.L", "lowerleg01.R")) < .03, {k: far(0, k) for k in ("head", "wrist.L", "foot.L", "lowerleg01.L")})
    a, z = got["m"].at(0).bones[1], got["m"].at(26).bones[1]; ok("and the feet stay where the walk has set them", max(np.linalg.norm(z["foot." + x] - a["foot." + x]) for x in "LR") < .01 and far(26, "head", "foot.L") > .1, [np.linalg.norm(z["foot." + x] - a["foot." + x]) for x in "LR"])


def lean_():
    """On a Mac a program that draws starts itself again with the switch that keeps it small, with the same words behind it."""
    if sys.platform != "darwin": return
    import os
    env = {k: v for k, v in os.environ.items() if k != "MallocLargeCache"}; env["PYTHONPATH"] = str(HERE) + os.pathsep + env.get("PYTHONPATH", "")
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "a b.py"; f.write_text("import os, sys, right_python\nright_python.go(must=False)\nprint(os.environ.get('MallocLargeCache'), sys.argv[1:])\n")
        r = subprocess.run([sys.executable, "-B", str(f), "one two", "3"], capture_output=True, text=True, env=env); ok("a program starts itself again with little memory", r.stdout.strip() == "0 ['one two', '3']", r.stdout + r.stderr[-300:])


def bends():
    """A small movement out of a finished drawing: the first drawing is the old one, the feet stay, a hand that lies stays, too much is refused."""
    import bend, gzip
    with tempfile.TemporaryDirectory() as t:
        home = Path(t); (home / "charts").mkdir(); shutil.copytree(HERE.parent / "assets" / "example-film" / "takes", home / "takes")
        c = {**bend.form("ann"), "of": "ann-turns", "because": "he is right", "leaves": "she has sunk", "hands": "stay"}
        c["drawings"][-1].update(down=.1, shrug=.05, lean=0)
        read = lambda n: json.loads(gzip.decompress((home / "takes" / f"{n}.json.gz").read_bytes()))
        def run(c):
            (home / "charts" / "x.json").write_text(json.dumps(c)); out = io.StringIO()
            with contextlib.redirect_stdout(out): code = chart.main(["make", str(home / "charts" / "x.json")])
            return code, out.getvalue()
        code, said = run(c); a, b = read("ann-turns")["people"]["ann"], read("x")["people"]["ann"]; d, z = a["drawings"][-1], b["drawings"][-1]
        far = lambda n, k: math.dist(d[k][n], z[k][n]) / a["head"]
        ok("a drawing is bent: a row of drawings, the first is the finished one", code == 0 and len(b["rows"]) > 10 and b["drawings"][0] == d and b["rows"][-1] == 31, said)
        ok("the head goes down, feet and a lying hand stay", math.dist(d["face"]["points"]["chin"], z["face"]["points"]["chin"]) > .08 * a["head"] and far("left ankle", "joints") < .001 and far("left", "grip") < .02 and far("right", "grip") < .02, [far("left ankle", "joints"), far("left", "grip"), far("right", "grip")])
        c["drawings"][2]["nod"] = 40; code, said = run(c)
        ok("a nod of 40 degrees is refused, with the way out", code == 1 and "gesture" in said, said)


def goals(folder):
    """The hands of a short and a tall person find the same cup, which only the storyboard knows. And metres are metres."""
    import numpy as np
    from night import film, takes
    home = Path(folder) / "goals"
    for d in ("cast", "charts", "boards", "places", "things"):
        (home / d).mkdir(parents=True)
    body = {k: v for k, v in json.loads((FILM / "cast" / "ann.json").read_text()).items() if k != "body"}
    (home / "places" / "shop.py").write_text("from pen import *\nSIZE, HEAD, EYE = (3840, 2160), 230, 600\nLAYERS = [('wall', 1.), ('counter', .99)]\nLEDGES = dict(counter=['counter', [0, 3840], [900, 960]])\ndef wall(c, state): pass\ndef counter(c, state): pass\n")
    (home / "things" / "cup.py").write_text("from pen import *\nHEADS = .4\ndef draw(c, state): wash(c, box(0, 0, 80, 100), 'd02020')\n")
    cup, got, own = np.array([1780., 930 - .2 * 230]), {}, {}
    shots = []
    for who, b in (("short", {"sex": "f", "age": 60, "height": 1.6}), ("tall", {"sex": "m", "age": 30, "height": 1.9})):
        (home / "cast" / f"{who}.json").write_text(json.dumps({**body, "body": b}))
        for goal, to in (("cup", "thing:cup"), ("own", ["own", .2, .4, 1.1])):
            (home / "charts" / f"{who}-{goal}.json").write_text(json.dumps({"who": who, "kind": "pose", "seen": {"looks": 40}, "drawings": [{"at": 0, "is": "rest", "pose": {"pose": "stand", "left hand": {"to": to}}}]}))
        shots.append({"first": 0, "stop": 99, "setup": "A", "people": [{"who": who, "take": f"{who}-cup", "stands": [1500, 1950]}]})
    (home / "boards" / "1.json").write_text(json.dumps({"setups": {"A": {"place": "shop", "things": [{"thing": "cup", "on": "counter", "x": 1780}]}}, "shots": shots}))
    for who in ("short", "tall"):
        for goal in ("cup", "own"):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                chart.make(home / "charts" / f"{who}-{goal}.json", quick=True)
            t = takes.take(home, f"{who}-{goal}")
            p = t["people"][who]
            grip = np.subtract(p["drawings"][0]["grip"]["left"], t["origin"]) * 230 / p["head"] + [1500, 1950]
            (got if goal == "cup" else own)[who] = grip
    ok("\"thing:cup\" of the storyboard: both hands are at the cup", all(np.hypot(*(g - cup)) < 100 for g in got.values()), (got, cup))
    ok("a short and a tall person reach the same point", np.hypot(*(got["short"] - got["tall"])) < 35 and np.hypot(*(own["short"] - own["tall"])) < 35, (got, own))
    for what, more, word in (("a palm that faces up under a tray is no question", {}, ""), ("a joint far beyond what a person can is refused", {"fingers": "in"}, "Nobody can do that")):
        (home / "charts" / "palm.json").write_text(json.dumps({"who": "short", "kind": "pose", "drawings": [{"at": 0, "is": "rest", "pose": {"pose": "stand", "left hand": {"to": ["own", .18, .35, 1.05], "palm": "up", **more}}}]}))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = chart.make(home / "charts" / "palm.json", quick=True)
        ok(what, code == bool(word) and word in out.getvalue(), out.getvalue())
    for what, z, word in (("somebody who stands on the ground is no question", 0, ""), ("found: somebody who hangs over the ground", .06, "nobody stands")):
        q = {**chart.new("gesture", "tall"), "because": "a bell", "leaves": "he looks"}
        q["without"] = {"windup": "small"}
        for r in q["drawings"]:
            r["name"] = "the chest is ahead"
            if "pose" in r:
                r["pose"] = {"pose": "stand", "left foot": {"to": ["own", .1, 0, z]}, "right foot": {"to": ["own", -.1, 0, z]}, "spine": {"twist": 0 if r["is"] == "start" else 16}}
        (home / "charts" / "hang.json").write_text(json.dumps(q))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            chart.make(home / "charts" / "hang.json", quick=True)
        ok(what, ("nobody stands" in out.getvalue()) == bool(word), out.getvalue())
    (home / "cast" / "dressed.json").write_text(json.dumps({**body, "body": {"sex": "f", "age": 50, "height": 1.65, "build": "heavy"}, "face": {"eyes": "large"}, "top": {"kind": "dress", "colour": "c9793f", "sleeve": "short", "length": .6}, "bottom": None}))
    for what, deep, word in (("a dress and words for the face pass the line test; folded hands lie in front of a heavy body", None, ""), ("found: a hand inside the body", .02, "is inside the body")):
        pose = "stands, hands folded in front" if deep is None else {"pose": "stand", "left hand": {"to": ["own", 0, deep, 1.0]}}
        (home / "charts" / "deep.json").write_text(json.dumps({"who": "dressed", "kind": "pose", "drawings": [{"at": 0, "is": "rest", "pose": pose}]}))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            chart.make(home / "charts" / "deep.json", quick=True)
        ok(what, ("is inside the body" in out.getvalue()) == bool(word) and "deep:" in out.getvalue(), out.getvalue())
    row = {"who": "tall", "stands": [1500, 1950]}
    ok("a counter hides the feet of whoever stands behind it, not of whoever stands before it", board.behind_a_counter(home, {"place": "shop"}, {"people": [row]}, "tall") and not board.behind_a_counter(home, {"place": "shop"}, {"people": [{**row, "in_front_of": "counter"}]}, "tall"))
    said = " ".join(board.cost(home))
    ok("the drawings are counted before one is made", "about 2 for" in said and "2 are left" in said, said)
    c = json.loads((home / "charts" / "tall-cup.json").read_text())
    c["drawings"][0]["pose"]["left hand"]["to"] = "thing:spoon"
    (home / "charts" / "tall-cup.json").write_text(json.dumps(c))
    try:
        chart.make(home / "charts" / "tall-cup.json", quick=True)
        ok("a thing that nobody has put anywhere is told", False)
    except chart.Wrong as e:
        ok("a thing that nobody has put anywhere is told", "spoon" in str(e), e)


def drawn_not_traced(folder):
    """The same man as the stage draws him and as the bare model with a line round it: only one of them looks traced. And no piece of shade blinks."""
    import gzip
    import traced
    home = Path(folder) / "traced"
    for d in ("cast", "charts"):
        (home / d).mkdir(parents=True)
    man = {"body": {"who": "slim man"}, "skin": "d9a077", "eyes": "4a3524", "hair": {"style": "short", "colour": "6b4a2c"}, "top": {"kind": "tshirt", "colour": "d0a13c"}, "bottom": {"kind": "trousers", "colour": "4b4f5e"}, "shoes": {"kind": "shoe", "colour": "3a2f2a"}}
    for who, more in (("drawn", {}), ("model", {"drawn": 0})):
        (home / "cast" / f"{who}.json").write_text(json.dumps({**man, **more}))
        (home / "charts" / f"{who}.json").write_text(json.dumps({"who": who, "kind": "pose", "seen": {"looks": -40}, "drawings": [{"at": 0, "is": "rest", "pose": {"pose": "stand", "left arm": {"front": 4, "out": 9, "bend": 16}, "right arm": {"front": 0, "out": 8, "bend": 12}}}]}))
        with contextlib.redirect_stdout(io.StringIO()):
            chart.make(home / "charts" / f"{who}.json")
        said = " ".join(traced.tell(json.loads(gzip.decompress((home / "takes" / f"{who}.json.gz").read_bytes()))))
        ok("found: a person who is only the model with a line round it" if more else "a person of the stage does not look traced", ("LOOKS TRACED" in said) == bool(more), said)
    import freehand
    square = lambda x, y, z: f"M{x} {y}L{x + z} {y}L{x + z} {y + z}L{x} {y + z}Z"

    def shirt(x, *holes):
        return dict(paths=[square(x, 0, 200), "E" + f"M{x + 80} 0L{x + 200} 0L{x + 200} 200L{x + 80} 200Z" + "".join(square(x + a, b, 40) for a, b in holes)], ops=[["body", "fill", None, 0, "3f927f", 0], ["body", "fill", 0, 1, "31685e", 0]], shade=[["top", 1]])
    row = [shirt(0), shirt(5, (120, 100)), shirt(10), shirt(15), shirt(20, (120, 30)), shirt(25, (120, 30)), shirt(30, (120, 30)), shirt(35, (120, 30))]
    gone = freehand.quiet(row)
    ok("a patch of light that one drawing has goes, one that stays stays", gone == 1 and [len(q["paths"]) for q in row] == [2, 3] + [2] * 6 and row[1]["paths"][2].count("M") == 1, [q["paths"][q["ops"][1][3]] for q in row])


def before_the_body(folder):
    """The pile of the clothes has one order for whole pieces. The hand of the far arm, held before the chest, was painted over by the shirt: a flame hung in the air without a hand."""
    import gzip
    home = Path(folder) / "before"
    for d in ("cast", "charts"):
        (home / d).mkdir(parents=True)
    (home / "cast" / "boy.json").write_text(json.dumps({"body": {"who": "slim man"}, "skin": "e8c4a4", "eyes": "33231c", "hair": {"style": "short", "colour": "3d2e27"}, "top": {"kind": "pullover", "colour": "dca937", "sleeve": "long", "loose": 1.3},
                                                       "bottom": {"kind": "trousers", "colour": "373d4e"}, "shoes": {"kind": "shoe", "colour": "4a362a"}}))
    own = lambda side, ahead, up, elbow, **k: {"to": ["own", side, ahead, up], "elbow": elbow, **k}
    for name, looks, pose, good, word in (("far", -40, {"right hand": own(-.02, .24, 1.28, "down")}, lambda h: h["right"][0] > .9 and h["right"][4], ""), ("wool", -40, {"right hand": own(-.02, .18, 1.15, "down")}, lambda h: h["right"][0] > .9 or h["right"][0] < .1, ""),
                                          ("back", -88, {"left hand": own(.04, -.20, 1.0, "back")}, lambda h: "left" not in h or not h["left"][4], ""), ("through", -40, {"right hand": own(.10, .20, 1.15, "back")}, lambda h: True, "goes through the body")):
        (home / "charts" / f"{name}.json").write_text(json.dumps({"who": "boy", "kind": "pose", "seen": {"looks": looks}, "drawings": [{"at": 0, "is": "rest", "pose": {"pose": "stand", **pose}}]}))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            chart.make(home / "charts" / f"{name}.json")
        d = json.loads(gzip.decompress((home / "takes" / f"{name}.json.gz").read_bytes()))["people"]["boy"]["drawings"][0]
        what = {"far": "the hand of the far arm lies before the chest", "wool": "a hand is one thing: never the fingers alone through the wool", "back": "a hand on the back, seen from the side, is not before the body", "through": "found: a forearm that goes through the body"}[name]
        ok(what, good(d.get("hands", {})) and (word in out.getvalue()), (d.get("hands"), out.getvalue()))
    # the end of a sleeve that points at us is one calm curve: the wool bit ragged wedges out of the wrist, and the loop of the cuff ended nowhere
    import types
    import numpy as np
    import dressed
    import wardrobe
    seen, keep = [], dressed.Wearer.keep
    dressed.Wearer.keep = lambda self, paint, *a: (seen.append((self, paint)), keep(self, paint, *a))[1]
    try:
        (home / "charts" / "cuff.json").write_text(json.dumps({"who": "boy", "kind": "pose", "seen": {"looks": -35, "high": 1.35}, "drawings": [{"at": 0, "is": "rest", "pose": {"pose": "stand", "spine": {"bend": 12}, "right hand": own(-.10, .30, 1.22, "down back"), "left hand": own(.08, .24, 1.12, "down")}}]}))
        with contextlib.redirect_stdout(io.StringIO()):
            chart.make(home / "charts" / "cuff.json")
    finally:
        dressed.Wearer.keep = keep
    sheet = seen[-1][1].sheet if seen else types.SimpleNamespace(cuff={}, p=[])
    ok("a sleeve that points at us ends in a curve", bool(sheet.cuff), sorted(getattr(sheet, "cuff", {})))
    for n, c in sheet.cuff.items():
        p = next(q for q in sheet.p if q.name == n)
        t = np.diff(np.vstack([c.curve, c.curve[:1]]), axis=0)
        turn = np.degrees(np.abs(np.diff(np.unwrap(np.arctan2(t[:, 1], t[:, 0]))))).sum()
        ok(f"the curve of {n} is an oval without a dent", turn < 450, round(float(turn)))
        ok(f"no wool of {n} in its own opening, and none before the hand", (p.mask & c.hole).sum() < .02 * c.hole.sum(), (int((p.mask & c.hole).sum()), int(c.hole.sum())))
    ok("the round neck of a pullover is one curve, with the seam of its band beside it", "top" in sheet.cuff and 2 <= len(sheet.cuff["top"].lines) <= 5, {n: len(c.lines) for n, c in sheet.cuff.items()})
    # a strip of cloth over a hand is found in the finished colours
    import skia as sk
    d = json.loads(gzip.decompress((home / "takes" / "cuff.json.gz").read_bytes()))["people"]["boy"]["drawings"][0]
    ok("both hands are whole, with a line all the way round", all(h[6] < chart.limits_()["bitten"] for h in d["hands"].values()), d["hands"])
    if seen:
        (wearer, paint), arm = seen[-1], next(p for p in sheet.p if p.name == "armL")
        ys, xs = np.nonzero(arm.mask)
        strip = sk.Path()
        strip.addRect(sk.Rect.MakeLTRB(float(arm.box[0] + np.percentile(xs, 22)), float(arm.box[1] + ys.min() - 4), float(arm.box[0] + np.percentile(xs, 34)), float(arm.box[1] + ys.max() + 4)))
        paint.ops.append(("fill", strip, "dca937"))
        ok("found: a strip of wool that lies over a hand", dressed.bitten(paint, wearer.skin, "L") > chart.limits_()["bitten"], dressed.bitten(paint, wearer.skin, "L"))
        said = chart.covered([0, 2], [{"apart": [], "hands": {"left": [1.0, "top", 0., .1, True, 1.0, .2]}}] * 2, {})
        ok("and it is said to the conductor, not to the drawer", len(said) == 1 and "fault of the figure program" in said[0] and chart.note_of(said[0]) == "bitten", said)
    row = lambda share: {"apart": [], "hands": {"right": [1.0, "top", .09, .01, False, share]}}
    said = chart.covered([0, 2, 4], [row(.0), row(.1), row(.9)], {})
    ok("found: a hand from nowhere, its forearm is hidden by the body", len(said) == 1 and "comes from nowhere on 2 drawings (0, 2)" in said[0] and chart.note_of(said[0]) == "lone" and not chart.covered([0, 2], [row(.0), row(.1)], {"without": {"lone": "he hides a flower"}}), said)
    d = json.loads(gzip.decompress((home / "takes" / "far.json.gz").read_bytes()))["people"]["boy"]["drawings"][0]
    ok("a forearm before the chest is seen in its whole length", d["hands"]["right"][5] > .8, d["hands"])
    # a fast arm: from the mouth down to a table in ten pictures. The sleeve goes with it, and the person stays one shape
    fast = [{"at": 0, "is": "start", "name": "at the mouth", "pose": {"pose": "stand", "right hand": own(-.05, .22, 1.50, "down forward")}}, {"at": 2, "is": "between", "share": .15}, {"at": 4, "is": "breakdown", "share": .42, "name": "the elbow is ahead"},
            {"at": 6, "is": "between", "share": .7}, {"at": 8, "is": "between", "share": .9}, {"at": 10, "is": "contact", "name": "down", "pose": {"pose": "stand", "spine": {"bend": 24}, "right hand": own(-.10, .52, .85, "down")}},
            {"at": 12, "is": "between", "share": .3}, {"at": 14, "is": "between", "share": .6}, {"at": 16, "is": "between", "share": .85}, {"at": 18, "is": "rest", "name": "it lies", "pose": {"pose": "stand", "spine": {"bend": 21}, "right hand": own(-.10, .50, .88, "down")}}]
    (home / "charts" / "fast.json").write_text(json.dumps({"who": "boy", "kind": "gesture", "because": "he lays it down", "leaves": "it lies there", "leads": "chest", "follows": {"head": 1, "arm": 2, "hand": 3}, "stops": {"chest": 1, "hand": 3}, "without": {"windup": "it begins at the mouth", "length": "he is quick", "rest": "the next one begins"}, "seen": {"looks": -60}, "drawings": fast}))
    with contextlib.redirect_stdout(io.StringIO()) as out:
        chart.make(home / "charts" / "fast.json")
    if not (home / "takes" / "fast.json.gz").exists():
        return ok("a sleeve does not stay behind a fast arm", False, out.getvalue())
    D = json.loads(gzip.decompress((home / "takes" / "fast.json.gz").read_bytes()))["people"]["boy"]["drawings"]
    ok("a sleeve does not stay behind a fast arm: the person is one shape in every drawing", all(d["apart"] == [] for d in D) and "falls apart" not in out.getvalue(), ([d["apart"] for d in D], out.getvalue()))
    import types
    import numpy as np
    import dressed
    top = np.full((200, 300), -1)
    top[20:180, 20:120], top[60:100, 200:250], top[10:30, 260:290] = 0, 1, 2
    sheet = types.SimpleNamespace(p=[types.SimpleNamespace(name=n) for n in ("top", "armR", "thingR")], top=top, head=100.)
    said = chart.covered([20], [{"apart": dressed.apart(sheet), "hands": {}}], {})
    top[70:90, 110:210] = 0
    ok("found: a hand that floats without its forearm; what somebody throws is no part of the body", len(said) == 1 and "falls apart on 1 drawings (20): right hand" in said[0] and dressed.apart(sheet) == [], (said, dressed.apart(sheet)))


def giving(folder):
    """From hand to hand: he finds the bag in her hand, takes it at another place than she, his hand comes up and does not swing through below, and nobody floats when the weight changes."""
    import numpy as np
    from night import checks, film
    home = Path(folder) / "giving"
    for d in ("cast", "charts", "boards", "places", "things"):
        (home / d).mkdir(parents=True)
    for who in ("ann", "ben"):
        (home / "cast" / f"{who}.json").write_text((FILM / "cast" / f"{who}.json").read_text())
    (home / "places" / "yard.py").write_text("from pen import *\nSIZE, HEAD, EYE = (3840, 2160), 230, 600\nLAYERS = [('wall', 1.4)]\nLEDGES = dict(floor=['wall', [0, 3840], [1900, 2100]])\ndef wall(c, state): wash(c, box(-900, -900, 5700, 4000), 'e2d3b4')\n")
    (home / "things" / "bag.py").write_text("from pen import *\nHEADS = 1.3\ndef draw(c, state):\n    wash(c, box(0, 40, 200, 260), 'c79a5b')\n    wash(c, box(70, 0, 60, 44), '6b4a2a')\n    c.grip(100, 10)\n")
    hang = {"pose": "contrapposto", "side": "left", "left arm": {"front": 4, "out": 8, "bend": 16}}
    out = {**hang, "right hand": {"to": ["own", -.12, .52, 1.12], "hold": .03}, "spine": {"bend": 10, "twist": 10}}

    def fill(c, looks, poses):
        c.update(because="the bag is ready", leaves="he has it", seen={"looks": looks, "high": 1.5}, without={"windup": "small"})
        for r in c["drawings"]:
            if r["is"] in poses:
                r["pose"] = poses[r["is"]]
                r.pop("share", None)
            if r["is"] == "breakdown":
                r["name"] = "the chest is ahead"
        return c
    a = fill(chart.new("gesture", "ann"), 60, {"start": {"pose": "stand", "right hand": {"to": ["own", -.14, .26, 1.], "hold": .03}}, "over": out, "rest": out})
    b = fill(chart.new("reach_take", "ben"), -60, {"start": {"pose": "stand", "right arm": {"front": 4, "out": 9, "bend": 14}}, "contact": {**hang, "right hand": {"to": "thing:bag", "hold": .03}, "spine": {"bend": 12, "twist": 10}},
                                                  "rest": {**hang, "right hand": {"to": ["own", -.17, .3, 1.02], "hold": .03}}})
    meet = next(r["at"] for r in b["drawings"] if r["is"] == "contact") + 14
    people = [{"who": "ann", "take": "ann-gives", "stands": [1330, 1950]}, {"who": "ben", "take": "ben-takes", "stands": [2330, 1950], "from": 12}]
    things = [{"thing": "bag", "held": [[0, "ann right"], [meet, "ben right"]]}]
    (home / "boards" / "1.json").write_text(json.dumps({"setups": {"A": {"place": "yard"}}, "shots": [{"first": 0, "stop": 70, "setup": "A", "people": people, "things": things}]}))
    (home / "film.json").write_text(json.dumps({"title": "bag", "shots": [{"shot": "1", "place": "yard", "frames": 70, "camera": [1830, 900, 2400], "people": people, "things": things}]}))
    said = {}
    for name, c in (("ben-takes", b), ("ann-gives", a), ("ben-takes", b)):
        (home / "charts" / f"{name}.json").write_text(json.dumps(c))
        with contextlib.redirect_stdout(io.StringIO()) as t:
            try:
                chart.make(home / "charts" / f"{name}.json", quick=True)
            except chart.Wrong as e:
                print("WRONG", e)
        said.setdefault(name, []).append(t.getvalue())
    ok("who takes from a hand is told to draw the giver first", "WRONG" in said["ben-takes"][0] and "ann-gives" in said["ben-takes"][0], said["ben-takes"][0])
    ok("nobody floats when the weight changes", "nobody stands" not in said["ben-takes"][1] + said["ann-gives"][0], said)
    s = film.Film(home).shots[0]
    found = [str(q) for q in checks.check(s.film)[0] if q.kind == "jumps"]
    ok("from hand to hand: no jump, and not both hands at one place", not found, found)
    s.forget()
    s.layout(1.)
    k, who = 230 * s.camera.k, {p.who: p for p in s.persons}
    hand = lambda n, f: np.array(who[n].at_frame("grip", f, "right")[0]) / k
    way = [hand("ben", f)[1] for f in range(12, meet - 1, 2)]
    ok("the reaching hand rises to the thing, it does not swing through below it", max(way) - way[0] < .12 and max(np.diff(way)) < .12, way)
    ok("he takes the bag lower than she holds it", .25 < hand("ben", meet)[1] - hand("ann", meet)[1] < 1.3, (hand("ben", meet), hand("ann", meet)))
    bag = [t for t in s.things if t.seen(meet)][0]
    step = [np.hypot(*(np.subtract(bag.base(f + 1), bag.base(f)) / 230)) for f in range(meet, meet + 12)]
    ok("the bag stays in the hand as he took it", max(step) < .45, step)


def broken_stays_broken(folder):
    """A window is smashed, a bag taken away, a bench pushed, a lip bleeds. Six shots, two scenes; every fault that a program can know is planted, the rest has to come as a question."""
    home = Path(folder) / "marks"; shutil.copytree(FILM, home, ignore=shutil.ignore_patterns("*.mp4", "kept", "out")); (home / "boards" / "1-stop.json").unlink()
    up = {"posture": "stands", "left hand": "empty", "right hand": "empty", "wears": "red jumper"}; shot = lambda i, setup, **more: {"first": 72 * i, "stop": 72 * i + 72, "setup": setup, "reason": "SEE", "because": "a sentence", **more}
    clean = {"scene": "The ball", "sentence": "A ball breaks the window.", "kind": "talk", "people": 1, "beats": [{"first": 0, "name": "the ball"}],
             "setups": {"A": {"place": "stop", "painting": "stop_wide", "master": True, "angle": 90, "heads": {"ann": .1}, "camera": [1920, 1078, 3780], "people": [{"who": "ann", "take": "ann-turns", "stands": [1207, 1905]}], "things": [{"thing": "bag", "at": [2000, 1800]}, {"thing": "crate", "at": [2600, 1900]}]},
                        "B": {"place": "stop", "painting": "stop_ann", "angle": 60, "heads": {"ann": .3}, "camera": [1650, 1112, 2400]}, "C": {"place": "stop", "painting": "stop_ben", "angle": 130, "heads": {}, "camera": [1790, 818, 2900]}, "D": {"place": "hall", "angle": 90, "heads": {"ann": .2}, "camera": [1920, 1080, 3000]}},
             "states": {"start": {"ann": up}, "changes": [], "marks": [{"what": "window", "is": "broken", "from": 2, "because": "the ball"}, {"what": "bag", "is": "gone", "from": 2, "because": "a thief"}, {"what": "crate", "is": "moved", "from": 2, "because": "he falls over it"}, {"what": "ann", "is": "bleeding", "how": "lip", "from": 3, "because": "a splinter"}]},
             "shots": [shot(0, "A"), shot(1, "B"), shot(2, "A", state={"window": "broken"}, things=[{"thing": "bag", "out": True}, {"thing": "crate", "at": [2900, 1900]}]), shot(3, "C", state={"window": "broken"}), shot(4, "D", state={"window": "broken"})]}
    marks = lambda b, name="1-ball.json": (lambda f: (f.write_text(json.dumps(b), encoding="utf-8"), board.marked(f, b))[1])(home / "boards" / name)
    text = lambda L, level="FAULT": " | ".join(f"{i if i is None else i + 1}: {t}" for l, i, t in L if l == level); L = marks(clean)
    ok("a scene that carries its marks has no fault", not text(L), text(L)); see = [t for l, i, t in L if l == "SEE" and i == 2]
    ok("every later shot of the place says what must be seen, with the reason", len(see) == 1 and all(x in see[0] for x in ("window broken since shot 2: the ball", "bag gone", "crate has been moved", "ann bleeding (lip)")), L)
    ok("a mark of the place does not hold elsewhere, that of a person does", [t for l, i, t in L if l == "SEE" and i == 4] == ["ann bleeding (lip) since shot 3: a splinter"], L)
    ok("what no program can know is asked, with the shots", "ann is bleeding" in text(L, "LOOK") and "5 D" in text(L, "LOOK") and "board.py marks" in text(L, "LOOK"), text(L, "LOOK"))
    S = lambda b, i: b["shots"][i]
    for name, change, want in (("the painting from before the ball", lambda b: S(b, 2).pop("state"), "3: the painting stop_wide is the same as in shot 1, where window was still whole"), ("a bag that was stolen lies there again", lambda b: S(b, 2)["things"].pop(0), "3: bag is back in the picture"),
                               ("the crate stands where it stood", lambda b: S(b, 2)["things"].pop(1), "3: crate stands where it stood before")):
        b = copy.deepcopy(clean); change(b); q = text(marks(b)); ok(f"found: {name}", want in q and q.count(" | ") == 0, q)
    b = copy.deepcopy(clean); b["states"]["marks"].append({"what": "crate", "is": "burnt", "from": 2, "because": "a lamp"}); q = text(marks(b)); ok("found: a thing is drawn as before", "3: crate is drawn as before, but it is burnt since shot 2" in q, q)
    S(b, 2)["things"][1]["state"] = {"burnt": True}; ok("and a state of its row answers it", not text(marks(b)), text(marks(b)))
    b = copy.deepcopy(clean); S(b, 2).pop("state"); S(b, 2)["things"].append({"thing": "window-broken", "at": [900, 900]}); ok("a broken window laid over the painting counts", not text(marks(b)), text(marks(b)))
    b = copy.deepcopy(clean); S(b, 3).pop("state"); ok("another painting, nobody knows what is on it: a question", "window is broken? in 4 C" in text(marks(b), "LOOK") and not text(marks(b)), marks(b))
    b = copy.deepcopy(clean); b["states"]["marks"].append({"what": "window", "is": "whole", "from": 4, "because": "a glazier"}); S(b, 3).pop("state"); ok("what is repaired need not be broken any more", not any("window" in t for l, i, t in marks(b) if l == "SEE" and i == 3), marks(b))
    b = copy.deepcopy(clean); b["states"]["marks"] = []; b["states"]["start"]["window"] = {"is": "whole"}; b["states"]["changes"] = [{"at": 80, "who": "window", "what": "is", "from": "whole", "to": "broken", "because": "the ball"}]; S(b, 2).pop("state")
    ok("a change of the ledger that ends in broken is a mark by itself", "3: the painting stop_wide" in text(marks(b)), text(marks(b)))
    for name, m, want in (("a word that nobody knows", {"what": "window", "is": "kaput", "from": 2, "because": "x"}, "is one of"), ("a shot that is not there", {"what": "window", "is": "broken", "from": 9, "because": "x"}, "number of the shot"), ("no reason", {"what": "window", "is": "broken", "from": 2}, "a mark is")):
        b = copy.deepcopy(clean); b["states"]["marks"] = [m]; ok(f"refused: {name}", want in text(marks(b)), text(marks(b)))
    marks(clean); after = copy.deepcopy(clean); after["states"]["marks"] = []; after["shots"] = [shot(0, "A")]; q = marks(after, "2-later.json")
    ok("found: the next scene in the same place has forgotten it", "bag is back in the picture, but it is gone since shot 2 of 1-ball" in text(q) and "window broken since shot 2 of 1-ball" in text(q, "SEE"), q)
    back = copy.deepcopy(after); back["states"]["before"] = "1-ball"; q = marks(back, "2-later.json"); ok("a scene that goes back in time, before the ball, asks for nothing", not q, q)
    back["states"]["marks"] = [{"what": "crate", "is": "burnt", "from": 1, "because": "a lamp"}]; marks(back, "2-later.json"); q = marks(clean)
    ok("found: what happened back then is missing in the scene that was shown first", "1: crate is drawn as before, but it is burnt since shot 1 of 2-later" in text(q), q)
    q = marks(after, "3-last.json"); ok("and then the story goes on: both hold", all(x in text(q, "SEE") for x in ("bag gone since shot 2 of 1-ball", "crate burnt since shot 1 of 2-later")), q); (home / "boards" / "3-last.json").unlink()
    back["states"]["before"] = "9-nobody"; q = text(marks(back, "2-later.json")); ok("refused: back before a scene that nobody has seen", "is no scene that the film has shown by then. There are: 1-ball" in q, q)
    t = io.StringIO()
    with contextlib.redirect_stdout(t): board.check(home / "boards" / "1-ball.json")
    ok("board.py check prints it", "must be seen in 3 A: " in t.getvalue() and "QUESTION" not in t.getvalue() and "LOOK   marks" in t.getvalue(), t.getvalue())
    (home / "boards" / "2-later.json").unlink(); names = [f"1{i:02d}" for i in range(1, 6)]
    place = {"A": "stop_wide", "B": "stop_ann", "C": "stop_ben", "D": "hall"}
    (home / "film.json").write_text(json.dumps({"title": "x", "shots": [{"shot": n, "place": place[s["setup"]], "frames": 72, "camera": clean["setups"][s["setup"]]["camera"]} for n, s in zip(names, clean["shots"])]}), encoding="utf-8")
    with contextlib.redirect_stdout(t): code = board.main(["marks", str(home)])
    import cv2
    i = cv2.imread(str(home / "out" / "marks" / "stop.jpg"))
    ok("board.py marks: all shots of the place on one sheet, and the question", code == 0 and i is not None and i.shape[1] > 2300 and (home / "out" / "marks" / "hall.jpg").exists() and board.QUESTION in t.getvalue(), t.getvalue()[-300:])
    import numpy as np
    w = cv2.VideoWriter(str(home / "x.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 24, (320, 180))      # a printed film: every shot one colour
    for n in range(360): w.write(np.full((180, 320, 3), (40 * (n // 72) + 30, 90, 200), np.uint8))
    w.release()
    with contextlib.redirect_stdout(t): code = board.main(["marks", str(home), "stop", f"movie={home / 'x.mp4'}"])
    i = cv2.imread(str(home / "out" / "marks" / "stop.jpg")); blue = [int(i[180, 10 + 610 * k + 300, 0]) for k in range(4)]
    ok("movie=: the pictures come out of the printed film, each shot its own", code == 0 and all(abs(b - 40 * k - 30) < 9 for k, b in enumerate(blue)), blue)
    sheet = home / "out" / "marks" / "stop.jpg"; sheet.unlink(); sheet.mkdir()                     # a place where nothing can be written, as on a full disk
    try: board.marks(home, ["stop"]); said = "it said nothing"
    except board.Wrong as e: said = str(e)
    ok("refused: a sheet that could not be saved is not called finished", "could not be saved" in said, said); sheet.rmdir()
    try: board.marks(home, movie=FILM.parent / "templates" / "critic.md"); said = ""
    except board.Wrong as e: said = str(e)
    ok("refused: a film that is not this storyboard", "pictures, the storyboard 360" in said, said)
    asks = [FILM.parent / "templates" / n for n in ("first-viewer.md", "task-cuts.txt", "critic.md")]
    ok("the first viewer and the critics are asked the same", all("whole again that was broken" in f.read_text(encoding="utf-8") for f in asks))
    if len(sys.argv) > 2: shutil.copy(home / "out" / "marks" / "stop.jpg", sys.argv[2])


def newer(folder):
    """The film machine says once in a run that film.json was made from other storyboards (board.outdated). A storyboard that somebody is writing just now stops nobody."""
    home = Path(folder) / "newer"; shutil.copytree(FILM, home, ignore=shutil.ignore_patterns("*.mp4", "kept", "out")); b, t, a = home / "boards" / "1-stop.json", home / "film.json", home / "about.json"
    from night import film as machine
    put = lambda f, v, **how: f.write_text(json.dumps(v, **how), encoding="utf-8"); q = json.loads(b.read_text(encoding="utf-8")); about = json.loads(a.read_text(encoding="utf-8"))
    def said():
        machine._late.clear(); out = io.StringIO()
        with contextlib.redirect_stderr(out): machine.Film(home); machine.Film(home)
        return out.getvalue()
    put(t, {**json.loads(t.read_text(encoding="utf-8")), "made_of": board.stamps(home)}); ok("a table that was made from these storyboards: the film machine says nothing", said() == "", said())
    put(b, q, indent=3); put(a, {**about, "mode": "sketch"}); ok("other spaces are no change, nor is a setting for those who work on the film", board.outdated(home) == {}, board.outdated(home))
    q["shots"][0]["because"] += " And a dog."; put(b, q); s = said(); ok("found: the storyboard has changed. The film machine says it once, with what to do", s.count("1-stop") == 1 and "board.py film" in s and "has changed" in board.outdated(home)["1-stop"], s)
    b.write_text("{", encoding="utf-8"); s = said(); ok("a storyboard that cannot be read just now is named and stops nobody", "1-stop" in s and board.outdated(home) == {"1-stop": "its storyboard cannot be read"}, (s, board.outdated(home)))
    b.unlink(); put(home / "boards" / "2-stop.json", q); r = board.outdated(home); ok("found: one scene is gone, and one has come", "1-stop" in str(r.values()) or "does not know" in str(r), r)
    put(a, {**about, "title": "Another"}); put(home / "boards" / "2-stop.json", q); put(t, {**json.loads(t.read_text(encoding="utf-8")), "made_of": {**board.stamps(home), "about.json": "-"}}); ok("found: the title is another", "about.json" in str(board.outdated(home)), board.outdated(home))
    shutil.rmtree(home / "boards"); ok("a film that was sent without its storyboards is asked nothing", said() == "", said())


with tempfile.TemporaryDirectory() as t:
    boards(t)
    newer(t)
    a_list_of_changes(t)
    upright(t)
    broken_stays_broken(t)
    charts()
    in_a_row()
    kept(t)
    bends()
    right_python_()
    lean_()
    behind_the_counter()
    numbers()
    scooping()
    nobody_does_it(t)
    telephone()
    a_shoulder(t)
    goes_on(t)
    lives(t)
    if "draw" in sys.argv:
        walks(t)
        draws(t)
        goals(t)
        giving(t)
        drawn_not_traced(t)
        before_the_body(t)
print(f"{len(bad)} FAULTS: {'; '.join(bad)}" if bad else "ALL GOOD")
sys.exit(bool(bad))
