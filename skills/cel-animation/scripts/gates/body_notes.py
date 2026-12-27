"""One drawing by itself, measured on the body it is made from: a hand inside the body or the clothes, a forearm that goes through the body, a part that is not joined to it, a forearm that points at us, an elbow where nobody carries it, a hand that hooks back over its forearm, a scooping hand, a joint nobody has, a person who floats. Limits: scripts/chart-limits.csv (sunk, covered, pierced, short, hang, joint) and scripts/scoop.py."""
import bodies_of


def look(m, P):
    return bodies_of.notes(m, P, {"sunk", "covered", "apart", "lone", "bitten", "pierced", "short", "scoop", "joint", "hang", "elbow", "hook", "flesh"}, "The body in")
