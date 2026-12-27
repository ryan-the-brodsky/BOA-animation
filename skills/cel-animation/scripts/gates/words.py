"""Does the recording say what the storyboard says? A program on this computer writes down what it hears (ears.listener), and the two texts are laid beside each other, word by word.

152 lines that a client had accepted: whisper.cpp with its large model wrote every one as it stands in the script, once cries, swear words in stars and "ok" are left out."""
import re
from difflib import SequenceMatcher

import ears

NOBODY = 'waits for ears: no program on this computer writes down speech: nobody has compared the recordings with the script. Name one in about.json ("listener": ["program", "{file}"]), or listen yourself and switch this gate off in line.json with who listened'
CRY = re.compile(r"(a+r*g*h+|o+h+|o+w+|u+g*h+|h+u+h+|h+m+|m+h*m+|e+h+|(ha)+h?|w+o{2,}|p+s+t+|s+h+|y+e+a+h+|g+r+r+|\w*(\w)\3\3\w*)$")      # nobody spells these twice the same way
NUMBER = {str(i): w for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())} | {"okay": "ok"}
LIKE = .78                                                     # two words that share so many letters may be one word, heard: "gotta", "got to". "Walk" and "talk" share fewer


def plain(text):
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)|\*[^*]*\*|♪", " ", text.lower().replace("’", "'").replace("-", " ").replace("—", " "))
    text = re.sub(r"\S*[#*@$%]\S*", " ", text)                 # a swear word written with stars
    return [NUMBER.get(w, w).replace("'", "") for w in re.findall(r"[^\W_]+(?:'[^\W_]+)?", text)]


def compare(want, got):
    """-> (words that are missing, words that are others: [(script, heard)], words that nobody wrote)"""
    A, B = ([w for w in plain(t) if not CRY.match(w)] for t in (want, got))
    lost, other, more = [], [], []
    for what, a, b, c, d in SequenceMatcher(None, A, B, False).get_opcodes():
        x, y = A[a:b], B[c:d]
        if what == "equal" or SequenceMatcher(None, "".join(x), "".join(y)).ratio() >= LIKE:
            continue
        if x and y:
            other.append((" ".join(x), " ".join(y)))
        else:
            lost += x
            more += y
    return lost, other, more


def look(m, P):
    P = [p for p in P if m.made and p.about["file"] and plain(p.about["says"])]
    if not P:
        return {}
    command = ears.listener(m.about)
    if command is None:
        return {p.key: {"open": NOBODY} for p in P}
    try:
        T = ears.wrote(command, [p.about["file"] for p in P])
    except OSError as e:
        return {p.key: {"open": f"waits for ears: the program that writes down speech broke: {e}"[:300]} for p in P}
    out = {}
    for p in P:
        want, got = p.about["says"], T[p.about["file"]]
        words = [w for w in plain(want) if not CRY.match(w)]
        lost, other, more = compare(want, got)
        if not (lost or other or more) or not words:
            continue
        wrong = len(lost) + sum(len(a.split()) for a, _ in other)
        said = [f"missing: {' '.join(lost)}"] * bool(lost) + [f"\"{b}\" instead of \"{a}\"" for a, b in other] + [f"not in the script: {' '.join(more)}"] * bool(more)
        alone = not lost and wrong <= 1 and len(more) < 3      # one word that sounds otherwise may also be the ear of the program, or a name
        out[p.key] = {"weight": 1 if alone else 2, "say": f"{p.about['who']}, \"{want[:60]}\" ({p.about['row'].get('file')}): a program heard \"{got[:100]}\". " + "; ".join(said), "numbers": {"wrong": wrong, "of": len(words)}}
    return out
