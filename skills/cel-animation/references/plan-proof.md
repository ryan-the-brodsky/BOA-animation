# Before anything is drawn: a person decides

Read when a person wants to see and decide before the drawings, when a movement is fast, large or important, or when nobody is there to look and an outside viewer shall do it.

First the story, then the movements. Both open as a page on this computer. Start it in the background, give the person the address it prints, and go on with something else: **nothing ever waits for an answer.** Every answer is saved at once, and "I am done" ends the program and prints the answers as orders.

## The story as cards

```
FILM/cel story desk FILM [SCENE ...]             the cards on this computer
FILM/cel story page FILM                         the same for a phone: publish the folder FILM/story where only they can see it
FILM/cel story say FILM 103 change "words"       what somebody has said in the chat, or sent back from the phone (good, change, out, or - for a note)
FILM/cel story decided FILM                      what was decided, as orders
```

As soon as there are storyboards, every shot has a card: a picture, what happens, who speaks, why we look there, and under it "Good", "Change it", "Leave it out" and a note. The picture is what the film machine shows today, first grey figures, later the drawings. Once the film is printed, each card plays its shot.

"Change it" needs nothing more from you: the next `cel line round` gives the wish to the planner in the client's own words (gate `client`). When the storyboard of the shot has changed, the wish counts as answered, and the card shows what was wanted.

Ask early and rarely: all scenes in one go, before the first movement is planned.

## Then the movements

Three drawings for a fall look fine in a chart. On the screen they are a slide show. The proof shows it in ten seconds and costs no drawing: the grey body of the later drawings, with its joints, limits and clothes, moves **only on the drawings that are planned**, beside the same movement on fewer and on more.

```
FILM/cel proof film charts/ann-turns.json ...    proofs/ann-turns.mp4: only the keys, your plan, the studio plan, every picture. Twice at true speed, once slowly
FILM/cel proof use charts/ann-turns.json studio  takes a better plan into the chart (studio, ones, keys). Key drawings always stay
```

`LOOK` names the place: "Between 7 and 16 the head jumps 5.2 heads". Two things are measured:

- **The jump.** Head, chest or hips go further than one head from one drawing to the next (1.3 on every picture). That is speed, and only more drawings help.
- **The standing.** In a slow movement the jumps are small, and still one sees each drawing stand for three pictures or more and then go on. If that happens in more than a third of the moving time, the plan is called jerky. A pause that is planned (`hold`) is no standing.

**For the person:** `FILM/cel proof desk FILM` shows every movement, the worst first, with "The plan is good", "The studio plan", "Every picture", "The movement itself is wrong" and a note. `cel proof page FILM` writes it as a file for a phone (the folder `FILM/proofs`); "Copy my answers" gives them a text to send back. `cel proof decided FILM` says what is still open. All movements of a scene in one go, before the first is inked.

## Studio quality is the default, and nobody saves drawings

`chart.py test`, `make` and `take` write into the chart what a fast stretch still needs: a drawing on every picture where two of them would carry the trunk further than 0.85 heads or a hand or foot further than one, and then for the whole fast stretch, because one, one, two, one stutters. Calm movements stay on every second picture, as in the studios. Walks and runs have their own table. Whoever wants fewer says why: `"without": {"drawings": "..."}`.

Measured on one fall of 20 pictures: 20 drawings were studio quality for our client, 14 "close", 10 "a rough cut". Where they stand counts more than how many: 14 spread evenly let the body jump 1.7 heads, the same 14 where it is fast 1.1, and 17 well placed are as smooth as all 20. **Fewer save next to nothing:** 20 more drawings in ink took 34 seconds and not one token, while one order to a helper takes 19 minutes (the middle of 39) and a whole shot 35 to 43 minutes and about 300,000 tokens. A session that has to be repeated costs more than all the drawings of a film.

## Good is more than smooth

Smooth is not yet good. A proof also shows whether weight, cause and rest are right, and then the chart needs other poses, not more drawings.

## Without a person

The numbers alone keep a plan from being jerky. For a second pair of eyes: `FILM/cel proof ask FILM` (it says to whom the clips would go), then `--send`, with the yes of the client (`references/critics.md`). The viewer gets one grey clip under a number, is not told the plan, and looks at all 24 pictures of a second.

What we know about it, from 70 blind answers of one model (Gemini) about three movements:

- **Too few drawings:** it counted the positions of a fall right in 12 of 12 answers up to ten drawings, called all of these plans very jerky, 14 drawings a little jerky, and passed only the plan with a drawing on every picture.
- **On every second picture** it always says "a little jerky". Studios animate most acting that way, so `ask` lets it pass and tells you.
- **Unnatural movement** (hangs in the air, tips over like a board, glides without steps, freezes on landing): with narrow yes-or-no questions it found 11 of 12 planted faults, but it also accused a right fall. Take it as "look here". Gravity, sliding feet and stiff bodies are measured on the body itself: `chart.py check`, `line.py gate`.
- **Before you overrule a viewer, look at the clip it has seen.** It said 28 times that a child hung in the air. We had measured the feet of the model, called it wrong, and then found that our own clip had lifted her by thirty centimetres.
