# 0 What is in a picture

**Guarantees:** nothing is in a picture without a name, and nothing that has a name is left out by a check. **Form:** the rows of the storyboard, and one line in a drawing of your own. **Program:** `cel register FILM`.

A check that has to *find* an arm in a picture misses the one that looks least like an arm. One film went to its director with thirteen bad arms: for two of them the finder had seen nobody there, and that counted as passed. So it goes the other way round. The storyboard says what is there, the drawing says which stroke belongs to whom, and the checks go down that list. The list is the **register**: for each shot who and what is there, who draws it, where it stands, how much of it one really sees, how large, for how long.

**It says what something is and to whom it belongs, never how it has to look.**

## What everything says about itself

| What | It says |
|---|---|
| a person | who, a take or a drawing, where; in `states` posture, both hands, clothes |
| an arm | the stage and the people of the kit say it by themselves. In a drawing of your own: `with c.arm("left", shoulder, elbow, wrist, lies="before"):` and then draw it. `lies`: before or behind the own trunk |
| a neck, a hand | the same: `with c.neck(under_the_skull, pit, seen="behind"):`, `with c.hand("left", "back", ...):`. Hidden: `c.neck(seen="covered")` |
| eyes | `"look": "ben"`. The machine works out where Ben is, also when he is outside the picture |
| a thing | one file, however many shots. `lies` at the top of the storyboard says its spot once, in metres, and it is in every shot that shows this spot (page 2). A shot says what changes: `held`, `worn`, a `path` |
| a place | `place` is the real one, `painting` one view of it. All views from one floor plan (page 5) |
| an effect, a light | what it is, where, from when, and `"because"` |
| something to read | `drawString` in the file of the thing: then it is known that there are letters |

The whole list, with everything that can go wrong and who looks for it: `assets/elements.json`.

**Nothing to ask is not passed.** A check that finds nobody with a neck has not found that the necks are right. So what has no name stays open, and the sentence says what is missing.

## One world

A bus stop with three paintings is **one** place. The floor plan knows each camera, so everybody has a spot in metres that is the same from every side. Whoever stood there stands there after the cut, and after a look at somebody else, until the ledger says why not. One thing is one drawing. One scene is one hour.

This matters most. In the first versions of a film of 22 minutes the faults were movement; when that was repaired, every third fault was something that had changed, moved or gone between two shots, and nobody had noticed because each picture was right.

## Nothing happens by itself

A cup that slides, a window that goes dark, dust, a letter that is suddenly in a hand: who or what did it? One sentence is enough, in the row (`"because": "the wind"`), in `alive` (`"she pulls a letter out of her pocket"`) or in the ledger. Weather needs none.

## What the shot is about

The events in `alive` are a promise: *"she shows him a letter"* means that one sees the letter. For a second at least, not smaller than a coin, not behind her, not below the edge, and when it is read or shown, with letters one can read.

## Something nobody has drawn before

A creature with four arms, a hand that turns into smoke, a room painted by hand: all of it is welcome, and costs one line.

- **Your own figure:** draw what you like, and name each arm. More than two get names of their own: `c.arm("third", ...)`. An arm one does not see: `c.arm("right")`.
- **Your own view of a place:** no number can compare it, so you are asked to lay it beside the others and look.
- **A rule that does not fit your idea:** `"meant": {"elsewhere ben": "he is a ghost"}` in the shot. The sentence stands in the report. About arms, hands and necks it falls when that person is drawn anew.

Refused is only what says nothing about itself. A check that forbids an idea is a fault like any other: tell it (`evals`, below).

## Hints want an answer

Of those thirteen arms eight had been named as a hint, and nobody had looked. So a film is not finished while a hint stands without an answer: `cel line hints FILM` writes the table, *yes* has it repaired, *small* lets it stay, *no* takes it away, each with one sentence.

## Is all this still true?

`cel evals try` puts every kind of fault that a real film had into the example film once, and beside it the same thing told properly. The first has to be stopped, the second has to pass. About a minute, no checker is asked. `cel evals table` shows what can go wrong with what, and who stops it.

**A new fault is found?** First an attempt for it in `scripts/attempts.py`. It gets through: good, now you have seen the hole. Then build what stops it, as far up as it goes: a tool that cannot draw it, a number that refuses it, one narrow question. A rule to remember is no answer: of 14 kinds of fault that were answered with a rule 9 came back, of 14 that a tool made impossible 1.
