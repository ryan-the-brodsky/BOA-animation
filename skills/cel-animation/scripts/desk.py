"""A page on this computer for one person who decides: the cards of the story (story.py) and the plans of the movements (proof.py). Every answer is saved at once as DECISIONS.json in the folder of the page.
No program of its own; what the pages look like: assets/desk.html."""
import html
import json
import os
import re
import secrets
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

PAGE = Path(__file__).resolve().parent.parent / "assets" / "desk.html"
KINDS = {".mp4": "video/mp4", ".jpg": "image/jpeg"}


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


def decisions(folder):
    f = Path(folder) / "decisions.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def keep(folder, name, choice, note, stamp):
    """One answer. The file is always whole, also for somebody who reads it at this moment. An answer about an older print is laid aside as "NAME | PRINT", because shots are counted: it may belong to one that has another number now."""
    row = {"choice": choice, "note": str(note or ""), "print": str(stamp or "")[:80], "at": time.strftime("%Y-%m-%d %H:%M")}
    with alone(Path(folder) / "decisions.lock"):               # two desks may be open, and somebody answers in the chat meanwhile
        D = decisions(folder)
        if (old := D.pop(name, None)) and old["print"] and old["print"] != row["print"]:
            D[f"{name} | {old['print']}"] = old
        new = Path(folder) / f"decisions.{os.getpid()}.new"
        new.write_text(json.dumps({**D, name: row}, indent=1, ensure_ascii=False), encoding="utf-8")
        new.replace(Path(folder) / "decisions.json")


def serve(folder, show, names, choices, patience=60.):
    """Opens the page and waits until the person is done. show(): the page as it is now. It gives away the pictures and clips of this folder and takes decisions about these names and about what stands on the page by now, nothing else."""
    folder, key, last, lock = Path(folder).resolve(), secrets.token_urlsafe(9), [time.time()], threading.Lock()
    names = set(names)

    class Desk(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def say(self, code, body=b"", kind="text/plain; charset=utf-8", **more):
            self.send_response(code)
            for k, v in {"Content-Type": kind, "Content-Length": len(body), "Cache-Control": "no-store", **{k.replace("_", "-"): v for k, v in more.items()}}.items():
                self.send_header(k, str(v))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def mine(self):
            """Only this address with this key: a page of somebody else that is open in the same browser gets nothing."""
            here = f"127.0.0.1:{self.server.server_port}"
            return self.headers.get("Host") == here and self.path.startswith(f"/{key}/") and self.headers.get("Origin", f"http://{here}") == f"http://{here}"

        def do_GET(self):
            if not self.mine():
                return self.say(404)
            last[0], name = time.time(), unquote(self.path.split("?")[0].removeprefix(f"/{key}/"))
            if name in ("", "index.html"):
                try:
                    with lock:                                 # two windows at once would draw the same pictures into the same files
                        t = show()
                except Exception as x:                         # somebody is working on the film at this moment
                    return self.say(500, f"The page cannot be made now: {x}\nYour answers are kept. Load it again in a while.".encode())
                names.update(html.unescape(n) for n in re.findall(r'<article[^>]* data-name="([^"]*)"', t))      # a shot that is new since the desk was opened
                return self.say(200, t.encode(), "text/html; charset=utf-8")
            f = folder / name
            if f.parent != folder or f.suffix not in KINDS or not f.is_file():
                return self.say(404)
            b, kind = f.read_bytes(), KINDS[f.suffix]
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
            if not m or m[1] == m[2] == "":
                return self.say(200, b, kind, Accept_Ranges="bytes")
            a = int(m[1]) if m[1] else max(0, len(b) - int(m[2]))
            z = min(len(b) - 1, int(m[2])) if m[1] and m[2] else len(b) - 1
            return self.say(206, b[a:z + 1], kind, Accept_Ranges="bytes", Content_Range=f"bytes {a}-{z}/{len(b)}") if a <= z else self.say(416, Content_Range=f"bytes */{len(b)}")

        do_HEAD = do_GET

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not self.mine() or n > 100_000:
                return self.say(404)
            last[0] = time.time()
            if self.path.endswith("/done"):
                self.say(200, b"ok")
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            try:
                q = json.loads(self.rfile.read(n))
                assert q["name"] in names and q.get("choice") in (None, *choices)
            except (ValueError, KeyError, TypeError, AssertionError):
                return self.say(400)
            keep(folder, q["name"], q.get("choice"), q.get("note"), q.get("print"))
            return self.say(200, b"ok")
    with ThreadingHTTPServer(("127.0.0.1", 0), Desk) as server:
        server.daemon_threads = True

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
