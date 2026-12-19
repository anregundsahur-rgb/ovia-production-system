#!/usr/bin/env python3
"""cutcheck: look at the EDIT's cuts the way an editor does in Premiere, frame by frame around each cut. Not a judge of the AI footage.
Team rule: check the cuts, not the AI footage.

    python3 scripts/cutcheck.py <video> [--cuts cuts.json] [--words words.json] [--from s --to s] [--out dir]

At every edit cut and every hook-to-body join (from <video>.cuts.json or --cuts; else the detected cuts) one strip of 11 frames:
5 before, the cut frame, 5 after, timecode on each, a red line where the cut falls. 5 strips a sheet.
words.json = [{"w": word, "s": sec, "e": sec}, ...]: a cut inside a word is written on its strip.
Writes <out>/sheets/NNN.jpg + <out>/index.json. Default out: <video folder>/qa/cutcheck_<video name>. Checker brief: shared/cutcheck_brief.md
"""
import json, os, subprocess, sys
TW, TH, K, PER, GAP, HEAD = 144, 256, 5, 5, 6, 30

def main(a):
    if not a or a[0] in ("-h", "--help"): print(__doc__); return 2
    from PIL import Image, ImageDraw, ImageFont
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import framecheck as FC
    p = os.path.abspath(a[0]); arg = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    plan = json.load(open(arg("--cuts"))) if arg("--cuts") else json.load(open(p + ".cuts.json")) if os.path.isfile(p + ".cuts.json") else {}
    words = json.load(open(arg("--words"))) if arg("--words") else []
    t0, t1 = float(arg("--from", 0)), float(arg("--to", 1e9))
    out = arg("--out") or os.path.join(os.path.dirname(p), "qa", "cutcheck_" + os.path.splitext(os.path.basename(p))[0][-40:])
    os.makedirs(os.path.join(out, "sheets"), exist_ok=True)
    fps, _ = FC.probe(p)
    if plan.get("cuts") or plan.get("joins"):
        C = sorted({(int(round(float(t) * fps)), "join" if t in plan.get("joins", []) else "cut") for t in plan.get("cuts", []) + plan.get("joins", [])})
    else:
        info, _ = FC.check(p, {"min_shot": 0}); C = [(f, "cut (detected)") for f in info["cut_frames"]]
    C = [(f, k) for f, k in C if t0 * fps <= f <= t1 * fps]
    want = sorted({f + d for f, _ in C for d in range(-K, K + 1) if f + d >= 0})
    r = subprocess.Popen([FC.FF, "-v", "error", "-i", p, "-an", "-vf", "scale=%d:%d" % (TW, TH), "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size, got, k, i = TW * TH * 3, {}, 0, 0
    while k < len(want):
        b = r.stdout.read(size)
        if len(b) < size: break
        if i == want[k]: got[i] = Image.frombuffer("RGB", (TW, TH), b).copy(); k += 1
        i += 1
    r.kill(); r.wait()
    F1 = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 15); F2 = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 20)
    W = (2 * K + 1) * TW + 2 * K * GAP; index = []
    for s in range(0, len(C), PER):
        part = C[s:s + PER]; sh = Image.new("RGB", (W, len(part) * (TH + HEAD + GAP)), (30, 30, 30)); dr = ImageDraw.Draw(sh); rows = []
        for j, (f, kind) in enumerate(part):
            y = j * (TH + HEAD + GAP); t = f / fps
            mid = [w["w"] for w in words if w["s"] + .04 < t < w["e"] - .04]
            lab = "#%d  %s at %s%s" % (s + j + 1, kind, FC.tc(t, fps), ("   MID-WORD: '%s'" % mid[0]) if mid else "")
            dr.text((6, y + 4), lab, font=F2, fill=(255, 120, 120) if mid else (255, 255, 255))
            for d in range(-K, K + 1):
                x = (d + K) * (TW + GAP)
                if f + d in got: sh.paste(got[f + d], (x, y + HEAD))
                dr.rectangle([x, y + HEAD, x + 104, y + HEAD + 18], fill=(0, 0, 0)); dr.text((x + 3, y + HEAD + 1), FC.tc((f + d) / fps, fps), font=F1, fill=(255, 235, 60))
            xc = K * (TW + GAP) - GAP; dr.rectangle([xc, y + HEAD - 4, xc + GAP - 1, y + HEAD + TH + 4], fill=(230, 20, 20))
            rows.append({"n": s + j + 1, "kind": kind, "at": FC.tc(t, fps), "mid_word": mid[0] if mid else None})
        name = "%03d.jpg" % (s // PER + 1); sh.save(os.path.join(out, "sheets", name), quality=85); index.append({"sheet": name, "cuts": rows})
    json.dump({"video": p, "fps": fps, "cuts": len(C), "sheets": index}, open(os.path.join(out, "index.json"), "w"), indent=1)
    print("%d cuts on %d sheets -> %s" % (len(C), len(index), out)); return 0

def clean(batch_dir):
    """The gate (review.py add --final, runner.py launch): <batch>/qa/cutcheck.md exists and has no open fault ('- [ ]'; fixed = '- [x]')."""
    q = os.path.join(batch_dir, "qa", "cutcheck.md")
    if not os.path.isfile(q): return False, "no %s yet: run cutcheck.py on the final video(s) and the checker brief (shared/cutcheck_brief.md)" % q
    bad = [l for l in open(q).read().splitlines() if l.strip().startswith("- [ ]")]
    if bad: return False, "%d open cut fault(s) in %s:\n%s" % (len(bad), q, "\n".join(bad[:15]))
    return True, "cutcheck clean: " + q

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
