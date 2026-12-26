"""What somebody wears on the head: glasses, a hat, a flower behind the ear, headphones, a necklace. In the storyboard a place on the head is written like a hand:

    {"thing": "glasses", "held": [[0, "rose hair"], [96, "rose right"], [112, "rose eyes"]]}      pushed up into the hair, taken in the hand, put on
    {"thing": "hat", "worn": "ben head"}

The thing is drawn like every other one, upright, as one sees it from the front, and as high as its file says (HEADS). The head does the rest: every drawing of a take knows thirty-three points of its head by name, and from
them this file works out where the thing sits, how it is tilted, and from which side one sees it. A hat or a scarf is round: it keeps its width. What lies flat on the head gets narrower as the head turns away. Glasses
have a depth: SOLID = height in points in their file, and draw(c, state) takes every point from c.see(right, down, deep), deep towards the back of the head. (0, 0, 0) is where they are fastened. So they are right from every
side: assets/kit/worn-glasses.py, copy it into things/. PLACES can be added to: a point of the head, and two directions along which the thing lies."""
import numpy as np
import skia as sk

# the named points of a head that looks straight ahead, in heads (crown to chin), from its middle. x: to the left side of the person, y: to the back, z: up. The mean of a woman, a man, an old woman and a boy of nine; none of
# them is more than .05 away from it
HEAD = {'crown': (0, .178, .5), 'hairline': (0, -.178, .353), 'brow': (0, -.262, .084), 'nose bridge': (0, -.252, -.002), 'nose tip': (0, -.339, -.154), 'nose base': (0, -.278, -.234), 'upper lip': (0, -.287, -.281),
        'mouth': (0, -.252, -.314), 'lower lip': (0, -.256, -.356), 'chin front': (0, -.237, -.416), 'chin': (0, -.178, -.5), 'nape': (0, .503, -.485), 'back of head': (0, .632, .001),
        **{f'{side} {n}': (k * x, y, z) for side, k in (('left', 1), ('right', -1)) for n, (x, y, z) in {
            'eye outer': (.193, -.184, -.01), 'eye inner': (.086, -.2, -.004), 'nose wing': (.064, -.244, -.198), 'mouth corner': (.091, -.216, -.326), 'ear': (.4, .28, -.038), 'ear top': (.337, .225, .148),
            'ear lobe': (.339, .182, -.233), 'cheek': (.178, -.189, -.204), 'jaw': (.224, .14, -.393), 'temple': (.276, -.051, .132)}.items()}}
PLACES = {                                                     # where the thing is fastened; to the right in its drawing; down in its drawing; is it round, and so the same from every side?
    "eyes": ((0, -.28, .0), (1, 0, 0), (0, 0, -1), False),
    "hair": ((0, -.04, .55), (1, 0, 0), (0, -.80, -.60), False),      # pushed up: it lies on the slope over the forehead
    "head": ((0, .19, .20), (1, 0, 0), (0, 0, -1), True),      # a hat: the middle of its lower edge, in the middle of the skull
    "left-ear": ((.40, .16, .08), (.45, -.89, 0), (0, 0, -1), False),
    "right-ear": ((-.40, .16, .08), (.45, .89, 0), (0, 0, -1), False),
    "neck": ((0, .12, -.62), (1, 0, 0), (0, 0, -1), True),
}


def seen_as(points):
    """How this drawing sees a head: 3 x 2 numbers and a shift, so that point @ A + t is where it lies in the drawing. From all points it has, so that one that is a little off does no harm."""
    N = [n for n in HEAD if n in points]
    P, Q = np.array([(*HEAD[n], 1.) for n in N]), np.array([points[n] for n in N], float)
    M = np.linalg.lstsq(P, Q, rcond=None)[0]
    return M[:3], M[3]


def acting(turn, nod):
    """The head turned a little further than its drawing, by the face that acts in it (degrees)."""
    a, b = np.radians(turn), np.radians(nod)
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])


def axes(points, where):
    """Where do right, down and deep into the head go in this picture? For a solid thing: three directions, as long as one sees them, and how much each goes away from us."""
    (_, across, down, _), (A, _) = PLACES[where], seen_as(points)
    big, into = float(np.linalg.svd(A, compute_uv=False)[0]), np.cross(A[:, 0], A[:, 1])
    into /= max(np.linalg.norm(into), 1e-9)
    return [[round(float(v), 2) for v in (*(np.array(q, float) @ A / big), np.array(q, float) @ into)] for q in (across, down, np.cross(across, down))]


def lay(points, where, drawing, turn=0., nod=0., solid=False):
    """-> (the matrix that lays a drawing on this place of the head, does one see it?). turn, nod: degrees by which the face acts beyond its drawing. solid: the drawing has turned itself (c.see), it is only put in its place."""
    (o, across, down, round_), (A, t), R = PLACES[where], seen_as(points), acting(turn, nod)
    o, across, down = (R @ np.array(v, float) for v in (o, across, down))
    box, g, big = drawing.box, drawing.places.get("grip"), float(np.linalg.svd(A, compute_uv=False)[0])
    k = drawing.heads / max(drawing.places.get("high") or box.height(), 1e-6)
    if solid:
        (u, v), X, Y = (0., 0.), np.array([k * big, 0.]), np.array([0., k * big])
    else:
        u, v = (box.centerX(), box.bottom()) if where == "head" else g if g is not None else (box.centerX(), box.centerY())
        if round_:                                             # as wide as it is, upright on this head
            up = R @ np.array([0, 0, 1.]) @ A
            up /= max(np.linalg.norm(up), 1e-9)
            X, Y = k * big * np.array([-up[1], up[0]]), -k * big * up
        else:
            X, Y = k * (across @ A), k * (down @ A)
    s, into = o @ A + t - u * X - v * Y, np.cross(A[:, 0], A[:, 1])
    into /= max(np.linalg.norm(into), 1e-9)
    return sk.Matrix.MakeAll(float(X[0]), float(Y[0]), float(s[0]), float(X[1]), float(Y[1]), float(s[1]), 0, 0, 1), bool(round_ or (into[1] > -.3 if solid else np.cross(across, down) @ into > .08))
