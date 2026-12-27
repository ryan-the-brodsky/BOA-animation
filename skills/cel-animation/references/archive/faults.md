# Faults: ask the library, and the few rules behind all of them

> **Archive.** This was an older way of working, kept for its cases and reasons. Now in force: the seven pages in systems/, and scripts/faults.py for single cases. Where the two differ, the systems pages win.

Every fault we have met has a card: how it looks, when it happens, why, what to do instead, a question for a stranger, the check that finds it, and for some a picture, bad beside good.
**Do not open the folder of cards.** Ask one question and get the few cards that fit.

Contents: [which question when](#which-question-when) · [what holds for nearly all faults](#what-holds-for-nearly-all-faults) · [would a person do that?](#would-a-person-do-that) · [from a complaint to a repair](#from-a-complaint-to-a-repair) · [a fault that has no card](#a-fault-that-has-no-card) · [how good is a reader?](#how-good-is-a-reader)

## Which question when

| You are about to ... | Ask |
|---|---|
| draw an action | `python scripts/faults.py before "she takes the glass from his hand"`: what usually goes wrong with this, and what to do. Describe the action in plain words, one action at a time |
| name something odd | `python scripts/faults.py find "her hand looks like a paw"`: the client's own words are good ones |
| repair it | `python scripts/faults.py show hand-paw`: the whole card. Open its picture if the words are not enough |
| write a brief | `before` for each action in the shot. Put the "do" of the two or three cards that matter into the brief, not the names of the cards |
| hand pictures to a reader | `python scripts/reading.py CLIP.mp4 --out FOLDER` makes them, with the pages. For questions about one kind of fault: `python scripts/faults.py ask hands bodies`: questions that a stranger can answer from the picture. Every "no" is a fault |
| look around | `python scripts/faults.py list`, then `list hands` |

**Ask short and plain.** Say what is wrong and leave the story out: "chin at the edge of the table" finds its card, a sentence with the names of all things in the room may not. The answer has up to six cards, and the right one is not always the first. Nothing fits? Say it in other words, or read the names of one group.

Paper puppets, sliding bodies, dead listeners: group `bodies`. Arms and hands: groups `hands` and `arms`, and the page `arms-and-hands.md` for the way they are built.

## What holds for nearly all faults

Most cards are one of these rules, broken in one more way.

1. **The whole arm first, crop last.** Collar, shoulder, sleeve, elbow, forearm, cuff, hand. Whoever draws only the hand knows whose it is. Nobody else does.
2. **Thumb and hand are one outline,** and the hand takes the form of what it touches. The thumb is on the other side of the thing. In the same way arm, shoulder and chest are one body: one outline, no line from the shoulder to the armpit, folds and shadow run across.
3. **The body carries the movement.** Whatever gets higher, lower, nearer or turns is pushed by something: feet, knees, hips, a hand. Shifting, turning or scaling a finished figure is the fault itself, also when it starts and ends softly. What a movement needs:
   - *a cause:* the push;
   - *an order:* eyes, head, shoulders, chest, hips and arms, or the other way round, but never all at once. Each part comes a drawing or two after the one that pulls it;
   - *changing shapes:* every drawing has another outline. The back curves, folds press together on one side and open on the other, a knee bends, a shoulder rises, collar and tie are late;
   - *steps,* whenever somebody changes place, also when only the chest is in the picture;
   - *a beginning and an end:* something small the other way before it, a settle after it.
   In the kit: `rise`, `curve`, `shrug`, `feet`, `knee`. Whoever gets up, pushes, laughs or takes fright: see `bends@0` (`arms-and-hands.md`). Whoever leans, reaches or sits down is posed in 3D first (`bodies-in-3d.md`).
   A body that sits still and talks is no fault. A body that travels as one piece always is.
4. **In every drawing somebody holds the thing.** Hands meet before they let go. The thing takes its place from the hand, and its size belongs to the thing, not to the shot.
5. **The first and the last drawing are where it breaks.** The held pose is right, because everybody looks at it. Look at the way there, at the way back, and at the drawing after it.
6. **A change needs a drawing in between:** a turn, a hand on the table, an arm that comes down. If it is there and one drawing later it is not, somebody took it away, or it is a fault.
7. **The order of painting follows the pose.** What is nearer is painted later. When the pose changes, say the order aloud again.
8. **One place for one truth.** One plan for the room, one function for each thing, one table of light, rings and nails kept with the character. Nearly all faults across a cut come from something that was typed twice.
9. **The other one answers.** Whoever is touched, pushed or told something shows it.
10. **Chance belongs to the thing, not to the frame.** A held drawing is the same pixel for pixel.
11. **Repair the shared part once.** A fault in the hand library or in the arm function is in every shot, and that is why it looks normal. One repair of a sharp elbow cured 26 shots.
12. **The smallest change repairs best.** A third new idea makes it worse. After three tries leave the gesture out.

## Would a person do that?

Readers who had been asked "whose hand is it?" and "does the movement start softly?" passed a woman who sat behind her desk like a child and shot up in one piece. Asked "would a real person do that?", three of three fresh readers put her first, on the same pictures. The eyes were never the problem, the question was. (In a later test 13 readers saw drawings of such a shot, were not asked about movement, and none reported the jump. So `scripts/reading.py` shows the largest steps as pairs and makes the reader answer for each: what moved, how far, what pushed it?) So for every person in every shot:

1. **Sit there yourself.** Would a grown person of this build sit, stand or lean like that? The edge of a desk is just under the elbow and a hand's breadth below the breastbone, an office chair ends at the shoulder blades, a sofa seat is as high as the knee.
2. **What carries the movement?** What pushes, and which shapes change?
3. **Why does it move?** Would a viewer understand the reason at this moment?
4. **Name the gesture:** handshake, pat, push, wave? Then do it yourself, step by step: which arm, which side of the hand, where is the thumb? Does the hand really touch or hold what it should?
5. **One hand, one shape.** No line across the root of the thumb, no hand glued to a cuff.
6. **Across the cut:** same pose, same hands in use, same height against the table and the neighbour, same things?

No excuse counts: not "it is better than before", not "it is the style", not "it is surely intended", not "the curve is good", not "it is quick".

## From a complaint to a repair

1. Take the words of the complaint as they are: `find "..."`. If no card fits, use other words for what you see, not for what you think the reason is.
2. `show` the card, and look at the place large, on every second frame, from before the movement until after it.
3. Is the note right? Do the gesture yourself, or look at the design. A wrong correction has spoiled a right drawing (`show check-wrong-correction`).
4. Repair it with the smallest change, in the shared part if it sits there.
5. Look at the same place again, at both neighbours, and at the first and last drawings.
6. Run the check that the card names over the **whole** film. The client names two places, and there are twenty.
7. "It is meant like that" needs a second person who agrees. For a figure that travels as one stiff piece only the client can say so.

## A fault that has no card

Keep the cases of your own film in a private library beside the film, never in this skill:

`python scripts/faults.py add lib=DIR FILM 2204-2216 body-lift "head, hand and clipboard rise together" "lean forward, push, then rise" by=client`

`find` and `show` look there too when you add `lib=DIR`. `stats lib=DIR` says which kinds only the client has found. These are the blind spots of your checks, so they come first.

A new KIND gets a card of its own: `assets/faults/cards/ID.md`, in the form of the others (`show hand-paw` is a good example). Put in `words:` what somebody would say who does not know the name. A better picture is `assets/faults/pictures/ID.jpg`, bad on the left with a red corner, good on the right with a green one. Its place among the worst of its group is in `cards/_order.txt`. Write no names, pictures or words from anybody's film. A card is good when a stranger answers its question about the OLD picture with "no". "We know it now" does not count. `scripts/selftest_faults.py` says whether its form is right. (`add`, `exam` and the self test need numpy, opencv and ffmpeg, like `filmcheck.py`. The questions need nothing but Python.)

## How good is a reader?

`python scripts/faults.py exam OUTDIR group=hands n=20` mixes known faults with faultless pictures and keeps the key apart. Give the folder to the reader, then `mark` says what they found, what they missed and how often they cried wolf. Do it before you trust a new reader, a new model or a new page of questions.
