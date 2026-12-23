"""The noises. Each one is built from how it comes about: what strikes what, how it rings, what rattles after it.

A noise is a function (r, w) -> (sound, moment). r: a random generator, w: the words of "how", w.sec: how long it was ordered (or None).
moment: the second of the sound that lies on the picture. The line @noise_(...) says which words it knows, how loud it is beside a voice (0 dB),
what lies on the picture, and how long it may be at most. More of them: write a function here, or put a recording into sounds/ of the film."""
import numpy as np

from .waves import RATE, T, TAU, band, echo, fast, grains, lay, line, noise, one, pan, reed, ring, size, soft, spread, squeak, stereo, through, thump, tick, wide

NOISES = {}


class Words:
    """The words of a "how", sorted: w["on"] is the word of the group on, or its first word. w("creak") is true if the word was said."""

    def __init__(self, groups, said, sec=None):
        self.said, self.sec = set(said), sec
        self.groups = {g: next((q for q in ws.split() if q in self.said), ws.split()[0]) for g, ws in groups.items() if ws}

    def __getitem__(self, group):
        return self.groups[group]

    def __call__(self, *words):
        return any(q in self.said or q in self.groups.values() for q in words)


def noise_(level, at="contact", most=1.5, lasts=False, **groups):
    """level: dB beside a voice. at: contact, begins, nearest. most: seconds. lasts: may be ordered with "for". groups: words; the first of each group is the usual one."""
    def keep(f):
        name = f.__name__.rstrip("_")
        NOISES[name] = dict(make=f, level=level, at=at, most=most, lasts=lasts, groups=groups, what=(f.__doc__ or "").strip().split("\n")[0])
        return f
    return keep


u = lambda r, a, b: float(r.uniform(a, b))
near = lambda r, x, by=.05: np.asarray(x, float) * r.uniform(1 - by, 1 + by, np.shape(x))
wobble = lambda r, t, many: np.interp(t, np.linspace(0, t[-1], int(many * t[-1]) + 2), r.normal(0, 1, int(many * t[-1]) + 2))


def bubble(r, f, long=.05, rise=.35):
    """A drop closes over a little air: a tone that rises."""
    t = T(long * 4)
    return np.sin(TAU * np.cumsum(f * (1 + rise * t / long / 4)) / RATE) * np.exp(-t / long) * (1 - np.exp(-t / .0012))


def click(r, freqs, t60=.03, sharp=1., d=.08):
    """Small, hard parts of metal or plastic that meet."""
    return ring(d, near(r, freqs), t60, 1 / np.arange(1, len(freqs) + 1) ** .5, r) * .5 + sharp * tick(r, d, 1800, 9000, .0018) * .5


# ==================================================================== steps
FLOOR = dict(                                                  # modes (Hz), their 60 dB time, how strong: thump, body, click; the click between which pitches and how short
    wood=([172, 288, 455, 730, 1180], .10, .8, .55, .40, 900, 5200, .0035),
    stairs=([128, 215, 342, 560, 905], .19, 1., .8, .34, 700, 4600, .004),
    tile=([610, 1240, 2350, 3900], .045, .45, .34, .85, 1500, 9000, .0028),
    stone=([330, 720, 1500], .05, .6, .35, .60, 700, 6500, .0045),
    street=([240, 520], .035, .7, .35, .42, 350, 4200, .009),
    metal=([212, 541, 905, 1370, 2210, 3140, 4420], .34, .5, .75, .5, 1200, 8000, .003),
    carpet=([120, 205], .05, 1., .5, .30, 180, 1300, .018),
    grass=([95, 160], .04, .6, .25, .25, 1500, 8000, .03),
    gravel=([110, 190], .04, .5, .2, .0, 500, 5000, .01),
    snow=([84, 150], .04, .45, .2, .0, 500, 5000, .01),
    wet=([300, 640, 1400], .045, .55, .3, .55, 900, 7500, .004))


@noise_(-9, most=.9, on="wood tile carpet gravel snow wet stairs street stone metal grass", who="man woman child boots barefoot trainers", pace="walk run")
def step(r, w):
    """one step: the heel, then the ball of the foot. Give a list in "at", one number for each contact"""
    on, who, run = w["on"], w["who"], w("run")
    modes, t60, low, body, hard, lo, hi, fall = FLOOR[on]
    high, weight, sharp = dict(man=(1, 1, 1), woman=(1.35, .55, 1.7), child=(1.5, .5, .7), boots=(.86, 1.35, 1.1), barefoot=(1.1, .8, .12), trainers=(1.05, .8, .4))[who]
    touch = lambda k, dull: k * lay(low * weight * .5 * thump(.22, 150 * high, 82 * high ** .5, .012, .035),
                                    body * .8 * ring(.36, near(r, modes) * high ** .4, near(r, np.full(len(modes), t60), .2), 1 / np.arange(1, len(modes) + 1) ** .35),
                                    body * dull * 1.1 * tick(r, .3, 280, 2200, .020),
                                    hard * sharp * dull * 2.8 * tick(r, .2, lo, min(hi * high, 12000), fall * u(r, 1.2, 1.9)))
    gap = u(r, .035, .05) if run else u(r, .085, .13)
    y = [touch(1, 1), (gap, touch(u(r, .5, .7) if run else u(r, .28, .42), .6))]
    if who == "barefoot":
        y.append(.5 * tick(r, .1, 250, 2200, .011))
    if on in ("gravel", "snow"):
        d, stones = .24 if run else .32, on == "gravel"
        crust = grains(r, d, 520 if stones else 900, (.002, .011 if stones else .006), 900 if stones else 700, 8000 if stones else 5200, [(0, 1), (.05, .5), (gap, .3), (gap + .05, 1), (d * .85, .1), (d * .9, 0)])
        if not stones:                                         # it breaks, then it is pressed: a low creak of the crystals
            t = T(d)
            press = band(noise(r, d), 350, 2600) * (.35 + .65 * np.abs(np.sin(TAU * 34 * t + 5 * np.sin(TAU * 3 * t)))) * np.exp(-((t - .12) / .06) ** 2)
            crust = .7 * crust + 1.1 * one(press)
        y.append(1.25 * soft(crust, .001, .05))
    if on == "grass":
        y.append(.8 * soft(band(noise(r, .22), 1800, 8500) * np.exp(-((T(.22) - .05) / .05) ** 2), .004, .05))
    if on == "wet":
        y += [(q, k * band(noise(r, .25), 1400, 9000) * np.exp(-T(.25) / .024)) for q, k in ((.006, .55), (gap + .004, .4))]          # heel and ball both splash
        y += [(u(r, .03, .2), u(r, .05, .2) * bubble(r, u(r, 900, 2600), .012)) for _ in range(5)]
    if on in ("street", "stone"):
        y.append(.22 * grains(r, .2, 160, (.001, .005), 1500, 8000, [(0, 1), (.2, .3)]))
    if on == "stairs" and r.random() < .5:
        y.append((.05, .12 * soft(one(through(squeak(r, .16, 90, 150), [420, 880, 1650], .02)), .03, .06)))
    return soft(lay(*y), .0003, .06), 0


# ==================================================================== doors and furniture
LEAF = dict(wood=([71, 116, 163, 241, 338, 486, 702, 1010], .24, 1.), glass=([176, 415, 612, 948, 1420, 2310, 3350], .34, .8), metal=([94, 208, 367, 621, 984, 1510, 2300, 3420], .95, 1.),
            cupboard=([190, 335, 520, 790, 1180, 1720], .10, .7), fridge=([62, 105, 170, 260], .12, 1.), car=([88, 141, 226, 330, 517, 868], .10, 1.), garden=([140, 262, 410, 655, 990, 1600], .16, .8))


@noise_(-2, "contact", 2.4, how="shut open slam latch lock unlock creak", of="wood glass metal cupboard fridge car garden sliding")
def door(r, w):
    """a door. shut, slam, latch, lock: the contact lies on the picture. open, creak: the picture on which it begins"""
    how, of = w["how"], w["of"]
    bolt = lambda k=1.: k * lay(click(r, [1850, 3150, 4700], .045, 1.2), (.018, .7 * click(r, [1450, 2600, 4100], .04, .8)), .35 * ring(.09, near(r, [420, 690]), .05))
    if how in ("lock", "unlock"):
        turn = one(lay(bolt(), 1.1 * ring(.2, near(r, [260, 510, 880, 1700]), .08), .6 * thump(.12, 160, 120, .01, .02)))
        return soft(lay(.25 * grains(r, .12, 60, (.001, .003), 2500, 9000), (.13, .3 * bolt()), (.3, turn)), .001, .05), .3
    if how == "latch":
        return soft(bolt(), .0003, .03), 0
    if how == "creak":
        d = min(w.sec or 1.1, 2.2)
        y = squeak(r, d, u(r, 60, 90), u(r, 190, 280)) * line(T(d), (0, .1), (.1, .8), (d * .4, .5), (d * .7, 1), (d, 0))
        return soft(through(y, near(r, [510, 940, 1680, 2750]), .025, [1, 1.1, 1, .6]), .02, .1), 0
    if of == "sliding":
        d = .55
        roll = one(spread(noise(r, d), [(0, 300), (d, 520)], .9, [(0, 0), (.08, .7), (d - .05, 1), (d, .4)]) * (1 + .4 * np.sin(TAU * 23 * T(d))))
        stop = one(lay(thump(.3, 140, 85, .02, .05), .8 * ring(.4, near(r, LEAF["glass"][0]), .16, .6), .5 * tick(r, .1, 500, 5000, .006)))
        return (soft(lay(.5 * roll, (d, .25 * stop)), .02, .1), 0) if how == "open" else (soft(lay(.35 * roll, (d, stop)), .02, .1), d)
    modes, t60, big = LEAF[of]
    if how == "open":
        if of == "fridge":
            return soft(lay(tick(r, .12, 250, 2500, .018), .8 * thump(.15, 120, 90, .01, .03), (.08, .15 * grains(r, .3, 14, (.02, .05), 2200, 7000))), .001, .06), 0
        d = .75
        air = one(spread(noise(r, d), [(0, 260), (d * .5, 520), (d, 300)], .8, [(0, 0), (.2, .5), (.4, 1), (d, 0)]))
        y = [bolt(.5), (.11, bolt(.8)), (.12, .4 * ring(.3, near(r, modes), t60 * .5, 1 / np.arange(1, len(modes) + 1) ** .7)), (.14, .12 * air)]
        if of in ("wood", "garden", "metal"):
            y.append((.22, .12 * soft(one(through(squeak(r, .35, 70, 170), near(r, [560, 1050, 1900]), .025)), .08, .15)))
        return soft(lay(*y), .0005, .1), 0
    slam = how == "slam"
    t60 = t60 * (1.6 if slam else 1)
    blow = lay(.9 * big * thump(.45, 128 if slam else 118, 70, .02, .085 if slam else .055),
               .9 * ring(max(.6, t60), near(r, modes, .03), t60 * (300 / (np.array(modes) + 300)) ** .3, 1 / np.arange(1, len(modes) + 1) ** .3, r),
               (2.4 if slam else 1.5) * tick(r, .3, 200, 3800 if slam else 2600, .022), (.004, (1.4 if slam else .8) * tick(r, .2, 900, 6500, .008)))
    y = [blow, (.012 if slam else u(r, .022, .036), bolt(.55 if of in ("wood", "metal", "garden", "car") else .12))]
    wall = dict(wood=(.085, .75, 85, 620), glass=(.07, .5, 140, 900), metal=(.10, .5, 80, 700), garden=(.05, .4, 120, 900), car=(.06, .6, 80, 520), fridge=(.05, .5, 80, 500), cupboard=(.035, .4, 160, 900))[of]
    y.append((.004, wall[1] * band(noise(r, .6), *wall[2:]) * np.exp(-T(.6) / wall[0])))          # the frame and the wall go on for a while: that makes it a door and not a foot
    if slam:                                                   # the wall answers, and what hangs on it
        y += [(.05, .20 * band(noise(r, .5), 200, 1800) * np.exp(-T(.5) / .12)), (.09, .16 * grains(r, .35, 40, (.004, .02), 400, 3500, [(0, 1), (.35, 0)]))]
    if of == "glass":
        y.append((.01, .22 * grains(r, .28, 90, (.004, .018), 1800, 7000, [(0, 1), (.28, .02)])))
    if of == "fridge":
        y.append((.03, .16 * lay(*[(u(r, 0, .12), u(r, .3, 1) * ring(.25, near(r, [2100, 3400, 5600], .1), .12)) for _ in range(4)])))
    if of == "garden":
        y.append((.16, bolt(.4)))
    return soft(lay(*y), .0003, .15), 0


@noise_(-7, "contact", 1.3, how="scrape sit creak down up", on="wood tile carpet")
def chair(r, w):
    """a chair. scrape, up, creak: begins on the picture. sit: the weight arrives. down: put down on its legs"""
    how = w["how"]
    if how in ("scrape", "up"):
        d = min(w.sec or u(r, .42, .6), 1.2)
        t = T(d)
        rate = line(t, (0, 60), (.12, 125), (d, 85)) * (1 + .1 * wobble(r, t, 25))
        slips = np.diff(np.floor(np.cumsum(rate) / RATE), prepend=0) * r.uniform(.5, 1.2, len(t))        # the leg sticks and slips, a hundred times a second
        y = one(through(slips, near(r, [305, 610, 1130, 1920, 3150]) * (1.25 if w["on"] == "tile" else 1), .03, [1, 1, .8, .5, .3])) + .14 * one(band(noise(r, d), 500, 5000))
        y = y * line(t, (0, 0), (.05, .7), (d * .4, 1), (d * .85, .7), (d, 0))
        return soft(band(y, 0, 900) if w["on"] == "carpet" else y, .01, .06), 0
    if how == "sit":
        y = lay(.5 * thump(.3, 130, 85, .02, .05), .8 * ring(.4, near(r, [155, 215, 290, 430]), .16, [1, .9, .7, .4]), .35 * band(noise(r, .4), 150, 1800) * np.exp(-T(.4) / .07), (.09, .16 * soft(one(through(squeak(r, .26, 150, 95), near(r, [390, 760, 1400]), .03)), .03, .09)))
        return soft(y, .002, .08), 0
    if how == "creak":
        return soft(through(squeak(r, .5, u(r, 70, 110), u(r, 130, 190)), near(r, [420, 800, 1450, 2300]), .03, [1, 1, .8, .4]) * line(T(.5), (0, .1), (.1, .8), (.3, .4), (.4, 1), (.5, 0)), .02, .08), 0
    leg = lambda k: k * lay(.8 * thump(.15, 170, 110, .01, .025), ring(.2, near(r, [245, 480, 860, 1500]), .06), .6 * tick(r, .08, 700, 5000, .003))
    return soft(lay(leg(1), (u(r, .03, .06), leg(.6)), (u(r, .09, .13), leg(.35))), .0003, .05), 0


@noise_(-7, "contact", 1.2, how="bump put slide", of="wood metal glass")
def table(r, w):
    """a table. bump: somebody knocks against it, and what stands on it rattles. put: something is laid on it. slide: begins on the picture"""
    if w["how"] == "slide":
        d = min(w.sec or .5, .8)
        return soft(spread(noise(r, d), [(0, 500), (d / 2, 900), (d, 600)], 1., [(0, 0), (.06, 1), (d * .7, .8), (d, 0)]), .01, .06), 0
    m = dict(wood=[142, 236, 365, 570, 890], metal=[180, 420, 760, 1290, 2100], glass=[260, 700, 1330, 2400])[w["of"]]
    y = [.8 * thump(.25, 150, 95, .012, .04), ring(.4, near(r, m), .13 if w["of"] == "wood" else .4, 1 / np.arange(1, len(m) + 1) ** .6), .6 * tick(r, .1, 400, 3500, .005)]
    if w["how"] == "bump":
        y += [(u(r, .02, .2), u(r, .04, .12) * ring(.2, near(r, [2300, 3700, 5900], .12), .1)) for _ in range(6)]
    return soft(lay(*y), .0003, .08), 0


@noise_(-7, "contact", 1., how="shut open")
def drawer(r, w):
    """a drawer with things in it. shut: it runs, and meets the frame on the picture. open: begins on the picture"""
    shut = w["how"] == "shut"
    d = .30 if shut else .42
    t = T(d)
    run = one(spread(noise(r, d), [(0, 420), (d, 700 if shut else 520)], 1., [(0, 0), (.04, .8), (d * .8, 1), (d, .3)]) * (1 + .4 * wobble(r, t, 95)))
    stop = one(lay(.8 * thump(.2, 150, 100, .01, .035), ring(.25, near(r, [210, 370, 640, 1090]), .08), .7 * tick(r, .1, 500, 5000, .005)))
    rattle = .22 * lay(*[(u(r, 0, .14), u(r, .3, 1) * ring(.15, near(r, [2700, 4300, 6700], .15), .07)) for _ in range(6)])
    return soft(lay((.25 if shut else .4) * run, (d, (1. if shut else .45) * stop), (d + .005, rattle)), .004, .06), d if shut else 0


# ==================================================================== on the table
@noise_(-7, "contact", 1.6, how="down saucer clink stir", full="full empty")
def cup(r, w):
    """a cup of china. down: on wood. saucer: on its plate. clink: two cups. stir: a spoon goes round, begins on the picture"""
    china = np.array([1720, 2890, 4350, 6150]) * (.92 if w["full"] == "full" else 1.12) * u(r, .96, 1.04)
    t60 = .09 if w["full"] == "full" else .2
    if w["how"] == "stir":
        d, y, q = min(w.sec or 1.2, 1.5), [], 0
        while q < d - .1:
            y.append((q, u(r, .4, 1) * lay(ring(.12, near(r, china * 1.1, .01), .07, [1, .8, .5, .3]), .3 * tick(r, .05, 2500, 9000, .002))))
            q += u(r, .11, .17)
        y.append((0, .06 * one(band(noise(r, d), 1500, 6000))))
        return soft(lay(*y), .001, .06), 0
    if w["how"] == "clink":
        return soft(lay(ring(.6, china * 1.15, .3, [1, .8, .5, .3], r, beat=.004), .3 * tick(r, .05, 2500, 9000, .002)), .0003, .1), 0
    if w["how"] == "saucer":
        y = lambda k: k * lay(ring(.7, near(r, [2080, 3420, 5150, 7300], .02), .42, [.8, .8, .8, .6], r), .5 * ring(.3, china, t60), .9 * tick(r, .06, 1500, 11000, .003), .3 * thump(.1, 260, 210, .01, .02))
        return soft(lay(y(1), (u(r, .035, .06), y(.4)), (u(r, .09, .12), y(.25)), (u(r, .15, .19), y(.12))), .0003, .1), 0
    y = lay(.5 * thump(.18, 190, 135, .01, .035), .5 * ring(.25, near(r, [146, 312, 505, 820]), .09), .42 * ring(.4, china, t60, [1, .8, .6, .4], r), 1.1 * tick(r, .08, 700, 7000, .004))
    return soft(lay(y, (u(r, .04, .07), .22 * y)), .0003, .06), 0


@noise_(-8, "contact", 2.2, how="down clink")
def glass(r, w):
    """a drinking glass. down: on wood. clink: two glasses, it rings"""
    g = near(r, [1180, 2690, 4720, 7250], .04)
    if w["how"] == "clink":
        return soft(lay(ring(1.9, g * 1.3, [1.6, 1.1, .7, .4], [1, .7, .5, .3], r, beat=.003), .8 * ring(1.5, near(r, g * 1.37, .02), [1.2, .8, .5, .3], [1, .7, .5, .3], r), .5 * tick(r, .04, 3000, 12000, .0012)), .0002, .3), 0
    return soft(lay(.6 * thump(.15, 210, 160, .01, .03), .6 * ring(.2, near(r, [160, 330, 560]), .08), .5 * ring(.35, g, .22, [1, .8, .5, .3], r), .6 * tick(r, .06, 1200, 9000, .002)), .0003, .08), 0


@noise_(-7, "contact", 1.4, how="down stack slide")
def plate(r, w):
    """a plate. down: on the table. stack: on other plates. slide: begins on the picture"""
    p = near(r, [1130, 2240, 3580, 5350, 7100], .03)
    if w["how"] == "slide":
        x = noise(r, .5)
        return soft((one(band(x, 900, 5000)) + .5 * one(through(x, p, .1))) * line(T(.5), (0, 0), (.1, 1), (.4, .8), (.5, 0)), .01, .1), 0
    stack = w["how"] == "stack"
    hit_ = lambda k: k * lay(ring(.6, p, .4 if stack else .2, [1, .9, .7, .5, .3], r), .6 * tick(r, .06, 1500, 9000, .003), (0 if stack else .6) * ring(.2, near(r, [190, 340, 560]), .1), (.15 if stack else .5) * thump(.15, 180, 130, .01, .03))
    return soft(lay(hit_(1), (u(r, .03, .05), hit_(.5)), (u(r, .07, .1), hit_(.25))), .0003, .1), 0


@noise_(-9, "contact", 1.4, how="down eat drop")
def cutlery(r, w):
    """knife and fork. down: laid on the table. eat: on a plate, begins on the picture. drop: they fall on the floor"""
    metal = lambda k=1.: lay(ring(.4, near(r, [2350, 3980, 5650, 8100], .12) * k, .18, [1, .8, .7, .4], r), .5 * tick(r, .1, 2500, 11000, .0015))
    if w["how"] == "drop":
        falls = (0, 1), (u(r, .07, .1), .7), (u(r, .16, .2), .6), (u(r, .24, .3), .35), (u(r, .32, .42), .3), (u(r, .4, .5), .15)
        return soft(lay(*[(q, k * lay(metal(), .4 * ring(.1, near(r, [310, 720]), .05))) for q, k in falls]), .0002, .1), 0
    if w["how"] == "eat":
        d = min(w.sec or 1.2, 1.4)
        return soft(lay(*[(q + (u(r, 0, .12) if q else 0), u(r, .4, 1) * lay(.6 * metal(.9), .6 * ring(.2, near(r, [1130, 2240, 3580], .03), .1))) for q in np.arange(0, d - .45, .24)]), .0002, .1), 0
    return soft(lay(.9 * metal(), .5 * ring(.12, near(r, [280, 520]), .06), .3 * thump(.1, 190, 150, .01, .02), (u(r, .04, .08), .5 * metal(1.1))), .0003, .08), 0


@noise_(-10, "begins", 6., True, of="glass cup sink")
def pour(r, w):
    """water runs into a glass or a cup; the tone rises while it fills"""
    d = w.sec or 2.
    sink = w["of"] == "sink"
    rush = one(spread(noise(r, d), 1400 if sink else [(0, 900), (d, 1700)], .9, [(0, 0), (.08, 1), (d - .15, .9), (d, 0)]))
    drops = [(q, u(r, .1, .5) * bubble(r, u(r, 1, 2.4) * (510 if sink else np.interp(q, [0, d], [480, 900])), u(r, .008, .02))) for q in np.sort(r.uniform(.05, max(.06, d - .2), int(38 * d)))]
    return soft(lay(.35 * rush, *drops)[:size(d)], .02, .1), 0


@noise_(-9, "begins", 8., True, how="boil whistle click")
def kettle(r, w):
    """a kettle. boil: it rolls. whistle: steam. click: it switches itself off, on the picture"""
    if w["how"] == "click":
        return soft(lay(click(r, [1300, 2600, 4200], .04), .4 * ring(.1, near(r, [420, 800]), .05)), .0003, .03), 0
    d = w.sec or 3.
    t = T(d)
    boil = one(spread(noise(r, d), 420, .8)) * (1 + .3 * wobble(r, t, 12))
    if w["how"] == "whistle":
        f = np.cumsum(2050 * (1 - .25 * np.exp(-t / .5)) * (1 + .004 * np.sin(TAU * 6 * t))) / RATE
        return soft(.25 * boil + (np.sin(TAU * f) + .3 * np.sin(TAU * 2 * f) + .15 * one(band(noise(r, d), 1800, 6000))) * line(t, (0, .1), (min(1, d / 2), 1), (d, 1)), .15, .2), 0
    return soft(lay(.6 * boil, *[(q, u(r, .1, .5) * bubble(r, u(r, 300, 900), .02)) for q in r.uniform(0, max(.01, d - .1), int(45 * d))])[:len(t)], .15, .2), 0


# ==================================================================== paper and cloth
@noise_(-12, "begins", 1.6, how="sheet crumple tear fold envelope down")
def paper(r, w):
    """paper. sheet: taken or turned. crumple, tear, fold, envelope. down: laid on a table, on the picture"""
    how = w["how"]
    if how == "down":
        return soft(lay(.8 * tick(r, .2, 300, 3500, .012), .3 * grains(r, .2, 120, (.002, .008), 1200, 8000, [(0, 1), (.2, .1)])), .001, .05), 0
    d = min(w.sec or dict(sheet=.42, crumple=.9, tear=.55, fold=.35, envelope=.7)[how], 1.5)
    t = T(d)
    if how == "tear":
        k = np.interp(t, np.linspace(0, d, int(d * 220)), r.lognormal(-.2, .7, int(d * 220)))
        return soft(one(band(noise(r, d) * k, 700, 7500)) * line(t, (0, .3), (.05, .7), (d * .8, 1), (d, 0)), .005, .04), 0
    y = grains(r, d, dict(sheet=170, crumple=420, fold=150, envelope=200)[how], (.002, .014), 800, 9000, [(0, .3), (d * .3, 1), (d * .6, .5), (d, .1)])
    flap = band(noise(r, d), 350, 2600) * np.exp(-((t - d * .35) / (d * .18)) ** 2) * (1 + .6 * np.sin(TAU * 17 * t + u(r, 0, 6)))       # the sheet bends and pushes air
    y = y + (.5 if how == "sheet" else .15) * one(flap)
    if how == "fold":
        y = lay(y, (d * .6, .5 * one(band(noise(r, .12), 1500, 7000) * np.hanning(size(.12)))))
    return soft(y, .012, .08), 0


@noise_(-7, "contact", 1.2, how="shut page drop down")
def book(r, w):
    """a book. shut: it claps. page: turned, begins on the picture. down: on a table. drop: on the floor"""
    how = w["how"]
    if how == "page":
        d = .5
        y = band(noise(r, d), 900, 7500) * line(T(d), (0, 0), (.08, .5), (.2, .3), (.33, 1), (d, 0)) * (1 + .4 * np.sin(TAU * 13 * T(d)))
        return soft(one(y) + .4 * grains(r, d, 60, (.002, .01), 1200, 8000), .02, .08), 0
    big = dict(shut=.5, down=.8, drop=1.3)[how]
    y = lay(.7 * big * thump(.3, 170, 100, .012, .045), 1.4 * tick(r, .2, 250, 3200, .015), .5 * ring(.25, near(r, [190, 350, 610]), .1), (.006, .3 * band(noise(r, .15), 1500, 6000) * np.exp(-T(.15) / .02)))
    return soft(lay(y, (u(r, .05, .08), (.35 if how == "drop" else .1) * y)), .0004, .08), 0


@noise_(-10, "contact", 1.4, how="down rustle zip shut")
def bag(r, w):
    """a bag. down: full, on the floor. shut: the clasp. rustle, zip: begin on the picture"""
    how = w["how"]
    if how == "zip":
        d = .5
        t = T(d)
        teeth = np.diff(np.floor(np.cumsum(line(t, (0, 190), (.25, 420), (d, 300))) / RATE), prepend=0) * r.uniform(.5, 1.3, len(t))
        return soft((one(through(teeth, [1900, 3300, 5200, 7600], .006, [1, 1, .8, .5])) + .15 * one(band(noise(r, d), 2000, 9000))) * line(t, (0, .2), (.04, .7), (.35, 1), (d, .2)), .005, .02), 0
    if how == "rustle":
        d = .7
        return soft(grains(r, d, 380, (.001, .007), 1800, 11000, [(0, .3), (.15, 1), (.35, .3), (.5, .8), (d, 0)]), .01, .1), 0
    if how == "shut":
        return soft(lay(click(r, [2100, 3500, 5200], .05, 1.2), (.03, .5 * click(r, [1700, 2900], .04))), .0003, .03), 0
    return soft(lay(1.1 * thump(.3, 120, 78, .015, .06), .9 * band(noise(r, .3), 200, 2200) * np.exp(-T(.3) / .035), (.03, .3 * grains(r, .3, 60, (.004, .02), 500, 4500, [(0, 1), (.3, 0)])), (.02, .12 * click(r, [2300, 3900], .06))), .001, .1), 0


@noise_(-17, "begins", 1.4, how="sleeve coat blanket flap brush")
def cloth(r, w):
    """clothes that move: sleeve (small), coat (put on or taken off), blanket, flap (in the wind), brush (a hand over it)"""
    how = w["how"]
    d = min(w.sec or dict(sleeve=.38, coat=1., blanket=.8, flap=.5, brush=.45)[how], 1.3)
    t = T(d)
    rubs = dict(sleeve=1, coat=4, blanket=2, flap=3, brush=2)[how]
    e = sum(u(r, .5, 1) * np.exp(-((t - c) / (d / rubs * u(r, .22, .32))) ** 2) for c in (np.arange(rubs) + .45) * d / rubs)
    y = spread(noise(r, d), [(q, u(r, 900, 2200)) for q in np.linspace(0, d, rubs * 2 + 1)], 1.1) * e
    if how in ("coat", "blanket", "flap"):
        y = lay(one(y), *[(max(0, (k + .45) * d / rubs - .01), (.9 if how == "flap" else .45) * tick(r, .15, 130, 1500, .018)) for k in range(rubs)])[:len(t)]
    return soft(y, .02, .08), 0


# ==================================================================== hands and blows
def palms(r):
    f = u(r, 850, 1500)
    return soft(lay(one(through(tick(r, .12, 300, 7000, .006), near(r, [f, f * 1.9, f * 3.1], .05), .012, [1, .6, .4], .05)), .3 * one(tick(r, .12, 700, 7000, .004)), .3 * thump(.1, 330, 240, .01, .015)), .0002, .03)


@noise_(-4, most=.4)
def clap(r, w):
    """one clap of two hands"""
    return palms(r), 0


@noise_(-12, most=.5)
def pat(r, w):
    """a hand on a shoulder, on cloth, on a back"""
    return soft(lay(.9 * thump(.2, 190, 120, .012, .03), .8 * tick(r, .15, 250, 1900, .014)), .001, .05), 0


@noise_(-5, "contact", 1.3, on="wood glass metal table", many="three once twice")
def knock(r, w):
    """knuckles on a door. The first knock lies on the picture"""
    m, t60 = dict(wood=([188, 322, 530, 860, 1420], .09), glass=([420, 980, 1720, 2900], .12), metal=([160, 410, 760, 1320, 2150, 3300], .4), table=([150, 262, 415, 690, 1100], .07))[w["on"]]
    m, y, q = near(r, m), [], 0
    for k in dict(once=[1], twice=[1, .85], three=[.95, 1, .8])[w["many"]]:
        y.append((q, k * u(r, .9, 1.1) * lay(.6 * thump(.12, 230, 170, .01, .022), ring(.4, near(r, m, .01), t60, 1 / np.arange(1, len(m) + 1) ** .5), .6 * tick(r, .08, 500, 4200, .003))))
        q += u(r, .17, .23)
    return soft(lay(*y), .0003, .08), 0


@noise_(2, most=1.2, on="body face wood metal wall table")
def hit(r, w):
    """a blow. body: a fist into a coat; face: a slap; wood, metal, wall, table: something hard is struck"""
    on = w["on"]
    if on == "body":
        y = lay(1. * thump(.4, 150, 66, .02, .06), 2.6 * tick(r, .25, 260, 1700, .020), .9 * tick(r, .12, 900, 5000, .007), (.02, .22 * band(noise(r, .25), 700, 4000) * np.exp(-T(.25) / .05)))
    elif on == "face":
        y = lay(1.3 * palms(r), .6 * thump(.2, 220, 130, .012, .035))
    elif on == "metal":
        y = lay(.7 * thump(.3, 160, 90, .015, .05), ring(1.1, near(r, [215, 487, 803, 1290, 1985, 2870, 4120]), [1., .9, .8, .6, .45, .3, .2], [.8, 1, .9, .8, .6, .5, .3], r, beat=.004), 1.1 * tick(r, .1, 900, 8000, .004))
    else:
        m = dict(wood=[138, 243, 391, 640, 1010, 1650], wall=[92, 170, 280], table=[118, 205, 340, 560, 900])[on]
        y = lay(.9 * thump(.4, 140, 75, .02, .06), ring(.5, near(r, m), .2, 1 / np.arange(1, len(m) + 1) ** .3), 1.7 * tick(r, .2, 350, 4200, .011))
        if on == "table":
            y = lay(y, *[(u(r, .02, .16), u(r, .05, .16) * ring(.2, near(r, [2300, 3700, 5900], .12), .12)) for _ in range(7)])
    return soft(np.tanh(1.5 * one(y)), .0003, .1), 0


@noise_(1, most=2., what="body heavy small coin", on="wood stone carpet")
def fall(r, w):
    """something falls on the floor: body (knees or hip first, then the rest), heavy (a box), small (a wooden thing, it jumps), coin"""
    what = w["what"]
    if what == "coin":
        c, y, q, gap = near(r, [4180, 6950, 9120, 11800], .04), [], 0, .22
        for k in range(9):
            y.append((q, .75 ** k * lay(ring(.45, near(r, c, .004), [.4, .33, .22, .15], [1, .8, .6, .4], r), .4 * tick(r, .05, 3000, 12000, .0012), .25 * ring(.08, near(r, [420, 900]), .04))))
            q, gap = q + gap, gap * .72
        return soft(lay(*y), .0002, .15), 0
    if what == "small":
        jump = lambda k: k * lay(ring(.2, near(r, [410, 760, 1290, 2150], .06), .07, [1, .9, .6, .4]), .5 * thump(.1, 230, 170, .01, .02), .6 * tick(r, .06, 900, 6000, .0025))
        return soft(lay(jump(1), (u(r, .13, .17), jump(.5)), (u(r, .23, .28), jump(.3)), (u(r, .31, .35), jump(.17)), (u(r, .37, .4), jump(.1))), .0003, .05), 0
    dull = dict(wood=3200, stone=4200, carpet=1900)[w["on"]]
    drop = lambda k, f: k * lay(.8 * thump(.45, f * 1.9, f, .02, .07), 1.6 * tick(r, .3, 220, dull, .028), (.9 if w["on"] == "wood" else .4) * ring(.45, near(r, [130, 188, 262, 402, 655]), .24, [1, 1, .9, .7, .4]))
    if what == "heavy":
        return soft(np.tanh(1.6 * one(lay(drop(1, 58), (u(r, .06, .09), drop(.45, 70)), (.02, .2 * grains(r, .4, 60, (.004, .02), 400, 3500, [(0, 1), (.4, 0)]))))), .0004, .15), 0
    y = lay(drop(.65, 74), (u(r, .14, .19), drop(1, 60)), (u(r, .30, .38), drop(.4, 85)), (.05, .16 * band(noise(r, .5), 700, 4000) * np.exp(-((T(.5) - .16) / .12) ** 2)))
    return soft(np.tanh(1.5 * one(y)), .0004, .15), 0


@noise_(3, most=2.4, what="glass plate window wood ice")
def break_(r, w):
    """something breaks: glass, plate, window (large, more pieces), wood (a branch or a board), ice"""
    what = w["what"]
    if what == "wood":
        y = [lay(tick(r, .2, 400, 7000, .005), .8 * ring(.2, near(r, [310, 640, 1180, 2100]), .06), .7 * thump(.2, 190, 110, .012, .03)), (.02, .3 * grains(r, .35, 160, (.001, .006), 900, 8000, [(0, 1), (.35, 0)]))]
        y += [(q, k * lay(tick(r, .1, 700, 7000, .003), .5 * ring(.12, near(r, [420, 900, 1700], .1), .04))) for q, k in zip(np.sort(r.uniform(.012, .3, 9)), np.linspace(.8, .15, 9))]
        return soft(lay(*y), .0003, .08), 0
    if what == "ice":
        return soft(lay(tick(r, .3, 900, 9000, .006), ring(.7, near(r, [780, 1650, 2900, 4300]), .12), (.03, .5 * grains(r, .5, 90, (.001, .008), 1500, 9000, [(0, 1), (.5, 0)])), (.01, .4 * one(spread(noise(r, .5), [(0, 3500), (.4, 700)], .4, [(0, 1), (.5, 0)])))), .0003, .1), 0
    low, many, long, d = dict(glass=(2300, 26, .22, .55), plate=(1100, 18, .11, .45), window=(1500, 70, .3, 1.3))[what]
    y = [1.3 * lay(tick(r, .2, 700, 11000, .009), .5 * thump(.15, 210, 140, .012, .03), .6 * ring(.5, near(r, np.array([1, 1.62, 2.7, 4.1]) * low, .05), .16))]
    for q in np.r_[r.exponential(.05, many // 2), r.uniform(.16, d, many - many // 2)]:             # the first pieces at once, the others when they reach the floor
        k, f = u(r, .12, .6) * np.exp(-max(0, q - .2) * 1.6), low * u(r, .8, 3.4)
        y.append((q + .003, k * lay(ring(min(1.2 * long, .5), f * np.array([1, 1.72, 2.6]), long * u(r, .3, 1.2), [1, .6, .4], r), .5 * tick(r, .03, 2500, 12000, .0012))))
    return soft(lay(*y), .0002, .15), 0


@noise_(-6, "begins", 1.4, how="creak crack")
def beam(r, w):
    """wood under a load. creak: slow, begins on the picture. crack: one sharp crack, on the picture"""
    if w["how"] == "crack":
        return soft(lay(tick(r, .15, 500, 7000, .004), .9 * ring(.25, near(r, [260, 545, 1010, 1900]), .08), .6 * thump(.2, 170, 105, .01, .03)), .0003, .06), 0
    d = 1.1
    t = T(d)
    slips = np.diff(np.floor(np.cumsum(line(t, (0, 28), (.4, 70), (.7, 45), (d, 90))) / RATE), prepend=0) * r.uniform(.4, 1.2, len(t))
    return soft(through(slips, [240, 470, 830, 1400], .03, [1, 1, .7, .4]) * line(t, (0, .1), (.2, .7), (.5, .5), (.9, 1), (d, 0)), .02, .1), 0


# ==================================================================== small machines
@noise_(-10, most=.4, how="light lever button")
def switch(r, w):
    """a switch. light: on the wall; lever: heavy; button: soft"""
    if w["how"] == "lever":
        return soft(lay(click(r, [620, 1150, 2300], .07, 1.2, .2), .8 * thump(.15, 210, 140, .01, .03), (.05, .6 * click(r, [480, 1300, 2700], .06, 1., .15))), .0003, .05), 0
    k = .5 if w["how"] == "button" else 1
    return soft(lay(k * click(r, [1650, 2900, 4600], .025), .5 * ring(.08, near(r, [380, 720]), .03), (u(r, .012, .02), .5 * k * click(r, [1350, 2500], .02))), .0003, .02), 0


@noise_(1, most=3., lasts=True, how="short long")
def spark(r, w):
    """electricity jumps over"""
    d = w.sec or (.35 if w["how"] == "short" else 1.1)
    t = T(d)
    gate = (np.repeat(r.random(int(d * 70) + 2) > .45, size(1 / 70) + 1)[:len(t)]) * line(t, (0, 1), (d * .6, .6), (d, 0))
    arc = one(band(noise(r, d) * (np.sin(TAU * 60 * t) ** 2 > .3), 900, 11000))
    return soft(lay(1.2 * one(tick(r, .1, 600, 12000, .005)), .8 * arc * gate, .3 * one(reed(120 * t, 30, .6)) * gate), .0002, .05), 0


@noise_(-8, "begins", 1.2, how="jingle down lock take")
def keys(r, w):
    """a bunch of keys. jingle, take: begins on the picture. down: thrown on a table. lock: a key goes in, begins on the picture"""
    key = lambda k: k * lay(ring(.35, near(r, [2900, 4650, 6400, 8300, 11050], .13), .17, [.8, 1, .8, .5, .3], r), .4 * tick(r, .05, 3000, 12000, .0013))
    if w["how"] == "down":
        return soft(lay(*[(q, key(k)) for q, k in zip([0, .012, .03, .06, .1, .17], [1, .9, .8, .5, .35, .15])], .6 * thump(.12, 200, 150, .01, .025), .6 * ring(.2, near(r, [240, 460]), .07)), .0003, .08), 0
    if w["how"] == "lock":
        return soft(lay(*[(q, .4 * click(r, [2700, 4300, 6100], .02)) for q in (0, .03, .055, .075, .1)], (.13, key(.25))), .0003, .05), 0
    d = .8 if w["how"] == "jingle" else .35
    return soft(lay(key(.6), *[(q, key(u(r, .25, 1))) for q in np.sort(r.uniform(.02, d - .1, int(22 * d)))]), .001, .1), 0


@noise_(-7, "begins", 60., True, how="ring buzz old beep hang")
def phone(r, w):
    """a telephone. ring: soft notes, twice; buzz: on a table; old: a bell; beep: a key; hang: the receiver is put down, on the picture"""
    how = w["how"]
    if how == "beep":
        t = T(.12)
        return soft(np.sin(TAU * 1209 * t) + np.sin(TAU * 770 * t), .004, .01), 0
    if how == "hang":
        return soft(lay(.9 * ring(.2, near(r, [310, 640, 1150, 1900]), .05), .6 * thump(.1, 220, 170, .01, .02), .6 * tick(r, .08, 900, 6000, .003), (.045, .5 * ring(.2, near(r, [390, 820, 1500]), .04))), .0003, .04), 0
    d, y, q = w.sec or dict(ring=2.6, buzz=1.6, old=2.)[how], [], 0
    if how == "buzz":
        while q < d - .3:
            n = min(.45, d - q)
            t = T(n)
            y.append((q, soft(one(through(reed(158 * t, 26, .7), [240, 510, 980, 2100], .02, [1, 1, .7, .3])) * (1 + .35 * np.sign(np.sin(TAU * 79 * t))), .02, .03)))
            q += .75
    elif how == "old":
        for k, q in enumerate(np.arange(0, max(.1, d - .5), 1 / 21.)):
            y.append((q, .6 * ring(.6, np.array([1290, 2710, 4130, 5880]) * (1 if k % 2 else 1.19), [.9, .6, .4, .25], [1, .7, .5, .3])))
    else:
        while q < max(.1, d - .4):
            y += [(q + i * .13, ring(.8, np.array([1, 3.99, 9.2]) * f, [.7, .2, .06], [1, .22, .08], soft=.002)) for i, f in enumerate((784, 988, 1175, 988))]
            q += 1.3
    return soft(lay(*y), .002, .12), 0


@noise_(-12, "begins", 60., True, how="keys typewriter")
def typing(r, w):
    """somebody types: keys of a computer, or an old typewriter"""
    d, y, q, old = w.sec or 2., [], 0, w["how"] == "typewriter"
    while q < d - .1:
        k = u(r, .6, 1)
        if old:
            y.append((q, k * lay(ring(.2, near(r, [1380, 2620, 3950, 5800]), .05, [1, .9, .7, .4]), .9 * tick(r, .06, 900, 8000, .0025), .6 * thump(.1, 200, 140, .01, .02))))
        else:
            y += [(q, k * lay(1.1 * tick(r, .05, 2200, 11000, .004), .22 * ring(.08, near(r, [230, 455, 910], .1), .03), .5 * tick(r, .05, 700, 2500, .004))), (q + u(r, .06, .09), .4 * k * tick(r, .04, 2500, 11000, .003))]
        q += float(np.clip(r.lognormal(np.log(.13), .42), .05, .4)) if r.random() > .16 else u(r, .3, .7)          # never like a drum
    return soft(lay(*y), .0003, .04), 0


@noise_(-21, "contact", 600., True, how="wall large watch alarm")
def clock(r, w):
    """a clock ticks once a second, the first tick on the picture. wall, large (a pendulum), watch (five in a second), alarm (it rings)"""
    how = w["how"]
    d = w.sec or (2. if how == "alarm" else 4.)
    if how == "alarm":
        t = T(d)
        beep_ = np.sin(TAU * 2048 * t) + .35 * np.sin(TAU * 4096 * t)
        return soft(beep_ * np.interp(t % .5, [0, .004, .07, .074, .125, .129, .195, .199, .25, .254, .32, .324, .5], [0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0]), .002, .01), 0
    f, t60, gap, low = dict(wall=(2300, .035, 1., 480), large=(1350, .09, 1., 230), watch=(4300, .02, .2, 1500))[how]
    y = []
    for i in range(max(1, int(np.ceil(d / gap)))):
        a, b, k = (1, 1, 1) if i % 2 == 0 else (.86, .9, .82)
        y.append((i * gap, k * lay(ring(.12, near(r, np.array([1, 1.63, 2.4]) * f * a, .008), t60, [1, .6, .4]), .7 * ring(.12, low * b, .05), .5 * tick(r, .04, 1800, 8000, .0015))))
    return soft(lay(*y), .0003, .03), 0


@noise_(-6, most=8., of="shop door school church desk small", how="once twice")
def bell(r, w):
    """a bell. shop: over a door, it dances; door: two notes; school: electric; church: far and large; desk: one stroke; small: clear and light"""
    of = w["of"]
    b = lambda f, long, k=1.: k * lay(ring(long, f * np.array([1, 2.76, 5.4, 8.93]), long * np.array([.95, .55, .3, .15]), [1, .55, .3, .15], r, beat=.0025), .15 * tick(r, .04, 3000, 11000, .0012))
    if of == "shop":
        return soft(lay(*[(q, b(near(r, 1850, .006), 1.1, k)) for q, k in ((0, 1), (.11, .7), (.21, .85), (.35, .5), (.52, .35), (.72, .2), (.97, .1))]), .0003, .3), 0
    if of == "door":
        g = lambda f: ring(1.9, f * np.array([1, 2.0, 3.01, 4.2]), [1.8, .9, .5, .3], [1, .35, .15, .08], r, .002, .0015)
        return soft(lay(g(659.3), (.55, .95 * g(523.3))), .001, .4), 0
    if of == "school":
        return soft(lay(*[(q, u(r, .8, 1) * ring(.4, near(r, [1180, 2630, 4010, 6100], .002), [.4, .3, .2, .1], [1, .8, .6, .3])) for q in np.arange(0, w.sec or 1.6, 1 / 23.)]), .0003, .3), 0
    if of == "church":
        f = 262.
        g = lay(ring(5.4, f * np.array([.5, 1, 1.19, 1.5, 2, 2.51, 2.66, 3.01, 4.17, 5.43]), [6, 5, 3.8, 3, 2.6, 1.7, 1.6, 1.3, .9, .6], [.5, .8, .7, .4, 1, .4, .35, .4, .3, .2], r, .003, .0012), .2 * tick(r, .05, 600, 4000, .006))
        return soft(lay(g, (2.3, .9 * g)) if w["how"] == "twice" else g, .001, 1.), 0
    f, long = dict(desk=(2250, 2.2), small=(1480, 1.8))[of]
    return soft(lay(b(f, long), (.45, .8 * b(f, long))) if w["how"] == "twice" else b(f, long), .0003, .4), 0


@noise_(-9, most=20., lasts=True, how="one two alarm error fanfare")
def beep(r, w):
    """a small machine speaks: one, two (rising), error (falling), alarm (goes on), fanfare (three notes)"""
    how = w["how"]
    g = lambda f, d=.12: soft(np.sin(TAU * f * T(d)) + .25 * np.sin(TAU * 2 * f * T(d)) + .1 * np.sin(TAU * 3 * f * T(d)), .004, .03)
    if how == "alarm":
        return soft(lay(*[(q, g(880 if i % 2 == 0 else 660, .24)) for i, q in enumerate(np.arange(0, max(.1, (w.sec or 2.) - .2), .28))]), .004, .03), 0
    fs = dict(one=[988], two=[784, 1175], error=[494, 370], fanfare=[784, 988, 1319])[how]
    return lay(*[(i * .13, g(f, .3 if i and i == len(fs) - 1 else .12)) for i, f in enumerate(fs)]), 0


@noise_(-8, most=.6)
def shutter(r, w):
    """a camera takes a picture"""
    return soft(lay(click(r, [1900, 3400, 5200], .03, 1.3), .4 * ring(.1, near(r, [350, 700]), .03), (.05, .8 * click(r, [1500, 2800, 4400], .03, 1.2)), (.085, .12 * one(band(noise(r, .18), 1500, 5000)) * np.hanning(size(.18)))), .0003, .03), 0


@noise_(-7, "contact", 60., True, how="ding doors run")
def lift(r, w):
    """a lift. ding: it has arrived. doors: they slide, begins on the picture. run: it moves"""
    if w["how"] == "ding":
        return soft(ring(2.2, 1046.5 * np.array([1, 2.01, 3.02, 5.4]), [2., .9, .5, .2], [1, .3, .12, .06], r, .001, .001), .001, .5), 0
    doors = w["how"] == "doors"
    d = 1.5 if doors else w.sec or 3.
    t = T(d)
    hum = one(through(reed(np.cumsum(line(t, (0, 70), (d * .25, 118), (d * .8, 118), (d, 60))) / RATE, 14, .8), [240, 480, 950], .02)) + .25 * one(band(noise(r, d), 300, 3000))
    y = hum * line(t, (0, 0), (.15, 1), (d - .2, .9), (d, 0))
    return soft(lay(y, (d - .08, .8 * lay(thump(.2, 150, 100, .01, .04), .5 * tick(r, .1, 500, 4000, .006)))) if doors else y, .02, .1), 0


# ==================================================================== street
def going_by(r, y, far=6., speed=13., side=1.):
    """Something that sounds steadily goes past us: louder and brighter when near, higher before and lower behind (Doppler). Nearest in the middle."""
    n = len(y)
    t = (np.arange(n) - n / 2) / RATE
    way = np.sqrt(far ** 2 + (speed * t) ** 2)
    heard = np.interp(np.arange(n) / RATE - (way - far) / 343, np.arange(n) / RATE, y, left=0, right=0)
    k = far / way
    out = heard * k ** 1.6 + band(heard, 0, 900) * k * (1 - k) * .8
    return pan(soft(out, .3 * n / RATE, .3 * n / RATE), side * .75 * np.clip(speed * t / way, -1, 1))


def motor(r, sec, turns, rough=.06, cylinders=2):
    """An engine: explosions in the pipe. turns: revolutions in a second, a number or a curve."""
    t = T(sec)
    f = (line(t, *turns) if isinstance(turns, list) else np.full(len(t), float(turns))) * cylinders
    phase = np.cumsum(f * (1 + .012 * wobble(r, t, 9))) / RATE
    each = np.interp(phase, np.arange(int(phase[-1]) + 3), r.lognormal(0, rough * 2, int(phase[-1]) + 3))
    puff = np.exp(-(phase % 1) * 7) - .13
    y = through(puff * each, [96, 185, 330, 620, 1250], [.04, .03, .02, .01, .006], [.5, 1, 1.8, 2.6, 2.2])
    return one(band(y, 120)) + .22 * one(band(noise(r, sec), 90, 700)) + .24 * one(band(noise(r, sec), 350, 3500) * np.exp(-(phase % 1) * 3))


@noise_(-5, "nearest", 60., True, how="pass stop start idle horn door brake", speed="town fast slow")
def car(r, w):
    """a car. pass: nearest to us on the picture. stop: it stands still on the picture. start: the starter begins on it. idle, horn, brake, door"""
    how = w["how"]
    if how == "door":
        return door(r, Words(NOISES["door"]["groups"], ["shut", "car"]))
    if how == "horn":
        d = w.sec or .55
        t = T(d)
        return soft(through(reed(415 * t, 24, .75) + reed(523 * t, 20, .75), [900, 1700, 2800], .008, [1, 1, .6]), .015, .06), 0
    if how == "idle":
        return soft(motor(r, w.sec or 4., 13.5), .25, .4), 0
    if how == "start":
        t = T(.7)
        crank = one(through(np.sin(TAU * 9 * t) ** 2 * reed(190 * t, 16, .7), [310, 760, 1500], .02)) + .2 * one(band(noise(r, .7), 500, 4000))
        return soft(lay(.5 * soft(one(crank), .01, .05), (.62, motor(r, 2.4, [(0, 12), (.25, 34), (.8, 17), (2.4, 14)]))), .01, .6), 0
    if how == "brake":
        d = .9
        return soft(through(band(noise(r, d), 500, 6000), [1180, 1240, 2390, 3600], .09, [1, .9, .5, .3]) * line(T(d), (0, .2), (.15, 1), (.7, .8), (d, 0)), .02, .1), 0
    if how == "stop":
        d = 3.4
        t = T(d)
        y = motor(r, d, [(0, 28), (2.2, 15), (3., 13.5), (d, 13.5)]) + .7 * one(spread(noise(r, d), [(0, 900), (2.6, 350), (d, 300)], 1.1)) * line(t, (0, 1), (2.6, .15), (3., 0), (d, 0))
        y = lay(y * line(t, (0, .1), (1.5, .5), (2.8, 1), (d, .6)), (2.2, .10 * one(ring(.8, [1950, 2960], .9, [1, .4], r) * np.hanning(size(.8)))))
        return soft(y, .5, .4), 3.
    v, d, turns = dict(slow=(7., 6., 20), town=(12., 5., 30), fast=(26., 3.6, 48))[w["speed"]]
    y = .55 * motor(r, d, turns) + .8 * one(band(noise(r, d), 350, 4500 if v > 20 else 3000))
    return going_by(r, y, 5., v, r.choice((-1, 1))), d / 2


@noise_(-5, "contact", 8., how="stop pass doors")
def bus(r, w):
    """a bus. stop: it stands on the picture, then the air of the brakes. pass: nearest on the picture. doors: they fold open, begins on the picture"""
    how = w["how"]
    hiss = lambda d: one(spread(noise(r, d), [(0, 5200), (d, 2600)], .9, [(0, 0), (.02, 1), (d * .5, .5), (d, 0)]))
    if how == "doors":
        return soft(lay(.6 * hiss(.5), (.12, .5 * one(band(noise(r, .6), 200, 1800)) * np.hanning(size(.6))), (.7, .7 * lay(thump(.2, 160, 105, .01, .04), .5 * tick(r, .1, 400, 3500, .006)))), .005, .1), 0
    if how == "pass":
        d = 6.
        return going_by(r, motor(r, d, 21, .08, 3) + .6 * one(band(noise(r, d), 200, 2200)), 6., 10., r.choice((-1, 1))), 3.
    y = motor(r, 5., [(0, 24), (2.4, 13), (3., 10.5), (5, 10)], .1, 3) * line(T(5.), (0, .08), (1.5, .45), (2.9, 1), (3.4, .7), (5, .5))
    squeal = ring(1.1, [1420, 2130, 3050], 2., [1, .5, .3], r) * np.hanning(size(1.1))
    return soft(lay(one(y), (1.9, .10 * one(squeal)), (3.05, .5 * hiss(.7))), .4, 1.), 3.


@noise_(-9, "nearest", 60., True, how="far pass horn whistle")
def train(r, w):
    """a train. far: over rails behind the houses, loudest on the picture. pass: nearest on the picture. horn, whistle: far away, begins on the picture"""
    how = w["how"]
    if how in ("horn", "whistle"):
        d = w.sec or 1.8
        t = T(d)
        y = sum(reed(f * (t - .015 * .1 * (1 - np.exp(-t / .1))), 9, 1.2) for f in ((311, 370, 466) if how == "horn" else (740, 880, 1175))) + .4 * one(band(noise(r, d), 600, 3000))
        return echo(soft(band(y, 200, 2600), .12, .4), 2.2, .5, 1800), 0
    far = how == "far"
    d, y = w.sec or (7. if far else 8.), []
    for q in np.arange(.1, d - .8, .85 if far else .62):       # two axles over a joint, twice
        for dq, k in ((0, 1), (.10, .85), (.27, .55), (.37, .5)):
            y.append((q + dq + u(r, 0, .012), k * u(r, .8, 1.1) * lay(thump(.2, 130, 80, .012, .04), .8 * ring(.2, near(r, [230, 420, 790, 1480]), .08), .4 * tick(r, .08, 500, 4500, .005))))
    y = .7 * one(lay(np.zeros(size(d)), *y)[:size(d)]) + .35 * one(spread(noise(r, d), 420, 1.3))
    if far:
        return echo(soft(band(y, 180, 1100) * line(T(d), (0, .1), (d / 2, 1), (d, .1)), .8, 1.2), 1.6, .4, 1500), d / 2
    return going_by(r, y, 7., 15., r.choice((-1, 1))), d / 2


@noise_(-9, most=2.5, how="bell wheel brake")
def bicycle(r, w):
    """a bicycle. bell: ring ring. wheel: it runs free, begins on the picture. brake"""
    how = w["how"]
    if how == "wheel":
        return soft(lay(*[(q, u(r, .5, 1) * click(r, [3100, 5200, 7600], .012, .8, .03)) for q in np.cumsum(np.linspace(.028, .07, 30)) - .028 if q < 1.4]), .001, .1), 0
    if how == "brake":
        return soft(one(ring(.5, near(r, [2150, 2210, 4300]), 3., [1, .8, .3], r) * np.hanning(size(.5))) + .15 * one(band(noise(r, .5), 1500, 6000)) * np.hanning(size(.5)), .02, .1), 0
    trill = lambda at, k: [(at + q, k * u(r, .8, 1) * ring(.9, np.array([2480, 4730, 6900]) * (1 if i % 2 else 1.012), [.9, .5, .3], [1, .5, .25], r)) for i, q in enumerate(np.arange(0, .22, .031))]
    return soft(lay(*trill(0, 1), *trill(.38, .9)), .0003, .3), 0


@noise_(-7, "begins", 60., True, how="run small ship plane")
def engine(r, w):
    """a machine that runs: run (a motor), small (a hum with a whirr), ship (deep and slow), plane (far above)"""
    how, d = w["how"], w.sec or 4.
    t = T(d)
    if how == "small":
        y = reed(np.cumsum(148. * (1 + .003 * np.sin(TAU * 2.1 * t))) / RATE, 20, .9) * (1 + .15 * np.sin(TAU * 24.6 * t))
        return soft(one(through(y, [300, 620, 1300, 2500], .012, [1, .9, .8, .5])) + .15 * one(band(noise(r, d), 800, 5000)), .25, .35), 0
    if how == "plane":
        y = one(spread(noise(r, d), [(0, 500), (d / 2, 620), (d, 380)], 1.)) + .3 * one(reed(np.cumsum(line(t, (0, 122), (d, 108))) / RATE, 12, .8))
        return echo(soft(y * line(t, (0, .3), (d / 2, 1), (d, .3)), d * .25, d * .3), 1.5, .3, 1500), 0
    return soft(motor(r, d, 16 if how == "run" else 5.5, .1, 2 if how == "run" else 3), .3, .4), 0


# ==================================================================== air, water, fire, sky
@noise_(-7, "nearest", 2., size="small large")
def whoosh(r, w):
    """something goes quickly through the air. The picture on which it is fastest"""
    d, a, b, c = (.34, 500, 2100, 800) if w["size"] == "small" else (.95, 160, 900, 260)
    y = spread(noise(r, d), [(0, a), (d * .55, b * u(r, .9, 1.15)), (d, c)], [(0, .8), (d * .55, .55), (d, .8)], [(0, 0), (d * .25, .2), (d * .55, 1), (d * .7, .45), (d, 0)])
    return soft(wide(one(y), 7, .3), .01, .05), d * .55


@noise_(-3, most=2.4, size="small large foot")
def splash(r, w):
    """something falls into water: small (a stone), large (a body), foot (into a puddle)"""
    d, lo, hi, dies, many = dict(small=(.6, 900, 7000, .06, 14), large=(2., 350, 8000, .32, 60), foot=(.5, 1000, 8500, .07, 16))[w["size"]]
    t = T(d)
    y = [1.2 * band(noise(r, d), lo, hi) * np.exp(-t / dies) * (1 - np.exp(-t / .004)), (1. if w["size"] == "large" else .35) * thump(.3, 170, 75, .03, .06)]
    y += [(q, u(r, .1, .55) * np.exp(-q / d) * bubble(r, u(r, 380, 2300), u(r, .008, .035))) for q in r.uniform(.02, d * .9, many)]
    return soft(lay(*y), .0005, .15), 0


@noise_(-14, most=.6, on="water sink stone")
def drip(r, w):
    """one drop. Into water, into a sink of metal, on stone"""
    f = u(r, 950, 1500)
    if w["on"] == "stone":
        return soft(lay(tick(r, .1, 1200, 8000, .003), .4 * bubble(r, f * 1.6, .008)), .0003, .03), 0
    y = lay(.25 * tick(r, .05, 1500, 8000, .002), (.004, bubble(r, f, .03, .5)), (.05, .25 * bubble(r, f * 1.45, .015, .4)))
    return soft(lay(y, .4 * ring(.4, near(r, [640, 1130, 1980]), .2, [1, .7, .4])) if w["on"] == "sink" else y, .0005, .05), 0


@noise_(-10, "begins", 60., True, how="run shower shut")
def tap(r, w):
    """water from a tap. run, shower. shut: the last of it, begins on the picture"""
    shut = w["how"] == "shut"
    d = .8 if shut else w.sec or 3.
    t = T(d)
    y = one(band(noise(r, d), 1200 if w["how"] == "shower" else 700, 6500)) * (1 + .12 * wobble(r, t, 30)) + .5 * one(through(noise(r, d), [410, 830, 1500], .012))
    if shut:
        y = lay(y * line(t, (0, 1), (.35, .2), (.5, 0), (d, 0)), (.3, .3 * one(through(squeak(r, .12, 260, 180), [900, 1900], .015) * np.hanning(size(.12)))), (.62, .3 * bubble(r, 1300, .02)))
    return soft(y, .04, .08 if shut else .2), 0


@noise_(-9, "begins", 600., True, size="small large", how="burn light out")
def fire(r, w):
    """a fire. burn: it goes on. light: a match, on the picture. out: water on it"""
    how, big = w["how"], w["size"] == "large"
    if how == "light":
        d = .9
        return soft(lay(.8 * band(noise(r, .12), 1500, 9000) * np.exp(-T(.12) / .03), (.06, one(spread(noise(r, d), [(0, 3200), (.15, 1500), (d, 700)], 1., [(0, 0), (.04, 1), (.2, .45), (d, 0)])))), .001, .15), 0
    if how == "out":
        d = 1.4
        return soft(one(spread(noise(r, d), [(0, 5200), (d, 2600)], .9, [(0, 0), (.03, 1), (.4, .5), (d, 0)])) + .15 * grains(r, d, 60, (.002, .008), 1500, 9000), .005, .3), 0
    d = w.sec or 4.
    flap = 1 + .4 * wobble(r, T(d), 9)
    y = ((.55 if big else .22) * one(band(noise(r, d), 90, 900 if big else 500)) + .10 * one(band(noise(r, d), 900, 5000))) * flap + (.55 if big else .5) * grains(r, d, 26 if big else 13, (.001, .007), 800, 10000)
    pops = [(q, u(r, .2, .8) * lay(tick(r, .06, 700, 9000, .002), .4 * ring(.06, near(r, [600, 1300], .3), .02))) for q in r.uniform(0, max(.1, d - .1), int((3 if big else 1.6) * d))]
    return soft(lay(y, *pops), .2, .4), 0


@noise_(-9, "begins", 60., True, how="gust howl breeze")
def wind(r, w):
    """wind. gust: comes and goes; howl: in a crack of the house; breeze: leaves"""
    how, d = w["how"], w.sec or 3.
    e = [(0, 0), (d * .25, .5), (d * .45, 1), (d * .7, .55), (d, 0)]
    if how == "breeze":
        return soft(wide(spread(noise(r, d), [(0, 2600), (d * .45, 4200), (d, 2600)], .9, e) * (1 + .3 * wobble(r, T(d), 14))), .1, .2), 0
    y = one(spread(noise(r, d), [(0, 260), (d * .45, 560), (d, 280)], .9, e))
    y = .5 * y + one(spread(noise(r, d), [(0, 520), (d * .3, 700), (d * .5, 860), (d, 560)], .07, e)) if how == "howl" else y + .35 * one(spread(noise(r, d), [(0, 900), (d * .45, 2000), (d, 900)], .8, e))
    return soft(wide(y, 13, .4), .1, .2), 0


@noise_(4, "begins", 9., how="near far")
def thunder(r, w):
    """thunder. near: it cracks, then it rolls. far: it only rolls"""
    close = w["how"] == "near"
    d = 6. if close else 5.
    t = T(d)
    roll = sum(u(r, .3, 1) * np.exp(-((t - c) / u(r, .2, .6)) ** 2) for c in r.uniform(.1 if close else .6, d * .7, 9)) * line(t, (0, .4), (.5, 1), (d, 0))
    y = one(band(noise(r, d), 45, 420 if close else 260)) * roll + .3 * one(band(noise(r, d), 250, 1400 if close else 700)) * roll ** 1.4
    if close:
        y = lay(y, 1.5 * grains(r, .5, 90, (.004, .03), 250, 7000, [(0, 1), (.12, .6), (.5, 0)]), 1.2 * one(tick(r, .4, 200, 6000, .03)))
    return soft(wide(np.tanh(1.4 * one(y)), 17, .4), .002 if close else .4, 1.), 0


@noise_(-8, "begins", 600., True, on="street window roof umbrella leaves")
def rain(r, w):
    """rain that is heard for itself, on something near. For a whole place take the room "rain outside" or "rain inside" """
    d = w.sec or 4.
    lo, hi, many, f, body = dict(street=(1200, 9000, 60, (1800, 5200), .1), window=(1800, 9000, 34, (1400, 3600), .35), roof=(500, 4500, 70, (500, 1500), .5), umbrella=(500, 6000, 55, (300, 900), .7), leaves=(1500, 8000, 60, (900, 2600), .25))[w["on"]]
    drops = [(q, u(r, .05, .5) * (body * ring(.05, u(r, *f), .03) + tick(r, .05, 1200, 9000, .0018))) for q in r.uniform(0, max(.1, d - .1), int(many * d))]
    return soft(wide(lay(.45 * one(band(noise(r, d), lo, hi)), *drops)), .2, .3), 0


# ==================================================================== animals and people far away
def chirps(r, kind="sparrow"):
    """A few notes of a bird."""
    y, q = [], 0.
    sing = lambda f, t, more=.1: np.sin(TAU * np.cumsum(f) / RATE) + more * np.sin(TAU * 2 * np.cumsum(f) / RATE)
    if kind == "crow":
        for _ in range(r.integers(2, 4)):
            t = T(u(r, .24, .32))
            f = line(t, (0, 480), (t[-1] * .3, 560), (t[-1], 430)) * (1 + .05 * wobble(r, t, 140))
            y.append((q, soft(one(through(reed(np.cumsum(f) / RATE, 14, .5) + .6 * r.standard_normal(len(t)), [1150, 1700, 2900], .006, [1, 1, .5])), .02, .06)))
            q += u(r, .42, .55)
    elif kind in ("dove", "owl"):
        for d, f, k, rest in ((.28, 420, .6, .09), (.62, 505, 1, .09), (.34, 440, .7, .09), (.30, 430, .5, 0)) if kind == "dove" else ((.42, 370, 1, .5), (.16, 355, .5, .1), (.16, 360, .5, .1), (.7, 365, .95, 0)):
            t = T(d)
            y.append((q, k * soft(sing(line(t, (0, f * .94), (d * .4, f), (d, f * .91)), t) * (1 + (.2 if kind == "dove" else 0) * np.sin(TAU * 26 * t)), .06, .1)))
            q += d + rest
    elif kind == "gull":
        for k in (1, .9, .8):
            t = T(u(r, .35, .5))
            y.append((q, k * soft(reed(np.cumsum(line(t, (0, 900), (t[-1] * .25, 1500), (t[-1], 950))) / RATE, 8, .9), .03, .12)))
            q += t[-1] + u(r, .08, .16)
    else:
        song = kind == "blackbird"
        for _ in range(r.integers(4, 8) if song else r.integers(2, 5)):
            t = T(u(r, .09, .26) if song else u(r, .05, .11))
            a, b, c = r.uniform(1700, 3300, 3) if song else r.uniform(3200, 5600, 3)
            y.append((q, u(r, .5, 1) * soft(sing(line(t, (0, a), (t[-1] * .4, b), (t[-1], c)) * (1 + (.03 if song else .05) * np.sin(TAU * u(r, 18, 40) * t)), t, .08), .012, .03)))
            q += t[-1] + (u(r, .03, .12) if song else u(r, .05, .18))
    return lay(*y)


@noise_(-14, "begins", 4., kind="sparrow blackbird crow dove owl gull")
def bird(r, w):
    """a bird: sparrow, blackbird (sings), crow, dove, owl, gull"""
    return echo(chirps(r, w["kind"]), .7, .22, 6000), 0


@noise_(-13, "contact", 3.5, how="bark once growl")
def dog(r, w):
    """a dog, some gardens away: barks three times, once, or growls"""
    if w["how"] == "growl":
        t = T(1.2)
        y = through(reed(np.cumsum(78 * (1 + .06 * wobble(r, t, 50))) / RATE, 30, .5) + .5 * r.standard_normal(len(t)), [420, 900, 1800], .01, [1, .7, .3])
        return soft(y * np.hanning(len(t)) ** .5, .05, .15), 0
    y, q = [], 0
    for k in ((1,) if w["how"] == "once" else (1, .85, .95)):
        d = u(r, .16, .24)                                     # it is there at once, jumps up and falls, hoarse
        t = T(d)
        f = line(t, (0, 420), (d * .3, 820), (d, 430)) * u(r, .95, 1.05) * (1 + .03 * wobble(r, t, 90))
        v = one(through(reed(np.cumsum(f) / RATE, 18, .5) + .8 * r.standard_normal(len(t)), [750, 1500, 2800], .006, [1, .9, .5]))
        y.append((q, k * soft(v * line(t, (0, 0), (.012, 1), (d * .45, .8), (d, 0)), .004, .04)))
        q += u(r, .33, .75)
    return echo(band(lay(*y), 250, 6000), .7, .18, 4000), 0


def behind(r, y, top=420):
    """The many others behind those one can tell apart: a rustle with the colour of voices, that swells as the near ones do. Without it a crowd is a choir.
    Two recorded crowds have as much over 2,000 Hz as this gives them, and are as little like a tone."""
    e = np.convolve(np.abs(y), np.ones(size(.09)) / size(.09), "same")
    v = spread(r.standard_normal(len(y)), top, 1.5) + .25 * spread(r.standard_normal(len(y)), 2600, 1.4)
    return one(v / (np.std(v) + 1e-9) * (e + .25 * e.max()))


VOWELS = ((730, 1190, 2550), (530, 1840, 2480), (390, 1990, 2550), (570, 940, 2410), (440, 1020, 2240), (300, 870, 2240), (640, 1500, 2500))


def babble(r, sec, people, quick=4.6, loop=False):
    """Many people talk behind a wall or across a square. No words: every voice is a buzz whose mouth opens at random. loop: end and beginning fit together."""
    n = size(sec)
    m = n if loop else fast(n + size(.1))
    t = np.arange(n) / RATE
    into, hiss = np.zeros((len(VOWELS), n)), np.zeros(n)
    long, short = np.hanning(size(.17)) ** .7, np.hanning(size(.07))

    def put(where, at, shape, k):
        i = int(at * RATE) + np.arange(len(shape))
        ok = np.ones(len(i), bool) if loop else (i >= 0) & (i < n)
        where[i[ok] % n] += k * shape[ok]
    for _ in range(people):
        f0, k = r.choice((r.uniform(95, 145), r.uniform(170, 240))), int(sec * quick) + 1
        at = (np.arange(k) + r.uniform(-.25, .25, k)) * sec / k
        up = r.lognormal(0, .5, k) * (np.sin(np.arange(k) / u(r, 2.2, 5) + u(r, 0, 6)) > -.35)           # sentences and pauses
        tune = np.interp(t, at, f0 * np.exp(.16 * r.normal(0, 1, k)), period=sec)
        phase = np.cumsum(tune * (1 + .05 * np.interp(t, np.arange(0, sec, .013), r.standard_normal(len(np.arange(0, sec, .013)))))) / RATE          # no voice holds a tone
        puff = np.exp(-(phase % 1) * 9) - .111 + .16 * r.standard_normal(n)
        kinds = r.integers(0, len(VOWELS), k)
        for v in range(len(VOWELS)):
            e = np.zeros(n)
            for a, q in zip(at[kinds == v], up[kinds == v]):
                put(e, a, long, q)
            into[v] += puff * e
        for a in at[r.random(k) < .45]:                        # an s or a t now and then
            put(hiss, a - .05, short, .10 * r.random())
    out, z = np.zeros(m // 2 + 1, complex), np.exp(-1j * TAU * np.arange(m // 2 + 1) / m)
    for v, fs in enumerate(VOWELS):
        h = 0
        for f, a in zip(fs, (1., 1.1, .6)):
            g = np.exp(-6.91 / (.012 * RATE))
            h = h + a * (1 - g) / (1 - 2 * g * np.cos(TAU * f / RATE) * z + g * g * z * z)
        out += np.fft.rfft(into[v], m) * h
    return one(np.fft.irfft(out, m)[:n]) + .5 * band(hiss * r.standard_normal(n), 3000, 8000)


def laugh(r, f0, sec=1.3):
    """One voice laughs, falling."""
    y, q, k = [], 0, 1.
    while q < sec - .15:
        t = T(u(r, .10, .14))
        d = t[-1]
        f = f0 * u(r, .88, 1.14) * (1.35 - .4 * q / sec) * line(t, (0, 1.2), (d, .84)) * (1 + .05 * wobble(r, t, 70))
        v = one(through(reed(np.cumsum(f) / RATE, 16, .9) + .25 * r.standard_normal(len(t)), VOWELS[int(r.integers(0, 2))], .009, [1, .7, .3]) * np.hanning(len(t)) ** .6)
        y.append((q, k * (v + .35 * one(band(r.standard_normal(len(t)), 700, 4500)) * line(t, (0, 1), (.04, .3), (d, 0)))))
        q, k = q + d + u(r, .055, .09), k * u(r, .82, .98)
    return lay(*y)


@noise_(-9, "begins", 60., True, how="murmur laugh gasp cheer applause boo", many="group hall")
def crowd(r, w):
    """people, some way off, never a word: murmur, laugh, gasp, cheer, applause, boo"""
    how, many = w["how"], 9 if w["many"] == "group" else 22
    if how == "murmur":
        y = band(babble(r, w.sec or 3.5, many), 180, 9000)
        return echo(soft(wide(y + .5 * behind(r, y), 15, .5), .3, .5), .9, .3, 5000), 0
    if how == "applause":
        d = w.sec or 3.
        y, claps = np.zeros((size(d + .4), 2)), [stereo(palms(r)) for _ in range(20)]
        for _ in range(many * 3):
            q, gap, p, k = u(r, 0, .5), u(r, .19, .29), u(r, -.7, .7), u(r, .3, 1)
            while q < d - u(r, 0, .8):
                c, i = claps[r.integers(20)], size(q)
                c = c[:len(y) - i]
                y[i:i + len(c)] += pan(c, p) * k * min(1, .3 + q * 2)
                q += gap * u(r, .93, 1.07)
        return echo(soft(y, .05, .5), 1., .35, 5000), 0
    y = []
    for _ in range(many):
        f0, q = u(r, 115, 170) if r.random() < .5 else u(r, 215, 300), abs(r.normal(0, .3 if how == "laugh" else .15))
        if how == "laugh":
            v = laugh(r, f0, u(r, .8, 1.7))
        elif how == "gasp":                                    # breath that is drawn in, a third of them with a little voice
            t, q = T(u(r, .32, .5)), q / 3
            v = one(through(r.standard_normal(len(t)), np.array(VOWELS[r.integers(0, 2)]) * u(r, .95, 1.15), .008, [1, .8, .5]) * line(t, (0, 0), (.05, .5), (t[-1] * .6, 1), (t[-1], 0)))
            if r.random() < .35:
                v = v + .3 * one(through(reed(np.cumsum(line(t, (0, f0 * 1.3), (t[-1], f0 * 1.8))) / RATE, 14, 1), VOWELS[3], .01) * np.hanning(len(t)))
        else:
            t = T(u(r, 1.2, 2.2))
            d, up = t[-1], how == "cheer"
            f = f0 * (line(t, (0, 1.3), (.3, 1.9), (d, 1.4)) if up else line(t, (0, 1.), (.3, 1.05), (d, .8))) * (1 + .02 * np.sin(TAU * u(r, 4, 7) * t)) * (1 + .04 * wobble(r, t, 40))
            v = through(reed(np.cumsum(f) / RATE, 14, .8) + .35 * r.standard_normal(len(t)), VOWELS[5 if not up else 1 if r.random() < .3 else 0], .009, [1, 1.1, .7] if up else [1, .7, .4]) * line(t, (0, 0), (.15, 1), (d * .6, .8), (d, 0))
        y.append((q, pan(one(v) * u(r, .4, 1), u(r, -.6, .6))))
    y = one(lay(*y))
    y = lay(y, dict(cheer=.55, laugh=.35, boo=.3).get(how, 0) * wide(behind(r, y.mean(1), 700 if how == "cheer" else 380), 15, .5))
    if how == "cheer":
        y = lay(y, (.3, .7 * one(crowd(r, Words(NOISES["crowd"]["groups"], ["applause", w["many"]], 2.6))[0])))
    return echo(soft(band(y, 200, 9000), .01, .3), .9, .35, 5500), 0


@noise_(-14, "begins", 2., how="in out sigh cold")
def breath(r, w):
    """one breath, near: in, out, sigh, cold (it shivers)"""
    how = w["how"]
    d = {"in": .7, "out": .9, "sigh": 1.3, "cold": 1.}[how]
    t = T(d)
    y = through(noise(r, d), [650, 1500, 2700] if how == "in" else [520, 1200, 2400], .006, [1, .8, .6]) * line(t, (0, 0), (d * (.6 if how == "in" else .15), 1), (d * .8, .5), (d, 0))
    return soft(band(y * (1 + .7 * np.sin(TAU * 8.5 * t)) if how == "cold" else y, 300, 6000), .03, .1), 0


@noise_(-9, "contact", 60., True, how="calm quick")
def heart(r, w):
    """a heart, heard from inside: two dull beats, the first on the picture"""
    gap, second = (.86, .27) if w["how"] == "calm" else (.5, .19)
    beat = lay(.8 * thump(.25, 115, 70, .02, .05), 1.1 * tick(r, .15, 200, 900, .022), .5 * ring(.15, [230, 340, 460], .08))
    return soft(lay(*[(q + dq, k * beat) for q in np.arange(0, max((w.sec or 2.4) - .3, .1), gap) for dq, k in ((0, 1), (second, .7))]), .002, .08), 0


# ==================================================================== large and strange
@noise_(5, most=4.8, how="near far")
def explosion(r, w):
    """an explosion: a crack, a deep blow, falling bits"""
    d = 2.8
    t = T(d)
    y = lay(1.2 * thump(1., 120, 38, .08, .3), 1.3 * band(noise(r, d), 80, 2600) * np.exp(-t / .22) * (1 - np.exp(-t / .002)), tick(r, .3, 500, 8000, .02), .4 * one(band(noise(r, d), 60, 500)) * np.exp(-t / .7), (.35, .25 * grains(r, 1.9, 45, (.003, .03), 400, 6000, [(0, 1), (1.9, 0)])))
    y = np.tanh(2.2 * one(y))
    return (echo(soft(band(y, 90, 900), .01, .5), 1.8, .5, 1200), 0) if w["how"] == "far" else (soft(wide(y, 11, .3), .0005, .6), 0)


@noise_(-8, "begins", 60., True, how="police ambulance")
def siren(r, w):
    """a siren, some streets away"""
    d = w.sec or 4.
    t = T(d) * u(r, .97, 1.03)
    f = 700 + 330 * np.sin(TAU * .24 * t - 1.2) if w["how"] == "police" else np.where((t % 1.3) < .65, 435., 580.)
    return echo(soft(band(reed(np.cumsum(f) / RATE, 8, 1.1), 350, 2600), .4, .6), 1.6, .5, 2000), 0


@noise_(-6, "begins", 3., how="beam power-up power-down shimmer teleport")
def magic(r, w):
    """things that do not exist: beam, power-up, power-down, shimmer (small bells that rise), teleport"""
    how = w["how"]
    if how == "shimmer":
        return echo(lay(*[(i * .055 + u(r, 0, .02), u(r, .3, .8) * ring(1., f * np.array([1, 2.76]), [.9, .4], [1, .25], r, .002)) for i, f in enumerate(587.33 * 2 ** (np.array([0, 4, 7, 11, 12, 16, 19, 23, 24, 28]) / 12))]), 1.4, .35, 6000), 0
    d = {"beam": .7, "power-up": 1.4, "power-down": 1.6, "teleport": 1.2}[how]
    t = T(d)
    f = line(t, *{"beam": [(0, 1500), (.08, 700), (d, 260)], "power-up": [(0, 70), (d, 520)], "power-down": [(0, 480), (d, 45)], "teleport": [(0, 220), (d * .6, 1400), (d, 2600)]}[how])
    y = one(reed(np.cumsum(f) / RATE, 12, 1.1) + reed(np.cumsum(f * 1.007) / RATE, 12, 1.1)) + .35 * one(spread(noise(r, d), [(0, f[0] * 2.5), (d, f[-1] * 2.5)], .6))
    return echo(soft(y * line(t, (0, 0), (.05, 1), (d * .7, .8), (d, 0)), .01, .2), .8, .25, 5000), 0


@noise_(-6, most=2., how="pop spring slide drum")
def comic(r, w):
    """for a joke: pop, spring, slide (a whistle that falls, begins on the picture), drum (two beats and a cymbal)"""
    how = w["how"]
    if how == "pop":
        t = T(.09)
        return soft(np.sin(TAU * u(r, .92, 1.09) * np.cumsum(line(t, (0, 420), (.03, 1150), (.09, 1300))) / RATE) * np.exp(-t / .018), .001, .02), 0
    d = 1.
    t = T(d)
    if how == "spring":
        f = 210 * (1 + .5 * np.exp(-t / .12)) * (1 + .16 * np.exp(-t / .4) * np.sin(TAU * 13 * t))
        return soft(reed(np.cumsum(f) / RATE, 14, .8) * np.exp(-t / .26), .001, .15), 0
    if how == "slide":
        f = np.cumsum(line(t, (0, 1650), (d, 420)) * (1 + .012 * np.sin(TAU * 6.5 * t))) / RATE
        return soft(np.sin(TAU * f) + .2 * np.sin(TAU * 2 * f) + .06 * one(band(noise(r, d), 800, 4000)), .03, .1), 0
    tom = lambda f: lay(thump(.3, f * 1.5, f, .02, .07), .6 * tick(r, .15, 250, 4500, .02), .5 * ring(.2, [f * 1.6, f * 2.3], .12))
    cymbal = one(band(noise(r, 1.2), 4200, 12000)) * np.exp(-T(1.2) / .28) + .15 * ring(1.2, near(r, [3150, 4470, 5930, 7810], .05), .8)
    return soft(lay(tom(190), (.16, tom(150)), (.40, lay(.75 * cymbal, .7 * tom(85)))), .0004, .3), 0
