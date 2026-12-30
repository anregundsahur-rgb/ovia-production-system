# Ovia Production System

A Claude plugin for the Ovia team. From an ad you swipe on your phone to a finished Ovia ad, on your own computer, with your own accounts and your own name.

**What you get**
- **Your page** in the browser: the batches you edit, the batches you wrote, scripts to review, every clip, the cost, revisions with pictures or your voice, results and research.
- **A swipe app** on your phone with winning US ads. Like one, and Claude writes our version.
- **Your name on it.** A script you approve is made in the Growth Guide and Asana with you as creative strategist and editor.
- **A Claude chat for every batch**, named with the batch's naming scheme.
- **The learnings.** The team rules come with every update, and your own corrections are remembered on your computer. Every script and every clip follows both.
- **Soap opera, Pixar, UGC skit, talking-head and hybrid ads** (a voice over phone clips and animation) made from the script: one body file and each hook as its own file.

## Set it up (once, about 15 minutes)

You need: the Claude desktop app, Google Chrome, a Kie account with credits, and access to Ovia's Asana and the Growth Guide.

1. **Python.** Install Python 3.12 or 3.13 from python.org. Any version from 3.9 works, but on the very newest ones Claude may not be able to read the spoken words of an ad. On Windows tick "Add Python to PATH".
2. **The plugin.** In the Claude desktop app: Settings, Plugins, Add, Add marketplace. Paste `anregundsahur-rgb/ovia-production-system`, leave the token box empty, press Sync. Then install **ovia-ad**.
3. **Asana.** Settings, Connectors, Asana, Connect. Sign in as yourself.
4. **Chrome.** Install the Claude extension and sign in. Be signed in to the Google account that can open the Growth Guide.
5. **Start.** Open a new chat in the **Code** tab and type `/ovia-ad:run`.
6. **Your name.** Your page opens with the names from Asana. Tap yours once. It is remembered, and your batches come in by themselves.
   **Your passcode.** Right after it you choose one, once. From then on your page asks for it every time it is opened, so nobody else can change your work. It also locks after 30 minutes without use, and with Lock the page. Forgot it? Type `I forgot my page passcode` in Claude.
7. **Your Kie key.** Claude names a file on your computer, `KIE_KEY.txt`. Paste your key in it and save. Never paste a key in a chat, and never put one in this repo.
8. **Your phone.** On the page: Swipe app, Turn it on. Phone on the same Wi-Fi, point the camera at the square, then Share, Add to Home Screen. Windows may ask about the firewall: allow private networks.

## Every day

Type `/ovia-ad:run` in a chat and leave that chat open. It listens to your page: without it the buttons wait.

**If you write scripts (creative strategist)**
1. **Research:** paste the link of an ad, upload its video, type your idea, or press Find ideas. Or open the swipe app on your phone and tap Add to system on a good one.
2. **Scripts to review:** edit the words yourself, ask for a change, or press Approve and put it in Asana. It gets a batch number, a brief, a Growth Guide row and an Asana task, with you as creative strategist and editor. The task can take up to an hour.
3. **Batches I wrote:** follow every batch with you as strategist, also the ones somebody else edits.
4. **Results:** what your launched ads spend and earn this month, with one lesson for each. Seven days after a launch each batch also gets a **day-7 verdict** (Winner, Promising, Loser or Too early), and its lesson is saved with your learnings so the next script uses it. The page asks for this once a day by itself.

**If you make the ads (editor)**
1. **Ovia scripts:** open a batch and press Read the script. The strategist's words are never changed.
2. Own pictures of a person or a place? Add them under Characters.
3. Check the type and press **Start**. The batch gets its own chat. Say yes twice there: to the director's script, then to the characters.
4. **Videos:** edited versions are exported at 1080x1920 (the raw clips stay 720x1280). Soap and Pixar ads are made on HappyWan Prime, UGC, talking-head and hybrid ads on Muse 2. If Muse 2 fails, you get a message to send to the team lead. Watch every clip. Write, speak or add a picture of what is wrong, then press Fix. Several notes are fixed at the same time, not one after another. The chat shows the cost and waits for your yes. You can also pick an earlier version, or ask for one bonus clip.
5. **Delivered:** download the files and edit them.
6. **Final edits:** add your finished videos.
7. **Ready to launch:** only on batches you edit. It asks you once more, then Claude names your videos, uploads them to Frame.io in your Chrome, checks they are really there and sets that one batch in Asana: Ready For Launch when it is your own script, Pending Review when a strategist wrote it. **After Ready For Launch the ads go live by themselves and spend real money**, so watch every video first. You need to be signed in to Frame.io.

**Learnings:** add a rule any time. Claude reads them before every script and every clip.

## Updating

The page says when there is a new version. Type `/plugin update ovia-ad@ovia-production-system` in Claude, then `/ovia-ad:run` in a new chat. Your batches, videos, name and rules stay.

**If you installed it before version 0.9.0:** the plugin's home got a new name, so do this once. Type `/plugin marketplace add anregundsahur-rgb/ovia-production-system`, then `/plugin install ovia-ad@ovia-production-system`. Your learnings, batches and name stay where they are, in `~/OviaAds`.

## The commands

| Type | It does |
|---|---|
| `/ovia-ad:run` | opens your page and listens to its buttons |
| `open 3 spare chats` | in that chat: gets chats ready, so Start needs no click |
| `/ovia-ad:ads` | the swipe app, or `find new ads` |
| `/ovia-ad:script` | a script from a real ad |
| `/ovia-ad:results` | how your launched ads do this month, and the day-7 verdict of each batch |
| `/ovia-ad:soap`, `:pixar`, `:ugc`, `:talking`, `:hybrid` | one ad, straight from a script you paste |
| `/ovia-ad:board` | only opens the page |

In a terminal: `/plugin marketplace add anregundsahur-rgb/ovia-production-system`, then `/plugin install ovia-ad@ovia-production-system`. Chats cannot be opened for you there: paste the line the batch shows into a new one.

## Good to know
- Every clip is made once. Name what is wrong and only that clip is redone.
- A batch stops at $100 (about 22,000 Kie credits, 7 min 45 s of video), counted on your own computer. Only the team lead raises it. 45 seconds of video is about 2,100 credits.
- Nobody checks the clips before you. Watch everything before it goes out.
- The passcode locks your page. It does not lock the files in the folder `OviaAds`: lock your computer when you walk away.
- Nothing launches by itself. Only your press on Ready to launch, confirmed a second time, sends that one batch out.
- Your page, likes, scripts and videos stay on your computer, in the folder `OviaAds`. The swipe app works while your computer is on.

## Optional: Asana by itself every 5 minutes

In Asana: Settings, Apps, Developer apps, Personal access token, make one. Save it in a file named `ASANA_KEY.txt` in the folder `OviaAds`. Never paste it in a chat. Then the page reads your batches without Claude.

## If something does not work
- **"Claude is not listening"** on the page: type `/ovia-ad:run` in Claude.
- **The buttons do nothing:** Claude is not listening. Type `/ovia-ad:run` in the Claude app and leave that chat open.
- **You used the older shared folder (its name starts with `ovia-mcp-system`):** that one was a copy of one computer. Do not use it; install this plugin.
- **No batches:** the Asana connector is signed in as somebody else, or the name is spelled differently. Press Change name.
- **The phone does not open it:** same Wi-Fi? Some office and guest Wi-Fi keep devices apart; use another one.
- **"Your name is not an option in the Growth Guide":** ask for it to be added to the Strategist and Editor lists.

## Change a rule (team lead)
- A learning for everybody: one line in `plugins/ovia-ad/shared/learnings.txt` (`!` = lock).
- For every format: `plugins/ovia-ad/shared`. For one: `plugins/ovia-ad/skills/<name>`.
- Raise `version` in `plugins/ovia-ad/.claude-plugin/plugin.json` and push. The team gets it when their plugin updates.
- This repo is public. No keys, no unreleased scripts, no private links.

Test without spending credits: `python3 plugins/ovia-ad/tests/test_engine.py` and `python3 plugins/ovia-ad/tests/test_system.py`
