# props.py — 3D props + printed cards (PIL images on planes)
import bpy, math, os
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:          # Blender's own Python has no Pillow: use the card images shipped in cards/
    Image = ImageDraw = ImageFont = None
import lib
from lib import hexrgb

HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = os.path.join(HERE, 'cards'); os.makedirs(CARDS, exist_ok=True)
FONT = os.path.join(HERE, '..', 'fonts', 'NunitoBlack.ttf')
INK = (36, 23, 38)

def font(sz):
    try: return ImageFont.truetype(FONT, sz)
    except Exception: return ImageFont.load_default()

def text(g, xy, s, sz, fill, stroke=INK, sw=None):
    f = font(sz); g.text(xy, s, font=f, fill=fill, anchor='mm', stroke_width=sw if sw is not None else max(2, sz // 9), stroke_fill=stroke)

# ---------- printed cards ----------
def _cached(path):
    if not os.path.exists(path): raise FileNotFoundError(path + ' missing: build once where Pillow is installed, or restore cards/')
    return path

def card_poster(path):
    if Image is None: return _cached(path)
    im = Image.new('RGBA', (600, 800), (241, 226, 189, 255)); g = ImageDraw.Draw(im)
    for i in range(7): g.line([(40 + i * 85, 0), (30 + i * 87, 800)], fill=(224, 205, 160), width=3)
    g.rectangle([8, 8, 592, 792], outline=INK, width=10)
    text(g, (300, 110), 'BOUNTY', 104, (196, 48, 43))
    # rat icon
    g.ellipse([170, 220, 430, 380], fill=(138, 133, 128), outline=INK, width=8); g.polygon([(410, 270), (500, 305), (410, 340)], fill=(138, 133, 128), outline=INK)
    g.ellipse([380, 200, 440, 260], fill=(158, 153, 148), outline=INK, width=6); g.ellipse([450, 290, 470, 310], fill=INK)
    g.line([(175, 320), (90, 300), (60, 350)], fill=(231, 160, 160), width=12)
    text(g, (300, 530), '1¢', 190, (224, 173, 60)); text(g, (300, 690), 'PER RAT', 84, (42, 32, 48), stroke=(241, 226, 189))
    im.save(path); return path

def card_board(path, num, sub):
    if Image is None: return _cached(path)
    im = Image.new('RGBA', (700, 520), (106, 74, 46, 255)); g = ImageDraw.Draw(im)
    g.rectangle([30, 30, 670, 490], fill=(47, 74, 58)); g.rectangle([0, 0, 699, 519], outline=INK, width=10)
    text(g, (350, 220), num, 150 if len(num) <= 6 else 130, (244, 241, 230), stroke=(47, 74, 58), sw=2)
    text(g, (350, 400), sub, 64, (216, 230, 200), stroke=(47, 74, 58), sw=2)
    im.save(path); return path

def card_calendar(path, m='JUNE'):
    if Image is None: return _cached(path)
    im = Image.new('RGBA', (420, 500), (251, 246, 234, 255)); g = ImageDraw.Draw(im)
    g.rectangle([0, 0, 419, 120], fill=(196, 48, 43)); g.rectangle([0, 0, 419, 499], outline=INK, width=8)
    text(g, (210, 62), '1902', 72, (255, 255, 255), stroke=(122, 26, 24)); text(g, (210, 300), m, 120, (42, 32, 48), stroke=(251, 246, 234), sw=2)
    im.save(path); return path

def card_graph(path, k):
    if Image is None: return _cached(path)
    im = Image.new('RGBA', (600, 600), (246, 241, 228, 255)); g = ImageDraw.Draw(im)
    g.rectangle([0, 0, 599, 599], outline=INK, width=10); g.line([(70, 60), (70, 530), (550, 530)], fill=INK, width=8)
    text(g, (300, 50), 'RATS', 56, (42, 32, 48), stroke=(246, 241, 228), sw=1)
    n = max(2, int(30 * k)); pts = []
    for i in range(n):
        t = i / 29; pts.append((80 + t * 440, 500 - (t ** 1.8) * 400 - math.sin(t * 20) * 14 * (1 - t)))
    g.line(pts, fill=(196, 48, 43), width=14, joint='curve')
    if n > 3:
        e, d = pts[-1], pts[-2]; a = math.atan2(e[1] - d[1], e[0] - d[0])
        g.polygon([(e[0] + math.cos(a) * 36, e[1] + math.sin(a) * 36), (e[0] + math.cos(a + 2.4) * 30, e[1] + math.sin(a + 2.4) * 30), (e[0] + math.cos(a - 2.4) * 30, e[1] + math.sin(a - 2.4) * 30)], fill=(196, 48, 43))
    im.save(path); return path

def card_stamp(path):
    if Image is None: return _cached(path)
    im = Image.new('RGBA', (700, 260), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    g.rounded_rectangle([10, 10, 690, 250], radius=18, outline=(196, 48, 43), width=18)
    text(g, (350, 132), 'CANCELLED', 120, (196, 48, 43), stroke=(241, 226, 189), sw=3)
    im = im.rotate(12, expand=True, resample=Image.BICUBIC); im.save(path); return path

def card_label(path, s, col):
    if Image is None: return _cached(path)
    im = Image.new('RGBA', (520, 180), (0, 0, 0, 0)); g = ImageDraw.Draw(im); text(g, (260, 90), s, 120, col, sw=12); im.save(path); return path

def card_skull(path):
    if Image is None: return _cached(path)
    im = Image.new('RGBA', (400, 420), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    g.ellipse([60, 30, 340, 300], fill=(242, 238, 226), outline=INK, width=12); g.rounded_rectangle([130, 260, 270, 370], radius=20, fill=(242, 238, 226), outline=INK, width=12)
    for s in (-1, 1): g.ellipse([200 + s * 70 - 45, 120, 200 + s * 70 + 45, 220], fill=(42, 26, 36))
    g.polygon([(200, 230), (180, 270), (220, 270)], fill=(42, 26, 36))
    for i in range(3): g.line([(165 + i * 35, 300), (165 + i * 35, 365)], fill=INK, width=8)
    im.save(path); return path

def img_plane(name, path, height, loc, rot=(math.radians(90), 0, 0), c='Props', emit=0.0, seq_len=0):
    img = bpy.data.images.load(path, check_existing=True)
    if seq_len: img.source = 'SEQUENCE'
    w = height * img.size[0] / img.size[1]
    m = bpy.data.materials.new(name + 'm'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.links.new(t.outputs['Color'], b.inputs['Base Color']); nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    if seq_len: t.image_user.frame_duration = seq_len; t.image_user.frame_start = 1; t.image_user.use_auto_refresh = True
    b.inputs['Roughness'].default_value = 0.8
    if emit: nt.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    try: m.surface_render_method = 'DITHERED'
    except Exception: pass
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); o = bpy.context.active_object; o.name = name; o.scale = (w, height, 1); o.data.materials.append(m); lib._relink(o, c)
    o.visible_shadow = False
    return o, t

# ---------- 3D props ----------
def rat(name, tail=True, s=1.0, c='Props'):
    """low-poly toon rat (~0.32 m long at s=1). Root empty faces -Y (forward)."""
    root = bpy.data.objects.new(name, None); lib.link(root, c)
    fur = lib.mat_toon('ratfur', '#8a8580'); pink = lib.mat_toon('ratpink', '#e7a0a0'); eye = lib.mat_toon('rateye', '#120d10', shade=1.0)
    def ch(o): o.parent = root; return o
    b = ch(lib.sphere(name + 'b', 0.1 * s, (0, 0, 0.075 * s), fur, c, seg=16, scale=(0.75, 1.25, 0.72))); lib.add_outline(b, 0.006 * s)
    h = ch(lib.sphere(name + 'h', 0.055 * s, (0, -0.13 * s, 0.085 * s), fur, c, seg=14, scale=(0.85, 1.4, 0.85))); lib.add_outline(h, 0.005 * s)
    for sd in (-1, 1):
        e = ch(lib.sphere(name + 'ear', 0.03 * s, (sd * 0.04 * s, -0.11 * s, 0.135 * s), pink, c, seg=10, scale=(1, 0.4, 1))); lib.add_outline(e, 0.004 * s)
        ch(lib.sphere(name + 'eye', 0.011 * s, (sd * 0.032 * s, -0.17 * s, 0.1 * s), eye, c, seg=8))
    ch(lib.sphere(name + 'nose', 0.012 * s, (0, -0.205 * s, 0.085 * s), pink, c, seg=8))
    for (x, y) in [(-0.05, -0.06), (0.05, -0.06), (-0.05, 0.07), (0.05, 0.07)]: ch(lib.sphere(name + 'leg', 0.018 * s, (x * s, y * s, 0.02 * s), pink, c, seg=8, scale=(1, 1.4, 0.8)))
    tl = None
    if tail:
        cu = bpy.data.curves.new(name + 't', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.008 * s; sp = cu.splines.new('NURBS'); sp.points.add(3); sp.order_u = 3; sp.use_endpoint_u = True
        for i, p in enumerate([(0, 0.1, 0.07), (0.04, 0.2, 0.05), (-0.03, 0.29, 0.03), (0.02, 0.36, 0.06)]): sp.points[i].co = (p[0] * s, p[1] * s, p[2] * s, 1)
        tl = bpy.data.objects.new(name + 't', cu); lib.link(tl, c); tl.parent = root; cu.materials.append(pink)
    else:
        ch(lib.sphere(name + 'stub', 0.014 * s, (0, 0.1 * s, 0.07 * s), pink, c, seg=8))
    root['parts'] = True
    return root, tl

def coin(name, r=0.06, c='Props'):
    gold = lib.mat_basic('gold', '#e6b23a', 0.25, 1.0)
    o = lib.cyl(name, r, r * 0.18, (0, 0, 0), gold, c, verts=28, rot=(math.radians(90), 0, 0)); return o

def lantern(name, c='Props'):
    root = bpy.data.objects.new(name, None); lib.link(root, c)
    gl = lib.box(name + 'g', (0.12, 0.12, 0.17), (0, 0, -0.1), lib.mat_glow('lanternglow', '#ffd98a', 6), c); gl.parent = root
    for z in (-0.005, -0.195): t = lib.box(name + 'cap', (0.15, 0.15, 0.025), (0, 0, z), lib.mat_basic('iron', '#2a2d31', 0.45, 0.6), c); t.parent = root
    pl = lib.point((0, 0, -0.1), 70, '#ffcf80', 0.05, name + 'L'); pl.parent = root; lib._relink(pl, c)
    return root

def scissors(name, c='Props'):
    root = bpy.data.objects.new(name, None); lib.link(root, c); steel = lib.mat_basic('steel', '#cfd6de', 0.2, 1.0)
    blades = []
    for sd in (-1, 1):
        piv = bpy.data.objects.new(name + f'p{sd}', None); lib.link(piv, c); piv.parent = root
        b = lib.box(name + 'bl', (0.012, 0.13, 0.006), (0, -0.065, 0), steel, c); b.parent = piv
        r = lib.cyl(name + 'ring', 0.025, 0.008, (sd * 0.02, 0.045, 0), lib.mat_toon('ringred', '#c4302b'), c, verts=16); r.parent = piv
        blades.append(piv)
    return root, blades

def tray_tails(name, n=12, c='Props'):
    root = bpy.data.objects.new(name, None); lib.link(root, c)
    t = lib.box(name + 'tray', (0.55, 0.32, 0.05), (0, 0, 0.025), lib.mat_image('traywood', 'hardwood2_diffuse.jpg', 1.0, None, 0, 0.6, tint='#8a5a34'), c, bevel=0.01); t.parent = root
    pink = lib.mat_toon('ratpink', '#e7a0a0'); tails = []
    import random; rnd = random.Random(7)
    for i in range(n):
        cu = bpy.data.curves.new(name + f'tl{i}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.008; sp = cu.splines.new('NURBS'); sp.points.add(3); sp.order_u = 3; sp.use_endpoint_u = True
        x0 = rnd.uniform(-0.22, 0.12); y0 = rnd.uniform(-0.1, 0.1)
        for k, p in enumerate([(0, 0), (0.04, 0.03), (0.08, -0.02), (0.12, 0.02)]): sp.points[k].co = (x0 + p[0], y0 + p[1], 0.06 + k * 0.004 + i * 0.003, 1)
        o = bpy.data.objects.new(name + f'tl{i}', cu); lib.link(o, c); o.parent = root; cu.materials.append(pink); tails.append(o)
    return root, tails

def sack(name, c='Props'):
    o = lib.sphere(name, 0.28, (0, 0, 0.24), lib.mat_noise_plaster('sackm', '#b89464', '#9a7a50', scale=8, bump=0.4), c, scale=(1, 0.9, 0.95))
    d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.get('sacknoise') or bpy.data.textures.new('sacknoise', 'CLOUDS'); tx.noise_scale = 0.2; d.texture = tx; d.strength = 0.06
    tie = lib.cyl(name + 'tie', 0.07, 0.1, (0, 0, 0.5), lib.mat_noise_plaster('sackm', '#b89464', '#9a7a50'), c, verts=10, r2=0.03); tie.parent = o
    return o

def hen(name, c='Props'):
    root = bpy.data.objects.new(name, None); lib.link(root, c)
    w = lib.mat_toon('henwhite', '#f4efe6'); red = lib.mat_toon('henred', '#d23a32'); beak = lib.mat_toon('henbeak', '#f0a830'); straw = lib.mat_noise_plaster('nest', '#c89a52', '#8a6430', scale=12, bump=0.8)
    def ch(o, ol=0.008): o.parent = root; (lib.add_outline(o, ol) if ol else None); return o
    nest = ch(lib.cyl(name + 'nest', 0.42, 0.14, (0, 0, 0.07), straw, c, verts=24, r2=0.36), 0)
    for i in range(3): ch(lib.sphere(name + 'egg', 0.06, ((i - 1) * 0.14, -0.3, 0.13), lib.mat_toon('egg', '#fbf3e2'), c, seg=12, scale=(1, 1, 1.25)), 0.005)
    ch(lib.sphere(name + 'body', 0.3, (0, 0.02, 0.36), w, c, seg=20, scale=(1.0, 1.25, 0.85)))
    hd = ch(lib.sphere(name + 'head', 0.13, (0, -0.33, 0.62), w, c, seg=16))
    ch(lib.box(name + 'comb', (0.03, 0.14, 0.1), (0, -0.33, 0.77), red, c, bevel=0.02))
    b = ch(lib.cyl(name + 'beak', 0.04, 0.09, (0, -0.47, 0.6), beak, c, verts=10, r2=0.0, rot=(math.radians(90), 0, 0)), 0.004)
    ch(lib.sphere(name + 'wattle', 0.035, (0, -0.44, 0.52), red, c, seg=10, scale=(0.7, 0.7, 1.2)), 0.004)
    for sd in (-1, 1): ch(lib.sphere(name + 'eye', 0.018, (sd * 0.08, -0.42, 0.66), lib.mat_toon('rateye', '#120d10', shade=1.0), c, seg=8), 0)
    tail = ch(lib.sphere(name + 'tail', 0.15, (0, 0.38, 0.55), w, c, seg=12, scale=(0.4, 0.8, 1.1)))
    return root, hd

def plague_cloud(name, c='Props'):
    m = bpy.data.materials.new(name + 'm'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); pv = nt.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = hexrgb('#7fb05a'); pv.inputs['Density'].default_value = 3.0
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.2; n.inputs['Detail'].default_value = 6; nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    grd = nt.nodes.new('ShaderNodeTexGradient'); grd.gradient_type = 'SPHERICAL'; nt.links.new(tc.outputs['Object'], grd.inputs['Vector'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; nt.links.new(n.outputs['Fac'], mul.inputs[0]); nt.links.new(grd.outputs['Fac'], mul.inputs[1])
    cr = nt.nodes.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.12; cr.inputs['From Max'].default_value = 0.35; nt.links.new(mul.outputs[0], cr.inputs['Value'])
    dm = nt.nodes.new('ShaderNodeMath'); dm.operation = 'MULTIPLY'; dm.inputs[1].default_value = 3.5; nt.links.new(cr.outputs['Result'], dm.inputs[0]); nt.links.new(dm.outputs[0], pv.inputs['Density'])
    em = pv.inputs.get('Emission Strength');
    if em: em.default_value = 0.8; pv.inputs['Emission Color'].default_value = hexrgb('#9fd07a')
    nt.links.new(pv.outputs['Volume'], out.inputs['Volume'])
    o = lib.sphere(name, 1.0, (0, 0, 0), m, c, seg=16); o.visible_shadow = False
    return o
