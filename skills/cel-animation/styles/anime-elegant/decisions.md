# What was tried for anime-elegant

Judged blind among real frames unless it says otherwise. "5 of 5" are looks at one pair, old against new. "Gap" is our mark minus the middle of the real frames in the same looks, quality / style; 0 would be the middle of the professionals, -7 their weakest tenth. Times are of 24 and 25 December 2026.

| When | The change | Why we thought it would help | Result | Kept? |
|---|---|---|---|---|
| 24th, 12:08 | two heads from memory | to begin quickly | the client: not particularly close | no |
| 12:17 | the construction of 26 drawing lessons | people have solved this before us | read as manga at first sight | yes |
| 13:05 | hair over the forehead instead of on top of the skull | the client's remark; the kept stills have 1.15 from hair to eyes against eyes to chin, we had 1.47 | the eggs were gone | yes |
| 16:16 | all features to the middle of their ranges at once | the middle must be right | 3 of 5 and 1 of 5. Heads at different angles have no common middle | no |
| 16:20 | only the nose: tip higher, underside runs back at 45 degrees | too low in all eight people | 5 of 5 and 5 of 5 | yes |
| 16:29 | that nose trimmed, brows moved | it looked finer to us | 12 of 20. With the winner back: 18 of 20 | no |
| 17:00 | front view: a long line for the bridge | seen in stills | 1 of 5 | no |
| 17:05 | front view: a bold shadow over half the face | our favourite | 1 of 5 | no |
| 17:14 | front view: compact nose, a third narrower, two small nostrils | measured | 5 of 5 on two people | yes |
| 18:24 | one pen for all sizes: stronger lines in groups | the line in real frames does not grow with the head | 5 of 5 | yes |
| 18:24 | the same law, finer lines in close-ups | the same measurement | 2 of 5 and 2 of 5 | no |
| 18:29 | thinner upper lids for men | measured: half as thick as ours | 5 of 5 in a close-up, 1 to 3 of 5 in medium shots | only in large faces |
| 21:02 | new lids, brows and noses for everybody | we liked them better | lost 6 to 14. Jaw, chin, the shadow on the neck and under the hairline were liked | only those four |
| 22:30 | hands drawn after real ones under a grid | the hand was named in 30 of 30 looks | place 6.9 to 6.3 of 7 | yes |
| 23:00 | hands like mittens, one flat shadow | the critics' own advice, word for word | gap -18 / -23 became -23 / -27 | no |
| 23:55 | calmer and sharper rooms, one hard edge of shade over wall and people, camera a third closer | real frames beside ours | gap -18 / -23 became -12 / -18 | yes |
| 25th, 0:10 | skin in the colour of the room, small simple eyes, long hair shadow, shade bent over the bodies | all four were read off real frames; we called it the best step of the night | gap -13 / -19 became -16 / -23. Each part alone lost as well | no |
| 0:20 | hands inked from the finger joints of the posed body | a hand in ink has bones | gap -10 / -15 | yes |
| 0:45 | the head of an old man, rebuilt | we were proud of it | lost 8 marks. Taken apart, two things in it were gains: drawn lines of age +5 / +5, a ring of grey hair +3 / +4 | those two |
| 4:00 | women's eyes rebuilt after 34 real heads | the first thing that gave us away, 16 of 30 | no gain; the darker version lost 4 | no |
| 5:05 | a side parting for a tidy man instead of a row of locks | the client: "buttoned down professionals" | +4, +10, +5 in quality in three shots | yes |
| 5:10 | depth instead of a row: over a dark shoulder that the frame cuts | every real talk scene has it | +12 / +16, the largest step of all | yes |

After that the quota of the critics was empty. Time, joints and seams were judged by rulers and by the client:

| When | The change | Result | Kept? |
|---|---|---|---|
| 25th, 8:40 to 12:50 | the whole body takes part in every gesture, with aftermath | a body moved for 67 % of the time. The client: too much for a medium that is built on little movement | no |
| 12:54 to 14:21 | a time sheet as in anime: one movement for one shot, drawings held | 42 %, then 38 %. The client: "clearly solved" | yes |
| 16:00 | what the posed body says about joints refuses the shot | 348 of 673 drawings had a joint more than 3 degrees beyond a person, afterwards none | yes |

## What only the client saw

| What the client said | What measures it now |
|---|---|
| the forehead is massive, the heads are eggs | `heads.py`: hair to eyes against eyes to chin |
| the mouths are worse than in the western film | `mouth.py`: lips on m, b and p, changes a second |
| a hump at the back of every neck | `outlines.py`: bulge |
| people like puppets that hinge at the shoulders | first answered with more movement, which was wrong; then `bodyshare.py` |
| more movement than this medium has | `bodyshare.py`, and it refuses: `film.body` |
| seams at the joints, poor bodies in awkward poses | gates for joints and seams in our film, see STYLE.md |
| this man would not have hair like that | nothing. It belongs on his sheet, in words |
| a line that nobody has asked for and nobody answers | a list with prompt, answer and consequence for every line; not part of a style |
