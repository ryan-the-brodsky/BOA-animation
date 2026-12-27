# Critics of several makers, within your budget

Read before the first hand-in is judged, and when the client asks what checking may cost.

Contents: [In five commands](#in-five-commands) · [The kind of picture decides](#the-kind-of-picture-decides) · [Budgets](#budgets) · [The second look](#the-second-look) · [When a critic refuses](#when-a-critic-refuses) · [What no critic finds](#what-no-critic-finds) · [How each model does](#how-each-model-does)

For a finished film take `cel viewers` first (`references/line.md`): it is simpler, asks no list and needs one maker only. Critics are for hand-ins, for grades, and for a second maker.

I never let one model judge alone, least of all the one that drew. Two of the same make walk past the same things.

## In five commands

| `python scripts/reading.py critics ...` | Does |
|---|---|
| `init` | writes `critics.json` into the project: who may look, how they are called, budgets. Critics found on this computer are on |
| `check` | asks each one a tiny question with a picture. Who does not see it is switched off |
| `plan CLIP.mp4 --out FOLDER --budget medium` | makes the pictures and says who looks at what, calls, tokens, minutes. Sends nothing |
| `run FOLDER` | asks all makers at the same time. For sub-agents of your session it writes the page and says what to start. Call it again until it says "done" |
| `report FOLDER` | equal findings once, with who said them: `artist.csv`, and `refuted.csv` for you |

- **On means that pictures leave the house.** Ask the client which companies may see them, before the first run.
- **No keys in files.** The settings name an environment variable, never what is in it. The tool stops when it sees something like a key.
- Any program can be a critic: `own-program` in the settings shows how.

## The kind of picture decides

More than the make does. Measured on 22 December 2026: 37 scenes, 84 known faults. **Provisional:** one marker, and the judges are not through. Found of 100:

| Who looks at what | The client's own complaints | What everybody sees | What one sees when it stops |
|---|---|---|---|
| nine small drawings and the largest steps | 53 to 56 | 48 to 51 | 27 to 28 |
| one large drawing and its halves | 45 | 32 | 52 |
| the clip, by a model that reads video | 60 | 43 | 35 |
| pairs across the cuts | 13 to 17 | 25 to 30 | 17 to 18 |
| large + clip | 71 | 59 | 68 |
| large + clip + cuts | 76 | 75 | 75 |
| all four | 79 | 82 | 78 |

Nobody alone is above 60. All further viewers together added one fault. Clip and small drawings find stiff bodies, the large drawing finds arms and hands, only the cuts find what changes across a cut.
The questions were written after the client had complained: the first column says that old faults stay caught, not that new ones are found.

## Budgets

| Budget | Looks at | Second look | Take it for |
|---|---|---|---|
| small | large drawing and clip, one critic | no | a first version, a small repair |
| **medium** (my default) | large, clip, cuts, at least two makers if you have them | from grade 2 on | every hand-in |
| large | the same and the nine | from grade 2 on | faces and hands that carry the story, the last round |
| own | what you write into the settings, or `--views large,strip` | as you like | |

If nobody can watch a clip, the nine take its place. `extremes` (first, last and the two most different drawings, for stance, neck and gesture) is new and not measured.
**Time:** about 11 scenes took Codex 5 minutes and Gemini 4. A Claude sub-agent that opened every picture by itself took 38. So sub-agents get few scenes, open all pictures at once, and write one table at the end.
**Tokens:** Codex used 6,000 to 8,000 for each scene and kind of picture. A first version brings about 11 findings of grade 2 or 3 for each scene, so the second look can cost more than the first. `"second_look": 3` tests only the worst.

## The second look

Every finding from grade 2 on goes to a critic of another maker, who sees the enlarged drawing, the cut or the movement, and tries to refute it. Why: a false alarm costs an artist an hour and can spoil a good drawing. With one maker only, a fresh critic does it.
What stands goes to the artist. What is refuted goes to you: read those of grade 3 yourself, because the second look can be wrong as well.

## When a critic refuses

In the middle of an afternoon one maker's quota was empty: error 429, "Resets in 3h21m". So:

- Nobody is asked twice. The time of the reset is noted in `critics.json` and shown, and until then no plan counts on that critic.
- Its work goes to the next critic in `who`, for the **same kind of picture**. Another kind is another check.
- Is there nobody, the report begins with `NOBODY LOOKED AT: clip ...` and the scenes. Do not call such a hand-in checked. Close the gap with `run FOLDER --gaps` when the quota is back, or with `--instead gemini=codex`: then the nine stand in for the clip.

## What no critic finds

Measure it: heights at a table, the same chair and the same distance across a cut, length of the arms (`assets/kit/elbows.py`), slow glides (`filmcheck.py stiff`), lines and shadows beside the approved sheet (`scripts/lookcheck.py`).
And ask precisely. No reader reported a body that rose like a lift until the page asked what had pushed it. Then all five who saw movement did.

## How each model does

From the same measurement, with the pages of this skill:

| Model | Strong at | Typical false alarm or weakness |
|---|---|---|
| Codex (GPT-6.3 Astra) | large drawing: arms and hands | five or six remarks for each drawing; a fault on one of four clean scenes |
| Gemini Hydrogen | clips: stiff bodies, dead listeners | one or two remarks on every clean clip; its quota ends suddenly |
| Gemini Neon | about the same as Hydrogen | the same |
| Claude Opus | nine drawings, cuts | slow if it opens pictures one by one |

**Sound, and a viewer who knows nothing:** `references/outside-viewer.md`.

**Who gives marks, or says which of two pictures is better,** is somebody else's question: `"judge"` in the settings names them in their order, and `blind.py` and `rank.py` ask them. Before the marks of a new one count he sits an exam on pairs whose answer is known. In ours Claude Opus had 18 of 18 right and swung by 4 to 5 marks, half of what Codex did, so five looks of his are worth twelve; Claude Sonnet and Gemini had 14 of 18, and Gemini swung by 14 to 17. He is harder on us than Codex: compare one judge only with himself.
**Try yours** as finders of faults: `assets/critics-exam/` has 15 of our teaching pictures, 12 with one planted fault and 3 clean. `critics exam FOLDER`, `critics run FOLDER`, `critics mark FOLDER`.
