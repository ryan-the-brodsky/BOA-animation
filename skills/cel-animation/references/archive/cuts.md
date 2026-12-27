# Changing the scene

> **Archive.** This was an older way of working, kept for its cases and reasons. Now in force: systems/1-cut.md. Where the two differ, the systems pages win.

Read before you add a transition or repair a cut.

## Most cuts stay cuts

A hard cut is right when it is a blow, when we stay in the same room, when somebody is talking across it, or when a movement carries over it. A transition is worth drawing only where **place or time changes**. In a film of 367 shots, 27 cuts got one.

For every change of scene ask a stranger: did you know at once where and when you were? If yes, leave it alone.

## A small language

Give each kind one meaning and keep to it. Viewers learn it without noticing. Ours:

| Kind | Meaning | How it looks |
|---|---|---|
| Blinds | into and out of the clinic | slats turn over, the next picture is on their other side |
| Ink | time goes by | a bloom soaks through the paper from one place |
| Push | through a window or a screen | the camera goes in, the frame of the window passes the lens |
| Eye | what somebody sees in it for himself | a lens or a pupil opens like a circle |
| Unroll | an evening out | a carpet or a banner rolls down |
| Passer-by | same evening, other corner | a dark back walks past the lens |
| Tear | end of a daydream | the picture is ripped and falls away |
| Photograph | an entry in a file becomes a scene | a small picture grows out of the page |
| Curtain | beginning and end | closes and opens once each |
| Rush | cut on movement | in on a thing, out of the same thing elsewhere |
| Flash | press photographers | white for two frames, only where there are cameras, and never more than three in a second |

Choose yours from the things in your film. A door, a train and a newspaper are transitions as soon as they cross the whole picture.

## The best one is free

Match a shape, a direction or a colour across a plain cut: a round gauge and a plate, a raised arm and a barrier, a train that leaves to the right and a door that opens to the right. It costs nothing, takes no time, and nobody notices why it feels good.

## How to build one

- It **adds no time**. It lies over the cut: for eight frames before, the old shot plays on and the new one is held on its first picture. For eight frames after, the old one is held on its last picture and the new one plays.
- Half a second to 0.8 seconds in all, 12 to 20 frames.
- It works on two finished pictures, so it can be drawn last and does not disturb the artists.
- Drawn by the same hand as the film: torn or inked edges, paper, one dark line on the edge. Never a computer's cross-fade, blur or 3D turn.
- Keep the list as data: `(where, kind, length, settings)`, with `where` as the name of a shot. Then it still works when shots are added.
- The place it starts from (window, lens, door) is measured on the last picture of the old shot. If somebody redraws that shot, measure again. Write a small command that draws all these places on their pictures.
- Nobody may be speaking behind a transition that hides their face.
- If the people in both scenes are the same, wait until they have left the first picture. Otherwise they are on the screen twice.
- Under it lies sound: air of the new place a little before the picture, a tail of the old one after it.

## Check

1. All its frames as one strip, small. Is the direction clear? Does anything flash?
2. One frame in the middle at full size: are the edges ink and paper?
3. Two frames before and after: does the first picture of the new scene stand for at least half a second before something happens?
4. Look at what stands behind a tear or an eye in the last three frames. We tore open a poster onto a close shot that lasted three more frames and then jumped wide. The picture behind the tear must be the one that stays.
5. The first and last frames of every join next to each other (`filmcheck.py joins`), for the whole film, in one go. You find a man who changes sides of the table, a coat that changes colour, a glass that wanders.
6. If a change goes through a window, a screen, a mirror or an eye, its place is a number that somebody measured on the old picture. When that shot is drawn again the number is wrong, and nothing complains. Print one sheet with the last old picture of every such change and ring the place in a loud colour. Look at it before the last print. In our finished film one of them still showed a strip of the old picture along two edges, and another opened 45 pixels beside the eye it was meant to come out of.

## Faults at plain cuts

| Seen | Repair |
|---|---|
| Both people jump a little sideways in the middle of a talk | Two nearly equal views. Either draw the way between them and make it one shot with one camera (in a dance, the last hop can go right across the floor while the camera backs away from it), or make the second one clearly different: at least a third larger or smaller, or another angle |
| A shot of less than half a second between two others | Take it out or give it time. A picture without words needs two seconds, a word on a sign three |
| Somebody holds a thing on one side of the cut only | Show the start of the reach, or cut on the movement |
| An action that happened before the cut happens again after it | One of the two goes. Decide which shot owns the action |
| Warm light, cold light, warm light | One light for the place (`look.md`) |
| An empty doorway, then two people in it | Let their shadows come before the cut |
| Somebody sat and now stands, held a thing and now does not, was hurt on the other side | `continuity.md` |
