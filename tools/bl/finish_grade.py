# finish_grade.py — the one grade used by the finish and by the look gate (fitted to the reference medians, fitgrade.py)
import numpy as np

# S-curve (gain, steepness, pivot), saturation, warm-lifted black; per light preset
PARAMS = {
    'day': (1.0, 4.0, 0.40, 1.40, 0.03), 'morning': (1.0, 4.0, 0.40, 1.40, 0.03), 'interior': (1.05, 4.0, 0.40, 1.35, 0.03),
    'stage': (1.0, 4.0, 0.40, 1.1, 0.03), 'stageGold': (1.0, 4.0, 0.42, 1.0, 0.03), 'golden': (1.0, 4.0, 0.42, 1.25, 0.03),
    'dusk': (1.0, 4.0, 0.42, 1.3, 0.03), 'night': (1.0, 3.5, 0.40, 1.3, 0.035), 'sewer': (1.0, 3.5, 0.40, 1.3, 0.035), 'stageDark': (1.0, 3.5, 0.40, 1.3, 0.035),
}
LIFT_COL = np.array([35, 19, 20], np.float32) / 255 / 0.137   # reference black point (35,19,20), normalised

def _s(v, k, m): return 1 / (1 + np.exp(-k * (v - m)))

def grade_frame(img, light='day'):
    g, k, m, sat, lift = PARAMS.get(light, PARAMS['day'])
    x = np.clip(img.astype(np.float32) / 255 * g, 0, 1.2)
    c = np.clip((_s(x, k, m) - _s(0, k, m)) / (_s(1, k, m) - _s(0, k, m)), 0, 1)
    y = (c * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    c = y + sat * (c - y)
    c = c * (1 - lift) + lift * LIFT_COL * 0.137 / 0.137 * (1 - c)   # warm lift that fades out in the highlights
    return (np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)
