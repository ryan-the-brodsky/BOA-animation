# The measured numbers in one place

"Studios": measured in professional films. "Limit": where our program speaks up, wider, because good scenes differ. Aim at the studios.

| What | Studios | Limit | Who checks |
|---|---|---|---|
| **Cuts** | | | |
| Average shot, seconds | 2.9 to 7.3; three scenes with talk 3.4 to 8.8 | talk 5 to 8, quarrel and comedy 4 to 7, action 2 to 5; longer only gets a LOOK | `board.py check` |
| How unequal the lengths are (spread through average) | .62 to .83 | at least .45 | `board.py check` |
| Cuts that stay in the same painting | 0 to 5 % | 20 % | `board.py check` |
| Shots with a moving camera | 22 to 63 %, mostly pans over a journey | 1 in 8, for talk lower on purpose; one push in a scene | `board.py check` |
| **Life** | | | |
| Time in which only something small moves: mouth, eyes, a finger | 2 to 25 % of a film, in talk 3 to 20 % | a body changes at least every 4 seconds | `board.py film`, `night.py check` |
| Time in which nothing moves | 4 to 14 % of a film, in talk 9 to 55 % | by the heat of the scene, below | `board.py check`, `night.py alive`, `filmstats.py --heat` |
| The same, who talks or listens | | 8; "quiet" free | `night.py alive` |
| New drawings a second in the whole picture | 16 to 20 | by heat; ours with 12 was "not fluid" | `night.py alive`, `filmstats.py` |
| Time in rests of 8 pictures or more | 4 to 21 % | 20 %; ours had 26 | `filmstats.py` |
| **Movement** | | | |
| New drawings a second, one person who moves | 12 | on twos, so 12; ones for a whole fast part and when the camera follows | `chart.py check`, `board.py film` |
| Drawings in one movement | a fall 17 in 21 pictures | by kind: nod 4 to 8, gesture 7 to 17, sitting down 14 to 30, fall 16 to 36 | `chart.py kinds` |
| Who gets a new drawing | 93 % of the steps are drawn anew | everybody who moves more than .35 of a head | `chart.py make`, `movement.py` |
| Largest step, share of all change | 13 % | 25 %, not for blows and falls | `chart.py check`, `movement.py` |
| Longest wait for a new drawing in the 16 pictures after the largest step | 1 picture | 4; aim at 2 | `chart.py check`, `movement.py` |
| Drawings that stay longer or shorter than their neighbours | 0 % | 1 in a movement | `chart.py check` |
| Movements with a stiff trunk | 3 of 23 | none: hips or chest turn 4 degrees or more | `chart.py check` |
| Speed of a movement, height of the picture a second | 21 to 28 % in six of seven films | no limit, only the length by kind | you, in the clip |

**Heat,** in the storyboard `"heat": "talk"` (`scripts/heat.py`). Only talk rests on measurements.

| | quiet | talk | tense | wild |
|---|---|---|---|---|
| Nothing moves, plan / film, % | 45 / 25 | 30 / 15 | 20 / 12 | 10 / 8 |
| New drawings a second | 10 | 14 | 16 | 18 |
| Nothing new, seconds | 6 | 4 | 3 | 2 |
| Hand at chin, glasses, hip, seconds | free | 2 | 2 | 2 |

**How sure is this?** Cuts and life: seven whole films from 1941 to 2023 with little talk. Movement: 23 to 33 movements, nearly all from one action series of 1941 and 1942. The fall is a single one. Drawings by kind come from teachers and recordings of people.

**Measure any film the same way,** one you admire and your own: `python scripts/filmstats.py FILM --name X --out FOLDER --sheet`. In our example film nothing moves for 63 % of the time: copy its form, not that.

**To change a limit,** change it in the program: `scripts/board.py` (top), `scripts/chart-limits.csv`, `scripts/movement.py` (LIMITS). `scripts/selftest_boards.py` compares this page with them.
