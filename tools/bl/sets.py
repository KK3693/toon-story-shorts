# sets.py — semi-realistic 3D sets (three-style coords: x right, y up, z toward camera; converted to Blender)
import bpy, math, random
from mathutils import Vector
import lib
from lib import hexrgb

def P(x, y, z): return (x, -z, y)
def S(sx, sy, sz): return (sx, sz, sy)

def M():
    return dict(
        cobble=lib.mat_cobble('cobble', '#a39c90', '#857e74', '#5e5850', scale=7.0, bump=0.5),
        slab=lib.mat_bricks('slab', '#b9b2a6', '#a8a196', '#8a847a', scale=1.4, bump=0.35, w=0.5, h=0.5, mortar_size=0.01),
        curb=lib.mat_noise_plaster('curb', '#a8a39a', '#8e8980', scale=6, bump=0.3),
        ochre=lib.mat_noise_plaster('ochre', '#e8b85a', '#c9963e', scale=1.6, bump=0.12),
        ochre2=lib.mat_noise_plaster('ochre2', '#ee9a7c', '#d07a5c', scale=1.4, bump=0.12),
        cream=lib.mat_noise_plaster('cream', '#b4d4ea', '#93b8d2', scale=1.5, bump=0.12),
        white=lib.mat_noise_plaster('whitetrim', '#f6f1e6', '#e2dccd', scale=4, bump=0.05),
        roof=lib.mat_roof_tiles('roof', '#c0583a', '#9a4028', scale=5),
        shutter=lib.mat_bricks('shutter', '#3f8a5a', '#367a4e', '#244e34', scale=6, bump=0.3, w=3.0, h=0.08, mortar_size=0.04, rough=0.6),
        glass=lib.mat_basic('glass', '#22303c', rough=0.12),
        iron=lib.mat_basic('iron', '#2a2d31', rough=0.45, metal=0.6),
        wood=lib.mat_image('wood', 'hardwood2_diffuse.jpg', 1.0, 'hardwood2_bump.jpg', 0.3, 0.6),
        trunk=lib.mat_noise_plaster('trunk', '#6a4a32', '#4a3222', scale=8, bump=0.6),
        leaf=lib.mat_foliage('leaf', '#5fae42', '#2f6e2a'),
        lampglass=lib.mat_glow('lampglass', '#fff2c8', 3.0),
        awnR=lib.mat_bricks('awnR', '#d8453c', '#d8453c', '#f4ecd8', scale=1.0, bump=0.05, w=0.25, h=4.0, mortar_size=0.12, rough=0.7),
        awnG=lib.mat_bricks('awnG', '#3f8a5a', '#3f8a5a', '#f4ecd8', scale=1.0, bump=0.05, w=0.25, h=4.0, mortar_size=0.12, rough=0.7),
        barrel=lib.mat_bricks('barrel', '#8a5a32', '#7a4e2a', '#5a3a1e', scale=3, bump=0.3, w=0.12, h=3.0, mortar_size=0.02),
        crate=lib.mat_bricks('crate', '#b08050', '#a07444', '#6a4a2a', scale=2, bump=0.4, w=4.0, h=0.18, mortar_size=0.02),
        fruitR=lib.mat_basic('fruitR', '#d8453c', 0.4), fruitY=lib.mat_basic('fruitY', '#f0c040', 0.4), fruitG=lib.mat_basic('fruitG', '#7ab040', 0.4),
        brick=lib.mat_bricks('brick', '#9a5238', '#86442e', '#bdb2a0', scale=3.0, bump=0.6),
    )

def villa(Mt, x, z, face, w=11, h=7.5, d=9, mat='ochre', seed=0, c='Set'):
    rnd = random.Random(seed)
    root = bpy.data.objects.new(f'villa{seed}', None); lib.link(root, c); root.location = P(x, 0.2, z); root.rotation_euler = (0, 0, face)
    def ch(o): o.parent = root; return o
    body = ch(lib.box('vb', S(w, h, d), P(0, h / 2, 0), Mt[mat], c)); lib.uv_cube(body)
    ch(lib.box('cornice', S(w + 0.5, 0.35, d + 0.5), P(0, 3.6, 0), Mt['white'], c, bevel=0.05))
    ch(lib.box('cornice2', S(w + 0.7, 0.4, d + 0.7), P(0, h, 0), Mt['white'], c, bevel=0.05))
    rf = ch(lib.cyl('roof', math.hypot(w, d) / 2 + 0.7, 2.6, P(0, h + 1.5, 0), Mt['roof'], c, verts=4, r2=0.01)); rf.rotation_euler = (0, 0, math.pi / 4); rf.scale = (w / math.hypot(w, d) * 1.414, d / math.hypot(w, d) * 1.414, 1)
    for fl in (0, 1):
        for i in range(3):
            wx = (i - 1) * w * 0.3; wy = 1.85 + fl * 3.4
            if fl == 0 and i == 1:
                ch(lib.box('door', S(1.5, 2.7, 0.15), P(wx, 1.35, d / 2 + 0.02), Mt['shutter'], c)); ch(lib.box('doorfr', S(1.8, 2.95, 0.12), P(wx, 1.45, d / 2 + 0.0), Mt['white'], c)); continue
            ch(lib.box('win', S(1.1, 1.8, 0.1), P(wx, wy, d / 2 + 0.01), Mt['glass'], c))
            ch(lib.box('winfr', S(1.45, 2.15, 0.08), P(wx, wy, d / 2 - 0.01), Mt['white'], c))
            for sd in (-1, 1):
                sh = ch(lib.box('shut', S(0.6, 1.95, 0.06), P(wx + sd * 0.98, wy, d / 2 + 0.08), Mt['shutter'], c)); sh.rotation_euler = (0, 0, sd * math.radians(rnd.uniform(5, 35)))
            ch(lib.box('sill', S(1.6, 0.1, 0.25), P(wx, wy - 1.1, d / 2 + 0.1), Mt['white'], c))
    ch(lib.box('balc', S(w * 0.5, 0.18, 1.2), P(0, 3.85, d / 2 + 0.6), Mt['white'], c, bevel=0.03))
    for i in range(-6, 7): ch(lib.cyl('rail', 0.025, 0.9, P(i * w * 0.04, 4.35, d / 2 + 1.15), Mt['iron'], c, verts=8))
    ch(lib.box('railtop', S(w * 0.5, 0.05, 0.05), P(0, 4.8, d / 2 + 1.15), Mt['iron'], c))
    return root

def tree(Mt, x, z, s=1.0, seed=0, c='Set'):
    rnd = random.Random(seed)
    lib.cyl('trunk', 0.18 * s, 4.4 * s, P(x, 2.2 * s, z), Mt['trunk'], c, verts=10, r2=0.13 * s)
    for k in range(7):
        a = rnd.uniform(0, 6.28); r = rnd.uniform(0.4, 1.4) * s
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rnd.uniform(1.0, 1.7) * s, location=P(x + math.cos(a) * r, rnd.uniform(4.2, 5.6) * s, z + math.sin(a) * r))
        o = bpy.context.active_object; lib._relink(o, c); o.data.materials.append(Mt['leaf']); bpy.ops.object.shade_smooth()
        dm = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.get('leafnoise') or bpy.data.textures.new('leafnoise', 'CLOUDS'); tx.noise_scale = 0.35; dm.texture = tx; dm.strength = 0.35 * s

def lamp_post(Mt, x, z, c='Set'):
    lib.cyl('lp', 0.07, 3.6, P(x, 2.0, z), Mt['iron'], c, verts=10, r2=0.05)
    lib.cyl('lpb', 0.18, 0.3, P(x, 0.35, z), Mt['iron'], c, verts=10)
    lib.box('lpg', S(0.34, 0.42, 0.34), P(x, 4.0, z), Mt['lampglass'], c)
    r = lib.cyl('lpr', 0.3, 0.25, P(x, 4.33, z), Mt['iron'], c, verts=4, r2=0.02); r.rotation_euler = (0, 0, math.pi / 4)

def stall(Mt, x, z, rot, awn='awnR', seed=0):
    c = 'Set'; rnd = random.Random(seed)
    root = bpy.data.objects.new('stall', None); lib.link(root, c); root.location = P(x, 0.2, z); root.rotation_euler = (0, 0, rot)
    def ch(o): o.parent = root; return o
    t = ch(lib.box('table', S(2.6, 0.9, 1.2), P(0, 0.45, 0), Mt['wood'], c, bevel=0.02)); lib.uv_cube(t)
    for sx in (-1.2, 1.2):
        for sz in (-0.5, 0.5): ch(lib.cyl('post', 0.04, 2.2, P(sx, 1.1, sz), Mt['wood'], c, verts=8))
    a = ch(lib.box('awn', S(2.9, 0.05, 1.8), P(0, 2.25, 0.15), Mt[awn], c)); a.rotation_euler = (math.radians(10), 0, 0)
    fr = ['fruitR', 'fruitY', 'fruitG']
    for i in range(18): ch(lib.sphere('fruit', 0.09, P(-1.05 + (i % 9) * 0.26, 0.98, -0.3 + (i // 9) * 0.35 + rnd.uniform(-0.03, 0.03)), Mt[fr[i % 3]], c, seg=10))
    for i in range(2): ch(lib.cyl('basket', 0.28, 0.4, P(-0.7 + i * 1.4, 0.2, 0.85), Mt['crate'], c, verts=14, r2=0.24))
    return root

def barrel(Mt, x, z):
    lib.cyl('barrel', 0.3, 0.8, P(x, 0.6, z), Mt['barrel'], 'Set', verts=16)

def crate(Mt, x, y, z, s=0.6, r=0.0):
    o = lib.box('crate', S(s, s, s), P(x, y + s / 2, z), Mt['crate'], 'Set', bevel=0.01); o.rotation_euler = (0, 0, r); lib.uv_cube(o)

def proto(name, build):
    col = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(col)
    build(name)
    bpy.context.scene.collection.children.unlink(col)
    return col

def inst(col, x, y, z, rot=0.0, s=1.0, c='Set'):
    o = bpy.data.objects.new(col.name + '_i', None); o.instance_type = 'COLLECTION'; o.instance_collection = col
    o.location = P(x, y, z); o.rotation_euler = (0, 0, rot); o.scale = (s, s, s); lib.link(o, c); return o

def street(Mt, extra_rows=False):
    c = 'Set'
    lib.plane('road', (220, 10), P(0, 0, 0), Mt['cobble'], c)
    for sd in (-1, 1):
        lib.box('walk', S(220, 0.2, 4), P(0, 0.1, sd * 7), Mt['slab'], c)
        lib.box('curb', S(220, 0.22, 0.3), P(0, 0.11, sd * 5.1), Mt['curb'], c, bevel=0.03)
    lib.plane('ground', (600, 600), P(0, -0.05, 0), lib.mat_foliage('lawn', '#7fbc4e', '#5aa03c'), c)
    lib.cyl('manhole', 0.55, 0.04, P(2, 0.02, 1.6), Mt['iron'], c, verts=32)
    V = [proto(f'pv{i}', (lambda nm, i=i: villa(Mt, 0, 0, 0, 11, [7.0, 7.6, 7.4, 6.9][i], 9, ['ochre', 'ochre2', 'cream', 'ochre'][i], seed=100 + i, c=nm))) for i in range(4)]
    Tp = [proto(f'pt{i}', (lambda nm, i=i: tree(Mt, 0, 0, 1.0, seed=10 + i, c=nm))) for i in range(3)]
    Lp = proto('plamp', lambda nm: lamp_post(Mt, 0, 0, c=nm))
    for i in range(-6, 7):
        inst(V[i % 4], i * 15, 0.2, -15.5, 0); inst(V[(i + 2) % 4], i * 15 + 6, 0.2, 15.5, math.pi)
    if extra_rows:
        for row, zc in enumerate((-33, 33)):
            for i in range(-6, 7):
                inst(V[(i + row) % 4], i * 15 + row * 7, 0.2, zc, 0 if zc < 0 else math.pi)
                inst(Tp[(i + row) % 3], i * 15 + 4, 0, zc + (8 if zc < 0 else -8), s=1.0)
    for i in range(-8, 9):
        inst(Tp[i % 3], i * 9 + 3, 0, -8.2, rot=i * 0.7, s=0.9 + ((i * 7) % 3) * 0.08); inst(Tp[(i + 1) % 3], i * 9 - 1, 0, 8.2, rot=i * 1.3, s=0.95)
    for i in range(-6, 7): inst(Lp, i * 12 + 6, 0, -5.6); inst(Lp, i * 12, 0, 5.6)
    stall(Mt, 3.2, -7.6, 0, 'awnR', 1); stall(Mt, -10.5, -7.6, 0, 'awnG', 2); stall(Mt, 9.5, -7.6, 0, 'awnG', 3); stall(Mt, -2, 7.6, math.pi, 'awnG', 4)
    for (x, z) in [(5.6, -6.2), (6.2, -6.6), (-7.4, 6.4), (14.5, -6.4)]: barrel(Mt, x, z)
    crate(Mt, 6.8, 0.2, -6.3); crate(Mt, 7.5, 0.2, -6.6, 0.5, 0.4); crate(Mt, 6.95, 0.8, -6.3, 0.45, 0.8)

TX, BX, OX, VX, SX = 400, 800, 1200, -500, 1600

def arch(name, r, length, mat, center, c='Set', seg=28):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for i in range(2):
        x = -length / 2 + i * length; ring = []
        for k in range(seg + 1):
            a = math.pi * k / seg; ring.append(bm.verts.new((x, r * math.cos(a), r * math.sin(a))))
        rings.append(ring)
    for k in range(seg): bm.faces.new((rings[0][k], rings[0][k + 1], rings[1][k + 1], rings[1][k]))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); lib.link(o, c); o.location = center
    for p in me.polygons: p.use_smooth = True
    o.data.materials.append(mat); lib.uv_cube(o, 1.0); return o

def volume_box(name, size, loc, density=0.02, col='#ffffff', c='Set'):
    m = lib.mat_beam(name + 'm', col, density)
    o = lib.box(name, size, loc, m, c); o.visible_shadow = False; return o

def tunnel(Mt):
    c = 'Set'
    br = lib.mat_bricks('sewerbrick', '#7a5a46', '#6a4c3a', '#4a4038', scale=3.0, bump=0.7)
    dk = lib.mat_bricks('sewerdark', '#4e5248', '#44483f', '#2e302a', scale=3.0, bump=0.6)
    arch('arch', 2.4, 120, br, P(TX, 1.0, 0), c)
    for sd in (-1, 1):
        lib.box('wall', S(120, 1.2, 0.3), P(TX, 0.4, sd * 2.35), br, c)
        w = lib.box('walk', S(120, 0.2, 1.3), P(TX, -0.1, sd * 1.5), dk, c); lib.uv_cube(w)
        p1 = lib.cyl('pipe', 0.12, 120, P(TX, 1.6, sd * 2.05), Mt['iron'], c, verts=16, rot=(0, math.pi / 2, 0))
        p2 = lib.cyl('pipe2', 0.07, 120, P(TX, 1.95, sd * 1.99), lib.mat_basic('brass', '#c99a3a', 0.35, 0.8), c, verts=12, rot=(0, math.pi / 2, 0))
    lib.plane('water', (120, 1.7), P(TX, -0.5, 0), lib.mat_water('sewerwater', '#3d5a4a'), c)
    for i in range(-4, 5):
        x = TX + i * 8 + 3
        lib.box('grate', S(0.9, 0.08, 0.9), P(x, 3.38, 0), Mt['iron'], c)
        d = bpy.data.lights.new('grateSpot', 'SPOT'); d.energy = 600; d.spot_size = math.radians(22); d.color = lib.hexrgb('#d8ecff')[:3]; d.shadow_soft_size = 0.1
        o = bpy.data.objects.new('grateSpot', d); o.location = P(x, 5.5, 0); o.rotation_euler = (0, 0, 0); lib.link(o, 'Lights_tunnel')
    volume_box('tunnelhaze', S(120, 3.6, 4.6), P(TX, 1.5, 0), 0.035, '#cfe4ef')
    for i in range(10):
        x = TX - 20 + i * 4.3; z = (1 if i % 2 else -1) * 1.45
        if i % 3 == 0: crate(Mt, x, 0.0, z, 0.5, i)
        else: lib.sphere('rock', 0.16 + (i % 3) * 0.05, P(x, 0.1, z), Mt['curb'], c, seg=8)
    for k in range(8): lib.box('rung', S(0.5, 0.05, 0.05), P(TX + 6.6, 0.3 + k * 0.38, -2.15), Mt['iron'], c)

def bath(Mt):
    c = 'Set'
    wt = lib.mat_bricks('wtile', '#f2f2ee', '#e8e8e2', '#b8b8b0', scale=6, bump=0.2, w=0.5, h=0.5, mortar_size=0.03, rough=0.25)
    bt = lib.mat_bricks('btile', '#4a7fb0', '#3f6f9e', '#d8dde2', scale=6, bump=0.2, w=0.5, h=0.5, mortar_size=0.03, rough=0.25)
    ft = lib.mat_bricks('ftile', '#e6e2d8', '#3a3a3a', '#a8a49a', scale=4, bump=0.15, w=0.5, h=0.5, mortar_size=0.02, rough=0.3)
    f = lib.box('floor', S(6, 0.1, 6), P(BX, -0.05, 0), ft, c); lib.uv_cube(f)
    for (sz, loc) in [(S(6, 1.3, 0.1), P(BX, 0.65, -3)), (S(0.1, 1.3, 6), P(BX - 3, 0.65, 0)), (S(0.1, 1.3, 6), P(BX + 3, 0.65, 0))]:
        o = lib.box('wainscot', sz, loc, bt, c); lib.uv_cube(o)
    for (sz, loc) in [(S(6, 2.4, 0.1), P(BX, 2.5, -3)), (S(0.1, 2.4, 6), P(BX - 3, 2.5, 0)), (S(0.1, 2.4, 6), P(BX + 3, 2.5, 0))]:
        o = lib.box('wall', sz, loc, wt, c); lib.uv_cube(o)
    lib.box('ceil', S(6, 0.1, 6), P(BX, 3.7, 0), Mt['white'], c)
    porc = lib.mat_basic('porcelain', '#f6f6f2', 0.15)
    prof = [(0.0, 0.0), (0.18, 0.0), (0.2, 0.08), (0.17, 0.2), (0.22, 0.33), (0.3, 0.42), (0.31, 0.46), (0.25, 0.46), (0.2, 0.38), (0.0, 0.34)]
    bpy.ops.mesh.primitive_circle_add(vertices=4)  # placeholder to get context
    bpy.ops.object.delete()
    import bmesh
    me = bpy.data.meshes.new('loo'); bm = bmesh.new(); rings = []
    for (r, y) in prof:
        ring = [bm.verts.new((r * math.cos(2 * math.pi * k / 32) * 1.0, r * math.sin(2 * math.pi * k / 32) * 1.25, y)) for k in range(32)]; rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(32): bm.faces.new((rings[i][k], rings[i][(k + 1) % 32], rings[i + 1][(k + 1) % 32], rings[i + 1][k]))
    bm.to_mesh(me); bm.free(); loo = bpy.data.objects.new('loo', me); lib.link(loo, c); loo.location = P(BX - 0.4, 0, -2.25); loo.data.materials.append(porc)
    for p in me.polygons: p.use_smooth = True
    seat = lib.cyl('seat', 0.31, 0.04, P(BX - 0.4, 0.47, -2.25), Mt['wood'], c, verts=32); seat.scale = (1, 1.25, 1)
    lid = lib.box('lid', S(0.6, 0.6, 0.04), P(BX - 0.4, 0.78, -2.62), Mt['wood'], c, bevel=0.02); lid.rotation_euler = (math.radians(-80), 0, 0)
    lib.plane('loowater', (0.4, 0.5), P(BX - 0.4, 0.36, -2.25), lib.mat_water('loow', '#9ab8c0'), c)
    lib.box('tank', S(0.7, 0.4, 0.25), P(BX - 0.4, 2.3, -2.82), porc, c, bevel=0.04)
    lib.cyl('pipe', 0.03, 1.4, P(BX - 0.4, 1.55, -2.78), lib.mat_basic('brass', '#c99a3a', 0.35, 0.8), c, verts=10)
    lib.cyl('chain', 0.006, 0.9, P(BX - 0.15, 1.85, -2.72), Mt['iron'], c, verts=6); lib.sphere('pull', 0.04, P(BX - 0.15, 1.38, -2.72), Mt['wood'], c, seg=10)
    lib.cyl('sinkped', 0.1, 0.8, P(BX + 1.3, 0.4, -2.6), porc, c, verts=16, r2=0.14); lib.cyl('sinkbowl', 0.32, 0.18, P(BX + 1.3, 0.89, -2.6), porc, c, verts=24, r2=0.22)
    lib.box('mirror', S(0.7, 0.9, 0.04), P(BX + 1.3, 1.65, -2.95), lib.mat_basic('mirror', '#cfd8e0', 0.02, 1.0), c)
    lib.box('mirrorfr', S(0.8, 1.0, 0.03), P(BX + 1.3, 1.65, -2.97), lib.mat_basic('brass', '#c99a3a', 0.35, 0.8), c)
    lib.box('rug', S(1.4, 0.02, 0.9), P(BX + 0.4, 0.01, -0.9), lib.mat_bricks('rug', '#9a3a3a', '#8a3030', '#d8b060', scale=3, bump=0.1, w=1.0, h=0.1, mortar_size=0.05), c)
    win = lib.box('bwin', S(1.2, 1.4, 0.06), P(BX + 1.6, 2.5, -2.94), lib.mat_glow('skywin', '#e8f4ff', 2.5), c)
    area(P(BX + 1.6, 2.5, -2.6), (math.radians(90), 0, 0), 1.2, 120, '#fff4e0', 'bathwin')

def area(loc, rot, size, energy, color, name):
    o = lib.area(loc, rot, size, energy, color, name); return o

def office(Mt):
    c = 'Set'
    pl = lib.mat_noise_plaster('offwall', '#f2e2c4', '#dcc8a2', scale=1.2, bump=0.08)
    f = lib.plane('offfloor', (10, 8), P(OX, 0, 0), Mt['wood'], c); f.data.uv_layers.new(); lib.uv_cube(f, 1.2)
    for (sz, loc) in [(S(10, 4, 0.12), P(OX, 2, -4)), (S(0.12, 4, 8), P(OX - 5, 2, 0)), (S(0.12, 4, 8), P(OX + 5, 2, 0))]:
        o = lib.box('owall', sz, loc, pl, c); lib.uv_cube(o)
    o = lib.box('wainscot', S(10, 1.1, 0.14), P(OX, 0.55, -3.95), Mt['wood'], c); lib.uv_cube(o)
    lib.box('ceil', S(10, 0.1, 8), P(OX, 4.0, 0), Mt['white'], c)
    lib.box('owin', S(1.6, 2.0, 0.06), P(OX + 3.3, 2.3, -3.93), lib.mat_glow('offskywin', '#eaf4ff', 2.2), c)
    lib.box('owinfr', S(1.85, 2.25, 0.05), P(OX + 3.3, 2.3, -3.96), Mt['white'], c)
    for k in range(7): lib.box('blind', S(1.6, 0.05, 0.08), P(OX + 3.3, 1.45 + k * 0.28, -3.88), Mt['white'], c)
    d = bpy.data.lights.new('offsun', 'SPOT'); d.energy = 2500; d.spot_size = math.radians(30); d.color = lib.hexrgb('#ffe2b0')[:3]; d.shadow_soft_size = 0.05
    o = bpy.data.objects.new('offsun', d); o.location = P(OX + 4.6, 4.0, -6.5); lib.link(o, 'Lights_office')
    lib.look_at(o, P(OX + 1.0, 0.0, 0.5))
    volume_box('offhaze', S(10, 4, 8), P(OX, 2, 0), 0.03, '#fff0d8')
    top = lib.box('desktop', S(3.2, 0.1, 1.4), P(OX, 0.95, 0), Mt['wood'], c, bevel=0.02); lib.uv_cube(top)
    db = lib.box('deskbody', S(3.0, 0.88, 1.3), P(OX, 0.45, 0), lib.mat_image('deskwood', 'hardwood2_diffuse.jpg', 1.0, 'hardwood2_bump.jpg', 0.3, 0.5, tint='#a07050'), c); lib.uv_cube(db)
    cab = lib.mat_basic('cabinet', '#5a6a5a', 0.45, 0.3)
    for i in range(2):
        lib.box('cab', S(0.7, 1.5, 0.6), P(OX - 4.4 + i * 0.75, 0.75, -3.5), cab, c, bevel=0.02)
        for k in range(3): lib.box('handle', S(0.3, 0.04, 0.03), P(OX - 4.4 + i * 0.75, 0.35 + k * 0.45, -3.19), lib.mat_basic('brass', '#c99a3a', 0.35, 0.8), c)
    for k in range(3):
        lib.box('shelf', S(2.2, 0.06, 0.5), P(OX - 3.6, 0.8 + k * 0.7, -3.7), Mt['wood'], c)
        for i in range(9): lib.box('book', S(0.18, 0.4, 0.3), P(OX - 4.5 + i * 0.22, 0.8 + k * 0.7 + 0.23, -3.7), lib.mat_basic(f'book{i%4}', ['#8a2a2a', '#2a5a3a', '#3a3a6a', '#b88a3a'][i % 4], 0.6), c)
    for i in range(5): lib.box('paper', S(0.32, 0.03 * (2 + i % 3), 0.24), P(OX - 1.1 + (i % 3) * 0.12, 1.02, 0.35 - i * 0.05), lib.mat_basic('paper', '#f4f0e4', 0.8), c)
    chair = lib.box('chair', S(0.6, 0.08, 0.6), P(OX, 0.55, -1.2), Mt['wood'], c); lib.box('chairback', S(0.6, 0.8, 0.08), P(OX, 0.95, -1.48), Mt['wood'], c)
    lib.box('orug', S(3, 0.02, 2), P(OX, 0.005, 1.8), lib.mat_bricks('orug', '#8a2a2a', '#7a2424', '#d8b060', scale=2, bump=0.1, w=1.0, h=0.1, mortar_size=0.05), c)
    lib.cyl('fanrod', 0.03, 0.3, P(OX, 3.85, 0.4), Mt['iron'], c, verts=8)
    fan = bpy.data.objects.new('fan', None); lib.link(fan, c); fan.location = P(OX, 3.7, 0.4)
    for k in range(4):
        bl = lib.box('blade', S(0.9, 0.02, 0.16), P(0, 0, 0), Mt['wood'], c); bl.parent = fan; bl.location = (math.cos(k * math.pi / 2) * 0.45, math.sin(k * math.pi / 2) * 0.45, 0); bl.rotation_euler = (0, 0, k * math.pi / 2)
    for i in range(4): lib.sphere('sack', 0.3, P(OX - 3.3 + i * 0.5, 0.25, -2.6 + (i % 2) * 0.3), lib.mat_noise_plaster('sackm', '#b89464', '#9a7a50', scale=8, bump=0.4), c, scale=(1, 1, 0.85))
    pt = lib.point(P(OX, 3.3, 0), 150, '#ffe2b0', 0.3, 'offlamp'); lib._relink(pt, 'Lights_office')
    return fan

def village(Mt):
    c = 'Set'
    dirt = lib.mat_noise_plaster('dirt', '#8a7050', '#6a5438', scale=2, bump=0.4, rough=0.95)
    lib.plane('vground', (160, 160), P(VX, 0, 0), dirt, c)
    paddy = lib.mat_foliage('paddy', '#8ab84a', '#5a8a2a')
    for i in range(10): lib.box('paddy', S(14, 0.15, 9), P(VX - 30 + (i % 5) * 15, 0.05, 14 + (i // 5) * 10), paddy, c)
    bam = lib.mat_bricks('bamboo', '#b8a860', '#a89850', '#6a6030', scale=2, bump=0.4, w=4.0, h=0.25, mortar_size=0.03)
    straw = lib.mat_noise_plaster('straw', '#d8b860', '#b8963e', scale=10, bump=0.8)
    for (x, z) in [(-3, -2), (3, -2), (-3, 2), (3, 2)]: lib.cyl('post', 0.1, 3, P(VX + x, 1.5, z), bam, c, verts=10)
    r = lib.cyl('thatch', 5.2, 2.2, P(VX, 4.0, 0), straw, c, verts=4, r2=0.05); r.rotation_euler = (0, 0, math.pi / 4); r.scale = (1.15, 0.85, 1)
    for i in range(9): lib.cyl('wallpole', 0.06, 2.6, P(VX - 3 + i * 0.75, 1.3, -2.05), bam, c, verts=8)
    for i in range(8): crate(Mt, VX - 3.2 + (i % 4) * 0.65, (i // 4) * 0.6, 1.4 + (i % 2) * 0.1, 0.6, (i % 3) * 0.2)
    for i in range(5): crate(Mt, VX + 3.0 + (i % 3) * 0.65, (i // 3) * 0.6, -0.2, 0.6, i * 0.3)
    for (x, z) in [(-6, -3), (-7.5, 1), (7, -4), (8, 2.5)]: lib.cyl('hay', 1.1, 1.8, P(VX + x, 0.9, z), straw, c, verts=16, r2=0.05)
    for i in range(26): lib.cyl('fence', 0.05, 1.1, P(VX - 12 + i, 0.55, 5.2), bam, c, verts=6)
    rnd = random.Random(5)
    for k, (x, z) in enumerate([(-14, -8), (12, -10), (-22, 4), (20, 2)]):
        lib.box('hut', S(4.5, 2.4, 3.5), P(VX + x, 1.2, z), Mt['cream' if k % 2 else 'ochre2'], c)
        rr = lib.cyl('hutroof', 3.8, 2, P(VX + x, 3.4, z), straw, c, verts=4, r2=0.05); rr.rotation_euler = (0, 0, math.pi / 4)
    for i in range(16):
        x = VX + rnd.uniform(-40, 40); z = -14 - rnd.uniform(0, 30); h = rnd.uniform(5, 8)
        lib.cyl('palm', 0.15, h, P(x, h / 2, z), Mt['trunk'], c, verts=8, r2=0.1)
        for k in range(6):
            a = k * 1.05; fr = lib.sphere('frond', 1.0, P(x + math.cos(a) * 1.3, h, z + math.sin(a) * 1.3), Mt['leaf'], c, seg=10, scale=(1.6, 0.35, 0.12)); fr.rotation_euler = (math.radians(rnd.uniform(-20, 20)), 0, -a)

def stage():
    c = 'Set'
    m = lib.mat_basic('stagecyc', '#4fb0aa', 0.9)
    f = lib.plane('stagefloor', (40, 40), P(SX, 0, 0), m, c)
    bpy.ops.mesh.primitive_cylinder_add(radius=14, depth=30, vertices=64, location=P(SX, 14, 0)); o = bpy.context.active_object; o.name = 'cyc'; lib._relink(o, c); o.data.materials.append(m)
    bpy.ops.object.shade_smooth(); o.visible_shadow = False      # the cyc must not shadow the stage (its caps blocked the sun)
    key = lib.area(P(SX + 1.5, 5.5, 4.0), (math.radians(50), 0, math.radians(-15)), 4.0, 1100, '#ffffff', 'stagekey'); lib._relink(key, 'Lights_stage')
    return m
