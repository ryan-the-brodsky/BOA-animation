"""salon.py: one room in the evening, painted from three sides. salon(view, blur) -> a picture 1920 x 1080 (BGR, 0 to 1). A room of this style is soft and in one hue, about .7 as bright as a face before it, and has no lines: the people have the lines.
    mantel    the fireplace, the clock on it says ten, a mirror      window    a tall window and the dusk      wall    panels, and the door through which he came"""
import math, random
import cv2, numpy as np, skia
from parts import arr, col, fill, oval, paint, path, row, soft, surface

W, H = 1920, 1080
WALL, LOW, EDGE, DEEP, LIT = '#8d6f60', '#6f564d', '#a98974', '#4d3a38', '#c9a585'


def box(c, x0, y0, x1, y1, colour, a=None): fill(c, [(x0, y0, 1), (x1, y0, 1), (x1, y1, 1), (x0, y1, 1)], colour, a)


def panel(c, x0, y0, x1, y1, colour=WALL):
    """A frame in the wall: light above and left, shade below and right"""
    box(c, x0, y0, x1, y1, EDGE); box(c, x0 + 7, y0 + 7, x1, y1, DEEP); box(c, x0 + 7, y0 + 7, x1 - 7, y1 - 7, colour)


def strokes(c, x0, y0, x1, y1, n, long, thick, colours, seed, angle=90, alpha=.30):
    """What makes it painted: broad strokes of nearly the same colour"""
    r = random.Random(seed)
    for _ in range(n):
        x, y, l, t = r.uniform(x0, x1), r.uniform(y0, y1), long * r.uniform(.5, 1.3), thick * r.uniform(.6, 1.3); a = math.radians(angle + r.uniform(-7, 7)); u, v = math.cos(a), math.sin(a)
        fill(c, [(x - u * l - v * t, y - v * l + u * t, 0), (x, y + t * 1.2, 0), (x + u * l - v * t * .6, y + v * l, 0), (x + u * l * .9 + v * t, y + v * l * .9 - u * t, 0), (x, y - t, 0)], r.choice(colours), alpha)


def shell(c, seed):
    """Wall, cornice, skirting, floor"""
    box(c, 0, 0, W, H, WALL); strokes(c, 0, 80, W, 860, 130, 260, 46, ['#947565', '#86695b', '#9a7b69', '#7f6357'], seed); box(c, 0, 0, W, 64, EDGE); box(c, 0, 64, W, 78, DEEP); box(c, 0, 846, W, 900, LOW); box(c, 0, 846, W, 853, EDGE)
    box(c, 0, 900, W, H, '#5a4038'); strokes(c, 0, 910, W, H, 60, 240, 16, ['#6a4c41', '#513831', '#735446'], seed + 1, 0, .5)


def flame(c, x, y, h):
    for k, q in ((1., '#c25a2c'), (.72, '#ea9a44'), (.42, '#fbd98a')): fill(c, [(x - 34 * k, y, 0), (x - 30 * k, y - .45 * h * k, 0), (x - 6 * k, y - .72 * h * k, 0), (x + 4 * k, y - h * k, 1), (x + 20 * k, y - .62 * h * k, 0), (x + 34 * k, y - .30 * h * k, 0), (x + 30 * k, y, 0)], q, .92)


def candle(c, x, y):
    box(c, x - 26, y - 14, x + 26, y, '#b98a4c'); box(c, x - 7, y - 60, x + 7, y - 14, '#c79a58'); box(c, x - 11, y - 150, x + 11, y - 60, '#efe2c8'); c.drawPath(oval(x, y - 172, 9, 22), paint('#ffe9b0'))


def mantel(c):
    shell(c, 3); [panel(c, a, 130, b, 800) for a, b in ((60, 420), (1500, 1860))]; box(c, 640, 110, 1300, 530, '#b98a4c'); box(c, 662, 132, 1278, 530, '#74625f'); c.save(); c.clipRect(skia.Rect.MakeLTRB(662, 132, 1278, 530)); strokes(c, 680, 150, 1260, 520, 26, 160, 40, ['#84716c', '#695856', '#927d74'], 5, 60, .5); c.restore()      # the mirror
    box(c, 540, 560, 1400, 606, '#d9cbb8'); box(c, 560, 606, 1380, 640, '#b3a190'); box(c, 590, 640, 730, 900, '#c8b8a5'); box(c, 1210, 640, 1350, 900, '#a59382'); box(c, 730, 640, 1210, 700, '#bcab98'); box(c, 730, 700, 1210, 900, '#2e1f1e'); [flame(c, x, 896, h) for x, h in ((800, 70), (862, 120), (930, 150), (1000, 130), (1070, 160), (1136, 90))]
    c.drawPath(path(row("870,560! 870,470 900,420 970,402 1040,420 1070,470 1070,560!")), paint('#9a6a3a')); box(c, 850, 544, 1090, 562, '#7a4f2c'); c.drawPath(oval(970, 486, 54, 54), paint('#f1e6d0'))      # the clock: ten
    for deg, l, t in ((-60, 28, 7), (0, 40, 5)): x, y = 970 + l * math.sin(math.radians(deg)), 486 - l * math.cos(math.radians(deg)); c.drawLine(970, 486, x, y, skia.Paint(AntiAlias=True, Color=col('#2a1c1a'), StrokeWidth=t, StrokeCap=skia.Paint.kRound_Cap))
    [candle(c, x, 562) for x in (690, 1250)]; return [(690, 390, 1.), (1250, 390, 1.), (970, 850, 1.6)]


def window(c):
    shell(c, 11); [panel(c, a, 130, b, 800) for a, b in ((70, 380), (1560, 1850))]; box(c, 620, 60, 1320, 850, '#c4b19c'); box(c, 650, 90, 1290, 850, '#5d6f8c'); g = skia.GradientShader.MakeLinear([skia.Point(0, 90), skia.Point(0, 850)], [col('#46577a'), col('#7f86a0'), col('#d8a78c')], [0., .55, 1.]); c.drawRect(skia.Rect.MakeLTRB(650, 90, 1290, 850), skia.Paint(Shader=g))
    fill(c, "650,850! 650,700 720,640 800,690 880,650 960,720 1060,660 1160,700 1290,650! 1290,850!", '#3f4660'); [box(c, x - 9, 90, x + 9, 850, '#cbb8a2') for x in (970,)]; [box(c, 650, y - 7, 1290, y + 7, '#cbb8a2') for y in (330, 580)]
    for x0, x1, s in ((480, 730, 1), (1210, 1470, -1)): a, b = (x0, x1) if s > 0 else (x1, x0); fill(c, [(a, 40, 1), (b, 40, 1), (b - 20 * s, 400, 0), (b - 90 * s, 640, 0), (b - 60 * s, 900, 1), (a, 900, 1)], '#7b4a48'); strokes(c, min(a, b) + 20, 60, max(a, b) - 60, 880, 24, 330, 15, ['#8f5a55', '#643a3b', '#9c6860'], x0, 90, .7)
    return [(970, 760, 1.4)]


def wall(c):
    shell(c, 23); panel(c, 90, 150, 520, 900, '#7a5d50'); box(c, 120, 180, 490, 900, '#66493f'); [panel(c, 160, y0, 450, y1, '#6f5146') for y0, y1 in ((220, 500), (540, 860))]; c.drawPath(oval(462, 560, 11, 11), paint('#d0a35c'))      # the door
    [panel(c, a, 130, b, 800) for a, b in ((640, 1050), (1130, 1840))]; box(c, 1290, 210, 1690, 560, '#b98a4c'); box(c, 1312, 232, 1668, 538, '#5f6a66'); c.save(); c.clipRect(skia.Rect.MakeLTRB(1312, 232, 1668, 538)); strokes(c, 1330, 250, 1650, 520, 30, 120, 30, ['#6f7b70', '#52605f', '#8a8a72', '#4a5558'], 9, 20, .6); c.restore(); return [(560, 420, .8), (1240, 330, .8)]


def salon(view, blur=3, light=None):
    s = surface(W, H); lamps = {'mantel': mantel, 'window': window, 'wall': wall}[view](s.getCanvas()); a = np.clip(arr(s)[..., :3], 0, 1); y, x = np.mgrid[0:H, 0:W].astype(np.float32); a = soft(a, blur) if blur else a
    g = sum(k * np.exp(-(((x - u) / 420) ** 2 + ((y - v) / 330) ** 2)) for u, v, k in lamps)[..., None]; a = a * (.74 + .10 * (1 - y[..., None] / H)); return np.clip(1 - (1 - a) * (1 - g * .34 * np.array([.42, .68, 1.], np.float32)), 0, 1)
