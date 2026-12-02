#!/usr/bin/env python3
"""measure_video.py - measure the visual style of a vertical short, every frame.

Usage:
  python measure_video.py VIDEO.mp4 OUTDIR [--mask-captions 0.55,0.78] [--fps 30]

Needs: ffmpeg + ffprobe on PATH, Python 3 with numpy and Pillow.
Writes to OUTDIR:
  frames.csv     one row per frame: t, luma, contrast, p5, p95, shadow%, highlight%, sat, warmth,
                 motion, histdiff, shift_px, zoom_pct
  summary.json   medians, shot list (soft + hard cuts), camera stats, per-second brightness/warmth
  sheets/sNN.png contact sheets, 60 frames (2 s) each, 10x6
  overview.png   one frame per second
All pixel numbers are on a 270x480 analysis frame unless noted; shift_px is scaled to 720-px width.
"""
import json, os, subprocess, sys, argparse
import numpy as np
from PIL import Image, ImageDraw

AW, AH = 270, 480  # analysis size (portrait)


def probe(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height,r_frame_rate:format=duration", "-of", "json", path])
    j = json.loads(out)
    s = j["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(num) / float(den), float(j["format"]["duration"])


def frames(path, fps):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps},scale={AW}:{AH}:flags=area",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = AW * AH * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(AH, AW, 3)
    p.wait()


def phase_shift(a, b):
    """sub-pixel translation between two grey frames via phase correlation."""
    fa, fb = np.fft.fft2(a), np.fft.fft2(b)
    r = fa * np.conj(fb)
    r /= np.abs(r) + 1e-9
    c = np.fft.ifft2(r).real
    y, x = np.unravel_index(np.argmax(c), c.shape)

    def sub(v, axis_len, get):
        m, p_ = get((v - 1) % axis_len), get((v + 1) % axis_len)
        c0 = get(v)
        d = m - 2 * c0 + p_
        off = 0.5 * (m - p_) / d if abs(d) > 1e-12 else 0.0
        return v + off

    yy = sub(y, c.shape[0], lambda k: c[k, x])
    xx = sub(x, c.shape[1], lambda k: c[y, k])
    if yy > c.shape[0] / 2: yy -= c.shape[0]
    if xx > c.shape[1] / 2: xx -= c.shape[1]
    return float(np.hypot(xx, yy))


def zoom_step(a, b):
    """estimate per-frame zoom (%) by testing centre-crop scales; parabola refine."""
    h, w = a.shape
    ch, cw = int(h * 0.6), int(w * 0.6)
    y0, x0 = (h - ch) // 2, (w - cw) // 2
    ref = b[y0:y0 + ch, x0:x0 + cw]
    scales = [0.99, 0.995, 1.0, 1.005, 1.01]
    errs = []
    img = Image.fromarray(a.astype(np.uint8))
    for s in scales:
        sw, sh = int(round(w * s)), int(round(h * s))
        z = np.asarray(img.resize((sw, sh), Image.BILINEAR), np.float32)
        yy, xx = (sh - ch) // 2, (sw - cw) // 2
        errs.append(float(np.mean((z[yy:yy + ch, xx:xx + cw] - ref) ** 2)))
    i = int(np.argmin(errs))
    if 0 < i < len(scales) - 1:
        m, c0, p_ = errs[i - 1], errs[i], errs[i + 1]
        d = m - 2 * c0 + p_
        off = 0.5 * (m - p_) / d if d > 1e-9 else 0
        s = scales[i] + off * 0.005
    else:
        s = scales[i]
    return (s - 1.0) * 100.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("outdir")
    ap.add_argument("--mask-captions", default="0.55,0.78",
                    help="vertical band (fractions of height) excluded from colour stats; 'none' to disable")
    ap.add_argument("--fps", type=float, default=30)
    a = ap.parse_args()
    os.makedirs(os.path.join(a.outdir, "sheets"), exist_ok=True)
    W, H, src_fps, dur = probe(a.video)
    mask = np.ones((AH, AW), bool)
    if a.mask_captions != "none":
        lo, hi = [float(x) for x in a.mask_captions.split(",")]
        mask[int(lo * AH):int(hi * AH), :] = False

    rows, hists, sheet_tiles, overview = [], [], [], []
    prev_g = prev_l = None
    TW, TH = 108, 192
    for i, f in enumerate(frames(a.video, a.fps)):
        t = i / a.fps
        x = f.astype(np.float32)
        r, g, b = x[..., 0], x[..., 1], x[..., 2]
        L = 0.299 * r + 0.587 * g + 0.114 * b
        Lm = L[mask]
        mx, mn = x.max(2), x.min(2)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)[mask]
        hist = np.histogram(((x[..., 0] // 64) * 16 + (x[..., 1] // 64) * 4 + (x[..., 2] // 64))[mask],
                            bins=64, range=(0, 64))[0].astype(np.float32)
        hist /= hist.sum()
        grey = L
        motion = float(np.mean(np.abs(L - prev_l))) if prev_l is not None else 0.0
        hd1 = float(0.5 * np.abs(hist - hists[-1]).sum()) if hists else 0.0
        shift = phase_shift(prev_g, grey) * (720 / AW) if prev_g is not None else 0.0
        zoom = zoom_step(prev_g, grey) if prev_g is not None else 0.0
        rows.append(dict(t=round(t, 3), luma=float(Lm.mean()), contrast=float(Lm.std()),
                         p5=float(np.percentile(Lm, 5)), p95=float(np.percentile(Lm, 95)),
                         shadow=float((Lm < 40).mean() * 100), highlight=float((Lm > 215).mean() * 100),
                         sat=float(sat.mean() * 100), warmth=float((r - b)[mask].mean()),
                         motion=motion, histdiff=hd1, shift_px=shift, zoom_pct=zoom))
        hists.append(hist); prev_g = grey; prev_l = L
        sheet_tiles.append(Image.fromarray(f).resize((TW, TH)))
        if i % int(a.fps) == 0:
            overview.append((int(t), Image.fromarray(f).resize((TW, TH))))
        if len(sheet_tiles) == 60:
            save_sheet(sheet_tiles, os.path.join(a.outdir, "sheets", f"s{len(os.listdir(os.path.join(a.outdir, 'sheets'))):02d}.png"), TW, TH)
            sheet_tiles = []
    if sheet_tiles:
        save_sheet(sheet_tiles, os.path.join(a.outdir, "sheets", f"s{len(os.listdir(os.path.join(a.outdir, 'sheets'))):02d}.png"), TW, TH)
    save_overview(overview, os.path.join(a.outdir, "overview.png"), TW, TH)

    # CSV
    keys = list(rows[0].keys())
    with open(os.path.join(a.outdir, "frames.csv"), "w") as fh:
        fh.write(",".join(keys) + "\n")
        for rw in rows:
            fh.write(",".join(f"{rw[k]:.4f}" for k in keys) + "\n")

    # scene changes: hard (1-frame spike) + soft (9-frame histogram window, catches dissolves)
    n, K = len(rows), 9
    hd = np.array([r_["histdiff"] for r_ in rows])
    mot = np.array([r_["motion"] for r_ in rows])
    dk = np.zeros(n)
    for i in range(K, n):
        dk[i] = 0.5 * np.abs(hists[i] - hists[i - K]).sum()
    hard, soft = [], []
    for i in range(1, n - 1):

        # a hard cut puts a big per-pixel change into ONE frame; a dissolve spreads small changes over several
        mo = mot[i]
        base = np.median(mot[max(1, i - 15):i]) if i > 1 else 0
        if mo > 20 and mo > 4 * (base + 1) and mot[i + 1] < 0.35 * mo and mot[i - 1] < 0.35 * mo:
            hard.append(round(rows[i]["t"], 2))
    for i in range(K, n):
        lo, hi = max(0, i - K), min(n, i + K + 1)
        if dk[i] >= dk[lo:hi].max() and dk[i] > 0.3:
            tt = round(rows[i - K // 2]["t"], 2)
            if not soft or tt - soft[-1] > 0.6:
                soft.append(tt)
    changes = sorted(set(soft) | set(hard))
    merged = []
    for c in changes:
        if not merged or c - merged[-1] > 0.5:
            merged.append(c)
    bounds = [0.0] + merged + [rows[-1]["t"]]
    shots = [round(bounds[i + 1] - bounds[i], 2) for i in range(len(bounds) - 1)]

    def med(k): return round(float(np.median([r_[k] for r_ in rows])), 2)
    shift = np.array([r_["shift_px"] for r_ in rows[1:]])
    zoom = np.array([r_["zoom_pct"] for r_ in rows[1:]])
    moving = (shift > 0.3) | (np.abs(zoom) > 0.05)
    per_sec = {}
    for r_ in rows:
        per_sec.setdefault(int(r_["t"]), []).append(r_)
    summary = dict(
        video=os.path.basename(a.video), source=dict(width=W, height=H, fps=round(src_fps, 2), duration=round(dur, 2)),
        frames=n,
        medians={k: med(k) for k in ["luma", "contrast", "p5", "p95", "shadow", "highlight", "sat", "warmth", "motion"]},
        scene_changes=dict(hard_cuts=hard, all_changes=merged, n_shots=len(shots),
                           median_shot_s=round(float(np.median(shots)), 2), mean_shot_s=round(float(np.mean(shots)), 2),
                           shots=shots),
        camera=dict(pct_frames_moving=round(float(moving.mean() * 100), 1),
                    median_shift_px_720=round(float(np.median(shift)), 3),
                    p95_shift_px_720=round(float(np.percentile(shift, 95)), 2),
                    median_zoom_pct_per_frame=round(float(np.median(zoom)), 4),
                    pct_frames_pushing_in=round(float((zoom > 0.05).mean() * 100), 1)),
        per_second=dict(luma=[round(float(np.mean([x["luma"] for x in v]))) for _, v in sorted(per_sec.items())],
                        warmth=[round(float(np.mean([x["warmth"] for x in v]))) for _, v in sorted(per_sec.items())]),
        notes="luma/contrast 0-255; shadow = % px luma<40; highlight = % px >215; warmth = mean(R-B); "
              "caption band masked from colour stats; shift scaled to 720-px width; slow push-ins show in zoom_pct.")
    with open(os.path.join(a.outdir, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    print(json.dumps({k: summary[k] for k in ["medians", "camera"]}, indent=1))
    print("shots:", summary["scene_changes"]["n_shots"], "median", summary["scene_changes"]["median_shot_s"], "s")


def save_sheet(tiles, path, TW, TH):
    cols = 10
    rows_ = (len(tiles) + cols - 1) // cols
    im = Image.new("RGB", (cols * TW, rows_ * TH))
    for k, t in enumerate(tiles):
        im.paste(t, ((k % cols) * TW, (k // cols) * TH))
    im.save(path)


def save_overview(items, path, TW, TH):
    cols = 10
    rows_ = (len(items) + cols - 1) // cols
    im = Image.new("RGB", (cols * TW, max(1, rows_) * TH))
    d = ImageDraw.Draw(im)
    for k, (s, t) in enumerate(items):
        x, y = (k % cols) * TW, (k // cols) * TH
        im.paste(t, (x, y)); d.text((x + 3, y + 3), f"{s}s", fill=(255, 255, 0))
    im.save(path)


if __name__ == "__main__":
    main()
