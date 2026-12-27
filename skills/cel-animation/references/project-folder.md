# The film's own folder

**The skill knows how, the project knows who.** Who is in the film, how they are built, dressed and painted, and what the client said about them lives in ONE folder of the project, `bible/`. Would the next film need it? Then the skill. Only this one? Then `bible/`.

## The bible comes first

Its first page is read before anything is planned or drawn. It answers four questions: why this is told, and why drawn; which tones it has, each with a name; what drawing does in each of them that a camera could not; what stays the same everywhere, and what it never does.

Name it in `about.json`, `"bible": "BIBLE.md"`, or once for a series in the `line.json` above its films (`guard.md`). Of the folder `bible/` it is `film.md`. From then on the order of every planner and drawer begins with it, and a storyboard is refused until `"from the bible"` at its top says three things in a few words: its `tone`, what `drawing` does here, and what looks `unlike` the scene before. Without a bible nobody asks.

## Begin

1. `scripts/bible.py new production/bible`. Every file says in one line what belongs there. Text in (brackets) is a hint and counts as empty.
2. Fill `film.md` in the first hour: what it is, the look in one sentence, the client's wishes **word for word** with date, who decides.
3. `bible.py new-person NAME` for everybody who speaks or is seen close. `bible.py who mira --bible assets/bible-template` shows a filled card.
4. The body before the drawing: `body.json`, then `bible.py lineup OUT.jpg`. Can you tell them apart by the outline alone?
5. After each yes or no of the client: `bible.py add`, the same minute, with the client's words.

## What is in it

| File | What |
|---|---|
| `film.md` | One page about the film. `always:` lines are printed for every shot, so keep them few |
| `look.json` | Pen, black, shadow, light by the hour, as numbers. How to find them: `look-study.md` |
| `characters/NAME/card.md` | At most 25 lines: who, wants, stands, moves, face, never, wears, sides (always the person's own left) |
| `characters/NAME/body.json` | Sex, age, height, kg, build. The only place with proportions. `{"same as": "ann"}` for a twin. `drawn` holds what is measured in the drawing |
| `characters/NAME/look.json` | Colours, each as [light, shadow], and how many lines the face has |
| `characters/NAME/draw.txt` | Which function draws this person |
| `characters/NAME/good/`, `bad/` | At most 8 and 5 pictures. `notes.csv` says for each what it teaches and who said yes, in `bad/` who said no |
| `places/NAME/` | Card, measures in metres, one picture for each light |
| `things/`, `gestures/` | Only what is special in this film. Everything else is in `natural.py` |
| `voices.csv` | Who has which voice. No keys, no private numbers |
| `faults/` | The film's own cases: `faults.py before "..." lib=bible/faults` |

Different clothes: `wears in ballroom, garden night: ...`. `shot` picks the line whose place, or place and light, is in the question.

## Use

- **A fresh artist gets one answer, not ten pages:** `bible.py shot "Ann, Bo; kitchen; night; she pours tea"`. At most 60 lines: people, place, light, colours already changed for the hour, the pictures to open.
- `bible.py check PICTURE NAME --light night` compares a drawing with the numbers: colours, step to the shadow, pen, black, with `--pose` also the body. It sees no bad drawing: lay it beside a good one.
- `bible.py lint` before every hand-in of a new person.
- The programs find the folder from the file they work on upwards. Another one: `--bible FOLDER`.
- The 3D stage reads `characters/*/body.json` by itself.

## Rules that keep it useful

1. **One truth, one place.** `lint` finds a height that stands in a card and in `body.json`.
2. **Client's words before yours,** with their mistakes.
3. **What nobody knows stays out.** A guess becomes the design.
4. **Full means choose:** take out the picture that teaches least.
5. **A yes belongs to one picture**, not to the person. A costume that got one goes under `things/`.
6. **Test it with a stranger:** could somebody draw this person with nothing but the answer of `shot`?
7. What the client calls bad never goes into `good/`, not even the original.
8. The folder is as private as the film.
