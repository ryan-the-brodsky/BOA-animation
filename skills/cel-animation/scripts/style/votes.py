#!/usr/bin/env python3
"""votes.py: the client picks the standard. A page with every collected still, three buttons and three keys; what was kept becomes the bank of examples for rulers, helpers and critics.

  votes.py page KIT                 writes KIT/bench/pick.html. Open it in a browser: 1 = no, 2 = good, 3 = best, arrow keys go back and forth, "Save" gives the file picks.json
  votes.py read KIT PICKS.json      puts the votes into the bench and says what was kept, by kind of shot and by work, and where the bank leans to one side

The stills lie in KIT/bench/stills/KIND/WORK__anything.jpg, for example  stills/close/moon-harbour__0412.jpg  or  stills/wide/moon-harbour__0077.jpg
KIND is the kind of shot (close, two, waist, wide, hand ...). Critics compare a picture only with real ones of its own kind: a wide shot among close-ups is found out at once, however well it is drawn.
A pool that is any use: 100 stills or more from 15 works and more. First a GENERAL shelf of the style with everything in it, today's streets as well as old costumes, then a small shelf of works that suit the project.
If the bank holds only what the project looks like, whoever draws learns the costume instead of the style.
These stills belong to others. They stay in KIT/bench, on this computer or on a private page for the client, and go into no repository and no film.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys
    from pathlib import Path
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
    import right_python; right_python.go(must=False)
import collections
import html
import json
import random
import sys
from pathlib import Path

KINDS = (".png", ".jpg", ".jpeg", ".webp")
KEPT = ("good", "best")
PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Pick the standard</title>
<style>:root{color-scheme:light dark}body{margin:0;font:16px/1.4 system-ui,sans-serif;background:#1b1c20;color:#eee;display:flex;flex-direction:column;height:100vh}
main{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;padding:8px}img{max-width:100%;max-height:100%;object-fit:contain;border-radius:4px}
footer{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;align-items:center;padding:10px}button{font:inherit;padding:12px 20px;border-radius:8px;border:1px solid #777;background:#2c2e35;color:#eee;cursor:pointer}
button[aria-pressed=true]{outline:3px solid #fff}#no{background:#6b2b2b}#good{background:#2b5a3a}#best{background:#7a5a12}span{min-width:9em;text-align:center}</style>
<main><img id="p" alt=""></main><footer><button id="back" aria-label="back">&larr;</button><button id="no">1 no</button><button id="good">2 good</button><button id="best">3 best</button><button id="next" aria-label="next">&rarr;</button><span id="n" aria-live="polite"></span><button id="save">Save</button></footer>
<script>const L=__LIST__,KEY="picks "+__NAME__;let V={};try{V=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
let i=Math.max(0,L.findIndex(f=>!V[f]));const $=k=>document.getElementById(k);
function show(){$("p").src=L[i].split("/").map(encodeURIComponent).join("/");$("p").alt="still "+(i+1);for(const k of["no","good","best"])$(k).setAttribute("aria-pressed",V[L[i]]===k);$("n").textContent=(i+1)+" of "+L.length+", "+Object.keys(V).length+" voted";if(L[i+1])new Image().src=L[i+1]}
function vote(k){V[L[i]]=k;try{localStorage.setItem(KEY,JSON.stringify(V))}catch(e){}if(i<L.length-1)i++;show()}
function go(d){i=Math.min(L.length-1,Math.max(0,i+d));show()}
for(const k of["no","good","best"])$(k).onclick=()=>vote(k);$("back").onclick=()=>go(-1);$("next").onclick=()=>go(1);
addEventListener("keydown",e=>{const k={1:"no",2:"good",3:"best"}[e.key];if(k)vote(k);else if(e.key==="ArrowLeft")go(-1);else if(e.key==="ArrowRight")go(1)});
$("save").onclick=()=>{const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(V,null,1)],{type:"application/json"}));a.download="picks.json";a.click()};show()</script></html>
"""


def stop(text):
    print("CANNOT RUN: " + text)
    raise SystemExit(2)


def stills(kit):
    """All collected stills, as paths beginning with stills/."""
    b = Path(kit) / "bench"
    return sorted(str(p.relative_to(b)) for p in (b / "stills").rglob("*") if p.suffix.lower() in KINDS)


def kind(f):
    p = Path(f).parts
    return p[1] if len(p) > 2 else "any"


def work(f):
    return Path(f).stem.split("__")[0]


def kept(kit, of=None):
    """The stills that the client kept; all of them as long as nobody has voted. of: only this kind of shot."""
    f = Path(kit) / "bench" / "picks.json"
    V = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None
    L = [s for s in stills(kit) if V is None or V.get(s) in KEPT]
    return [s for s in L if of is None or kind(s) == of]


def page(kit):
    L = stills(kit)
    if not L:
        stop(f"there are no stills in {Path(kit) / 'bench' / 'stills'}.")
    random.Random(1).shuffle(L)                                # neighbours from one work make each other look normal
    out = Path(kit) / "bench" / "pick.html"
    js = lambda x: json.dumps(x).replace("<", "\\u003c")
    out.write_text(PAGE.replace("__LIST__", js(L)).replace("__NAME__", js(html.escape(Path(kit).resolve().name))), encoding="utf-8")
    print(f"{out}: {len(L)} stills from {len({work(f) for f in L})} works. Tell the client: 1 no, 2 good, 3 best, and Save at the end.")
    return 0


def read(kit, file):
    V = json.loads(Path(file).read_text(encoding="utf-8"))
    known = set(stills(kit))
    lost = [f for f in V if f not in known]
    if lost:
        stop(f"{len(lost)} votes are for stills that are not here, for example '{lost[0]}'.")
    (Path(kit) / "bench" / "picks.json").write_text(json.dumps(V, indent=1), encoding="utf-8")
    good = [f for f in V if V[f] in KEPT]
    n = collections.Counter(V.values())
    print(f"{len(V)} of {len(known)} voted: {n['best']} best, {n['good']} good, {n['no']} no")
    by, of = collections.Counter(map(kind, good)), collections.Counter(map(work, good))
    print("  kinds of shot: " + ", ".join(f"{k} {v}" for k, v in by.most_common()))
    print(f"  works: {len(of)}; most from " + ", ".join(f"{k} {v}" for k, v in of.most_common(4)))
    warn = [f"{v} of {len(good)} come from '{k}': that is one studio's hand, not a style" for k, v in of.most_common(1) if len(good) and v > len(good) / 3]
    warn += [f"only {v} of the kind '{k}': critics need at least 12 to draw from" for k, v in by.items() if v < 12]
    warn += ["fewer than 30 were kept: too few for ranges"] if len(good) < 30 else []
    print("\n".join("LOOK: " + w for w in warn) or "OK: enough of every kind")
    return 0


def main(argv):
    if len(argv) == 2 and argv[0] == "page":
        return page(argv[1])
    if len(argv) == 3 and argv[0] == "read":
        return read(argv[1], argv[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
