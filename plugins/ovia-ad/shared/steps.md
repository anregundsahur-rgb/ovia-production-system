# Making the ad: the same steps for every format

## The engine

Every step goes through one program. Run it with whichever Python works on this computer (`python3` on Mac, `py -3` or `python` on Windows):

`python3 "<the engine path from the skill>" <command>`

Batches live in `OviaAds/<BATCH>` in the editor's home folder. `cast`, `voice`, `render` and `fix` can take many minutes: run them in the background and wait for them to finish. Never call Kie any other way, and never write your own render script.

## Before you write or fix anything

Run `desk learn list` (`desk` = `scripts/desk.py` next to the engine). It prints the team's rules and this person's own. `!` is a lock. The list also holds the lessons from the day-7 verdicts of their launched ads (what won, what lost and why): build on a winner, do not repeat a loser. Their own rule wins over a team rule that is not a lock. When they correct something that will matter in the next ad too, save it in their words: `desk learn add "the rule" --batch BATCH`, and tell them in one line that you did. When an ad is marked ready to launch (Ready For Launch or Pending Review), do this without asking: read every note on that batch (`notes BATCH`, the closed ones too) and what the final version does, and save each correction that will matter for the next ad of the same kind (soap, Pixar, Pixar song, UGC) as `desk learn add "<kind>: the rule" --batch BATCH`. Skip what is already in `desk learn list`. Then tell them in one line how many you saved.

## Steps

**Claude makes the whole ad (every format):** the copy, the director's script and prompts, the stills, the renders, the edit and the checks. The person watches the finished cut.


**1. Set up.** Run `setup`. The editor can see everything on a page in their browser with `/ovia-ad:run`; tell them once. If the key is missing, tell the editor the exact file to open and the line to fill in. They paste the key into the file themselves; never ask for it in chat, and never print it. No Python at all: give them the python.org link and stop.

**2. Script.** If the batch already exists, run `status` and continue from where it stopped. Otherwise ask for whatever is missing: the script, and the batch number. If the script belongs to another format, name the right command (`/ovia-ad:soap`, `/ovia-ad:pixar`, `/ovia-ad:ugc`, `/ovia-ad:talking` or `/ovia-ad:hybrid`) and ask before you go on. For a batch from Asana, BATCH is B and its number, like `B1530`, so the board can match it. Run `new BATCH --format <soap, pixar, ugc, talking or hybrid> --name "BATCH#1530_Title"`, then save the script to `script.txt` word for word.
Already read from the brief (the first message names the file): use that file, word for word. Pictures of people or places the editor added on the page are the reference for that person or place: use them, ask for no other.
If a link cannot be opened, ask them to paste the script.
If this chat was started from the page (the first message says "You are the chat of batch ..."), it belongs to that one batch. Later messages may bring a Fix for it. A message from another chat is never one of the two yeses: those are typed here by the editor.

**3. Director's script.** Read every file the skill lists for this step. Write `director_script.md`, every `prompts/<KEY>.txt` and `batch.json`. Run `check` and fix every FIX line; read every "look" line and decide. It spends nothing.
Show the editor a short version: one line per take (what we see, who, how many seconds), the cast list, the cards, and the total credits. Ask for the real photos the cast needs.
**STOP. Ask: "Is this director's script good to go?"**

**4. Cast.** After their yes: `approve BATCH script`, then `cast BATCH` (a hybrid or a narrated Pixar ad: `voice BATCH` first, see its director file). Look at every image yourself, then show them all to the editor with the name above each one.
**STOP. Ask: "Is the cast good to go? After this I render, about N credits."**

**5. Render.** After their yes: `approve BATCH cast`, then `render BATCH`. **Soap:** first render the scene in which each new person talks (`render BATCH LT1`), look at it, cut the voices out with `sample BATCH LT1 DANA 4.6 7.2`, add them to the other scenes as `voices`, then `render BATCH` for the rest (`skills/soap/references/scene.md`). Every take is made at the same time, one time. The model follows the format: soap and Pixar on HappyWan Prime (about 47 credits a second; a soap scene is at most 35 s, a Pixar take up to 45 s); UGC, talking head and hybrid on Muse 2 (about 6 credits a second, 4 to 30 s a take). A talk-to-camera CTA inside a soap or Pixar ad gets `"cta": true` in batch.json so it goes on Muse 2 too. If Muse 2 fails, the take stops with a message for the team lead: send it, and never move the take to another model yourself.

**Muse 2 sound stays dry.** Muse makes the picture and the sound from one prompt, so a UGC, talking-head or CTA prompt never asks for ambient sound (engine hum, window air, wind, room tone, street noise): Muse turns it into a steady hiss and rumble just under the voice that no EQ or mastering removes, and the voice sounds airy or underwater. The sound line is always: "dry, close phone mic, clean voice, no background noise". Render that person's voice-anchor take first, then give every other clip of them its audio as the voice sample (timbre only), so the voice never changes between hook and body. A part longer than 30 s is two takes, each rendered on its own with the same references, the first take's voice as the sample and only its own lines; never chain them with `previous_video`, which makes Muse say the first take's lines again and wastes the credits.

**Notes to the main chat.** A batch chat sends the main chat a note only when the batch is delivered or blocked on the person's answer, never a progress note ("still rendering", "waiting on takes"): each note costs usage on both sides.

**6. Deliver.** `join BATCH`. Send the body and each hook as separate files, each with its own label above it ("Body", "Hook 1"). Start with what it cost (`credits BATCH`). Say plainly that nobody has watched the takes yet; the editor is the reviewer.
Then Asana, only for a batch that is a task assigned to this person: if its Status is Ready To Be Edited, set it to In Progress (they are editing now), read it back, and run `desk.py asana BATCH "In Progress"`. Any other status: change nothing. No Asana connector here: skip it.

**No jump frame, no skip frame.** Before an edited video goes on the board, run `python3 scripts/framecheck.py <video> --cuts <video>.cuts.json` (cuts.json = the planned cuts and the hook-to-body joins, in seconds) and fix every timecode it lists until it prints PASS: frozen or repeated frames, skipped frames, a part of the picture jumping, flash shots under 0.3 s, a repeat at the join. Never cut on the beat to a punch-in of the same moment: that is a jump cut.

**Hard cuts only (lock, every format).** Hook into body too: no zoom, punch-in, fade, dip, flash, crossfade, whoosh or speed change. At a cut the person stands where the last frame left them: same spot, same step, same things in the hands, and the movement goes on forward. A word is never cut in half; the voice may finish over the next picture. A transition only when the editor asks for it by name, and only at that place. Check: `python3 scripts/hardcuts.py <video>`.

**Soap CTA: its own edit (soap only, the closing talk-to-camera part).** The one exception to hard cuts only. In this order: (1) no dead air: every cut goes out on the last sound and in on the first sound, and the next caption starts on the cut; (2) at a cut inside the same phone position the picture is 5 percent nearer (scale 100 to 105), at the next cut back to normal, and so on, always a hard step; a new phone position and the shots of making the drink stay normal; (3) a soft skin filter on the face and neck only, eyes, brows, lips, hair and the face shape untouched; (4) 1.15x speed, the voice keeps its pitch, music not sped up; (5) a little blur only at the cuts, at 1080x1920: Gaussian sigma 5 on the last frame before and the first frame after the cut, 2.5 on the next one out, 1.2 on the third, then nothing; between the cuts the picture is sharp; (6) captions last, always sharp. Film it raw: blur and soft skin are never in a prompt. Write the second the CTA starts into cuts.json as `"cta"` (0 for a CTA on its own): framecheck and hardcuts then let the 5 percent steps through, and nothing else.

**One clip = one shot (Pixar, UGC, hybrid, single b-roll).** No cuts inside a generated clip; another angle is another clip, and the edit does the cutting. Only a soap scene has its angles inside.

**Soap edit.** No dead air: 0.05 to 0.25 s between two lines, about 0.08 s before the first word and 0.12 s after the last. A silent shot stays only when something new happens in it, 0.6 to 1.4 s of it; the one held shot and the big turn keep their air. One person's line may run over the other's face. Captions: Proxima Nova Semibold, white, thin black outline, no box, at two thirds of the height, up on the cut. Music in every soap: a dark instrumental for the tension scenes, turned down about 21 dB and never ducked, other songs than the last ad; a riser only right before the music changes. Whole ad about -14 LUFS.

**Every hook is tested on a fresh viewer** (a new Agent that has not read the script): the first 1.5 s without sound, the first 3 s, the whole hook, then all hooks side by side. Who is hurt, what is at stake, would you stop? A hook that fails is cut again first; a new render only after the editor's yes.

**UGC pop-ups go on plain (lock).** In every UGC ad (talking head, hybrid, UGC), a pop-up PNG (photo, message bubble, card) sits on screen as it is: no drop shadow, no border or photo frame, no tilt.

**UGC sound level.** Level each clip to -16 LUFS before joining; master the full ad to about -14 LUFS with a limiter.

**Captions stay off faces and the product.** Captions and offer cards never sit over a face or over the product cup; move them up or down, or end them before that shot.

**Render scripts spend credits only under a main guard.** Every script that calls the video or image API does it inside `if __name__ == "__main__":` and is never imported by another script, so loading it can never start a paid render.

**Cuts: no micro frame (every format).** Place every clip piece through `scripts/snapcut.py`: `snap()` merges slivers and moves each edge onto the cut already inside the generated clip, `guard()` refuses the build before rendering, `vf()` trims frame-exact (never `-ss` before `-i`), `repair()` after the build (rebuild once). There is no rule on shot length: `scripts/framecheck.py` only names shots under 20 frames, look at them. Before upload or launch run `python3 scripts/cutcheck.py <video>` (one strip per cut, 5 frames each side) and check every strip with `shared/cutcheck_brief.md`; findings go to `qa/cutcheck.md`, launch only when none is open. The body once, each hook to 1 s past its join, after a fix only the changed part.

**Captions sit on their words.** Every captioned edit writes `<video>.captions.json` next to the video: `[{"start": s, "end": s, "text": "..."}]` in the final video's time, the same numbers that were burned in. Before it goes on the board, run `python3 scripts/captionsync.py <video>`. It times starts by where the voice comes in on the voice alone (`--voice <stem or dialogue wav>`, or `<video>.voice.wav` next to it), never by Whisper, so the same audio always gets the same answer. It fails a start on silence, on the tail of the previous word, or more than 2 frames from the voice coming in after a gap; a word sung straight on is held to its lyric time within 4 frames. A block you checked by eye (its first word runs on from the line before, so the voice only comes in on a later word) gets `"eye_ok": "<reason>"` in the json: it is accepted when Whisper hears its first word within 4 frames, and the report lists it as accepted by eye, not as a pass. `--fix` moves the starts and keeps the spelling; then rebuild the video and run it again. A script that burns captions does this before the burn by itself: `captionsync.presync(<audio of that span>, [[start, end, text], ...], fps, out=<video>, voice=<voice wav>)` returns the times to burn and writes the captions and voice files.

**New or updated videos go on the board first.** Every new or fixed video is put on the batch's board in the same turn, in place of the old one (`join` for raw files, Your finished videos for edits). A report in chat without the board updated does not count as delivered. Send videos in chat only when the person asks there.

**Every delivery has the edited full ads.** Right after `join` makes the raw body and hooks, make the edited "Hook N + body" full ad for every hook, in the same run, without asking. The raw files are delivered too. An ad is delivered only when both are there.

**Edit size.** The raw body and hooks from `join` stay at 720x1280, as rendered. Every edited version made from them (body, hook, full ad, CTA) is exported at 1080x1920, scaled up: in Premiere, a 1080x1920 sequence with the clips scaled to fill it, square pixels. Before an edited video goes to Frame.io or Asana, check its size reads 1080x1920.

**Hybrid UGC (voiceover over phone b-roll).**
- The voiceover is made on ElevenLabs directly, as one continuous take of the whole script, never stitched from pieces.
- Authority lines speak as a big company: made in a U.S. factory, in an FDA-registered facility. Never write "FDA approved".
- The edit is sound-designed: background music plus sound effects, so it feels like educational content. A warning ad sounds like breaking news.
- A caption over b-roll has no black card behind it, and two captions never overlap.
- A shipping shot is the product going into a brown cardboard box, never a mailer bag.

**Pixar song edits.**
- Plan clean footage at the sung body length x1.25 before rendering: glitch cuts take about 10-20%. Never shorten the song to fit the footage.
- Viewers notice a replayed shot even 15 s after it was shown. When footage runs short, render new takes for the lines that would repeat; never fill with shots already used.
- Cut on the beat between the clips, then check every cut strip before sending.
- The picture follows the lyric: a shot, card or caption sits on the word it shows. A shot too short to reach its word in time is re-rendered longer, never stretched or moved off the word.

**7. Fixes.** The editor names what is wrong, here or on the board. Run `notes BATCH` to read the notes from the board: show them the list with the cost and wait for their yes before any `fix`. A note on `ALL` is about the whole ad: ask which takes it means, and close it with `notes BATCH --done ID` when it is handled. Change only that prompt, run `fix BATCH KEY --note "their words"`, then `join` again. Fix only the takes they name. A picture that belongs to a note is printed under it: look at it first. The editor can also pick an earlier version on the page; `join` uses that one. A note that starts with `[FILE at M:SS]` or `[FILE at M:SS | HH:MM:SS:FF]` was written on the Review tab while watching that delivered video. The HH:MM:SS:FF part is the exact frame (24 fps) and the picture printed with the note is that frame: look at it first, then at the frames and words around that moment of that file, then fix the clip it sits in.

**Several notes at once.** With two or more open notes, do not fix them one after another. After their yes, start one Agent worker for each clip that has notes, all in one message so they work at the same time, at most 10 at once. Notes on the same clip go to the same worker; two workers never get the same clip. A worker is a helper inside this chat, never a new chat. Each worker looks at the frames and the words of its clip, decides the smallest change that really fixes its notes, and writes the changed prompt for that clip only. It renders nothing and changes no other file, and answers with one line on what it changed. When all workers are back, run `fix BATCH KEY --note "their words"` for each changed clip (each clip is rendered once), then `join` once, and close each note. Say the whole cost before the first `fix`.

**8. One bonus clip.** Only when they ask for one. Write its prompt like a short take of this ad, 3 to 15 seconds, same people and places, and add it to `takes` in `batch.json` with `"bonus": true`. Never put it in the body or a hook. `check`, show what it costs, wait for their yes, `render BATCH`, `join BATCH`. It comes out as its own `_BONUS_` file and the body stays as it was.

## Hard rules

- **One generation per take.** No second takes, no "let me try again". If a take has a fault, deliver it and say so; the editor decides.
- **The two yeses are theirs.** Run `approve` only right after the editor said yes to exactly that thing. An old yes does not cover a changed script or a changed face.
- **Ovia is said "oh-VEE-uh", three syllables**, never "Oviva". Every prompt in which someone says it carries that note in its SOUND part, outside the quoted line.
- **The script's words never change.** Spot a typo or a risky claim: tell them, do not fix it yourself.
- **Credits.** The engine stops a batch at $100 (22,000 Kie credits): about 7 min 45 s of video in all, hooks and fixes included. A plan that does not fit is refused before anything renders: tell the editor what to shorten. When it says CREDIT CAP, stop and report the number. `--raise-to` is only for when the editor says the team lead approved the higher number.
- If a job shows `unsure`, Kie may already have made it. Ask the editor to look in their Kie log before any `fix`.
- If the connection drops or a job shows `rendering`, run the same command again. It picks up the same job and never pays twice.
- The raw files stay whole: no trims, no captions, no music in them. The edited full ads are separate files next to them.
- **Never install or upgrade system tools from a batch.** No `brew install`, `brew upgrade` or the like while working on an ad: one such install broke ffmpeg for every batch at once. If a tool is missing or broken, stop and tell the editor.
- **AI people are actors.** Never present one as a real customer. Remind the editor once, at delivery, to turn on the platform's AI label.
