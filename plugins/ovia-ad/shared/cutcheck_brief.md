# Cutcheck brief: check only the edit's cuts, frame by frame, like an editor in Premiere

You check ONLY the edit's cuts, never the AI footage itself. Input: a folder made by
`python3 scripts/cutcheck.py <video> [--words words.json]` = `sheets/NNN.jpg` + `index.json`.
Each sheet holds 5 cuts. Each cut is one row of 11 frames: 5 before, then the RED LINE, then the first frame after the cut and 4 more. Every tile has its timecode HH:MM:SS:FF.

Open every sheet in order. For each cut, look across the red line and before/after it for:
1. jump cut: the same shot or the same angle on both sides of the line
2. sliver / flash: 1-3 frames of a different picture just before or just after the line (a micro frame of another shot)
3. a repeated or skipped frame at the line (two identical tiles, or a visible gap in the motion)
4. a cut mid-motion that looks jerky
5. a cut mid-word (the row title says MID-WORD in red when the word times show it)
6. action that does not match across the cut (hand, head, prop position)
7. a caption or card that crosses the cut (half on one side)
8. a cut clearly too early or too late on the beat (the move or the line has not landed)

Soap CTA only: when cuts.json holds "cta" (its start second), the picture 5 percent nearer or wider at a cut inside the CTA is planned: not a fault for 1. Everything else is checked as always.

Write `<batch>/qa/cutcheck.md`, a section per video:
```
## <video file name>  (sheets: <folder>, N cuts, checked <date>)
- [ ] HH:MM:SS:FF  sheet 004 cut #17  <kind>: <what you see, plain words>
```
`- [ ]` = open (the batch chat fixes it, then writes `- [x] ... FIXED: how`). Only real cut faults. A clean video gets `- clean: N cuts, no faults`.
Report the number of open faults and the worst three.

When it runs: once per batch on the FINAL version, before Frame.io or launch. The shared body once; each hook from its start to 1 s past its join into the body (`--to`). After a fix only the changed range (`--from/--to`).
