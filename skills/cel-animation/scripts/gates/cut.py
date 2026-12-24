"""Cards for the question "cut": the last picture before a cut and the first after it. What has changed that a cut cannot explain?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pictures as Q


def cards(m, pieces, d):
    return Q.cuts(m, pieces, "cut", d)


def planted(d):
    s = Q.Stage()
    P = s.get([("101", 0), ("101", 100), ("101", 150), ("102", 5), ("102", 60), ("102", 140), ("103", 0), ("103", 40), ("103", 100), ("103", 143), ("104", 0), ("104", 40), ("104", 178), ("watch", 60), ("watch", 0)])
    hand = lambda shot, f, who, side: s.m.people(shot, f)[who]["joints"][side]["tips"]
    ann, ben, both = lambda p: Q.near(p, .32, .24, .6), lambda p: Q.near(p, .68, .24, .6), lambda p: Q.near(p, .5, .28, .78)
    sits, stands, turned, news = P["101", 100], P["104", 178], P["101", 150], P["103", 143]
    held = Q.bag(stands, hand("104", 178, "ben", "left"))
    held2 = Q.bag(stands, hand("104", 178, "ann", "left"), .8, (110, 80, 60))
    small = Q.bag(stands, hand("104", 178, "ben", "left"), .45, (40, 40, 45))
    out = []

    def add(name, a, b, **t):
        out.append((dict(key=name, shot=name, seconds=2, file=Q.pair(d / f"{name}.jpg", a, b)), t))
    add("k01", sits, both(stands), posture=[2])
    add("k02", ann(stands), sits, posture=[2])
    add("k03", P["103", 100], stands, posture=[2])
    add("k04", sits, ann(Q.dyed(turned, 110)), things=[2])
    add("k05", both(Q.dyed(stands, 60)), stands, things=[2])
    add("k06", P["103", 40], Q.dyed(sits, 150), things=[2])
    add("k07", held, both(stands), things=[3])
    add("k08", both(stands), held2, things=[3])
    add("k09", small, both(stands), things=[3])
    add("k10", stands, both(stands)[:, ::-1], sides=[2])
    add("k11", both(sits)[:, ::-1], turned, sides=[2])
    add("k12", both(stands), P["104", 178][:, ::-1], sides=[2])
    add("k13", sits, P["102", 5])                              # from here on everything is right
    add("k14", P["102", 140], P["103", 0])
    add("k15", news, P["104", 0])
    add("k16", sits, both(turned))
    add("k17", ann(stands), stands)
    add("k18", held, both(held))
    add("k19", P["watch", 60], P["102", 60])
    add("k20", P["103", 100], sits)
    add("k21", both(stands), ben(stands))
    add("k22", Q.dyed(sits, 110), ann(Q.dyed(sits, 110)))
    add("k23", P["104", 40], ann(P["104", 40]))
    add("k24", ben(sits), sits)
    s.close()
    return out
