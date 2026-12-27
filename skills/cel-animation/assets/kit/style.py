"""The look of the film, in one place. Change it and every drawing changes with it.

Drawings never name a colour by number. They say 'wool' or 'lamp', and the look decides what that is. Three looks stand below.
A film brings its own as FILM/look.json, which names only what is different:

    {"like": "cartoon", "second": 0.2, "paint": {"wool": "dfa63a", "jumper": "f1e2bf"}}

like: the look it begins with (usual: warm). paint: other values for the colours below, and new names of your own. Many colours may stand in groups,
{"Ann": {"coat": "3d4a63"}, "the shop": {"counter": "a5693f"}}: the name of a group is only for people.
The file is found by itself: beside the files a program is called with, beside the program, where you stand, or in a folder above one of these.
To try another look without editing:   KIT_LOOK=noir python look.py out.jpg arms@0     (or KIT_LOOK=other.json)"""
import json
import os
import re
import sys
from pathlib import Path

LOOK = "warm"                                      # <- the look, if the film has no look.json: a key of LOOKS below

FIELD = (1920, 1080)                               # the drawing field. All coordinates in the kit are in these units
FPS = 24
LIGHT = (-.55, -.83)                               # where the light comes from, seen on the screen: upper left

LOOKS = {
    # Warm, textured: watercolour on rough paper, a swelling brown-black line with a loose second pass
    "warm": dict(
        ink="2b2130", line=1.0, second=.34, rough=.65,     # line: thickness of all lines. second: strength of the wandering second line
        lean=0, fine=1,                                    # lean: how much heavier an outline is on the side away from the light, 0 to 1. fine: 2 is a hand that draws half as large, its waves are half as long. For small figures that are printed large
        wash=1.0, grain=1.0,                               # wash: cloudiness of the paint. grain: tooth of the paper in the finished frame
        shadow=("4b2142", .46), shade=1.0,                 # the dark side: mix this colour in, this much. shade: size of the shadow shapes
        shine=("fff0c0", .42),                             # the light side
        paint=dict(
            paper="efe2c4", skin="e6a878", skin2="b9774f", blush="d9684e", lips="a8433e", white="fbf2da", iris="3a3f4c",
            hair="4a3036", hair2="8a8584", wool="c9803a", wool2="3f7472", shirt="f1e3c1", check="8c4a45", apron="6b7f8f",
            wood="9a5f3c", wood2="6e3f33", wall="5e7672", wall2="49605f", night="26375a", night2="16223f", snow="cfdbe4", roof="3b3a56",
            stone="6a6a84", lamp="ffd98a", glow="ffb84d", brass="c79a45", clay="bf6a44", soil="4a322d", leaf="7ea04d", china="e9e2d0", steel="8fa0a8", accent="c23b3b")),
    # High contrast: solid black shadow shapes, thin contours, few colours
    "noir": dict(
        ink="0c0a10", line=.50, second=0, rough=.35, lean=0, fine=1,
        wash=.30, grain=.55,
        shadow=("0c0a10", 1.0), shade=1.75,
        shine=("fffaf0", .0),
        paint=dict(
            paper="e9e3d6", skin="e8d9c2", skin2="c9ad8e", blush="d9b39a", lips="8e2f2a", white="f6f1e6", iris="0c0a10",
            hair="17131b", hair2="b8b2a8", wool="b5352c", wool2="4c6a78", shirt="ece5d6", check="2a2630", apron="77736d",
            wood="8d8478", wood2="4a4448", wall="6f7f88", wall2="35404a", night="1b2836", night2="0c0a10", snow="dfe4e6", roof="14121a",
            stone="3c4654", lamp="f4c04a", glow="e8a02c", brass="c9a24a", clay="b5352c", soil="17131b", leaf="d9b23c", china="f0ebe0", steel="9aa6ac", accent="b5352c")),
    # A theatrical cartoon of the 1950s, painted on paper: clear colours, a light plum shadow, less cloud in the paint. The look of scripts/toon
    "cartoon": dict(
        ink="2b1a1c", line=1.0, second=.30, rough=.60, lean=0, fine=1,
        wash=.85, grain=.85,
        shadow=("5a2c55", .34), shade=.9,
        shine=("fff3cf", .45),
        paint=dict(
            paper="f3e8cd", skin="efb48a", skin2="b87650", blush="e0785c", lips="b5524a", white="fbf4e2", iris="4f3a2c",
            hair="6f4730", hair2="b9a893", wool="dfa63a", wool2="2f7672", shirt="f4e6c4", check="b4573f", apron="6d8dab",
            wood="a5693f", wood2="6f4130", wall="8db3a6", wall2="5d8683", night="2b3a68", night2="1d2440", snow="dbe6ec", roof="5b3550",
            stone="7d7a86", lamp="ffdc8c", glow="ffb84d", brass="cf9f45", clay="c0633f", soil="5a3a33", leaf="86a05a", china="ece4d2", steel="93a4a8", accent="c8412f")),
}


def _once(pairs):
    names = [k for k, _ in pairs]
    if (twice := sorted({k for k in names if names.count(k) > 1})):
        raise ValueError(f"{', '.join(twice)} stands there twice")
    return dict(pairs)


def _own(file):
    """The look.json of a film. What is wrong in it is said in words."""
    try:
        own = json.loads(Path(file).read_text(encoding="utf-8"), object_pairs_hook=_once)
        paint = _once([p for k, v in own.get("paint", {}).items() for p in (v.items() if isinstance(v, dict) else [(k, v)])])
    except (OSError, ValueError, AttributeError) as e:
        raise ValueError(f"{file} cannot be read: {e}") from None
    words = {"name", "like", *LOOKS["warm"]}
    bad = [f"no look has a word {k!r}. There are: {', '.join(sorted(words))}" for k in own if k not in words]
    pairs = {k: own[k] for k in ("shadow", "shine") if k in own}
    bad += [f"{k} is a colour and how much of it is mixed in, like [\"5a2c55\", 0.34]" for k, v in pairs.items() if not isinstance(v, list) or len(v) != 2]
    colours = {**paint, **{k: v[0] for k, v in pairs.items() if isinstance(v, list) and v}, **({"ink": own["ink"]} if "ink" in own else {})}
    bad += [f"{k}: {v!r} is no colour. Write six digits, like dfa63a" for k, v in colours.items() if not re.fullmatch("[0-9a-fA-F]{6}", str(v))]
    if bad:
        raise ValueError(f"{file}: " + "; ".join(bad))
    return {**own, **{k: tuple(v) for k, v in pairs.items()}, "paint": paint}


def of_film():
    """The look.json that belongs to this call, or None."""
    for a in (*sys.argv[1:], *sys.argv[:1], "."):
        try:
            p = Path(a).absolute()
            if p.exists():
                for f in (p, *p.parents):
                    if (f / "look.json").is_file():
                        return f / "look.json"
        except (OSError, ValueError):                          # a sentence and no path
            pass


class Look:
    """style.S.line, style.S.ink and so on: the values of the look in use."""
    def use(self, name):
        """name: a key of LOOKS, or the path of a look.json."""
        file, own = Path(name), {}
        if file.suffix == ".json":
            own = _own(file)
            name = own.pop("like", "warm")
            own.setdefault("name", file.absolute().parent.name if file.stem == "look" else file.stem)
        if name not in LOOKS:
            raise KeyError(f"no look called {name!r}; there are {list(LOOKS)}")
        look = LOOKS[name]
        self.__dict__.update({**look, "name": name, **own, "paint": {**look["paint"], **own.get("paint", {})}})

    def stamp(self, words=None):
        """A text that changes when the look changes, for a program that keeps finished pictures. words: of the colours only these count."""
        return repr([sorted((k, v) for k, v in vars(self).items() if k != "paint"), sorted((k, v) for k, v in self.paint.items() if words is None or k in words)])


S = Look()
S.use(os.environ.get("KIT_LOOK") or of_film() or LOOK)
