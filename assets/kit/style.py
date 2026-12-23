"""The look of the film, in one place. Change this file and every drawing changes with it.

Drawings never name a colour by number. They say 'wool' or 'lamp', and the look decides what that is.
To try the other look without editing:   KIT_LOOK=noir python look.py out.jpg arms@0"""
import os

LOOK = os.environ.get("KIT_LOOK", "warm")          # <- the look of your film: a key of LOOKS below

FIELD = (1920, 1080)                               # the drawing field. All coordinates in the kit are in these units
FPS = 24
LIGHT = (-.55, -.83)                               # where the light comes from, seen on the screen: upper left

LOOKS = {
    # Warm, textured: watercolour on rough paper, a swelling brown-black line with a loose second pass
    "warm": dict(
        ink="2b2130", line=1.0, second=.34, rough=.65,     # line: thickness of all lines. second: strength of the wandering second line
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
        ink="0c0a10", line=.50, second=0, rough=.35,
        wash=.30, grain=.55,
        shadow=("0c0a10", 1.0), shade=1.75,
        shine=("fffaf0", .0),
        paint=dict(
            paper="e9e3d6", skin="e8d9c2", skin2="c9ad8e", blush="d9b39a", lips="8e2f2a", white="f6f1e6", iris="0c0a10",
            hair="17131b", hair2="b8b2a8", wool="b5352c", wool2="4c6a78", shirt="ece5d6", check="2a2630", apron="77736d",
            wood="8d8478", wood2="4a4448", wall="6f7f88", wall2="35404a", night="1b2836", night2="0c0a10", snow="dfe4e6", roof="14121a",
            stone="3c4654", lamp="f4c04a", glow="e8a02c", brass="c9a24a", clay="b5352c", soil="17131b", leaf="d9b23c", china="f0ebe0", steel="9aa6ac", accent="b5352c")),
}


class Look:
    """style.S.line, style.S.ink and so on: the values of the look in use."""
    def use(self, name):
        if name not in LOOKS:
            raise KeyError(f"no look called {name!r}; there are {list(LOOKS)}")
        self.__dict__.update(LOOKS[name], name=name)


S = Look()
S.use(LOOK)
