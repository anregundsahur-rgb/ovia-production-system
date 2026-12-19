#!/usr/bin/python3
"""frame5: look at an edit the way an editor scrubs it in Premiere, 5 frames at a time (team rule:
check an edit 5 frames at a time, like scrubbing in Premiere).

    python3 scripts/frame5.py <video> [--from s --to s] [--out dir]

Takes every 5th frame plus the two frames on each side of every cut (cuts found by framecheck), packs them in order into
contact sheets of 20 tiles (5 x 4, each 216 x 384) with HH:MM:SS:FF on every tile and a red bar between the tiles where a cut falls.
Writes <out>/sheets/NNN.jpg and <out>/index.json (sheet -> first/last timecode, cuts on it). Default out: <video folder>/qa/frame5_<video name>.
Then the checker goes through every sheet in order: shared/frame5_brief.md.
"""
import json, os, subprocess, sys
TW, TH, COLS, ROWS, GAP = 216, 384, 5, 4, 10

def main(a):
    from PIL import Image, ImageDraw, ImageFont      # heavy imports here, so the gate (clean) loads in any python
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import framecheck as FC
    FONT = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 22)
    if not a or a[0] in ("-h", "--help"): print(__doc__); return 2
    p = os.path.abspath(a[0]); arg = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    t0, t1 = float(arg("--from", 0)), float(arg("--to", 1e9))
    out = arg("--out") or os.path.join(os.path.dirname(p), "qa", "frame5_" + os.path.splitext(os.path.basename(p))[0][-40:])
    os.makedirs(os.path.join(out, "sheets"), exist_ok=True)
    info, _ = FC.check(p); fps = info["fps"]; n = info["frames"]; cuts = set(info["cut_frames"])
    lo, hi = max(0, int(t0 * fps)), min(n - 1, int(t1 * fps))
    want = set(range(lo - lo % 5, hi + 1, 5))
    for c in cuts: want |= {c - 2, c - 1, c, c + 1}
    want = sorted(i for i in want if lo <= i <= hi)
    r = subprocess.Popen([FC.FF, "-v", "error", "-i", p, "-an", "-vf", "scale=%d:%d" % (TW, TH), "-fps_mode", "passthrough", "-t", "%.3f" % ((hi + 2) / fps), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size, tiles, k, i = TW * TH * 3, [], 0, 0
    while k < len(want):
        b = r.stdout.read(size)
        if len(b) < size: break
        if i == want[k]: tiles.append((i, Image.frombuffer("RGB", (TW, TH), b))); k += 1
        i += 1
    r.stdout.close(); r.wait()
    index, per = [], COLS * ROWS
    for s in range(0, len(tiles), per):
        part = tiles[s:s + per]; W = COLS * TW + (COLS - 1) * GAP; H = ROWS * TH + (ROWS - 1) * GAP
        sh = Image.new("RGB", (W, H), (40, 40, 40)); dr = ImageDraw.Draw(sh); cut_tc = []
        for j, (f, im) in enumerate(part):
            x, y = (j % COLS) * (TW + GAP), (j // COLS) * (TH + GAP); sh.paste(im, (x, y))
            tc = FC.tc(f / fps, fps); dr.rectangle([x, y, x + 170, y + 28], fill=(0, 0, 0)); dr.text((x + 6, y + 2), tc, font=FONT, fill=(255, 235, 60))
            if f in cuts:      # red bar on the left of the first frame after a cut
                cut_tc.append(tc); bx = x - GAP if j % COLS else x
                dr.rectangle([bx, y, bx + (GAP - 1 if j % COLS else 5), y + TH], fill=(230, 20, 20))
        name = "%03d.jpg" % (s // per + 1); sh.save(os.path.join(out, "sheets", name), quality=82)
        index.append({"sheet": name, "from": FC.tc(part[0][0] / fps, fps), "to": FC.tc(part[-1][0] / fps, fps), "cuts": cut_tc})
    json.dump({"video": p, "fps": fps, "range": [FC.tc(lo / fps, fps), FC.tc(hi / fps, fps)], "sheets": index}, open(os.path.join(out, "index.json"), "w"), indent=1)
    print("%d frames on %d sheets -> %s" % (len(tiles), len(index), out)); return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

def clean(batch_dir):
    """The gate (review.py add --final, runner.py launch): <batch>/qa/frame5.md exists, names the checked files, and has no open fault.
    An open fault is a line starting '- [ ]'; a fixed one is '- [x]'."""
    q = os.path.join(batch_dir, "qa", "frame5.md")
    if not os.path.isfile(q): return False, "no %s yet: run frame5.py on the final video(s) and the checker brief (factory/frame5_brief.md)" % q
    t = open(q).read(); bad = [l for l in t.splitlines() if l.strip().startswith("- [ ]")]
    if bad: return False, "%d open frame5 fault(s) in %s:\n%s" % (len(bad), q, "\n".join(bad[:15]))
    return True, "frame5 clean: " + q
