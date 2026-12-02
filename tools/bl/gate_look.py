# gate_look.py — look gate: grade stills/frames exactly as the finish does, measure, compare with the reference.
# Usage: python3 gate_look.py <dir> [--pattern s{:04d}.jpg] [--frames 8,70,...] [--sheet out.jpg]
import sys, os, glob, re, json, statistics as st, argparse
import numpy as np
from PIL import Image
import ep01_cams as K
from finish_grade import grade_frame
import grade

# reference: medians of 20 Ricks Clips Shorts (summary.json): luma 112.5 (p25 105, p75 120), contrast 51.9, shadow 11.9, sat 45, warm 3.5
TARGET = dict(luma=(105, 125), contrast=(47, 60), shadow=(0, 17), sat=(41, 52))
BRIGHT = {'day', 'morning', 'interior', 'stage', 'stageGold', 'golden'}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('--pattern', default='s{:04d}.jpg'); ap.add_argument('--offset', type=int, default=0)
    ap.add_argument('--sheet', default=''); a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(a.dir, '*.jpg'))); rows = []; tiles = []
    for fp in files:
        f = int(re.findall(r'(\d+)', os.path.basename(fp))[-1]) - a.offset
        s = K.shot_at(f); img = np.asarray(Image.open(fp).convert('RGB'))
        g = grade_frame(img, s[3]); m = grade.stats(g); m.update(f=f, sid=s[0], light=s[3]); rows.append(m); tiles.append((img, g, s[0]))
    fails = []
    print(f"{'frame':>5} {'shot':9s} {'light':9s} luma  con  shad  sat  warm")
    for r in rows:
        flag = ''
        if r['light'] in BRIGHT and not (90 <= r['luma'] <= 150): flag += ' luma'
        if r['light'] in BRIGHT and r['contrast'] < 40: flag += ' flat'
        if r['shadow'] > 30: flag += ' crushed'
        if r['light'] in BRIGHT and r['sat'] < 35: flag += ' dull'
        if flag: fails.append(f"{r['f']} {r['sid']}:{flag}")
        print(f"{r['f']:5d} {r['sid']:9s} {r['light']:9s} {r['luma']:5.0f} {r['contrast']:4.0f} {r['shadow']:5.1f} {r['sat']:4.0f} {r['warmth']:5.0f}{'  <--' + flag if flag else ''}")
    med = {k: round(st.median([r[k] for r in rows]), 1) for k in TARGET}
    for k, (lo, hi) in TARGET.items():
        if not lo <= med[k] <= hi: fails.append(f'median {k} {med[k]} not in {lo}-{hi}')
    trough = [r for r in rows if r['luma'] < 85 and 0.3 < r['f'] / K.NF < 0.95]
    if not trough: fails.append('no night/tension trough (luma < 85) in the middle-late section')
    w = [r['warmth'] for r in rows]
    if min(w) > -25 or max(w) < 30: fails.append(f'warmth swing too small ({min(w):.0f}..{max(w):.0f}); need <= -25 and >= +30')
    print('MEDIANS', json.dumps(med), 'TARGET', json.dumps(TARGET)); print('FAILS:', fails or 'none')
    if a.sheet:
        TW = 180; TH = 320; n = len(tiles); cols = min(10, n); rws = (n + cols - 1) // cols
        S = Image.new('RGB', (TW * cols, TH * rws * 2), (0, 0, 0))
        for i, (raw, g, sid) in enumerate(tiles):
            x, y = (i % cols) * TW, (i // cols) * TH * 2
            S.paste(Image.fromarray(raw).resize((TW, TH)), (x, y)); S.paste(Image.fromarray(g).resize((TW, TH)), (x, y + TH))
        S.save(a.sheet, quality=85)
    return 1 if fails else 0

if __name__ == '__main__': sys.exit(main())
