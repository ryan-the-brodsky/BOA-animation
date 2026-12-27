"""A few at a time: a queue for programs that need much memory. All copies of this skill on a computer stand in one line. How many work at once: the number in the file .turns beside this one, else one for every 3 GB of memory (usual).

    import turn; turn.take()            before numpy and the body are loaded; it is given back when the program ends, however it ends
    with turn.held(): ...               only for a piece of the work
    turn.next_please()                  between two pieces of a long job: whoever waits may go first. Costs nothing in the first three minutes
    turn.crew(4)                        how many programs a program may start side by side: never count the processors yourself
    with turn.looking(): ...            somebody is asked something: a place for judges and checkers, a line of its own for the whole computer
    turn.now()                          how many places there are, how many are taken, how many programs wait: line.py says by it how many helpers may start
A program started by the one that has the turn may go on at once. Needs nothing but Python.
A quick look (QUICK) has a line of its own: of four places and more the last one is never taken by a long job, and two are for looks as soon as several wait. Six people who drew once sat still, each waiting for a picture of twenty seconds behind films of five minutes.
Nobody goes ahead without a place because he has waited long. Another queue on this computer had that rule, after nine minutes: when nineteen waited, the first ones went ahead, everybody became slower, more of them had their nine minutes, and the load was 205 on 8 processors. A rule against a line that stands still must not make it worse the longer it is."""
import contextlib, os, random, sys, tempfile, time
from pathlib import Path
FILE = None
SINCE = time.time()                                                   # from here on this program has been at work
AT = 0.                                                               # the time on its ticket: who has an earlier one goes first
LONG = 180                                                            # so many seconds nobody asks a program to let others go first
HALF = 2                                                              # so many half-finished jobs may wait at a time: they keep their memory, 160 to 430 MB each
MINE = 'STAGE_TURN'                                                   # tells programs started from here that the turn is already taken
EXPRESS = 'STAGE_FIRST'                                               # STAGE_FIRST=1 before a command: it counts as one that has waited 20 minutes already. Whoever has waited longer still goes before it: once nothing but express tickets moved, and 22 others stood for 40 minutes
LATER = 'STAGE_LAST'                                                  # STAGE_LAST=1 before a command that nobody waits for, a self-test for example: it lets everybody go first who comes in the next three hours
LINE = 'STAGE_LINE'                                                   # STAGE_LINE=FOLDER: a line of its own, for tests
ONE = 'STAGE_ONE_THREAD'                                              # this program was started on a full computer: one thread (right_python.py tells OpenCV)
QUICK = 'look', 'still', 'large', 'frame', 'sheet'                     # the word after the program: cut.py look, still; chart.py large; night.py frame, sheet. A few pictures, and somebody sits there until they come
EYES = 5                                                              # so many judges and checkers look at once on this computer, for all rounds of all films together (JUDGE_PLACES). Each is a program of 300 MB: four rounds of six at once were a load of 121
GB, FULL = 3, 1.25                                                    # memory for one place; so much load for each processor, and the computer is full


def place():
    """The files of the queue. Not beside this file, if there is another way: an installed skill and a working copy of it were two queues once, and twice as many drew as the memory could hold."""
    me = os.getuid(); own = os.environ.get(LINE)
    for d in [Path(own)] if own else [Path('/tmp') / f'cel-{me}', Path(tempfile.gettempdir()) / f'cel-{me}', Path(__file__).resolve().parent]:
        try:
            d.mkdir(mode=0o700, exist_ok=True)
            if d.stat().st_uid == me: (d / '.turn').touch(); return d / '.turn'
        except OSError: pass


def quick(words):
    """Is this command a quick look? words: sys.argv, also that of wait_turn.py with the real command behind it. Whoever wants ten pictures and more is no quick look"""
    at = max((i for i, w in enumerate(words[:8]) if w.endswith('.py')), default=None); return at is not None and len(words) - at < 12 and words[at + 1:at + 2] != [] and words[at + 1] in QUICK


def kept(k, looks):
    """How many of k places are for quick looks alone. looks: how many of them wait. Few places: one, while somebody waits for it. A single place has one line for everybody, or a row of looks would stop all work"""
    return 0 if k < 2 else (2 if looks > 1 else 1) if k > 3 else int(looks > 0)


def take(what='the stage', again=False):
    """Waits until nobody else is at work. True if the turn was taken now, False if this program had it already. again: a long job gives its place back and takes a new ticket, behind as many others as there are places."""
    global FILE, SINCE, AT
    if not again and (FILE or os.environ.get(MINE)): few_threads(); return False
    try: import fcntl
    except ImportError: return False                                  # Windows: no queue
    p = place()
    if not p: return False
    seats = []; late = bool(os.environ.get(LATER)); at = AT if again and late else time.time() - 1200 * bool(os.environ.get(EXPRESS)) + 10800 * late      # its three hours count from the first ticket
    kind = 'look' if quick(sys.argv) else 'turn'
    if again and not late and len(T := waiting(p, rivals(p, kind))) >= (k := many(p)): at = min(at, when(T[k - 1]) + 1e-6)
    AT = at; said = None; last = 0; mine = p.with_name('.%s-%017.6f-%d' % (kind, at, os.getpid()))
    try: mine.write_text('half finished' * again)                     # a ticket: who came first goes first
    except OSError: pass
    if again: give_back()                                             # not before the ticket is written: the first of the others takes the place at once, and is then no longer among those who wait
    try:
        while True:
            f = None; n = sum(ticket(t) < ticket(mine) for t in waiting(p, rivals(p, kind)))
            if not n:
                k = many(p); q = k - kept(k, len(waiting(p, 'look')))
                own = range(q) if kind == 'turn' else range(q if waiting(p, 'turn') else 0, k)      # read at every look: the number may be changed while programs wait, and the first in line keeps all others from a place that it does not know
                seats += [open(p if not i else p.with_name(f'.turn{i}'), 'a') for i in range(len(seats), k)]
                for s in [seats[i] for i in own]:
                    try: fcntl.flock(s, fcntl.LOCK_EX | fcntl.LOCK_NB); f = s; break
                    except OSError: pass
            if f: break
            if n != said and time.time() - last > 60:                 # at once, then whenever the number has changed, but not more than once a minute
                print((f'{n} before me' if n else 'next in line') + (', waiting for ' + what if said is None else ''), flush=True); said = n; last = time.time()
            time.sleep(min(2., .2 + .05 * n))                         # every look asks for each ticket whether its program is alive: fifty who wait look less often than the next in line
    finally: mine.unlink(missing_ok=True)
    for s in seats:
        if s is not f: s.close()
    FILE = f; SINCE = time.time(); os.environ[MINE] = str(os.getpid()); few_threads(); return True


def many(p):
    for f in (Path(__file__).resolve().with_name('.turns'), p.with_name('.turns')):
        try: return max(1, int(f.read_text()))
        except (OSError, ValueError): pass
    return usual()


def usual():
    """Places, if nobody has written down a number: one for every 3 GB of memory (16 GB: 5), at least 3, and not more than there are processors. With more the memory runs out, and everybody waits for the disk."""
    try: gb = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2 ** 30
    except (AttributeError, OSError, ValueError): gb = 8
    return max(3, min(int(gb // GB), os.cpu_count() or 4))


def now():
    """-> (places, how many of them are taken, how many programs wait for one)"""
    try: import fcntl
    except ImportError: return usual(), 0, 0                          # Windows: no queue
    p = place()
    if not p: return usual(), 0, 0
    n = many(p); taken = 0
    for i in range(n):
        with open(p if not i else p.with_name(f'.turn{i}'), 'a') as f:
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)        # free: closing the file gives it back at once
            except OSError: taken += 1
    return n, taken, len(waiting(p))


def full():
    """Is there more to do on this computer than its processors can bear? STAGE_LOAD: a load for tests."""
    try: return float(os.environ.get('STAGE_LOAD') or os.getloadavg()[0]) > FULL * (os.cpu_count() or 8)
    except (AttributeError, OSError, ValueError): return False


def crew(most):
    """So many programs a program may start side by side. Whoever counted the processors by himself did not see the others: a list of attempts started seven at once beside a film, and the load was 138 on 8 processors. One on a full computer, and one below
    somebody who has a place, for all of them work on that place; else at most half of the processors. Whoever draws or measures for longer takes a place of its own besides: wait_turn.here()"""
    return 1 if FILE or os.environ.get(MINE) or full() else max(1, min(most, (os.cpu_count() or 4) // 2))


@contextlib.contextmanager
def looking():
    """Held as long as somebody is asked something (critics.call, swarm.run). Waiting for it does not count as time for the answer"""
    own = os.environ.get(LINE); d = Path(own) / 'ask' if own else Path('/tmp/cel-ask'); k = max(1, int(os.environ.get('JUDGE_PLACES') or EYES)); f = None
    try:
        import fcntl
        d.mkdir(parents=True, exist_ok=True)
        while f is None:
            for i in random.sample(range(k), k):
                s = open(d / str(i), 'a')
                try: fcntl.flock(s, fcntl.LOCK_EX | fcntl.LOCK_NB); f = s; break
                except BlockingIOError: s.close()
            if f is None: time.sleep(random.uniform(.3, .9))
    except (ImportError, OSError): pass                               # Windows, or the folder belongs to somebody else: no line
    try: yield
    finally:
        if f: f.close()


def threads():
    """What a program that starts now gets into its environment: on a full computer one thread. Eight programs with eight threads each were a load of 135 on eight processors, and everybody waited."""
    return {ONE: '1', **{k: os.environ.get(k, '1') for k in ('VECLIB_MAXIMUM_THREADS', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS')}} if os.environ.get(ONE) or full() else {}


def few_threads():
    """The same from inside: before numpy is loaded, or it does not listen. OpenCV reads no such word, and on a Mac it knows only one thread or all."""
    os.environ.update(threads())
    if os.environ.get(ONE):
        try: import cv2; cv2.setNumThreads(1)
        except ImportError: pass


def alive(pid):
    try: os.kill(int(pid), 0); return True
    except PermissionError: return True
    except (ProcessLookupError, ValueError): return False


def when(ticket): return float(ticket.name.split('-')[1])
def ticket(t): return t.name.split('-', 1)[1]                         # its time and its program


def rivals(p, kind):
    """With whom does a program stand in one line? With its own kind; where there is only one place, with everybody (None)"""
    return kind if many(p) > 1 else None


def waiting(p, kind=None):
    """The tickets of all who wait, or only the quick looks ('look') or the long jobs ('turn'), the first one first. A ticket whose program is gone is thrown away."""
    T = []
    for t in sorted((t for q in ('turn', 'look') if kind in (None, q) for t in p.parent.glob(f'.{q}-*')), key=ticket):
        if alive(t.name.rsplit('-', 1)[1]): T.append(t)
        else: t.unlink(missing_ok=True)
    return T


def others(p):
    """Does somebody wait whom a long job should let go first?"""
    T = waiting(p, 'turn' if many(p) > 3 else None); return bool(T) and sum(map(half, T)) < HALF      # looks have places of their own there


def sooner():
    """Does somebody wait who goes before this program? wait_turn.py --nap asks once a second."""
    p = Path(FILE.name) if FILE else None; T = waiting(p, 'turn' if many(p) > 3 else None) if p else []; return any(when(t) < AT for t in T) and sum(map(half, T)) < HALF


def half(ticket):
    try: return ticket.stat().st_size > 0
    except OSError: return False                                      # its turn has just come


def give_back():
    global FILE
    if FILE: FILE.close(); FILE = None; os.environ.pop(MINE, None)


def next_please():
    """Between two pieces of a long job. After wait_turn.py that program has the place: it is asked to give it back and to take another one."""
    global SINCE
    who, _, p = os.environ.get(MINE, '').partition('@'); mp = sys.modules.get('multiprocessing')
    if time.time() - SINCE < LONG or not (FILE or p) or mp and mp.parent_process(): return      # a worker does not decide this
    if FILE and others(Path(FILE.name)): take(again=True)
    elif p and others(Path(p)):
        ask = Path(p).with_name(f'.turn.{who}'); ask.touch()
        while ask.exists() and alive(who): time.sleep(.2)
        ask.unlink(missing_ok=True)
    SINCE = time.time()


def asked(what):
    """wait_turn.py looks here once a second: has its program called next_please()?"""
    ask = Path(FILE.name).with_name(f'.turn.{os.getpid()}') if FILE else None
    if ask and ask.exists(): take(what, again=True); ask.unlink(missing_ok=True)


@contextlib.contextmanager
def held(what='the stage'):
    new = take(what)
    try: yield
    finally:
        if new: give_back()
