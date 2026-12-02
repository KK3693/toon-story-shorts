# faces.py — paints face decals (PIL) for the 3D toon heads. Front of the head = image centre (u=0.5).
try:
    from PIL import Image, ImageDraw
except ImportError:          # inside Blender without Pillow, chars.py reuses the shipped faces/*.png
    Image = ImageDraw = None
import math, os

INK = (36, 23, 38)
W, H = 1024, 512

def hx(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def face(C, expr='neutral', blink=0, look=0.0, swirl=0.0):
    S = 2  # supersample
    im = Image.new('RGB', (W * S, H * S), hx(C['skin'])); g = ImageDraw.Draw(im, 'RGBA')
    s = lambda v: int(v * S)
    def L(pts, w=9, col=INK):
        pts = [(s(x), s(y)) for x, y in pts]; g.line(pts, fill=col, width=s(w), joint='curve')
        for p in (pts[0], pts[-1]): r = s(w) / 2; g.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)
    def E(cx, cy, rx, ry, fill=None, out=None, w=7):
        g.ellipse([s(cx - rx), s(cy - ry), s(cx + rx), s(cy + ry)], fill=fill, outline=out, width=s(w) if out else 0)
    # cheeks
    for k in (-1, 1): E(512 + k * 122, 322, 44, 26, fill=(220, 90, 90, 40))
    # hair cap + fringe
    hair = hx(C['hair']); pts = [(0, 0), (1024, 0), (1024, 150)]
    for x in range(1024, -1, -32):
        front = abs(x - 512) < 210; pts.append((x, (118 + ((x // 32) % 2) * 22) if front else 175))
    g.polygon([(s(x), s(y)) for x, y in pts], fill=hair)
    ex, ey = 80, 238
    for k in (-1, 1):
        x = 512 + k * ex
        if expr == 'dazed':
            pts = []
            for i in range(70):
                a = i * 0.2; r = a * 3; pts.append((x + math.cos(a + swirl) * r, ey + math.sin(a + swirl) * r))
            L(pts, 7); continue
        if expr in ('laugh',):
            L([(x - 30, ey + 8), (x, ey - 16), (x + 30, ey + 8)], 10); continue
        op = 0 if blink >= 1 else (0.45 if blink > 0 else (0.55 if expr == 'squint' else 1))
        if op == 0: L([(x - 30, ey + 4), (x + 30, ey + 4)], 10); continue
        big = 1.35 if expr == 'shock' else 1.0; ry = 40 * big * op
        E(x, ey, 31 * big, max(ry, 6), fill=(255, 255, 255), out=INK, w=7)
        pr = 10 if expr == 'shock' else 14
        E(x + look * 12, ey + 6 * op, pr, min(ry * 0.6, 17), fill=(18, 13, 16))
        E(x + look * 12 - 5, ey - 3, 4, 4, fill=(255, 255, 255))
        if op < 1: L([(x - 32, ey - ry + 4), (x + 32, ey - ry + 4)], 8)
    # brows
    tilt = {'stern': 14, 'squint': 8, 'pained': -12, 'nervous': -12}.get(expr, 0)
    lift = {'shock': -30, 'smile': -6, 'grin': -8, 'laugh': -10}.get(expr, 0)
    for k in (-1, 1):
        x = 512 + k * ex; y = ey - 68 + lift
        L([(x - 32, y - k * tilt * 0.5 * -1), (x + 32, y + k * tilt * 0.5 * -1)], 10)
    if C.get('glasses'):
        gc = (58, 42, 18)
        for k in (-1, 1): E(512 + k * ex, ey, 56, 56, out=gc, w=9)
        L([(512 - 26, ey - 6), (512 + 26, ey - 6)], 8, gc)
    L([(512, ey + 42), (521, ey + 64), (507, ey + 68)], 7)
    if C.get('moustache'):
        mc = hx(C['moustache']); E(486, 324, 46, 17, fill=mc); E(538, 324, 46, 17, fill=mc)
    my = 346
    if expr in ('neutral',): L([(480, my), (544, my)])
    elif expr == 'stern': L([(476, my + 6), (512, my), (548, my + 6)])
    elif expr in ('smile', 'smile_closed'): L([(468, my - 8), (490, my + 8), (512, my + 13), (534, my + 8), (556, my - 8)])
    elif expr == 'grin':
        poly = [(458, my - 10)] + [(458 + i * 9, my - 10 + math.sin(i / 12 * math.pi) * 66) for i in range(13)] + [(566, my - 10)]
        g.polygon([(s(x), s(y)) for x, y in poly], fill=(90, 20, 32)); g.rectangle([s(470), s(my - 10), s(554), s(my + 4)], fill=(255, 255, 255)); g.line([(s(x), s(y)) for x, y in poly + [poly[0]]], fill=INK, width=s(7))
    elif expr == 'laugh':
        E(512, my + 10, 52, 40, fill=(90, 20, 32), out=INK, w=7); E(512, my + 30, 30, 15, fill=(224, 112, 128))
    elif expr == 'shock': E(512, my + 10, 24, 34, fill=(90, 20, 32), out=INK, w=7)
    elif expr in ('nervous', 'dazed'): L([(470, my), (486, my - 8), (502, my + 4), (518, my - 8), (534, my + 4), (550, my - 4)], 7)
    elif expr == 'pained': L([(474, my + 10), (494, my - 4), (530, my - 4), (550, my + 10)])
    elif expr == 'squint': L([(486, my), (540, my - 6)])
    else: L([(480, my), (544, my)])
    if expr == 'nervous':
        g.polygon([(s(640), s(150)), (s(622), s(200)), (s(640), s(212)), (s(658), s(200))], fill=(159, 212, 240), outline=INK)
    return im.resize((W, H), Image.LANCZOS)

def body(C):
    im = Image.new('RGB', (512, 256), hx(C['tunic'])); g = ImageDraw.Draw(im, 'RGBA')
    if C.get('vest'): g.rectangle([0, 0, 200, 256], fill=hx(C['vest'])); g.rectangle([312, 0, 512, 256], fill=hx(C['vest']))
    if C.get('collar'): g.ellipse([186, -40, 326, 40], fill=hx(C['collar']))
    if C.get('buttons'):
        for i in range(4): g.ellipse([247, 70 + i * 40, 265, 88 + i * 40], fill=hx(C['buttons']))
    if C.get('bow'):
        b = hx(C['bow']); g.polygon([(256, 40), (204, 18), (204, 62)], fill=b, outline=INK); g.polygon([(256, 40), (308, 18), (308, 62)], fill=b, outline=INK); g.ellipse([246, 30, 266, 50], fill=b, outline=INK)
    if C.get('chain'): g.arc([256, 90, 360, 170], 0, 180, fill=hx(C['chain']), width=6)
    if C.get('belt'): g.rectangle([0, 176, 512, 198], fill=hx(C['belt'])); g.rectangle([240, 172, 272, 202], fill=(224, 192, 96))
    g.rectangle([0, 238, 512, 256], fill=(0, 0, 0, 28))
    return im
