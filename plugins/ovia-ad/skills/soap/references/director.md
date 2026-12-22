# Director's script: from the writer's words to filmable takes

The script says what happens. The director's script says exactly how it is filmed. **The writer's words stay unchanged. Their visual notes are intent, not instructions**: keep the feeling they want, then direct it so the video model can film it.

## 1. Group the lines into takes
- One take = up to 30 seconds, filmed in one go with hard cuts inside, and every take starts with a 2 s wide shot that the edit cuts away.
- About 75 spoken words at most in 30 s. The check warns above 2.5 words a second and refuses above 2.9.
- One location in a take, two at most. Group neighbouring scenes that share the place and the people.
- Open and close loops: every line answers the question the last one opened and opens a new one; a hook ends on an open question; only the CTA closes everything. Spoken lines are never changed here: a flat line goes back to the script writer as a note.
- Each hook is its own take, 10 to 20 s. The CTA is its own take.
- A time jump ("Two months ago", "Week 4") is a black card between takes, never text inside a clip.

## 2. What you add to the script
- **Camera by mood.** A push-in on a hurt, a crash-in on a shock, a wide when the room turns on her, a close-up of the villain reacting. Two neighbouring shots never share an angle, also from one take to the next.
- **The camera follows the energy.** Calm moments (talking, setup, quiet): light handheld with a small natural sway, pans from the speaker to the listener. A still shot only for a deliberate freeze, one a scene at most. Tension rising (an argument starts, a cold look): "subtle handheld, small natural shake". Action or shock (a slap, a glass smashing, storming out, a fall, the betrayal revealed): "handheld, natural shake, the operator follows the action", with a whip pan or crash zoom on the hit, like a documentary. The payoff reveal (her transformation walk-in): smooth again, a dolly or orbit, so the calm after the shake feels powerful. Never write just "shaky".
- **Her body.** The lead starts FAT (double chin, belly) and it shows in medium and full shots. After, she is THIN and stunning: about 125 pounds, US size 2 to 4, glamorous. Never average or soft. Say it in every take she is in.
- **Listeners stay alive.** Every beat says what the person not talking does.
- **An outfit line for each person at every location.** Clothes bleed between places otherwise.
- **Story beats that always land:**
  - Cheating-husband hook: open on his hot scene, her reaction comes second.
  - The reveal: the villain freezes, stares, and walks to her mesmerized; the others stare too. Only then her line.
  - "You were bigger than me" / "I used to be": right after it, a short close-up of her alone, at the old size.
  - Whoever asks about the drink, or is handed it, is clearly overweight.
  - CTA: she talks to the camera like a phone selfie, not cinema. Add a take of the pink drink being made in the same room.

## 3. Voice-over or spoken?
- Dialogue is acted on camera, one speaker per line, each line once.
- **Voice-over plays over the picture and nobody's lips move.** Write it as `NAME (voice-over, lips closed): "line"`, over hands, a back, a wide or an object. Never over a shot where she faces the camera talking.

## 4. The product, the wording and the files
Read `shared/product-and-files.md`.

## 5. The take prompt
Follow `${CLAUDE_PLUGIN_ROOT}/skills/soap/references/workshop.md` exactly: place photos, room test, character videos, then the short plain scene prompt.

Only for a soap batch without `"method": "workshop"` in batch.json (made before 2026-12-23): finish it with `${CLAUDE_PLUGIN_ROOT}/shared/prompt-structure.md` and `example-long-take.txt`. Never start a new one that way.
