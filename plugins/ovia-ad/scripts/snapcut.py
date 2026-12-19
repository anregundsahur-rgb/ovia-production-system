#!/usr/bin/env python3
"""snapcut: every edit builder places clip pieces through this, so no edit cut lands next to a cut that is already inside a generated clip.
Team rule: no micro frame before the next scene; HARD floor 20 frames a piece (every format); about 3 s a shot is the pace to aim for, never a run of 1-second cuts.
HARD floor = 20 frames a piece (all formats); about 3 s a shot is the pace to aim for, never a run of 1-second cuts (a target, not a gate).

A piece = {"file": clip path, "a": first frame in the clip, "n": frames, ...anything else the builder keeps}. Pieces are in timeline order.

    import sys, os; sys.path.insert(0, os.path.expanduser("scripts")); import snapcut as SC
    P = SC.snap(P, fps=24)            # 1+2+4: detect cuts inside each clip (cached), snap edges onto them, merge pieces under 20 frames
    SC.vf(p)                          # 3: frame-exact trim filter for ffmpeg AFTER decode: never -ss before -i
    SC.guard(P, fps=24)               # 4: refuse to render if any piece is under 20 frames, holds a cut near an edge, or has a speed change
    ... build ...
    P2 = SC.repair(P, "out.mp4", fps=24)   # 5: framecheck the result; flash / jumpcut / repeat / short at an edge -> edge moved, rebuild ONCE
    if P2: ... build again with P2 ...

CLI: snapcut.py cuts <clip.mp4>   (the cuts inside a clip, frame numbers)
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EDGE = 6          # frames: an edge this close to a cut inside the clip moves onto it
MIN_F = 20        # HARD floor in frames (2026-12-20, all formats); overlays (pop-ups, cards over picture) are not pieces
MIN_S = MIN_F / 24.0
TARGET_S = 3.0    # pace to aim for; snap() reports pieces under it, guard() does not refuse them

class SnapError(SystemExit): pass

def incuts(f):
    """frame numbers where a new picture starts inside clip f (hard cuts + AI glitch frames), frame-exact, cached beside the clip"""
    c = f + ".incuts.json"; m = os.path.getmtime(f)
    if os.path.isfile(c):
        j = json.load(open(c))
        if j.get("mtime") == m: return j["cuts"], j["n"], j["fps"]
    sys.path.insert(0, HERE); import framecheck as FC
    info, faults = FC.check(f, {"min_shot": 0})
    if info is None: raise SnapError("snapcut: cannot decode " + f)
    fps = info["fps"]; g = []
    for tc, kind, _ in faults:
        if kind in ("jump", "flash", "repeat"):
            h, mi, s, fr = map(int, tc.split(":")); g.append(int(round((h * 3600 + mi * 60 + s) * fps)) + fr)
    cuts = sorted(set(info["cut_frames"] + g))
    try: json.dump({"mtime": m, "cuts": cuts, "n": info["frames"], "fps": fps}, open(c, "w"))
    except OSError: pass
    return cuts, info["frames"], fps

def snap(P, fps=24, min_s=None, edge=EDGE, log=print):
    """1) pieces under min_s merge into a neighbour (the clip's OWN cuts may sit inside a piece; only our edit cuts count);
    2) an edge within `edge` frames of a cut inside the clip moves onto that cut, so no micro frame of another shot shows"""
    P = [dict(p) for p in P]; mf = MIN_F if min_s is None else int(round(min_s * fps)); N = lambda q: incuts(q["file"])[1]
    out, carry = [], 0
    for p in P:
        if carry: p["a"] = max(0, p["a"] - carry); p["n"] += carry; carry = 0
        if p["n"] >= mf: out.append(p); continue
        prev = out[-1] if out else None
        if prev and prev["a"] + prev["n"] + p["n"] <= N(prev): prev["n"] += p["n"]; log("  merged a %.2f s piece into the one before" % (p["n"] / fps))
        elif p is not P[-1]: carry = p["n"]; log("  merged a %.2f s piece into the one after" % (p["n"] / fps))
        else: out.append(p)
    for i, p in enumerate(out):
        cuts, n, _ = incuts(p["file"]); a, L = int(p["a"]), int(p["n"]); nm = os.path.basename(p["file"])
        h = [c for c in cuts if a < c <= a + edge]                 # a few frames of the shot before, then the clip cuts: start on the cut
        if h and h[-1] + L <= n: log("  %s: head %d -> %d (skip %d frame(s) before the clip's cut)" % (nm, a, h[-1], h[-1] - a)); a = h[-1]
        t = [c for c in cuts if a + L - edge <= c < a + L]         # the clip cuts, then a few frames of the next shot: end on the cut
        if t:
            k = a + L - t[0]
            if a - k >= 0 and not [c for c in cuts if a - k < c <= a]: log("  %s: slide back %d frame(s) to end on the clip's cut" % (nm, k)); a -= k
            else:
                L -= k; log("  %s: end %d frame(s) early on the clip's cut; the next piece takes them" % (nm, k))
                if i + 1 < len(out): q = out[i + 1]; q["a"] = max(0, q["a"] - k) if not [c for c in incuts(q["file"])[0] if q["a"] - k < c <= q["a"]] else q["a"]; q["n"] += k
        p["a"], p["n"] = a, L
    few = sum(1 for p in out if p["n"] < TARGET_S * fps)
    if few: log("  pace: %d of %d pieces are under the %g s target (allowed, the floor is %d frames)" % (few, len(out), TARGET_S, mf))
    return out

def problems(P, fps=24, min_s=None, edge=EDGE):
    mf = MIN_F if min_s is None else int(round(min_s * fps)); bad = []
    for i, p in enumerate(P):
        cuts, n, _ = incuts(p["file"]); a, L = int(p["a"]), int(p["n"]); nm = "%d %s@%d" % (i, os.path.basename(p["file"]), a)
        if L < mf and not p.get("overlay"): bad.append(nm + ": %d frames, under the %d-frame floor" % (L, mf))
        if a + L > n: bad.append(nm + ": runs past the end of the clip")
        h = [c for c in cuts if a < c <= a + edge]; t = [c for c in cuts if a + L - edge <= c < a + L]
        if h: bad.append(nm + ": %d frame(s) of another shot at its start" % (h[-1] - a))
        if t: bad.append(nm + ": %d frame(s) of another shot at its end" % (a + L - t[0]))
        if p.get("speed", 1.0) != 1.0: bad.append(nm + ": speed change")
    return bad

def guard(P, fps=24, min_s=None):
    b = problems(P, fps, min_s)
    if b: raise SnapError("snapcut refused the build (HARD LOCK: no clip under %d frames, no micro frame at a cut):\n  " % (MIN_F if min_s is None else round(min_s * fps)) + "\n  ".join(b[:30]))

def vf(p, fps=24):
    """frame-exact trim after decode (never -ss before -i, which drifts to keyframes)"""
    return "trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS" % (int(p["a"]), int(p["a"]) + int(p["n"]))

def repair(P, video, fps=24):
    """framecheck the built video; a flash / jumpcut / repeat / short within 3 frames of a piece edge moves that edge (once). None = clean."""
    sys.path.insert(0, HERE); import framecheck as FC
    info, faults = FC.check(video, {"min_frames": MIN_F})
    edges, t = [], 0
    for p in P: edges.append(t); t += int(p["n"])
    P = [dict(p) for p in P]; hit = 0
    for tc, kind, _ in faults:
        if kind not in ("flash", "jumpcut", "repeat", "jump", "short"): continue
        h, mi, s, fr = map(int, tc.split(":")); f = int(round((h * 3600 + mi * 60 + s) * fps)) + fr
        i = min(range(len(edges)), key=lambda k: abs(edges[k] - f))
        if abs(edges[i] - f) > 3 or i == 0: continue
        prev, q = P[i - 1], P[i]; cuts, n, _ = incuts(q["file"])
        nx = [c for c in cuts if q["a"] < c <= q["a"] + EDGE + 3]
        d = (nx[0] - q["a"]) if nx else 2      # start the next piece on the clip's own cut, or 2 frames later
        q["a"] += d; q["n"] -= d; prev["n"] += d; hit += 1
    return P if hit else None

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "cuts": c, n, fps = incuts(sys.argv[2]); print("%d frames at %g fps, cuts at frames %s" % (n, fps, c))
    else: print(__doc__)
