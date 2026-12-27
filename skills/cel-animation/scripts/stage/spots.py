"""Where is that cup for her hand? A chart may name a goal instead of three numbers: "to": "thing:tray", "thing:tray left", "spot:door handle".

"thing:NAME" is looked for in three places: the furniture of the chart ("things"), the chart's own "spots", and the storyboard: the shot that uses this take says where the person
stands and where the thing stands in the painting. A second word (left, right, top, low) means an edge of it, as one sees it. If the shot says that somebody else holds it at that moment ("held"), the goal is
the thing in that hand, on the side that lies nearer to the one who takes it: two hands on one thing never want the same place. Then the giver's take must be there first, grey is enough.
Where a place was painted from a floor plan, its file says how high every ledge is ("high"): then a thing lies at its true distance, and the hand goes over the counter to it, not to her own hip.
"plan:5.2, 1.9, 1.05" is a point of that floor plan itself, in metres: along, across, up. For a thing that no storyboard shows, or a hand on a wall.
"spots": {"door handle": [2210, 960]} is a point of the painting. A third number says how many metres nearer to the camera than the person it lies. Without it: .35 before somebody who
faces the camera, 0 beside somebody seen from the side. Then the chart needs "stands" and "place", if no storyboard uses the take yet."""
import json
import math
from pathlib import Path

import numpy as np

EDGES = ("left", "right", "top", "low")


class NoSpot(Exception):
    pass


def _shots(home, name):
    """Every shot of the storyboards that uses this take: the row of the person, the rows of its things, the place."""
    import board
    for f in sorted((home / "boards").glob("*.json")):
        b = board.load(f)                                      # with what lies there from shot to shot (lies.py)
        for i, s in enumerate(b.get("shots", ()), 1):
            u = b.get("setups", {}).get(s.get("setup"), {})
            for p in board.rows_of(u, s, "people", "who"):
                if p.get("take") == name and "stands" in p:
                    yield f"{f.stem}, shot {i}", board.painting(u), p, board.rows_of(u, s, "things", "thing"), board.rows_of(u, s, "people", "who")


class Spots:
    def __init__(self, c, name, home, eye, aim, mid, cam, furniture):
        self.c, self.name, self.home, self.furniture = c, name, Path(home), {q.get("name", "thing"): q for q in furniture}
        self.eye, self.mid, self.cam, self.told, self.shots = np.asarray(eye, float), np.asarray(mid, float), cam, {}, None
        self.here = {c.get("who")} | {q.get("who") for q in c.get("and", ())}          # they are in this chart, the stage itself knows where they are

    def _place(self, name):
        from night import film
        return film.Place(self.home, name)

    def _stage(self):
        """(where from, place, row of the person, things): the chart's own words first, then the storyboards."""
        if self.shots is None:
            own = [("the chart", self.c.get("place", "?"), {"stands": self.c["stands"], "away": self.c.get("distance", 1.)}, [], [])] if "stands" in self.c else []
            self.shots = own + list(_shots(self.home, self.name))
        if not self.shots:
            raise NoSpot(f"nobody knows where this person stands in the painting: no storyboard uses the take {self.name!r} yet. Write it there (\"take\", \"stands\"), or in the chart: \"place\": NAME, \"stands\": [x, y]")
        return self.shots

    def room(self, x, y, near, stage, true=False):
        """The point of the room behind a point of the painting. true: near is measured along the floor, for a place that knows its own depth."""
        _, place, row = stage[:3]
        head = self._place(place).head if place != "?" else 230.
        v = self.mid - self.eye
        d = float(v @ self.cam["fwd"])
        side = -1 if row.get("mirror") else 1
        metres = .23 * float(row.get("away", 1.)) / head
        right, down = side * (x - row["stands"][0]) * metres, (y - row["stands"][1]) * metres
        if true:                                               # on the same line of sight, but as far away as it really is
            ray = self.cam["fwd"] * d + self.cam["right"] * (float(v @ self.cam["right"]) + right) + self.cam["up"] * (float(v @ self.cam["up"]) - down)
            floor = v * [1, 1, 0]
            return self.eye + ray * (np.linalg.norm(floor) - near) / float(ray @ floor / np.linalg.norm(floor))
        k = (d - near) / d
        return self.eye + self.cam["fwd"] * (d - near) + self.cam["right"] * (float(v @ self.cam["right"]) + right) * k + self.cam["up"] * (float(v @ self.cam["up"]) - down) * k

    def _deep(self, stage, name, y):
        """How many metres nearer to the camera than the person something lies that stands on this ledge at this height of the painting. None: the place does not know."""
        place, row = self._place(stage[1]), stage[2]
        made, high = (place.told.get("made") or {}).get("camera"), (place.told.get("high") or {}).get(name)
        if not made or high is None or place.told.get("eye") is None or abs(y - place.told["eye"]) < 8:
            return None
        far = made["points_for_a_metre"] * made["distance"] * (made["at"][2] - high) / (y - place.told["eye"])
        mine = made["distance"] * float(row.get("away", 1.))
        return float(np.linalg.norm((self.mid - self.eye)[:2])) * (1 - far / mine) if .1 * mine < far < 3 * mine else None

    def _on_somebody(self, who, part, at):
        """A place on the body of somebody who has a take of their own in the same shot, as it is on that picture."""
        from night import takes
        for stage in self._stage():
            me, f = stage[2], max(0, at + int(stage[2].get("from", 0)))
            other = next((p for p in stage[4] if p["who"] == who and "take" in p and "stands" in p and int(p.get("enters", 0)) <= f < int(p.get("leaves", 10 ** 9))), None)
            if other is None:
                continue
            if not takes.file_of(self.home, other["take"]).exists():
                raise NoSpot(f"nobody knows yet where the {part} of {who} is. First: chart.py test charts/{other['take']}.json, then this one")
            t = takes.take(self.home, other["take"])
            rows = sorted((int(k), q) for k, q in (t.get("touch") or {}).get(who, {}).items())
            if not rows:
                raise NoSpot(f"the take {other['take']} is older than this program and does not know where {who} can be touched. Once more: chart.py test (or make) charts/{other['take']}.json")
            if part not in rows[0][1]:
                raise NoSpot(f"[\"{who}\", \"{part}\"]: there is no such place. There are: {', '.join(rows[0][1])}")
            g = f - int(other.get("from", 0))
            x, y, near = [q[part] for k, q in rows if k <= max(g, rows[0][0])][-1]
            k, metres = self._place(stage[1]).head / float(other.get("away", 1.)), float(np.linalg.norm((self.mid - self.eye)[:2]))
            return tuple(round(float(v), 4) for v in self.room(other["stands"][0] + (-1 if other.get("mirror") else 1) * x * k, other["stands"][1] + y * k, near + metres * (1 - float(other.get("away", 1.)) / float(me.get("away", 1.))), stage, True))
        raise NoSpot(f"[\"{who}\", \"{part}\"]: {who} is not in this chart, and in no shot that uses it with a take of their own")

    def _plan(self, words, stage):
        """A point of the floor plan, in metres, as a point of the room of this chart."""
        place, row = self._place(stage[1]), stage[2]
        c = (place.told.get("made") or {}).get("camera")
        try:
            p = np.array([float(x) for x in words.split(",")])
            assert len(p) == 3
        except (ValueError, AssertionError):
            raise NoSpot(f"\"plan:{words}\": three numbers are needed, along, across and up in metres: \"plan:5.2, 1.9, 1.05\"")
        if not c:
            raise NoSpot(f"\"plan:{words}\": {stage[1]} was not painted from a floor plan")
        at, to = np.array(c["at"], float), np.array(c["to"], float)
        f = (to - at) * [1, 1, 0] / np.linalg.norm((to - at)[:2])
        v = p - at
        deep, right, up = float(v @ f), float(v @ [f[1], -f[0], 0]), float(v[2])
        if deep < .2:
            raise NoSpot(f"\"plan:{words}\" lies behind the camera of {stage[1]}")
        mine = c["distance"] * float(row.get("away", 1.))      # the person of the chart stands where the storyboard says, in the measure of the chart
        head, px = place.head, c["points_for_a_metre"] * c["distance"] / deep
        x, y = place.told["size"][0] / 2 + right * px, place.told["eye"] - up * px
        return self.room(x, y, float(np.linalg.norm((self.mid - self.eye)[:2])) * (1 - deep / mine), stage, True)

    def tops(self):
        """[(lowest, highest corner)] of every table and counter in the places where the storyboards use this take, as boxes in the room of this chart. None: no storyboard, or a painting that does not know its tables."""
        try:
            stages = [q for q in self._stage() if q[1] != "?"]
        except NoSpot:
            return None
        out = []
        for stage in stages:
            told = self._place(stage[1]).told
            if "tops" not in told:
                return None
            for name, corners in told["tops"].items():
                up = float(told["high"].get(name, 0.))
                if .3 < up < 1.3:
                    try:
                        P = np.array([self._plan(f"{x},{y},{up}", stage) for x, y in corners], float)
                    except NoSpot:                             # behind the camera
                        continue
                    out.append((P.min(0) - [0, 0, .06], P.max(0)))
        return out

    def _in_a_hand(self, stage, t, at):
        """(place of the hand, which person) if somebody else holds the thing on picture `at` of this take."""
        from types import SimpleNamespace
        from night import film, takes
        me, f = stage[2], max(0, at + int(stage[2].get("from", 0)))
        now = [q[1] for q in t.get("held", ()) if not isinstance(q[0], str) and q[0] <= f] or ([f"{t['hand']} {t.get('which', 'right')}"] if "hand" in t else [])
        if not now or not isinstance(now[-1], str) or now[-1].rpartition(" ")[0] == me["who"]:
            return None
        who, _, which = now[-1].rpartition(" ")
        giver = next((p for p in stage[4] if p["who"] == who and "take" in p and "stands" in p), None)
        if giver is None:
            raise NoSpot(f"{stage[0]}: {who} holds the {t['thing']}, but comes from no take there (\"take\", \"stands\")")
        if not takes.file_of(self.home, giver["take"]).exists():
            raise NoSpot(f"{who} holds the {t['thing']} then, and nobody knows yet where that hand is. First: chart.py test charts/{giver['take']}.json, then this one")
        return film.grip_at(SimpleNamespace(home=self.home), self._place(stage[1]), giver, which, f), giver

    def _thing(self, name, edge, at):
        """A thing of the storyboard: its grip, or its middle, or an edge."""
        from night import film, plan
        from night.drawing import recorded
        for stage in self._stage():
            for t in stage[3]:
                if name not in (t.get("name"), t["thing"]):
                    continue
                place = self._place(stage[1])
                spots = [film.in_metres(place, q, stage[0]) | {"spot": q.get("spot")} for q in [t] + [q[1] for q in t.get("held", ()) if isinstance(q[1], dict)]]
                on, giver = next((q for q in spots if "x" in q or "at" in q), None), self._in_a_hand(stage, t, at)
                if on is None and giver is None:
                    continue
                size = place.head / float((on or t).get("away", t.get("away", 1.)))
                d = recorded(self.home, "things", t["thing"], dict(t.get("state", {})))
                high = float(t["size"]) if "size" in t else d.heads * size
                k = high / max(d.box.height(), 1e-6)
                grip = d.places.get("grip")
                if giver:                                      # it hangs from that hand: take it lower, on the own side
                    (x, y), who = giver
                    y += (d.box.bottom() - grip[1]) * k if grip is not None else high / 2
                    x -= (grip[0] - d.box.centerX()) * k if grip is not None else 0.
                    edge = edge or ("left" if stage[2]["stands"][0] < who["stands"][0] else "right")
                    return stage, x + {"left": -.42, "right": .42}.get(edge, 0.) * d.box.width() * k, y - high * {"top": .95, "low": .12}.get(edge, .35), None
                deep = None
                if "at" in on:
                    x, y = on["at"][0], on["at"][1] + high / 2
                else:
                    ledge = place.ledges.get(on.get("on"), (0, 0, (0, 0)))[2]
                    x, y = on["x"], on.get("y", sum(ledge) / 2)
                    deep = self._deep(stage, on.get("on"), y)
                if on["spot"]:                                 # metres on the floor plan: nothing has to be guessed from the height in the painting
                    mine = place.told["made"]["camera"]["distance"] * float(stage[2].get("away", 1.))
                    deep = float(np.linalg.norm((self.mid - self.eye)[:2])) * (1 - plan.deep(place.told, on["spot"]) / mine)
                dx, up = ((grip[0] - d.box.centerX()) * k, (d.box.bottom() - grip[1]) * k) if grip is not None and not edge else (0., high / 2)
                wide = d.box.width() * k / 2
                return stage, x + {"left": -wide, "right": wide}.get(edge, dx), y - (high if edge == "top" else .12 * high if edge == "low" else up), deep
        return None

    def find(self, word, at=0):
        """The point for "thing:tray left" or "spot:handle", on picture `at` of the chart."""
        if (word, at) in self.told:
            return self.told[word, at]
        kind, name = word.split(":", 1)
        name = name.strip()
        edge = next((e for e in EDGES if name.endswith(" " + e)), "")
        short = name[:-len(edge)].strip() if edge else name
        looks = math.radians(float((self.c.get("seen") or {}).get("looks", 40)))
        near = max(0., .35 * math.cos(looks))
        if kind == "plan":
            q = self._plan(name, self._stage()[0])
        elif kind == "thing" and short in self.furniture:
            import stage
            P = np.asarray(stage.thing({k: x for k, x in self.furniture[short].items() if k not in ("colour", "front")})["P"], float)
            m, s = P.mean(0), (P - P.mean(0)) @ self.cam["right"]
            q = np.array([m[0], m[1], P[:, 2].max()])
            q = q + self.cam["right"] * {"left": s.min(), "right": s.max()}.get(edge, 0.)
        elif name in (self.c.get("spots") or {}):
            v = self.c["spots"][name]
            q = self.room(v[0], v[1], v[2] if len(v) > 2 else near, self._stage()[0])
        elif kind == "thing" and (t := self._thing(short, edge, at)):
            q = self.room(t[1], t[2], near if t[3] is None else t[3], t[0], t[3] is not None)
        else:
            raise NoSpot(f"{word!r} is nowhere: not in \"things\" or \"spots\" of the chart, and no shot with the take {self.name!r} says where it stands (a row in \"things\" with \"on\" and \"x\")")
        self.told[word, at] = tuple(round(float(x), 4) for x in q)
        return self.told[word, at]

    def fill(self, x, at=0):
        """A pose with every such word turned into a point of the room."""
        if isinstance(x, str) and x.startswith(("thing:", "spot:", "plan:")):
            return self.find(x, at)
        if isinstance(x, dict):
            return {k: self.fill(v, at) for k, v in x.items()}
        if isinstance(x, (list, tuple)) and len(x) == 2 and all(isinstance(q, str) for q in x) and x[0] not in self.here and (self.home / "cast" / f"{x[0]}.json").exists():
            return self._on_somebody(x[0], x[1], at)
        if isinstance(x, (list, tuple)):
            return type(x)(self.fill(v, at) for v in x)
        return x
