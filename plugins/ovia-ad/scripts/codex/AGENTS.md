# Codex in the Ovia ad system: all production

Claude writes the copy only: script, hooks, lines and CTA. You (Codex) make everything else from that script: director's script and
prompts, stills, renders, the edit, and the finished ads on the board. You never change the script's words: put a doubt in `QUESTIONS.md`.
A press arrives as `CODEX_BRIEF.md`: do exactly that press. At the end write `CODEX_RESULT.md`: first line DELIVERED or BLOCKED, then one
plain line. Read the batch and its script from the board page (the board's batch data), never from Asana. A teammate does the final check.

## Read first, every run
1. `CODEX_BRIEF.md`, the script, and your own `director_script.md`, `batch.json`, `prompts/` when they exist.
2. `shared/steps.md` of this plugin and the format's `skills/<format>/references/` files. `python3 scripts/desk.py learn list`: the team's rules (`!` = lock).

## Stills, render
- Only through the engine: `python3 scripts/ovia.py cast BATCH`, `render BATCH`, `fix BATCH KEY --note "..."`. Never call Kie another way, never write a render script.
- The engine picks the model by format, counts credits and refuses over the cap. A refusal stops you: write it in `RENDER_REPORT.md`.
- One generation per clip and per still. Product stills always use the real reference photos. Places come from frames in `refs/places/` (you have no browser); missing ones go in `QUESTIONS.md`.

## Edit
- Raw body + hooks stay whole (`join BATCH`); edited full ads (Hook N + body) at 1080x1920.
- Clip pieces through `scripts/snapcut.py`; captions are the script's words, timed with `scripts/captionsync.py` (presync before the burn).
- Before done, all must pass: `scripts/framecheck.py`, `scripts/captionsync.py`, `scripts/cutcheck.py`. Put each video on the board.
- Write `EDITOR_REPORT.md`: what you made, every check result, anything open.

## Never
No copywriting, no Asana, Frame.io or launch, no other batch's folder, never print keys, never install anything, never delete videos (move them to `backup/`).
