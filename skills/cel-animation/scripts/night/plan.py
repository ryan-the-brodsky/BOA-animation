"""From the floor plan into a painting and back. A painting of places.py knows its camera ("made"), so a point in metres has one place in it, and only one: a cup that lies on the table lies on the same spot from every side."""
import numpy as np

HEAD = .23                                                     # metres: the head whose height in points is "head" of a painting


def camera(told):
    """(where it stands, the way it looks, points of a thing one metre high at one metre), or None: not made from a plan, or not level"""
    c = (told.get("made") or {}).get("camera")
    if not c or told.get("eye") is None or abs(c["at"][2] - c["to"][2]) > .01:
        return None
    way = np.subtract(c["to"][:2], c["at"][:2])
    return (c, way / np.hypot(*way), c["distance"] * c["points_for_a_metre"]) if np.hypot(*way) else None


def before(told, x, y, up=0.):
    """A point of a painting that lies on the ground (or `up` metres above it) -> metres to the right of the camera, metres before it. None if this painting was not made from a plan, or the point lies on the horizon."""
    if (k := camera(told)) is None or (below := y - told["eye"]) * np.sign(k[0]["at"][2] - up) < 8:
        return None
    c, _, f = k
    deep = (c["at"][2] - up) * f / below
    return (x - told["size"][0] * c.get("middle", .5)) * deep / f, deep


def metres(told, x, y, up=0.):
    """The same point -> [x, y] on the floor plan"""
    if (q := before(told, x, y, up)) is None:
        return None
    c, way, _ = camera(told)
    return [round(float(v), 2) for v in np.add(c["at"][:2], way * q[1] + np.array([way[1], -way[0]]) * q[0])]


def deep(told, at):
    """How many metres before the camera a point of the plan lies"""
    k = camera(told)
    return None if k is None or at is None else float(np.subtract(at, k[0]["at"][:2]) @ k[1])


def seen_at(told, at, up=0.):
    """The way back: where does a point of the floor plan (or one `up` metres above it) lie in this painting? [x, y], or None if it lies behind the camera."""
    if (d := deep(told, at)) is None or d <= .4:
        return None
    c, way, f = camera(told)
    return [told["size"][0] * c.get("middle", .5) + float(np.subtract(at, c["at"][:2]) @ [way[1], -way[0]]) * f / d, told["eye"] + (c["at"][2] - up) * f / d]


def away(told, at):
    """How many times smaller a thing is there than at the distance for which the painting gives the height of a head"""
    return deep(told, at) * told["head"] / (HEAD * camera(told)[2])


def reaches(told, corners, side):
    """From where to where does a table with these corners reach, in metres before the camera, on the line `side` metres to the right of it? None if it is not there."""
    c, way, _ = camera(told)
    P = np.array([[np.subtract(q, c["at"][:2]) @ [way[1], -way[0]], np.subtract(q, c["at"][:2]) @ way] for q in corners], float)
    cuts = [a[1] + (b[1] - a[1]) * (side - a[0]) / (b[0] - a[0]) for a, b in zip(P, np.roll(P, -1, 0)) if (a[0] - side) * (b[0] - side) <= 0 and abs(a[0] - b[0]) > 1e-9]
    return (min(cuts), max(cuts)) if cuts else None


def inside(corners, at, spare=.01):
    """Does a spot lie on a table with these corners? spare: metres it may stick out"""
    P = np.array(corners, float)
    turn = np.sign(sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(P, np.roll(P, -1, 0))))
    cross = lambda v, w: float(v[0] * w[1] - v[1] * w[0])
    return all(turn * cross(b - a, np.subtract(at, a)) >= -spare * np.linalg.norm(b - a) for a, b in zip(P, np.roll(P, -1, 0)))
