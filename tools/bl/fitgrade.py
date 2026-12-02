# fitgrade.py — fit a simple S-curve grade (gain, contrast, pivot, saturation) so graded frames hit the reference medians
import numpy as np, glob, statistics as st, itertools, json, sys
from PIL import Image
import grade
TGT = dict(luma=112.5, contrast=52.5, shadow=12.0, sat=45.5)
SC = dict(luma=8, contrast=4, shadow=3, sat=3)
def scurve(x, g, k, m):
    x = np.clip(x * g, 0, 1.2)
    s = lambda v: 1 / (1 + np.exp(-k * (v - m)))
    return np.clip((s(x) - s(0)) / (s(1) - s(0)), 0, 1)
def apply(img, g, k, m, sat, lift=0.0):
    x = img.astype(np.float32) / 255; c = scurve(x, g, k, m)
    y = (c * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    c = y + sat * (c - y); c = lift + (1 - lift) * c
    return (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)
def score(ims, p):
    R = [grade.stats(apply(i, *p)) for i in ims]; M = {k: st.median([r[k] for r in R]) for k in TGT}
    return sum(((M[k] - TGT[k]) / SC[k]) ** 2 for k in TGT), M
if __name__ == '__main__':
    fs = sorted(glob.glob(sys.argv[1]))[::max(1, len(glob.glob(sys.argv[1])) // 12)]
    ims = [np.asarray(Image.open(f).convert('RGB').resize((180, 320))) for f in fs]
    best = None
    for p in itertools.product([1.0, 1.1, 1.2, 1.3], [4, 5, 6, 7.5], [0.4, 0.45, 0.5], [1.1, 1.2, 1.3, 1.4], [0.0, 0.03]):
        s, M = score(ims, p)
        if best is None or s < best[0]: best = (s, p, M)
    print(json.dumps(dict(err=round(best[0], 2), params=best[1], result={k: round(v, 1) for k, v in best[2].items()}, target=TGT)))
