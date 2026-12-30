#!/usr/bin/env python3
"""ovia.py - the engine behind /ovia-ad:soap, /ovia-ad:pixar and /ovia-ad:ugc. Runs on Mac and Windows, Python 3.9+, standard library only (the join also uses Pillow + ffmpeg).

  setup                       make the work folder, the key file and the private Python for the join
  new BATCH [--format soap|pixar|ugc|talking|hybrid] [--name NAME]   make the batch folder
  check BATCH                 check prompts against the script; spends nothing
  approve BATCH script|cast   record the editor's yes (only after they said it)
  cast BATCH                  make the missing character sheets and places
  voice BATCH                 make the narration files (narrated ads only)
  render BATCH [KEY ...]      make the missing takes, all at the same time, ONE generation each
  fix BATCH KEY --note "..."  one new generation of one take or cast image, after the prompt was edited
  use BATCH KEY VERSION       choose an earlier version of a take or a cast image; spends nothing
  join BATCH                  body + one file per hook, whole takes in script order; bonus takes as their own files
  notes BATCH [--done ID]     the notes the editor wrote on the board
  status BATCH | credits [BATCH]

ONE GENERATION: every paid job is written to the database before it is sent and its Kie task id right after. A job is never sent twice:
if the computer sleeps, the download fails or the program is closed, the next run picks the same task up again.
"""
import argparse, base64, hashlib, json, mimetypes, os, re, shutil, sqlite3, subprocess, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = Path(os.environ.get("OVIA_ADS_HOME") or Path.home() / "OviaAds")
VIDEO, IMAGE, SPEECH = "happywan/video-prime", "nano-banana-2-1", "elevenlabs/text-to-speech-multilingual-v2"
VOICES = {"Brian": "nPczCjzI2devNBz1zQrb", "Matilda": "XrExE9yKIg1WjnnlVkGX", "Jessica": "cgSgspJ2msm6clMCkdW9", "Sarah": "EXAVITQu4vr4xnSDxMaL", "Laura": "FGY2WhTYpPnrIDTdsKH5"}
FORMATS, PIXAR_STYLES = ("soap", "pixar", "ugc", "talking", "hybrid"), ("acted", "narrated", "song")
RATE = 47                 # Kie credits per second of 720P video, measured 2026-12-15
# Video model by format (team rule 2026-12-19): Pixar and soap opera on HappyWan Prime; UGC, talking head, hybrid and every CTA on Muse 2.
MUSE, MUSE_RATE, MUSE_MAX, MUSE_MIN = "muse/video-2-0", 6, 30, 4
MUSE_FORMATS = ("ugc", "talking", "hybrid")
MUSE_FAIL = ("Muse 2 on Kie could not make this clip ({why}). Nothing was made on another model. "
             "Message the team lead with the batch, the take and this message; do not switch the model yourself.")
VIDEO_IN = 17             # Kie credits per second of character video sent along with a HappyWan take, measured 2026-12-23
# Workshop method (team lock 2026-12-23): how every new soap scene is made, see skills/soap/references/workshop.md. `new` writes "method": "workshop"
# into a soap batch; batches made before that keep their old way. "asset": true = a room test or a character video: made first, never in the ad.
WORKSHOP_MAX, WORKSHOP_BLOCKS = 30, ("REFERENCES", "WHAT IS HAPPENING", "WHERE EVERYBODY IS", "THE SAME IN EVERY SHOT")
# Scene method (team lock since 0.19.0): one scene = one take with all its angles inside, see skills/soap/references/scene.md. `new` writes "method": "scene".
# "voices": sound files of the people who talk, cut out of an earlier take with `sample`.
SCENE_MAX, SCENE_BLOCKS = 35, ("REFERENCES", "WHY THIS HAPPENS", "WHERE EVERYBODY IS", "TIMELINE", "THE SAME IN EVERY SHOT")
def on_muse(fmt, item): return fmt in MUSE_FORMATS or bool(item.get("cta"))
STILL = 20                # Kie credits per image, rough
SPEECH_CHARS = 4500       # longest text for one narration file; counted as STILL credits per 1,000 letters, rough
BATCH_CAP, TOTAL_CAP = 22000, 500000   # 22,000 credits = $100
MAX_SEC, WPS_WARN, WPS_MAX = 45, 2.5, 2.9
TALK_WARN, TALK_MAX = 3.5, 3.8      # a talking head runs on without pauses
PARALLEL = 6
API, UPLOAD = "https://api.kie.ai/api/v1", "https://kieai.redpandaai.co/api/file-base64-upload"

class Stop(Exception): pass

# ---------- database ----------
def db():
    HOME.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(HOME / "ovia.db"), timeout=60, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, batch TEXT, kind TEXT, key TEXT, ver INTEGER, state TEXT,
                 task TEXT, est INTEGER, out TEXT, err TEXT, note TEXT, at TEXT, UNIQUE(batch, kind, key, ver))""")
    c.execute("CREATE TABLE IF NOT EXISTS approvals(batch TEXT, what TEXT, hash TEXT, at TEXT, PRIMARY KEY(batch, what))")
    c.execute("CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, batch TEXT, key TEXT, text TEXT, at TEXT, done INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS caps(batch TEXT PRIMARY KEY, cap INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS picks(batch TEXT, kind TEXT, key TEXT, ver INTEGER, PRIMARY KEY(batch, kind, key))")
    if "images" not in [r[1] for r in c.execute("PRAGMA table_info(notes)")]:
        try: c.execute("ALTER TABLE notes ADD COLUMN images TEXT DEFAULT ''")
        except sqlite3.OperationalError: pass      # another program added it this moment
    return c

def now(): return time.strftime("%Y-%m-%d %H:%M:%S")

def latest(c, batch, kind, key):
    return c.execute("SELECT * FROM jobs WHERE batch=? AND kind=? AND key=? ORDER BY ver DESC LIMIT 1", (batch, kind, key)).fetchone()

def best(c, batch, kind, key):
    """The finished version that counts: the one the editor chose, else the newest."""
    return c.execute("SELECT j.* FROM jobs j LEFT JOIN picks p ON p.batch=j.batch AND p.kind=j.kind AND p.key=j.key AND p.ver=j.ver WHERE j.batch=? AND j.kind=? AND j.key=? AND j.state='done' ORDER BY p.ver IS NULL, j.ver DESC LIMIT 1", (batch, kind, key)).fetchone()

def spent(c, batch=None):
    q, a = "SELECT COALESCE(SUM(est),0) FROM jobs", ()
    if batch: q, a = q + " WHERE batch=?", (batch,)
    return c.execute(q, a).fetchone()[0]

def cap_of(c, batch):
    r = c.execute("SELECT cap FROM caps WHERE batch=?", (batch,)).fetchone()
    return r[0] if r else BATCH_CAP

def reserve(batch, kind, key, ver, est, out, note=""):
    """Write the job down and take its credits out of the cap in one step, so parallel jobs cannot pass it together."""
    c = db(); c.execute("BEGIN IMMEDIATE")
    try:
        b, t, cap = spent(c, batch), spent(c), cap_of(c, batch)
        if b + est > cap: raise Stop(f"CREDIT CAP: {batch} has used about {b:,} of {cap:,} Kie credits; {key} needs about {est:,} more, so it was NOT sent.")
        if t + est > TOTAL_CAP: raise Stop(f"TOTAL CREDIT CAP: about {t:,} of {TOTAL_CAP:,} Kie credits used; {key} was NOT sent.")
        c.execute("INSERT INTO jobs(batch,kind,key,ver,state,est,out,note,at) VALUES(?,?,?,?,?,?,?,?,?)", (batch, kind, key, ver, "sending", est, out, note, now()))
        c.execute("COMMIT")
    except sqlite3.IntegrityError:
        c.execute("ROLLBACK"); raise Stop(f"{key} is already being made by another run; nothing was sent twice.")
    except BaseException:
        c.execute("ROLLBACK"); raise
    finally: c.close()

def mark(batch, kind, key, ver, **f):
    c = db(); c.execute("UPDATE jobs SET " + ",".join(k + "=?" for k in f) + " WHERE batch=? AND kind=? AND key=? AND ver=?", (*f.values(), batch, kind, key, ver)); c.close()

# ---------- Kie ----------
def api_key():
    k = os.environ.get("KIE_API_KEY", "").strip()
    f = HOME / "KIE_KEY.txt"
    if not k and f.exists():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            if line.strip().startswith("KIE_API_KEY="): k = line.split("=", 1)[1].strip().strip("\"'")
    if not k: raise Stop(f"No Kie key yet. Open {f} in a text editor, paste your own key after KIE_API_KEY= and save. Do not paste it in the chat.")
    return k

class Refused(Exception): pass     # Kie answered and did not accept the job: nothing was started
class Unsure(Exception): pass      # no answer: the job may or may not have started

def req(url, data=None, timeout=180):
    r = urllib.request.Request(url, data=None if data is None else json.dumps(data).encode(), method="GET" if data is None else "POST",
                               headers={"Authorization": "Bearer " + api_key(), "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=timeout) as f: return json.loads(f.read())

def upload(path):
    mime = mimetypes.guess_type(str(path))[0] or "image/png"
    raw = Path(path).read_bytes()        # Kie keeps one file per name: the code in front keeps two ads with a KITCHEN.png apart
    data = {"base64Data": f"data:{mime};base64," + base64.b64encode(raw).decode(), "uploadPath": "ovia", "fileName": hashlib.md5(raw).hexdigest()[:10] + "_" + Path(path).name}
    for i in range(3):
        try: return req(UPLOAD, data)["data"]["downloadUrl"]
        except Exception as e:
            if i == 2: raise Refused(f"upload of {Path(path).name} failed: {str(e)[:150]}")
            time.sleep(5 * (i + 1))

def create(batch, model, inp):
    try:
        import kieguard              # only on the owner's Mac: its own credit guard counts these jobs too
        kieguard.batch_of = lambda: batch      # each ad has its own $100 there too; everything still counts in his total
        rid = kieguard.charge(model, inp)
    except ImportError: kieguard = rid = None
    except SystemExit as e: raise Refused(str(e))
    try: j = req(API + "/jobs/createTask", {"model": model, "input": inp})
    except urllib.error.HTTPError as e:
        if 400 <= e.code < 500:
            if rid: kieguard.refund(rid)
            raise Refused(f"Kie refused it ({e.code})")
        raise Unsure(f"Kie answered {e.code}")
    except Exception as e: raise Unsure(str(e)[:150])
    if j.get("code") != 200:
        if rid: kieguard.refund(rid)
        raise Refused(("Kie is out of credits" if j.get("code") == 402 else f"Kie refused it: {j.get('code')} {j.get('msg', '')}")[:200])
    return j["data"]["taskId"]

def poll(task, every, limit=5400):
    t0 = time.time()
    while time.time() - t0 < limit:
        try: d = req(f"{API}/jobs/recordInfo?taskId={task}")["data"]
        except Exception: time.sleep(every); continue
        if d.get("state") == "success": return json.loads(d["resultJson"])["resultUrls"][0]
        if d.get("state") == "fail": raise Refused("Kie could not make it: " + str(d.get("failMsg"))[:200])
        time.sleep(every)
    raise Unsure("still rendering; run the same command again to pick it up")

def download(url, out):
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_name(out.name + ".part")
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=600) as r, open(tmp, "wb") as f: shutil.copyfileobj(r, f)
            os.replace(tmp, out); return
        except Exception as e:
            if i == 3: raise Unsure("the download failed; run the same command again, it will not be rendered twice: " + str(e)[:120])
            time.sleep(5 * (i + 1))

# ---------- batch files ----------
def folder(batch):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", batch): raise Stop("Use only letters, numbers, - and _ in the batch name, for example B1530.")
    return HOME / batch

def load(batch):
    f = folder(batch) / "batch.json"
    if not f.exists(): raise Stop(f"No batch {batch} yet. Run: new {batch}")
    try: b = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e: raise Stop(f"batch.json is not valid: {e}")
    for k, d in (("format", "soap"), ("cast", []), ("takes", []), ("narration", []), ("body", []), ("hooks", {})): b.setdefault(k, d)
    if b["format"] not in FORMATS: raise Stop(f"format in batch.json must be one of: {', '.join(FORMATS)}.")
    keys = [x.get("key", "") for x in b["cast"] + b["takes"] + b["narration"]]
    for k in keys:
        if not re.fullmatch(r"[A-Za-z0-9_]{1,40}", k): raise Stop(f"Bad key in batch.json: {k!r}. Use letters, numbers and _.")
    if len(set(keys)) != len(keys): raise Stop("Two items in batch.json share the same key.")
    sec = {t["key"]: t.get("seconds") for t in b["takes"]}
    for t in b["takes"]: t["video_seconds"] = sum(sec[k] for k in t.get("videos", []) if isinstance(sec.get(k), int))
    return b

def ref_path(batch, r):
    """plugin:NAME.png = a product photo that ships with the plugin; anything else is inside the batch folder or a full path."""
    if r.startswith("plugin:"): return Path(__file__).resolve().parent.parent / "assets" / r[7:]
    p = Path(r).expanduser(); return p if p.is_absolute() else folder(batch) / p

def prompt_text(batch, item): return (folder(batch) / "prompts" / (item["key"] + ".txt")).read_text(encoding="utf-8").strip()

def approved(batch, what):
    c = db(); r = c.execute("SELECT hash FROM approvals WHERE batch=? AND what=?", (batch, what)).fetchone(); c.close()
    return bool(r) and r[0] == fingerprint(batch, what)

def fingerprint(batch, what):
    h = hashlib.sha256()
    if what == "script":
        for n in ("script.txt", "director_script.md"):
            f = folder(batch) / n
            if not f.exists() or not f.read_text(encoding="utf-8").strip(): raise Stop(f"{n} is empty. Write it before approving.")
            h.update(f.read_bytes())
    else:
        for it in load(batch)["cast"]:
            f = folder(batch) / "cast" / (it["key"] + ".png")
            if not f.exists(): raise Stop(f"{it['key']} is not made yet. Run cast first.")
            h.update(it["key"].encode() + f.read_bytes())
    return h.hexdigest()

# ---------- checks (free) ----------
def words(s): return re.findall(r"[a-z0-9]+", s.lower().replace("’", "").replace("'", ""))

def spoken(text):
    """Quoted text right after 'NAME (how): ' is spoken. Quotes anywhere else (a cut name, a pronunciation note) are not."""
    return [m.group(2) for m in re.finditer(r"(\([^()\"“]*\)|[A-Z][A-Z'. ]+)\s*:\s*[\"“]([^\"”]+)[\"”]", text)]

def price(kind, item, text="", fmt=""):
    if kind == "take": return max(item["seconds"], MUSE_MIN) * MUSE_RATE if on_muse(fmt, item) else item["seconds"] * RATE + item.get("video_seconds", 0) * VIDEO_IN
    return STILL * -(-max(1, len(text)) // 1000) if kind == "voice" else STILL

def sentences(script):
    """Every sentence of a script that has no NAME: lines (songs, narration, UGC); headings and [notes] are left out."""
    for line in script.splitlines():
        line = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", line).strip()
        if line.endswith(":") or re.match(r"(?i)\W*(batch|hooks?|body( copy)?|cta|scene|text|card|title|super|note|script|part|verse|chorus|bridge)\b[^.!?]{0,40}$", line): continue
        line = re.sub(r"^(?:[A-Z][A-Z'. ]+|(?i:hook|cta|body|v\.?o\.?)\s*\d*)\s*:\s*", "", line)
        for s in re.split(r"(?<=[.!?])\s+", line):
            if words(s): yield s.strip()

def workshop(t, p, sec):
    """What the Workshop method asks of a soap scene."""
    k, bad = t["key"], []
    if sec > WORKSHOP_MAX: bad.append(f"{k}: a soap scene is at most {WORKSHOP_MAX} seconds. Split it into two takes.")
    if not t.get("videos") and not t.get("nobody"): bad.append(f"{k}: no character videos. List them in \"videos\", or write \"nobody\": true for a shot with no person in it.")
    for w in WORKSHOP_BLOCKS:
        if not re.search(rf"^{w}", p, re.M): bad.append(f"{k}: the prompt has no {w} block (see workshop.md).")
    shots = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in re.finditer(r"^SHOT \d+ \(([\d.]+)-([\d.]+)s\)(.*)$", p, re.M)]
    if not shots: return bad + [f"{k}: write each shot on its own line as SHOT 1 (0-2s) ..."]
    if any(a[1] != b[0] for a, b in zip(shots, shots[1:])) or shots[0][0] != 0 or shots[-1][1] != sec: bad.append(f"{k}: the shot times must run on from 0 to {sec} with no gap.")
    if not t.get("nobody") and (spoken(shots[0][2]) or shots[0][1] > 3 or not re.search(r"\bwide\b", shots[0][2], re.I)): bad.append(f"{k}: SHOT 1 must be a 2 s wide shot of the whole place with nobody speaking. It is cut away in the edit.")
    for a, z, text in shots:
        n = sum(len(words(x)) for x in spoken(text))
        if n / max(z - a, .1) > 3.8: bad.append(f"{k}: {n} words in the {a:g}-{z:g}s shot is rushed. Give it more time.")
    return bad

def scene(t, p, sec):
    """What the one-scene-one-take method asks of a soap scene: (must be fixed, look at it)."""
    k, bad, look = t["key"], [], []
    if sec > SCENE_MAX: bad.append(f"{k}: a soap scene is at most {SCENE_MAX} seconds. Split it at a cut into two takes.")
    for w in SCENE_BLOCKS:
        if not re.search(rf"^{w}", p, re.M): bad.append(f"{k}: the prompt has no {w} block (see scene.md).")
    shots = [(float(m.group(1)), float(m.group(2)), m.group(3)) for m in re.finditer(r"^([\d.]+)-([\d.]+)s SHOT \d+\.(.*)$", p, re.M)]
    if not shots: return bad + [f"{k}: write each shot on its own line as 0.0-2.0s SHOT 1. ..."], look
    if any(a[1] != b[0] for a, b in zip(shots, shots[1:])) or shots[0][0] != 0 or shots[-1][1] != sec: bad.append(f"{k}: the shot times must run on from 0 to {sec} with no gap.")
    if re.search(r"\b(hand-?held|shaky|camera shak\w+)\b", re.sub(r"\bno (hand-?held|camera shake)\b", "", p, flags=re.I), re.I): bad.append(f"{k}: no handheld and no shake in a soap. Every camera stands still.")
    for i, (a, z, text) in enumerate(shots, 1):
        lines = spoken(text); n = sum(len(words(x)) for x in lines); room = z - a - n / 2.8
        if z <= a: bad.append(f"{k}: shot {i} has no length."); continue
        if len(lines) > 1: look.append(f"{k}: shot {i} has {len(lines)} lines. One line for each shot works best.")
        if n and room < .3: bad.append(f"{k}: shot {i} has no room round its line: {n} words need about {n / 2.8 + .6:.1f} s.")
        if not 1.2 <= z - a <= 4.6 and n < 11: look.append(f"{k}: shot {i} is {z - a:.1f} s (1.3 to 4 s works best).")
        if re.search(r"\b(zoom|push(es)? in|dolly|drifts?|pans?|tilts?)\b", text, re.I): look.append(f"{k}: shot {i} moves the camera. Only when somebody walks, or once for the big moment.")
    if all(spoken(x[2]) for x in shots): look.append(f"{k}: no silent shot. Where do we see a face react?")
    return bad, look

def checks(batch):
    b, bad, warn = load(batch), [], []
    if not b["takes"]: bad.append("batch.json has no takes.")
    sf = folder(batch) / "script.txt"; script = sf.read_text(encoding="utf-8") if sf.exists() else ""
    if not script.strip(): bad.append("script.txt is empty.")
    flat, said, shown = " " + " ".join(words(script)) + " ", [], []
    fmt, style = b["format"], b.get("style", "")
    if fmt == "pixar" and style not in PIXAR_STYLES: bad.append("a Pixar batch needs \"style\" in batch.json: acted, narrated or song.")
    silent = fmt == "pixar" and style == "song"; voiced = fmt == "hybrid" or (fmt == "pixar" and style == "narrated")      # voiced = a narrator recorded on their own
    for t in b["takes"]:
        k, sec = t["key"], t.get("seconds", 0)
        if not isinstance(sec, int) or not 2 <= sec <= MAX_SEC: bad.append(f"{k}: seconds must be a whole number from 2 to {MAX_SEC}."); continue
        if on_muse(fmt, t) and sec > MUSE_MAX: bad.append(f"{k}: a Muse 2 take is at most {MUSE_MAX} seconds. Split it into two takes."); continue
        if on_muse(fmt, t) and sec < MUSE_MIN: warn.append(f"{k}: Muse 2 makes at least {MUSE_MIN} s, so this take is made {MUSE_MIN} s long and costs {MUSE_MIN * MUSE_RATE} credits.")
        try: p = prompt_text(batch, t)
        except OSError: bad.append(f"{k}: prompts/{k}.txt is missing."); continue
        shown.append(p); refs = t.get("refs", [])
        if re.search(r"\bslow(ly)?\b(?![ -]motion)", re.sub(r"said slowly and clearly", "", p), re.I): warn.append(f"{k}: the word 'slow' makes the clip look laggy. Name the move and how far it goes.")
        if fmt in ("ugc", "talking", "pixar") and re.search(r"\b(holds?|holding)\b[^.]{0,30}\bphone\b", p, re.I): warn.append(f"{k}: 'holding the phone' draws a phone in the picture. If she is filming herself, say the picture is what the phone's camera sees.")
        if not refs: bad.append(f"{k}: no reference images.")
        vids, assets = t.get("videos", []), {x["key"] for x in b["takes"] if x.get("asset")}
        for v in vids:
            if v not in assets: bad.append(f"{k}: \"videos\" names {v}, which is not a take with \"asset\": true.")
        if t.get("asset") and vids: bad.append(f"{k}: a room test or character video uses no other videos.")
        top_v = max([int(n) for n in re.findall(r"\bVideo\s?(\d+)", p)] or [0])
        if top_v > len(vids): bad.append(f"{k}: the prompt names Video{top_v} but only {len(vids)} videos are listed.")
        if len(vids) > 2: warn.append(f"{k}: {len(vids)} character videos in one take is not tried yet; two work.")
        if fmt == "soap" and b.get("method") == "workshop" and not t.get("cta") and not t.get("asset"): bad += workshop(t, p, sec)
        if fmt == "soap" and b.get("method") == "scene" and not t.get("cta") and not t.get("asset"): x, y = scene(t, p, sec); bad += x; warn += y
        for v in t.get("voices", []):
            if not ref_path(batch, v).exists(): bad.append(f"{k}: voice file not found: {v}. Cut it out of an earlier take with sample.")
        if max([int(n) for n in re.findall(r"\bAudio\s?(\d+)", p)] or [0]) > len(t.get("voices", [])): bad.append(f"{k}: the prompt names an Audio that is not listed in \"voices\".")
        made = {f"cast/{i['key']}.png" for i in b["cast"]}
        for r in refs:
            if r.replace("\\", "/") not in made and not ref_path(batch, r).exists(): bad.append(f"{k}: reference not found: {r}")
        top = max([int(n) for n in re.findall(r"\bImage\s?(\d+)", p)] or [0])
        if top > len(refs): bad.append(f"{k}: the prompt names Image{top} but only {len(refs)} references are listed.")
        lines = spoken(p)
        if t.get("asset"): continue      # its words are only there to set the voice
        said += lines
        if silent and lines: bad.append(f"{k}: a song clip is silent, but this prompt has a spoken line.")
        if voiced and re.search(r"\([^()]*voice-?over[^()]*\)\s*:", p, re.I): bad.append(f"{k}: the narrator is recorded on their own. Take the voice-over line out of this clip.")
        n = sum(len(words(x)) for x in lines)
        top_w, warn_w = (TALK_MAX, TALK_WARN) if fmt == "talking" else (WPS_MAX, WPS_WARN)
        if fmt == "talking" and n and n / sec < 2.8: warn.append(f"{k}: {n} spoken words in {sec} s leaves pauses. Make the take about {-(-n * 10 // 33)} s.")
        if fmt == "talking" and re.search(r"\b(?:HARD|JUMP) CUT\b", p): bad.append(f"{k}: a talking head has no cuts inside a take. The phone stays where it is.")
        if n / sec > top_w: bad.append(f"{k}: {n} spoken words in {sec} s is too many. Split the take.")
        elif n / sec > warn_w: warn.append(f"{k}: {n} spoken words in {sec} s is tight.")
        for x in lines:
            if " " + " ".join(words(x)) + " " not in flat: bad.append(f"{k}: not word for word in the script: \"{x[:90]}\"")
        cuts = [float(x) for x in re.findall(r"(?:HARD|JUMP) CUT at ([\d.]+)\s?s", p) or re.findall(r"^([\d.]+)\s?s: hard cut", p, re.M)]
        for m in re.finditer(r"^(?:(?:HARD|JUMP) CUT at [\d.]+\s?s\s*-\s*)?(?:\(([\d.]+)-([\d.]+)s\):|([\d.]+)s to ([\d.]+)s, SHOT \d+:)(.*)$", p, re.M):
            x0, x1 = m.group(1) or m.group(3), m.group(2) or m.group(4)
            say, room = sum(len(words(x)) for x in spoken(m.group(5))), float(x1) - float(x0)
            if room > 0 and say / room > 3.4: warn.append(f"{k}: {say} words in the {x0}-{x1}s shot is rushed. Give it more time.")
        if cuts != sorted(set(cuts)) or (cuts and cuts[-1] >= sec): bad.append(f"{k}: the cut times are out of order or past the end.")
        for m in re.finditer(r"\(([^()]*voice-?over[^()]*)\)\s*:", p, re.I):
            if "lips closed" not in m.group(1).lower(): bad.append(f"{k}: a voice-over line does not say 'lips closed'.")
    for v in b["narration"]:
        k = v["key"]
        try: p = prompt_text(batch, v)
        except OSError: bad.append(f"{k}: prompts/{k}.txt is missing."); continue
        shown.append(p)
        if not 1 <= len(p) <= SPEECH_CHARS: bad.append(f"{k}: narration must be 1 to {SPEECH_CHARS:,} letters. Split it in two.")
        if v.get("voice", "Brian") not in VOICES: bad.append(f"{k}: the voice must be one of: {', '.join(VOICES)}.")
        if v.get("for", "body") not in ("body", *b["hooks"]): bad.append(f"{k}: \"for\" must be body or a hook name.")
        for s in sentences(p):
            if " " + " ".join(words(s)) + " " not in flat: warn.append(f"{k}: not word for word in the script: \"{s[:80]}\"")
    if voiced and not b["narration"]: bad.append("a narrated ad needs \"narration\" in batch.json.")
    if b["narration"] and not voiced: bad.append("narration is only for a hybrid or a narrated Pixar ad.")
    allsaid = " " + " ".join(words(" ".join(said))) + " "
    if fmt in ("ugc", "talking") or voiced or silent:
        hay = allsaid if fmt in ("ugc", "talking") else " " + " ".join(words(" ".join(shown))) + " "
        for s in sentences(script):
            if " " + " ".join(words(s)) + " " not in hay: warn.append(f"script line not in any take: \"{s[:80]}\"")
    else:
        for m in re.finditer(r"^\W*([A-Z][A-Z'. ]+?)\s*(?:\([^)]*\))?\W{0,3}:\W{0,3}(.+)$", script, re.M):
            if m.group(1).strip() in ("TEXT", "CARD", "SUPER", "TITLE", "HOOK", "SCENE", "NOTE"): continue
            line = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", m.group(2))
            for s in re.split(r"(?<=[.!?])\s+", line):
                if words(s) and " " + " ".join(words(s)) + " " not in allsaid: warn.append(f"script line not in any take: {m.group(1).strip()}: \"{s.strip()[:80]}\"")
    keys = {t["key"] for t in b["takes"]}; used = [x for x in b["body"] if isinstance(x, str)] + [x for v in b["hooks"].values() for x in v if isinstance(x, str)]
    for x in used:
        if x not in keys: bad.append(f"body/hooks name a take that does not exist: {x}")
        if x in {t["key"] for t in b["takes"] if t.get("asset")}: bad.append(f"{x} is a room test or character video. It is never in the ad.")
    for x in sorted(keys - set(used) - {t["key"] for t in b["takes"] if t.get("bonus") or t.get("asset")}): warn.append(f"{x} is not in the body or any hook.")
    if not b["body"]: bad.append("batch.json has no body order.")
    c = db(); cap = cap_of(c, batch)
    todo = sum(price("take", t, "", b["format"]) for t in b["takes"] if isinstance(t.get("seconds"), int) and not latest(c, batch, "take", t["key"])) + sum(STILL for i in b["cast"] if not latest(c, batch, "cast", i["key"])) + sum(voice_price(batch, v) for v in b["narration"] if not latest(c, batch, "voice", v["key"]))
    need = spent(c, batch) + todo; c.close()
    if todo and need > cap: bad.append(f"over budget: the whole plan needs about {need:,} Kie credits, the limit is {cap:,}. Shorten it by about {-(-(need - cap) // RATE)} seconds.")
    for x in b["body"] + [x for v in b["hooks"].values() for x in v]:
        if not isinstance(x, str) and not (isinstance(x, dict) and str(x.get("card", "")).strip()): bad.append(f"bad entry in body/hooks: {x}")
    return b, bad, warn

def voice_price(batch, v):
    try: return price("voice", v, prompt_text(batch, v))
    except OSError: return STILL

# ---------- paid work ----------
def make(batch, kind, item, ver, note=""):
    key = item["key"]; video, voice = kind == "take", kind == "voice"
    where = folder(batch) / {"take": "takes", "voice": "narration", "cast": "cast"}[kind]
    out = where / (f"{key}.png" if kind == "cast" else f"{key}_v{ver}.{'mp3' if voice else 'mp4'}")
    c = db(); row = c.execute("SELECT * FROM jobs WHERE batch=? AND kind=? AND key=? AND ver=?", (batch, kind, key, ver)).fetchone(); c.close()
    try:
        if row and row["state"] == "done" and Path(row["out"]).exists(): return key, "done", "already made"
        if row and not row["task"]: return key, row["state"], row["err"] or "sent before, but Kie never confirmed it. Look in your Kie log before using fix."
        if row and row["state"] == "failed": return key, "failed", row["err"]
        if row: task = row["task"]
        else:
            text = prompt_text(batch, item)
            muse = video and on_muse(load(batch)["format"], item)
            if muse: inp = {"prompt": re.sub(r"(?<![@\w])(Image|Audio|Video)(\d+)", r"@\1\2", text), "duration": max(item["seconds"], MUSE_MIN), "ratio": "9:16", "resolution": "720p"}
            elif video: inp = {"prompt": text, "reference_task_type": "reference", "resolution": "720P", "aspect_ratio": "9:16", "duration": item["seconds"], "audio": True}
            elif voice: inp = {"text": text, "voice": VOICES[item.get("voice", "Brian")], "stability": 0.4, "similarity_boost": 0.75, "style": 0.3, "speed": item.get("speed", 1.0)}
            else: inp = {"prompt": text, "aspect_ratio": item.get("aspect", "16:9"), "resolution": "2K"}
            clips = [newest(batch, "take", v) for v in item.get("videos", [])]
            if not all(clips): raise Stop(f"{key} needs {', '.join(v for v, f in zip(item['videos'], clips) if not f)} first.")
            reserve(batch, kind, key, ver, price(kind, item, text, load(batch)["format"]), str(out), note)
            try:
                urls = [upload(ref_path(batch, r)) for r in item.get("refs", [])]
                if urls: inp["reference_images" if muse else "reference_image_urls" if video else "image_input"] = urls
                if clips: inp["reference_videos" if muse else "reference_video_urls"] = [upload(f) for f in clips]
                sounds = [upload(ref_path(batch, v)) for v in item.get("voices", [])]
                if sounds and muse: inp["reference_audios"] = sounds
                elif sounds: inp["reference_audio_urls"] = sounds
                try: task = create(batch, MUSE if muse else VIDEO if video else SPEECH if voice else IMAGE, inp)
                except Refused as e:
                    if muse: raise Refused(MUSE_FAIL.format(why=str(e)[:160]))
                    raise
            except Unsure as e:
                mark(batch, kind, key, ver, state="unsure", err=str(e)); return key, "unsure", f"{e}. Not sent again. Look in your Kie log."
            except BaseException:      # not accepted, so nothing was charged: free the credits and the one generation
                c = db(); c.execute("DELETE FROM jobs WHERE batch=? AND kind=? AND key=? AND ver=?", (batch, kind, key, ver)); c.close(); raise
            mark(batch, kind, key, ver, state="rendering", task=task)
            print(f"  sent {key}", flush=True)
        try: url = poll(task, 15 if video else 6)
        except Refused as e:
            if video and on_muse(load(batch)["format"], item): e = Refused(MUSE_FAIL.format(why=str(e)[:160]))
            mark(batch, kind, key, ver, state="failed", err=str(e)); return key, "failed", str(e)
        if kind == "cast" and out.exists():
            old = where / "old"; old.mkdir(exist_ok=True); shutil.copy2(out, old / f"{key}_before_v{ver}.png")
        download(url, out); mark(batch, kind, key, ver, state="done", err=None); c = db(); c.execute("DELETE FROM picks WHERE batch=? AND kind=? AND key=?", (batch, kind, key)); c.close()      # a new one counts until they choose again
        return key, "done", str(out)
    except Unsure as e: return key, "rendering", str(e)
    except (Stop, Refused) as e: return key, "not sent", str(e)
    except OSError as e: return key, "not sent", str(e)

def run(batch, kind, items):
    if not items: return []
    api_key()
    with ThreadPoolExecutor(min(PARALLEL, len(items))) as ex:
        res = list(ex.map(lambda i: make(batch, kind, i, current(batch, kind, i["key"])), items))
    for k, s, m in res: print(f"  [{s}] {k}  {m}")
    return res

def current(batch, kind, key):
    c = db(); r = latest(c, batch, kind, key); c.close(); return r["ver"] if r else 1

def money(batch):
    c = db(); s, cap, t = spent(c, batch), cap_of(c, batch), spent(c); c.close()
    print(f"credits: {batch} about {s:,} of {cap:,}   all batches about {t:,} of {TOTAL_CAP:,}")

# ---------- commands ----------
def venv_python(): return HOME / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

def c_setup(a):
    HOME.mkdir(parents=True, exist_ok=True); f = HOME / "KIE_KEY.txt"
    if not f.exists():
        f.write_text("KIE_API_KEY=\n", encoding="utf-8")
        if os.name != "nt": f.chmod(0o600)
    if not join_ready():
        print("Installing the two small tools the join needs (Pillow and ffmpeg) into", HOME / ".venv")
        if not venv_python().exists(): subprocess.run([sys.executable, "-m", "venv", str(HOME / ".venv")], check=True)
        subprocess.run([str(venv_python()), "-m", "pip", "install", "-q", "pillow", "imageio-ffmpeg"], check=True)
    print("work folder:", HOME); print("join tools: ready")
    try: api_key()
    except Stop as e: print("kie key: MISSING.", e); return 1
    try: print("kie key: works, balance", f"{float(req(API + '/chat/credit')['data']):,.0f} credits")
    except Exception as e: print("kie key: found, but Kie did not accept it or could not be reached:", str(e)[:120]); return 1

def c_new(a):
    d = folder(a.batch)
    if (d / "batch.json").exists(): raise Stop(f"{a.batch} already exists in {d}. Nothing was changed.")
    for n in ("prompts", "cast", "refs", "takes", "narration", "deliver"): (d / n).mkdir(parents=True, exist_ok=True)
    for n in ("script.txt", "director_script.md"): (d / n).touch()
    (d / "batch.json").write_text(json.dumps({"name": a.name or a.batch, "format": a.format, **({"method": "scene"} if a.format == "soap" else {}), **({"style": "", "narration": []} if a.format == "pixar" else {"narration": []} if a.format == "hybrid" else {}), "cast": [], "takes": [], "body": [], "hooks": {}}, indent=2), encoding="utf-8")
    print("made", d)

def c_check(a):
    b, bad, warn = checks(a.batch)
    for x in bad: print("FIX  ", x)
    for x in warn: print("look ", x)
    sec = sum(t.get("seconds", 0) for t in b["takes"] if isinstance(t.get("seconds"), int))
    print(f"{len(b['takes'])} takes, {sec} s, about {sum(price('take', t, '', b['format']) for t in b['takes'] if isinstance(t.get('seconds'), int)) + len(b['cast']) * STILL + sum(voice_price(a.batch, v) for v in b['narration']):,} Kie credits in all (cap {BATCH_CAP:,}, $100)")
    print("READY" if not bad else f"{len(bad)} to fix"); return 1 if bad else 0

def c_approve(a):
    h = fingerprint(a.batch, a.what)
    c = db(); c.execute("INSERT OR REPLACE INTO approvals VALUES(?,?,?,?)", (a.batch, a.what, h, now())); c.close(); print(a.what, "approved")

def c_cast(a):
    b = load(a.batch)
    if not approved(a.batch, "script"): raise Stop("The director's script is not approved yet, or it changed after the yes. Show it to the editor first.")
    todo, own = list(b["cast"]), {f"cast/{i['key']}.png": i["key"] for i in b["cast"]}
    done, failed = set(), False
    while todo:            # faces first, then the sheets built from them
        wave = [i for i in todo if all(own.get(r.replace("\\", "/")) is None or own[r.replace("\\", "/")] in done for r in i.get("refs", []))]
        if not wave: break
        for k, s, _ in run(a.batch, "cast", wave):
            if s == "done": done.add(k)
            else: failed = True
        todo = [i for i in todo if i not in wave]
    for i in todo: print(f"  [waiting] {i['key']}  needs an image that is not made")
    money(a.batch); return 1 if failed or todo else 0

def seconds_of(path):
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0

def newest(batch, kind, key):
    c = db(); r = best(c, batch, kind, key); c.close()
    return Path(r["out"]) if r and Path(r["out"]).exists() else None

def c_voice(a):
    b, bad, _ = checks(a.batch); mine = {v["key"] for v in b["narration"]}
    if not mine: raise Stop("This batch has no narration in batch.json.")
    bad = [x for x in bad if x.split(":")[0] in mine]
    if bad: raise Stop("Not sent. Fix these first:\n  " + "\n  ".join(bad))
    if not approved(a.batch, "script"): raise Stop("The director's script is not approved yet, or it changed after the yes. Show it to the editor first.")
    res = run(a.batch, "voice", b["narration"]); film = {t["key"]: t["seconds"] for t in b["takes"]}
    for name, order in {"body": b["body"], **b["hooks"]}.items():
        files = [newest(a.batch, "voice", v["key"]) for v in b["narration"] if v.get("for", "body") == name]
        if files and all(files): print(f"  {name}: narration {sum(map(seconds_of, files)):.1f} s, clips {sum(film.get(x, 0) for x in order if isinstance(x, str))} s")
    money(a.batch); return 0 if all(s == "done" for _, s, _ in res) else 1

def c_render(a):
    b, bad, _ = checks(a.batch)
    if bad: raise Stop("Not sent. Fix these first:\n  " + "\n  ".join(bad))
    for w in ("script", "cast"):
        if (w == "script" or b["cast"]) and not approved(a.batch, w): raise Stop(f"The {w} is not approved yet, or it changed after the yes. Show it to the editor first.")
    for v in b["narration"]:
        if not newest(a.batch, "voice", v["key"]): raise Stop(f"{v['key']} is not recorded yet. Run voice first: the clips are made to fit its length.")
    unknown = set(a.keys) - {t["key"] for t in b["takes"]}
    if unknown: raise Stop("No such take: " + ", ".join(sorted(unknown)))
    todo = [t for t in b["takes"] if not a.keys or t["key"] in a.keys]
    first = [t for t in todo if t.get("asset") and not newest(a.batch, "take", t["key"])]
    if first and len(first) < len(todo):      # the room tests and character videos are looked at before a scene is paid for
        res = run(a.batch, "take", first); money(a.batch)
        print("Room tests and character videos only. Look at them, then run render again for the scenes."); return 0 if all(s == "done" for _, s, _ in res) else 1
    res = run(a.batch, "take", todo)
    money(a.batch); return 0 if all(s == "done" for _, s, _ in res) else 1

WORD = {"take": "render", "cast": "cast", "voice": "voice"}

def c_fix(a):
    b = load(a.batch); kind, item = next(((k, i) for k, l in (("take", b["takes"]), ("cast", b["cast"]), ("voice", b["narration"])) for i in l if i["key"] == a.key), (None, None))
    if not item: raise Stop(f"No take, cast image or narration called {a.key}.")
    if not a.note.strip(): raise Stop("A fix needs the editor's note.")
    c = db(); last = latest(c, a.batch, kind, a.key); c.close()
    if not last: raise Stop(f"{a.key} was never made. Use {WORD[kind]}.")
    if last["state"] == "rendering": raise Stop(f"{a.key} is still rendering. Run {WORD[kind]} again to pick it up.")
    if kind != "cast":
        bad = [x for x in checks(a.batch)[1] if x.startswith(a.key + ":")]
        if bad: raise Stop("Not sent. Fix these first:\n  " + "\n  ".join(bad))
    k, s, m = make(a.batch, kind, item, last["ver"] + 1, a.note); print(f"  [{s}] {k}  {m}")
    if s == "done": c = db(); c.execute("UPDATE notes SET done=1 WHERE batch=? AND key=?", (a.batch, a.key)); c.close()
    money(a.batch); return 0 if s == "done" else 1

def versions(batch, key):
    """Every picture of one cast item: {version: file}. The one in use is cast/KEY.png, the others are in cast/old."""
    d = folder(batch) / "cast"; c = db(); last = latest(c, batch, "cast", key); p = c.execute("SELECT ver FROM picks WHERE batch=? AND kind='cast' AND key=?", (batch, key)).fetchone(); c.close()
    out = {int(m.group(1)) - 1: f for f in (d / "old").glob(f"{key}_before_v*.png") for m in [re.search(r"_before_v(\d+)\.png$", f.name)] if m}
    out.update({int(m.group(1)): f for f in (d / "old").glob(f"{key}_v*.png") for m in [re.fullmatch(re.escape(key) + r"_v(\d+)\.png", f.name)] if m})
    now_ = p[0] if p else last["ver"] if last and (d / f"{key}.png").exists() else None
    if now_: out[now_] = d / f"{key}.png"
    return out, now_

def use(batch, key, ver):
    b = load(batch); kind = "take" if key in [t["key"] for t in b["takes"]] else "cast" if key in [i["key"] for i in b["cast"]] else None
    if not kind: raise Stop(f"No take or cast image called {key}.")
    c = db()
    try:
        if latest(c, batch, kind, key) and latest(c, batch, kind, key)["state"] in ("sending", "rendering"): raise Stop(f"{key} is still being made.")
        if kind == "take":
            r = c.execute("SELECT out FROM jobs WHERE batch=? AND kind='take' AND key=? AND ver=? AND state='done'", (batch, key, ver)).fetchone()
            if not r or not Path(r["out"]).exists(): raise Stop(f"{key} has no version {ver}.")
        else:
            have, cur = versions(batch, key)
            if ver not in have: raise Stop(f"{key} has no version {ver}.")
            if ver != cur:      # nothing is lost: the one in use moves to old under its own number
                old = folder(batch) / "cast" / "old"; old.mkdir(exist_ok=True); shutil.copy2(have[cur], old / f"{key}_v{cur}.png"); shutil.copy2(have[ver], have[cur])
        c.execute("INSERT OR REPLACE INTO picks VALUES(?,?,?,?)", (batch, kind, key, ver))
    finally: c.close()
    return kind

def c_use(a):
    k = use(a.batch, a.key, a.version); print(f"{a.key}: version {a.version} is used now." + (" The cast changed, so their yes to the cast is needed again before the next render." if k == "cast" else " Run join again."))

def join_ready():
    py = venv_python()
    if py.exists() and subprocess.run([str(py), "-c", "import PIL, imageio_ffmpeg"], capture_output=True).returncode == 0: return True
    try: import PIL  # noqa: F401
    except ImportError: return False
    return bool(shutil.which("ffmpeg"))

def ffmpeg():
    f = shutil.which("ffmpeg")
    if f: return f
    r = subprocess.run([str(venv_python()), "-c", "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"], capture_output=True, text=True) if venv_python().exists() else None
    if not r or r.returncode: raise Stop("The join tools are missing. Run: setup")
    return r.stdout.strip()

ENC = ["-r", "24", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-video_track_timescale", "12288",
       "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart"]

def ff(args):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: raise Stop("ffmpeg: " + r.stderr.strip()[-400:])

def card(text, out):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (720, 1280), "black"); d = ImageDraw.Draw(im); size = 60
    def font(s):
        for n in ("arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "DejaVuSans-Bold.ttf"):
            try: return ImageFont.truetype(n, s)
            except OSError: pass
        return ImageFont.load_default(s)
    def wrap(f):
        lines, cur = [], ""
        for w in text.split():
            t = (cur + " " + w).strip()
            if cur and d.textlength(t, font=f) > 620: lines.append(cur); cur = w
            else: cur = t
        return lines + [cur]
    while size > 24 and any(d.textlength(l, font=font(size)) > 620 for l in wrap(font(size))): size -= 4
    f = font(size); lines = wrap(f); y = 640 - len(lines) * size * 0.6
    for l in lines: d.text(((720 - d.textlength(l, font=f)) / 2, y), l, font=f, fill="white"); y += size * 1.2
    png = out.with_suffix(".png"); im.save(png)
    ff(["-loop", "1", "-i", png, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "1.5", "-vf", "fps=24,format=yuv420p", *ENC, out])

def c_sample(a):
    """Cut one person's voice out of a finished take, so the same voice speaks in every later scene."""
    b = load(a.batch); src = newest(a.batch, "take", a.key) if a.key in {t["key"] for t in b["takes"]} else None
    if not src: raise Stop(f"There is no finished take called {a.key}.")
    if a.end - a.start < 2: raise Stop("A voice sample needs at least 2 seconds in which only this person talks.")
    name = re.sub(r"[^A-Z0-9]+", "_", a.name.upper()).strip("_"); out = folder(a.batch) / "refs" / f"VOICE_{name}.wav"
    if not name: raise Stop("Give the name of the person.")
    if out.exists(): raise Stop(f"{out.name} is there already. Every scene uses the same one.")
    out.parent.mkdir(exist_ok=True); ff(["-i", src, "-ss", str(a.start), "-to", str(a.end), "-vn", "-ac", "1", "-ar", "44100", out]); print(f'saved. Put "voices": ["refs/{out.name}"] in every later take of {a.name}.')

def c_join(a):
    try: import PIL  # noqa: F401
    except ImportError:
        py = venv_python()
        if py.exists() and Path(sys.prefix) != HOME / ".venv": return subprocess.run([str(py), str(Path(__file__).resolve()), "join", a.batch]).returncode
        raise Stop("The join tools are missing. Run: setup")
    b = load(a.batch); d = folder(a.batch); work = d / "takes" / "ready"; work.mkdir(parents=True, exist_ok=True)
    orders = {"body": b["body"], **b["hooks"]}; c = db(); src = {}
    for name in b["hooks"]:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", name): raise Stop(f"Bad hook name: {name!r}. Use letters, numbers, - and _.")
    bonus = [t["key"] for t in b["takes"] if t.get("bonus") and best(c, a.batch, "take", t["key"])]
    for k in {x for o in orders.values() for x in o if isinstance(x, str)} | set(bonus):
        r = best(c, a.batch, "take", k)
        if not r or not Path(r["out"]).exists(): raise Stop(f"{k} is not made yet, so nothing was joined. Run render first.")
        src[k] = Path(r["out"])
    c.close()
    for k, p in src.items():       # whole take, nothing trimmed: same size and frame rate for every file, even loudness
        out = work / (p.stem + ".mp4")
        if not out.exists() or out.stat().st_mtime < p.stat().st_mtime:
            ff(["-i", p, "-filter_complex", "[0:v]fps=24,scale=720:1280,setsar=1[v];[0:a]aresample=48000,loudnorm=I=-16:TP=-1.5:LRA=11[a]", "-map", "[v]", "-map", "[a]", *ENC, out])
        src[k] = out
    safe = re.sub(r"[^A-Za-z0-9#_-]+", "_", b.get("name") or a.batch)
    for name, order in orders.items():
        if not order: continue
        parts = []
        for x in order:
            if isinstance(x, str): parts.append(src[x]); continue
            o = work / ("card_" + hashlib.sha1(x["card"].encode()).hexdigest()[:10] + ".mp4")
            if not o.exists(): card(x["card"], o)
            parts.append(o)
        lst = work / f"{name}.txt"; lst.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
        out = d / "deliver" / f"{safe}_{name}.mp4"; out.parent.mkdir(exist_ok=True)
        ff(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", out]); print(" ", out)
    for k in bonus: o = d / "deliver" / f"{safe}_BONUS_{k}.mp4"; shutil.copy2(src[k], o); print(" ", o)
    for v in b["narration"]:
        p = newest(a.batch, "voice", v["key"])
        if p: o = d / "deliver" / f"{safe}_{v['key']}.mp3"; shutil.copy2(p, o); print(" ", o)

def c_status(a):
    b = load(a.batch); c = db(); print(f"{a.batch}  {b.get('name', '')}\n  {folder(a.batch)}")
    for w in ("script", "cast"):
        try: ok = approved(a.batch, w)
        except Stop: ok = False
        print(f"  {w}: {'approved' if ok else 'not approved'}")
    for kind, items in (("cast", b["cast"]), ("voice", b["narration"]), ("take", b["takes"])):
        for i in items:
            r = latest(c, a.batch, kind, i["key"]); print(f"  {kind:5}{i['key']:24}{(r['state'] + '  v' + str(r['ver']) + '  ' + (r['err'] or '')) if r else 'not made'}")
    c.close()
    for f in sorted((folder(a.batch) / "deliver").glob("*.mp[34]")): print("  delivered", f.name)
    money(a.batch)

def c_notes(a):
    b = load(a.batch); c = db()
    if a.done is not None: c.execute("UPDATE notes SET done=1 WHERE batch=? AND id=?", (a.batch, a.done))
    rows = c.execute("SELECT * FROM notes WHERE batch=? AND done=0 ORDER BY id", (a.batch,)).fetchall(); c.close(); total = 0
    item = {i["key"]: ("take", i) for i in b["takes"]}; item.update({i["key"]: ("cast", i) for i in b["cast"]}); item.update({i["key"]: ("voice", i) for i in b["narration"]})
    for r in rows: print(f"  {r['id']}  {r['key']}: {r['text']}"); [print("        picture with this note (look at it):", HOME / "uploads" / a.batch / "note" / x) for x in (r["images"] or "").split("|") if x]
    for k in {r["key"] for r in rows} & set(item): total += voice_price(a.batch, item[k][1]) if item[k][0] == "voice" else price(*item[k], "", b["format"])
    print(f"{len(rows)} open notes" + (f", about {total:,} Kie credits (${total / BATCH_CAP * 100:,.2f}) to redo those items once" if total else ""))

def c_credits(a):
    if a.raise_to is not None:
        if not a.batch or a.raise_to < 1: raise Stop("Use: credits BATCH --raise-to 70000")
        load(a.batch); c = db(); c.execute("INSERT OR REPLACE INTO caps VALUES(?,?)", (a.batch, a.raise_to)); c.close()
    c = db(); rows = [a.batch] if a.batch else [r[0] for r in c.execute("SELECT DISTINCT batch FROM jobs ORDER BY batch")]
    for x in rows: print(f"  {x:14}{spent(c, x):>9,} of {cap_of(c, x):,}")
    print(f"  {'ALL':14}{spent(c):>9,} of {TOTAL_CAP:,}"); c.close()
    try: print(f"  Kie balance   {float(req(API + '/chat/credit')['data']):,.0f}")
    except Exception: print("  Kie balance   could not be read")

def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding="utf-8")
        except Exception: pass
    p = argparse.ArgumentParser(prog="ovia.py"); sub = p.add_subparsers(dest="cmd", required=True)
    def add(n, f, *args):
        q = sub.add_parser(n); q.set_defaults(f=f)
        for names, kw in args: q.add_argument(*names, **kw)
    B = (("batch",), {})
    add("setup", c_setup); add("new", c_new, B, (("--name",), {"default": ""}), (("--format",), {"choices": FORMATS, "default": "soap"})); add("voice", c_voice, B); add("check", c_check, B)
    add("approve", c_approve, B, (("what",), {"choices": ["script", "cast"]})); add("cast", c_cast, B)
    add("render", c_render, B, (("keys",), {"nargs": "*"})); add("fix", c_fix, B, (("key",), {}), (("--note",), {"required": True}))
    add("use", c_use, B, (("key",), {}), (("version",), {"type": int})); add("join", c_join, B); add("sample", c_sample, B, (("key",), {}), (("name",), {}), (("start",), {"type": float}), (("end",), {"type": float})); add("status", c_status, B); add("notes", c_notes, B, (("--done",), {"type": int})); add("credits", c_credits, (("batch",), {"nargs": "?"}), (("--raise-to",), {"type": int}))
    a = p.parse_args(argv)
    try: return a.f(a) or 0
    except Stop as e: print("STOP:", e); return 1
    except subprocess.CalledProcessError as e: print("STOP: a setup step failed:", e); return 1

if __name__ == "__main__": sys.exit(main())
