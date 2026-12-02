"""check.py - does a finished short match the measured Ricks Clips style?

Runs inside Blender, so Blender is the only program you need (no Python, no FFmpeg install):

    blender -b --factory-startup --python tools/check.py -- video.mp4 [more.mp4 ...] [--words words.json]

CHECK.bat runs it on every .mp4 in the check folder. Prints PASS or FAIL per line, then BLOCKED or
PASSED per video. Exit code 1 if any video is BLOCKED.

Picture: Blender's video editor scales each frame to 384x680 (box filter). 1 frame in 3, averaged to
96x170, gives brightness, contrast, saturation and dark-shadow numbers; every frame at 384x680 gives
camera motion by phase correlation. Sound: Blender's audio library reads the soundtrack; loudness is
ITU BS.1770 / EBU R128 integrated (K-weighting, 400 ms blocks, -70 and -10 gates) and true peak is
4x oversampled. The numbers match the FFmpeg + OpenCV version of this check (tools/check_short.py).
"""
import json, os, shutil, sys, tempfile

import bpy
import numpy as np

class _Tee:
    """Print to the console and, with --report FILE, to that file too (CHECK.bat shows the file at the end)."""
    def __init__(self, *streams): self.streams = streams
    def write(self, t):
        for st in self.streams: st.write(t); st.flush()
    def flush(self):
        for st in self.streams: st.flush()


if '--report' in sys.argv:
    _k = sys.argv.index('--report')
    sys.stdout = _Tee(sys.stdout, open(sys.argv[_k + 1], 'w', encoding='utf-8'))
    del sys.argv[_k:_k + 2]

TARGETS = {
    'length_s':   (55, 67,    'length (s)'),
    'luma':       (105, 125,  'brightness (median luma)'),
    'contrast':   (47, 60,    'contrast (luma SD)'),
    'saturation': (41, 52,    'saturation %'),
    'shadow':     (None, 17,  'shadow % (median, luma < 40)'),
    'crushed_s':  (None, 0.5, 'crushed frames outside the night trough (s)'),
    'trough':     (1, None,   'night/tension trough present (luma < 85, 30-95 % of runtime)'),
    'moving_pct': (50, 94,    'camera moving % of frames'),
    'lufs':       (-15, -13,  'loudness (LUFS)'),
    'true_peak':  (None, -1.0, 'audio true peak (dB)'),
    'black_s':    (None, 0,   'black frames (s)'),
    'wps':        (3.6, 4.1,  'narration words/s'),
}
W, H = 384, 680          # 4x the 96x170 stats grid; motion threshold scales from 1 px at 360 wide
CHUNK = 120


# ---------------------------------------------------------------- picture
def read_bmp(path):
    b = open(path, 'rb').read()
    off = int.from_bytes(b[10:14], 'little'); w = int.from_bytes(b[18:22], 'little', signed=True)
    h = int.from_bytes(b[22:26], 'little', signed=True); bpp = int.from_bytes(b[28:30], 'little')
    ch = bpp // 8; row = (w * ch + 3) & ~3
    a = np.frombuffer(b, np.uint8, count=row * abs(h), offset=off).reshape(abs(h), row)[:, :w * ch].reshape(abs(h), w, ch)
    if h > 0:
        a = a[::-1]
    return a[:, :, 2::-1].astype(np.float32)          # BGR(A) -> RGB


def phase_shift(a, b):
    fa, fb = np.fft.rfft2(a), np.fft.rfft2(b)
    r = fa * np.conj(fb); r /= np.abs(r) + 1e-9
    c = np.fft.irfft2(r, s=a.shape)
    y, x = np.unravel_index(np.argmax(c), c.shape)
    win = np.array([[c[(y + j) % c.shape[0], (x + i) % c.shape[1]] for i in (-1, 0, 1)] for j in (-1, 0, 1)])
    win = np.clip(win, 0, None); s = win.sum() or 1.0
    dy = y + (win.sum(1) @ np.array([-1, 0, 1])) / s; dx = x + (win.sum(0) @ np.array([-1, 0, 1])) / s
    if dy > c.shape[0] / 2: dy -= c.shape[0]
    if dx > c.shape[1] / 2: dx -= c.shape[1]
    return dx, dy


def picture(path, tmp):
    sc = bpy.data.scenes.new('check')
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    sc.render.image_settings.file_format = 'BMP'; sc.render.image_settings.color_mode = 'RGB'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
    sc.display_settings.display_device = 'sRGB'; sc.sequencer_colorspace_settings.name = 'sRGB'
    sc.render.use_sequencer = True; sc.render.use_compositing = False
    ed = sc.sequence_editor_create()
    st = ed.strips.new_movie('v', path, 1, 1) if hasattr(ed, 'strips') else ed.sequences.new_movie('v', path, 1, 1)
    el = st.elements[0]; size = f'{el.orig_width}x{el.orig_height}'
    fps = round(st.fps, 2) if hasattr(st, 'fps') else 30.0
    st.transform.filter = 'BOX'
    sc.render.fps, sc.render.fps_base = (round(fps), 1) if fps else (30, 1)
    st.transform.scale_x = W / el.orig_width; st.transform.scale_y = H / el.orig_height
    n_frames = st.frame_final_duration
    lum, sd, sat, sh, moving = [], [], [], [], []
    prev, i = None, 0
    wgt = np.array([0.299, 0.587, 0.114], np.float32)
    for a in range(1, n_frames + 1, CHUNK):
        b = min(n_frames, a + CHUNK - 1)
        sc.frame_start, sc.frame_end = a, b
        sc.render.filepath = os.path.join(tmp, 'f')
        bpy.ops.render.render(animation=True, scene=sc.name)
        for f in range(a, b + 1):
            p = os.path.join(tmp, f'f{f:04d}.bmp')
            rgb = read_bmp(p); os.remove(p)
            g = rgb @ wgt
            if i % 3 == 0:
                small = rgb.reshape(170, 4, 96, 4, 3).mean((1, 3))
                gs = small @ wgt
                lum.append(gs.mean()); sd.append(gs.std()); sh.append((gs < 40).mean() * 100)
                mx, mn = small.max(2), small.min(2)
                sat.append(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean() * 100)
            if prev is not None:
                dx, dy = phase_shift(prev, g)
                err = float(np.abs(g - prev).mean())
                moving.append(1 if (dx * dx + dy * dy) ** 0.5 >= W / 360 or err > 2.5 else 0)
            prev = g; i += 1
        print(f'  read {b}/{n_frames} frames', flush=True)
    bpy.data.scenes.remove(sc)
    n = len(lum); t = np.arange(n) * 3 / fps; dur = i / fps
    lum, sh = np.array(lum), np.array(sh)
    dark = (lum < 85) & (t >= 0.30 * dur) & (t <= 0.95 * dur)
    best = run = 0
    for d in dark:
        run = run + 1 if d else 0; best = max(best, run)
    trough_s = best * 3 / fps
    mask = np.zeros(n, bool)
    if trough_s >= 1:
        idx = np.where(dark)[0]; mask[idx.min():idx.max() + 1] = True
    crushed = (sh > 30) & ~mask
    return {'fps': fps, 'size': size, 'length_s': round(dur, 1), 'luma': round(float(np.median(lum)), 1),
            'contrast': round(float(np.median(sd)), 1), 'saturation': round(float(np.median(sat)), 1),
            'shadow': round(float(np.median(sh)), 1), 'crushed_s': round(float(crushed.sum()) * 3 / fps, 2),
            'crushed_at': [round(float(x), 1) for x in t[crushed][:8]], 'trough': round(trough_s, 1),
            'moving_pct': round(100 * float(np.mean(moving)), 1), 'black_s': round(float((lum < 8).sum()) * 3 / fps, 2)}


# ---------------------------------------------------------------- sound
def biquad_response(b, a, w):
    z = np.exp(-1j * w)
    return (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)


def k_weighting(rate):
    # BS.1770 pre-filter (high shelf) and RLB high-pass, derived for any sample rate
    f0, G, Q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
    K = np.tan(np.pi * f0 / rate); Vh = 10 ** (G / 20); Vb = Vh ** 0.4996667741545416
    a0 = 1 + K / Q + K * K
    b1 = [(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0]
    a1 = [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0]
    f0, Q = 38.13547087602444, 0.5003270373238773
    K = np.tan(np.pi * f0 / rate)
    a2 = [1, 2 * (K * K - 1) / (1 + K / Q + K * K), (1 - K / Q + K * K) / (1 + K / Q + K * K)]
    b2 = [1, -2, 1]
    return (b1, a1), (b2, a2)


def sound(path):
    import aud
    s = aud.Sound(path)
    rate = int(s.specs[0])
    x = np.asarray(s.data(), dtype=np.float64)
    if x.ndim == 1:
        x = x[:, None]
    if len(x) < rate:
        return {'lufs': None, 'true_peak': None}
    n = len(x); nfft = 1 << (n - 1).bit_length()
    w = 2 * np.pi * np.fft.rfftfreq(nfft)
    (b1, a1), (b2, a2) = k_weighting(rate)
    Hk = biquad_response(b1, a1, w) * biquad_response(b2, a2, w)
    y = np.fft.irfft(np.fft.rfft(x, nfft, axis=0) * Hk[:, None], nfft, axis=0)[:n]
    blk, hop = int(0.4 * rate), int(0.1 * rate)
    p = np.array([(y[i:i + blk] ** 2).mean(0).sum() for i in range(0, n - blk + 1, hop)])
    L = -0.691 + 10 * np.log10(p + 1e-12)
    g = p[L > -70]
    rel = -0.691 + 10 * np.log10(g.mean()) - 10 if len(g) else -70
    g2 = p[(L > -70) & (L > rel)]
    lufs = round(float(-0.691 + 10 * np.log10(g2.mean())), 1) if len(g2) else None
    # true peak: 4x band-limited oversampling, in overlapping chunks
    peak, step, pad = 0.0, 1 << 16, 64
    for i in range(0, n, step):
        c = x[max(0, i - pad): i + step + pad]
        m = len(c); F = np.fft.rfft(c, axis=0)
        up = np.fft.irfft(F, 4 * m, axis=0) * 4
        peak = max(peak, float(np.abs(up).max()))
    tp = round(float(20 * np.log10(peak + 1e-12)), 1)
    return {'lufs': lufs, 'true_peak': tp}


def words(path):
    w = [x for x in json.load(open(path, encoding='utf-8')) if str(x.get('word', x.get('w', ''))).strip()]
    s = lambda x: x.get('start', x.get('s')); e = lambda x: x.get('end', x.get('e'))
    return {'wps': round(len(w) / max(e(w[-1]) - s(w[0]), 1), 2)}


def check(video, words_path=None):
    tmp = tempfile.mkdtemp(prefix='check_')
    try:
        print(f'\nReading {os.path.basename(video)} ...', flush=True)
        m = picture(video, tmp); m.update(sound(video))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if words_path:
        m.update(words(words_path))
    fails = 0
    print(f'\nCHECK  {os.path.basename(video)}\n  format {m["size"]} at {m["fps"]} fps\n')
    for k, (lo, hi, label) in TARGETS.items():
        v = m.get(k)
        if v is None:
            continue
        ok = (lo is None or v >= lo) and (hi is None or v <= hi)
        fails += not ok
        band = f'{lo if lo is not None else ""}..{hi if hi is not None else ""}'
        extra = f'   at {m["crushed_at"]} s' if k == 'crushed_s' and not ok else ''
        print(f'  {"PASS" if ok else "FAIL"}  {label:<62} {v:>7}   target {band}{extra}')
    if round(m['fps']) != 30 or m['size'] != '1080x1920':
        fails += 1; print('  FAIL  format must be 1080x1920 at 30 fps')
    print('\n' + ('BLOCKED - fix the FAIL lines before you publish or render more.' if fails
                  else 'PASSED - every check is inside the target.'), flush=True)
    return m, fails


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    wp = None
    if '--words' in args:
        k = args.index('--words'); wp = args[k + 1]; del args[k:k + 2]
    jp = None
    if '--json' in args:
        k = args.index('--json'); jp = args[k + 1]; del args[k:k + 2]
    vids = []
    for a in args:
        if os.path.isdir(a):
            vids += sorted(os.path.join(a, f) for f in os.listdir(a) if f.lower().endswith('.mp4'))
        else:
            vids.append(a)
    if not vids:
        print('No .mp4 found. Put your video in the check folder, then run CHECK.bat again.'); sys.exit(2)
    blocked, out, summary = 0, {}, []
    for v in vids:
        m, f = check(v, wp); out[v] = m; blocked += f > 0
        summary.append(f'  {os.path.basename(v):<40} ' + (f'BLOCKED ({f} FAIL)' if f else 'PASSED'))
    if len(vids) > 1:
        print('\nSUMMARY'); print('\n'.join(summary), flush=True)
    if jp:
        json.dump(out, open(jp, 'w'), indent=1)
    sys.exit(1 if blocked else 0)


main()
