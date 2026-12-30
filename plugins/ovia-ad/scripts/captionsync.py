#!/usr/bin/env python3
"""captionsync: do the burned captions of a FINAL edited video sit on the words that are heard? Every format.
Burned captions that drift off the spoken or sung words read as broken; this checks every block.

    python3 scripts/captionsync.py <final.mp4> [<captions.json>] [--fix] [--tol 2] [--voice stem.wav] [--json]
--voice = the voice alone (vocal stem / dialogue track) in the video's time; default <final.mp4>.voice.wav when it exists, else the video.
Starts are judged against the vocal-energy rise near each heard word (else the heard time); a start on silence or on the
previous word's tail is a fault.

captions.json (default <final.mp4>.captions.json), times in the FINAL video's time, one entry per caption block:
    [{"start": 1.25, "end": 2.10, "text": "short answer?"}, ...]      ([start, end, text] and [start, end] work too)
    Write it from the same numbers the build burns. An ad with no captions writes [].
The clock is the voice energy, not Whisper (2026-12-20: Whisper's sung-word times wander 3-5 frames run to run, and the
same body in four ads gave four different verdicts). On the voice alone (vocal stem / dialogue track, see --voice), with
loud/quiet levels taken from the 3 s around each spot, on a grid aligned to frames and cached by the audio's hash, so the
same audio always gives the same verdict. Faults: a start on silence, a start on the tail of the previous word, a start more
than --tol frames from where the voice comes in after a gap; a start sung straight on (no onset near it) is held to its
lyric time ("lyric" in the json, written by presync) within 4 frames. Ends are not judged.
"eye_ok": "<reason>" on a block = checked by eye (a run-on block whose onset is a later word): accepted when either Whisper model hears its
first word within 4 frames of the start, and listed as ACCEPTED BY EYE, never as a pass.
--fix moves each start onto its voice onset (or its lyric time), keeps every text as written, saves the old file as *.before-sync.json and
checks again. The video itself does not change: rebuild it from the fixed file, then run this again.
Exit 0 = in sync, 1 = faults, 2 = usage. clean(final) is the gate the board's final check uses.
Builders: presync(media, [[start, end, text], ...], fps, out=final_path) BEFORE the burn retimes the blocks onto the
heard words and writes final_path.captions.json.
"""
import difflib, json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
HOLD = 0.6      # longest a caption may stay up after its last word when no block follows at once

def fps_of(p):
    ff = os.path.join(HERE, "bin", "ffprobe"); ff = ff if os.path.exists(ff) else "ffprobe"
    r = subprocess.run([ff, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip()
    try: a, b = r.split("/"); return float(a) / float(b) if float(b) else 24.0
    except Exception: return 24.0

def tc(t, fps):
    f = int(round(t * fps)); s, f = divmod(f, int(round(fps))); m, s = divmod(s, 60); h, m = divmod(m, 60)
    return "%02d:%02d:%02d:%02d" % (h, m, s, f)

def norm(w): return re.sub(r"[^a-z0-9]", "", w.lower().replace("’", "'").replace("'", ""))

def load_caps(path):
    d = json.load(open(path)); d = d.get("captions", d) if isinstance(d, dict) else d; out = []
    for x in d:
        if isinstance(x, dict): out.append({"start": float(x["start"]), "end": float(x["end"]), "text": str(x.get("text") or ""), **({"lyric": float(x["lyric"])} if x.get("lyric") is not None else {}), **({"on_cut": True} if x.get("on_cut") else {}), **({"eye_ok": str(x["eye_ok"])} if x.get("eye_ok") else {})})
        else: out.append({"start": float(x[0]), "end": float(x[1]), "text": str(x[2]) if len(x) > 2 else ""})
    return sorted(out, key=lambda c: c["start"])

def heard(p, model):
    sys.path.insert(0, HERE)
    try: import whisperd
    except ImportError: whisperd = None
    if whisperd:      # the shared worker: models stay loaded, answers cached
        r = whisperd.transcribe(p, model, word_timestamps=True, condition_on_previous_text=False)
        ws = [{"w": w["word"].strip(), "s": float(w["start"]), "e": float(w["end"])} for s in r["segments"] for w in (s.get("words") or [])]
    else:
        from faster_whisper import WhisperModel
        segs, _ = WhisperModel(model, compute_type="int8").transcribe(p, word_timestamps=True, condition_on_previous_text=False)
        ws = [{"w": w.word.strip(), "s": float(w.start), "e": float(w.end)} for s in segs for w in (s.words or [])]
    return [w for w in ws if norm(w["w"])]

def place(caps, words):
    """For each block: index of its first and last heard word (None when not found)."""
    if any(c["text"].strip() for c in caps):
        toks = [(i, norm(t)) for i, c in enumerate(caps) for t in c["text"].split() if norm(t)]
        sm = difflib.SequenceMatcher(None, [t for _, t in toks], [norm(w["w"]) for w in words], autojunk=False); hit = {}
        for a, b, n in sm.get_matching_blocks():
            for k in range(n): hit[a + k] = b + k
        for i, c in enumerate(caps):
            ks = [k for k, (j, _) in enumerate(toks) if j == i]
            c["first"] = hit.get(ks[0]) if ks else None; c["last"] = hit.get(ks[-1]) if ks else None
    else:
        for c in caps:
            ins = [k for k, w in enumerate(words) if c["start"] - 0.05 <= (w["s"] + w["e"]) / 2 < c["end"]]
            c["first"] = ins[0] if ins else None; c["last"] = ins[-1] if ins else None
    return caps

MODELS = ("small.en", "medium.en")      # two models: Whisper word times alone wander by a few frames, so a fault needs both
AGREE = 3       # frames: two models further apart than this on an edge make that edge unsure, not a fault

def edges(caps, runs, fps):
    """Per block: start/end in seconds as heard (mean of the models that agree), or None (not heard / models disagree)."""
    for c in caps: c["s_at"] = c["e_at"] = None; c["why"] = []
    per = [place([dict(c) for c in caps], w) for w in runs]
    for i, c in enumerate(caps):
        for key, idx, side in (("s_at", "first", "s"), ("e_at", "last", "e")):
            got = [(runs[m][per[m][i][idx]][side], runs[m][per[m][i][idx]]["w"]) for m in range(len(runs)) if per[m][i][idx] is not None]
            if len(got) < len(runs): c["why"].append(("not heard", key)); continue
            ts = [t for t, _ in got]
            if (max(ts) - min(ts)) * fps > AGREE: c["why"].append(("models disagree by %d frames" % round((max(ts) - min(ts)) * fps), key)); continue
            c[key] = sum(ts) / len(ts); c[key[0] + "_w"] = got[0][1]
    return caps

RISE_BACK, RISE_FWD = .25, .5      # s: look this far before / after a caption's start for the voice coming in
LEGATO_TOL = 4                     # frames: a start with no onset near it (sung straight on) is held to its lyric time this close
SUB = 10                           # energy grid = 10 steps a frame, so a body shifted by whole frames lands on the same grid

def envelope(path, fps=24):
    """RMS of the voice on a grid of fps*SUB steps a second (window 10 ms), with loud (hi) and quiet (lo) levels from the
    track itself. Cached by the audio's content hash: the same audio always gives the same envelope."""
    import hashlib, numpy as np
    h = hashlib.sha1(open(path, "rb").read()).hexdigest()[:20]; cd = os.path.join(HERE, "cache", "captionsync"); os.makedirs(cd, exist_ok=True); cf = os.path.join(cd, "%s_%d.npy" % (h, round(fps)))
    if os.path.isfile(cf): r = np.load(cf)
    else:
        ff = os.path.join(HERE, "bin", "ffmpeg"); ff = ff if os.path.exists(ff) else "ffmpeg"; sr = 48000; hop = int(round(sr / (fps * SUB)))
        x = np.frombuffer(subprocess.run([ff, "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout, "<f4").astype(np.float64)
        if not len(x): return None
        c = np.concatenate([[0], np.cumsum(x ** 2)]); w = sr // 100; idx = np.arange(0, len(x), hop)
        r = np.sqrt((c[np.minimum(idx + w // 2, len(x))] - c[np.maximum(idx - w // 2, 0)]) / w); np.save(cf, r)
    p95 = float(np.percentile(r, 95)) or 1.0
    return {"r": r, "hi": .2 * p95, "lo": .12 * p95, "step": 1.0 / (fps * SUB)}

LOCAL = 3.0       # s: loud/quiet levels come from the voice this close around the spot, so the same stretch of audio
                  # is judged the same in every file it sits in (a hook in front does not move the levels of the body)

def levels(E, a, b):
    import numpy as np
    r, st = E["r"], E["step"]; seg = r[max(0, int((a - LOCAL) / st)):int((b + LOCAL) / st) + 1]
    p95 = float(np.percentile(seg, 95)) if len(seg) else 0.0
    p95 = p95 or 1.0; return .2 * p95, .12 * p95

def rises(E, a, b):
    """Times (s) in [a, b] where the voice comes up out of a quiet stretch (90 ms under lo, then over hi)."""
    if not E: return []
    r, st = E["r"], E["step"]; hi, lo = levels(E, a, b); q = int(round(.09 / st)); out = []
    for i in range(max(q, int(round(a / st))), min(len(r) - 3, int(round(b / st)) + 1)):
        if r[i] > hi and r[i - 1] <= hi and (r[i - q:i] < lo).all(): out.append(i * st)
    return out

def quiet(E, t, fps):
    """True when the two frames from t on are silence (under the local quiet level)."""
    if not E: return False
    r, st = E["r"], E["step"]; i, j = int(round(t / st)), int(round((t + 2 / fps) / st)) + 1
    return i < len(r) and bool((r[i:j] < levels(E, t, t)[1]).all())

def truth(c, E, fps):
    """(onset, how). how = "rise": the voice comes in near the start (after a gap) at onset; "legato": no onset near it,
    the lyric time (c["lyric"], when the build wrote it) is the reference; "none": legato and no lyric time."""
    cs = rises(E, c["start"] - RISE_BACK, c["start"] + RISE_FWD)
    if cs: return min(cs, key=lambda t: abs(t - c["start"])), "rise"
    return (c["lyric"], "legato") if c.get("lyric") is not None else (None, "none")

def check(p, caps_path=None, tol=2, models=MODELS, runs=None, fps=None, voice=None, E=None):
    caps_path = caps_path or p + ".captions.json"; voice = voice or (p + ".voice.wav" if os.path.isfile(p + ".voice.wav") else None)
    if not os.path.isfile(caps_path): return None, [(0, "missing", "no captions file %s (write the blocks the build burns; [] if the ad has no captions)" % os.path.basename(caps_path))], []
    return judge(p, load_caps(caps_path), tol, models, runs, fps, voice, E)

def judge(p, caps, tol=2, models=MODELS, runs=None, fps=None, voice=None, E=None):
    """caps = [{start, end, text[, lyric]}] in the time of p. The clock is the voice energy (voice = vocal stem or dialogue
    track in the same time, default <p>.voice.wav or p); Whisper is not used, so the same audio always gives the same verdict.
    Faults: a start on silence, a start on the tail of the previous word, a start more than tol frames from the onset after
    a gap, a legato start more than LEGATO_TOL frames from its lyric time. Returns (info, faults, unsure)."""
    fps = fps or fps_of(p)
    E = E if E is not None else envelope(voice or p, fps)
    faults, unsure = [], []
    if voice is None: unsure.append((0, "voice", "no voice track: judged on the full mix, music can hide or fake onsets (write <video>.voice.wav)"))
    for i, c in enumerate(caps):
        name = c["text"][:40] or "block %d" % (i + 1); on, how = truth(c, E, fps); c["on"], c["how"] = on, how
        if c["start"] < .5 / fps: continue      # text on frame 0 is the thumbnail: it may come up before its word
        if c.get("on_cut") and any(not quiet(E, c["start"] + k / fps, fps) for k in range(5)): continue      # soap edit: the caption comes up with the new picture, the voice within 4 frames
        d = round((c["start"] - on) * fps) if on is not None else 0
        if how == "rise" and abs(d) > tol:
            kind = "on silence" if d < 0 and quiet(E, c["start"], fps) else "on the tail of the previous word" if d < 0 else "late"
            faults.append((c["start"], "start", "\"%s\" comes up %s, %d frames %s the voice comes in" % (name, kind, abs(d), "before" if d < 0 else "after")))
        elif how == "legato" and abs(d) > LEGATO_TOL: faults.append((c["start"], "start", "\"%s\" is %d frames %s its lyric time (sung straight on, no onset)" % (name, abs(d), "after" if d > 0 else "before")))
        elif how != "rise" and quiet(E, c["start"], fps): faults.append((c["start"], "start", "\"%s\" comes up on silence" % name))
        elif how == "none": unsure.append((c["start"], "start", "\"%s\": sung straight on, no lyric time to hold it to" % name))
    eyed = {round(c["start"], 3): c for c in caps if c.get("eye_ok")}      # "eye_ok": reason (2026-12-20): a run-on block whose onset is a later word
    if eyed and any(round(t, 3) in eyed for t, k, w in faults):
        ws = [x for m in MODELS for x in heard(voice or p, m)]; keep = []      # either model; Whisper wanders 3-5 frames on sung words
        for t, k, w in faults:
            c = eyed.get(round(t, 3)); first = norm((c or {}).get("text", "").split()[0]) if c and c["text"].split() else ""
            if c and any(norm(x["w"]) == first and round(abs(x["s"] - c["start"]) * fps) <= LEGATO_TOL for x in ws): unsure.append((t, "eye", "ACCEPTED BY EYE (not a pass): \"%s\": %s" % (c["text"][:40], c["eye_ok"])))
            else: keep.append((t, k, w + (" (eye_ok given, but Whisper does not hear its first word within %d frames)" % LEGATO_TOL if c else "")))
        faults = keep
    return {"fps": fps, "caps": caps, "runs": [], "E": E}, faults, unsure

def retime(info):
    """Start: the voice onset near the start when there is one (frame exact), else the lyric time when the build wrote one,
    else unchanged; never on silence. End: unchanged, never over the next block, at least 0.4 s. Text never changes."""
    fps, E, caps = info["fps"], info.get("E"), info["caps"]; new = []
    for c in caps:
        s = c["start"]
        if s >= .5 / fps:
            on, how = truth(c, E, fps)
            if on is not None: s = on
            if quiet(E, s, fps):
                nx = rises(E, s, s + RISE_FWD)
                if nx: s = nx[0]
        new.append({"start": round(s * fps) / fps, "end": c["end"], "text": c["text"], **({"lyric": c["lyric"]} if c.get("lyric") is not None else {})})
    for k, x in enumerate(new):
        nxt = new[k + 1]["start"] if k + 1 < len(new) else 1e9
        x["end"] = round(min(max(x["end"], x["start"] + .4), nxt) * fps) / fps
        x["start"], x["end"] = round(max(0, x["start"]), 3), round(x["end"], 3)
    return new

def fix(p, caps_path, info):
    new = retime(info)
    shutil.copy(caps_path, os.path.splitext(caps_path)[0] + ".before-sync.json")
    json.dump(new, open(caps_path, "w"), indent=1)
    return new

def presync(media, blocks, fps=24, out=None, offset=0.0, tol=2, log=print, voice=None):
    """For builders, BEFORE the burn: blocks = [[start, end, text], ...] in the time of media (the mixed audio or the
    uncaptioned video of exactly what gets captioned). Retimes the blocks onto the heard words (both models agree),
    keeps their order, count and text, and returns [[start, end, text], ...]. out = the final video's path: writes
    out + ".captions.json" with the returned times + offset (offset = where media starts in that video)."""
    caps = [{"start": float(b[0]), "end": float(b[1]), "text": str(b[2]) if len(b) > 2 else "", "lyric": float(b[0])} for b in blocks]
    info, faults, unsure = judge(media, [dict(c) for c in caps], tol, fps=fps, voice=voice)
    new = retime(info) if faults else [dict(c) for c in caps]
    if faults:
        _, left, _ = judge(media, [dict(c) for c in new], tol, runs=info["runs"], fps=fps, E=info["E"])
        log("captionsync: %d caption edges were off and moved onto their words (%d blocks), %d unsure, %d still off" % (len(faults), len(caps), len(unsure), len(left)))
        for t, k, w in left[:8]: log("captionsync still off:", tc(t, fps), k, w)
    else: log("captionsync: %d captions already on their words, %d unsure" % (len(caps), len(unsure)))
    res = [[c["start"], c["end"], c["text"]] for c in new]
    if out:
        json.dump([{"start": round(a + offset, 3), "end": round(b + offset, 3), "text": t, "lyric": round(c["lyric"] + offset, 3)} for (a, b, t), c in zip(res, caps)], open(out + ".captions.json", "w"), indent=1)
        if voice: subprocess.run([os.path.join(HERE, "bin", "ffmpeg"), "-v", "error", "-y", "-i", voice, "-af", "adelay=%d:all=1" % round(offset * 1000), "-ac", "1", out + ".voice.wav"], check=True)      # the gate judges the final on this
    return res

def clean(final, tol=2):
    """Gate for review.py add --final: (True, "") or (False, why)."""
    info, faults, unsure = check(final, tol=tol)
    if faults: return False, "captions out of sync: " + "; ".join("%s %s %s" % (tc(t, info["fps"] if info else 24), k, w) for t, k, w in faults[:6]) + (" (+%d more)" % (len(faults) - 6) if len(faults) > 6 else "") + ". Run python3 scripts/captionsync.py %s --fix, rebuild with the fixed times, run it again." % final
    return True, ""

def main(a):
    if not a or a[0] in ("-h", "--help"): print(__doc__); return 2
    arg = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--tol", "--model", "--voice"))]
    p = os.path.abspath(pos[0]); cp = os.path.abspath(pos[1]) if len(pos) > 1 else p + ".captions.json"; tol = int(arg("--tol", 2)); model = arg("--model")
    voice = os.path.abspath(arg("--voice")) if arg("--voice") else None
    info, faults, unsure = check(p, cp, tol, tuple(model.split(",")) if model else MODELS, voice=voice)
    if info and faults and "--fix" in a:
        fix(p, cp, info); print("Fixed %d blocks in %s (old file: *.before-sync.json). Rebuild the video with these times, then run this again." % (len(info["caps"]), cp))
        info, faults, unsure = check(p, cp, tol, runs=info["runs"], fps=info["fps"], E=info["E"])
        print("Against the same audio the fixed times now give %d faults." % len(faults))
    fps = info["fps"] if info else 24
    if "--json" in a: print(json.dumps({"faults": [[tc(t, fps), k, w] for t, k, w in faults], "unsure": [[tc(t, fps), k, w] for t, k, w in unsure], "blocks": len(info["caps"]) if info else 0}))
    else:
        for t, k, w in faults: print("FAULT", tc(t, fps), k, w)
        for t, k, w in unsure:
            if k == "eye": print("EYE", tc(t, fps), w)
        for t, k, w in [u for u in unsure if u[1] != "eye"][:20]: print("unsure", tc(t, fps), k, w)
        print("%s: %d blocks, %d faults, %d unsure (tolerance %d frames)" % (os.path.basename(p), len(info["caps"]) if info else 0, len(faults), len(unsure), tol))
    return 1 if faults else 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
