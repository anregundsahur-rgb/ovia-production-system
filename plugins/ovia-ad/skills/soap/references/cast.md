# Cast and places

All images are made by `cast`. Each needs a prompt in `prompts/<KEY>.txt` and a row in `batch.json`.

**Clothes come from a real photo, never from words.** For every outfit, ask the editor for one photo or video frame of a real person in those clothes and save it in `refs/`. A stock-site frame is fine. Ask for all of them in one message, with a short list of what to look for.

Every character looks clearly different from the others: hair, face shape, age, build.

## Place, one per location (aspect 9:16, refs: a real photo of such a place)
> Vertical 9:16 photo of [PLACE], [time of day]: [camera height and direction, what is left, middle, right]. [Light.] It looks like a real photo of a real, lived-in American place: natural colour, slightly untidy in an ordinary way; not a render, not a showroom. Nobody in the picture: no people, no hands. No text, no logos, no readable writing anywhere.

**Every place starts from a real photo too** (a photo of a real room, street or bus): add it as a reference and say what stands where. A place made from words alone looks like a showroom. A normal day: people's things lie around, nothing is perfect.

**Soap: every wall the camera sees gets its own photo.** The first photo of the place, then the other side made with that photo as its reference: "Image 1 is this room. The same room at the same time of day, now looking to the right: [each large object and where it stands]." See `scene.md`.

## Step 1: the face (aspect 3:4, refs: the real photo)
> A straight-on, chest-up portrait photograph of ONE person in front of a plain, evenly lit mid-grey wall. Image 1 is a real photo of a real person: use it ONLY as the TYPE reference (kind of person, age range, true-to-life look). The new person is a DIFFERENT individual with their own face, not a copy or look-alike. Ignore Image 1's room, pose and clothes. THE PERSON: [name, age, face shape, eyes, skin, hair, weight]. They wear [plain top]. Calm neutral expression, mouth closed, eyes to the lens, shoulders square. LIGHT: soft even daylight from a window in front. SKIN: real and unretouched, visible pores and fine lines. It looks like a real iPhone photograph. One person only. No text, no logos, no borders.

**The same woman, fat and thin:** make her THIN face first. Then a second face item with the thin face as Image 1:
> Image 1 is [NAME] after. Make the SAME photograph of THE SAME WOMAN (same identity, eyes, hair colour, wall, light), changing ONLY her weight: she is clearly OBESE, about 230 pounds: a full round face, heavy cheeks, a large double chin that hides her jawline, a short thick neck, heavy upper arms. Tired eyes, no make-up. A slim or only plump face is a failed image. One person only. No text.

## Step 2: the sheet (aspect 16:9, refs: the face, then the clothes photo)
One sheet per look: fat, thin, each big change of clothes.
> Three-panel character sheet of ONE person in a single wide 16:9 photograph. The LEFT HALF holds TWO full-length figures side by side, same height, feet on one ground line: figure 1 is the FRONT view, figure 2 is the BACK view. The RIGHT HALF holds one large head-and-shoulders PORTRAIT facing the camera, the face large and sharp. One seamless cool mid-grey backdrop, no borders, no text. FACE AND HAIR: Image 1 is [NAME]'s face; the portrait matches it 100%. THE FRONT FIGURE'S FACE is erased to a smooth blank oval in the skin tone; the portrait is the ONLY face in the sheet. OUTFIT in all three panels: Image 2 is a DIFFERENT person; take from it ONLY the clothes: [describe them]. BODY: [height, pounds, US size, belly, arms]. The same build in all three panels. POSE: neutral standing, arms relaxed, hands open and empty. LIGHT: soft, even, frontal. Real skin, nothing retouched. Count check: exactly 2 full-length figures and 1 portrait, all the same person. No logos, no writing anywhere.

Body words that work:
- **Fat lead:** "about 230 pounds at 5 foot 5, US size 20: a big round belly pushing far out in front, rolls under the top, heavy soft upper arms, thick thighs, a full face with a deep double chin. A body that is only plump, or a flat belly, is a failed image."
- **Thin payoff:** "about 125 pounds, US size 2 to 4: a small waist, a flat stomach, slim toned arms, visible collarbones, sculpted cheekbones, a clean jawline. She stands tall, glamorous and stunning. An average or soft body is a failed image."

## Look at each image before you show it
Same face on sheet and portrait? Two figures and one portrait? Fat really fat, thin really thin? Clothes as in the photo? No writing or logos? Tell the editor what is off. An image is made once too: `fix` only after they say so.
