#!/usr/bin/env python3
"""The sound kit: noises, rooms and music, made by code. Free of rights, only numpy is needed. The film machine plays them from the storyboard.

    soundkit.py list [NAME]                every noise, room and mood with the words it knows
    soundkit.py sheet OUT.png [NAME ...]   a picture of every noise: loudness (line) and pitch (dark = loud) over time. "rooms" and "music" too
    soundkit.py score OUT.png MOOD [SECONDS] [HITS] [FILM]   a piece for a cartoon, large: its beats, and what happens when. HITS: 2:pass,4:pass,8:stop,14:flag
    soundkit.py look OUT.png FILE ...      recordings, or the sound of a film, large, with a scale in Hz
    soundkit.py film FILM [OUT.png]        the sound of a film without its pictures: a sound file, a drawing with every noise, line and piece of music, and the noises that nobody hears
    soundkit.py write OUT.wav "door, heavy, wood"   one sound as a file, for somebody who can listen. "room kitchen", "music warm 20" too
    soundkit.py tape OUT.wav               everything once, for a person who listens, and a list with the times
    soundkit.py test [NAME ...]            everything (eight minutes), or only these: noises, "rooms", "cartoon" (its orchestra), "megaphone", "players". It measures every sound: empty, clipped, too long, late, silent on a phone; steps against doors; planted faults

In a storyboard: {"sound": "door", "how": "heavy, wood", "at": 36}. Words that fit every noise: soft hard far near high low.
A noise is never twice the same: its little differences hang on its name, its shot and its picture."""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; sys.path.pop(0); right_python.go()
import difflib
import re
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path[0] = str(Path(__file__).resolve().parents[1])
    from night import soundtest                                # the parts are night.waves, night.noises ... as in the film machine
    sys.exit(soundtest.main(sys.argv[1:], __doc__))

import numpy as np

from .noises import NOISES, Words
from .waves import band, chance, db, echo, grains, lay, one, stereo, strong, thump

VOICE = -20.                                                   # LUFS of the voices before the film gets its loudness
HIT = 7.                                                       # dB: a blow that matters over the voices, in its loudest half second
LOUDEST = 6.                                                   # the loud moments of speech lie so much over its average: 0 dB of a noise is as loud as they are

EVERY = dict(soft=(-6, 0, 2600, 0), hard=(4, 0, 0, 0), far=(-10, 160, 2200, .45), near=(3, 0, 0, 0), high=(0, 0, 0, 0), low=(0, 0, 0, 0), heavy=(3, 0, 0, 0), light=(-4, 0, 0, 0))      # dB, not under Hz, not over Hz, echo
SAME = dict(wooden="wood", metallic="metal", steel="metal", iron="metal", loud="hard", strong="hard", quiet="soft", gentle="soft", gently="soft", softly="soft", close="near", distant="far", closes="shut", closed="shut", closing="shut",
            shuts="shut", opens="open", opening="open", slams="slam", slammed="slam", big="large", little="small", tiny="small", running="run", runs="run", tiles="tile", puddle="wet", asphalt="street", pavement="street", concrete="stone",
            barefeet="barefoot", heels="woman", sneakers="trainers", laughing="laugh", laughter="laugh", clapping="applause", creaks="creak", creaking="creak", creaky="creak", rings="ring", ringing="ring", buzzes="buzz", vibrates="buzz",
            passes="pass", passing="pass", stops="stop", starts="start", computer="keys", keyboard="keys", dropped="drop", falls="drop", torn="tear", earth="grass", mud="wet")
IDLE = set("a an the on in into of with and its it is at to onto from floor ground very quite".split())
OTHER = dict(steps="step", footstep="step", footsteps="step", walk="step", stairs="step stairs", doorbell="bell door", slam="door slam", latch="door latch", creak="door creak", scrape="chair scrape", stool="chair", sofa="chair sit", mug="cup",
             spoon="cup stir", fork="cutlery", knife="cutlery", water="tap", shower="tap shower", handbag="bag", suitcase="bag down", zip="bag zip", coat="cloth coat", sleeve="cloth sleeve", rustle="cloth", applause="crowd applause", laugh="crowd laugh", laughter="crowd laugh",
             murmur="crowd murmur", gasp="crowd gasp", cheer="crowd cheer", punch="hit body", slap="hit face", blow="hit body", bang="hit wood", crash="break", smash="break", shatter="break window", thud="fall heavy", crack="beam crack",
             electricity="spark", lamp="switch", telephone="phone", keyboard="typing", typewriter="typing typewriter", tick="clock", alarm="clock alarm", chime="bell", horn="car horn", traffic="car pass", motor="engine", plane="engine plane",
             swish="whoosh", drop="drip", drops="drip", match="fire light", flames="fire", storm="wind gust", breeze="wind breeze", lightning="thunder", birds="bird", crow="bird crow", owl="bird owl", bark="dog", sigh="breath sigh", heartbeat="heart", elevator="lift",
             camera="shutter", boom="explosion", blast="explosion", pop="comic pop", boing="comic boing", plop="comic plop", twang="comic twang",
             scribble="pencil scribble", pencils="pencil many", sharpener="pencil sharpen", rubberstamp="stamp", gavel="mallet", lid="hubcap fall", placard="sign", pennant="flag", rubber="elastic", eyeshade="elastic", crickets="cricket", spotlights="spotlight row",
             floodlight="spotlight", letterbox="slot", blackboard="chalk", puppet="mannequin", hammer="workshop hammer", saw="workshop saw", cinema="projector", shimmer="magic shimmer", laser="magic beam", letter="paper envelope", newspaper="paper", carton="cardboard", cutout="cardboard")


OWN = {"clock alarm": 14, "clock large": 4, "clock watch": -6, "door latch": -8, "door lock": -7, "door unlock": -7, "door open": -6, "door creak": -8, "door slam": 5, "door fridge": -3, "door cupboard": -3, "chair creak": -7, "chair sit": -3, "cup stir": -6,
       "keys lock": -5, "keys take": -4, "kettle click": -5, "phone beep": -5, "phone hang": -2, "lift run": -8, "lift doors": -4, "fall small": -6, "fall coin": -8, "hit face": -4, "bell church": 2, "bell school": 4, "bell small": -4, "beam crack": 3, "car idle": -5,
       "car door": 0, "train pass": 6, "bus doors": -4, "paper crumple": 2, "paper tear": 2, "crowd cheer": 4, "crowd laugh": 2, "crowd murmur": -5, "crowd gasp": -2, "fire large": 6, "fire light": -5, "splash large": 5, "splash small": -4, "table bump": 0, "table slide": -4,
       "wind breeze": -6, "thunder far": -8, "explosion far": -10, "bicycle wheel": -8, "engine plane": -5, "comic pop": -2, "comic rise": -3, "comic iris": -3, "paper slide": 2, "cardboard slide": -4, "cardboard squash": -1, "paper storm": 5, "drawer burst": 3, "pencil many": -6, "pencil sharpen": -1,
       "scroll floor": -3, "scroll unroll": -2, "sign pushed": -5, "sign down": -1, "flag wave": -6, "elastic stretch": -6, "cricket one": 4, "spotlight off": -4, "slot shut": -2, "chalk wipe": -5, "workshop saw": -2}          # dB more or less than the rest of the same name


class Unknown(Exception):
    """A name or a word that the kit does not have."""


def known(name):
    return str(name).lower() in NOISES or str(name).lower() in OTHER


def sort(name, how=""):
    """The name and the words of a noise, checked: (name, its own words, words that fit every noise)."""
    name, more = str(name).lower(), ""
    if name not in NOISES and name in OTHER:
        name, _, more = OTHER[name].partition(" ")
    if name not in NOISES:
        like = difflib.get_close_matches(name, [*NOISES, *OTHER], 4, .5)
        raise Unknown(f"there is no sound {name!r}." + (f" Do you mean {', '.join(like)}?" if like else "") + " All names: soundkit.py list")
    groups = NOISES[name]["groups"]
    own = {w for ws in groups.values() for w in ws.split()}
    mine, every = more.split(), []
    for w in re.findall(r"[a-z][a-z-]*", str(how).lower()):
        w = w if w in own else SAME.get(w, w)
        if w in own:
            mine.append(w)
        elif w in EVERY:
            every.append(w)
        elif w not in IDLE and w != name:
            raise Unknown(f"the sound {name!r} does not know the word {w!r}. It knows: {'; '.join(groups.values()) or 'nothing of its own'}. For every sound: {' '.join(EVERY)}")
    said = [w for w in mine if w not in more.split()]          # what was said counts more than what the other name brought along
    mine = said + [w for w in more.split() if not any(w in ws.split() and set(ws.split()) & set(said) for ws in groups.values())]
    return name, mine, every


def blow(name, how="", told=None, own=False):
    """Is this a blow that matters? Then it lies over the voices. "hit": true or false in the row of the sound decides; otherwise a hit, an explosion, something heavy that falls, a window that breaks, if it is not soft or far."""
    if told is not None or own:
        return bool(told)
    name, mine, every = sort(name, how)
    return not {"soft", "far", "light"} & {*mine, *every} and (name in ("hit", "explosion") or name == "fall" and "heavy" in mine + every or name == "break" and "window" in mine)


def weighty(y, moment, number, kit=True, name="", how=""):
    """A blow with weight below 120 Hz and with what flies about after it. A recording keeps what it has."""
    if not kit:
        return y
    r, face = chance("blow", name, number), "face" in str(how).lower().split() or "slap" in f"{name} {how}".lower()
    y = lay(stereo(one(y)), (moment, (.35 if face else .9) * stereo(thump(.95, 105, 46, .04, .13))), (moment + .05, (.05 if face else .3) * stereo(one(grains(r, .8, 200, (.002, .02), 900, 8000, [(0, 1), (.3, .6), (.8, 0)])))))
    y = one(y)
    for drive in (1.3, 2, 3, 4.5):                             # pressed together until it is loud for half a second and not only in one peak, which the ceiling would cut off
        z = np.tanh(drive * y)
        if np.abs(z).max() * db(VOICE + HIT - strong(z, .5)) < db(-2.):
            break
    return z.astype("f4")


_made = {}


def make(name, how="", number=0, sec=None):
    """A noise, ready to be laid under a film: (sound in two columns, its moment in seconds). number: another one gives another one."""
    key = name, how, number, sec
    if key not in _made:
        name, mine, every = sort(name, how)
        card = NOISES[name]
        w = Words(card["groups"], mine, max(.3, float(sec)) if sec and card["lasts"] else None)
        y, moment = card["make"](chance(name, " ".join(sorted(mine)), number), w)
        level, y = card["level"] + sum(OWN.get(f"{name} {k}", 0) for k in w.groups.values()), stereo(y)
        for k, f in ("high", 1.22), ("low", .82), ("heavy", .9), ("light", 1.1):       # a smaller or a larger thing: everything a little faster or slower
            if k in every:
                at = np.arange(0, len(y) - 1, f)
                y, moment = np.stack([np.interp(at, np.arange(len(y)), c) for c in y.T], 1), moment / f
        for k in every:
            gain, lo, hi, hall = EVERY[k]
            level += gain
            y = band(y, lo, hi) if lo or hi else y
            y = echo(y, 1.1, hall, 2200) if hall else y
        y = y * db(VOICE + LOUDEST + level - strong(y))
        if len(_made) > 300:
            _made.pop(next(iter(_made)))
        _made[key] = (y * min(1., .8 / (np.abs(y).max() + 1e-9))).astype("f4"), moment
    return _made[key]
