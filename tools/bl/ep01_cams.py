# ep01_cams.py — shot list + camera grammar for EP01 (pure python, no bpy; shared by ep01.py and gate_camera.py)
# Coordinates are three-style (x right, y up, z toward the default camera). Frames are 0-based story frames.
import math

TX, BX, OX, VX, SX = 400, 800, 1200, -500, 1600
NF = 1991

# id, a, b, light, transition-in ('dis' = 5-frame dissolve, 'cut', 'flash')
SHOTS = [
    ('hook', 0, 58, 'day', 'cut'), ('hookB', 59, 116, 'day', 'cut'), ('aerial', 117, 228, 'day', 'dis'),
    ('street', 229, 303, 'day', 'dis'), ('tunnel', 304, 400, 'sewer', 'dis'), ('bath', 401, 446, 'interior', 'dis'),
    ('bathB', 447, 480, 'interior', 'cut'), ('plague', 481, 533, 'stageDark', 'cut'), ('hire', 534, 598, 'day', 'dis'),
    ('laugh', 599, 690, 'day', 'dis'), ('june', 691, 756, 'interior', 'dis'), ('juneB', 757, 825, 'interior', 'dis'),
    ('rules', 826, 890, 'day', 'dis'), ('rulesB', 891, 968, 'day', 'dis'), ('tail', 969, 1040, 'interior', 'dis'),
    ('tailB', 1041, 1075, 'interior', 'cut'), ('count', 1076, 1163, 'interior', 'dis'), ('up', 1164, 1250, 'interior', 'dis'),
    ('how', 1251, 1276, 'interior', 'cut'), ('reveal', 1277, 1340, 'stage', 'cut'), ('revealB', 1341, 1395, 'stage', 'dis'),
    ('snip', 1396, 1445, 'sewer', 'dis'), ('snipB', 1446, 1508, 'sewer', 'dis'), ('eggs', 1509, 1605, 'stageGold', 'dis'),
    ('farms', 1606, 1680, 'night', 'dis'), ('farmsB', 1681, 1747, 'night', 'dis'), ('cancel', 1748, 1835, 'golden', 'dis'),
    ('dread', 1836, 1893, 'dusk', 'dis'), ('boom', 1894, 1990, 'morning', 'flash'),
]

# camera keys per shot: (frame, pos, look, vfov, roll). Smootherstep between keys.
# Rules (measured on the reference): every frame moves; holds creep 0.15-0.35 %/f; glides >= 18 f;
# median screen speed ~3.6 px/f @720 wide, move peaks <= 25 px/f; rolls 3-4 deg over ~18 f; punch pushes ~0.6 %/f for ~35 f.
CAMS = {
    'hook': [(0, [3.85, 1.24, 3.65], [3.02, 1.02, 1.4], 42, 0), (58, [3.02, 1.2, 3.38], [2.98, 1.0, 1.4], 39, 2)],
    'hookB': [(59, [0.5, 0.42, 4.55], [2.3, 0.45, 1.5], 50, 0), (82, [0.8, 0.58, 4.25], [2.5, 0.72, 1.45], 50, 0), (116, [1.4, 1.0, 3.85], [2.85, 1.15, 1.4], 46, -2)],
    'aerial': [(117, [-42, 30, 30], [0, 20, 0], 46, 0), (228, [-17, 10.5, 8.5], [3, 6.5, -1], 44, 0)],
    'street': [(229, [-9, 2.2, 3.8], [4, 2.2, -6], 46, 0), (303, [-4.2, 1.5, 4.4], [2, 0.5, 1.6], 44, 0)],
    'tunnel': [(304, [TX + 0.4, 0.9, 0.35], [TX + 8, 0.2, -0.2], 50, 0), (400, [TX + 2.4, 0.6, -0.25], [TX + 9, 0.05, 0.4], 47, -3)],
    'bath': [(401, [BX + 0.55, 1.2, -0.1], [BX - 0.4, 0.62, -2.25], 46, 0), (446, [BX - 0.15, 1.02, -0.55], [BX - 0.4, 0.62, -2.25], 44, 0)],
    'bathB': [(447, [BX + 2.0, 1.5, 2.3], [BX + 0.6, 1.0, -1.4], 48, 0), (480, [BX + 1.45, 1.4, 1.35], [BX + 0.7, 1.05, -1.4], 44, -4)],
    'plague': [(481, [SX - 0.4, 0.6, 3.4], [SX, 0.35, 0.6], 42, 0), (533, [SX + 0.35, 0.65, 2.4], [SX, 0.4, 0.6], 37, 4)],
    'hire': [(534, [4.6, 1.9, 8.6], [3.6, 1.0, 1.0], 46, 0), (598, [3.0, 1.5, 6.6], [3.0, 0.85, 1.2], 44, 0)],
    'laugh': [(599, [6.9, 1.5, 4.7], [5.0, 1.35, 1.6], 34, 0), (640, [6.45, 1.44, 4.2], [5.0, 1.38, 1.6], 33, 0), (690, [5.85, 1.4, 3.85], [5.0, 1.4, 1.6], 31, 3)],
    'june': [(691, [OX - 1.2, 1.9, 1.0], [OX - 0.7, 1.95, -3.85], 42, 0), (756, [OX - 0.6, 1.95, 0.0], [OX - 0.7, 2.0, -3.85], 40, 0)],
    'juneB': [(757, [OX + 2.0, 1.75, 3.9], [OX - 1.3, 1.1, -1.6], 48, 0), (825, [OX + 1.0, 1.6, 2.9], [OX - 1.4, 1.15, -1.6], 44, 3)],
    'rules': [(826, [-2.0, 1.7, -5.4], [-3.3, 1.6, -10.9], 46, 0), (890, [-2.9, 1.75, -6.6], [-3.4, 1.6, -10.9], 42, 0)],
    'rulesB': [(891, [2.5, 2.2, -1.6], [-2.5, 1.2, -8.5], 52, 0), (968, [1.2, 1.9, -3.0], [-2.6, 1.2, -8.5], 48, 0)],
    'tail': [(969, [OX + 0.5, 1.7, 3.9], [OX - 0.2, 1.2, -0.4], 50, 0), (1040, [OX - 0.2, 1.6, 3.2], [OX - 0.1, 1.2, -0.4], 46, 0)],
    'tailB': [(1041, [OX + 0.05, 1.6, 2.6], [OX + 0.5, 1.15, 0.7], 42, 0), (1075, [OX + 0.45, 1.5, 2.25], [OX + 0.5, 1.15, 0.7], 40, 0)],
    'count': [(1076, [OX + 0.45, 1.55, 2.4], [OX + 0.1, 1.2, -0.4], 46, 0), (1163, [OX - 0.1, 1.5, 1.8], [OX + 0.1, 1.2, -0.4], 42, 0)],
    'up': [(1164, [OX + 0.9, 1.85, 4.8], [OX, 1.5, -1.5], 48, 0), (1250, [OX + 0.1, 1.7, 3.9], [OX, 1.55, -1.5], 45, 0)],
    'how': [(1251, [OX - 0.26, 1.5, 3.5], [OX - 0.35, 1.45, 1.8], 34, 0), (1276, [OX - 0.3, 1.47, 2.85], [OX - 0.35, 1.45, 1.8], 30, -4)],
    'reveal': [(1277, [SX - 0.9, 0.6, 2.2], [SX - 0.5, 0.4, 0.6], 44, 0), (1340, [SX - 0.35, 0.6, 1.85], [SX - 0.45, 0.42, 0.6], 41, 0)],
    'revealB': [(1341, [SX + 0.7, 1.05, 3.6], [SX, 0.8, 0], 46, 0), (1395, [SX - 0.1, 0.95, 3.0], [SX, 0.8, 0], 43, 0)],
    'snip': [(1396, [TX + 6.45, 1.35, 1.25], [TX + 6.05, 1.05, -1.45], 46, 0), (1445, [TX + 5.95, 1.3, 0.95], [TX + 6.1, 1.0, -1.45], 43, 0)],
    'snipB': [(1446, [TX + 8.0, 0.45, 0.55], [TX + 6.8, 0.25, -1.3], 50, 0), (1508, [TX + 7.35, 0.42, 0.1], [TX + 6.8, 0.22, -1.3], 47, 0)],
    'eggs': [(1509, [SX - 0.5, 1.2, 5.0], [SX, 0.95, 0], 42, 0), (1605, [SX + 0.45, 1.1, 4.0], [SX, 0.95, 0], 41, 0)],
    'farms': [(1606, [VX + 2.2, 1.75, 11.5], [VX + 0.6, 1.3, 2.5], 44, 0), (1680, [VX + 1.2, 1.6, 7.8], [VX + 0.4, 1.2, 0.5], 42, 0)],
    'farmsB': [(1681, [VX - 0.9, 1.15, 0.8], [VX + 0.7, 1.4, 2.7], 46, 0), (1747, [VX - 0.3, 1.2, 1.25], [VX + 0.7, 1.4, 2.7], 42, 3)],
    'cancel': [(1748, [0.2, 1.7, -5.0], [-3.5, 2.0, -10.8], 38, 0), (1770, [-0.6, 1.72, -6.0], [-3.5, 2.0, -10.8], 37, 0), (1805, [-1.7, 1.8, -7.4], [-3.5, 2.0, -10.8], 31, -3), (1835, [-1.9, 1.8, -7.6], [-3.5, 2.0, -10.8], 30, -3)],
    'dread': [(1836, [-24, 2.4, 1.6], [10, 3.0, 0], 44, 0), (1893, [-19.5, 2.0, 0.6], [10, 2.6, 0], 44, 2)],
    'boom': [(1894, [VX + 3.0, 2.2, 8.5], [VX + 0.4, 1.2, 0.8], 46, 0), (1990, [VX + 1.0, 1.45, 4.4], [VX + 0.6, 1.25, 1.2], 42, 0)],
}
# Auto-grammar: for ordinary 2-key shots, replace the end key with a truck+orbit that hits the reference speed
# (~4 px/f at 720 wide) and a 0.2 %/f dolly-in. Designed shots (crane, whip-ins, punches) keep their keys.
DESIGNED = {'hook', 'hookB', 'aerial', 'street', 'how', 'cancel', 'laugh', 'plague', 'boom', 'farms', 'hire'}
TARGET_PX = 4.2
def _auto(sid, K, sign):
    a, b = K[0], K[-1]; n = b[0] - a[0]; P0, L0 = a[1], a[2]
    dx, dz = P0[0] - L0[0], P0[2] - L0[2]; dh = math.hypot(dx, dz); d0 = math.dist(P0, L0)
    hf = 2 * math.atan(math.tan(math.radians(a[3]) / 2) * 0.5625); Wd = 2 * d0 * math.tan(hf / 2)
    T = TARGET_PX * Wd * n / 720 / 1.0
    px, pz = -dz / dh * sign, dx / dh * sign                     # horizontal perpendicular to the view
    k = 1 - 0.0015 * n                                           # dolly-in 0.15 %/f
    L1 = [L0[0] + px * T * 0.6, b[2][1], L0[2] + pz * T * 0.6]
    P1 = [L1[0] + (P0[0] + px * T - L1[0]) * k, b[1][1], L1[2] + (P0[2] + pz * T - L1[2]) * k]
    return [a, (b[0], P1, L1, a[3], b[4])]
for _i, (_sid, *_r) in enumerate([s for s in []]): pass
_sg = 1
for _sid in list(CAMS):
    if _sid in DESIGNED or len(CAMS[_sid]) != 2: continue
    _a, _b = CAMS[_sid]; _ls = (_b[1][0] - _a[1][0]) * (_a[2][2] - _a[1][2]) - (_b[1][2] - _a[1][2]) * (_a[2][0] - _a[1][0])
    CAMS[_sid] = _auto(_sid, CAMS[_sid], 1 if _ls >= 0 else -1)

# impact kicks: flip sign every frame for 7 f, ~3 px @720, roll +-0.3 deg (reference v14)
KICKS = [17, 425, 519, 870, 996, 1255, 1406, 1656, 1774]
# push-in on every shot (0.2 %/f), added on top of the keyed fov
PUSH = 0.999
EMPH = {'plague', 'how', 'cancel', 'bathB', 'tailB', 'laugh', 'revealB'}
SNAPS = {'how'}   # snap-zoom punch (reference v08: up to 5.9 %/f), exempt from the peak rule
WIDE = {'aerial', 'street', 'dread', 'rulesB', 'farms', 'hire', 'boom'}

def smooth(t): t = max(0.0, min(1.0, t)); return t * t * t * (t * (t * 6 - 15) + 10)
def lerp(a, b, t): return a + (b - a) * t
def lerp3(a, b, t): return [lerp(x, y, t) for x, y in zip(a, b)]

def shot_at(f):
    for s in SHOTS:
        if s[1] <= f <= s[2]: return s
    return SHOTS[-1]

def cam_at(f):
    """returns pos, look, vfov(deg), roll(deg), sid, kick(pitch_deg, roll_deg)"""
    s = shot_at(f); K = CAMS[s[0]]
    if f <= K[0][0]: k = K[0]; pos, look, fov, roll = k[1], k[2], k[3], k[4]
    elif f >= K[-1][0]: k = K[-1]; pos, look, fov, roll = k[1], k[2], k[3], k[4]
    else:
        for i in range(len(K) - 1):
            if K[i][0] <= f <= K[i + 1][0]:
                t = smooth((f - K[i][0]) / (K[i + 1][0] - K[i][0])); a, b = K[i], K[i + 1]
                pos, look, fov, roll = lerp3(a[1], b[1], t), lerp3(a[2], b[2], t), lerp(a[3], b[3], t), lerp(a[4], b[4], t); break
    if s[0] not in EMPH: fov = K[0][3]
    fov = fov * (PUSH ** (f - s[1]))
    kp = kr = 0.0
    for k in KICKS:
        d = f - k
        if 0 <= d < 7: sg = 1 if d % 2 == 0 else -1; kp = sg * 0.18 * (1 - d / 7); kr = sg * 0.3 * (1 - d / 7)
    return pos, look, fov, roll, s[0], (kp, kr)

# ---------- pinhole projection (for the camera gate) ----------
def _basis(pos, look, roll):
    fx, fy, fz = (look[0] - pos[0], look[1] - pos[1], look[2] - pos[2]); n = math.sqrt(fx * fx + fy * fy + fz * fz); fwd = (fx / n, fy / n, fz / n)
    up0 = (0, 1, 0); rx = (fwd[1] * up0[2] - fwd[2] * up0[1], fwd[2] * up0[0] - fwd[0] * up0[2], fwd[0] * up0[1] - fwd[1] * up0[0]); n = math.sqrt(sum(c * c for c in rx)); rx = tuple(c / n for c in rx)
    up = (rx[1] * fwd[2] - rx[2] * fwd[1], rx[2] * fwd[0] - rx[0] * fwd[2], rx[0] * fwd[1] - rx[1] * fwd[0])
    r = math.radians(roll); c, s_ = math.cos(r), math.sin(r)
    rx2 = tuple(c * a + s_ * b for a, b in zip(rx, up)); up2 = tuple(-s_ * a + c * b for a, b in zip(rx, up))
    return fwd, rx2, up2

def project(pt, pos, look, fov, roll, W=720, H=1280):
    fwd, rx, up = _basis(pos, look, roll); v = (pt[0] - pos[0], pt[1] - pos[1], pt[2] - pos[2])
    z = sum(a * b for a, b in zip(v, fwd))
    if z <= 0.05: return None
    x = sum(a * b for a, b in zip(v, rx)); y = sum(a * b for a, b in zip(v, up)); th = math.tan(math.radians(fov) / 2)
    return (W / 2 + x / (z * th) * (H / 2), H / 2 - y / (z * th) * (H / 2))
