# Directing a team of agents

For everything longer than about two minutes. One agent directs, the others draw, read, criticise or make sound. What follows worked with fifteen artists in one night, most of them drawing at the same time, and no collision in the files.

For a whole film the drawing itself is divided by trade and not by scene: `one-night.md` has those roles. Below are the roles around it, and the scene artist for a scene that stands alone.

Contents: [roles](#roles) · [the shared pages](#the-shared-pages) · [the brief](#the-brief) · [rounds](#rounds) · [shared files](#shared-files) · [readers and critics](#readers-and-critics) · [which model for which job](#which-model-for-which-job) · [an outside studio](#an-outside-studio-another-companys-model) · [short turns](#short-turns) · [your own hour](#your-own-hour)

## Roles

| Role | How many | Owns | Writes |
|---|---|---|---|
| Director (you) | 1 | light, joins, list of frames, printing, last word on hands | shared files only |
| Scene artist, not for a whole film | 1 for each 60 to 120 seconds | one scene | one file of shots, own props, notes for sound |
| Streets and buildings | 1 | all new shots that say where we are | one file |
| Scene changes | 1 | everything that happens across a cut | one file, one list |
| Sound | 1, from the first hour | the whole mix | one program that rebuilds it with one command |
| Two readers of a hand-in | 2 of different make, fresh, for up to 16 scenes | nothing | a table each |
| Hand reader | 1 for each 4 to 7 minutes of a finished part, always fresh | nothing | a table |
| First-time viewer | 1 for the whole film, fresh | nothing | the story as understood |
| Movement reader | 1 for each 3 minutes, fresh, when every shot exists | nothing | jerks, slides, dead stretches |
| Critic | 1 for each third | nothing | faults, what to put back, joins, best moments |

## The shared pages

Two pages, read by everybody. Everything that is true for more than one artist goes there, not into the briefs.

- **House rules** (`assets/templates/handbook.md`): where things are, what nobody may touch, how frames are counted, how to draw a picture, the client's complaint, the rules for hands, the protected stretches, the hand-in list.
- **What can be drawn** (you write it, or an agent does, in the first half hour): every person, place, gesture and prop with the call that draws it, and one picture of each. Without this page every artist draws a new telephone.

**What the client says is copied word for word** onto the page that artists read, with the date and the frame. A summary takes out the anger and the detail, and those two say what to repair first.

Check your own example pictures with a stranger before you hand them out. One wrong thumb on the example sheet became twelve wrong thumbs in the film.

## The brief

One page (`assets/templates/artist-brief.md`). In this order:

1. Your file, your frames, your neighbours, your deadline as a time of day.
2. What the scene is about, in two sentences.
3. A numbered list, the most important first. For each: frames, what is wrong now, what the moment means. **Say what the shot is for, not how to draw it.** "He hears himself, likes it, and a finger goes up" gave better shots than coordinates.
4. What stays as it is.
5. "If you have a better idea than one of mine, draw yours and say so."
   For who, where and in which light, give a fresh artist the answer of `scripts/bible.py shot "PEOPLE; PLACE; LIGHT; what happens"` instead of long pages (`project-folder.md`).
6. When to stop: "A smaller number of finished shots beats a longer list of rough ones. If something is not better after three tries, leave it out and say so."
7. The form of the report: what changed, with frames, **what you are not happy with**, what a neighbour must know, which sounds moved.

The list of what they were not happy with was right nearly every time, and told me where to look first.

## Rounds

- **First round** 25 to 45 minutes. Then look at the pictures yourself, large, before you answer. Praise what is right in one line, because the artist should keep it.
- **Second round** by the same artist. They know the room, so it takes a third of the time.
- **Third round** for what readers found. Give frames, what the stranger saw, whose hand it should be. No new ideas any more.
- **Movement round**, once every shot exists (`whole-film.md`, phase 7). The artist who drew the scene gets two lists: A, what jumps, slides or comes from nowhere; B, who should do what on which word. Give them the frames of the stressed words (`filmcheck.py accents`). It took ours 9 to 20 minutes each.
- After that only repairs of a few minutes. When a repair makes something else worse, go back to the version before.
- Sound comes after the last drawing, from one list of everything that moved: old frame, new frame, what it is.
- Say in every round what changed for everybody since the last one (a new rule, a new function).
- After a repair, look for the same fault in the shots next to it. The same habit made them.

## Shared files

- Nobody edits a file that somebody else owns. If an artist needs a shared function changed, they copy it into their own file and tell you.
- The arm function, light, scene changes, the list of frames: one owner each. Before the big print you freeze them. A change after that spoils every printed strip that used them. A frozen copy belongs only to the program that froze it: one take of ours put its copy in the place of the shared file, and ten minutes of other people's drawings were lost.
- **A storyboard belongs to one person.** Whoever repairs a shot in it hands in the chart, the take, and a list of changes with old and new value (`board.py set FILM CHANGES.json`), never the whole file. Two of ours once had the same shot in the same hour, and nothing was lost.
- In a table of positions every entry carries place AND size, or a partial redraw puts bodies in the wrong place.
- Names carry the artist's prefix. No file has the same name as a shared one.
- **Many repair one film: nobody prints.** One print when all have handed in: two of them change the same stretch, and a print takes the computer away from those who draw. Safety copies get an ending that no program loads (`scene.py-before`, never `scene-before.py`), and everybody works in a scratch folder of their own. One afternoon a copy was loaded as a second scene, the film got longer, and eight people looked at the wrong place for a minute without knowing.
- Half-written files are normal while others work. The tool that draws pictures leaves out a file that does not load and says so. Only the print is strict.
- One computer has a few places, from the first hour on: everything that draws, prints or measures for more than ten seconds goes through `scripts/wait_turn.py PROGRAM ...`, started in the background. Say so in every brief, and that everybody stops what they start. And that nobody waits inside a turn: whoever watches the queue reads no messages. Three of ours stood in it for an hour with the order to go past it unread. `STAGE_FIRST=1` in front of the command counts as twenty minutes of waiting: the leader gives it to the one or two who hold everybody up, never to all. `STAGE_LAST=1` is for self-tests and measurements: they let everybody else go first for three hours. A script with ten programs in it holds one place for all ten, so `wait_turn.py` stands in front of each of them. A long program of your own calls `turn.next_please()` between two pieces: after three minutes it lets others go first, unless two half-finished ones wait already, for they keep their memory. Charts, the stage and the sheets of `toon` do that by themselves.
- All pictures go through one queue, two or three at a time. Fifteen artists who each start eight processes stop the machine. The same happens at the end of a round, when everybody tests their whole file: ten artists who finished together had more than 30 test processes on eight cores, and a print that was running stood still for minutes. In the brief, ask for a test of the changed shots only. You run the whole files yourself, one after the other, when the round is over.
- Look at the free room on the disk before every round. Ask artists to throw away the pictures of the round before, and only their own.

## Readers and critics

- They see pictures, never code and never a list of changes. Plain frame numbers, no titles.
- **Two for each hand-in, of different make and with different pictures,** who did not draw it and do not hear what you think of it. `scripts/reading.py` makes the pictures and both pages: nine drawings and the largest steps for one, one drawing enlarged for the other (`checking.md`). One reader finds a little more than half. Two of the same make walk past the same things: on the same pictures one make saw nearly every frozen pose and the other one in ten, and the second was far better at arms of the wrong length.
- Which makers, for how many tokens, and what to do when a quota is empty: `critics.md`.
- **Say who is who by what one sees:** "bald, big round glasses, cream shirt", and not only the name. Check it against a picture. On my page one description was wrong, and two readers reported "the wrong man" in a shot that was right.
- A fresh one for every round.
- One question each. "Whose hand is it?" and "What happens?" are two jobs for two agents.
- They grade how bad it is, so that you can stop at the threes.
- They look at drawings that may be older than the newest repair. Draw the current state of each place they name before you act on it. In one round of 23 faults, six had been repaired in the meantime.
- They can be wrong. Look before you change anything, but look at everything they say. The artist answers each point: repaired, wrong because, or left because. Points without an answer come back from the client.
- The best question for the last round is not about hands: "Put the wide shot and the close shots of each place next to each other. What does not agree?"

For a whole film, later, give them `assets/templates/hand-reader.md`, `movement-reader.md`, `first-viewer.md` and `critic.md`.

## Which model for which job

From one film and a handful of tests:

| Job | What worked |
|---|---|
| Directing, scene artist, scene changes, sound | The largest model, high effort. Two studios (two companies' models) drew equally well |
| One simple shot from a recipe and an example | A small model: 6 to 8 minutes, good after the recipe had yes-or-no gates. A middle one: 11 minutes and richer acting |
| Reading stills, sorting, describing what happens | A small model is enough for a story in ten stills. For hands in a whole film we used the largest one, and it was needed |
| Reading movement from sheets of drawings | The largest model. Eight of them, 140,000 to 350,000 tokens each |
| Building tools from a clear list | A large model with one page of specification and a self-test to write |

Give a small model one shot at a time, an example to copy, the finished characters, and gates that can be answered yes or no.

## An outside studio (another company's model)

If the client allows it, a second model from elsewhere is worth having, above all as critic. It has other blind spots.

- Give it the same house rules and the same form of brief, as a file.
- Run it from the command line in the background, allowed to write only in its own folders, with its last message saved to a file. No network, no paid services.
- Ask it for verdicts in your format, so that you can compare.
- Do not send anything private that the client has not cleared for it.

## Short turns

If the client writes to you from a phone, their messages reach you only when your turn ends. On our first night four of them waited for up to six hours, because the director never stopped.

- Give long work to helpers and to programs in the background. End your turn after each round with three plain sentences: what is new, what comes next, what you need from them.
- Before a clip goes out, look at pictures from that very file, at the first and last drawings of every gesture above all. Before you say that a file is faulty, look at the one that was sent. We once took back a good clip because a later print of it had a hole.
- Judge a hand-in with `judging.md`: one drawing as large as the screen first, never against the old version, then what the two readers say. One line of praise, at most three notes, each with a frame and the reason. Then give the next job in the same message.

## Your own hour

- Start everybody first, then work on the shared things. Your own drawing comes last.
- Answer a finished artist within minutes. An artist who waits costs more than a rough answer.
- Look at 30 to 60 pictures an hour with your own eyes. Reports tell you where to look, not whether it is good.
- **Judge what the readers get:** the nine, then one drawing enlarged, then the largest steps, and do not ask whether it is better than the last version. I passed a scene alone, on small pictures, comparing it with the old one. Two strangers and then the client found it full of faults.
- Keep one list of open points with frame numbers, and one list of things that are not perfect and stay. The second becomes part of the report.
- Every hour or so, two sentences to the client: what is finished, what comes next, when they can see something.
- Write lessons down when they happen. The next morning only the results are left.
