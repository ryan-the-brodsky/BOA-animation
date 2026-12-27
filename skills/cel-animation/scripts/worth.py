"""What is a check worth? Which one was right how often, and what did it cost? line.py worth FILM [FILM2 ...] prints it, best first, and keeps the sums in FILM/accounts.json, so that the next film does not begin from zero.

Every tool holds up whoever has to use it, so it has to earn its place. A question to checkers costs tokens: it is worth the faults that turned out right. A program costs none, but a program that is mostly wrong costs whoever has to look.
Where the numbers come from: out/line/ask/history.json (how far each card came), verdicts.csv (what somebody said who looked at the claim large), spent.json (what each page cost), gates/*.json (what the programs named)."""
import re
from collections import Counter, defaultdict

import cards
import swarm
import rank
import viewers
from material import read

DEAR = 30000                                                   # tokens for one true fault. GUESS, between the two that we know: a good question took 9,000 for each, the one we stopped by hand 86,000
SUMS = "looked", "named", "second", "kept", "waits", "yes", "small", "no", "turned", "added", "seen", "tokens", "lost"      # what can be added up over films


# -------------------------------------------------------------------- one film
def spent(d):
    """-> ({question: tokens}, {question: answered pages whose price nobody kept}). A page of claims is paid by the questions whose claims stood on it, by their number."""
    S, paid, lost = read(d / "spent.json") or {}, Counter(), Counter()
    for f in [f for x in ("tasks", "ears") for f in sorted((d / x).glob("*.md"))]:
        n, on = f.stem, Counter()
        if n.startswith("claims-"):
            on.update(re.findall(r"^- (\S+)-[0-9a-f]{6}: \S", f.read_text(encoding="utf-8").partition("## Pictures")[2], re.M))
        else:
            on[n.rsplit("-r", 1)[0]] = 1
        for form, many in on.items():
            if n in S:
                paid[form] += S[n]["tokens"] * many / sum(on.values())
            elif (d / "answers" / f"{n}.json").exists():       # a helper of your own has answered it, or it is from before this was kept
                lost[form] += 1
    return paid, lost


def account(M, G, results):
    """-> {gate: its sums} for one film. results(name): what this gate says now."""
    d, out = cards.folder(M.home), {}
    (paid, lost), H, F = spent(d), cards.history(d, read(d / "book.json") or {}), cards.forms()
    said = defaultdict(dict)
    for v in cards.verdicts(M.home):                           # the same claim twice: the last word counts, once
        said[v["gate"]][v["key"], v["claim"]] = v
    for n, g in G.items():
        q = out[n] = dict.fromkeys(SUMS, 0)
        q["kind"], q["judge"] = g["kind"], g["kind"] == "swarm" or n in F and cards.last(F[n]) == 3
        if g["kind"] == "narrow":
            far, open_ = defaultdict(int), set()
            for piece, mark, k, over in H.get(n, {}).values():
                far[piece, mark] = max(far[piece, mark], k)
                if not over:
                    open_.add((piece, mark))
            q.update(looked=len(far), named=sum(k > 0 for k in far.values()), second=sum(k > 1 for k in far.values()), kept=sum(k >= cards.last(F[n]) for k in far.values()), waits=len(open_), tokens=round(paid[n]), lost=lost[n])
        elif g["kind"] == "swarm":                             # arms, hands and necks keep a book of their own: what went to the judge there, and what he kept
            s = M.home / "out" / "swarm"
            K, pages = (read(s / "court.json") or {}).values(), read(s / "spent.json") or {}
            q.update(looked=sum(r["by"].startswith("checkers") for r in results(n).values()), named=len(K), second=len(K), kept=sum(bool(k["said"]) and swarm.COURT[ord(k["said"]) - 65][1] == "FAULT" for k in K),
                     waits=sum(not k["said"] for k in K), tokens=sum(p["tokens"] for p in pages.values()), lost=sum(f.stem not in pages for f in (s / "answers").glob("*.json")))
        elif g["kind"] == "viewers":
            q.update(rank.sums(M) if n == rank.GATE else viewers.sums(M, n))
        else:
            R, was = results(n).values(), sum(r.get("was", 0) for r in results(n).values())      # was: named before, and repaired since
            q.update(looked=len(R) + was, named=sum(r["weight"] > 0 for r in R) + was)
        for v in said[n].values():
            q[v["verdict"]] += 1
            fault = int(v["weight"]) > 1
            q["seen"] += fault
            q["turned"] += fault and v["verdict"] == "no"
            q["added"] += not fault and v["verdict"] == "yes"  # only a remark, but whoever looked says that it is a fault
    return out


def add(A):
    """Several films as one."""
    out = {}
    for a in A:
        for n, q in a.items():
            o = out.setdefault(n, {**dict.fromkeys(SUMS, 0), "kind": q["kind"], "judge": q["judge"]})
            for k in SUMS:
                o[k] += q.get(k, 0)
    return out


# -------------------------------------------------------------------- what it means
def right(q):
    """Faults that turned out right: what the judge kept and nobody turned down afterwards. Of a program and of viewers without a list only what somebody has confirmed, because nobody else looks at what they say."""
    return q["yes"] + q["small"] if q["kind"] in ("program", "viewers") else max(0, q["kept"] - q["turned"]) + q["added"]


def price(q):
    """Tokens for each fault that turned out right, or None: nothing was right, or nobody knows what it cost."""
    return None if not right(q) or q["kind"] != "program" and not q["tokens"] else q["tokens"] / right(q)


def sentence(q):
    r, said, pieces = right(q), q["yes"] + q["small"] + q["no"], f"{q['looked']} {'piece' if q['looked'] == 1 else 'pieces'}"
    if q["kind"] == "program":
        if not said:
            return "free. Nobody has said yet whether it is right" if q["named"] else f"free, and has named nothing in {pieces}"
        return f"free, but wrong {q['no']} of {said} times: it costs whoever looks" if q["no"] > r else f"free, and right {r} of {said} times"
    if q["kind"] == "viewers" and not said:
        return f"nobody has said yet whether the {q['named']} claims are right"
    if not r:
        return f"nothing right in {pieces}" + (f" so far, {q['waits']} wait for another look" if q["waits"] else "")
    new = max(0, q["kept"] - q["seen"])
    more = f", {q['waits']} claims wait for a verdict" if q["kind"] == "viewers" and q["waits"] else f", if {'the judge is' if q['judge'] else 'the checkers are'} right: nobody has looked at {new} of {q['kept']}" if new else ""
    if price(q) is None:
        return f"{r} right, but nobody kept what it cost{more}"
    return (f"dear: {round(price(q), -3):,.0f} tokens for each true one" if price(q) > DEAR else "earns its price") + more


def order(item):
    """Best first: what is right, the cheapest in front; then what nobody can judge yet; at the end what was never right, the dearest last."""
    n, q = item
    if q["kind"] == "program":
        rank = (0 if right(q) and right(q) >= q["no"] else 3 if q["no"] else 1 if q["named"] else 2), 0
    else:
        rank = (0, price(q)) if price(q) is not None else (1, 0) if right(q) or q["kind"] == "viewers" and not q["no"] else (3, q["tokens"])
    return *rank, -right(q), -q["named"], n


def table(A):
    """The rows as text: one for each gate that has looked at something."""
    T = [("gate", "pieces", "first", "second", "judge", "yes", "small", "no", "tokens", "each", "")]
    for n, q in sorted(((n, q) for n, q in A.items() if q["looked"]), key=order):
        free, p = q["kind"] == "program", price(q)
        T.append((n, q["looked"], q["named"], "" if free else "-" if q["kind"] == "viewers" else q["second"], "" if free else q["kept"] if q["judge"] else "-", q["yes"], q["small"], q["no"], "a program: free" if free else ("at least " if q["lost"] and q["tokens"] else "") + f"{q['tokens']:,}" if q["tokens"] else "not kept",
                  "" if free or p is None else f"{p:,.0f}", sentence(q)))
    wide = [max(len(str(r[i])) for r in T) for i in range(10)]
    out = ["  ".join(str(x).ljust(w) if not i else str(x).rjust(w) for i, (x, w) in enumerate(zip(r, wide))) + f"   {r[10]}" for r in T]
    if none := [n for n, q in A.items() if not q["looked"]]:
        out.append(f"Have looked at nothing yet: {', '.join(none)}")
    return [x.rstrip() for x in out]
