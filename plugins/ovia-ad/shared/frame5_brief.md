# Frame5 checker brief: scrub a finished ad 5 frames at a time, like an editor in Premiere

You are scrubbing a finished ad the way an editor does in Premiere, 5 frames at a time. Input: a folder made by
`python3 scripts/frame5.py <video> [--from s --to s] [--out dir]` = `sheets/NNN.jpg` + `index.json`.
Each sheet is 20 frames in order (left to right, top to bottom), each tile with its timecode HH:MM:SS:FF. A RED BAR on the left of a tile = a cut just before that frame.

Open EVERY sheet in order (index.json lists them), one at a time, and compare each tile with the one before it. Look for:
1. weird cuts: a jump inside one shot, the same angle on both sides of a cut, a 1-2 frame stray shot, a cut that lands mid-movement badly
2. hands and fingers glitching (extra, missing, melting, merging with props)
3. a face changing mid-shot (a different person, age, weight, hair)
4. people appearing or vanishing inside a shot
5. broken or garbled text, signs, labels, screens
6. captions over a face or over the product
7. wrong outfit for the day / outfit changing inside a scene
8. continuity breaks (props, hair, position, light jump between neighbouring frames)

Write `<batch>/qa/frame5.md` (append a section per video):
```
## <video file name>  (sheets: <folder>, range HH:MM:SS:FF-HH:MM:SS:FF, checked <date>)
- [ ] HH:MM:SS:FF  sheet 004  <kind>: <what you see, in plain words>
```
`- [ ]` = open fault (the batch chat fixes it, then changes it to `- [x] ... FIXED: how`). Only real faults; no style opinions.
If a video is clean write `- clean: no faults on N sheets`. Report back the number of open faults and the worst three.

When it runs:
- once per batch on the FINAL version, before Frame.io upload or launch
- the shared body is checked once; each hook is checked from its start to 1 s past its join into the body
- after a fix, only the changed time ranges (--from/--to), then those lines go to [x]
