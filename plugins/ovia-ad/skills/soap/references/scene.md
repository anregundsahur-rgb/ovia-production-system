# One scene, one clock, one generation: how every soap scene is made (LOCK)

For every soap opera scene, hook and story b-roll with people. Not for Pixar, UGC or the talk-to-camera CTA. Where another soap text says something else, this page wins.

A new soap batch has `"method": "scene"` in batch.json and `check` holds you to it. A batch with `"method": "workshop"` or no method was started before this version: finish it the way it began (`workshop.md`), and never remake finished clips because of this page.

## The idea
- The scene is played ONCE, on ONE clock, like actors on a stage. So when the camera changes, everybody is where they were one frame before. When every angle is its own clip, people jump back to an old spot after a cut.
- **One scene = one take, with all its camera angles and hard cuts inside.** 25 to 35 seconds. Longer: split it at a cut into two takes.
- The script gives only the **words**. Its visual notes are the feeling, not the staging: stage the scene yourself so it makes sense.
- Write down everything the model would have to guess: where people stand, where they look, where each prop is, in which second.

## How to write a scene
1. **One main thought and one feeling.** What is this scene for? What does each person want, what do they know, who hurts whom? Name the feeling in one word. Every shot serves it. A gag or a pretty picture that breaks it is out.
2. **Where.** Who is left, who is right, which way they look, which wall is behind whom. People walk only where the story sends them.
3. **Words first.** Put every line at its second: 2.5 to 3 words a second, a real pause after the worst line. Too much empty time and the model repeats lines or makes up new ones.
4. **How many angles, and why.** Decide it before any shot and write it at the scene in director_script.md: `angles: <few | normal | many | one held>, because <what we should feel>`.

| Scene | Angles | Shots in 30 s | Feeling |
|---|---|---|---|
| few: quiet pain, a secret, two people | 3 that keep coming back: the wide, one face, the other face | 8 to 12 | near, nowhere to hide |
| normal: people talk | starts wide, comes nearer as it heats up | 12 to 15 | clear, tension grows |
| many: a reveal, a fight, a crowd | a new angle or a new face each time | 14 to 18 | shock, chaos |
| one held: the worst silent moment | one still shot of 3.5 to 4.5 s, nobody talks, once in the whole ad | inside one of the scenes above | we feel it with them |

5. **One small thing per shot.** One action or one short line, 1.3 to 4 s. Between lines a silent face that reacts.
6. **One line = one camera**, from the first to the last word, on the one who talks. The angle changes only between lines. The listener's reaction is its own silent shot.
7. **Room to cut.** Closed lips for a moment before the first word and after the last. Shot length = words / 2.8 + 0.6 s. `check` refuses less than 0.3 s of room.
8. **Every angle has a reason.** The first words of a shot say the angle. Nearer as the scene gets worse; the nearest shot is kept for the line that hurts most. Never the same angle twice in a row. All cameras stay on one side of the two people.
9. **Props.** One line for each important thing: where it is from second 0 to the end. Name it in every shot where we see it, or it goes missing.
10. **Acting is seen.** Every shot has an action that shows the feeling: a palm on the table, a finger on the photo, sitting back as if slapped. Every spoken line says how it is said ("hard, low, angry"). A page full of "calm", "quiet" and "polite" gives a flat film.

## The camera
- **Every camera stands still, like on a tripod.** No handheld, no shake, also in fights and crying. Energy comes from the acting, nearer angles and faster cuts.
- Another angle = a hard cut, never a pan from face to face or a tilt from hands to a face.
- The camera moves only when somebody walks, or once for the big moment. Say where the move starts and ends.
- Shot types: wide, two-shot, over-the-shoulder, chest up, close-up, insert, establishing, extreme wide, full, three-shot, point of view.

| Line or silence | Camera that works | Why |
|---|---|---|
| two people whisper a plan | two-shot, front | the secret is between them |
| she comes in, nobody talks | her heels, the faces of the room, only then she herself | the entrance is held back |
| a sweet lie | over the shoulder of the one who hears it | we read the lie from that side |
| the word that turns the scene | close-up, then hold | we see it arrive |
| the shock after it | one face after the other, the nearest person first | the news travels |
| the line that hurts most | the nearest shot of the scene | nothing distracts |
| the end | the one who lost, alone | who won is clear without a word |

**A reveal lives on the faces.** About a quarter of the scene is faces that see it, and nobody talks. Everybody reacts differently, and every shot says whose face it is and what it does.

## Pictures and voices
- `refs`: one clean picture for each person in that day's clothes, one for each side of the place that is seen, taken from where the camera stands, and the real product photo. Nine at most were tested. Every picture starts from a real photo, never from words alone.
- **Voices.** A new person: a few words in the prompt how the voice sounds. After the first good clip, cut the voice out once: `sample BATCH TAKE NAME START END` (at least 2 s in which only that person talks). It saves `refs/VOICE_NAME.wav`. From then on every take of that person lists it: `"voices": ["refs/VOICE_DANA.wav"]`, Audio1 in the prompt is the first one. So render the first scene with a new person before the other scenes with them: `render BATCH LT1`.
- A person in two different sizes keeps the same voice.

## The prompt
One opening line, then five blocks with exactly these headings, and each shot on ONE line:

```
One complete scene of 14 seconds filmed by several cameras, joined by hard cuts. The action runs on without a break: at every cut everybody is on the same spot, in the same step and pose, only seen from another angle. Every camera stands on a heavy tripod: no handheld, no drift, no zoom. A live-action American TV drama, real skin with pores, natural winter sunrise light.

REFERENCES
Image1 is the kitchen, looking at the back wall behind Dana. Image2 is the same kitchen, looking at the fridge wall behind Ray. Image3 is DANA, 47, slim, short brown hair, green blouse. Image4 is RAY, 50, very heavy, round belly, gray T-shirt. The gray backgrounds and the poses of the people pictures never appear.
Voices: Dana warm and quick, a little hoarse. Ray low and level.

WHY THIS HAPPENS
Ray got up early and found a letter she never told him about. Dana comes down to breakfast, happy, with no idea. He is hurt and holds it in; she thinks he is joking.

WHERE EVERYBODY IS
Ray sits at the round table on the right of the frame, looking left at her, the fridge wall behind him. Dana stands at the counter on the left, looking right at him, the back wall behind her. The letter lies on the table in front of him.

TIMELINE
0.0-2.0s SHOT 1. Wide of the whole kitchen, in front the letter on the table: Ray on his chair at the right, Dana at the counter at the left, fastening an earring. Nobody speaks.
2.0-4.6s SHOT 2. Dana, chest up, standing at the counter, eyes on Ray, surprised and cheerful. DANA (warm, quick): "You are up early."
4.6-6.4s SHOT 3. Insert: his right hand turns the letter round on the table with one finger. Nobody speaks.
6.4-10.0s SHOT 4. Ray, close-up, sitting, the fridge wall behind him, eyes on Dana, jaw tight. RAY (low, level, hurt): "When were you going to tell me?"
10.0-14.0s SHOT 5. Dana, close-up, standing: her eyes go down to the letter, her smile goes, she puts her right hand flat on the counter. Nobody speaks.

THE SAME IN EVERY SHOT
Faces, hair, clothes, bodies and the place. One letter, on the table in front of Ray from second 0 to 14. Exactly two people. Each line is spoken once, word for word, only by its own speaker; everybody else keeps the mouth closed. Nobody looks into the lens.
SOUND: the voices, clean and close; a clock, a chair; no music.
No slow motion, no fades, no zooms, no text, no subtitles, no logos.
```

- Every spoken line as `NAME (how): "line"`, in the shot where it is said. No other quotation marks in a shot.
- Short and plain wins: about 3,000 to 6,000 letters. Not the long block structure of shared/prompt-structure.md; that one is for Pixar.

## The next part of a scene
Part 2 starts from real frames of part 1: the last frame, the wide, each face angle, the place where a prop stands. Put them first in `refs`, each with a few words what it is. `WHY THIS HAPPENS` says "goes on in the very next second after Image1". The first shot is another angle than the last frame. Look where the props really ended and write that, not what was planned.

## Mistakes we had, and what fixes them
| Mistake | Why | Fix |
|---|---|---|
| she jumps back after a cut | every line was its own clip | one scene, one generation |
| the camera changes in the middle of a sentence | the line was split over two shots | one line = one camera |
| a prop is missing at the start | shot 1 named it only at the end | name it first in shot 1, then in every shot where we see it |
| the camera pushes in on "leans in" | the word moved the camera | write that only the person moves |
| "run" looks like walking | too weak | "sprints, arms pumping" |
| the wrong wall behind somebody | the shot did not name the wall | name the wall in the shot |
| paint is gone from her back | only the front was described | describe the back too |
| red patches on a face | "red, wet eyes" and "furious" together | "wet eyes, the skin keeps its natural even colour" |
| she smiles too early | a laugh later in the scene leaks forward | "does not smile once before second 28" |
| one hand becomes two after a cut | the next shot said only "her hand" | "only her right hand", in both shots |
| eyes in the lens | nobody said where they look | write where the eyes go in every shot |
| a line is not said | the speaker was seen only from behind | the whole line stays on the speaker's face |
| a small head floats between two people who kiss | somebody stood behind the gap | behind the two of them only the empty wall |

This makes mistakes fewer, not zero. Crowds, long walks and real fights are the weak spots. Not solved yet: somebody who is far away sometimes already shows up close in the shot before the walk.

## After the render
Look at real frames of every shot: faces, hands, props, walls, who says which line, and whether the camera stands still. Ask of each one: does this happen in real life? Name every fault with its second. The editor decides about a fix.
