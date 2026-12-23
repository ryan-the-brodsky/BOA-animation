"""Every sound of the film, in one table: (shot, frame or name of a cue, noise, strength 0 … 1, options). The noises are in sound.py."""
from lantern import COMING

CUES = [
    ("lantern", 0, "wind", .30, dict(sec=5.6)),
    *(("lantern", f, "snow", .50 if i % 2 else .42, dict(pan=.25 * (x - 1000) / 1000, seed=i)) for i, (f, x) in enumerate(COMING.steps) if 0 <= f < COMING.end),      # every foot that comes down
    ("lantern", "turns", "cloth", .26, dict(sec=.6)),
    ("lantern", "looks", "chime", .30),
    ("street", 0, "wind", .50, dict(sec=2.7)),
    ("sprout", 0, "wind", .10, dict(sec=5.8)),                # the same wind, now outside
    ("sprout", 0, "hum", .16, dict(sec=5.8)),
    ("sprout", "cup", "cup", .55, dict(pan=.3)),
    ("sprout", "reach", "cloth", .22, dict(sec=.7)),
    ("sprout", "touch", "leaf", .42, dict(pan=-.4)),
    ("smile", 4, "cloth", .16, dict(sec=.6)),
    ("smile", "smile", "chime", .40),
]
