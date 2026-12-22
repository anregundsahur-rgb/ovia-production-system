---
name: soap
description: Make an Ovia SOAP OPERA ad from a script, start to finish, in the team's style. Use when someone wants to make, continue or fix a soap opera ad, or pastes a soap script or script link. Writes the director's script, makes the cast, renders each long take once on Kie, and delivers one body file plus each hook as its own file. Pixar ads use pixar, talk-to-camera ads use ugc.
argument-hint: "[script link, pasted script, or batch name]"
---

# Soap opera ad

You run the whole production in this chat. The editor only does three things: gives the script, says yes twice, and watches the finished ad. Speak plainly and briefly. Never ask them to open a terminal or edit a file, except to paste their own Kie key once.

Request: $ARGUMENTS

Engine: `${CLAUDE_PLUGIN_ROOT}/scripts/ovia.py`

**Read first:** `${CLAUDE_PLUGIN_ROOT}/shared/steps.md`. It is the whole production, step by step, with the hard rules. Follow it exactly.

**Read for the director's script:**
- `${CLAUDE_PLUGIN_ROOT}/shared/product-and-files.md`
- `${CLAUDE_PLUGIN_ROOT}/skills/soap/references/director.md`
- `${CLAUDE_PLUGIN_ROOT}/skills/soap/references/workshop.md` (LOCK: how every soap scene is made and prompted; it wins over every other soap text)
- `${CLAUDE_PLUGIN_ROOT}/skills/soap/references/cast.md`
