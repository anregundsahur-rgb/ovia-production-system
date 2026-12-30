#!/usr/bin/env python3
"""hardcuts: is every cut a plain hard cut? (team rule: hard cuts only)
    python3 scripts/hardcuts.py ad.mp4 [more.mp4] [--cuts X.cuts.json]
Exit 1 when the edit holds anything else:
  blend   a dissolve or crossfade: for some frames the picture is a mix of the one before and the one after
  fade    a fade or dip to or from black or white
  flash   a bright flash laid on a cut
  punch   a punch zoom on a cut: the same moment again, only closer or wider
          let through: the 5 percent step on a planned cut in the CTA of a soap, when cuts.json holds "cta": start second
A light that really changes in the clip can look like a fade: look at the time it names before you change anything.
Needs numpy and opencv (python3 -m pip install numpy opencv-python) and ffmpeg."""
import json, os, subprocess as sp, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
W, H, FPS = 144, 256, 24
tc = lambda i: "%d:%05.2f" % (i / FPS // 60, i / FPS % 60)

def load(p):
    b = sp.run(["ffmpeg", "-v", "error", "-i", p, "-an", "-vf", "fps=%d,scale=%d:%d:flags=area,format=gray" % (FPS, W, H), "-f", "rawvideo", "-"], capture_output=True, stdin=sp.DEVNULL).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, H, W)

def blends(G):
    """G = small float frames (n, px). A mix of two pictures fits A + a*(B-A) with a growing step by step; motion never fits, a hard cut has no steps."""
    n = len(G); hit = {}
    for k in (4, 6, 8, 12, 16, 24):
        if n <= k: break
        A, D = G[:-k], G[k:] - G[:-k]; den = (D ** 2).mean(1); big = np.where(den > 20 ** 2)[0]
        if not len(big): continue
        a, r = [], []
        for q in (k // 4, k // 2, k - k // 4):
            X = G[big + q] - A[big]; al = (X * D[big]).mean(1) / den[big]; a.append(al); r.append(np.sqrt(((X - al[:, None] * D[big]) ** 2).mean(1) / den[big]))
        a, r = np.array(a), np.array(r); mid = ((a > .12) & (a < .88)).sum(0)
        x, y = A[big] - A[big].mean(1)[:, None], (A[big] + D[big]); y = y - y.mean(1)[:, None]; same = (x * y).sum(1) / np.sqrt((x ** 2).sum(1) * (y ** 2).sum(1) + 1e-3)      # one shot that moves a little keeps its layout: not two pictures
        good = (r.max(0) < .20) & (mid >= 2) & (np.diff(a, axis=0) > .04).all(0) & (same < .7)
        for i in big[good]: hit.setdefault(int(i), k)
    out = []
    for i in sorted(hit):
        if out and i <= out[-1][1] + 2: out[-1][1] = max(out[-1][1], i + hit[i])
        else: out.append([i, i + hit[i]])
    return out

def punch(a, b, cv2):
    """best match of one picture inside the other at a smaller size; returns (scale, match, match at the same size)"""
    a, b = a[:190], b[:190]; same = float(cv2.matchTemplate(a, b, cv2.TM_CCOEFF_NORMED)[0, 0]); best = (1.0, same)
    for s in (1.05, 1.08, 1.12, 1.16, 1.2, 1.25, 1.3, 1.4, 1.5, 1.6, 1.8):
        for big, small, sg in ((a, b, s), (b, a, 1 / s)):
            t = cv2.resize(small, (round(small.shape[1] / s), round(small.shape[0] / s)), interpolation=cv2.INTER_AREA); m = float(cv2.matchTemplate(big, t, cv2.TM_CCOEFF_NORMED).max())
            if m > best[1]: best = (sg, m)
    return best[0], best[1], same

def cta_from(p, plan, dur):
    """Soap CTA only (team rule): cuts.json may hold "cta": the second the closing talk-to-camera CTA starts. It runs to the end of the video, 90 s at most.
    From there a PLANNED cut may be 5 percent nearer or wider. Returns that second, or None: then nothing is let through."""
    t = (plan or {}).get("cta")
    if t is None or not 0 <= float(t) < dur or dur - float(t) > 90: return None
    return float(t)

def step5(a, b):
    """True when b is the same moment as a, only 5 percent nearer or wider (the soap CTA zoom step)."""
    import cv2
    s, z, same = punch(a, b, cv2); return (abs(s - 1.05) < .001 or abs(s - 1 / 1.05) < .001) and z > .8 and z > same

def one(p, plan=None):
    import cv2; F = load(p); n = len(F)
    if not n: return ["could not read the picture"]
    if plan is None and os.path.isfile(p + ".cuts.json"): plan = json.load(open(p + ".cuts.json"))
    G = np.concatenate([F[k:k + 600].reshape(-1, H // 4, 4, W // 4, 4).mean((2, 4), dtype=np.float32) for k in range(0, n, 600)]).reshape(n, -1); m = G.mean(1); sd = G.std(1)
    d = np.zeros(n); d[1:] = np.abs(G[1:] - G[:-1]).mean(1); near = lambda i, w=6: np.median(np.concatenate([d[max(1, i - w):i], d[i + 1:i + 1 + w]])) if n > 3 else 0
    C = sorted({i for i in range(1, n) if d[i] > 5 and d[i] > 3 * near(i)} | {round(float(t) * FPS) for k in ("cuts", "joins") for t in (plan or {}).get(k, []) if 0 < round(float(t) * FPS) < n}); f = []
    for i, j in blends(G):
        lo = min(m[i:j + 1]); hi = max(m[i:j + 1]); flat = min(sd[i:j + 1])
        if hi < 9: continue                                   # white words that come up on a black card are not a picture
        kind = "fade to or from black" if lo < 14 and flat < 8 else "fade to or from white" if hi > 225 and flat < 14 else "blend, not a hard cut"
        if kind[0] == "b" and (np.abs(G[j] - G[i]) > 10).mean() < .5: continue      # a phone that lights up or a lamp that goes on changes a part of the picture, a dissolve changes all of it
        f.append((i, "%s: %s to %s (%d frames)" % ("fade" if "fade" in kind else "blend", kind, tc(j), j - i)))
    for i in C:
        a, b = max(0, i - 8), min(n, i + 9); base = np.median(m[a:b]); q = [x for x in range(max(1, i - 5), min(n - 1, i + 6)) if m[x] > base + 55 and m[x] > 190]
        if q and len(q) <= 8 and m[a] < base + 40 and m[b - 1] < base + 40: f.append((q[0], "flash: %d bright frames on a cut" % len(q)))
        if i >= 1 and min(sd[i - 1], sd[i]) > 10:
            s, z, same = punch(F[i - 1], F[i], cv2)
            if abs(s - 1) > .04 and z > .93 and z - same > .03: f.append((i, "punch: the same moment only %s (%.2fx)" % ("closer" if s > 1 else "wider", s if s > 1 else 1 / s)))
    t0 = cta_from(p, plan, n / FPS); P = [float(t) for t in (plan or {}).get("cuts", [])]
    if t0 is not None: f = [x for x in f if not (x[1].startswith("punch") and x[0] / FPS >= t0 - .02 and any(abs(x[0] / FPS - t) < .07 for t in P) and step5(F[x[0] - 1], F[x[0]]))]
    out, last = [], {}
    for i, t in sorted(f):
        k = t.split(":")[0]
        if i - last.get(k, -99) > 8: out.append("%s  %s" % (tc(i), t))
        last[k] = i
    return out

if __name__ == "__main__":
    a = sys.argv[1:]; plan = None
    if "--cuts" in a: i = a.index("--cuts"); plan = json.load(open(a[i + 1])); del a[i:i + 2]
    if not a or a[0] in ("-h", "--help"): sys.exit(__doc__)
    bad = False
    for p, f in zip(a, ThreadPoolExecutor(2).map(lambda p: one(p, plan), a)):
        bad |= bool(f); print("%s  %s" % ("FAIL, %d places are not a hard cut" % len(f) if f else "ok, hard cuts only", os.path.basename(p)))
        for x in f[:30]: print("  " + x)
    sys.exit(bad)
