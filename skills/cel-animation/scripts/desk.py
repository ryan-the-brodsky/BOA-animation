"""A page on this computer for one person who decides: the cards of the story (story.py) and the plans of the movements (proof.py). Every answer is saved at once as DECISIONS.json in the folder of the page.
No program of its own; what these pages look like: assets/desk.html. The small safe server under them (host) also carries the film with the notes of the client (screening.py)."""
import html
import json
import os
import re
import secrets
import sys
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

PAGE = Path(__file__).resolve().parent.parent / "assets" / "desk.html"
KINDS = {".mp4": "video/mp4", ".jpg": "image/jpeg"}
BLOCK = 1 << 18                                                # so many bytes of a film are in the memory at one time


def text(t):
    return html.escape(str(t))


def page(title, intro, body, look, kept=None):
    """The whole page. kept: the answers so far if this computer saves them (a desk), None for a page that is published: then the browser keeps them and gives them back as text."""
    t = PAGE.read_text(encoding="utf-8")
    for k, v in {"TITLE": text(title), "INTRO": text(intro), "LOOK": look, "DESK": "false" if kept is None else "true", "KEPT": json.dumps(kept or {}, ensure_ascii=False).replace("</", "<\\/"), "CARDS": body}.items():
        t = t.replace("{{" + k + "}}", v)
    return t


def answer(choices):
    """The buttons and the note under a card."""
    return f'<div class="choice" role="group" aria-label="Your decision">' + "".join(f'<button type="button" data-choice="{k}" aria-pressed="false">{text(v)}</button>' for k, v in choices.items()) + "</div><label>A note, if you like<textarea rows=\"2\"></textarea></label>"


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


def change(file, turn, empty=dict):
    """A list that somebody at a desk and somebody in the chat may change at the same moment. turn(what is there) -> what is there from now on. The file is always whole, also for somebody who reads it at this moment. -> the new list"""
    file = Path(file)
    with alone(file.with_suffix(".lock")):
        now, new = turn(json.loads(file.read_text(encoding="utf-8")) if file.exists() else empty()), file.with_name(f"{file.stem}.{os.getpid()}.new")
        new.write_text(json.dumps(now, indent=1, ensure_ascii=False), encoding="utf-8")
        new.replace(file)
    return now


def decisions(folder):
    f = Path(folder) / "decisions.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def keep(folder, name, choice, note, stamp):
    """One answer. One about an older print is laid aside as "NAME | PRINT", because shots are counted: it may belong to one that has another number now."""
    row = {"choice": choice, "note": str(note or ""), "print": str(stamp or "")[:80], "at": time.strftime("%Y-%m-%d %H:%M")}

    def turn(D):
        if (old := D.pop(name, None)) and old["print"] and old["print"] != row["print"]:
            D[f"{name} | {old['print']}"] = old
        return {**D, name: row}
    change(Path(folder) / "decisions.json", turn)


def host(get, post, patience=60., port=0):
    """Opens a page for one person on this computer and waits until they are done. Only this address with its key gets an answer: a page of somebody else that is open in the same browser gets nothing, and changes nothing.
    get(name) -> what lies there: the text of a page, a dictionary, or the file of a picture or a film. post(name, what was sent) -> True or a dictionary, when it was taken. None: there is no such thing, or it is refused.
    port: where it stood the last time, so that the browser knows its own notes again. Is somebody else there? Then any."""
    key, last = secrets.token_urlsafe(9), [time.time()]

    class Desk(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def head(self, code, kind, length, **more):
            self.send_response(code)
            for k, v in {"Content-Type": kind, "Content-Length": length, "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin", **{k.replace("_", "-"): v for k, v in more.items()}}.items():
                self.send_header(k, str(v))
            self.end_headers()

        def say(self, code, body=b"", kind="text/plain; charset=utf-8", **more):
            self.head(code, kind, len(body), **more)
            if self.command != "HEAD":
                self.wfile.write(body)

        def mine(self):
            """The right address, the right key, and no other page behind it."""
            here = f"127.0.0.1:{self.server.server_port}"
            return self.headers.get("Host") == here and self.path.startswith(f"/{key}/") and self.headers.get("Origin", f"http://{here}") == f"http://{here}"

        def what(self):
            return unquote(self.path.split("?")[0].removeprefix(f"/{key}/"))

        def do_GET(self):
            if not self.mine():
                return self.say(404)
            last[0] = time.time()
            try:
                x = get(self.what())
            except Exception as e:                             # somebody is working on the film at this moment
                return self.say(500, f"The page cannot be made now: {e}\nYour answers are kept. Load it again in a while.".encode())
            if isinstance(x, str):
                return self.say(200, x.encode(), "text/html; charset=utf-8")
            if isinstance(x, dict):
                return self.say(200, json.dumps(x, ensure_ascii=False).encode(), "application/json; charset=utf-8")
            return self.give(Path(x)) if x and Path(x).suffix in KINDS else self.say(404)

        do_HEAD = do_GET

        def give(self, f):
            """A film goes out block by block, and only the piece that the browser asks for: it never lies in the memory as a whole."""
            with open(f, "rb") as h:
                size, m = os.fstat(h.fileno()).st_size, re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
                if m and m[1] == m[2] == "":
                    m = None
                a = 0 if not m else int(m[1]) if m[1] else max(0, size - int(m[2]))
                z = min(size - 1, int(m[2])) if m and m[1] and m[2] else size - 1
                if m and a > z:
                    return self.say(416, Content_Range=f"bytes */{size}")
                self.head(206 if m else 200, KINDS[f.suffix], z - a + 1, Accept_Ranges="bytes", **({"Content_Range": f"bytes {a}-{z}/{size}"} if m else {}))
                h.seek(a)
                left = z - a + 1 if self.command != "HEAD" else 0
                try:
                    while left > 0 and (b := h.read(min(BLOCK, left))):
                        self.wfile.write(b)
                        left -= len(b)
                except OSError:                                # the browser has jumped to another place and wants no more of this one
                    self.close_connection = True

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not self.mine() or n > 100_000:
                return self.say(404)
            last[0] = time.time()
            if self.what() == "done":
                self.say(200, b"ok")
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            try:
                x = post(self.what(), json.loads(self.rfile.read(n)))
            except (ValueError, KeyError, TypeError, AttributeError):
                x = None
            return self.say(200, json.dumps(x, ensure_ascii=False).encode(), "application/json; charset=utf-8") if isinstance(x, dict) else self.say(200, b"ok") if x else self.say(400)

    class Server(ThreadingHTTPServer):
        daemon_threads = True

        def handle_error(self, *where):
            if not isinstance(sys.exc_info()[1], ConnectionError):      # a browser that has closed its window is no fault, a full disk is one
                super().handle_error(*where)
    try:
        server = Server(("127.0.0.1", port), Desk)
    except OSError:
        server = Server(("127.0.0.1", 0), Desk)
    with server:
        def watch():
            while time.time() - last[0] < patience * 60:
                time.sleep(2)
            server.shutdown()
        threading.Thread(target=watch, daemon=True).start()
        print(f"The desk is open: http://127.0.0.1:{server.server_port}/{key}/\nOnly this computer can open it. It closes with \"I am done\", or when nobody has touched it for {patience:.0f} minutes.", flush=True)
        try:
            server.serve_forever(.2)
        except KeyboardInterrupt:
            pass


def serve(folder, show, names, choices, patience=60.):
    """The cards on this computer. show(): the page as it is now. It gives away the pictures and clips of this folder and takes decisions about these names and about what stands on the page by now, nothing else."""
    folder, lock, names = Path(folder).resolve(), threading.Lock(), set(names)

    def get(name):
        if name in ("", "index.html"):
            with lock:                                         # two windows at once would draw the same pictures into the same files
                t = show()
            names.update(html.unescape(n) for n in re.findall(r'<article[^>]* data-name="([^"]*)"', t))      # a shot that is new since the desk was opened
            return t
        f = folder / name
        return f if f.parent == folder and f.suffix in KINDS and f.is_file() else None

    def post(name, q):
        if q["name"] in names and q.get("choice") in (None, *choices):
            keep(folder, q["name"], q.get("choice"), q.get("note"), q.get("print"))
            return True
    host(get, post, patience)
