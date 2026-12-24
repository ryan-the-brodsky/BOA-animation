"""The temperature of a scene: how long may somebody stand still in it? One table for all programs: board.py, night.py, filmstats.py, movement.py. In the storyboard: "heat": "quiet" | "talk" | "tense" | "wild"; talk if nothing is said.

plan, film   share of the time in which nothing moves, at most: by the storyboard, and measured in the pictures
drawings     new drawings a second in the whole picture, at least
gap          seconds without anything new in a shot
stop         longest stop in one shot, in seconds
rest         pictures without a new drawing in the 16 after the largest step of a movement
hand         seconds one hand may lie at one place of the own body (glasses, chin, hip); None = as long as it likes

Measured: professional films as a whole have 16 to 20 new drawings a second and nothing moves for 4 to 14 % of the time; whole scenes of talk 9 to 55 %. "talk" are the limits this skill had for everything.
The other three rows are ours, set around it: a starting value, not a measurement."""
HEAT = {
    "quiet": dict(plan=.45, film=.25, drawings=10, gap=6, stop=3., rest=6, hand=None),
    "talk": dict(plan=.30, film=.15, drawings=14, gap=4, stop=2., rest=4, hand=2.),
    "tense": dict(plan=.20, film=.12, drawings=16, gap=3, stop=1.5, rest=3, hand=2.),
    "wild": dict(plan=.10, film=.08, drawings=18, gap=2, stop=1., rest=2, hand=2.),
}


def of(word):
    """The row of a word. ValueError says which words there are."""
    if (word or "talk") not in HEAT:
        raise ValueError(f'"heat" is one of {", ".join(HEAT)}, not {word!r}')
    return HEAT[word or "talk"]
