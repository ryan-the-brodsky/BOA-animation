# The measured numbers in one place

"Studios": measured in professional films. "Limit": where our program speaks up. It is wider than the middle of the studios, because good scenes differ. Aim at the studios.

| What | Studios | Limit | Who checks |
|---|---|---|---|
| **Cuts** | | | |
| Average shot, seconds | 2.9 to 7.3; three scenes with talk 3.4 to 8.8 | talk 5 to 8, quarrel and comedy 4 to 7, action 2 to 5; longer only gets a LOOK | `board.py check` |
| How unequal the lengths are (spread through average) | .62 to .83 | at least .45 | `board.py check` |
| Cuts that stay in the same painting | 0 to 5 % | 20 % | `board.py check` |
| Shots with a moving camera | 22 to 63 %, mostly pans over a journey | 1 in 8, for talk lower on purpose; one push in a scene | `board.py check` |
| **Life** | | | |
| Time in which only something small moves: mouth, eyes, a finger | 2 to 25 % of a film, in talk 3 to 20 % | a body changes at least every 4 seconds | `board.py film`, `night.py check` |
| Time in which nothing moves | 4 to 14 % of a film, in talk 9 to 55 % | never longer than 4 seconds | `night.py check` |
| **Movement** | | | |
| New drawings a second, one person who moves | 12 | on twos, so 12; ones for a whole fast part and when the camera follows | `chart.py check`, `board.py film` |
| Drawings in one movement | a fall 17 in 21 pictures | by kind: nod 4 to 8, gesture 7 to 17, sitting down 14 to 30, fall 16 to 36 | `chart.py kinds` |
| Who gets a new drawing | 93 % of the steps are drawn anew | everybody who moves more than .35 of a head | `chart.py make`, `movement.py` |
| Largest step, share of all change | 13 % | 25 %, not for blows and falls | `chart.py check`, `movement.py` |
| Longest wait for a new drawing in the 16 pictures after the largest step | 1 picture | 4; aim at 2 | `chart.py check`, `movement.py` |
| Drawings that stay longer or shorter than their neighbours | 0 % | 1 in a movement | `chart.py check` |
| Movements with a stiff trunk | 3 of 23 | none: hips or chest turn 4 degrees or more | `chart.py check` |
| Speed of a movement, height of the picture a second | 21 to 28 % in six of seven films | no limit, only the length by kind | you, in the clip |

**How sure is this?** Cuts and life: seven whole films from 1941 to 2023, old or free ones with little talk. Movement: 23 to 33 movements, nearly all from one action series of 1941 and 1942, the trunk judged by eye. The fall is a single one. Drawings by kind come from teachers of the trade and recordings of people, not from these films.

**12 is one person.** The whole picture has 16 to 20 new drawings a second in studio films, because something is always alive somewhere. The cure is more life, not more in-betweens.

**Measure any film the same way:** `python scripts/filmstats.py FILM --name X --out FOLDER --sheet`. Do it with a film you admire before you begin, and with your own before you hand it in.

**The example film in `assets/example-film` is quieter than all of them:** nothing moves in 63 % of its time, one shot has only a mouth for seven seconds. Copy how it is built, not how little happens in it.

**To change a limit,** change it in the program: `scripts/board.py` (top), `scripts/chart-limits.csv`, `scripts/movement.py` (LIMITS). `scripts/selftest_boards.py` compares this page with them.
