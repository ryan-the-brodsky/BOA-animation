"""Books that several programs keep at the same time: whoever has read one, worked for a while and writes it back, writes only what he has changed. Needs nothing but Python, because the hooks use it too."""
import json
import os
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def alone(file, wait=True):
    """One program after the other. wait=False: whoever comes second gets BlockingIOError. The system lets go of it when a program ends, however it ends."""
    with open(file, "w") as h:
        try:
            import fcntl
            fcntl.flock(h, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except ImportError:
            pass
        yield


GONE = object()


def over(was, now, here, name=""):
    """was: what this program has read, now: what it has made of it, here: what lies there at this moment. -> here, with only that changed which this program has changed. Two that have answered the same card: both answers stay (the lists "seen" and
    "pages"). A row about a drawing that somebody else has renewed meanwhile (another "print" or "hash" than the one we have read) stays theirs."""
    if isinstance(was, list) and isinstance(now, list) and isinstance(here, list) and name in ("seen", "pages"):
        return [q for q in here if q in now or q not in was] + [q for q in now if q not in was and q not in here]
    if not all(isinstance(q, dict) for q in (was, now, here)):
        return now
    for k in ("print", "hash"):
        if k in now and k in here and now[k] != here[k]:
            return here if was.get(k) == now[k] else now
    out = dict(here)
    for k in [*was, *(k for k in now if k not in was)]:
        a, b = was.get(k, GONE), now.get(k, GONE)
        if a is not GONE and b is not GONE and a == b:         # not ours: what lies there counts
            continue
        if b is GONE:
            out.pop(k, None)
        elif k in out:
            out[k] = over([] if a is GONE and isinstance(b, list) else {} if a is GONE else a, b, out[k], k)
        else:
            out[k] = b
    return out


def write_mine(f, was, now, **how):
    """Writes a book that several programs keep, for example out/line/ask/book.json. was: a copy of what this program had read, before it changed anything. Whoever reads a whole book, works for two minutes and writes it back wipes out the answers that
    others have given meanwhile. So only the difference goes in, one writer after the other. -> what lies there now"""
    f = Path(f)
    f.parent.mkdir(parents=True, exist_ok=True)
    was, now = (json.loads(json.dumps(q)) for q in (was or {}, now))      # as a file gives them back: names that are words, lists and no tuples
    with alone(f.with_suffix(".lock")):
        try:
            here = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            here = None
        all_ = now if here is None else over(was, now, here)
        new = f.with_name(f"{f.name}.{os.getpid()}.new")
        new.write_text(json.dumps(all_, ensure_ascii=False, **how), encoding="utf-8")
        new.replace(f)
    return all_
