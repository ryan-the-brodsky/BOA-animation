# Sound

You cannot listen, so you place by frame and check by measuring. Say in the report that nobody has listened, and name the places you trust least.

## One table

Picture and sound read the same cue table: shot, frame inside the shot, what sounds, where in the picture (left, middle, right), how near. Each artist writes theirs while drawing, one line per event:

```
kitchen_door @ 36: door opens, heavy, left
kitchen_door @ 41 to 58: three steps on tiles, coming nearer
```

Typed twice, the numbers drift apart. After one late change of a shot, a hit was left 20 frames early.

## Order of work

1. Voices, untouched. They set the time.
2. Room tone for every place, so that there is never digital silence.
3. Events: doors, steps, cups, cloth, paper.
4. Music last, or first if the scene is cut to it.

The film machine does all this from the storyboard (`systems/6-acting-and-voice.md`, Sound). If you work without it, write one program that rebuilds the whole mix from the tables with one command, in a minute. The picture will change until the last hour.

## Noises

Made by a program or taken from free recordings the client may use. No paid service without permission. Dry and short is better than rich and long.

- A hit has its loudest point **on the frame of contact**.
- Anything that rubs (a sleeve, paper, a chair, a creak) **starts** when the movement starts and is loudest in its middle. We first put the loudest point on the cue frame, and about thirty rustles began up to ten frames before anybody moved.
- A whoosh ends just before the hit, not on it.
- A heavy landing needs part of its energy in the middle range (200 to 2,000 Hz). A hit at 46 Hz is silent on a phone.
- Left and right follow the picture, but gently: at the edge of the picture two thirds of the way out.
- Quiet is allowed. If nothing happens, only the room sounds.
- **What belongs to a real clip hangs on its moments, not on numbers.** Beside the clip lies what happens in it, `clips/jump-2.json`: `{"moments": {"touch": 44, "knocks": [61, 70]}}`, or one `clips.json` for the whole folder, `{"jump-2": {"moments": …}}`. In the storyboard `"at": "touch of jump-2"`, or `"touch of jump-2 + 2"`, two pictures later. The hits of the music know it too. Then everything comes along when the clip begins elsewhere, is cut anew or stands picture by picture. In one film two clips were exchanged, their noises stayed where the old ones had been, and no check said a word.
- A loudness that nobody measured is a guess. `scripts/night/soundkit.py film FILM` takes every noise out of the finished mix, holds it against all the others, and names those that nobody hears, with what covers them. In one film 113 of 397 lay under the music, a voice or another noise, among them the five taps a joke hung on. A rustle under a word may stay covered. What the story needs gets louder, or some pictures away from what covers it. A blow is judged by its first .12 s, so a very short dry click may be named although one hears it: look at its first thousandths of a second before you make it louder.
- Names lie. Draw the loudness of every noise once before you use it. A sound called "folder" was two hands clapping, and it went through every version of a film because nobody could hear.

## Rooms

One low tone for each place: a hum, a clock and distant plates, a crowd behind a wall, a city through glass. At least 18 dB under the voices. Nobody should notice it, only miss it when it is gone.

## Music

- Decide for each piece why it comes in and how it leaves. Best on an action, or on the first quiet after an important line.
- A new shot between two old ones must not cut a phrase in half. Hold and loop a bar, fade under, or write a short bridge.
- The biggest joke or shock stops the music.

## A cartoon has an orchestra

Theatre cartoons had one tune, and the orchestra acted it: a tuba for the poor, a run for the hurry, a dead stop for the joke.

**To time the picture** the kit has twelve moods (`fanfare stroll shabby scribble shock gallop puzzle clockwork grand thoughtful startup iris`, explained by `scripts/night/soundkit.py list`). They play ONE tune in twelve ways and are asked for in the storyboard like all music:

```
{"music": "clockwork", "from": 570, "to": 1000, "hits": [[618, "pass"], [642, "pass"], [690, "stop"], [988, "flag"]]}
```

- The film's own tune: eight bars and a middle part in `FILM/sounds/theme.json`. How it is written: `theme_of` in `scripts/night/cartoon.py`. Without the file the kit's own is played.
- Between beginning, hits and end lie whole beats. The last blow lies ON the end, and only the hall rings on; `"leave": "stop"` makes it dry.
- Time movements to beats: `soundkit.py score OUT.png MOOD SECONDS HITS FILM` draws a piece with its beats and says what happens on which picture.

**For the film itself, let somebody play.** The moods are computed waves, and one hears that. The first client who listened to four of them wrote: you can do better. The timing stayed, the sound did not:

1. One tune that one can hum, with a hook of four notes: the words that everybody shall remember. It closes every piece. It stands on its head when something is wrong. Where the joke needs a hole, its last note is missing.
2. A cue is a small function in `FILM/sounds/cues/`: the beats are pinned to the pictures of its row, then every player gets notes. An example stands at the top of `scripts/night/players.py`.
3. `players.py fit FILM` lets sampled players play every cue that a storyboard names, for its length and its hits. It needs fluidsynth and a sound font (MuseScore brings one along). When the storyboard moves, call it again.
4. Read what it prints. The leading player stands 5 to 10 dB over those who accompany, and only one leads at a time. Two notes that rub are meant, or a slip of the pen.
5. Better players take the same place. `players.py midi` hands the notes on; what comes back lies as `FILM/sounds/music/NAME.wav`. A music service gets the file of your cue, not only a description: a description gives you a nice piece, but not your tune. Compare the melody note by note before you use it.

What makes it music: a tune breathes, and what answers it plays in the gaps. Low notes lie far apart, high ones close together. A second voice moves while the tune holds its note. Not everybody plays all the time: each thing that arrives in the picture brings one instrument along. Under a voice the brass is silent and a slow tune goes on softly (`s.under = -7` in the score); of a quick one only bass, chords and brushes are left.

A line through a megaphone, a telephone, a radio, a wall: `scripts/night/megaphone.py IN.wav OUT.wav --how telephone`. The line then takes the new file. When the listener knows the voice, let them choose between light, strong and bare, on the picture: our first megaphone took the chest away, and the client heard a computer.

## When the picture gets longer (new shots between old ones)

1. Split all tracks at the new shots. Dialogue moves whole.
2. Decide for each join: does the music hold, fade or change?
3. Effects and rooms get their tails back over the join.
4. **When a picture was replaced, take its old sound out.** An electric buzz under a kitchen door is worse than nothing.
5. Shift captions and chapters by the same table.

## After the mix

- **Soft words.** "The voices stand 11 dB over the rest" is true of a whole line. People speak softly at its end, and there the music covers them: in one film 56 of 382 words stood less than 6 dB over the rest, 11 lay under it. `scripts/night/aftermix.py words FILM MIX.wav NEW.wav` takes the rest down under these words only, by 3 to 10 dB, lets it come back slowly, and gives a blow right after a word its full strength. A person listens to the places it names.
- **One scene again.** `aftermix.py scene FILM MIX.wav FIRST STOP NEW.wav` mixes only these pictures of the film and sets them into the finished mix; everything else stays the same, sample for sample. First `board.py film FILM`, and afterwards `words` once more, out of this new mix.
- **Has anything changed since the mix?** Keep a copy of `film.json` beside every mix. `aftermix.py changed FILM COPY.json` names every noise, tune, line, length and room that is different now, and every recording that was saved later.
- **Does the blow still fall on its drawing?** The row of a noise can be the same while the movement under it was drawn again. `aftermix.py drawings FILM` lays every noise beside the drawing of the chart it falls on, and names steps and blows for which nobody has one.

## Checks, in about a minute

| Check | Passing |
|---|---|
| Length | exact to the sample. At 24 frames a second and 48 kHz one frame is 2,000 samples |
| Every line of dialogue against the original by correlation | shifted by exactly what the table says, level within 0.3 dB |
| Attack at each hit | within one frame. First try the test on wrong positions: our first version accepted 42 per cent of them |
| New sounds under words | 10 dB or more below the voice |
| Joins | no click, no step in the room tone |
| Silence | no digital silence longer than 0.3 s |
| Loudness | like the film. The film machine mixes to -20 LUFS, peaks under -2 dB; for the web alone `"loudness": -16` in `about.json` |

## For a client who will listen first

List three to five places with their time, and what to listen for: joins of music, sounds under important words, one hit that carries a joke. Two minutes of their time find more than any measurement here.
