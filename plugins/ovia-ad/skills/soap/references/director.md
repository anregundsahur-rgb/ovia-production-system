# Director's script: from the writer's words to filmable takes

The script says what happens. The director's script says exactly how it is filmed. **The writer's words stay unchanged. Their visual notes are intent, not instructions**: keep the feeling they want, then direct it so the video model can film it.

## 1. Group the lines into takes
- One scene = one take of 25 to 35 seconds, filmed in one go with all its angles and hard cuts inside.
- About 75 spoken words at most in 30 s. A soap is acted, not read: leave time for faces that react. The check warns above 2.5 words a second and refuses above 2.9.
- One location in a take, two at most. Group neighbouring scenes that share the place and the people.
- Open and close loops: every line answers the question the last one opened and opens a new one; a hook ends on an open question; only the CTA closes everything. Spoken lines are never changed here: a flat line goes back to the script writer as a note.
- Each hook is its own take, 10 to 20 s. **Hook order:** frame 1 shows the wronged person. The usual opening is a calm wide of the room with everybody in it (about 2 s). A cheating hook opens on the hot scene, a shocking touch on the alarmed face that says the line. Who the rival is comes by about 7 s. Walking, rain and driving stay under 5 s together. The CTA is its own take.
- A time jump ("Two months ago", "Week 4") is a black card between takes, never text inside a clip.

## 2. What you add to the script
- **Angle by feeling.** A close-up on a hurt, the faces of the room on a shock, a wide when the room turns on her, a close-up of the villain reacting. Two neighbouring shots never share an angle, also from one take to the next.
- **The camera stands still.** Every angle is locked like on a tripod, in fights and crying too: no handheld, no shake, no zoom. Tension = nearer angles. A fight = the cuts come faster and nearer with every line. A smooth move only when somebody walks, or once for the payoff.
- **One feeling per scene**, named in one word before the shots. Every line gets a body action, and after the cruel line we see the one who heard it, 1 to 2 seconds, no words. Facing the ones who hurt her she is angry, not weepy; tears are held back, with one break in the whole ad.
- **Does it happen in real life?** Ask it of every shot: hands really touch what they hold, things stay where they were put, nobody reacts to something they could not have seen or heard.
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
Follow `${CLAUDE_PLUGIN_ROOT}/skills/soap/references/scene.md` exactly.

Only to finish an older batch: `"method": "workshop"` in batch.json uses `workshop.md`; no method at all uses `${CLAUDE_PLUGIN_ROOT}/shared/prompt-structure.md` and `example-long-take.txt`. Never start a new one that way.
