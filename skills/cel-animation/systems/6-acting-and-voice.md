# 6 Acting and voice

**Guarantees:** one sees who wants what, the listener hears, and lips and sounds fit. **Form:** the words of the face, `changes`, `lines` and `sounds` in the storyboard. **Program:** the film machine plays them; `filmcheck.py accents` finds the stressed picture of a line.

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

**Held is not frozen.** `"lives": true`, or `{"mood": "tired", "beats": [[96, "swallow"]]}`, draws a held drawing anew on a body that breathes, thinks before a sentence, nods with the stress and answers what it hears. Everybody who talks or listens gets it. Example: `assets/example-film/talk.json`; words: `scripts/night/alive.py`.

![One thing changes: mouth, eyes, lids, brow](pictures/6-one-thing-changes.jpg)

## Faces

`mouth`, `smile`, `lids`, `squint`, `brow`, `look`, `turn`, `nod`, `listen`: the values stand in `scripts/night/Night.md`, "A face". Mix them. Thick brows and a bent head look angry: add `"brow": "worried"` or lift the head. Both eyes look at the same thing, where the picture says it is. The program blinks every 3 to 6 seconds, and when eyes turn away. Turn a speaker at least a little to us: in a full profile the open mouth stays inside the outline. Many scenes: `scripts/faces.py` keeps all faces in one place (`references/voices.md`).

## Voices

1. **Recording first, drawing after it.** Time belongs to the voices. Direct, choose and cut the lines (`references/voices.md`), plan with their lengths; a finished storyboard moves with `scripts/boardtime.py`.
2. No recording yet? A line without a file gets a mumbling voice of about the right length. On a Mac `say -v NAME -o line.aiff "Text"` gives a scratch voice with words.
3. **A narrator** is a line whose `who` is nobody in the scene. It may run over cuts. Show what the voice does not say.
4. Whose voices, may a paid service be used? Ask the client. Never clone a voice without consent.
5. In the storyboard: `"lines": [{"who": "ann", "first": 160, "stop": 208, "text": "Was that the last one?", "file": "ann-1.wav"}]`. Mouths follow the recording in `sounds/`.
6. **The voice belongs to the body one sees:** its age, its size, no telephone sound for somebody in the picture. Words in CAPITALS in a sentence with "!" are shouted.

## Sound

The film machine makes noises, rooms and music by code. Your own recording with the same name in `sounds/` goes first.

| What | Where | How it is written |
|---|---|---|
| A noise | `sounds` of the scene | `{"sound": "door", "how": "shut, heavy", "at": 36}`. `at`: the picture of the contact; for what passes, the nearest; for what rubs, the beginning. `"at": "feet of ann"` for steps: the program knows when they land. A list also works. What lasts gets `"for": 60` |
| The tone of a place | `about.json` | `"rooms": {"kitchen": "kitchen", "stop": "street night"}`, for every painting. It fades over the cut and gives noises their echo |
| Music | `music` of the scene | `{"music": "sad", "from": 330, "to": 560, "hits": [410], "leave": "ring"}`. A strong beat falls on each hit, the last chord on `to`. `[410, "warm"]` changes the mood there, `[410, "hush"]` silences it |

`scripts/night/soundkit.py list` has all words. `soundkit.py film FILM` mixes without printing, draws every sound over its picture and names the noises nobody hears. The machine puts the voices first and the film at -20 LUFS. `loud` is usually 1, for voices too; 0.5 is half.

You decide:

- **Each noise needs a cause that one sees** or that somebody in the picture hears.
- A hit sounds ON the picture of the contact. The chart knows it. A sound may begin before the cut that shows its source.
- Silence before the most important line. The largest shock stops the music.
- Music not under everything: two or three pieces in five minutes. It comes on an action or after a line, and leaves on a look.

**Nobody has heard this kit, it was only measured.** A person must listen once.

## What you must look at yourself

- Sound off: is the scene understood? Then only the words, no picture: does the picture add something?
- Whoever speaks moves with head, shoulders and hand on the most important word, and then rests. `night.py alive` names everybody with fewer than 8 new drawings a second. No fidgeting: every gesture wants something.
- Every close-up of a talking person, drawing by drawing: is the mouth shut at m, b, p, and does anything besides the mouth live?
- The listeners: do they do something else than wait?

You cannot hear. Measure (`scripts/filmcheck.py movie`), and say in the report that nobody has listened.

Longer: `references/acting.md`, `references/sound.md`; body language from recordings: `references/natural-poses.md`.
