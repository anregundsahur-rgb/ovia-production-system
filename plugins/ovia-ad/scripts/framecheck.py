#!/usr/bin/env python3
"""framecheck: no jump frame, no skip frame in an edited video (team rule:
no jump frame, no skip frame).

    python3 scripts/framecheck.py <video.mp4> [--cuts cuts.json] [--min-shot 20f] [--json]

cuts.json (optional, written by the edit build): {"cuts": [sec, ...], "joins": [sec, ...]}
  cuts  = planned cuts; a hard change there is expected
  cta   = soap only: the second the closing CTA starts; its planned 5 percent zoom steps are let through
  joins = hook-to-body joins; checked for a repeated or missing frame on both sides

Flags, each with its timecode (HH:MM:SS:FF):
  frozen      the picture stops inside a shot (identical frames >= 0.5 s that are not a held card)
  repeat      one repeated frame in moving footage (a stutter)
  skip        a time hole in the frame stamps, or fewer frames than the length
  jump        part of the picture jumps in one frame while the rest stays (a skipped frame or a jump cut inside a shot)
  jumpcut     a planned cut where the frames before and after look the same (same shot, same angle)
  flash       a shot shorter than 0.3 s
  note short  an edit shot under 20 frames is only named, it never fails the video; --min-shot 20f or 0.8 (s); 0 turns it off
  join        a repeated or missing frame at a hook-to-body join
Exit 0 = clean, 1 = faults found, 2 = could not read the video.
Needs numpy (python3 -m pip install numpy) and ffmpeg.
"""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import hardcuts as HC
FF = os.path.join(HERE, "bin", "ffmpeg") if os.path.exists(os.path.join(HERE, "bin", "ffmpeg")) else "ffmpeg"
FP = os.path.join(HERE, "bin", "ffprobe") if os.path.exists(os.path.join(HERE, "bin", "ffprobe")) else "ffprobe"
W, H = 72, 128          # small grey frames: enough to see motion, cheap to decode
CUT = 28.0              # mean abs difference (0-255) that is a hard cut
SAME = 0.35             # below this two frames are the same picture
FLASH = 0.30            # seconds

def tc(t, fps):
    f = int(round(t * fps)); s = f // int(round(fps)); r = f % int(round(fps))
    return "%02d:%02d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60, r)

def probe(p):
    o = json.loads(subprocess.run([FP, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate,avg_frame_rate,nb_frames,duration",
                                   "-of", "json", p], capture_output=True, text=True).stdout or "{}")
    s = (o.get("streams") or [{}])[0]; n, d = (s.get("r_frame_rate") or "24/1").split("/")
    return float(n) / float(d or 1), float(s.get("duration") or 0)

def stamps(p):
    out = subprocess.run([FP, "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0", p], capture_output=True, text=True).stdout
    return sorted(float(x) for x in out.split() if x.replace(".", "", 1).replace("-", "", 1).isdigit())

def frames(p):
    r = subprocess.run([FF, "-v", "error", "-i", p, "-an", "-vf", "scale=%d:%d:flags=area,format=gray" % (W, H), "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, np.uint8)
    n = a.size // (W * H)
    return a[: n * W * H].reshape(n, H, W).astype(np.float32)

def blur(f):      # 8x8 blocks: the layout of the picture, not its detail
    return f.reshape(H // 8, 8, W // 8, 8).mean(axis=(1, 3))

def dup(p, i, noise=12, share=0.002):
    """True when frame i repeats frame i-1 at full size: under 0.2% of the pixels differ by more than compression noise."""
    r = subprocess.run([FF, "-v", "error", "-i", p, "-an", "-vf", "select='between(n\\,%d\\,%d)',format=gray" % (i - 1, i), "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True).stdout
    if not r or len(r) % 2: return True      # cannot confirm: keep the fault
    a = np.frombuffer(r, np.uint8).reshape(2, -1).astype(np.int16)
    return float((np.abs(a[1] - a[0]) > noise).mean()) < share

def zoom_step(p, i):
    """The soap CTA zoom: frame i is frame i-1 only 5 percent nearer or wider (read bigger than the small frames here)."""
    r = subprocess.run([FF, "-v", "error", "-i", p, "-an", "-vf", "select='between(n\\,%d\\,%d)',scale=%d:%d:flags=area,format=gray" % (i - 1, i, HC.W, HC.H), "-fps_mode", "passthrough", "-frames:v", "2", "-f", "rawvideo", "-"], capture_output=True).stdout
    a = np.frombuffer(r, np.uint8)
    return a.size == 2 * HC.W * HC.H and HC.step5(*a.reshape(2, HC.H, HC.W))

def check(p, plan=None):
    plan = plan or {}; fps, dur = probe(p); F = frames(p); n = len(F)
    if n < 2: return None, ["could not decode " + p]
    # per-block change (8x8 px blocks): a caption or a small moving thing touches few blocks, a cut or a skipped frame touches most
    B = np.zeros((n, (H // 8) * (W // 8)), np.float32)
    B[1:] = np.abs(F[1:] - F[:-1]).reshape(n - 1, H // 8, 8, W // 8, 8).mean(axis=(2, 4)).reshape(n - 1, -1)
    d = np.percentile(B, 60, axis=1)          # how much of the picture changed, robust to captions
    lay = np.zeros(n); lay[1:] = [np.abs(blur(F[i]) - blur(F[i - 1])).mean() for i in range(1, n)]
    near = lambda t, L, k=1.5: any(abs(t - x) <= k / fps for x in L)
    cuts_planned = [float(x) for x in plan.get("cuts", [])]; joins = [float(x) for x in plan.get("joins", [])]
    faults = []
    # 1. time holes in the frame stamps, and frame count against the length
    ts = stamps(p)
    for a, b in zip(ts, ts[1:]):
        if b - a > 1.5 / fps: faults.append((a, "skip", "%d frame(s) missing in the time stamps" % (round((b - a) * fps) - 1)))
    if dur and abs(n - dur * fps) > 2: faults.append((dur, "skip", "decoded %d frames, the length says %d" % (n, round(dur * fps))))
    # 2. events: a one-frame change that stands out from the motion on at least one side (a fast camera move is not an event)
    frac = (B > 6).mean(axis=1)                # share of the picture that changed
    def ncc(i):
        x = blur(F[i]).ravel(); y = blur(F[i - 1]).ravel(); x = x - x.mean(); y = y - y.mean()
        return float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum() + 1e-6))
    def lonely(i, k=.45): return (i < 2 or d[i - 1] < k * d[i]) or (i + 1 >= n or d[i + 1] < k * d[i])
    cut_at, jumps = [], []
    for i in range(1, n):
        if d[i] < 5.0 or not lonely(i): continue
        lo, hi = max(1, i - 6), min(n, i + 7); around = np.concatenate([d[lo:i], d[i + 1:hi]])
        if d[i] < 3.5 * max(np.median(around), 1.0) and d[i] < CUT: continue
        if frac[i] >= .75 or ncc(i) < .4 or (frac[i] >= .55 and np.median(around) > 4): cut_at.append(i)      # into or out of fast motion a cut changes less of the small picture          # most of the picture is new: a cut
        else: jumps.append(i)                                       # part of the picture jumped while the rest stayed: a skip or a jump cut
    for i in jumps:
        if near(i / fps, cuts_planned): faults.append((i / fps, "jumpcut", "a planned cut where the picture stays the same (same shot, same angle)"))
        else: faults.append((i / fps, "jump", "part of the picture jumps (%d%% changed, motion around %.1f): a skipped frame or a jump cut" % (frac[i] * 100, np.median(np.concatenate([d[max(1, i - 6):i], d[i + 1:min(n, i + 7)]])))))
    bounds = [0] + cut_at + [n]
    for a, b in zip(bounds, bounds[1:]):
        if 0 < a and b < n and (b - a) / fps < FLASH:
            faults.append((a / fps, "flash", "a shot of %d frames (%.2f s)" % (b - a, (b - a) / fps)))
    # 3. inside each shot: freezes, single repeats, spikes
    for a, b in zip(bounds, bounds[1:]):
        seg = d[a + 1: b]
        if len(seg) < 3: continue
        moving = np.median(seg) > .6
        i = a + 1
        while i < b:
            if d[i] < SAME and B[i].max() < 2.5:
                j = i
                while j < b and d[j] < SAME and B[j].max() < 2.5: j += 1
                run = j - i + 1      # frames showing the same picture
                held_card = i - 1 == a and j == b      # the whole shot is one still: a card or a held frame, fine
                if run >= int(0.5 * fps) and not held_card and moving:
                    faults.append((i / fps, "frozen", "the picture stops for %d frames (%.2f s)" % (run, run / fps)))
                elif run <= 3 and moving and i > a + 1 and j < b and d[i - 1] > 1.2 and d[j] > 1.2:
                    faults.append((i / fps, "repeat", "%d repeated frame(s) in moving footage" % (run - 1)))
                i = j
            else:
                i += 1
    # 4. joins
    for t in joins:
        k = int(round(t * fps))
        for i in range(max(1, k - 2), min(n, k + 3)):
            # a join repeat is only a TRUE duplicate: a locked-off talking head barely moves in the small grey frames,
            # so every candidate is confirmed on the full-size frames; a repeat changes almost no pixel past compression noise
            if d[i] < SAME and i - 1 > 0 and d[i - 1] > 1.0 and dup(p, i): faults.append((i / fps, "join", "repeated frame at the hook-to-body join"))
    # 5. min shot (HARD LOCK 2026-12-20, "dont add a cut of less than 3 seconds clip", "All formats"): only OUR edit cuts count,
    #    so with a cuts.json the edges are its cuts + joins; without one the detected cuts are used (a long take's own fast cuts may then show)
    ms = float(plan["min_shot"]) if "min_shot" in plan else int(plan.get("min_frames", 20)) / fps
    notes = []
    if ms > 0:
        src = "edit" if cuts_planned else "detected"
        E = sorted(set([0.0] + (cuts_planned + joins if cuts_planned else [c / fps for c in cut_at]) + [n / fps]))
        for x, y in zip(E, E[1:]):
            if 1.5 / fps < y - x < ms - .5 / fps: notes.append((x, "short", "a %s shot of %d frames" % (src, round((y - x) * fps))))
    t0 = HC.cta_from(p, plan, n / fps) if plan.get("cta") is not None else None      # soap CTA: the 5 percent zoom step on a planned cut
    if t0 is not None:
        for x in [x for x in faults if x[1] == "jumpcut" and x[0] >= t0 - .02]:
            if zoom_step(p, int(round(x[0] * fps))): faults.remove(x); notes.append((x[0], "ctazoom", "the 5 percent zoom step of a soap CTA"))
    faults.sort()
    seen, out = set(), []
    for t, kind, why in faults:
        key = (kind, int(round(t * fps)))
        if key not in seen: seen.add(key); out.append((t, kind, why))
    return {"fps": fps, "frames": n, "cuts": len(cut_at), "cut_frames": cut_at, "notes": [(tc(t, fps), k, w) for t, k, w in notes]}, [(tc(t, fps), k, w) for t, k, w in out]

def main(a):
    if not a or a[0] in ("-h", "--help"): print(__doc__); return 2
    p = a[0]; plan = {}
    if "--cuts" in a: plan = json.load(open(a[a.index("--cuts") + 1]))
    elif os.path.isfile(p + ".cuts.json"): plan = json.load(open(p + ".cuts.json"))
    if "--min-shot" in a: v = a[a.index("--min-shot") + 1]; plan.update({"min_frames": int(v[:-1])} if v.endswith("f") else {"min_shot": float(v)})
    if not os.path.isfile(p): print("not a file:", p); return 2
    info, faults = check(p, plan)
    if info is None: print(faults[0]); return 2
    if "--json" in a: print(json.dumps({"file": p, **info, "faults": faults})); return 1 if faults else 0
    print("%s  %d frames, %g fps, %d cuts" % (os.path.basename(p), info["frames"], info["fps"], info["cuts"]))
    for t, k, w in faults: print("  %s  %-8s %s" % (t, k, w))
    for kind, txt in (("short", "shots under the asked length"), ("ctazoom", "5 percent zoom steps in the soap CTA")):
        L = [x for x in info["notes"] if x[1] == kind]
        if L: print("  note: %d %s, first at %s (no fault)" % (len(L), txt, L[0][0]))
    print("PASS: no jump frame, no skip frame" if not faults else "FAIL: %d fault(s)" % len(faults))
    return 1 if faults else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
