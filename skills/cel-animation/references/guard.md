# The guard: hooks keep the order

The plugin checks each step as you work. In Codex, review the five hooks under `boa-animation@boa-animation` in **Settings → Hooks** or `/hooks`. Each one calls the plugin’s `hooks/guard.sh`. A hook listed under a project folder belongs to that project. Trust only the hooks you have reviewed.

When a session starts in a film folder, the guard tells the agent “boa-animation guard is active.” Where a film already has measurements it also names the next step.

**draw → measure → let others look → repair → look again → print → look at the print → hand over**

| When | What happens by itself |
|---|---|
| a storyboard, a chart, a person, a place changes | it counts as not measured and not looked at |
| a turn ends in which something changed | the programs measure it. A fault, or a piece that only its maker has seen, keeps the session at work, with the one next command: up to three times, as long as something is done about it |
| it stops all the same | the person reads what is open |
| a drawer, planner or sound maker hands in | the gate of the page is run. What fails goes back to them, twice; then the page goes to somebody else, and the third one hears "another staging" |
| somebody prints with `--anyway` | the person is asked |
| a movie of the film is joined, opened, copied out, uploaded or sent, with whatever tool | it is measured first, if the style of the film has measured its movement (`limited.py`). 30 seconds with too much movement, or more than half full of shots that glide (three or more), are refused; one shot that glides is only named. Only a reason in the storyboard lets it through, and it is said every time |
| somebody writes a result by hand, or a helper changes a limit | refused |

`cel line next FILM` names the one next step at any time. **Without hooks**, the programs still check the work. `night.py print` refuses while a fault stands, and a film in full size of which not every piece has been looked at is called `preview_…`.

**Stop only for a reason, and say it.** The person asked for a part, or has to decide first? Then stop, and write plainly what is drawn and what nobody has looked at. "Finished" is what `cel line done` says, nobody else.

## A film with a machine of its own

`FILM/line.json`:

```
{"guard": {"watch": ["shots/*.py", "sets/*.py"], "locked": ["press.py print", "join"], "measure": "python3 checks/ready.py"}}
```

`watch`: the files a drawing is made of. `locked`: parts of the commands that print or hand over; they wait until `measure` ends with 0. Its last lines are read out as the faults. `"times": 1` reminds once instead of three times, `"guard": false` switches it off. `measure` is told what it is about: `CEL_EVENT` is `before` (a command waits, it stands in `CEL_COMMAND`) or `end` (of a turn, `CEL_CHANGED` names the files). So a studio with several films in one folder asks only for the one that is meant, and a change in the sixth film does not hold up the second.

The session may stand in another folder: a command that goes into the film first (`cd FILM; ...`) is found, and what a session has touched is remembered until its turn ends.

**Several films in one folder?** Its `line.json` may also hold what is decided once for all of them: `"about": {"watch": ..., "ears": ..., "bible": "BIBLE.md"}`, who outside may see and hear them (`outside-viewer.md`), and their bible (`project-folder.md`). What a film says in its own `about.json` goes first.

**Let the program that prints ask as well.** Install the plugin to get the hooks. Copying the skill folder alone leaves them out. In one day we forgot three checks. Now our press asks them itself, and going on without them costs a written reason.

## Why it is there

Our test scene lay on the client's page while the line said "0 of 7 shots have passed, 5 faults". Nothing forced anybody to listen.

More lessons, from a film of 22 minutes:

- **A check is worth what it finds among real faults.** 75 shots had cuffs like stickers, and twice "all done" was said too early. The question that should have seen them had found 13 of 13 planted faults. Of 62 real ones it found 2. It asked whether something is good; the new one (`cuff`) asks which line is drawn there, and finds 52 (`line.md`, "A new gate"). The question about two sides of a cut: 11 of 12 planted, 15 of 51 real. So `measured` in a question says of which kind its number is.
- **Measure the finished thing, not the plan.** Twenty shots had lost their movement on the way into the film. The plan, which was measured, had it.
- **Every print is laid beside the last one.** The gate `lost` names what stands still or jumps in a shot that nobody has touched.
- **Show the place large, beside the overview.** With one small picture of the person every checker had passed an arm torn out of its shoulder; with both shoulders large beside it every one named it (`torn`, `joined`).
- **Two who see it make a fault.** One checker looks at everybody, a second one only at whoever was named, among healthy ones. On 94 sound pictures never two agreed on a false claim.
- **Print only what is clear, from a copy of the code.** The program that prints compares its copy with what was looked at, piece by piece. The rest waits for the repair; nobody waits for the whole film.

`cel guard log FILM` counts how often it has spoken and how many pages were right afterwards. Tried with 40 played cases and in real sessions: the end of a turn holds up and lets go as written here. When a helper hands in, the hook runs there too; that it sends a page back has only been played.
