#!/bin/zsh
# Codex makes the stills, renders and edits for one batch after Claude wrote everything up to the render prompts.
#   scripts/codex.sh run <batch folder>     the press in CODEX_BRIEF.md, script to finished ads on the board; ends with CODEX_RESULT.md
#   scripts/codex.sh stills|render|edit <batch folder>
#   scripts/codex.sh fix <batch folder>     reads NOTES.md in the same Codex conversation; at most 2 rounds
# Model: $OVIA_CODEX_MODEL (default gpt-6-astra). Rules: scripts/codex/AGENTS.md.
set -eu
C="$(command -v codex || echo /Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex)"; M="${OVIA_CODEX_MODEL:-gpt-6-astra}"; H="${0:A:h}"
[[ -x "$C" ]] || { echo "Codex is not installed: install the ChatGPT app (Codex) or the codex CLI, then try again."; exit 2; }
STEP="${1:-}"; D="${2:-}"; [[ -n "$STEP" && -d "$D" ]] || { sed -n 2,5p "$0"; exit 2; }
D="${D:A}"; cd "$D"
case "$STEP" in run) need=(CODEX_BRIEF.md);; stills|render) need=(director_script.md batch.json prompts);; edit) need=(edit_brief.md spec.json);; fix) need=(NOTES.md .codex_thread);; *) echo "step must be run, stills, render, edit or fix"; exit 2;; esac
for f in $need; do [[ -e "$f" ]] || { echo "Missing $f: Claude writes it first."; exit 1; }; done
cp "$H/codex/AGENTS.md" AGENTS.md
SB=(-c 'sandbox_mode="workspace-write"' -c 'sandbox_workspace_write.network_access=true' -c model_reasoning_effort=high)
if [[ "$STEP" == fix ]]; then
  R=$(( $(cat .codex_round 2>/dev/null || echo 0) + 1 )); (( R <= 2 )) || { echo "Two fix rounds done: what is still open goes to the person."; exit 3; }
  echo $R > .codex_round
  "$C" exec resume --skip-git-repo-check -m $M $SB "$(cat .codex_thread)" "Fix round $R of 2. Read NOTES.md, fix each note within AGENTS.md, rerun every check, update EDITOR_REPORT.md." 2>&1 | tee -a codex.log; exit 0
fi
"$C" exec --json --skip-git-repo-check -m $M $SB -C "$D" "$( [[ $STEP == run ]] && echo "Read AGENTS.md, then CODEX_BRIEF.md: do that press end to end for this batch folder. Last, write CODEX_RESULT.md: first line DELIVERED or BLOCKED, then one plain line." || echo "Step: $STEP. Read AGENTS.md and do only the $STEP step for this batch folder. Stop when that step is done and its report is written.")" > codex_${STEP}_events.jsonl 2>> codex.log || true
tid=$(grep -o '"thread_id":"[^"]*"' codex_${STEP}_events.jsonl | head -1 | cut -d'"' -f4 || true); [[ -n "$tid" ]] && echo $tid > .codex_thread
echo "codex $STEP done; thread ${tid:-unknown}"
