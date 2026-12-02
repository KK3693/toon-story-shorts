#!/usr/bin/env python3
"""check_short.py - does a finished short match the measured style? Prints PASS/FAIL per check and
BLOCKED or PASSED at the end (exit code 1 when blocked). Same numbers as the RULE BOOK in SKILL.md.

    python tools/check_short.py episodes/02/out/final.mp4 [--words episodes/02/work/words.json]

Picture: 1 frame in 3, 96x170 grey/HSV (luma, contrast, saturation, crushed shadow), plus camera
motion by phase correlation at 360 px wide. Sound: ffmpeg ebur128 loudness and true peak.
Needs: python, numpy, opencv-python-headless, ffmpeg + ffprobe on PATH.
"""
import argparse, json, re, shutil, subprocess, sys

try:
    import cv2
    import numpy as np
except ImportError:
    sys.exit('needs: pip install numpy opencv-python-headless')

TARGETS = {
    'length_s':        (55, 67,   'length (s)'),
    'luma':            (105, 125, 'brightness (median luma)'),
    'contrast':        (47, 60,   'contrast (luma SD)'),
    'saturation':      (41, 52,   'saturation %'),
    'shadow':          (None, 17, 'shadow % (median, luma < 40)'),
    'crushed_s':       (None, 0.5, 'crushed frames outside the night trough (s)'),
    'trough':          (1, None,  'night/tension trough present (luma < 85, 30-95 % of runtime)'),
    'moving_pct':      (50, 94,   'camera moving % of frames'),
    'lufs':            (-15, -13, 'loudness (LUFS)'),
    'true_peak':       (None, -1.0, 'audio true peak (dB)'),
    'black_s':         (None, 0,  'black frames (s)'),
    'wps':             (3.6, 4.1, 'narration words/s'),
}


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')


def picture(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    w, h = int(cap.get(3)), int(cap.get(4))
    lum, sd, sat, sh, moving = [], [], [], [], []
    prev, i = None, 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if i % 3 == 0:
            s = cv2.resize(f, (96, 170), interpolation=cv2.INTER_AREA)
            g = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY).astype(np.float32)
            lum.append(g.mean()); sd.append(g.std()); sh.append((g < 40).mean() * 100)
            sat.append(cv2.cvtColor(s, cv2.COLOR_BGR2HSV)[:, :, 1].mean() / 2.55)
        g2 = cv2.cvtColor(cv2.resize(f, (360, 640), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
        if prev is not None:
            (dx, dy), _ = cv2.phaseCorrelate(prev, g2)
            scale_err = abs(float(np.abs(g2 - prev).mean()))
            moving.append(1 if (dx * dx + dy * dy) ** 0.5 >= 1.0 or scale_err > 2.5 else 0)   # 1 px/f at 360 = 2 px/f at 720
        prev = g2; i += 1
    cap.release()
    n = len(lum); t = np.arange(n) * 3 / fps; dur = i / fps
    lum, sh = np.array(lum), np.array(sh)
    # night trough: luma < 85 for 1 s or more inside 30-95 % of the runtime
    dark = (lum < 85) & (t >= 0.30 * dur) & (t <= 0.95 * dur)
    best = run_len = 0
    for d in dark:
        run_len = run_len + 1 if d else 0; best = max(best, run_len)
    trough_s = best * 3 / fps
    trough_mask = np.zeros(n, bool)
    if trough_s >= 1:
        idx = np.where(dark)[0]; trough_mask[idx.min():idx.max() + 1] = True
    crushed = (sh > 30) & ~trough_mask
    black = (lum < 8)
    return {'fps': round(fps, 2), 'size': f'{w}x{h}', 'length_s': round(dur, 1), 'luma': round(float(np.median(lum)), 1),
            'contrast': round(float(np.median(sd)), 1), 'saturation': round(float(np.median(sat)), 1),
            'shadow': round(float(np.median(sh)), 1), 'crushed_s': round(float(crushed.sum()) * 3 / fps, 2),
            'crushed_at': [round(float(x), 1) for x in t[crushed][:8]],
            'trough': round(trough_s, 1), 'moving_pct': round(100 * float(np.mean(moving)), 1),
            'black_s': round(float(black.sum()) * 3 / fps, 2)}


def sound(path):
    r = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr
    tail = r[r.rfind('Summary:'):]
    m = re.search(r'I:\s*(-?[\d.]+) LUFS', tail); p = re.search(r'Peak:\s*(-?[\d.]+) dBFS', tail)
    return {'lufs': float(m.group(1)) if m else None, 'true_peak': float(p.group(1)) if p else None}


def words(path):
    w = [x for x in json.load(open(path, encoding='utf-8')) if str(x.get('word', x.get('w', ''))).strip()]
    s = lambda x: x.get('start', x.get('s')); e = lambda x: x.get('end', x.get('e'))
    return {'wps': round(len(w) / max(e(w[-1]) - s(w[0]), 1), 2), 'first_word_s': round(s(w[0]), 2)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('--words'); ap.add_argument('--json')
    a = ap.parse_args()
    if not shutil.which('ffmpeg'):
        sys.exit('ffmpeg not found on PATH (on the PC, use 6-CHECK.bat instead)')
    m = picture(a.video); m.update(sound(a.video))
    if a.words:
        m.update(words(a.words))
    fails = 0
    print(f'\nCHECK  {a.video}\n  format {m["size"]} at {m["fps"]} fps\n')
    for k, (lo, hi, label) in TARGETS.items():
        v = m.get(k)
        if v is None:
            continue
        ok = (lo is None or v >= lo) and (hi is None or v <= hi)
        fails += not ok
        band = f'{lo if lo is not None else ""}..{hi if hi is not None else ""}'
        extra = f'   at {m["crushed_at"]} s' if k == 'crushed_s' and not ok else ''
        print(f'  {"PASS" if ok else "FAIL"}  {label:<62} {v:>7}   target {band}{extra}')
    if m['fps'] != 30 or m['size'] != '1080x1920':
        fails += 1; print('  FAIL  format must be 1080x1920 at 30 fps')
    print('\n' + ('BLOCKED - fix the FAIL lines before you publish or render more.' if fails else 'PASSED - every check is inside the target.'))
    if a.json:
        json.dump(m, open(a.json, 'w'), indent=1)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
