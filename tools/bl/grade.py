# grade.py — reference-fitted display grade (omi grade report, section 4) in numpy.
# Day and golden presets: tone curve (Hermite through 7 knots with fitted tangents), saturation by zone,
# 3-way tint, vignette. Usage: grade_img(np_uint8_rgb, preset, amount) -> uint8
import numpy as np

KX = np.array([0, .1, .25, .5, .75, .9, 1.0])
PRESETS = {
    'day': dict(ky=[0.0345, 0.1828, 0.3812, 0.6605, 0.8814, 0.9631, 1], km=[1.483, 1.404, 1.220, 0.987, 0.661, 0.435, 0.369],
                sat=(0.983, 1.273, 1.457), tS=(16.5, -3.5, -13.8), tM=(-4.2, -0.6, 17.8), tH=(-1.9, -0.1, 6.8), vig=(0.10, 0.45)),
    'golden': dict(ky=[0.0311, 0.1877, 0.4017, 0.6754, 0.8750, 0.9582, 1], km=[1.567, 1.498, 1.253, 0.924, 0.645, 0.472, 0.418],
                   sat=(0.832, 0.880, 1.706), tS=(0.2, -2.6, 25.0), tM=(-0.1, -2.7, 27.6), tH=(0, 0, 0), vig=(0.16, 0.40)),
}
# light preset of a shot -> (grade preset, amount, extra saturation, extra contrast)
LIGHT_GRADE = {
    'day': ('day', 1.0), 'morning': ('day', 1.0), 'interior': ('day', 0.9), 'stage': ('day', 0.9), 'stageGold': ('golden', 0.8),
    'golden': ('golden', 0.8), 'dusk': ('golden', 0.7), 'night': ('day', 0.55), 'sewer': ('day', 0.6), 'stageDark': ('day', 0.6),
}

def _curve(x, ky, km):
    x = np.clip(x, 0, 1); i = np.clip(np.searchsorted(KX, x, side='right') - 1, 0, 5)
    x0, x1 = KX[i], KX[i + 1]; h = x1 - x0; t = (x - x0) / h
    y0, y1 = np.asarray(ky)[i], np.asarray(ky)[i + 1]; m0, m1 = np.asarray(km)[i], np.asarray(km)[i + 1]
    t2, t3 = t * t, t * t * t
    return (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * h * m0 + (-2 * t3 + 3 * t2) * y1 + (t3 - t2) * h * m1

_LUT = {}
def _lut(p):
    if p not in _LUT: P = PRESETS[p]; _LUT[p] = _curve(np.linspace(0, 1, 256), P['ky'], P['km']).astype(np.float32)
    return _LUT[p]

def _smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def grade_img(img, preset='day', amount=1.0, sat_boost=1.0):
    P = PRESETS[preset]; src = img.astype(np.float32) / 255.0
    c = _lut(preset)[img]
    W = np.array([0.2126, 0.7152, 0.0722], np.float32); y = (c * W).sum(-1, keepdims=True)
    wS = 1 - _smooth(0, .55, y); wH = _smooth(.45, 1, y); wM = 1 - wS - wH
    s = (P['sat'][1] + (P['sat'][0] - P['sat'][1]) * wS + (P['sat'][2] - P['sat'][1]) * wH) * sat_boost
    c = y + s * (c - y)
    c = c + (wS * np.array(P['tS']) + wM * np.array(P['tM']) + wH * np.array(P['tH'])).astype(np.float32) / 255.0
    H, Wd = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:Wd].astype(np.float32)
    r = np.sqrt(((xx / (Wd - 1)) * 2 - 1) ** 2 + ((yy / (H - 1)) * 2 - 1) ** 2) * 0.70710678
    c = c * (1 - P['vig'][0] * _smooth(P['vig'][1], 1, r))[..., None]
    c = np.clip(c, 0, 1); out = src + (c - src) * amount
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)

def stats(img, cap=(0.55, 0.78)):
    """same definitions as measure_video.py: luma/contrast 0-255, shadow % < 40, highlight % > 215, sat %, warmth R-B"""
    a = img.astype(np.float32); H = a.shape[0]; m = np.ones(H, bool); m[int(cap[0] * H):int(cap[1] * H)] = False; a = a[m]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; y = 0.299 * r + 0.587 * g + 0.114 * b
    mx, mn = a.max(-1), a.min(-1); sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    return dict(luma=float(y.mean()), contrast=float(y.std()), shadow=float((y < 40).mean() * 100), highlight=float((y > 215).mean() * 100),
                sat=float(sat.mean() * 100), warmth=float((r - b).mean()))
