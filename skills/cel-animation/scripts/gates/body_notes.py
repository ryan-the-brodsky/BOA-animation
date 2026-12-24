"""One drawing by itself, measured on the body it is made from: a hand inside the body, a forearm that points at us, a scooping hand, a joint nobody has, a person who floats. Limits: scripts/chart-limits.csv (sunk, short, hang, joint) and scripts/scoop.py."""
import bodies_of


def look(m, P):
    return bodies_of.notes(m, P, {"sunk", "short", "scoop", "joint", "hang"}, "The body in")
