# gate_camera.py — analytic camera-motion gate vs the measured reference (no render needed).
# Screen speed = median motion (px/f at 720 x 1280) of 27 points around each shot's look point.
import math, statistics as st, sys, json
import ep01_cams as C

REF = dict(moving_pct=(50, 94), median_speed=(2.4, 8.0), peak_max=25.0, push_median=(0.10, 0.40), min_shot_mean=1.5)

def speed(f):
    p0, l0, v0, r0, s0, k0 = C.cam_at(f); p1, l1, v1, r1, s1, k1 = C.cam_at(f + 1)
    if s0 != s1: return None
    d = math.dist(p0, l0); e = 0.25 * d; pts = []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1): pts.append((l0[0] + i * e, l0[1] + j * e * 0.6, l0[2] + k * e))
    m = []
    for q in pts:
        a = C.project(q, p0, l0, v0, r0 + k0[1]); b = C.project(q, p1, l1, v1, r1 + k1[1])
        if a and b: m.append(math.dist(a, b))
    zoom = (math.tan(math.radians(v0) / 2) / math.tan(math.radians(v1) / 2) - 1) * 100 + (d / math.dist(p1, l1) - 1) * 100
    return (st.median(m) if m else 0.0), zoom

def main():
    rows = []; per = {}
    for f in range(C.NF - 1):
        r = speed(f)
        if r is None: continue
        kick = any(0 <= f - k < 8 for k in C.KICKS) or C.shot_at(f)[0] in C.SNAPS
        rows.append((f, r[0], r[1], kick)); per.setdefault(C.shot_at(f)[0], []).append((r[0], r[1], kick))
    sp = [r[1] for r in rows]; nk = [r[1] for r in rows if not r[3]]
    out = dict(moving_pct=round(100 * sum(1 for x in sp if x >= 2) / len(sp), 1), median_speed=round(st.median(sp), 2),
               p90=round(sorted(sp)[int(0.9 * len(sp))], 1), peak_nokick=round(max(nk), 1), push_median=round(st.median([r[2] for r in rows]), 3))
    fails = []
    lo, hi = REF['moving_pct']
    if not lo <= out['moving_pct'] <= hi: fails.append(f"moving {out['moving_pct']}% not in {REF['moving_pct']}")
    lo, hi = REF['median_speed']
    if not lo <= out['median_speed'] <= hi: fails.append(f"median speed {out['median_speed']} not in {REF['median_speed']}")
    if out['peak_nokick'] > REF['peak_max']: fails.append(f"peak {out['peak_nokick']} > {REF['peak_max']}")
    lo, hi = REF['push_median']
    if not lo <= out['push_median'] <= hi: fails.append(f"push {out['push_median']} not in {REF['push_median']}")
    print('SHOT        mean  peak  move%  push')
    for sid, v in per.items():
        s = [x[0] for x in v if not x[2]] or [0]; z = st.median([x[1] for x in v]); mv = 100 * sum(1 for x in s if x >= 2) / len(s)
        flag = '' if sid in C.SNAPS else ' <-- slow' if st.mean(s) < REF['min_shot_mean'] else (' <-- too fast' if max(s) > REF['peak_max'] else '')
        if flag: fails.append(f'{sid}{flag.replace("<--", "")}')
        print(f'{sid:10s} {st.mean(s):5.1f} {max(s):5.1f} {mv:5.0f} {z:6.3f}{flag}')
    print(json.dumps(out)); print('FAILS:', fails or 'none'); return 0 if not fails else 1

if __name__ == '__main__': sys.exit(main())
