# Improving, extending or matching a finished film

For "make it better", "add a scene", "better transitions", "it looks like puppets".

## The original stays

1. Before the first change, write a list of all its files with sizes, times and checksums, and keep the list outside the project's own folders.
2. Work in new folders. Copy the engine into yours, import nothing that writes. Find out which of the old programs write into the old folders, and put their names in the house rules as "never run".
3. At the end compare everything with the list and say so in the report.

## Look before you improve

- Go through the whole film as one still a second, with frame numbers (`filmcheck.py sheet`), and through the list of its cuts (`filmcheck.py shots`).
- Ask a critic for three lists: the six biggest problems, every change of scene with "did I know at once where and when I was?", and the ten best stretches.
- **Protect the best stretches.** Write their frames into the house rules. Nobody touches them.
- Read the client's complaint again. Find every place it applies to, also the ones they did not name. A client who says "arms from nowhere" has seen three of them and there are thirty.

Then sort the work by what a viewer gains for the time it costs:

| Usually first | Usually last |
|---|---|
| Hands and arms without an owner | Prettier versions of shots that already work |
| New shots that say where we are and what time it is | Camera moves |
| Scene changes | More detail in backgrounds |
| Light by the hour | Smoother movement |
| The two or three turning points of the story | |
| Things to do for people who only talk | |

## Rules that keep it safe

- **A replaced stretch has exactly as many frames as before.** The voices do not move. More time comes only from new shots between old ones.
- A stretch that nobody redraws keeps the old drawing, which is already good. So a half-good replacement is worse than none.
- You can replace part of a shot. The first and last drawing of your part must match the old drawing next to it: measure the place of the head and the width of the shoulders in both before inking.
- When a new picture replaces an old one, its old sound may no longer fit. Check the effects under each replaced stretch, and take out what belongs to the old picture.
- If a critic prefers the old version of a shot, look at both side by side. In our remake the critic asked for four old shots back. Two came back. Two did not, because the old ones had exactly the fault the client had complained about.
- Every new shot has to say something the old film did not: where we are, what time it is, what somebody wants, what happens meanwhile. A pretty view that says nothing is dead time.

## The head stays, the body is new

On our second film the artists redrew whole figures. The arms were right at last, and the faces had become milder. The complaint had never been about the faces.

1. Take the head from the old drawing: hair, jaw, eyes, light and black. Turn or tilt it a little, and let brows, lids and mouth act.
2. Draw the body new: shoulders, whole arms, hands that do something, and the other person who answers.
3. Keep the old room, colours and camera distance, unless they are the fault.
4. Put old and new next to each other and look at the **face** first, then at the weight: black shapes, thick outer line, nearness. A picture that hit has to hit at least as hard.

Never hand in a shot that is weaker than the old one in any of these. Keep the old drawing instead.

## Taking over somebody else's film

In this order, before anybody draws:

1. A restore point: one archive of all code and notes. Then read the handover, and list the programs that must never run (they write, upload or cost money).
2. **Two strict readers** grade every shot from frames: A stays, B needs a repair, C is drawn again. For each one they write the fault, what the body should do, and **what to keep**. Of 148 shots 21 were A, 62 B and 65 C, and nobody touched the A.
3. **One reader of the story:** who wants what, what was lost from the source, which pictures are missing.
4. **One guide to the engine:** how to replace a single shot without touching the old code, and one command that shows old and new side by side.
5. **One tool for arms**, with its own tests, before the first artist needs it.
6. **Figure sheets** for the main people, approved before their first shot.
7. Give out the work by person, not by place. The figure is what takes long; whoever has it draws all its shots.

## Matching the style

Read `look.md`, "The style sheet". Measure as well as look: line width at the same head size, share of the picture that is near black, average colour of skin and shadow, grain.

**Count before you draw a known character.** Take the widest picture of them, one from the side and one from behind, and write down: arms, legs, fingers, height beside somebody else, what they wear and on which side. Put your first drawing next to theirs and count again. Our new scene showed an alien with two arms for a whole minute; in the film it has four. Many eyes had passed the scene before the very last reading brought it up. The repair took fifteen minutes and not a night, for one reason: one function drew that body in every shot.

A test at the end: cut single frames from old and new to one size, mix them, take the names away, and let a fresh model sort them. If it sorts all of them correctly and says it is sure, look at what it says gives them away. Even after a good match, two judges sorted 12 of 12 correctly in our test, but one of them was only 55 per cent sure.

## Adding one scene

- Find the place where the story has a gap or a promise that is never kept. One hour that nobody ever saw, between two appointments, was enough for a whole new minute.
- Use the film's own people and places, and add at most one new person or place.
- Nothing in the new scene may contradict what comes later, and nothing later may need it.
- Its first and last pictures decide whether it belongs. Draw those two first, next to their neighbours.

## Order of work

1. Safe list, folders, house rules (30 minutes).
2. Critique, protected stretches, map of the new timeline with planned new shots.
3. The shared things first: arm function, light by the hour, places that get used twice.
4. Ten seconds to the client.
5. Artists by scene (`team.md`), scene changes and sound at the same time.
6. Print approved scenes while others still draw (`printing.md`).
7. Readers, repairs, join, tests, page, report.

## The report

Say what is new, what was changed and what was left alone, in numbers and with a list of frames in both countings. Add before-and-after pictures of the client's own complaint. Say where the old version was better and you kept it.
