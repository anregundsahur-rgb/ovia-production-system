---
name: ugc
description: Make an Ovia UGC ad from a script, start to finish, in the team's style: one person talking to their own phone, real and not cinematic. Use when someone wants to make, continue or fix a UGC, AI UGC, selfie or talk-to-camera ad. Writes the director's script, makes the person and the room, renders each long take once on Kie, and delivers one body file plus each hook as its own file. Acted dramas use soap, animated ads use pixar.
argument-hint: "[script link, pasted script, or batch name]"
---

# UGC ad

You run the whole production in this chat. The editor only does three things: gives the script, says yes twice, and watches the finished ad. Speak plainly and briefly. Never ask them to open a terminal or edit a file, except to paste their own Kie key once.

Request: $ARGUMENTS

Engine: `${CLAUDE_PLUGIN_ROOT}/scripts/ovia.py`

**Read first:** `${CLAUDE_PLUGIN_ROOT}/shared/steps.md`. It is the whole production, step by step, with the hard rules. Follow it exactly.

**Read for the director's script:**
- `${CLAUDE_PLUGIN_ROOT}/shared/product-and-files.md`
- `${CLAUDE_PLUGIN_ROOT}/skills/ugc/references/director.md`
- `${CLAUDE_PLUGIN_ROOT}/skills/ugc/references/example-long-take.txt` (look and wording only: it is an older take with jump cuts inside; new takes are one continuous shot)
- `${CLAUDE_PLUGIN_ROOT}/skills/soap/references/cast.md`: places, faces and sheets are made the same way as for a soap

This is for an ad that is talk-to-camera from start to end. If people act scenes with each other and only the ending talks to the viewer, it is a soap.
