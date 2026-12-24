# An outside viewer who can hear

Read before the first film with sound goes to a client. A model that can watch a movie file knows nothing about your film, and it hears. You do not.

**What it is worth.** In December 2026 one watched and heard a finished film in 28 pieces. Most of its remarks about the picture were wrong: it sees about one picture a second. Its remarks about the sound were right, and the numbers explained why (`references/sound.md`).

## Before anything is sent

**Pieces of the film leave the computer,** with picture and sound, whether a program sends them or you put them into an app by hand. Ask the client which company may have them. `outside.py` sends nothing until you write `--send`.

## In four commands

| `python scripts/outside.py ...` | Does |
|---|---|
| `FILM.mp4 SHOTS.csv --out FOLDER` | cuts the film at its shot borders into pieces of about half a minute, each in a folder of its own with a `prompt.txt`. Without a list it looks for the cuts |
| `ask FOLDER` | says what would go to whom. With `--send` it asks: the first critic in `critics.json` that is on and has `clip` among its views (`references/critics.md`). Call it again for what is missing |
| `page FOLDER` | all answers on one page, `outside.html`, sorted by second, with a link to the place |
| `ab A.mp4 B.mp4 SHOTS.csv --out FOLDER` | two versions of the same length: every piece twice, with the order swapped. Then `ask` and `page` as above |

**Nobody in `critics.json` can watch?** Give the film and `prompt.txt` of each folder to a model that can, a new conversation for each piece, and save its answer beside them as `answer.txt`. Then `page`.

Why pieces: in a long film it forgets the seconds. Why a folder for each: it must not see the other pieces, your notes or the names of versions. The prompt asks for picture and sound apart, and a remark without a second is left out.

## How to read the answers

1. **Sound: believe it.** Then measure where it comes from, with `night.py hear FILM`, and repair the cause for the whole film, not for that second.
2. **Picture: check every remark by looking,** at the place itself, drawing by drawing. Do not send an artist to work on an unchecked one.
3. **"Frozen" counts only if the meter agrees.** The page says so beside each such remark.
4. **Two versions: ask twice, with the order swapped.** It chose the file called "a" six times out of eight. Only what it says in both orders counts. The page does this and tells how often it chose "a".
5. No remark is no praise. Taste, story and whether a joke works stay with people.

## Narrow questions for the ear

`line.py round` also asks who speaks, where, what the voice wants (`"wants": "threaten"` in the row of the line; the words: `scripts/gates/wants.py`), and which of two takes is clearer (the others lie in `sounds/takes/`). It sends them only if `about.json` says `"ears": {"who": "gemini", "yes": "who allowed it, and when"}`. Otherwise a person answers on `out/line/ask/listen.html`: `cards.py listened FILM listened.json`.

**Does it hear?** Models often get a transcript and do not say so. So every sound begins with a signal, and only an answer that names it counts.

## Order

First `night.py hear` until every LOOK has an answer, then the outside viewer, then the client. A remark that comes back in many pieces is one fault of the mix.
