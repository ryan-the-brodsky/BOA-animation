# Printing, joining, delivering

Contents: [the idea](#the-idea) · [before the first strip](#before-the-first-strip) · [while others draw](#while-others-draw) · [room and power](#room-and-power) · [joining](#joining) · [tests on the finished file](#tests-on-the-finished-file) · [for the client's phone](#for-the-clients-phone) · [traps](#traps)

## The idea

Print the film in **short strips** of at most four seconds (96 frames), cut at every change of shot. Each strip is a finished little movie without sound.
Each strip has a **signature**: a checksum over every function, table and picture it was drawn from. Before a strip is printed again its signature is compared, and only what changed is drawn again.

This is what makes a whole film possible in one night. In ours a repair of four drawings cost two minutes of printing and not two hours.

- Strips are named after what they show (`kitchen.reach-0000-0096`), never after their place in the film. A new shot in front of them changes nothing.
- The signature goes down to single functions. If it counts whole files, one added line spoils a whole scene.
- Shared files (pens, arms, light) count as a whole, on purpose, because nearly everything uses them. **Freeze them before the big print.** If one has to be repaired later all the same, every strip is old, also where the repair changes nothing. Print the shots that show it (`night.py print FILM 08 12`) and join with `--anyway "only 08 and 12 show the collar"`: the others keep their strips, and the reason stands in the report.
- The signature sees files and nothing else. A repair that is switched on from outside, by an environment variable or a patch in memory, makes no strip old: one of our shots kept its old pictures that way. Put it into a file that the shot reads, or print with `--again`.
- **It knows only the files it was told of.** A file of poses was read while drawing and stood in no signature: twelve strips counted as up to date, and at a join two men jumped. So before joining, one picture of every shot is drawn again and laid beside the print. That takes a minute or two and trusts nobody.
- Pictures that a shot reads from the disk count too: name, size and date of each one that the strip shows. We had left them out. A scene was drawn again, its code was the same, and the print would have kept the old pictures without a word.
- A strip that lies next to a scene change shows the shot on the other side as well, so the code of both shots counts.
- Every strip gets a fresh process. A program that has printed for ten minutes carries caches along, and after some ten strips ours no longer recognised its own paints. It failed loudly, which was luck.
- `night.py print` does this for the film machine, with a whole shot as a strip (`scripts/night/press.py`), and `assets/kit/press.py` for films made with the kit. For another engine, copy the idea: about 300 lines.

## Before the first strip

1. Draw one strip of every kind at full size, open three frames from it, and look at the edges, the paper and the darkest part.
2. Compare one printed frame with the same frame of the preview. They must show the same drawing.
3. Count: frames × seconds for each frame ÷ cores that are free. Then add a third.
4. One frame drawn twice must be identical, byte for byte. If not, something uses the clock or a random number without a seed.

## While others draw

- Print approved scenes from the first hour on, in the background, with a queue: a list of strips in a file, one program that works through it and writes a log.
- The print loads files strictly. If a file is half written, that strip fails and goes back into the queue. It must never leave a scene out silently.
- Read the log by its error lines, and be told when a list is finished or something fails. A long job died in its first second once, and nobody looked for seven minutes.
- After each round make a new list of what is out of date. Do not keep lists by hand.
- Before the end, draw a few frames of every strip once more with today's code and compare them with the print (two frames of each strip are enough). This finds a strip that was printed while its file was being changed.
- A print run reads the code once, when it starts. A repair made ten minutes later is not in its strips, although the file on the disk is right. So when the queue is empty, ask for the whole list of outdated strips again, and leave nothing out because "that one is already in a list". We found 35 strips that way, and another 4 at the very end.

## Room and power

- A PNG at 1080p with paper grain is 3 to 5 MB. A 20-minute film as pictures is over 100 GB. Strips as good H.264 (quality 12 to 14) are 1 to 2 GB. Keep pictures only for strips you are working on.
- **Look at the free room before every round of drawing and before the print** (`df -h`). Once ours was full, in the middle of the night. Programs could not start, one drawing job died, and nobody could trust a file written in that minute. What helped: one person cleans up, removes only what this job had made, writes down what, and then opens every picture and program file written at that time to see whether it is whole.
- Leave two cores to the person who owns the computer. Lower the priority of the print (`nice`).
- **Two shots at once are twice as fast, as long as there is memory** (`--hands 2`). One night on a laptop with four cores and 8 GB, with other programs at work and not always the same shots: one print program painted 33 pictures a minute, two together 65, and three together 78, but that only for six minutes. Each held between 0.3 and 1.7 GB: count that first. Drawings for the artists go through the same limited queue.
- Never delete or stop anything you did not start yourself. If room gets short, delete your own test pictures first, and ask about the rest.

## Joining

1. All strips with the same size, frame rate, colour and encoder settings. Then join and encode the film once, at the end, with a keyframe at every scene.
2. Add the mix, captions and chapters from the same list of frames.
   The finished film needs as much free room as all its strips together, and twice that if the pictures are joined first and the sound is added in a second step. Look before you start. Ours ran out of room half-way at five in the morning: the file was there, with the right name, and two thirds long.
3. Settings that play everywhere: H.264 High, yuv420p, bt709 marked in the file, AAC 48 kHz stereo at 192 kbit/s or more, index at the front (`-movflags +faststart`).
4. Make a **safety copy** as soon as every strip exists once, even if repairs are still coming. From then on there is always a film.

## Tests on the finished file

On the file itself, not on the parts:

| Test | How |
|---|---|
| Decodes from start to end without an error | `filmcheck.py movie FILE` |
| Exact number of frames, exact number of sound samples | the same |
| Colour marks, size, frame rate, two channels, loudness, peak | the same |
| Shows the pictures it was made from | `filmcheck.py same`: compare one frame of every strip, and the first and last frame of every shot |
| No black, white or single-coloured frame that is not planned | the same |
| Captions: none overlap, all inside the film, each one under its line | `captions.py` makes them so from the table of the film. Run it again after every change of time, and read them once |
| Chapters start on the first frame of their scene | open the frames |
| Joins | one picture with the last and first frame of every shot (`filmcheck.py joins`) |

Split the slow ones into parts and run them at the same time.

## For the client's phone

- One file per chapter of three to four minutes, 720p, below 30 MB. Phones and chat programs refuse large files.
- One page that plays them one after another, with chapters, a button for one frame forwards and backwards, the time and frame number on screen, and one line for notes under the film (`scripts/screening.py`). Put the frame number of the film on it, so that "the hand at 7:12" becomes a number you can work with.
- **The film is one film, however many files it is in.** One bar over the whole length, one clock, one list of notes. The browser's own bar belongs to one file, starts again at 0:00 with every part, and makes every time the client writes down wrong. Switch it off.
- **One note at a time.** The film waits while the client writes, Enter sends, the line is empty again at once, and the note stands in a list on the same page with its time. A form that keeps its old words, or gives no sign that something was sent, costs you the client's notes: they type them once more, or not at all.
- The page goes on where the client stopped, also after a reload. Put a new version in place only when nobody is watching, and say in one line on the page what is being exchanged.
- Test the page in two browser engines before the client does: play over the border of two parts, write two notes, reload.
- On the page: what is new and where to look first, before and after, a short list of doubts. Twenty lines and not two hundred.
- Private by default. The client decides who sees it.
- A reel of 45 to 60 seconds with old and new next to each other tells more than any text.

## Traps

| What happened | Rule |
|---|---|
| One new line at the top of a file made 15 strips count as changed | Import helpers inside the function that needs them, when the print has already started |
| A function copied into a new file came out at half size | It had been called inside a scaled layer. Compare the first picture with the old one before going on |
| The last scene was printed from pictures in a temporary folder | Everything the film needs lies inside the project |
| A tool followed a file name to the wrong file and never came back | No two files of the same name in the engine |
| Small previews failed on frames that printed well, and the other way round | Test at full size what will be printed at full size |
| Four people drew one room, each with another window and another tablecloth | One function for the room, and a last reader who looks at nothing but things that change between shots |
| A copy of an old function carried an old drawing | The finished film is the truth. Compare with its frame, not with the first function you find |
