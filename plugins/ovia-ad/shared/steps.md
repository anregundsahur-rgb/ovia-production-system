# Making the ad: the same steps for every format

## The engine

Every step goes through one program. Run it with whichever Python works on this computer (`python3` on Mac, `py -3` or `python` on Windows):

`python3 "<the engine path from the skill>" <command>`

Batches live in `OviaAds/<BATCH>` in the editor's home folder. `cast`, `voice`, `render` and `fix` can take many minutes: run them in the background and wait for them to finish. Never call Kie any other way, and never write your own render script.

## Before you write or fix anything

Run `desk learn list` (`desk` = `scripts/desk.py` next to the engine). It prints the team's rules and this person's own. `!` is a lock. The list also holds the lessons from the day-7 verdicts of their launched ads (what won, what lost and why): build on a winner, do not repeat a loser. Their own rule wins over a team rule that is not a lock. When they correct something that will matter in the next ad too, save it in their words: `desk learn add "the rule" --batch BATCH`, and tell them in one line that you did. When an ad is marked ready to launch (Ready For Launch or Pending Review), do this without asking: read every note on that batch (`notes BATCH`, the closed ones too) and what the final version does, and save each correction that will matter for the next ad of the same kind (soap, Pixar, Pixar song, UGC) as `desk learn add "<kind>: the rule" --batch BATCH`. Skip what is already in `desk learn list`. Then tell them in one line how many you saved.

## Steps

**Claude writes, Codex makes (every format).** Claude writes the script, hooks, director's script, cast and continuity sheet, shot list, still prompts and render prompts, then the hand-off: `edit_brief.md` (story beats, mood, what matters) and `spec.json` (clip order, captions in the script's words, holds, pop-ups, cards, music mood per part). Codex makes the rest: `scripts/codex.sh stills BATCH_FOLDER` for the cast and place stills, `render` for the clips and `edit` for the raw files and edited full ads. `fix` takes `NOTES.md`, at most 2 rounds. Its rules are in `scripts/codex/AGENTS.md`; the engine and the checks enforce them. Claude reads each report and runs the cut pre-check, and a teammate does the final check of the finished cut. No ChatGPT in script writing. Codex not installed: Claude runs these steps itself, as below.

**Optional: Codex reads Asana.** So Codex can pull a batch's brief and script itself, read only. Asana's MCP server (v2, `https://mcp.asana.com/v2/mcp`) needs the person's own Asana MCP app: they create it in the Asana developer console (guide: developers.asana.com/docs/integrating-with-asanas-mcp-server) with the redirect URL `http://localhost:3334/oauth/callback`, then put its client ID and secret in `~/.asana/mcp_oauth_client.json` themselves (`{"client_id": "...", "client_secret": "..."}`, then `chmod 600`). Never handle their secret. Then in `~/.codex/config.toml` add `[mcp_servers.asana]` with `command = "npx"` and `args = ["-y", "mcp-remote@latest", "https://mcp.asana.com/v2/mcp", "3334", "--static-oauth-client-info", "@<absolute path to that file>", "--resource", "https://mcp.asana.com/v2"]`, and an `enabled_tools` list with the read tools only (get and search tasks, stories, projects, attachments; check the names with the server's tool list). They sign in once by running the same npx line in a terminal: Asana opens in the browser, they click Allow access, then Ctrl+C. mcp-remote is community software, not supported by Asana.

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

**5. Render.** After their yes: `approve BATCH cast`, then `render BATCH`. Every take is made at the same time, one time. The model follows the format: soap and Pixar on HappyWan Prime (about 47 credits a second, up to 45 s a take); UGC, talking head and hybrid on Muse 2 (about 6 credits a second, 4 to 30 s a take). A talk-to-camera CTA inside a soap or Pixar ad gets `"cta": true` in batch.json so it goes on Muse 2 too. If Muse 2 fails, the take stops with a message to send to Anre: send it, and never move the take to another model yourself.

**Muse 2 sound stays dry.** Muse makes the picture and the sound from one prompt, so a UGC, talking-head or CTA prompt never asks for ambient sound (engine hum, window air, wind, room tone, street noise): Muse turns it into a steady hiss and rumble just under the voice that no EQ or mastering removes, and the voice sounds airy or underwater. The sound line is always: "dry, close phone mic, clean voice, no background noise". Render that person's voice-anchor take first, then give every other clip of them its audio as the voice sample (timbre only), so the voice never changes between hook and body. A part longer than 30 s is two takes, each rendered on its own with the same references, the first take's voice as the sample and only its own lines; never chain them with `previous_video`, which makes Muse say the first take's lines again and wastes the credits.

**Notes to the main chat.** A batch chat sends the main chat a note only when the batch is delivered or blocked on the person's answer, never a progress note ("still rendering", "waiting on takes"): each note costs usage on both sides.

**6. Deliver.** `join BATCH`. Send the body and each hook as separate files, each with its own label above it ("Body", "Hook 1"). Start with what it cost (`credits BATCH`). Say plainly that nobody has watched the takes yet; the editor is the reviewer.
Then Asana, only for a batch that is a task assigned to this person: if its Status is Ready To Be Edited, set it to In Progress (they are editing now), read it back, and run `desk.py asana BATCH "In Progress"`. Any other status: change nothing. No Asana connector here: skip it.

**No jump frame, no skip frame.** Before an edited video goes on the board, run `python3 scripts/framecheck.py <video> --cuts <video>.cuts.json` (cuts.json = the planned cuts and the hook-to-body joins, in seconds) and fix every timecode it lists until it prints PASS: frozen or repeated frames, skipped frames, a part of the picture jumping, flash shots under 0.3 s, a repeat at the join. Never cut on the beat to a punch-in of the same moment: that is a jump cut.

**UGC pop-ups go on plain (lock).** In every UGC ad (talking head, hybrid, UGC), a pop-up PNG (photo, message bubble, card) sits on screen as it is: no drop shadow, no border or photo frame, no tilt.

**UGC sound level.** Level each clip to -16 LUFS before joining; master the full ad to about -14 LUFS with a limiter.

**Captions stay off faces and the product.** Captions and offer cards never sit over a face or over the product cup; move them up or down, or end them before that shot.

**Render scripts spend credits only under a main guard.** Every script that calls the video or image API does it inside `if __name__ == "__main__":` and is never imported by another script, so loading it can never start a paid render.

**Cuts: no micro frame, no clip under 20 frames (every format).** About 3 seconds a shot is the pace to aim for, never a run of 1-second cuts; 20 frames is the hard floor. Place every clip piece through `scripts/snapcut.py`: `snap()` merges pieces under 20 frames and moves each edge onto the cut already inside the generated clip, `guard()` refuses the build before rendering, `vf()` trims frame-exact (never `-ss` before `-i`), `repair()` after the build (rebuild once). `scripts/framecheck.py` flags any edit shot under 20 frames. Before upload or launch run `python3 scripts/cutcheck.py <video>` (one strip per cut, 5 frames each side) and check every strip with `shared/cutcheck_brief.md`; findings go to `qa/cutcheck.md`, launch only when none is open. The body once, each hook to 1 s past its join, after a fix only the changed part.

**Captions sit on their words.** Every captioned edit writes `<video>.captions.json` next to the video: `[{"start": s, "end": s, "text": "..."}]` in the final video's time, the same numbers that were burned in. Before it goes on the board, run `python3 scripts/captionsync.py <video>`. It times starts by where the voice comes in on the voice alone (`--voice <stem or dialogue wav>`, or `<video>.voice.wav` next to it), never by Whisper, so the same audio always gets the same answer. It fails a start on silence, on the tail of the previous word, or more than 2 frames from the voice coming in after a gap; a word sung straight on is held to its lyric time within 4 frames. A block you checked by eye (its first word runs on from the line before, so the voice only comes in on a later word) gets `"eye_ok": "<reason>"` in the json: it is accepted when Whisper hears its first word within 4 frames, and the report lists it as accepted by eye, not as a pass. `--fix` moves the starts and keeps the spelling; then rebuild the video and run it again. A script that burns captions does this before the burn by itself: `captionsync.presync(<audio of that span>, [[start, end, text], ...], fps, out=<video>, voice=<voice wav>)` returns the times to burn and writes the captions and voice files.

**New or updated videos go on the board first.** Every new or fixed video is put on the batch's board in the same turn, in place of the old one (`join` for raw files, Your finished videos for edits). A report in chat without the board updated does not count as delivered. Send videos in chat only when the person asks there.

**Every delivery has the edited full ads.** Right after `join` makes the raw body and hooks, make the edited "Hook N + body" full ad for every hook, in the same run, without asking. The raw files are delivered too. An ad is delivered only when both are there.

**Edit size.** The raw body and hooks from `join` stay at 720x1280, as rendered. Every edited version made from them (body, hook, full ad, CTA) is exported at 1080x1920, scaled up: in Premiere, a 1080x1920 sequence with the clips scaled to fill it, square pixels. Before an edited video goes to Frame.io or Asana, check its size reads 1080x1920.

**Hybrid UGC (voiceover over phone b-roll).**
- The voiceover is made on ElevenLabs directly, as one continuous take of the whole script, never stitched from pieces.
- Authority lines speak as a big company: made in a U.S. factory, in an FDA-registered facility. Never write "FDA approved".
- The edit is sound-designed: background music plus sound effects, so it feels like educational content. A warning ad sounds like breaking news.
- A hook hard-cuts into the body. No white flash or other transition between them.
- A caption over b-roll has no black card behind it, and two captions never overlap.
- A shipping shot is the product going into a brown cardboard box, never a mailer bag.

**Pixar song edits.**
- Plan clean footage at the sung body length x1.25 before rendering: glitch cuts take about 10-20%. Never shorten the song to fit the footage.
- Viewers notice a replayed shot even 15 s after it was shown. When footage runs short, render new takes for the lines that would repeat; never fill with shots already used.
- Cut on the beat at real cut points inside the takes, then check every cut strip before sending.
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
- Never edit the finished clips: no trims, no intercuts, no captions, no music. The editor cuts.
- **Never install or upgrade system tools from a batch.** No `brew install`, `brew upgrade` or the like while working on an ad: one such install broke ffmpeg for every batch at once. If a tool is missing or broken, stop and tell the editor.
- **AI people are actors.** Never present one as a real customer. Remind the editor once, at delivery, to turn on the platform's AI label.
