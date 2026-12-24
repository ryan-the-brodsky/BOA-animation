# More sound: an orchestra, real clips, a finished mix

Read when a cartoon needs its orchestra, when noises belong to a real clip, when a line comes through a megaphone or a telephone, or when a finished mix has to be put right. What comes first stands in `references/sound.md`.

Contents: [a cartoon has an orchestra](#a-cartoon-has-an-orchestra) · [a line through something](#a-line-through-something) · [the noises of a real clip](#the-noises-of-a-real-clip) · [noises that others drown](#noises-that-others-drown) · [after the mix](#after-the-mix)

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

## A line through something

A line through a megaphone, a telephone, a radio, a wall: `scripts/night/megaphone.py IN.wav OUT.wav --how telephone`. The line then takes the new file. When the listener knows the voice, let them choose between light, strong and bare, on the picture: our first megaphone took the chest away, and the client heard a computer.

## The noises of a real clip

What belongs to a real clip hangs on its moments, not on numbers. Beside the clip lies what happens in it, `clips/jump-2.json`: `{"moments": {"touch": 44, "knocks": [61, 70]}}`, or one `clips.json` for the whole folder, `{"jump-2": {"moments": …}}`. In the storyboard `"at": "touch of jump-2"`, or `"touch of jump-2 + 2"`, two pictures later. The hits of the music know it too. Then everything comes along when the clip begins elsewhere, is cut anew or stands picture by picture. In one film two clips were exchanged, their noises stayed where the old ones had been, and no check said a word.

## Noises that others drown

A loudness that nobody measured is a guess. `scripts/night/soundkit.py film FILM` takes every noise out of the finished mix, holds it against all the others, and names those that nobody hears, with what covers them. In one film 113 of 397 lay under the music, a voice or another noise, among them the five taps a joke hung on. A rustle under a word may stay covered. What the story needs gets louder, or some pictures away from what covers it. A blow is judged by its first .12 s, so a very short dry click may be named although one hears it: look at its first thousandths of a second before you make it louder.

## After the mix

- **Soft words.** "The voices stand 11 dB over the rest" is true of a whole line. People speak softly at its end, and there the music covers them: in one film 56 of 382 words stood less than 6 dB over the rest, 11 lay under it. `scripts/night/aftermix.py words FILM MIX.wav NEW.wav` takes the rest down under these words only, by 3 to 10 dB, lets it come back slowly, and gives a blow right after a word its full strength. A person listens to the places it names.
- **One scene again.** `aftermix.py scene FILM MIX.wav FIRST STOP NEW.wav` mixes only these pictures of the film and sets them into the finished mix; everything else stays the same, sample for sample. First `board.py film FILM`, and afterwards `words` once more, out of this new mix.
- **Has anything changed since the mix?** Keep a copy of `film.json` beside every mix. `aftermix.py changed FILM COPY.json` names every noise, tune, line, length and room that is different now, and every recording that was saved later.
- **Does the blow still fall on its drawing?** The row of a noise can be the same while the movement under it was drawn again. `aftermix.py drawings FILM` lays every noise beside the drawing of the chart it falls on, and names steps and blows for which nobody has one.
