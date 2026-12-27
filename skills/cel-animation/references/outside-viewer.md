# An outside viewer who can hear

Read before the first film with sound goes to a client. A model that watches movie files knows nothing about yours, and it hears.

**What it is worth.** Asked about a finished film in 28 pieces, most of its remarks about the picture were wrong: it sees about one picture a second. Its remarks about the sound were right (`references/sound.md`). Asked blind about half a minute of another film it made 12: 5 were real faults, one of which three other viewers had missed; 2 were wrong.

## Nobody has to remember it

`FILM/about.json`: `"watch": {"who": "gemini", "yes": "who allowed it, and when"}`. From then on the line lets it watch every complete print by itself, blind and with its sound (`scripts/watch.py`), and its remarks wait for your verdict beside those of the other viewers. `"watch": "no, and why"` if nobody outside may see the film. Without either the line asks once.
**A series says it once:** `"about": {"watch": ..., "ears": ...}` in the `line.json` of a folder above its films. The film's own word goes first; the report says whose yes it was and in which file. The rest is for asking by hand.

## Before anything is sent

**Pieces of the film leave the computer,** with picture and sound. Ask the client which company may have them. `outside.py` sends nothing until you write `--send`.

## In four commands

| `python scripts/outside.py ...` | Does |
|---|---|
| `FILM.mp4 SHOTS.csv --out FOLDER` | cuts the film at its shot borders into pieces of about half a minute, each in a folder of its own with a `prompt.txt`. Without a list it finds the cuts |
| `ask FOLDER` | says what would go to whom. With `--send` it asks: the first critic in `critics.json` that is on and has `clip` among its views (`references/critics.md`) |
| `page FOLDER` | all answers on one page, `outside.html`, sorted by second |
| `ab A.mp4 B.mp4 SHOTS.csv --out FOLDER` | two versions of the same length: every piece twice, the order swapped. Then `ask` and `page` |

**Nobody in `critics.json` can watch?** Give film and `prompt.txt` of each folder to a model that can, a new conversation for each, and save its answer beside them as `answer.txt`. Then `page`.

Pieces: in a long film it forgets the seconds. Folders: it must not see the others, your notes or the names of versions.

## How to read the answers

1. **Sound: believe it.** Then measure where it comes from, with `night.py hear FILM`, and repair the cause for the whole film, not for that second.
2. **Picture: check every remark by looking,** at the place itself, drawing by drawing.
3. **"Frozen" counts only if the meter on the page agrees.**
4. **Two versions: ask twice, the order swapped.** It chose the file called "a" six times out of eight. Only what it says in both orders counts.
5. No remark is no praise. Taste stays with people.

## Narrow questions for the ear

`line.py round` also asks who speaks, where, what the voice wants (`"wants": "threaten"` in the row of the line; the words: `scripts/gates/wants.py`), and which of two takes (`sounds/takes/`) is clearer. It sends them only after the same yes under `"ears"`. Otherwise a person answers on `out/line/ask/listen.html`: `cards.py listened FILM listened.json`.

**Does it hear?** Models often get only a transcript. So every sound begins with a signal; only an answer that names it counts.

## Order

First `night.py hear` until every LOOK has an answer, then the outside viewer, then the client.
