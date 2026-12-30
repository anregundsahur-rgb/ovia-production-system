# OLD: the Workshop method (2026-12-23), only to finish a batch that has `"method": "workshop"`

New soap batches use `scene.md`. In an old batch too: no handheld and no shake any more, every camera stands still.

Tested on one kitchen scene made three ways: this one kept the room, the props and the faces, and the camera moved. It is the way for every soap scene, hook and story b-roll. Not for Pixar, UGC or the talk-to-camera CTA. Where another soap text says something else, this page wins.

A new soap batch has `"method": "workshop"` in batch.json and `check` holds you to it. A batch made before this version has no such line and is finished the old way; do not add it halfway, and never remake finished clips because of it.

## Make these first
1. **Place photos** (in `cast`): one photo of every wall the camera will look at, at an angle: `KITCHEN`, then `KITCHEN_RIGHT` with `cast/KITCHEN.png` as its reference, "the same room, looking to the right". One set per place and time of day. A wall without a photo is never shown: the model would invent it.
2. **Room test** (in `takes`, `"asset": true`, 4 s, refs = the place photos): the empty room in one pan over those walls. If an object jumps or changes, fix the photo before any scene.
3. **Character videos** (in `takes`, `"asset": true`, 6 s, refs = that character sheet): one per person and outfit, made once and used in every scene. This sets the face, the body and the voice.

`render BATCH` makes only these the first time and stops. Look at every one, show them to the editor, then run `render BATCH` again for the scenes.

Room test prompt:
> A real family kitchen at sunrise, exactly as in Image1; looking to the right it is exactly as in Image2. The kitchen stands empty. Single continuous take, no cuts, real time, 4 seconds. The camera stands near the table at chest height and pans steadily from the left to the right: [everything it passes, in order]. Everything stays exactly where the two images show it; every object exists once. Quiet room. No music.

Character video prompt:
> DANA, 47, [body and size], exactly as in Image1: face, hair, body size and clothes. VOICE: [age, accent, texture]. Plain light grey background, soft even light, real skin with pores. 6 seconds, two shots, one hard cut at 3.5 s. Exactly one person.
> SHOT 1 (0-3.5s): close-up of the face at a three-quarter angle, eyes to someone just beside the lens, talking in a relaxed natural way: "I grew up two streets from here, you know."
> SHOT 2 (3.5-6s): the full body from head to shoes, standing, silent, lips closed, turning once on the spot from the front to the back at a normal pace.
> No music, no text.

## The scene
- At most 30 seconds, about 75 spoken words. Longer scenes are two takes, each with everything it needs.
- `refs` = place photos, then the character sheets, then the product. `videos` = the keys of the character videos, in the order Video1, Video2. A shot with no person in it: `"nobody": true` and no videos.
- **SHOT 1 is a 2 s wide shot** of the whole place with everybody where they belong and nobody speaking. It tells the model where everything stands. The edit cuts it away, in the hooks too; the raw file keeps it.
- **The camera moves in every shot.** Light handheld is the normal way for talking; pans go from the speaker to the listener, or from a face to the hands. Say where each move starts and ends and what causes it. Fights: stronger handheld, the operator follows. A still shot only for a deliberate freeze, one a scene at most. Never "slow" and never only "shaky".
- Short and plain wins: about 3,000 to 4,500 letters. Do not use the long block structure of shared/prompt-structure.md; that one is for Pixar.

## The prompt
One opening line, then five blocks with exactly these headings, and each shot on ONE line:

```
A live-action American TV drama scene, handheld camera in every shot, real skin with pores, natural winter sunrise light. 14 seconds, four shots, hard cuts at 2, 6 and 10 seconds. Real time. No music, only natural sounds.

REFERENCES
Image1 is the kitchen, looking at the back wall. Image2 is the same kitchen, looking to the right at the fridge wall. They show how the place looks and where everything stands; the film builds its own camera angles.
Video1 is DANA: her face, body, clothes, voice and way of speaking. Video2 is RAY: his face, body, clothes, voice and way of speaking. Image3 and Image4 show their clothes and full bodies. The grey background, the poses and the words of these references never appear.

WHAT IS HAPPENING
Ray got up early and found a letter she never told him about. Dana comes down to breakfast, happy, with no idea. He is hurt and holds it in; she thinks he is joking.

WHERE EVERYBODY IS, IN EVERY SHOT
Ray sits at the round table on the RIGHT of the frame, looking left at her. Dana stands on the LEFT, looking right at him. The camera stays on the near side of the table. The letter lies on the table in front of him. They never look into the lens.

SHOT 1 (0-2s) wide shot of the whole kitchen, exactly the room of Image1: Ray on his chair at the right, Dana on the stairs at the left. Nobody speaks.
SHOT 2 (2-6s) over Ray's shoulder: Dana comes off the last stair fastening an earring; the camera pans with her; she sees him and stops. DANA (warm, surprised, eyes on Ray): "You are up early."
SHOT 3 (6-10s) close-up of Ray, sitting: he turns the letter round on the table with one finger; the camera tips down to the letter and back up to his eyes. RAY (quiet, level, eyes on Dana): "When were you going to tell me?"
SHOT 4 (10-14s) the camera pans from the letter up to a close-up of Dana, standing: her smile goes, and she puts one hand flat on the counter. No words.

THE SAME IN EVERY SHOT
One round brown table, four dark chairs, one white fridge with magnets, one coffee maker, two mugs, one letter. Dana is slim, Ray is very heavy with a round belly. Exactly two people. Each line is spoken once, word for word, only by its own speaker; no other words.
```

- Write sitting or standing in every shot, and name the small things on the table too: a person who stood and then sat, and mugs that vanished, were the only faults in the test.
- Every spoken line as `NAME (how, eyes on X): "line"`, in the shot where it is said. The last word ends half a second before the shot does.
- Body and size of each person in THE SAME IN EVERY SHOT, always.

## After the render
Put one still of every shot of a place side by side with its photos. Say which shot drifted; the editor decides about a fix. In the edit, never cut a pause out of the middle of one moving shot: cover it with the listener or let it run.
