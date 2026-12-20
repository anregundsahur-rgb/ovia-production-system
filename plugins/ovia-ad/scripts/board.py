#!/usr/bin/env python3
"""board.py - the page behind /ovia-ad:board. Shows the ads on THIS computer in the browser. Standard library only, spends nothing.

  board.py                    start it if needed and open the page
  board.py name "Leo"         whose Asana batches to show
  board.py wait               wait until a name is typed on the page, then print it
  board.py asana FILE...      save what the Asana connector answered (its JSON, as it came) as that person's batches
  board.py forgot             they forgot the passcode: the page lets them choose a new one
  board.py stop               close it

It answers only to this computer (127.0.0.1), never serves the key file, and closes itself after two hours without a visitor.
"""
import contextlib, hashlib, hmac, json, os, re, secrets, shutil, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request, webbrowser
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ads, desk, ovia
from desk import read, write, set_me, ask

PORTS, IDLE = desk.PORTS, 7200
KINDS = {".mp4": "video/mp4", ".png": "image/png", ".mp3": "audio/mpeg", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".mov": "video/quicktime", ".m4v": "video/mp4", ".webm": "video/webm"}
PIC, FILM = (".png", ".jpg", ".jpeg", ".webp"), (".mp4", ".mov", ".m4v", ".webm")
TAKES = {"note": (PIC, 20), "person": (PIC, 20), "ref": (FILM, 500), "final": (FILM + PIC, 20000)}      # what may be uploaded, and its limit in MB
PROJECT = "OVIA | CREATIVE ROADMAP"
LAUNCH = True       # the Ready to launch button spends real ad money. turned on for the team 2026-12-17; False hides it and refuses the press
VERSION = json.loads((Path(__file__).resolve().parents[1] / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
LATEST = "https://raw.githubusercontent.com/anregundsahur-rgb/ovia-production-system/main/plugins/ovia-ad/.claude-plugin/plugin.json"
DOLLAR = ovia.BATCH_CAP / 100
def build(): return hashlib.sha1(b"".join((Path(__file__).resolve().parent / n).read_bytes() for n in ("board.py", "board.html", "ovia.py", "desk.py", "ads.py", "ads.html")) + str(ovia.HOME.resolve()).encode()).hexdigest()[:12]
BUILD = build()

def batches():
    if not ovia.HOME.exists(): return []
    d = [f.parent for f in ovia.HOME.glob("*/batch.json") if re.fullmatch(r"[A-Za-z0-9_-]{1,40}", f.parent.name)]
    return [p.name for p in sorted(d, key=lambda p: -max(x.stat().st_mtime for x in (p, p / "batch.json", p / "deliver", p / "takes") if x.exists()))]

def url(p): return "/file/" + urllib.parse.quote(p.relative_to(ovia.HOME).as_posix()) + f"?v={int(p.stat().st_mtime)}"

# ---------- name, Asana batches, marks ----------
lock = desk.lock
def same(a, b): return str(a).strip().lower() == str(b).strip().lower()
def asana():
    """The saved batches, only if they belong to the name on the page."""
    d, me = read("asana.json", {}), read("board.json", {}).get("name", "")
    return d if me and same(d.get("name", ""), me) else {}

FIELDS = {"status": "asana_status", "brief link": "brief_url", "format": "format", "brief type": "brief_type", "priority": "priority", "strategist": "strategist", "day started": "day_started",
          "day launched": "day_launched", "avatar": "avatar", "awareness level": "awareness", "batch #": "batch", "naming scheme": "naming_scheme"}
def tasks(x):
    """Every Asana task in the connector's answer, however it is wrapped."""
    if isinstance(x, str):
        with contextlib.suppress(ValueError):
            if x.lstrip()[:1] in "{[" and x.strip(): yield from tasks(json.loads(x))
    elif isinstance(x, list):
        for i in x: yield from tasks(i)
    elif isinstance(x, dict):
        if x.get("gid") and isinstance(x.get("custom_fields"), list): yield x
        else:
            for v in x.values(): yield from tasks(v)
def ours(m): return PROJECT in str((m.get("project") or {}).get("name", "")).upper()      # the name has a flower in front of it
def row(t):
    r = dict.fromkeys(FIELDS.values(), "")
    for f in t["custom_fields"]:
        k = FIELDS.get(str(f.get("name", "")).strip().lower())
        if k: r[k] = re.sub(r"^[^\w$(]+", "", str(f.get("display_value") or "")).strip()
    for k in ("day_started", "day_launched"): r[k] = r[k][:10]
    m = re.match(r"\s*BATCH\s*#?\s*(\d+)\s*[-:]*\s*", t.get("name", ""), re.I); r["batch"] = re.sub(r"\D", "", r["batch"]) or (m.group(1) if m else "")
    web = lambda u: u if str(u).startswith("https://") else ""
    ms = t.get("memberships") or []; ms = [m for m in ms if ours(m)] or ms; sec = [(s.get("section") or {}).get("name", "") for s in ms]
    r.update(title=re.sub(r"_AI\s*$", "", t.get("name", "")[m.end() if m else 0:]).strip() or t.get("name", ""), gid=str(t["gid"]), assigned_on=str(t.get("created_at") or "")[:10], completed=bool(t.get("completed")),
             asana_url=web(t.get("permalink_url")), brief_url=web(r["brief_url"]), section=sec[0] if sec else "", editor=(t.get("assignee") or {}).get("name", "") or "", role=role(t, r["strategist"]), wrote=role({**t, "assignee": None}, r["strategist"]) == "strategist")
    return r
def role(t, strategist):
    """What this person is on a batch: editor when the task is theirs, strategist when they wrote it and somebody else edits. "" = neither."""
    me = desk.me(); a = t.get("assignee")
    if "assignee" not in t or a and (me.get("gid") and str(a.get("gid")) == me["gid"] or same(a.get("name", ""), me.get("name", ""))): return "editor"
    names = {x.strip().lower() for x in (me.get("sheet", ""), me.get("name", "")) if x.strip()}
    return "strategist" if strategist.strip().lower() in names else ""
def save_asana(files):
    me = read("board.json", {}).get("name", "")
    if not me: raise ovia.Stop('No name yet. Run: name "THEIR NAME"')
    got, wrote = {}, {}
    for f in files:
        t = Path(f).expanduser().read_text(encoding="utf-8", errors="replace"); a = min([i for i in (t.find("{"), t.find("[")) if i >= 0], default=-1)
        try: d = json.JSONDecoder().raw_decode(t[a:])[0] if a >= 0 else None
        except ValueError: d = None
        if d is None: raise ovia.Stop(f"{f} is not the connector's JSON. The old list was kept.")
        for x in tasks(d):
            w = row(x); wrote[w["strategist"]] = wrote.get(w["strategist"], 0) + 1
            if w["role"]: got[w["gid"]] = w
        if not got and not any(True for _ in tasks(d)) and '"data"' not in t and '\\"data\\"' not in t: raise ovia.Stop(f"No Asana tasks in {f}. Ask for the custom fields too. The old list was kept.")
    was = asana().get("ads", []); old = {r["gid"] for r in was}; seen = {str(x["gid"]) for f in files for x in tasks(Path(f).expanduser().read_text(encoding="utf-8", errors="replace"))}
    for w in was:      # only the newest of the project are read each time: older batches they wrote stay
        if w.get("role") == "strategist" and w["gid"] not in seen: got[w["gid"]] = w
    write("asana.json", {"name": me, "pulled": time.strftime("%Y-%m-%d %H:%M"), "ads": sorted(got.values(), key=lambda r: r["assigned_on"], reverse=True)})
    print(f"saved {len(got)} batches for {me}" + (f", {len(set(got) - old)} new" if old else ""))
    like = {k: n for k, n in wrote.items() if k and k.lower()[:3] == me.lower()[:3]}
    if not desk.me().get("sheet") and like and not any(same(k, me) for k in like): print("strategist names that look like them (save the right one with desk who --sheet, then run this again):", ", ".join(f"{k} ({n})" for k, n in like.items()))

pulling = {"error": "", "all": 0}
FIELDS_API = "name,created_at,completed,permalink_url,assignee.name,memberships.project.gid,memberships.project.name,memberships.section.name,custom_fields.name,custom_fields.display_value"
def asana_key():
    """Their own Asana key, if they gave one: read when needed, sent only to app.asana.com, never shown."""
    f = ovia.HOME / "ASANA_KEY.txt"; t = f.read_text(encoding="utf-8").strip() if f.is_file() else ""; return t.split("=", 1)[-1].strip().strip("\"'")
def api(path, **q):
    with urllib.request.urlopen(urllib.request.Request("https://app.asana.com/api/1.0" + path + "?" + urllib.parse.urlencode(q), headers={"Authorization": "Bearer " + asana_key()}), timeout=40) as f: return json.loads(f.read())
def auto_pull():
    """With a key: the batches assigned to them, read by itself every five minutes. Read only. A strange answer keeps the old list."""
    if not asana_key(): return False
    try:
        who, me = api("/users/me", opt_fields="name,workspaces.gid")["data"], desk.me()
        if not me.get("name"): return False
        if not same(who["name"], me["name"]): pulling["error"] = f"The Asana key belongs to {who['name']}, not to {me['name']}."; return False
        if me.get("gid") != who["gid"]: set_me(gid=who["gid"])
        got = []
        for w in who["workspaces"]:
            off = {}
            for _ in range(60):
                d = api("/tasks", assignee="me", workspace=w["gid"], limit=100, opt_fields=FIELDS_API, **off); got += [row(t) for t in d["data"] if any(ours(m) for m in t.get("memberships") or [])]
                if not d.get("next_page"): break
                off = {"offset": d["next_page"]["offset"]}
            else: raise ValueError("too many pages")
        old = asana().get("ads", []); mine = [a for a in old if a.get("role", "editor") == "editor"]; gone = {a["gid"] for a in mine} - {a["gid"] for a in got}
        if not got or len(gone) > max(5, len(mine) // 5): raise ValueError("half a list")
        wrote = [a for a in old if a.get("role") == "strategist"]; home_ = next((m["project"]["gid"] for t in d["data"] for m in t.get("memberships") or [] if ours(m)), None)
        if home_ and time.time() - pulling["all"] > 3600:      # once an hour the whole project, for the batches they wrote and somebody else edits
            off, every = {}, []
            for _ in range(60):
                x = api(f"/projects/{home_}/tasks", limit=100, opt_fields=FIELDS_API, **off); every += x["data"]
                if not x.get("next_page"): break
                off = {"offset": x["next_page"]["offset"]}
            else: raise ValueError("too many pages")
            wrote = [w for w in map(row, every) if w["role"] == "strategist"]; pulling["all"] = time.time()
        write("asana.json", {"name": desk.me()["name"], "pulled": time.strftime("%Y-%m-%d %H:%M"), "ads": sorted(got + [a for a in wrote if a["gid"] not in {g["gid"] for g in got}], key=lambda r: r["assigned_on"], reverse=True)}); pulling["error"] = ""; return True
    except urllib.error.HTTPError as e: pulling["error"] = "Asana refused the key. Make a new one." if e.code in (401, 403) else f"Asana answered {e.code}."
    except OSError: pulling["error"] = "Could not reach Asana."
    except (ValueError, KeyError, TypeError): pulling["error"] = "Asana's answer looked wrong, so your list was kept."
    return False
news = {"v": "", "at": 0.0}
def look_for_update():
    """Is there a newer version on GitHub? Asked four times a day. Nothing about the person is sent."""
    if time.time() - news["at"] < 21600: return
    news["at"] = time.time()
    try:
        with urllib.request.urlopen(LATEST, timeout=15) as f: v = str(json.loads(f.read(20000))["version"])
        n = lambda x: [int(i) for i in x.split(".")]; news["v"] = v if n(v) > n(VERSION) else ""
    except (OSError, ValueError, KeyError, TypeError): pass
def watch():
    while True:
        auto_pull(); look_for_update(); time.sleep(300)

def number(name):
    m = re.fullmatch(r"(?:B|BATCH)?[-_]?0*(\d+)", name, re.I); return m.group(1) if m else None
def auto(ad, v, mark):
    """Our status, worked out from what is really on this computer. Only Done and Launched are the editor's own mark."""
    if mark: return [mark["mark"], "b-done"]
    if (ad or {}).get("asana_status") == "Launched": return ["Launched in Asana", "b-gray"]
    if not v: return ["Not started", "b-gray"]
    if v.get("broken"): return ["Needs a look", "b-fail"]
    if v["busy"]: return ["Rendering", "b-run"]
    if v["open"]: return ["Revisions waiting", "b-new"]
    if v["files"]: return ["Ready to be reviewed", "b-prog"]
    for s, what in zip(v["steps"], ("Writing the script", "Making the characters", "Making the videos", "Joining the ad")):
        if not s[2]: return [what, "b-run"]
    return ["In production", "b-run"]
def board():
    """One row per ad: the Asana batches of this person, then the ads that are only on this computer."""
    a, marks, rows, used = asana(), read("board.json", {}).get("marks", {}), [], set(); mine = batches(); byn = {}
    for n in mine:
        if number(n): byn.setdefault(number(n), n)
    for ad in a.get("ads", []):
        f = byn.get(ad["batch"].lstrip("0")) if ad["batch"] else None; used.add(f); key = f or ("B" + ad["batch"] if ad["batch"] else "T" + ad["gid"])
        if any(r["key"] == key for r in rows): key, f = "T" + ad["gid"], None
        v = view(f, False) if f else None; rows.append({"kind": "assigned", "key": key, "folder": f or "", "ad": ad, "view": v, "mark": marks.get(key), "auto": auto(ad, v, marks.get(key))})
    for n in mine:
        if n not in used: v = view(n, False); rows.append({"kind": "own", "key": n, "folder": n, "ad": None, "view": v, "mark": marks.get(n), "auto": auto(None, v, marks.get(n))})
    return rows
def verdict_day():
    """The day-7 verdicts for the page. Once a day, from 09:00, the check goes in the line by itself when a batch is due."""
    due, day, me = desk.verdicts_due(), time.strftime("%Y-%m-%d"), read("board.json", {})
    if due and time.localtime().tm_hour >= 9 and me.get("name") and me.get("verdict_day") != day: desk.set_me(verdict_day=day); desk.press("verdicts", "RESULTS")
    return {"list": desk.verdicts()[:60], "due": len(due)}
def home():
    me, a, c = read("board.json", {}), asana(), ovia.db()
    try: day, month, total = (c.execute("SELECT COALESCE(SUM(est),0) FROM jobs WHERE at LIKE ?", (p + "%",)).fetchone()[0] for p in (time.strftime("%Y-%m-%d"), time.strftime("%Y-%m"), "")); clips = c.execute("SELECT COUNT(*) FROM jobs WHERE kind='take' AND state='done' AND at LIKE ?", (time.strftime("%Y-%m") + "%",)).fetchone()[0]
    finally: c.close()
    return {"launch": LAUNCH, "update": news["v"], "days": days(), "ideas": read("ideas.json", []), "results": read("results.json", {}), "verdicts": verdict_day(), "learnings": desk.learnings(), "rules": desk.team_rules(), "people": read("people.json", []), "gid": bool(me.get("gid")), "auto": bool(asana_key()), "auto_error": pulling["error"], "name": me.get("name", ""), "pulled": a.get("pulled", ""), "listening": time.time() - waiting[0] < 5, "reading": time.time() - me.get("asked", 0) < 600 and not a, "rows": board(), "claude": desk.listening(), "presses": desk.last(), "chats": desk.chats(), "scripts": desk.scripts(), "swipe": swipe(), "credits": {"day": day, "month": month, "total": total, "clips": clips, "rate": DOLLAR}}
waiting, swiping = [0.0], {"at": 0, "v": None}
def swipe():
    """The phone app: is it open, and how many ads are in it. Looked up at most every 5 seconds."""
    if time.time() - swiping["at"] > 5: n = ads.load("ads.json", {"ads": []})["ads"]; swiping.update(at=time.time(), v={"link": ads.link(), "ads": len(n), "new": sum(1 for a in n if not ads.load("marks.json", {}).get(a["id"]))})
    return swiping["v"]
def days():
    """Credits and clips of the last 14 days, for the two charts."""
    c = ovia.db(); d = [time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400 * k)) for k in range(13, -1, -1)]
    try: got = {r[0]: (r[1], r[2]) for r in c.execute("SELECT substr(at,1,10), COALESCE(SUM(est),0), SUM(kind='take' AND state='done') FROM jobs WHERE at>=? GROUP BY 1", (d[0],))}
    finally: c.close()
    return [{"day": x, "credits": got.get(x, (0, 0))[0], "clips": got.get(x, (0, 0))[1] or 0} for x in d]
def up(p): return "/up/" + urllib.parse.quote(p.relative_to(ovia.HOME / "uploads").as_posix()) + f"?v={int(p.stat().st_mtime)}"
def extras(key, ad):
    """What belongs to a batch besides the clips: the strategist's script, their own pictures, the finished edits and the Frame.io folder."""
    f = lambda k: [{"name": p.name, "url": up(p), "mb": round(p.stat().st_size / 1e6, 1)} for p in desk.files(key, k)]
    out = ovia.HOME / "Frame.io" / scheme(key, ad) if scheme(key, ad) else None
    return {"brief": desk.brief_script(key), "person": f("person"), "final": f("final"), "scheme": scheme(key, ad), "ready": sorted(p.name for p in out.glob("*") if p.is_file()) if out and out.is_dir() else [], "folder": str(out or ""), "link": desk.folder_link(key)}
def scheme(key, ad):
    s = (ad or {}).get("naming_scheme") or next((x["naming"] for x in desk.scripts() if x["batch"] and key == "B" + x["batch"]), ""); return s if re.fullmatch(r"BATCH#\d{1,5}-[A-Za-z0-9_-]{3,160}", s) else ""
def frameio(key, ad):
    """One folder named with the naming scheme, the finished videos inside as scheme-v1, -v2 ... The originals stay where they are."""
    s = scheme(key, ad); films = [p for p in desk.files(key, "final") if p.suffix.lower() in FILM]
    if not s: raise ovia.Stop("This batch has no naming scheme in Asana yet. Read Asana again when it has one.")
    if not films: raise ovia.Stop("Add your finished videos first.")
    d = ovia.HOME / "Frame.io" / s; t = d.with_name(d.name + ".new"); shutil.rmtree(t, ignore_errors=True); t.mkdir(parents=True)
    for i, p in enumerate(films, 1):
        o = t / f"{s}-v{i}{p.suffix.lower()}"
        try: os.link(p, o)
        except OSError: shutil.copy2(p, o)
    shutil.rmtree(d, ignore_errors=True); os.replace(t, d); return len(films)
def show_folder(p):
    if os.name == "nt": os.startfile(p)
    else: subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def hear(f):
    """A voice note to text, on this computer only."""
    r = subprocess.run([ads.python(), "-c", ads.HEAR, str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    if r.returncode or not r.stdout.strip(): raise ovia.Stop("The speech reader is not installed on this computer. Type the note, or use your keyboard's dictation.")
    return json.loads(r.stdout.strip().splitlines()[-1])[1]
def title_of(r):
    a = r["ad"]
    return (a["naming_scheme"] or f"BATCH#{a['batch']}-{a['title']}" if a and a["batch"] else a["title"] if a else r["view"]["name"])[:110]
def pics(key, d): return [n for n in (d.get("images") or [])[:6] if n in [p.name for p in desk.files(key, "note")]]
def start(d):
    """The buttons. Returns (press number, whether it is new)."""
    what, key = d.get("what"), str(d.get("key", ""))
    if not read("board.json", {}).get("name"): raise ovia.Stop("Type your name first.")
    if what == "pull": set_me(asked=time.time()); return desk.press("pull", "ASANA")
    if what == "round": return desk.press("round", "ADS")
    if what == "ideas": return desk.press("ideas", "IDEAS", note=str(d.get("note", "")).strip()[:500])
    if what == "results": return desk.press("results", "RESULTS")
    if what == "verdicts": return desk.press("verdicts", "RESULTS")
    if what == "write":
        u, f, note = str(d.get("url", "")).strip()[:500], str(d.get("file", "")), str(d.get("note", "")).strip()[:2000]
        if d.get("format") not in ovia.FORMATS: raise ovia.Stop("Pick a format.")
        if u and not re.fullmatch(r"https://\S+", u): raise ovia.Stop("Paste a link that starts with https://")
        if f and f not in [p.name for p in desk.files("NEW", "ref")]: raise ovia.Stop("That video is not uploaded yet.")
        if not (u or f or note): raise ovia.Stop("Give a link, a video or your idea.")
        return desk.press("write", f"NEW-{int(time.time() * 1000)}", format=d["format"], url=u, file=f, note=note)
    if what == "launch" and not LAUNCH: raise ovia.Stop("Launching from here is not turned on.")
    if what in ("brief", "bonus", "launch"):
        r = next((r for r in board() if r["key"] == key), None)
        if not r: raise ovia.Stop("That batch is not on your page.")
        if what == "brief":
            if not (r["ad"] or {}).get("brief_url"): raise ovia.Stop("This batch has no brief link in Asana.")
            return desk.press("brief", key, url=r["ad"]["brief_url"])
        if what == "bonus":
            note = str(d.get("note", "")).strip()[:2000]
            if not r["folder"]: raise ovia.Stop("Start the batch first.")
            if not note: raise ovia.Stop("Write what the clip shows.")
            return desk.press("bonus", key, title=title_of(r), note=note, near=str(d.get("near", ""))[:40], images=pics(key, d))
        x = extras(key, r["ad"])
        if not r["ad"] or r["ad"].get("role", "editor") != "editor": raise ovia.Stop("Only the editor of a batch can launch it.")
        if r["ad"]["asana_status"] in ("Launched", "Ready For Launch"): raise ovia.Stop(f"Asana already says {r['ad']['asana_status']}.")
        if d.get("sure") is not True: raise ovia.Stop("Confirm it first.")
        p = desk.last().get(f"launch {key}")
        if p and p["state"] in desk.OPEN: raise ovia.Stop("This batch is already on its way.")
        frameio(key, r["ad"]); x = extras(key, r["ad"])      # the newest finished videos, named for Frame.io
        return desk.press("launch", key, folder=x["folder"], count=len(x["ready"]), asana=r["ad"]["asana_url"])
    if what in ("batch", "fix"):
        r = next((r for r in board() if r["key"] == key), None)
        if not r: raise ovia.Stop("That batch is not on your page.")
        if what == "fix":
            if not (r["view"] and r["view"].get("open")): raise ovia.Stop("There is no open revision on it.")
            return desk.press("fix", key, title=title_of(r))
        if (r["ad"] or {}).get("role") == "strategist": raise ovia.Stop(f"{r['ad']['editor'] or 'Another editor'} makes this one.")
        if d.get("format") not in ovia.FORMATS: raise ovia.Stop("Pick a format.")
        return desk.press("batch", key, title=title_of(r), format=d["format"], brief=(r["ad"] or {}).get("brief_url", ""))
    s = desk.script(int(key)) if key.isdigit() else None
    if not s: raise ovia.Stop("That script is not here.")
    if what in ("change", "approve", "aside") and s["state"] != "review": raise ovia.Stop("You already answered that one.")
    if what == "change":
        note = str(d.get("note", "")).strip()[:2000]
        if not note: raise ovia.Stop("Write what should change.")
        return desk.press("change", key, note=note)
    if what == "save":      # their own edit of a script that is still in review
        t = str(d.get("text", "")).strip()[:60000]
        if s["state"] != "review": raise ovia.Stop("It is approved, so its words do not change any more.")
        if not t: raise ovia.Stop("The script is empty.")
        desk.set_script(int(key), text=t); return 0, True
    if what == "aside": desk.set_script(int(key), state="aside"); return 0, True
    if what == "approve":
        if not same(s["person"], read("board.json", {}).get("name", "")): raise ovia.Stop(f"This script was written for {s['person']}. Change the name back first.")
        desk.set_script(int(key), state="approved"); return desk.press("upload", key)
    if what == "upload" and s["state"] in ("approved", "uploaded") and not s["asana"]: return desk.press("upload", key)
    if what == "make" and s["state"] == "uploaded": return desk.press("batch", "B" + s["batch"], title=(s["naming"] or f"BATCH#{s['batch']}-{s['title']}")[:110], format=s["format"], brief=s["brief"], script=s["id"])
    raise ovia.Stop("That button does not fit this script any more.")

def pictures(name, key):
    v, now = ovia.versions(name, key); return [{"ver": k, "url": url(f), "now": k == now} for k, f in sorted(v.items())]
def view(name, full=True):
    try: b = ovia.load(name)
    except ovia.Stop as e: return {"batch": name, "name": name, "broken": str(e)}
    c = ovia.db()
    try:
        d = ovia.folder(name); groups = {}
        for kind, items in (("cast", b["cast"]), ("take", b["takes"]), ("voice", b["narration"])):
            groups[kind] = []
            for i in items:
                last, good = ovia.latest(c, name, kind, i["key"]), ovia.newest(name, kind, i["key"])
                groups[kind].append({"key": i["key"], "seconds": i.get("seconds"), "state": last["state"] if last else "not made", "ver": last["ver"] if last else 0,
                                     "err": (last["err"] or "") if last else "", "url": url(good) if good else None,
                                     "pick": (ovia.best(c, name, kind, i["key"]) or {"ver": 0})["ver"],
                                     "vers": pictures(name, i["key"]) if full and kind == "cast" else [{"ver": r["ver"], "url": url(Path(r["out"]))} for r in c.execute("SELECT ver,out FROM jobs WHERE batch=? AND kind=? AND key=? AND state='done' ORDER BY ver", (name, kind, i["key"])) if Path(r["out"]).exists() and ovia.HOME in Path(r["out"]).parents] if full else []})
        ok = {}
        for w in ("script", "cast"):
            try: ok[w] = ovia.approved(name, w)
            except ovia.Stop: ok[w] = False
        files = [{"name": f.name, "url": url(f), "mb": round(f.stat().st_size / 1e6, 1)} for f in sorted((d / "deliver").glob("*.mp[34]"))]
        text = lambda n: (d / n).read_text(encoding="utf-8", errors="replace").strip() if (d / n).exists() else ""
        notes = [{**dict(r), "images": [up(ovia.HOME / "uploads" / name / "note" / x) for x in (r["images"] or "").split("|") if (ovia.HOME / "uploads" / name / "note" / x).is_file()]} for r in c.execute("SELECT id,key,text,at,done,images FROM notes WHERE batch=? ORDER BY id DESC", (name,))]
        used = ovia.spent(c, name); made = lambda k: sum(1 for x in groups[k] if x["url"])
        out = {"batch": name, "name": b.get("name") or name, "format": b["format"], "style": b.get("style", ""), "credits": used, "usd": round(used / DOLLAR, 2), "cap": ovia.cap_of(c, name),
               "busy": any(x["state"] in ("sending", "rendering") for g in groups.values() for x in g), "open": sum(1 for n in notes if not n["done"]), "files": len(files), "steps": [
                   ["Script", "Approved" if ok["script"] else "Waiting for your yes" if text("director_script.md") else "Being written" if text("script.txt") else "No script yet", ok["script"]],
                   ["Characters", f"{made('cast')} of {len(groups['cast'])} made" + (", approved" if ok["cast"] and groups["cast"] else ""), bool(ok["cast"] and groups["cast"])],
                   ["Videos", f"{made('take')} of {len(groups['take'])} made", bool(groups["take"]) and made("take") == len(groups["take"])],
                   ["Delivered", f"{len(files)} file" + ("" if len(files) == 1 else "s"), bool(files)]]}
        if full: out.update(groups, notes=notes, deliver=files, script=text("script.txt"), plan=text("director_script.md"))
        return out
    finally: c.close()

seen = [time.time()]

# ---------- the passcode ----------
# Chosen once, on the page, the first time. Only a salted hash is kept. A wrong one five times: wait a minute.
opened, wrong = set(), {"n": 0, "until": 0.0}
def mix(code, salt): return hashlib.pbkdf2_hmac("sha256", code.encode(), bytes.fromhex(salt), 300000).hex()
def has_pass(): return bool(read("passcode.json", {}).get("hash"))
def unlock(d):
    code = str(d.get("code", ""))
    with lock:
        if not has_pass():
            if not read("board.json", {}).get("name"): raise ovia.Stop("Choose your name first.")
            if not 4 <= len(code) <= 32: raise ovia.Stop("Use at least 4 numbers or letters.")
            if code != str(d.get("again", "")): raise ovia.Stop("The two are not the same. Try again.")
            salt = secrets.token_hex(16); write("passcode.json", {"salt": salt, "hash": mix(code, salt)})
        else:
            if time.time() < wrong["until"]: raise ovia.Stop("Too many tries. Wait a minute.")
            k = read("passcode.json", {})
            if len(code) > 32 or not hmac.compare_digest(mix(code, k["salt"]), k["hash"]):
                wrong["n"] += 1
                if wrong["n"] >= 5: wrong.update(n=0, until=time.time() + 60)
                raise ovia.Stop("That is not the passcode.")
        wrong["n"] = 0; t = secrets.token_urlsafe(32); opened.add(t); return t

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def send(self, body, kind="application/json", code=200, extra=()):
        if not isinstance(body, bytes): body = json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Content-Security-Policy", "default-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'")
        for k, v in extra: self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
    def token(self):
        try: c = SimpleCookie(self.headers.get("Cookie", ""))
        except CookieError: return ""
        return c["ovia_page"].value if "ovia_page" in c else ""
    def inside(self): return has_pass() and self.token() in opened
    def mine(self):     # other websites cannot reach it through a made-up name
        seen[0] = time.time(); port = self.server.server_port
        if self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}"): return True
        self.close_connection = True; self.send({"error": "not allowed"}, code=403); return False
    def do_GET(self):
        if not self.mine(): return
        path = urllib.parse.unquote(self.path.split("?")[0])
        try:
            if path == "/": return self.send((Path(__file__).resolve().parent / "board.html").read_bytes(), "text/html; charset=utf-8")
            if path == "/api/ping": return self.send({"ovia-board": BUILD})
            if path == "/api/home" and not self.inside(): n = read("board.json", {}).get("name", ""); return self.send({"locked": "ask" if has_pass() else "set" if n else "name", "name": n, "people": [] if has_pass() else read("people.json", [])})
            if path == "/api/home": return self.send(home())
            if path == "/api/wait": waiting[0] = time.time(); return self.send({"name": read("board.json", {}).get("name", "")})
            if not self.inside(): return self.send({"error": "Locked. Type the passcode first."}, code=401)
            if path.startswith("/api/batch/"):
                r = next((r for r in board() if r["key"] == path[11:]), None)
                return self.send({**r, "more": extras(r["key"], r["ad"]), "view": view(r["folder"]) if r["folder"] else None}) if r else self.send({"error": "That batch is not on your board."}, code=404)
            if path == "/api/phone.svg":
                u = ads.link(); b = ads.code(u) if u else b""; return self.send(b, "image/svg+xml") if b else self.send({"error": "no code"}, code=404)
            if path.startswith("/file/"): return self.file(path[6:])
            if path.startswith("/up/"): return self.file("uploads/" + path[4:])
            self.send({"error": "not found"}, code=404)
        except (BrokenPipeError, ConnectionError): self.close_connection = True
    def file(self, rel):
        root, p = ovia.HOME.resolve(), (ovia.HOME / rel).resolve()
        parts = p.relative_to(root).parts if root in p.parents else ()
        ok = len(parts) == 3 and parts[1] in ("cast", "takes", "deliver", "narration") or len(parts) == 4 and (parts[1:3] == ("cast", "old") or parts[0] == "uploads" and parts[2] in TAKES)
        if not ok or p.suffix.lower() not in KINDS or not p.is_file(): return self.send({"error": "not found"}, code=404)
        size = p.stat().st_size; a, z, code = 0, size - 1, 200
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1): a, z = int(m.group(1)), min(int(m.group(2) or size - 1), size - 1)
            else: a = max(0, size - int(m.group(2)))
            if a > z: return self.send(b"", KINDS[p.suffix.lower()], 416, [("Content-Range", f"bytes */{size}")])
            code = 206
        self.send_response(code); self.send_header("Content-Type", KINDS[p.suffix.lower()]); self.send_header("Content-Length", str(z - a + 1)); self.send_header("Accept-Ranges", "bytes"); self.send_header("X-Content-Type-Options", "nosniff")
        if code == 206: self.send_header("Content-Range", f"bytes {a}-{z}/{size}")
        if "save=1" in self.path.split("?", 1)[-1].split("&"): self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + urllib.parse.quote(p.name))
        self.end_headers(); left = z - a + 1
        with open(p, "rb") as f:
            f.seek(a)
            while left > 0:
                x = f.read(min(1 << 18, left))
                if not x: break
                self.wfile.write(x); left -= len(x)
    def take_file(self):
        """One file from the page, straight to disk. Only known kinds, plain names, inside its own folder."""
        n = int(self.headers.get("Content-Length") or 0); q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).items()}; voice = self.path == "/api/speech"
        if voice: kind, key, name, limit = "voice", "NEW", f"voice_{time.time_ns()}.webm", 30
        else:
            kind, key, name = q.get("kind", ""), q.get("key", ""), re.sub(r"[^\w .#-]+", "_", q.get("name", "")).strip(" .")[-120:]
            if kind not in TAKES or key != "NEW" and key not in [r["key"] for r in board()] or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", key): raise ovia.Stop("That batch is not on your page.")
            if Path(name).suffix.lower() not in TAKES[kind][0] or not Path(name).stem: raise ovia.Stop("Use one of these: " + ", ".join(TAKES[kind][0]))
            limit = TAKES[kind][1]
        if not 0 < n <= limit * 1_000_000: raise ovia.Stop(f"The file is empty or larger than {limit:,} MB.")
        d = ovia.HOME / "uploads" / key / kind; d.mkdir(parents=True, exist_ok=True); p = d / name; k = 1
        while p.exists() and kind != "final": k += 1; p = d / f"{Path(name).stem}-{k}{Path(name).suffix}"
        t = p.with_name(f"{p.name}.{time.time_ns()}.part")
        try:
            with open(t, "wb") as f:
                while n > 0:
                    b = self.rfile.read(min(1 << 20, n))
                    if not b: raise ovia.Stop("The upload stopped halfway. Try again.")
                    f.write(b); n -= len(b); seen[0] = time.time()
            os.replace(t, p)
            if not voice: return {"ok": 1, "name": p.name, "url": up(p)}
            try: return {"ok": 1, "text": hear(p)}
            finally: p.unlink(missing_ok=True)
        finally: t.unlink(missing_ok=True)
    def do_POST(self):
        if not self.mine(): return
        self.close_connection = True
        if self.headers.get("X-Ovia") != "1": return self.send({"error": "not allowed"}, code=403)
        if not self.inside() and self.path not in ("/api/unlock", "/api/stop") and not (self.path == "/api/name" and not has_pass()): return self.send({"error": "Locked. Type the passcode first."}, code=401)
        if self.path.startswith("/api/upload?") or self.path == "/api/speech":
            try: return self.send(self.take_file())
            except (ovia.Stop, OSError, ValueError, subprocess.TimeoutExpired) as e: return self.send({"error": str(e) if isinstance(e, ovia.Stop) else "That did not work. Try again."}, code=400)
        try: d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 400000)) or b"{}")
        except ValueError: return self.send({"error": "bad request"}, code=400)
        if self.path == "/api/stop": self.send({"ok": 1}); threading.Thread(target=self.server.shutdown).start(); return
        if self.path == "/api/unlock":
            try: return self.send({"ok": 1}, extra=[("Set-Cookie", f"ovia_page={unlock(d)}; Path=/; HttpOnly; SameSite=Strict")])
            except ovia.Stop as e: return self.send({"error": str(e)}, code=400)
        if self.path == "/api/lock": opened.discard(self.token()); return self.send({"ok": 1})
        if self.path == "/api/name":
            n = desk.good_name(d.get("name", ""))
            if not n: return self.send({"error": "Use only your name."}, code=400)
            set_me(name=n); start({"what": "pull"}); return self.send({"ok": 1})
        if self.path == "/api/start":
            try: n, new = start(d); return self.send({"ok": 1, "id": n, "new": new})
            except ovia.Stop as e: return self.send({"error": str(e)}, code=400)
        if self.path == "/api/learn":
            if d.get("drop"):
                with desk.db() as c: c.execute("DELETE FROM learnings WHERE id=?", (d["drop"],))
                return self.send({"ok": 1})
            t = str(d.get("text", "")).strip()[:1000]
            if not t: return self.send({"error": "Write the rule first."}, code=400)
            with desk.db() as c: c.execute("INSERT INTO learnings(text,batch,at) VALUES(?,?,?)", (t, str(d.get("batch", ""))[:40], ovia.now()))
            return self.send({"ok": 1})
        if self.path in ("/api/ready", "/api/folder", "/api/unfile", "/api/frameio"):
            r = next((r for r in board() if r["key"] == d.get("key")), None)
            if not r: return self.send({"error": "That batch is not on your page."}, code=404)
            try:
                if self.path == "/api/ready": return self.send({"ok": 1, "n": frameio(r["key"], r["ad"])})
                if self.path == "/api/frameio": desk.folder_link(r["key"], d.get("url", "")); return self.send({"ok": 1})
                if self.path == "/api/folder":
                    x = extras(r["key"], r["ad"])
                    if not x["ready"]: raise ovia.Stop("The folder is not made yet.")
                    show_folder(x["folder"]); return self.send({"ok": 1})
                p = next((p for k in ("final", "person") if d.get("kind") == k for p in desk.files(r["key"], k) if p.name == d.get("name")), None)
                if not p: raise ovia.Stop("That file is not here.")
                o = ovia.HOME / "uploads" / r["key"] / "removed"; o.mkdir(exist_ok=True); os.replace(p, o / f"{time.strftime('%H%M%S')}_{p.name}"); return self.send({"ok": 1})      # kept aside, never deleted
            except (ovia.Stop, OSError) as e: return self.send({"error": str(e) if isinstance(e, ovia.Stop) else "The folder could not be made. Is one of its videos open, or the disk full?"}, code=400)
        if self.path == "/api/use" and d.get("batch") in batches():
            try: ovia.use(d["batch"], str(d.get("key")), int(d.get("ver") or 0)); return self.send({"ok": 1})
            except (ovia.Stop, TypeError, ValueError) as e: return self.send({"error": str(e)}, code=400)
        if self.path == "/api/swipe":
            try: ads.halt() if d.get("on") is False else ads.start(); swiping["at"] = 0; return self.send({"ok": 1})
            except (ovia.Stop, OSError) as e: return self.send({"error": str(e)}, code=400)
        if self.path == "/api/mark":
            if d.get("mark") not in ("", "Done", "Launched") or d.get("key") not in [r["key"] for r in board()]: return self.send({"error": "no such ad"}, code=404)
            with lock:
                me = read("board.json", {}); m = me.setdefault("marks", {}); m.pop(d["key"], None)
                if d["mark"]: m[d["key"]] = {"mark": d["mark"], "at": time.strftime("%Y-%m-%d")}
                write("board.json", me)
            return self.send({"ok": 1})
        if self.path not in ("/api/note", "/api/unnote", "/api/renote") or d.get("batch") not in batches(): return self.send({"error": "no such ad"}, code=404)
        c = ovia.db()
        try:
            if self.path == "/api/unnote":      # any note can be deleted; an open one then never reaches Claude
                c.execute("DELETE FROM notes WHERE id=? AND batch=?", (d.get("id"), d["batch"])); return self.send({"ok": 1, "msg": "Comment deleted. Claude will not act on it."})
            if self.path == "/api/renote":      # change the words of an open note
                text = str(d.get("text", "")).strip()[:2000]
                if not text: return self.send({"error": "Write the comment first."}, code=400)
                n = c.execute("UPDATE notes SET text=? WHERE id=? AND batch=? AND done=0", (text, d.get("id"), d["batch"])).rowcount
                return self.send({"ok": 1, "msg": "Comment changed."} if n else {"error": "That comment is gone or already fixed."}, code=200 if n else 404)
            text, b = str(d.get("text", "")).strip()[:2000], ovia.load(d["batch"])
            if not text: return self.send({"error": "Write your note first."}, code=400)
            if d.get("key") not in ["ALL"] + [x["key"] for x in b["cast"] + b["takes"] + b["narration"]]: return self.send({"error": "no such clip"}, code=400)
            c.execute("INSERT INTO notes(batch,key,text,at,done,images) VALUES(?,?,?,?,0,?)", (d["batch"], d["key"], text, ovia.now(), "|".join(pics(d["batch"], d)))); self.send({"ok": 1})
        except ovia.Stop as e: self.send({"error": str(e)}, code=400)
        finally: c.close()

class Server(ThreadingHTTPServer):
    daemon_threads = True; allow_reuse_address = os.name != "nt"
    def handle_error(self, request, client): pass

def serve(port):
    try: s = Server(("127.0.0.1", port), H)
    except OSError: return 1
    def idle():
        while time.time() - seen[0] < IDLE: time.sleep(30)
        s.shutdown()
    threading.Thread(target=idle, daemon=True).start(); threading.Thread(target=watch, daemon=True).start(); s.serve_forever(); return 0

def running():
    """(port, build) of every page of this plugin that is up."""
    return [(p, r["ovia-board"]) for p in PORTS for r in [ask(p)] if isinstance(r, dict) and "ovia-board" in r]

def main(a):
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if a[:1] == ["--serve"]: return serve(int(a[1]))
    if a[:1] == ["name"]:
        n = desk.good_name(" ".join(a[1:]))
        if not n: print("STOP: give a name."); return 1
        set_me(name=n, asked=time.time()); print("name:", n); return 0
    if a[:1] == ["forgot"]:
        (ovia.HOME / "passcode.json").unlink(missing_ok=True); [ask(p, "/api/stop", b"{}") for p, _ in running()]; print("removed. Open the page again: it asks for a new passcode."); return 0
    if a[:1] == ["asana"]:
        try: save_asana(a[1:]); return 0
        except (ovia.Stop, OSError) as e: print("STOP:", e); return 1
    up = running()
    if a[:1] == ["wait"]:
        end = time.time() + 540
        while time.time() < end and up:
            r = ask(up[0][0], "/api/wait")
            if r is None: break
            if r.get("name"): print("name:", r["name"]); return 0
            time.sleep(1)
        print("no name yet"); return 0
    if a[:1] == ["stop"]:
        for p, _ in up: ask(p, "/api/stop", b"{}")
        print("closed" if up else "it was not open"); return 0
    port = next((p for p, b in up if b == BUILD), None)
    if port is None:
        for p, _ in up: ask(p, "/api/stop", b"{}")      # left over from an older version of the plugin
        quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(Path.home()))
        quiet.update(creationflags=0x00000008 | 0x00000200 | 0x08000000) if os.name == "nt" else quiet.update(start_new_session=True)
        for p in PORTS:
            child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--serve", str(p)], **quiet)
            for _ in range(40):
                r = ask(p)
                if isinstance(r, dict) and r.get("ovia-board") == BUILD: port = p; break
                if child.poll() is not None: break
                time.sleep(0.25)
            if port: break
            if child.poll() is None: child.terminate()
        if port is None: print("STOP: the page could not start."); return 1
    link = f"http://localhost:{port}/"; print("board:", link)
    me, got = read("board.json", {}).get("name", ""), asana()
    print("name:", me or "not set"); print("asana:", "read " + got["pulled"] if got else "not read yet")
    if "--no-open" not in a and not webbrowser.open(link): print("Open that link in your browser.")
    return 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
