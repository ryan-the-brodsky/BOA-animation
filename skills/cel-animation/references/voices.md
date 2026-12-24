# Voices: directing, choosing, cutting

Read before you record a line or let a program speak it. You cannot hear. You can direct, measure, cut cleanly, and let somebody listen at the right moment.

Contents: [whose voice](#whose-voice) · [directing a voice that a program makes](#directing-a-voice-that-a-program-makes) · [a person at the microphone](#a-person-at-the-microphone) · [the ruler](#the-ruler) · [from the take to the film](#from-the-take-to-the-film) · [what the word times are for](#what-the-word-times-are-for) · [faces on words](#faces-on-words) · [what only an ear knows](#what-only-an-ear-knows)

## Whose voice

A voice belongs to a person. Clone one only when that person has said yes to this film, and use it for nothing else. Never let it say what the person has not read. A paid service: ask the client, name the sum, write down what every call has cost.

## Directing a voice that a program makes

1. **A run-up sentence.** The program takes the mood from what stands before. Put a sentence in front that the person would say in this mood, record both, cut the first one away. For a tired line: "That was the last box, I think." and then the line.
2. **Say how it sounds, not what is meant.** Tags in plain words: `[casually]`, `[relaxed]`, `[amused]`, `[whispering]`. Tags like `[shouting]` or `[annoyed]` are played far too big. Two readings of a line with `[shouting]` were called annoyed; the one with a run-up and quiet tags was accepted.
3. **Commas and capitals direct too.** A comma is a short breath, three points are a hesitation, one word in CAPITALS gets the stress. One stress for each line.
4. **Write it as it is spoken:** "nineteen forty-one", not 1941. Then every word has its own time and the mouth has letters.
5. **Several lines of a scene in one take,** with a pause between them. They keep one mood, and it is cheaper. Two takes of everything, then stop. Record again only a line that is weak in both.
6. **Never repeat a call because it is slow.** Every call is charged.

## A person at the microphone

- Tell them what the person in the film wants, not how the line should sound. Let them say the sentence before it as well.
- Each line two or three times in a row, a second of quiet between. One recording for everything, always the same distance from the microphone. Do not clean or cut the file.
- Word times come from a transcription of the recording. Without one, record every line as its own file.

## The ruler

Numbers know nothing about a good reading. The client does, so let their verdict make the ruler:

1. Play them ONE line in three or more readings. Ask "what does this one sound like?", not "which is best?".
2. Write the takes into the sheet under `like` and `not like`. `recordings.py measure SHEET` looks for the number that sets the two groups apart, for example the pitch in Hz. In our case the readings called annoyed lay five to eight half tones above the calm ones.
3. Every other take is measured with it. It holds for one voice only, so make one sheet for each voice.

**A take that the client has approved stays.** Once we exchanged ten approved takes for ones with better numbers, and had to put nine of them back. If a word is missing in it, say so and ask.

## From the take to the film

The form of the sheet stands in the help of the program: `python scripts/recordings.py help`.

| | Do | Look at |
|---|---|---|
| 1 | Put the takes into one folder, as they came. Beside each the word times: the answer of the voice program, or a transcription | nothing in this folder is ever changed |
| 2 | `recordings.py measure SHEET`. Choose, and write `take` for every line | a line that is flat or hurried in every take: record it again |
| 3 | `recordings.py cut SHEET` gives every line its file, all equally loud (a whisper softer), and `words.json` | the pictures it names: is a word cut off, does a red line stand where each word begins? |
| 4 | `recordings.py reel SHEET FOLDER`, one file for each scene. **The client listens now,** before anything is drawn to it | their words, line by line |
| 5 | One transcription of the reels, `scene-1.json` beside `scene-1.mp3`. Then `recordings.py heard SHEET FOLDER` | wrong, missing and doubled words. Names and slang are often only misheard |
| 6 | In the storyboard: `"file": "voice/s1-01.wav"`. A finished one moves to the real lengths with `scripts/boardtime.py fit` | `board.py check` |

Transcribe only what was chosen, and first one scene, to see what it costs: sending all takes cost us fifteen times the estimate.

Later you exchange a single line: change `take`, `cut SHEET LINE`, and tell everybody who draws to it how much longer or shorter it is. More than a tenth of a second moves the drawings.

## What the word times are for

A hand falls on the stressed word, a cut does not fall into a word, a listener reacts to the word that hurts. `scripts/boardtime.py words FILE` shows the picture on which each word begins, and a mark such as `"s1-02:nineteen"` in a storyboard follows its word when the line is recorded again.

Raw times are not good enough for that. We measured them on the wave: a transcription is right inside a sentence, but 0.06 to 0.09 seconds late after a pause, and up to 0.2 late when a word begins with s, f or ch, because it waits for the vowel. The times of a voice program are late on long and last words. `cut` and `heard` correct this. If a red line still stands wrong, set the time in the sheet (`times`).

## Faces on words

A face says it before the mouth does: a brow or a lid moves about four pictures before the word it belongs to, the eyes two pictures before the nose. `scripts/expressions.py` keeps all faces of a film in one place, `FILM/faces/`: a vocabulary for each person ("lazy", "caught", "the look at us"), and for each shot which face comes on which word. It puts them into the storyboards and changes no other letter there. When a line is recorded again or a board is built anew, one run brings every face back to its word.

1. Write in words first who wants what, and what one sees on which word. Only then numbers.
2. About fifteen faces carry five minutes. Draw them on one sheet, large and inked, and look: is the mouth straight that shall be straight? In our film the drawn mouth smiled by itself at `smile` 0 and still looked content at -0.38, where the numbers called it straight. It was crooked, so a head that looked the other way smiled again (`lower`, for one shot). One raised brow opened its eye to twice the size and pulled at the mouth. Measure such things once, from every side; `rest`, `speaks`, `pulls` and `opens` in the vocabulary then correct them everywhere.
   An open mouth is neutral when its corners lie a third to a half of the way down the opening. At the height of the upper lip every word is a smile, also in the sad lines. We saw it only when a whole shot lay in one row.
3. Wide eyes are the strongest thing a face has. We used them twice in five and a half minutes, for the same joke.
4. Then draw every face of a shot in a row, with the word over it, and with the head turned, bent and tilted as the movement carries it in that very picture. A sheet shows single faces, the row shows whether they become a thought.
   A bent head lifts the near corner of the mouth. A mouth that is straight on an upright head smirks as soon as the person looks down. We had judged nineteen shots on upright heads, called them right, and had to take them all back. Straight means that the corners are level in the picture, not in the head. `lower` takes a list for it, because a head rises and sinks within one shot: `[[0, 0.2], [40, 0]]`. Go back a step where the mouth begins to look sad.
   A head in three-quarter view that nods more than about thirty degrees carries the far end of the mouth round the edge of the face, and a moustache then sticks out into the air. Let the back bend and the face nod less (`nod` below 0 in the change). When a movement is drawn again, look at its faces again too: the head lies differently now.

The lips lie on the words by themselves, if somebody has measured the words. `scripts/expressions.py lips FILM` holds them against the recordings: shut where a word begins with m, b or p, open where a word is loudest, still in the pauses. It draws nothing, so run it after every new recording. Letters that are only spread over a line are wrong more often than one thinks: of 30 such words in our film 12 had their lips shut at the wrong moment, with word times none.

## What only an ear knows

Whether it is funny, warm or true. Whether it sounds like the person. Whether something clicks: we tried to measure it, and every p and t looked like a click. So the client hears each line once in the reel, and once more under the picture, where it can sound different. Write into your report which lines nobody has heard.
