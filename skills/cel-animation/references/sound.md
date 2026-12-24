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
2. Room tone for every place, from the first mix on.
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
- What belongs to a real clip hangs on its moments: `"at": "touch of jump-2"`. Which noises are drowned by others is measured. Both: `references/more-sound.md`.
- Names lie. Draw the loudness of every noise once before you use it. A sound called "folder" was two hands clapping, and it went through every version of a film because nobody could hear.

## Rooms

One low tone for each place: a hum, a clock and distant plates, a crowd behind a wall, a city through glass. Its loudest half second lies 12 to 16 dB under the voices (-33 to -36 dB beside voices of -20 to -22), outdoors and near a fire 6 to 10 dB higher. A film whose pauses lay 20 to 25 dB under the voices was heard as "dead silence" and "booth dialogue". **Never put echo on a voice instead:** a client called that "canned, like in an empty hall".

The film machine takes the tone from the name of the painting (`old_kitchen_wide`: kitchen; painted at night, a street sounds like the night). `"rooms"` in `about.json` says it better, `"none"` switches it off, a recording goes first: `sounds/kitchen.wav`, or `sounds/room car.wav` for a name that is also a noise.

## Distance

A voice comes from where its speaker stands. A head smaller than a sixth of the picture's height is a step back. For every halving: 2.2 dB softer, the treble cut lower (at 16000 Hz times 2^-.55), a little more of the room, no echo of its own; at most 1.7 halvings. The machine does it from the size of the head where most of the line is heard. `"near": true` in the row of the line switches it off, for a thought or a telephone.

## Blows

A blow that matters lies 6 to 8 dB over the voices in its loudest half second, with weight below 120 Hz and debris above. If the limiter already holds it down, lower what lies in the third of a second before it, not the ceiling. The machine does this for `hit`, `explosion`, `fall` heavy and `break` window, not with the words soft or far, and for every sound with `"hit": true`. `"hit": false` or `"loud": 0.5` makes it smaller.

## Music

- Decide for each piece why it comes in and how it leaves. Best on an action, or on the first quiet after an important line.
- A new shot between two old ones must not cut a phrase in half. Hold and loop a bar, fade under, or write a short bridge.
- The biggest joke or shock stops the music.
- A cartoon has an orchestra that plays one tune in many ways, and it can be played by real instruments: `references/more-sound.md`.

## When the picture gets longer (new shots between old ones)

1. Split all tracks at the new shots. Dialogue moves whole.
2. Decide for each join: does the music hold, fade or change?
3. Effects and rooms get their tails back over the join.
4. **When a picture was replaced, take its old sound out.** An electric buzz under a kitchen door is worse than nothing.
5. Shift captions and chapters by the same table.

A finished mix can be put right without mixing everything again, word by word and scene by scene: `references/more-sound.md`.

## Checks, in about a minute

| Check | Passing |
|---|---|
| Every recording, word, shot, piece of music, and the finished file | `line.py gate FILM station=sound`: too soft, cut off, whispered, echo, too fast, the wrong person, a word that is missing. For the words it needs a program that writes down speech (whisper), found by itself or named in `about.json`, `"listener"` |
| Length | exact to the sample. At 24 frames a second and 48 kHz one frame is 2,000 samples |
| Every line of dialogue against the original by correlation | shifted by exactly what the table says, level within 0.3 dB |
| Attack at each hit | within one frame. First try the test on wrong positions: our first version accepted 42 per cent of them |
| Pauses, blows, distance, movements without a sound | `night.py hear FILM`: every LOOK has an answer |
| New sounds under words | 10 dB or more below the voice |
| Joins | no click, no step in the room tone |
| Silence | no digital silence longer than 0.3 s |
| Loudness | the film machine puts the voices at -20 LUFS (everything, if nobody speaks), peaks under -2 dB. The whole file measures lower when it has long pauses: that is right. For the web alone `"loudness": -16` in `about.json` |

## What one sees and does not hear

Steps, cloth when an arm goes up, a chair, hands on a table, a ball caught, a door. `night.py hear` lists every large movement of people from takes, and of things, that has no sound within two pictures, the largest first. Not every one needs a noise: write `"meant": {"unheard": "why"}` into the shot.

## For a client who will listen first

List three to five places with their time, and what to listen for: joins of music, sounds under important words, one hit that carries a joke. Two minutes of their time find more than any measurement here.
