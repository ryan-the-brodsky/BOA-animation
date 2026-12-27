# Credits and foreign material

The programs, texts and drawings were made by Claude Opus 5.6 and GPT-6.3 Astra under the direction of one person, in December 2026.

| Material | Where | From | Terms |
|---|---|---|---|
| Bodies and hands | `scripts/stage/body.npz`, `Body.blend` | MakeHuman, brought to the measures of de Leva 1996 and ANSUR II 2015 | CC0, text in `scripts/stage/LICENSE-body-CC0.md` |
| Recorded movements | `scripts/stage/gaits.json`, `scripts/stage/movements`, `assets/natural`, and as numbers in `scripts/living.py` | CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. Converted to BVH by Bruce Hahne | "may be copied, modified, or redistributed without permission"; may be part of a product that is sold, but the data themselves may not be sold, "even in converted form" |
| How a hand closes round a thing | `assets/natural/holds.json` | Averages of 459 grips of 28 people from ContactPose (S. Brahmbhatt, C. Tang, C. D. Twigg, C. C. Kemp, J. Hays: ContactPose, a dataset of grasps with object contact and hand pose, ECCV 2020), contactpose.cc.gatech.edu. None of its 3D models is in here | MIT licence, text in `scripts/stage/LICENSE-grips-MIT.md` |

A spring for each part of the body (`scripts/living.py`): idea from a second film made with this skill.

The numbers of professional films were measured on public domain and Creative Commons films, which are named in `scripts/filmstats.py`. No picture of them is in here.

The numbers of the two measured styles were read off stills and short clips of the works listed in `references.json` of the kit `anime-elegant` (a plugin of its own, `kits/anime-elegant` in this repository), and off four cartoons of 1941 and 1942 (The Mad Scientist, The Magnetic Telescope, Electric Earthquake, Showdown). Those works belong to their makers, who have nothing to do with this plugin. No picture, clip or sound of them is in here, no person and no costume. The proportions of the hands in that kit were read off fourteen hands in television anime under a grid.
