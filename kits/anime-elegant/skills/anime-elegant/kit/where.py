"""where.py: the only file of this kit that knows a path.

  python3 where.py     says which copy of the main plugin this kit works with, and its version

  skill()        the folder of the main skill, cel-animation. This kit is nothing without it: its posable figure, its recorded arms and its measuring programs are used, not copied. Asked in this order:
                 BOA_SKILL in the environment; the repository or the plugin in which this kit lies; the copy that Claude Code has installed (its own list, installed_plugins.json, names folder and version);
                 at last the newest copy that lies about, for Codex and others
  version()      which one that is, in words
  stage()        the programs of the posable figure          natural()      the recorded moments of real people
  general(name)  a program of the main skill that this kit uses instead of a copy: 'cutsafe', 'stylekit/outlines', 'gates/rotoscope'
  sounds()       its voices without words and its noises (scripts/night/sound.py)
  ruler(name)    a program of ../rulers, for the drawing code that asks one before it draws
  film()         the folder of the film that is worked on: FILM in the environment, else the folder in which one stands, or one above it, that has a style.json and scenes. From then on its drawings are found, too:
                 what lies in FILM, FILM/cast, FILM/places and in the folders that style.json names under "folders", all of them after the programs of this kit. FILM/own.py is loaded before everything else
  source(name)   the file of a drawing or a program by its bare name, looked for in the same order
  python()       this program goes on with the Python that has the packages, found as the main plugin finds it. Every program of this kit that one starts by hand calls it first
  USES           what a drawing has fetched by a name while it was drawn, 'hands.py:cup': film/cut.py signs a piece of film with it (film/depends.py)
  kept(name)     a folder for finished poses, so that nobody waits for the same one twice: KIT_WORK in the environment, else among the temporary files. It may be deleted at any time.
                 Poses are kept under a mark of the figure's own programs: after an update of the main plugin every pose is made anew"""
import functools, hashlib, importlib, importlib.util, json, os, sys, tempfile
from pathlib import Path
if sys.platform == "darwin": os.environ.setdefault("MallocLargeCache", "0")      # for every program that is started from here: macOS keeps large blocks in stock otherwise, 170 MB and more for each of them

KIT = Path(__file__).resolve().parent; OURS = [str(KIT.parent / d) for d in ("film", "kit", "rulers")]
MISSING = "This kit draws with the plugin boa-animation, and it is not on this computer: claude plugin marketplace add ryan-the-brodsky/BOA-animation && claude plugin install boa-animation@boa-animation (or put the path of its folder skills/cel-animation into BOA_SKILL)"


def good(p): return (p / "scripts" / "stage" / "stage.py").is_file()


def homes():
    """The folders in which Claude Code keeps its plugins: the one that is in use first."""
    own = os.environ.get("CLAUDE_CONFIG_DIR"); return list(dict.fromkeys(d / "plugins" for d in [*([Path(own)] if own else []), Path.home() / ".claude", *sorted(Path.home().glob(".claude*"))] if (d / "plugins").is_dir()))


def installed():
    """[(folder of the skill, version)] as Claude Code has written it down."""
    out = []
    for d in homes():
        try: L = json.loads((d / "installed_plugins.json").read_text(encoding="utf-8")).get("plugins", {})
        except (OSError, ValueError): continue
        out += [(Path(q["installPath"]) / "skills" / "cel-animation", str(q.get("version", "?"))) for name, Q in L.items() if name.split("@")[0] == "boa-animation" for q in Q if q.get("installPath")]
    return [(p, v) for p, v in out if good(p)]


@functools.lru_cache(1)
def found():
    """(folder, its version and how it was found)"""
    own = os.environ.get("BOA_SKILL")
    if own:
        if good(Path(own)): return Path(own).resolve(), os.environ.get("BOA_SKILL_IS") or "version unknown, named by BOA_SKILL"
        raise SystemExit(f"BOA_SKILL says {own}, and there is no scripts/stage/stage.py in it.")
    here = KIT.parents[4] / "skills" / "cel-animation"                                                           # kits/anime-elegant/skills/anime-elegant/kit -> the repository, or the main plugin that has this kit inside
    if good(here): return here, f"the one in which this kit lies, {KIT.parents[4].name}"
    beside = KIT.parents[3] / "boa-animation" / "skills" / "cel-animation"                                       # sibling plugin installed beside this one (Antigravity: ~/.gemini/config/plugins/)
    if good(beside): return beside, f"installed beside this kit, {KIT.parents[3].name}"
    for p, v in installed(): return p, f"version {v}, installed in Claude Code"
    x = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex"); g = Path.home() / ".gemini" / "config" / "plugins"
    there = [p for d in (*homes(), x / "plugins") for p in d.glob("cache/*/*/*/skills/cel-animation") if good(p)] + [p for p in (g / "boa-animation" / "skills" / "cel-animation", x / "skills" / "cel-animation", Path.home() / ".agents" / "skills" / "cel-animation") if good(p)]
    if not there: raise SystemExit(MISSING)
    p = max(there, key=lambda p: (p / "scripts" / "stage" / "stage.py").stat().st_mtime); return p, f"version {p.parents[1].name}, the newest of {len(there)} copies, for nobody has written down which one is in use"


@functools.lru_cache(1)
def skill():
    p, v = found(); os.environ["BOA_SKILL"], os.environ["BOA_SKILL_IS"] = str(p), v; return p                  # the programs started from here need not look again


def version(): p, v = found(); return f"{v}: {p}"
def stage(): return str(skill() / "scripts" / "stage")
def natural(): return str(skill() / "assets" / "natural")


def general(name):
    stem = name.split("/")[-1]
    if stem not in sys.modules:
        f = skill() / "scripts" / f"{name}.py"
        if not f.is_file(): raise SystemExit(f"The main plugin is older than this kit, it has no scripts/{name}.py: claude plugin update boa-animation@boa-animation. In use is {version()}")
        s = importlib.util.spec_from_file_location(stem, f); m = importlib.util.module_from_spec(s); sys.modules[stem] = m; was = list(sys.path)
        sys.path += [str(f.parent), str(skill() / "scripts")]                                                      # its neighbours are found after ours: they are looked for only while it loads
        try: s.loader.exec_module(m)
        finally: sys.path[:] = was                                                                               # some of them put their own folder first, and there lies another living.py
    return sys.modules[stem]


@functools.lru_cache(1)
def sounds(): sys.path.append(str(skill() / "scripts")); import night.sound as N; sys.path.pop(); return N


def ruler(name):
    d = str(KIT.parent / "rulers"); d in sys.path or sys.path.append(d); return importlib.import_module(name)


USES = set()
FOLDERS = []                                                                                                      # where the drawings and programs of this film lie, in the order in which they are looked for


def is_film(d): return (d / "style.json").is_file() and any(d.glob("scene*.py"))


def few_threads():
    """As soon as the computer is full, one thread for each program: eight programs with eight threads each were load 135 on eight cores, and everybody waited. On a Mac OpenCV knows only one thread or all. Before numpy is loaded, or it does not listen"""
    full = hasattr(os, "getloadavg") and os.getloadavg()[0] > 1.25 * (os.cpu_count() or 8)
    if not full: return
    for k in ("VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(k, "1")
    import cv2; cv2.setNumThreads(1)


@functools.lru_cache(1)
def film():
    few_threads(); own = os.environ.get("FILM"); here = Path.cwd(); d = Path(own).resolve() if own else next((d for d in (here, *here.parents) if is_film(d)), None)
    if d is None or not is_film(d): raise SystemExit(f"CANNOT RUN: {'FILM says ' + str(d) + ', and there is' if d else 'which film? Stand in its folder, or put FILM=FOLDER in front. There is'} no style.json with a scene*.py beside it. A new film: python3 {KIT.parent / 'film' / 'start.py'} FOLDER \"Title\"")
    global FOLDERS; os.environ["FILM"] = str(d); more = json.loads((d / "style.json").read_text(encoding="utf-8")).get("folders", ()); P = OURS + [str(q) for q in (d, d / "cast", d / "places", *((d / m).resolve() for m in more)) if q.is_dir()]
    ours = {p.stem for q in OURS for p in Path(q).glob("*.py")}; twice = [str(p.relative_to(d)) for q in (d, d / "cast", d / "places") if q.is_dir() for p in q.glob("*.py") if p.stem in ours]
    if twice: raise SystemExit(f"CANNOT RUN: {', '.join(twice)} in {d}: a program of this kit has the same name, and that one would be loaded instead. Give it another name")
    FOLDERS = P; sys.path[:] = P + [p for p in sys.path if p not in P]
    if (d / "own.py").is_file(): importlib.import_module("own")
    return str(d)


def source(name):
    film(); return next((f"{d}/{name}.py" for d in FOLDERS if os.path.isfile(f"{d}/{name}.py")), None)


def python():
    general("right_python").go()                                                                                  # loaded by its file: with the folder of the main skill on the path, its living.py would be found before ours


@functools.lru_cache(1)
def mark():
    h = hashlib.sha1()
    for f in sorted(Path(stage()).glob("*.py")): h.update(f.read_bytes())
    return h.hexdigest()[:8]


def kept(name):
    d = Path(os.environ.get("KIT_WORK") or Path(tempfile.gettempdir()) / "anime-elegant") / mark() / name; d.mkdir(parents=True, exist_ok=True); return str(d)


if __name__ == "__main__": print("the main plugin:", version()); print("finished poses:", os.path.dirname(kept("poses")))
