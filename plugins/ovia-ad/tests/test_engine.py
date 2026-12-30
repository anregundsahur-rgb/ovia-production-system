"""Free test of the whole engine against a fake Kie. No network, no credits.  python3 tests/test_engine.py"""
import importlib.util, io, json, os, shutil, subprocess, sys, tempfile, threading, types, unittest, urllib.error
from contextlib import redirect_stdout
from pathlib import Path

try: import PIL  # noqa: F401   the join step needs Pillow; this test's fresh home has no setup venv
except ImportError:            # run again with a Python that has it, else say so plainly
    for py in [os.path.expanduser("~/OviaAds/.venv/bin/python"), "/usr/bin/python3", "/usr/local/bin/python3"]:
        if os.path.exists(py) and os.path.realpath(py) != os.path.realpath(sys.executable) and subprocess.run([py, "-c", "import PIL"], capture_output=True).returncode == 0:
            os.execv(py, [py, os.path.abspath(__file__), *sys.argv[1:]])
    sys.exit("This test needs Pillow in the Python that runs it: python3 -m pip install pillow (or run it with the setup venv's python).")

TMP =Path(tempfile.mkdtemp(prefix="ovia test ")); os.environ["OVIA_ADS_HOME"] = str(TMP); os.environ["KIE_API_KEY"] = "fake"
guard = types.ModuleType("kieguard"); guard.charge = lambda m, i: None; sys.modules["kieguard"] = guard   # never touch a real ledger
spec = importlib.util.spec_from_file_location("ovia", Path(__file__).resolve().parent.parent / "scripts" / "ovia.py")
ov = importlib.util.module_from_spec(spec); spec.loader.exec_module(ov)
ov.time = types.SimpleNamespace(sleep=lambda s: None, time=__import__("time").time, strftime=__import__("time").strftime)

plain = lambda links: [u[:9] + u[9:].split("_", 1)[1] for u in links]      # a sent file without the code in front of its name

class Kie:
    """Counts every paid job and can be told to misbehave."""
    def __init__(s): s.jobs, s.mode, s.lock, s.down = [], None, threading.Lock(), False
    def req(s, url, data=None, timeout=0):
        if "file-base64-upload" in url:
            if s.mode == "upload": raise OSError("no internet")
            return {"data": {"downloadUrl": "http://x/" + data["fileName"]}}
        if url.endswith("createTask"):
            if s.mode == "broke": return {"code": 402, "msg": "credits"}
            with s.lock: s.jobs.append(data); n = len(s.jobs)
            if s.mode == "silent": raise TimeoutError("timed out")
            return {"code": 200, "data": {"taskId": f"t{n}"}}
        if "recordInfo" in url:
            if s.mode == "fail": return {"data": {"state": "fail", "failMsg": "blocked"}}
            return {"data": {"state": "success", "resultJson": json.dumps({"resultUrls": ["http://x/" + url.split("=")[1]]})}}
        return {"data": 1234}

CLIP, PNG = TMP / "clip.mp4", TMP / "p.png"
PROMPT = 'Image1 is the kitchen. Image2 is DANA.\n(0-1s): wide. DANA (hurt): "You left."\nHARD CUT at 1s - (1-2s): close-up. DANA (voice-over, lips closed): "I quit."'
SCRIPT = "DANA: You left.\nDANA (V.O.): I quit."

class T(unittest.TestCase):
    n = 0
    @classmethod
    def setUpClass(c):
        PNG.write_bytes(b"png")
        if shutil.which("ffmpeg"):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=360x640:r=30:d=2", "-f", "lavfi", "-i", "sine=d=2", "-pix_fmt", "yuv420p", "-shortest", str(CLIP)], check=True)
    def setUp(s):
        T.n += 1; s.b = f"B{T.n}"; s.k = Kie(); ov.req = s.k.req
        def dl(url, out):
            if s.k.down: raise ov.Unsure("the download failed")
            Path(out).parent.mkdir(exist_ok=True); shutil.copy2(CLIP if str(out).endswith(("mp4", "mp3")) else PNG, out)
        ov.download = dl
        s.run_("new", s.b, "--name", "BATCH#1 Test"); s.d = TMP / s.b
        (s.d / "script.txt").write_text(SCRIPT); (s.d / "director_script.md").write_text("plan")
        for k in ("KITCHEN", "DANA_FACE", "DANA"): (s.d / "prompts" / f"{k}.txt").write_text("photo")
        for k in ("H1", "LT1"): (s.d / "prompts" / f"{k}.txt").write_text(PROMPT)
        s.cfg = {"name": "BATCH#1 Test", "cast": [{"key": "DANA", "refs": ["cast/DANA_FACE.png"]}, {"key": "KITCHEN"}, {"key": "DANA_FACE"}],
                 "takes": [{"key": k, "seconds": 2, "refs": ["cast/KITCHEN.png", "cast/DANA.png"]} for k in ("H1", "LT1")],
                 "body": ["LT1", {"card": "TWO MONTHS AGO"}, "LT1"], "hooks": {"Hook1_Altar": ["H1"]}}
        s.save()
    def save(s): (s.d / "batch.json").write_text(json.dumps(s.cfg))
    def run_(s, *a):
        f = io.StringIO()
        with redirect_stdout(f): s.code = ov.main(list(a))
        s.out = f.getvalue(); return s.code
    def ready(s):
        for a in (("approve", s.b, "script"), ("cast", s.b), ("approve", s.b, "cast")): s.assertEqual(s.run_(*a), 0, s.out)
        s.k.jobs.clear()

    def test_same_file_name_never_shares_a_link(s):
        """Kie keeps one file per name: two ads that both send a KITCHEN.png must not get each other's picture"""
        a, b, c = (TMP / x / "KITCHEN.png" for x in ("one", "two", "three"))
        for f, d in ((a, b"first"), (b, b"second"), (c, b"first")): f.parent.mkdir(exist_ok=True); f.write_bytes(d)
        s.assertNotEqual(ov.upload(a), ov.upload(b)); s.assertEqual(ov.upload(a), ov.upload(c)); s.assertTrue(ov.upload(a).endswith("_KITCHEN.png"))

    def test_full_run_once_each(s):
        s.assertEqual(s.run_("check", s.b), 0, s.out); s.ready()
        s.assertEqual(s.run_("render", s.b), 0, s.out); s.assertEqual(len(s.k.jobs), 2)
        i = s.k.jobs[0]["input"]; s.assertEqual((i["resolution"], i["aspect_ratio"], i["duration"], s.k.jobs[0]["model"]), ("720P", "9:16", 2, "happywan/video-prime"))
        s.run_("render", s.b); s.assertEqual(len(s.k.jobs), 2, "a second render must not pay again")
        s.assertEqual(s.run_("join", s.b), 0, s.out)
        names = sorted(p.name for p in (s.d / "deliver").glob("*.mp4")); s.assertEqual(names, ["BATCH#1_Test_Hook1_Altar.mp4", "BATCH#1_Test_body.mp4"])
        p = subprocess.run(["ffprobe", "-v", "0", "-show_entries", "stream=width,height:format=duration", "-of", "json", str(s.d / "deliver" / names[1])], capture_output=True, text=True)
        j = json.loads(p.stdout); s.assertAlmostEqual(float(j["format"]["duration"]), 5.5, delta=0.2); s.assertEqual([x for x in j["streams"] if "width" in x][0]["height"], 1280)
    def test_face_before_sheet(s):
        s.ready(); s.assertTrue((s.d / "cast" / "DANA.png").exists())
    def test_no_yes_no_render(s):
        s.assertEqual(s.run_("cast", s.b), 1); s.assertEqual(s.run_("render", s.b), 1); s.assertEqual(s.k.jobs, [])
    def test_changed_script_needs_new_yes(s):
        s.ready(); (s.d / "director_script.md").write_text("other plan"); s.assertEqual(s.run_("render", s.b), 1); s.assertEqual(s.k.jobs, [])
    def test_changed_face_needs_new_yes(s):
        s.ready(); (s.d / "cast" / "DANA.png").write_bytes(b"other"); s.assertEqual(s.run_("render", s.b), 1); s.assertEqual(s.k.jobs, [])
    def test_cap_holds_with_parallel_jobs(s):
        s.ready(); s.run_("credits", s.b, "--raise-to", "200")          # 60 used by the cast, each take is 94: only one fits
        s.assertEqual(s.run_("render", s.b), 1); s.assertIn("over budget", s.out); s.assertEqual(s.k.jobs, [], "a plan that does not fit renders nothing")
        ov.checks, old = (lambda b, f=ov.checks: (f(b)[0], [], [])), ov.checks      # even past that check the cap itself holds
        try: s.assertEqual(s.run_("render", s.b), 1); s.assertIn("CREDIT CAP", s.out); s.assertEqual(len(s.k.jobs), 1)
        finally: ov.checks = old
    def test_total_cap(s):
        s.ready(); old = ov.TOTAL_CAP; ov.TOTAL_CAP = 1
        try: s.assertEqual(s.run_("render", s.b), 1); s.assertIn("TOTAL", s.out); s.assertEqual(s.k.jobs, [])
        finally: ov.TOTAL_CAP = old
    def test_lost_download_is_picked_up(s):
        s.ready(); s.k.down = True; s.assertEqual(s.run_("render", s.b), 1); s.k.down = False
        s.assertEqual(s.run_("render", s.b), 0, s.out); s.assertEqual(len(s.k.jobs), 2)
    def test_silent_kie_is_never_resent(s):
        s.ready(); s.k.mode = "silent"; s.run_("render", s.b); s.k.mode = None; s.assertEqual(s.run_("render", s.b), 1); s.assertIn("unsure", s.out); s.assertEqual(len(s.k.jobs), 2)
    def test_refused_job_frees_credits(s):
        for m in ("broke", "upload"):
            s.ready() if m == "broke" else None; s.k.mode = m; s.assertEqual(s.run_("render", s.b), 1)
        c = ov.db(); s.assertEqual(ov.spent(c, s.b), 60); c.close(); s.k.mode = None; s.assertEqual(s.run_("render", s.b), 0, s.out)
    def test_failed_take_not_retried(s):
        s.ready(); s.k.mode = "fail"; s.run_("render", s.b); s.k.mode = None; s.run_("render", s.b); s.assertEqual(len(s.k.jobs), 2)
        s.assertEqual(s.run_("join", s.b), 1)
    def test_fix_one_take(s):
        s.ready(); s.run_("render", s.b); s.assertEqual(s.run_("fix", s.b, "LT1", "--note", "lips moved"), 0, s.out); s.assertEqual(len(s.k.jobs), 3)
        s.assertTrue((s.d / "takes" / "LT1_v1.mp4").exists() and (s.d / "takes" / "LT1_v2.mp4").exists())
    def test_checks(s):
        def bad(text, want, sec=2):
            (s.d / "prompts" / "LT1.txt").write_text(text); s.cfg["takes"][1]["seconds"] = sec; s.save(); s.assertEqual(s.run_("check", s.b), 1, s.out); s.assertIn(want, s.out)
        bad(PROMPT.replace("You left", "You dumped"), "not word for word"); bad(PROMPT.replace("voice-over, lips closed", "voice-over"), "lips closed")
        bad(PROMPT.replace("Image2", "Image3"), "Image3"); bad(PROMPT, "2 to 45", 46); bad(PROMPT.replace("at 1s", "at 9s"), "cut times")
    def test_workshop_soap(s):
        s.assertEqual(json.loads((TMP / s.b / "batch.json").read_text()).get("method"), None); s.run_("new", "WS" + s.b); s.assertEqual(json.loads((TMP / ("WS" + s.b) / "batch.json").read_text())["method"], "scene")
        t = (Path(ov.__file__).parent.parent / "skills/soap/references/workshop.md").read_text(encoding="utf-8").split("```")[1]
        (s.d / "script.txt").write_text("DANA: You are up early.\nRAY: When were you going to tell me?"); (s.d / "prompts" / "LT1.txt").write_text(t)
        for k in ("ROOM", "ID_DANA", "ID_RAY"): (s.d / "prompts" / f"{k}.txt").write_text('Image1. DANA (easy): "I grew up here."')
        s.cfg.update(method="workshop", hooks={}, body=["LT1"], takes=[{"key": k, "seconds": 6, "asset": True, "refs": ["cast/DANA.png"]} for k in ("ROOM", "ID_DANA", "ID_RAY")] + [{"key": "LT1", "seconds": 14, "refs": ["cast/KITCHEN.png"] * 2 + ["cast/DANA.png"] * 2, "videos": ["ID_DANA", "ID_RAY"]}]); s.save()
        s.assertEqual(s.run_("check", s.b), 0, s.out); s.assertNotIn("look", s.out); s.ready()
        s.assertEqual(s.run_("render", s.b), 0, s.out); s.assertEqual(len(s.k.jobs), 3, "first only the assets"); s.assertIn("run render again", s.out)
        s.assertEqual(s.run_("render", s.b), 0, s.out); s.assertEqual(len(s.k.jobs), 4); s.assertEqual(plain(s.k.jobs[3]["input"]["reference_video_urls"]), ["http://x/ID_DANA_v1.mp4", "http://x/ID_RAY_v1.mp4"])
        s.assertEqual(ov.price("take", ov.load(s.b)["takes"][3], "", "soap"), 14 * 47 + 12 * 17); s.assertEqual(s.run_("join", s.b), 0, s.out); s.assertEqual(len(list((s.d / "deliver").glob("*"))), 1)
        l = s.cfg["takes"][3]
        def bad(want, text=t, **more):
            keep = dict(l); l.update(more); s.save(); (s.d / "prompts" / "LT1.txt").write_text(text); s.assertEqual(s.run_("check", s.b), 1, s.out); s.assertIn(want, s.out); l.clear(); l.update(keep)
        bad("no character videos", text=t.replace("Video", "Clip"), videos=[]); bad("Video2 but only 1", videos=["ID_DANA"]); bad("not a take with", videos=["ID_DANA", "LT1"]); bad("at most 30", seconds=31)
        bad("SHOT 1 must be", text=t.replace("Nobody speaks.", 'RAY (low): "When were you going to tell me?"')); bad("no WHAT IS HAPPENING", text=t.replace("WHAT IS HAPPENING", "STORY")); bad("no gap", text=t.replace("(6-10s)", "(7-10s)"))
        s.cfg["body"] = ["LT1", "ROOM"]; bad("never in the ad")
    def test_scene_soap(s):
        t = (Path(ov.__file__).parent.parent / "skills/soap/references/scene.md").read_text(encoding="utf-8").split("```")[1]
        (s.d / "script.txt").write_text("DANA: You are up early.\nRAY: When were you going to tell me?"); (s.d / "prompts" / "LT1.txt").write_text(t); (s.d / "prompts" / "H1.txt").write_text(t)
        l = {"key": "LT1", "seconds": 14, "refs": ["cast/KITCHEN.png"] * 2 + ["cast/DANA.png"] * 2}; s.cfg.update(method="scene", hooks={"H": ["H1"]}, body=["LT1"], takes=[dict(l, key="H1"), l]); s.save()
        s.assertEqual(s.run_("check", s.b), 0, s.out); s.assertNotIn("look", s.out); s.ready()
        def bad(want, text=t, **more):
            keep = dict(l); l.update(more); s.save(); (s.d / "prompts" / "LT1.txt").write_text(text); s.assertEqual(s.run_("check", s.b), 1, s.out); s.assertIn(want, s.out); l.clear(); l.update(keep); s.save(); (s.d / "prompts" / "LT1.txt").write_text(t)
        bad("at most 35", seconds=36); bad("no TIMELINE", text=t.replace("TIMELINE", "SHOTS")); bad("no gap", text=t.replace("4.6-6.4s", "4.8-6.4s")); bad("no handheld", text=t.replace("SHOT 2. Dana", "SHOT 2. Handheld, Dana"))
        bad("no room round its line", text=t.replace("2.0-4.6s", "2.0-3.0s").replace("4.6-6.4s", "3.0-6.4s").replace("You are up early", "You are up early")); bad("voice file not found", voices=["refs/VOICE_DANA.wav"]); bad("Audio that is not listed", text=t.replace("Voices:", "Audio1 is Dana. Voices:"))
        s.assertEqual(s.run_("render", s.b, "LT1"), 0, s.out); s.assertNotIn("reference_audio_urls", s.k.jobs[0]["input"])
        s.assertEqual(s.run_("sample", s.b, "LT1", "Dana", "0", "1"), 1); s.assertIn("at least 2 seconds", s.out)
        s.assertEqual(s.run_("sample", s.b, "LT1", "Dana", "0", "2"), 0, s.out); s.assertTrue((s.d / "refs" / "VOICE_DANA.wav").stat().st_size > 1000); s.assertEqual(s.run_("sample", s.b, "LT1", "Dana", "0", "2"), 1, "one voice for the whole ad")
        s.cfg["takes"][0]["voices"] = ["refs/VOICE_DANA.wav"]; s.save(); s.assertEqual(s.run_("render", s.b, "H1"), 0, s.out); s.assertEqual(plain(s.k.jobs[1]["input"]["reference_audio_urls"]), ["http://x/VOICE_DANA.wav"])
    def test_scene_waits_for_its_character_video(s):
        s.cfg["takes"] += [{"key": "ID", "seconds": 6, "asset": True, "refs": ["cast/DANA.png"]}]; s.cfg["takes"][1]["videos"] = ["ID"]; (s.d / "prompts" / "ID.txt").write_text("Image1"); s.save(); s.ready()
        s.assertEqual(s.run_("render", s.b, "LT1"), 1); s.assertIn("needs ID first", s.out); s.assertEqual(s.k.jobs, [])
    def test_missing_line_is_flagged(s):
        (s.d / "script.txt").write_text(SCRIPT + "\nDANA: Nobody said this one."); s.assertEqual(s.run_("check", s.b), 0); s.assertIn("Nobody said this one", s.out)
    def test_locked_example_parses(s):
        t = (Path(ov.__file__).parent.parent / "skills/soap/references/example-long-take.txt").read_text(encoding="utf-8")
        l = ov.spoken(t); s.assertIn("What the hell happened to my wife?", l[-1]); s.assertGreater(len(l), 12)
    def test_files_the_skills_name_exist(s):
        import re
        root = Path(ov.__file__).parent.parent; t = "".join(f.read_text(encoding="utf-8") for f in root.rglob("*.md"))
        found = set(re.findall(r"plugin:[A-Z_]+\.png", t)); s.assertGreater(len(found), 5)
        for r in found: s.assertTrue(ov.ref_path(s.b, r).exists(), r)
        for r in set(re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^`\s\"]+)", t)): s.assertTrue((root / r).exists(), r)
    def test_no_key_in_the_repo(s):
        import re
        for f in Path(ov.__file__).resolve().parents[3].rglob("*"):
            if f.is_file() and ".git" not in f.parts and f.suffix in (".md", ".py", ".json", ".txt", ""):
                t = f.read_text(encoding="utf-8", errors="replace")
                s.assertNotRegex(t, r"(?i)(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f])", f.name); s.assertNotRegex(t, r"KIE_API_KEY=[A-Za-z0-9]{8}", f.name); s.assertNotEqual(f.name, "KIE_KEY.txt")
    def pixar(s, style, script, prompt, **more):
        s.cfg.update(format="pixar", style=style, **more); s.save(); (s.d / "script.txt").write_text(script); (s.d / "prompts" / "LT1.txt").write_text(prompt); (s.d / "prompts" / "H1.txt").write_text(prompt)
    def test_new_formats(s):
        s.assertEqual(s.run_("new", "PX", "--format", "pixar"), 0); s.assertEqual(json.loads((TMP / "PX" / "batch.json").read_text())["format"], "pixar")
        s.run_("check", "PX"); s.assertIn("acted, narrated or song", s.out)
        s.cfg["format"] = "opera"; s.save(); s.assertEqual(s.run_("check", s.b), 1); s.assertIn("must be one of", s.out)
    def test_song_is_silent_and_complete(s):
        s.pixar("song", "Verse 1:\nI hold my breath,\nto tie my shoes.\nNobody filmed this.", "Image1 is a room. SCENE: Sung: 'I hold my breath, to tie my shoes.'\n0.0s to 1.0s, SHOT 1: wide.\n1.0s: hard cut.")
        s.assertEqual(s.run_("check", s.b), 0, s.out); s.assertIn("Nobody filmed this", s.out); s.assertNotIn("hold my breath", s.out); s.assertNotIn("Verse", s.out)
        s.pixar("song", "I sing.", 'Image1. DANA (sad): "I sing."'); s.assertEqual(s.run_("check", s.b), 1); s.assertIn("song clip is silent", s.out)
    def test_narrated_run(s):
        s.pixar("narrated", "I was tired. Then I was not.", "Image1 is a room. Nobody speaks.", narration=[{"key": "VO_BODY"}, {"key": "VO_H1", "for": "Hook1_Altar", "voice": "Sarah"}])
        (s.d / "prompts" / "VO_BODY.txt").write_text("I was tired. Then I was not."); (s.d / "prompts" / "VO_H1.txt").write_text("I was tired.")
        s.assertEqual(s.run_("check", s.b), 0, s.out); s.assertEqual(s.run_("voice", s.b), 1, "no yes, no voice"); s.ready()
        s.assertEqual(s.run_("render", s.b), 1); s.assertIn("Run voice first", s.out); s.assertEqual(s.k.jobs, [])
        s.assertEqual(s.run_("voice", s.b), 0, s.out); s.assertIn("body: narration 2.0 s, clips 4 s", s.out); s.assertEqual({j["input"]["voice"] for j in s.k.jobs}, {ov.VOICES["Brian"], ov.VOICES["Sarah"]})
        s.run_("voice", s.b); s.assertEqual(len(s.k.jobs), 2, "never paid twice"); s.assertEqual(s.run_("render", s.b), 0, s.out); s.assertEqual(s.run_("join", s.b), 0, s.out)
        s.assertEqual(sorted(p.name for p in (s.d / "deliver").glob("*.mp3")), ["BATCH#1_Test_VO_BODY.mp3", "BATCH#1_Test_VO_H1.mp3"])
        s.assertEqual(s.run_("fix", s.b, "VO_H1", "--note", "warmer"), 0, s.out); s.assertEqual(s.run_("status", s.b), 0, s.out); s.assertIn("VO_H1", s.out)
    def test_narrator_not_in_the_clip(s):
        s.pixar("narrated", SCRIPT, PROMPT, narration=[{"key": "VO_BODY", "voice": "Bob"}]); (s.d / "prompts" / "VO_BODY.txt").write_text("I quit.")
        s.assertEqual(s.run_("check", s.b), 1); s.assertIn("Take the voice-over line out", s.out); s.assertIn("voice must be one of", s.out)
    def test_ugc(s):
        s.cfg["format"] = "ugc"; s.save(); (s.d / "script.txt").write_text("HOOK 1: You left.\nBody:\nI quit. Link below.")
        for k in ("H1", "LT1"): (s.d / "prompts" / f"{k}.txt").write_text('Image1 is a room. She holds her own phone.\n(0-1s): DANA (hurt): "You left."\nJUMP CUT at 1s - (1-2s): DANA (sure): "I quit."')
        s.assertEqual(s.run_("check", s.b), 0, s.out); s.assertIn("draws a phone", s.out); s.assertIn("Link below", s.out); s.assertNotIn('"You left', s.out)
        (s.d / "prompts" / "LT1.txt").write_text('Image1\nJUMP CUT at 9s - (9-10s): DANA (sure): "I quit."'); s.assertEqual(s.run_("check", s.b), 1); s.assertIn("cut times", s.out)
    def test_ugc_renders_on_muse_soap_on_happywan(s):
        s.cfg["format"] = "ugc"; s.cfg["takes"][0]["seconds"] = 6; s.save(); s.ready()
        s.assertEqual(s.run_("render", s.b), 0, s.out); m = sorted((j["model"], j["input"]["duration"]) for j in s.k.jobs)
        s.assertEqual(m, [("muse/video-2-0", 4), ("muse/video-2-0", 6)]); i = s.k.jobs[0]["input"]
        s.assertEqual((i["ratio"], i["resolution"]), ("9:16", "720p")); s.assertIn("reference_images", i); s.assertIn("@Image1", i["prompt"])
    def test_cta_in_a_soap_batch_goes_on_muse(s):
        s.cfg["takes"][1]["cta"] = True; s.save(); s.ready(); s.run_("render", s.b)
        s.assertEqual(sorted(j["model"] for j in s.k.jobs), ["happywan/video-prime", "muse/video-2-0"])
    def test_muse_failure_says_message_the_team_lead_and_never_falls_back(s):
        s.cfg["format"] = "ugc"; s.save(); s.ready(); s.k.mode = "fail"; s.run_("render", s.b)
        s.assertIn("Message the team lead", s.out); s.assertNotIn("happywan", json.dumps(s.k.jobs)); s.assertEqual(len(s.k.jobs), 2)
        s.k.mode = "broke"; s.k.jobs.clear(); s.run_("fix", s.b, "H1", "--note", "again")
        s.assertIn("Message the team lead", s.out); s.assertEqual(s.k.jobs, [])
    def test_each_ad_has_its_own_cap_in_the_guard(s):
        s.ready(); seen = []; guard.charge = lambda m, i: seen.append(guard.batch_of())
        try: s.run_("render", s.b); s.assertEqual(seen, [s.b, s.b])
        finally: guard.charge = lambda m, i: None
    def test_new_examples_parse(s):
        root = Path(ov.__file__).parent.parent / "skills"
        a = (root / "pixar/references/example-acted.txt").read_text(encoding="utf-8"); s.assertEqual(len(ov.spoken(a)), 3)
        s.assertEqual(ov.spoken((root / "pixar/references/example-silent.txt").read_text(encoding="utf-8")), [])
        u = ov.spoken((root / "ugc/references/example-long-take.txt").read_text(encoding="utf-8")); s.assertIn("Not this time.", u)
        s.cfg["format"], s.cfg["style"] = "pixar", "acted"; s.cfg["takes"] = [{"key": "LT1", "seconds": 14, "refs": ["cast/DANA.png"] * 5}]; s.cfg["body"], s.cfg["hooks"] = ["LT1"], {}; s.save()
        (s.d / "prompts" / "LT1.txt").write_text(a, encoding="utf-8"); (s.d / "script.txt").write_text("\n".join(f"X: {x}" for x in ov.spoken(a)))
        s.assertEqual(s.run_("check", s.b), 0, s.out); s.assertNotIn("look", s.out)
    def test_board(s):
        import http.client, http.server
        sys.modules["ovia"] = ov; sp = importlib.util.spec_from_file_location("board", Path(ov.__file__).parent / "board.py"); bo = importlib.util.module_from_spec(sp); sp.loader.exec_module(bo)
        s.ready(); s.run_("render", s.b); s.run_("join", s.b); (TMP / "KIE_KEY.txt").write_text("KIE_API_KEY=x"); srv = bo.Server(("127.0.0.1", 0), bo.H); port = srv.server_port
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        def go(m, path, body=None, host=None, **h):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=5); h = {k.replace("_", "-"): v for k, v in h.items()}; h["Host"] = host or f"localhost:{port}"
            c.request(m, path, json.dumps(body) if body is not None else None, h); r = c.getresponse(); t = r.read(); c.close(); return r.status, t
        try:
            fld = lambda **k: [{"gid": "9", "name": n.replace("_", " "), "display_value": x} for n, x in k.items()]
            raw = {"data": [{"gid": "1", "name": "BATCH#77 - The Cake_AI", "completed": False, "created_at": "2026-12-14T12:00:00Z", "permalink_url": "https://app.asana.com/x", "memberships": [{"section": {"name": "Ready"}}],
                             "custom_fields": fld(Status="\u26a0\ufe0f Ready To Be Edited", FORMAT="AI Song", BRIEF_LINK="javascript:alert(1)", Day_Started="2026-12-14T00:00:00.000Z") + [{"gid": "8", "name": "BATCH #", "display_value": "77"}, {"gid": "7", "name": "Priority", "display_value": None}]}]}
            f = TMP / "raw.json"; f.write_text(json.dumps([{"type": "text", "text": json.dumps(raw)}])); s.assertEqual(bo.main(["asana", str(f)]), 1)
            s.assertEqual(go("POST", "/api/name", {"name": "Leo"}, X_Ovia="1")[0], 200); s.assertIn("locked", json.loads(go("GET", "/api/home")[1])); t = bo.unlock({"code": "4821", "again": "4821"}); inside = bo.H.inside; bo.H.inside = lambda h: t in bo.opened; s.addCleanup(setattr, bo.H, "inside", inside); s.assertEqual(bo.main(["asana", str(f)]), 0); H = json.loads(go("GET", "/api/home")[1]); r = H["rows"][0]
            s.assertEqual((H["name"], r["key"], r["ad"]["title"], r["ad"]["asana_status"], r["ad"]["brief_url"], r["ad"]["day_started"], r["auto"][0]), ("Leo", "B77", "The Cake", "Ready To Be Edited", "", "2026-12-14", "Not started"))
            bad = TMP / "bad.json"; bad.write_text("Error: no access"); s.assertEqual(bo.main(["asana", str(bad)]), 1); s.assertEqual(len(bo.asana()["ads"]), 1)
            s.run_("new", "B77"); s.assertEqual(json.loads(go("GET", "/api/batch/B77")[1])["auto"][0], "Writing the script"); go("POST", "/api/mark", {"key": "B77", "mark": "Done"}, X_Ovia="1"); s.assertEqual(json.loads(go("GET", "/api/batch/B77")[1])["auto"][0], "Done")
            bo.main(["name", "Kay"]); s.assertNotIn("The Cake", go("GET", "/api/home")[1].decode()); s.assertEqual(go("GET", "/file/board.json")[0], 404)
            v = json.loads(go("GET", f"/api/batch/{s.b}")[1])["view"]
            s.assertEqual([x[2] for x in v["steps"]], [True] * 4); s.assertEqual(len(v["deliver"]), 2); f = v["take"][0]["url"]
            s.assertEqual(go("GET", f, Range="bytes=0-9")[0::1][0], 206); s.assertEqual(len(go("GET", f, Range="bytes=0-9")[1]), 10); s.assertEqual(len(go("GET", f)[1]), CLIP.stat().st_size)
            for p in ("/file/KIE_KEY.txt", f"/file/{s.b}/../KIE_KEY.txt", f"/file/{s.b}/cast/..%2f..%2fKIE_KEY.txt", "/file/ovia.db", f"/file/{s.b}/script.txt"): s.assertEqual(go("GET", p)[0], 404, p)
            s.assertEqual(go("GET", "/api/home", host="evil.com")[0], 403); n = {"batch": s.b, "key": "LT1", "text": "<b>show more belly</b>"}
            s.assertEqual(go("POST", "/api/note", n)[0], 403); s.assertEqual(go("POST", "/api/note", n, X_Ovia="1")[0], 200); s.assertEqual(go("POST", "/api/note", {**n, "key": "NOPE"}, X_Ovia="1")[0], 400)
            s.run_("notes", s.b); s.assertIn("show more belly", s.out); s.assertIn("94 Kie credits", s.out)
            s.run_("fix", s.b, "LT1", "--note", "belly"); s.run_("notes", s.b); s.assertIn("0 open notes", s.out)
        finally: srv.shutdown(); srv.server_close()
    def test_bad_names(s):
        s.assertEqual(s.run_("new", "../evil"), 1); s.assertEqual(s.run_("new", s.b), 1)

if __name__ == "__main__":
    try: unittest.main(verbosity=1)
    finally: shutil.rmtree(TMP, ignore_errors=True)
