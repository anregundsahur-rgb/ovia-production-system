#!/usr/bin/env python3
"""captionsync: do the burned captions of a FINAL edited video sit on the words that are heard? Every format.
Burned captions that drift off the spoken or sung words read as broken; this checks every block.

    python3 scripts/captionsync.py <final.mp4> [<captions.json>] [--fix] [--tol 2] [--model small.en,medium.en] [--json]

captions.json (default <final.mp4>.captions.json), times in the FINAL video's time, one entry per caption block:
    [{"start": 1.25, "end": 2.10, "text": "short answer?"}, ...]      ([start, end, text] and [start, end] work too)
    Write it from the same numbers the build burns. An ad with no captions writes [].
Word-level Whisper (faster-whisper) on the final audio, two models (small.en + medium.en): an edge is only\njudged where both agree within 3 frames, because one model's word times wander by a few frames on their own. Each block's start is checked against the onset of its
first word and its end against the end of its last word: off by more than --tol frames (default 2) is a fault.
An end may hold through a pause until the next block starts (no flicker), but never runs into the next block's words,
never hangs more than HOLD seconds into silence, and never cuts its last word off.
Blocks with text are matched word by word to what is heard (spelling never changes); blocks without text take the words
inside their time. A block whose first or last word cannot be found is listed as unsure, not as a fault.
--fix retimes the blocks from the word times, keeps every text as written, saves the old file as *.before-sync.json and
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
        if isinstance(x, dict): out.append({"start": float(x["start"]), "end": float(x["end"]), "text": str(x.get("text") or "")})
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

def check(p, caps_path=None, tol=2, models=MODELS, runs=None, fps=None):
    caps_path = caps_path or p + ".captions.json"
    if not os.path.isfile(caps_path): return None, [(0, "missing", "no captions file %s (write the blocks the build burns; [] if the ad has no captions)" % os.path.basename(caps_path))], []
    return judge(p, load_caps(caps_path), tol, models, runs, fps)

def judge(p, caps, tol=2, models=MODELS, runs=None, fps=None):
    """caps = [{start, end, text}] in the time of the media p (a video or a wav). Returns (info, faults, unsure)."""
    fps = fps or fps_of(p)
    if not caps: return {"fps": fps, "caps": [], "runs": []}, [], []
    runs = runs if runs is not None else [heard(p, m) for m in models]; edges(caps, runs, fps); faults, unsure = [], []
    for i, c in enumerate(caps):
        nxt = caps[i + 1] if i + 1 < len(caps) else None; name = c["text"][:40] or c.get("s_w") or c.get("e_w") or "block %d" % (i + 1)
        for why, key in c["why"]: unsure.append((c["start"] if key == "s_at" else c["end"], "start" if key == "s_at" else "end", "\"%s\": %s" % (name, why)))
        if c["s_at"] is not None and round(abs(c["start"] - c["s_at"]) * fps) > tol and not (c["start"] < .5 / fps and c["start"] < c["s_at"]):      # text on frame 0 is the thumbnail: it may come up before its word
            d = (c["start"] - c["s_at"]) * fps; faults.append((c["start"], "start", "\"%s\" shows %d frames %s \"%s\" is said" % (name, round(abs(d)), "after" if d > 0 else "before", c["s_w"])))
        if c["e_at"] is None: continue
        le = c["e_at"]
        if round((le - c["end"]) * fps) > tol: faults.append((c["end"], "end", "\"%s\" goes %d frames before \"%s\" ends" % (name, round((le - c["end"]) * fps), c["e_w"])))
        elif round((c["end"] - le) * fps) > tol:
            ns = nxt["s_at"] if nxt else None
            if ns is not None and round((c["end"] - ns) * fps) > tol: faults.append((c["end"], "end", "\"%s\" is still up %d frames into \"%s\"" % (name, round((c["end"] - ns) * fps), nxt["s_w"])))
            elif c["end"] - le > HOLD and not (nxt and abs(nxt["start"] - c["end"]) <= T): faults.append((c["end"], "end", "\"%s\" hangs %.2f s after \"%s\"" % (name, c["end"] - le, c["e_w"])))
    return {"fps": fps, "caps": caps, "runs": runs}, faults, unsure

def retime(info):
    """Retime from the edges both models agree on; an unsure edge moves with the other edge of its block, or stays."""
    new = []
    for c in info["caps"]:
        s, e = c["s_at"], c["e_at"]
        if s is None and e is not None: s = c["start"] + (e - c["end"])
        if e is None and s is not None: e = c["end"] + (s - c["start"])
        new.append({"start": s if s is not None else c["start"], "end": e if e is not None else c["end"], "text": c["text"]})
    for a, b in zip(new, new[1:]):      # hold through short pauses up to the next block, never overlap it
        if b["start"] - a["end"] <= HOLD: a["end"] = b["start"]
        a["end"] = min(a["end"], b["start"])
    for x in new: x["start"], x["end"] = round(max(0, x["start"]), 3), round(max(x["start"] + 0.04, x["end"]), 3)
    return new

def fix(p, caps_path, info):
    new = retime(info)
    shutil.copy(caps_path, os.path.splitext(caps_path)[0] + ".before-sync.json")
    json.dump(new, open(caps_path, "w"), indent=1)
    return new

def presync(media, blocks, fps=24, out=None, offset=0.0, tol=2, log=print):
    """For builders, BEFORE the burn: blocks = [[start, end, text], ...] in the time of media (the mixed audio or the
    uncaptioned video of exactly what gets captioned). Retimes the blocks onto the heard words (both models agree),
    keeps their order, count and text, and returns [[start, end, text], ...]. out = the final video's path: writes
    out + ".captions.json" with the returned times + offset (offset = where media starts in that video)."""
    caps = [{"start": float(b[0]), "end": float(b[1]), "text": str(b[2]) if len(b) > 2 else ""} for b in blocks]
    info, faults, unsure = judge(media, [dict(c) for c in caps], tol, fps=fps)
    new = retime(info) if faults else [dict(c) for c in caps]
    if faults:
        _, left, _ = judge(media, [dict(c) for c in new], tol, runs=info["runs"], fps=fps)
        log("captionsync: %d caption edges were off and moved onto their words (%d blocks), %d unsure, %d still off" % (len(faults), len(caps), len(unsure), len(left)))
        for t, k, w in left[:8]: log("captionsync still off:", tc(t, fps), k, w)
    else: log("captionsync: %d captions already on their words, %d unsure" % (len(caps), len(unsure)))
    res = [[c["start"], c["end"], c["text"]] for c in new]
    if out: json.dump([{"start": round(a + offset, 3), "end": round(b + offset, 3), "text": t} for a, b, t in res], open(out + ".captions.json", "w"), indent=1)
    return res

def clean(final, tol=2):
    """Gate for review.py add --final: (True, "") or (False, why)."""
    info, faults, unsure = check(final, tol=tol)
    if faults: return False, "captions out of sync: " + "; ".join("%s %s %s" % (tc(t, info["fps"] if info else 24), k, w) for t, k, w in faults[:6]) + (" (+%d more)" % (len(faults) - 6) if len(faults) > 6 else "") + ". Run python3 scripts/captionsync.py %s --fix, rebuild with the fixed times, run it again." % final
    return True, ""

def main(a):
    if not a or a[0] in ("-h", "--help"): print(__doc__); return 2
    arg = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--tol", "--model"))]
    p = os.path.abspath(pos[0]); cp = os.path.abspath(pos[1]) if len(pos) > 1 else p + ".captions.json"; tol = int(arg("--tol", 2)); model = arg("--model")
    info, faults, unsure = check(p, cp, tol, tuple(model.split(",")) if model else MODELS)
    if info and faults and "--fix" in a:
        fix(p, cp, info); print("Fixed %d blocks in %s (old file: *.before-sync.json). Rebuild the video with these times, then run this again." % (len(info["caps"]), cp))
        info, faults, unsure = check(p, cp, tol, runs=info["runs"], fps=info["fps"])
        print("Against the same audio the fixed times now give %d faults." % len(faults))
    fps = info["fps"] if info else 24
    if "--json" in a: print(json.dumps({"faults": [[tc(t, fps), k, w] for t, k, w in faults], "unsure": [[tc(t, fps), k, w] for t, k, w in unsure], "blocks": len(info["caps"]) if info else 0}))
    else:
        for t, k, w in faults: print("FAULT", tc(t, fps), k, w)
        for t, k, w in unsure[:20]: print("unsure", tc(t, fps), k, w)
        print("%s: %d blocks, %d faults, %d unsure (tolerance %d frames)" % (os.path.basename(p), len(info["caps"]) if info else 0, len(faults), len(unsure), tol))
    return 1 if faults else 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
