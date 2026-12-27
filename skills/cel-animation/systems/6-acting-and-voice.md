# 6 Acting and voice

**Guarantees:** one sees who wants what, the listener hears, and lips and sounds fit. **Form:** the words of the face, `changes`, `lines` and `sounds` in the storyboard. **Program:** the film machine plays them; `night.py hear` measures the sound; `filmcheck.py accents` finds the stressed picture of a line.

## Three questions for every scene

1. What does this person **want** right now, and what do they **do** to get it? "Sad" is no answer. "Hides the letter" is one.
2. What do they see or hear that **changes** something? That is the moment. It becomes a beat of the storyboard.
3. Who listens, and when does it hurt them? Show the listener then.

Give talking people something to do.

## One change at a time

The drawing stands. Then one thing changes, for a reason, and rests again. The smallest that tells it is right:

| Size | How |
|---|---|
| eyes, brows, a smile | `changes` in the row of the person, one drawing between, on twos |
| the head up to 10 degrees | `turn`, `nod` |
| anything that needs shoulders or hands | a chart (page 4) |
| the body of whoever talks or listens | `"lives": true` in the row of the person |

Order: eyes, two pictures later the head, then the chest, then the hand. A change begins 6 to 8 pictures before the stressed word and is there ON the word. The listener's face changes just after the word that hurts (`"hears"`: after the loudest).

Hold the end. A reaction needs 24 pictures to be read, and a face that has just understood something needs no gesture.

**Held is not frozen.** `lives` draws a held drawing anew on a body that breathes, thinks before a sentence, nods with the stress and answers what it hears. `board.py film` sets it by itself. Moods, cost, limits: `references/acting.md`, "Held people".

![One thing changes: mouth, eyes, lids, brow](pictures/6-one-thing-changes.jpg)

## Faces

**Whoever is seen large has a mood from the first picture on (`"face"`), and it changes when something happens (`"changes"`).** Charts draw neutral faces.

`mouth`, `smile`, `lids`, `squint`, `brow`, `look`, `turn`, `nod`, `listen`: values in `scripts/night/Night.md`, "A face"; all faces together: `scripts/expressions.py` (`references/voices.md`). Thick brows and a bent head look angry: `"brow": "worried"`, or lift the head. Both eyes look at one thing, where the picture says it is. The program blinks every 3 to 6 seconds. Turn speakers a little to us.

## Voices

1. **Recording first, drawing after it.** Time belongs to the voices. Direct, choose and cut the lines (`references/voices.md`), plan with their lengths; a finished storyboard moves with `scripts/boardtime.py`.
2. No recording yet? A line without a file gets a mumbling voice. On a Mac `say -v NAME -o line.aiff "Text"` speaks the words.
3. **A narrator** is a line whose `who` is nobody in the scene. It may run over cuts. Cover the sentence: if the picture misses nothing, it goes.
4. Whose voices, may a paid service be used? Ask the client. Never clone a voice without consent.
5. In the storyboard: `"lines": [{"who": "ann", "first": 160, "stop": 208, "text": "Was that the last one?", "file": "ann-1.wav"}]`. Mouths follow the recording in `sounds/`.
6. **The voice belongs to the body one sees:** its age, its size, no telephone sound for somebody in the picture. Words in CAPITALS in a sentence with "!" are shouted.

## Sound

Noises, rooms and music are made by code. Your own recording with the same name in `sounds/` goes first.

| What | Where | How it is written |
|---|---|---|
| A noise | `sounds` of the scene | `{"sound": "door", "how": "shut, heavy", "at": 36}`. `at`: the picture of the contact; for what passes, the nearest; for what rubs, the beginning. `"at": "feet of ann"` for steps, `"touch of jump-2"` for a clip's moment, or a list. What lasts gets `"for": 60` |
| The tone of a place | from the name of the painting, or `about.json` | `"rooms": {"stop": "street night"}`. Without, pauses are dead |
| A blow | `sounds` | `hit`, `explosion` and the like lie over the voices; others: `"hit": true` |
| Distance | from the size of the head | off: `"near": true` in the line. Never echo on a voice |
| Music | `music` of the scene | `{"music": "sad", "from": 330, "to": 560, "hits": [410], "leave": "ring"}`. A strong beat falls on each hit, the last chord on `to`. `[410, "warm"]` changes the mood there, `[410, "hush"]` silences it |

`scripts/night/soundkit.py list` has all words. `soundkit.py film FILM` mixes without printing, draws every sound over its picture and names noises that others drown. **`night.py hear FILM`** names dead pauses, weak blows, and what one sees and does not hear. `loud` is 1 as usual; 0.5 is half.

You decide:

- **Each noise needs a cause that one sees** or that somebody in the picture hears.
- A hit sounds ON the picture of the contact. A sound may begin before the cut that shows its source.
- Silence before the most important line.
- Music: two or three pieces in five minutes. It comes on an action or after a line, leaves on a look, and stops at the largest shock.

**This kit was only measured.** A person must listen once, or a model that can: `references/outside-viewer.md`.

## What you must look at yourself

- Sound off: is the scene understood? Then only the words, no picture: does the picture add something?
- Whoever speaks takes the most important word with the head, and a hand if it is up, never with the shoulders. Then rest. `night.py alive` names who stands still, `living.py` who shimmies.
- Every close-up of a talking person, drawing by drawing: is the mouth shut at m, b, p, and does anything besides the mouth live?
- The listeners: do they do something else than wait?

Longer: `references/acting.md`, `references/sound.md`, `references/more-sound.md`, `references/natural-poses.md`.
