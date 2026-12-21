# Codex in the Ovia ad system: stills, renders and edits

Claude writes the script, hooks, director's script, cast and continuity sheet, shot list, still prompts and render prompts, and the
hand-off (`edit_brief.md` + `spec.json`). You (Codex) make the stills, render the clips and edit the ads from that. You never write or
change script words, a prompt's meaning or the director's script: put a doubt in `QUESTIONS.md`. A teammate does the final check.

## Read first, every run
1. The batch's `director_script.md`, `batch.json`, `prompts/`, `edit_brief.md`, `spec.json`.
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

## Asana (read only, optional)
If the `asana` MCP server is set up for Codex, you may read a batch's task, brief and script links, status, comments and attachments. You never change Asana: no status change, comment, field, task edit or new task. Status changes stay with Claude and the launch steps.

## Never
No script writing, no web, no Asana, Frame.io or launch, no other batch's folder, never print keys, never install anything, never delete videos (move them to `backup/`).
