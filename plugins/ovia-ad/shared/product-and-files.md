# The product, the wording and the files: the same for every format

## The product
- **Pink drink**: tall clear plastic cup, flat clear lid, dark green straw, translucent red-pink iced drink. No logo, never a glass. Reference `plugin:PINK_DRINK_LOCK.png`; say "take only the cup and the drink; the hand, bracelet and wall of that image do not appear".
- **Dry Ovia powder is PINK** in every pour, stick and spoon shot. Write "pink powder".
- **Show the real product** with `plugin:STICK_FRONT_NO_TEAR.png`, `plugin:STICK_FRONT_TORN.png`, `plugin:STICK_BACK_NO_TEAR.png`, `plugin:JAR_FRONT.png`, `plugin:JAR_OPEN_WITH_STICK_CLEAN.png`. `plugin:DETAILS_STICK_FRONT.png` and `plugin:DETAILS_JAR_LABEL.png` are for clear print only.
- **Hands really hold things.** "The cup stands flat on the counter, one hand wrapped around its side." "Her whole hand wraps the middle of the cup, four fingers in front, thumb behind."

## Wording that matters
- Write every spoken line exactly as `NAME (how): "line"` with straight quotes. The check reads those lines against the script.
- Never write "slow" for a camera or body move. Name the move and how far it goes.
- Hard words keep their real spelling inside the quote, with a note right after it: `She says Estrogen clearly, ESS-tro-jen.` / `She says yerba mate as two clear words, YER-bah MAH-tay.` For serotonin use this locked note, word for word: `Pronunciation: serotonin is the brain chemical, said slowly and clearly in four syllables like the words Sarah, toe, nin run together, stress on TOE, the second vowel a clear oh sound, never serotinin.`
- No hyphen inside a spoken term: write `GLP one` and `five HTP` in the quote.
- No readable numbers on clocks or screens.
- In your head, read each line inside its seconds. The check warns when a shot is rushed.

## batch.json
```json
{
  "name": "BATCH#1530_LeftAtTheAltar",
  "format": "soap",
  "cast": [
    {"key": "KITCHEN", "aspect": "9:16", "refs": []},
    {"key": "DANA_FACE", "aspect": "3:4", "refs": ["refs/dana_clothes.png"]},
    {"key": "DANA", "aspect": "16:9", "refs": ["cast/DANA_FACE.png", "refs/dana_clothes.png"]}
  ],
  "takes": [
    {"key": "H1", "seconds": 15, "refs": ["cast/KITCHEN.png", "cast/DANA.png"]},
    {"key": "LT1", "seconds": 45, "refs": ["cast/KITCHEN.png", "cast/DANA.png", "plugin:PINK_DRINK_LOCK.png"]}
  ],
  "body": [{"card": "TWO MONTHS AGO"}, "LT1"],
  "hooks": {"Hook1_Altar": ["H1"]}
}
```
- Every cast item and every take has its prompt in `prompts/<KEY>.txt`.
- `refs` order is the Image1, Image2 ... order in that prompt.
- A hook holds only its own take and its own cards, never the body.
- **Soap (one scene, one take):** `"method": "scene"` stays in batch.json. A scene: `{"key": "LT1", "seconds": 30, "refs": ["cast/KITCHEN.png", "cast/KITCHEN_RIGHT.png", "cast/DANA.png"], "voices": ["refs/VOICE_DANA.wav"]}`; Audio1 in the prompt is the first of `voices`, and a new person has none yet. A soap scene is at most 35 s. Batches with `"method": "workshop"` keep their room tests and character videos (`"asset": true`, `"videos"`).
- `format` is `soap`, `pixar`, `ugc`, `talking` or `hybrid`. `new` fills it in.

## director_script.md
Title, then one table row per take (`| Take | Sec | Places | People | What we see |`), the cards and where they go, and the order of the body and hooks. This is what the editor says yes to.
