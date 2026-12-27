"""meanwhile.py: two questions of the gate have to draw the shot once more, with other palettes, and so each needs a program of its own: coverage.py (it also looks for traced, holes, twice and for every head, all through one camera) and handform.py. They start together as soon as a shot is filmed,
and meanwhile the gate asks everything else itself. One after the other, the asking had taken longer than the drawing.

    begin(id)            starts both         answer(name, id)     waits for one of them -> .returncode, .stdout, .stderr. Has nobody started it, it is asked now
    stop(id)             nobody waits for them any more
    let_go(camera)       before one waits: gives back the memory of a shot that is on the disk. A program that only waited for answers held up to 700 MB, four of them filled the memory, and everybody who drew stood in line for the disk

An error is an answer: whoever asks finds the last words of the program and refuses the shot. The answer of last time is thrown away before the programs start, or it would be taken for the new one when a program breaks."""
import atexit, ctypes, gc, os, subprocess, sys, tempfile, types
import where
ORDER = {'coverage': lambda id: [id], 'handform': lambda id: ['json', id]}      # how each is called for one shot
RUNS, DONE = {}, {}


def command(name, id): return [sys.executable, '-B', f'{os.path.dirname(os.path.abspath(__file__))}/{name}.py', *ORDER[name](str(id))]
def file(id): return f'{where.film()}/out/gate/parts/{id}-coverage.json'


def forget(name, id):
    if name == 'coverage' and os.path.exists(file(id)): os.remove(file(id))


def begin(id):
    stop(id)
    for name in ORDER: forget(name, id); out, err = (tempfile.TemporaryFile('w+') for _ in 'ab'); RUNS[name, str(id)] = subprocess.Popen(command(name, id), stdout=out, stderr=err, text=True), out, err


def answer(name, id):
    k = name, str(id)
    if k in RUNS:
        p, out, err = RUNS.pop(k); p.wait(); [f.seek(0) for f in (out, err)]; DONE[k] = types.SimpleNamespace(returncode=p.returncode, stdout=out.read(), stderr=err.read()); out.close(); err.close()
    if k in DONE: return DONE[k]
    forget(name, id); return subprocess.run(command(name, id), capture_output=True, text=True)


def stop(id=None):
    for k in [k for k in RUNS if id is None or k[1] == str(id)]:
        p, *files = RUNS.pop(k)
        if p.poll() is None: p.terminate(); p.wait()
        [f.close() for f in files]
    for k in [k for k in DONE if id is None or k[1] == str(id)]: del DONE[k]


atexit.register(stop)


def let_go(camera=None):
    if camera is not None: camera.store.clear(); camera.ordered.clear(); camera.bytes = 0; camera.last = camera.edged = None
    if where.FOLDERS:                                             # what the drawing code has remembered to be quicker: whoever needs it draws it again. The rulers keep theirs, they are asked next
        drawing = tuple(d + '/' for d in where.FOLDERS if d != where.OURS[2])
        for m in list(sys.modules.values()):
            if (getattr(m, '__file__', None) or '').startswith(drawing) and m is not where: [f.cache_clear() for f in list(vars(m).values()) if callable(getattr(f, 'cache_clear', None)) and getattr(f, '__module__', '') != 'where']
    gc.collect()
    if sys.platform == 'darwin':
        try: ctypes.CDLL(None).malloc_zone_pressure_relief(None, 0)      # and macOS takes it back at once
        except (OSError, AttributeError): pass
