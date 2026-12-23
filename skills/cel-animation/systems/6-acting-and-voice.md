# 6 Acting and voice

**Guarantees:** one sees who wants what, the listener hears, and lips and sounds fit. **Form:** the words of the face, `changes`, `lines` and `sounds` in the storyboard. **Program:** the film machine plays them; `filmcheck.py accents` finds the stressed picture of a line.

## Three questions for every scene

1. What does this person **want** right now, and what do they **do** to get it? "Sad" is no answer. "Hides the letter" is one.
2. What do they see or hear that **changes** something? That is the moment. It becomes a beat of the storyboard.
3. Who listens, and when does it hurt them? Show the listener then.

Give talking people something to do: a table that is laid, a bus that does not come.

## One change at a time

The drawing stands. Then one thing changes, for a reason, and rests again. The smallest change that tells it is the right one:

| Size | How |
|---|---|
| eyes, brows, a smile | `changes` in the row of the person, one drawing between, on twos |
| the head up to 10 degrees | `turn`, `nod` |
| anything that needs shoulders or hands | a chart (page 4) |

Order: eyes, two pictures later the head, then the chest, then the hand. A change begins 6 to 8 pictures before the stressed word and is there ON the word. The listener's face changes shortly after the word that hurts: frame `"hears"`.

Hold the end. A reaction needs 24 pictures to be read, and a face that has just understood something needs no movement at all.

![One thing changes: mouth, eyes, lids, brow](pictures/6-one-thing-changes.jpg)

## Faces

`mouth`, `smile`, `lids`, `squint`, `brow`, `look`, `turn`, `nod`, `listen`: the values stand in `scripts/night/Night.md`, "A face". Mix them. Thick brows and a bent head look angry: give such a face `"brow": "worried"` or lift the head. One person's anger is a smile with hard brows. Both eyes look at the same thing, and that thing is where the picture says it is. People blink every 3 to 6 seconds, and when they turn their eyes away. The program does it. Turn a speaker at least a little to us: in a full profile the open mouth stays inside the outline.

## Voices

1. **Recording first, drawing after it.** Time belongs to the voices. Write the lines, record or make them, put the files into `sounds/`, and plan the storyboard with their real lengths.
2. No recording yet? A line without a file gets a mumbling voice of about the right length. Good enough for the timing, never for delivery. On a Mac `say -v NAME -o line.aiff "Text"` gives a scratch voice with words.
3. **A narrator** is a line whose `who` is nobody in the scene. It may run over a cut. Show what the voice does not say.
4. Whose voices, may a paid service be used? Ask the client. Never clone a voice without consent.
5. In the storyboard: `"lines": [{"who": "ann", "first": 160, "stop": 208, "text": "Was that the last one?", "file": "ann-1.wav"}]`. Mouths follow the recording.
6. Short lines. Read the scene without the words: is it still clear?

## Sound

The film machine makes noises, rooms and music by code, from words in the storyboard. Your own recording with the same name in `sounds/` goes first.

| What | Where | How it is written |
|---|---|---|
| A noise | `sounds` of the scene | `{"sound": "door", "how": "shut, heavy", "at": 36}`. `at`: the picture of the contact; for what passes, the nearest; for what rubs, the beginning. `"at": "feet of ann"` for steps: the program knows when they land. A list also works. What lasts gets `"for": 60` |
| The tone of a place | `about.json` | `"rooms": {"kitchen": "kitchen", "stop": "street night"}`, for every painting. It fades over the cut and gives noises their echo |
| Music | `music` of the scene | `{"music": "sad", "from": 330, "to": 560, "hits": [410], "leave": "ring"}`. A strong beat falls on each hit, the last chord on `to`. `[410, "warm"]` changes the mood there, `[410, "hush"]` silences it |

`scripts/night/soundkit.py list` says all names and words. `soundkit.py film FILM` mixes without printing and draws every sound over its picture. By itself the machine puts the voices first and the film at -20 LUFS. `loud` is 1 as usual, for voices too; 0.5 is half.

You decide:

- **Each noise needs a cause that one sees** or that somebody in the picture hears. Steps, one door, one cup and the room are often enough.
- A hit sounds ON the picture of the contact. The chart knows it. A sound may begin before the cut that shows its source.
- Silence before the most important line is a sound too. The largest shock stops the music.
- Music not under everything: two or three pieces in five minutes. It comes after a line or on an action, and leaves on a look.

**Nobody has heard this kit, it was only measured.** A person must listen once: first music, crowds, animals, breath.

## What you must look at yourself

- Sound off: is the scene understood? Then only the words, no picture: does the picture add something?
- Whoever speaks moves with head, shoulders and hand on the most important word, and then rests. A mouth alone, in a frozen head, for more than 3.5 seconds: `check` says `mouth`, and `body` when nobody's body moves for four. But no fidgeting either: in professional talk half of the time may stand still.
- Every close-up of a talking person, drawing by drawing: is the mouth shut at m, b, p, and does anything besides the mouth live?
- The listeners in every two-shot: do they do something else than wait?

You cannot hear. Measure (`scripts/filmcheck.py movie`), and say in the report that nobody has listened.

Longer: `references/acting.md`, `references/sound.md`; body language from recordings: `references/natural-poses.md`.
