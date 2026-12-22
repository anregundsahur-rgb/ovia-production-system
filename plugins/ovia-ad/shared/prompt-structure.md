# Video prompt structure: Pixar and Pixar song

**Not for soap (since 2026-12-23):** soap scenes use `skills/soap/references/workshop.md`. Ignore the soap lines below, except to finish a soap batch made before that.

This is the base format for every Pixar and Pixar song clip prompt. It is a Muse Video 2 prompt structure (a published Muse Video 2 recipe), with three things added that his recipes lack. UGC, talking head and hybrid keep their own skills.

Write the blocks in this order. Each block starts with its name in capitals and a dash.

## REFERENCES
One line per reference, in upload order. Each line says what that reference gives and nothing else.
- On Muse 2, write the tag as `@Image1`. On HappyWan, write `Image1` with no @.
- `R1 @Image1 — the place only: its architecture, materials, light and colours; every shot builds its own angle from its CAMERA line.`
- `R2 @Image2 — MAYA, <live-action actress / 3D animated film character>: face, hair, body and costume exactly as in this element.`
- For a cast sheet, add: its large portrait is the only face; the blank oval on the standing figure is never drawn; the grey studio of the sheet never appears.

## CRITICAL
What holds for the whole clip, numbered C1, C2 and on:
- **C1, cuts and shot lengths:** `C1 Four separate shots joined by hard cuts; shot lengths in seconds, in order: 3.6, 4.8, 3.0, 3.6`. A one-shot take says "one continuous shot, no cuts".
- **Scale and positions:** heights, distances and who stands where, e.g. "the dock stands half a metre above the water; he sits a metre below her".
- **Head count:** exactly N people, each exactly once, plus any named animal or extra. Nobody else is in the frame.
- **BODY AND SIZE (our addition; never tag-only):** one line per character with weight and shape in words, e.g. `C4 MAYA is very fat: about 260 lb, double chin, round full face, heavy arms, big soft belly; she stays this size in every shot.` A thin payoff is written the same way, e.g. "slim, about 125 lb, US size 2-4". Tag-only naming makes a fat lead come out thinner.
- **Outfit and props in this scene:** one line per character: clothes, what is in which hand, and its size.
- **Lines in order:** each spoken line once, in order, with the speaker's plain name, e.g. `C7 Two lines are spoken, each once, in this order: Dan: "Let's be calm about this." then Maya: "I am calm."`. A silent clip says: "Nobody speaks or sings; mouths stay closed."

## SCENE
Two or three sentences: the format ("a scene from a live-action American TV soap opera" / "a scene from a premium 3D animated feature film"), when and where, what has just happened, and what each person is doing to the other.

## FORMAT
"Multi-shot: exactly N shots, X seconds in all, hard cuts between the shots. Real time, every move at its full real speed."

## SHOT blocks, one per shot
The header is `SHOT n — <cut to / opening on> <shot size>, <who> in frame`. Then numbered lines:
- `n.1 START` The first frame, already inside the action.
- `n.2 ACTION` What happens, beat by beat. Our three additions go here:
  - **Eyelines (our addition):** where each person's eyes are while they speak and listen, e.g. "eyes down on Dan at the lower right of the frame". Nobody looks into the lens.
  - **Dialogue (our addition; his page has no dialogue recipe):** the line goes in the shot where it is spoken, in quotes, with the speaker named, in our form: `MAYA (flat and dry, eyes down on Dan): "I am calm. I'm holding your lunch."`. The name goes in capitals and the delivery and eyeline in brackets, so the line checks still find it. Say when it ends: "the line is finished 0.8 s before the cut".
  - Use more ACTION lines as needed: where each person is in the frame, which way the body turns, the hands, and "As <cause> — <reaction>".
- `n.3 OPTICS` The shot size, and where each head sits: "her head sits on the left third line of the frame for the whole shot". What balances the other side of the frame. The view in degrees ("about 45° view"). The angle: "the camera stands 40 degrees off her nose line, below her eyes, looking up".
- `n.4 CAMERA` Where the camera is, at what height, and its ONE move, with where it ends and what starts it (the camera-movement skill). A static shot is "locked". Never write "slow": name the move and its size.
- `n.5 LIGHT` The key light's source and direction on this shot, and what it does to the face.
- `n.6 SOUND` (optional) The sounds of this shot.
- `n.7 END` The last frame: where everyone is and where their eyes are. The next shot starts from this state.

## STYLE
Numbered S1, S2 and on:
- **S1 Look:** live-action soap opera (real skin with pores, shallow depth of field, cinema camera) or Pixar (stylised subsurface skin, big expressive eyes, real cloth weight, global-illumination bounce, big readable acting).
- **S2 Camera style:** soap: the camera follows the energy, and this line names which shots are handheld. Calm = locked tripod or slow push-in. Tension = "subtle handheld, small natural shake". Action or shock = "handheld, natural shake, the operator follows the action", whip pan or crash zoom on the hit. Payoff reveal = smooth slow dolly or orbit. Never just "shaky". Pixar: smooth, fluid, mood-led, every move eased. Every shot has its own angle and height (never the same angle twice in a row). People are pinned on a third line, and a named thing balances the other side.
- **S3 Light:** one key source and one fill for the whole clip, and they hold on every cut.
- **S4 Colour 70/20/10:** "70% <main tone>, 20% <shadows / secondary>, 10% <named accents>". Put the pink cup in the accents when it is in the clip.
- **S5 Air:** a named breeze or movement that runs to the last frame. Spray, dust or smoke only where a cause is named.
- **S6 Acting, and nobody plays to the camera:** "nothing is performed for the camera: they look only at each other." Then for each person: wants / because / against / plays it as. Reactions start before the partner's line ends; the eyes move first and the head follows.

## LOCATION
What is near the camera and what is far. The side of the line the camera stays on, and the screen direction that holds on every cut. Then **the world keeps moving**: "The world here keeps moving the whole time, in every shot, behind and around the people: <three named living things>. In close shots this life goes on behind the faces, soft and still moving."

## AUDIO
The sounds, and each voice: age, accent, texture. "Each voice stays the same voice for the whole clip. Lip sync is exact. No music, score or drone." Pixar song b-roll is silent: "No voices, no singing, no music."

## CONSTRAINTS
Numbered X1, X2 and on, short:
- No subtitles, captions, on-screen text, logos or watermark. The only writing is the product's real print when it is shown.
- The cast stays exactly as its references, at its size.
- Positions and screen direction hold on every cut.
- Lips move only while their own line is spoken; each line once, word for word.
- The light comes only from the named sources.
- Every camera move is smooth; nobody looks into the lens.
- Every body and object is solid and has its own weight; hands grip objects from outside; two hands with five fingers each; every prop exists once.
- Every action leaves its result in the frame, and the next shot starts from that state.
- Plus the batch's own locks (pink powder, cup grip, outfits per day, no badge or logo ...).

## Length and checks
- A 15-second, 4-shot prompt runs about 8,000 to 13,000 characters. That is fine.
- Spoken words still fit the time: about 2.8 words a second, and the last word ends at least half a second before the cut.
- Our locks still apply: one generation per clip, never the same angle twice, the model by format.
- The worked examples in this skill's references follow this order.
