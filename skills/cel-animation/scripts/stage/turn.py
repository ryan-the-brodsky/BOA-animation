"""A few at a time: a queue for programs that need much memory. The stage and the hand tool share it. How many: the number in the file .turns beside this one, else 3.

    import turn; turn.take()            before numpy and the body are loaded; it is given back when the program ends, however it ends
    with turn.held(): ...               only for a piece of the work
A program started by the one that has the turn may go on at once. Needs nothing but Python."""
import contextlib, os, sys, tempfile, time
from pathlib import Path
FILE = None
MINE = 'STAGE_TURN'                                                   # tells programs started from here that the turn is already taken
EXPRESS = 'STAGE_FIRST'                                               # STAGE_FIRST=1 before a command: it goes to the head of the queue. Only for the one piece everybody waits for


def take(what='the stage'):
    """Waits until nobody else is at work. True if the turn was taken now, False if this program had it already."""
    global FILE
    if FILE or os.environ.get(MINE): return False
    try: import fcntl
    except ImportError: return False                                  # Windows: no queue
    for place in (Path(__file__).resolve().with_name('.turn'), Path(tempfile.gettempdir()) / 'stage.turn'):
        try: seats = [open(place if not i else place.with_name('%s%d' % (place.name, i)), 'a') for i in range(many())]; break
        except OSError: seats = None
    if not seats: return False
    said = None; when = 0; mine = place.with_name('%s-%017.6f-%d' % (place.name, time.time() - 1e6 * bool(os.environ.get(EXPRESS)), os.getpid()))
    try: mine.touch()                                                 # a ticket: who came first goes first
    except OSError: pass
    try:
        while True:
            f = None; n = before(place, mine)
            if not n:
                for s in seats:
                    try: fcntl.flock(s, fcntl.LOCK_EX | fcntl.LOCK_NB); f = s; break
                    except OSError: pass
            if f: break
            if n != said and time.time() - when > 60:                 # at once, then whenever the number has changed, but not more than once a minute
                print((f'{n} before me' if n else 'next in line') + (', waiting for ' + what if said is None else ''), flush=True); said = n; when = time.time()
            time.sleep(.2)
    finally: mine.unlink(missing_ok=True)
    for s in seats:
        if s is not f: s.close()
    FILE = f; os.environ[MINE] = str(os.getpid()); return True


def many():
    try: return max(1, int(Path(__file__).resolve().with_name('.turns').read_text()))
    except (OSError, ValueError): return 3


def alive(ticket):
    try: os.kill(int(ticket.name.rsplit('-', 1)[1]), 0); return True
    except PermissionError: return True
    except (ProcessLookupError, ValueError): return False


def before(place, mine):
    """How many wait with an older ticket. A ticket whose program is gone is thrown away."""
    n = 0
    for t in sorted(place.parent.glob(place.name + '-*')):
        if t.name >= mine.name: break
        if alive(t): n += 1
        else: t.unlink(missing_ok=True)
    return n


def give_back():
    global FILE
    if FILE: FILE.close(); FILE = None; os.environ.pop(MINE, None)


def next_please():
    """Between two pieces of work: whoever waits may go first."""
    if FILE and any(alive(t) for t in Path(FILE.name).parent.glob('*.turn-*')): give_back(); time.sleep(.6); take()


@contextlib.contextmanager
def held(what='the stage'):
    new = take(what)
    try: yield
    finally:
        if new: give_back()
