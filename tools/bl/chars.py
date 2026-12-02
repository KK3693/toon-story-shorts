# chars.py — 3D toon characters for Blender, keyframed per frame (bake). Our own cast designs.
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
import lib
from lib import hexrgb

CAST = {
    'benji': dict(skin='#c68a5c', tunic='#f39a2c', hair='#2a1c15', glasses=True, visor='#22b573', bow='#e03a48', vest='#de7a1e', buttons='#7a4a1a'),
    'boss': dict(skin='#f1c9a5', tunic='#4a5490', hair='#9aa0a8', moustache='#9aa0a8', stout=1.12, tophat='#3a2f4a', band='#b8323a', chain='#e0ad3c', buttons='#c9b27a'),
    'clerk': dict(skin='#8d5a3b', tunic='#4f7fb8', hair='#1b1411', sleeve=True, buttons='#2a3a5a'),
    'cop': dict(skin='#f0c8a2', tunic='#2b3f6b', hair='#3a2a1a', cap='#22325a', belt='#1a1a1a', buttons='#e0c060'),
    'madame': dict(skin='#f6d7c0', tunic='#b58ac8', hair='#7a4a2a', dress=True, bun=True, collar='#f4ecf8'),
    'hunterA': dict(skin='#c48d62', tunic='#6d7f4a', hair='#1d1612', conical='#d8c58e'),
    'hunterB': dict(skin='#b9805a', tunic='#8a5d3b', hair='#211a15', conical='#cdb98a', stout=1.1),
    'hunterC': dict(skin='#d09a70', tunic='#3f6a6f', hair='#18120e'),
    'farmer': dict(skin='#bf875c', tunic='#5d6e8a', hair='#1b1411', conical='#d8c58e'),
}
HH, HW, TORSO, LEG, ARM = 0.46, 0.49, 0.48, 0.58, 0.22
LIMB = '#3a2a48'   # coloured dark (aubergine), never pure black (reference: non-ink p5 ~0.23)

def T(v):  # three-style local (x right, y up, z forward) -> blender (x, -z, y)
    return Vector((v[0], -v[2], v[1]))

POSE = {
    'hang': lambda s: (s * 0.05, -0.42, 0.03), 'point': lambda s: (s * 0.42, 0.02, 0.16), 'up': lambda s: (s * 0.12, 0.41, 0.04), 'lift': lambda s: (s * 0.08, 0.24, 0.24),
    'reach': lambda s: (s * 0.12, 0.0, 0.42), 'hip': lambda s: (s * 0.02, -0.26, -0.02), 'belly': lambda s: (-s * 0.12, -0.28, 0.22), 'temple': lambda s: (-s * 0.02, 0.33, 0.14),
    'cheek': lambda s: (-s * 0.07, 0.24, 0.2), 'thumb': lambda s: (s * 0.24, 0.02, 0.22), 'cross': lambda s: (-s * 0.16, -0.18, 0.2), 'wave': lambda s: (s * 0.3, 0.36, 0.06),
    'carry': lambda s: (s * 0.02, -0.06, 0.32),
    'hold': lambda s: (s * 0.02, 0.1, 0.3), 'snip': lambda s: (-s * 0.34, 0.04, 0.27), 'pinch': lambda s: (-s * 0.3, -0.12, 0.3),
}

def _lathe(name, C, st):
    w = 0.21 * st; Ht = TORSO * (1.25 if C.get('dress') else 1.0)
    prof = []
    for i in range(25):
        a = -math.pi / 2 + math.pi * i / 24; t = (math.sin(a) + 1) / 2; y = t * Ht
        r = w * max(0.0, math.cos(a)) ** 0.75 * (1 + 0.16 * (0.55 - t))
        if C.get('dress'): r *= 1 + max(0, 0.45 - t) * 1.1
        prof.append((max(0.004, r), y))
    seg = 32; me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for (r, y) in prof:
        ring = []
        for k in range(seg):
            ph = 2 * math.pi * k / seg; ring.append(bm.verts.new((r * math.sin(ph), -r * math.cos(ph), y)))  # k=0 -> front (-Y)
        rings.append(ring)
    uvl = bm.loops.layers.uv.new()
    for i in range(len(rings) - 1):
        for k in range(seg):
            a, b, c, d = rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]
            f = bm.faces.new((a, b, c, d))
            us = [k / seg, (k + 1) / seg, (k + 1) / seg, k / seg]; vs = [i / 24, i / 24, (i + 1) / 24, (i + 1) / 24]
            for lp, u, v in zip(f.loops, us, vs): lp[uvl].uv = (u + 0.5, v)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me

def _head_uv(o):
    me = o.data; uv = me.uv_layers[0] if me.uv_layers else me.uv_layers.new()
    for poly in me.polygons:
        us = []
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co; n = v.normalized()
            u = math.atan2(n.x, -n.y) / (2 * math.pi) + 0.5; vv = 1 - math.acos(max(-1, min(1, n.z))) / math.pi
            us.append([u, vv])
        # fix seam wrap
        if max(x[0] for x in us) - min(x[0] for x in us) > 0.5:
            for x in us:
                if x[0] < 0.5: x[0] += 1.0
        for li, x in zip(poly.loop_indices, us): uv.data[li].uv = x

class Char:
    def __init__(self, key, inst='', facedir=None):
        self.key = key; C = CAST[key]; self.C = C; st = C.get('stout', 1.0); self.st = st; nm = key + inst; self.nm = nm
        c = 'Chars'
        self.root = bpy.data.objects.new(nm + '_root', None); lib.link(self.root, c)
        self.hips = bpy.data.objects.new(nm + '_hips', None); lib.link(self.hips, c); self.hips.parent = self.root
        # torso
        body_img_path = os.path.join(facedir, f'body_{key}.png')
        if not os.path.exists(body_img_path):
            from faces import body as paint_body; paint_body(C).save(body_img_path)
        bimg = bpy.data.images.load(body_img_path, check_existing=True)
        self.torso = bpy.data.objects.new(nm + '_torso', _lathe(nm + '_torso', C, st)); lib.link(self.torso, c); self.torso.parent = self.hips
        self.torso.location = (0, 0, -0.12 if C.get('dress') else 0)
        self.torso.data.materials.append(lib.mat_toon(nm + '_bodymat', C['tunic'], img=bimg)); lib.add_outline(self.torso, 0.011)
        # head
        self.neck = bpy.data.objects.new(nm + '_neck', None); lib.link(self.neck, c); self.neck.parent = self.hips; self.neck.location = (0, 0, TORSO * 0.92)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=24); h = bpy.context.active_object; h.name = nm + '_head'; bpy.ops.object.shade_smooth()
        lib._relink(h, c); h.parent = self.neck; h.scale = (HW / 2, HW / 2 * 0.96, HH / 2); h.location = (0, 0, HH * 0.46)
        _head_uv(h)
        # face as an image sequence: frame_offset picks the expression
        self.facedir = facedir; self.face_keys = []
        self.face_img = None
        self.headmat = lib.mat_toon(nm + '_headmat', C['skin'], img=bpy.data.images.new(nm + '_tmp', 4, 4))
        h.data.materials.append(self.headmat); lib.add_outline(h, 0.012); self.head = h
        self.acc = []
        acc_col = C.get('visor') or C.get('tophat') or C.get('cap') or C.get('conical') or '#333333'
        am = lib.mat_toon(nm + '_acc', acc_col)
        def A(o): lib._relink(o, c); o.parent = self.neck; lib.add_outline(o, 0.008); self.acc.append(o); return o
        if C.get('visor'):
            br = lib.cyl(nm + '_brim', 0.17, 0.022, (0, 0, 0), am, c, verts=32); br.scale = (1.1, 0.85, 1); br.location = (0, -0.17, HH * 0.8); br.rotation_euler = (math.radians(-12), 0, 0); A(br)
            bd = lib.cyl(nm + '_band', HW / 2 * 1.015, 0.07, (0, 0, 0), am, c, verts=32); bd.location = (0, 0, HH * 0.8); A(bd)
        if C.get('tophat'):
            br = lib.cyl(nm + '_brim', 0.28, 0.028, (0, 0, 0), am, c, verts=32); br.location = (0, 0, HH * 0.92); A(br)
            cr = lib.cyl(nm + '_crown', 0.17, 0.32, (0, 0, 0), am, c, verts=32, r2=0.18); cr.location = (0, 0, HH * 0.92 + 0.17); A(cr)
            bn = lib.cyl(nm + '_hband', 0.185, 0.06, (0, 0, 0), lib.mat_toon(nm + '_hb', C['band']), c, verts=32); bn.location = (0, 0, HH * 0.92 + 0.06); A(bn)
        if C.get('cap'):
            cr = lib.cyl(nm + '_cap', 0.24, 0.12, (0, 0, 0), am, c, verts=32, r2=0.2); cr.location = (0, 0, HH * 0.9); A(cr)
            br = lib.cyl(nm + '_cbrim', 0.16, 0.02, (0, 0, 0), lib.mat_toon(nm + '_cb', '#111111'), c, verts=32); br.scale = (1, 1.3, 1); br.location = (0, -0.13, HH * 0.84); A(br)
        if C.get('conical'):
            ht = lib.cyl(nm + '_hat', 0.42, 0.2, (0, 0, 0), am, c, verts=40, r2=0.0); ht.location = (0, 0, HH * 0.98); A(ht)
        if C.get('bun'):
            bn = lib.sphere(nm + '_bun', 0.09, (0, 0.17, HH * 0.82), lib.mat_toon(nm + '_bunm', C['hair']), c); A(bn)
        # limbs: NURBS curves with bevel (already ink-dark, no outline needed)
        lm = lib.mat_toon('limb', LIMB, shade=0.8); sl = lib.mat_toon(nm + '_sleeve', C['tunic']) if C.get('sleeve') else lm
        def limb(name, r, mat):
            cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
            sp = cu.splines.new('NURBS'); sp.points.add(2); sp.order_u = 3; sp.use_endpoint_u = True
            o = bpy.data.objects.new(name, cu); lib.link(o, c); o.parent = self.root; cu.materials.append(mat); return o
        self.arm = {s: limb(f'{nm}_arm{s}', 0.024 if not C.get('sleeve') else 0.04, sl) for s in (1, -1)}
        self.leg = {s: limb(f'{nm}_leg{s}', 0.027, lm) for s in (1, -1)}
        self.hand = {s: lib.sphere(f'{nm}_hand{s}', 0.036, (0, 0, 0), lm, c, seg=12) for s in (1, -1)}
        self.foot = {s: lib.sphere(f'{nm}_foot{s}', 1.0, (0, 0, 0), lm, c, seg=12, scale=(0.05, 0.085, 0.037)) for s in (1, -1)}
        for s in (1, -1): self.hand[s].parent = self.root; self.foot[s].parent = self.root
        if C.get('dress'):
            for s in (1, -1): pass
        # contact shadow is real (shadows on); nothing else
        self.visible_keys = []

    def set_faces(self, keys):
        """keys: list of (expr, blink, look, swirl). Builds one atlas image (packable) and a keyed UV offset picks the face."""
        self.face_keys = list(keys); n = len(self.face_keys); cols = int(math.ceil(math.sqrt(n * 2) / 2)) or 1
        cols = max(1, min(4, cols)); rows = int(math.ceil(n / cols)); fw, fh = 512, 256
        p = os.path.join(self.facedir, f'atlas_{self.nm}.png')
        try:
            from PIL import Image
            from faces import face as paint_face
        except ImportError:      # Blender's Python: reuse the shipped atlas (same pixels the painter makes)
            Image = None
            if not os.path.exists(p): raise FileNotFoundError(p + ' missing: build once where Pillow is installed')
        if Image is not None:
            atlas = Image.new('RGB', (cols * fw, rows * fh), (0, 0, 0))
            for i, k in enumerate(self.face_keys):
                im = paint_face(self.C, *k).resize((fw, fh), Image.LANCZOS); atlas.paste(im, ((i % cols) * fw, (i // cols) * fh))
            atlas.save(p)
        img = bpy.data.images.load(p, check_existing=False)
        nt = self.headmat.node_tree; tn = [x for x in nt.nodes if x.type == 'TEX_IMAGE'][0]; tn.image = img; tn.extension = 'EXTEND'
        uvn = [x for x in nt.nodes if x.type == 'TEX_COORD'][0]
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; cmb = nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(uvn.outputs['UV'], sep.inputs[0]); nt.links.new(sep.outputs[0], fr.inputs[0]); nt.links.new(fr.outputs[0], cmb.inputs[0]); nt.links.new(sep.outputs[1], cmb.inputs[1])
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / cols, 1 / rows, 1)
        nt.links.new(cmb.outputs[0], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tn.inputs['Vector'])
        self.face_map = mp; self.cols, self.rows = cols, rows

    def _face_offset(self, i):
        c = i % self.cols; r = i // self.cols
        return (c / self.cols, (self.rows - 1 - r) / self.rows, 0)

    def show(self, vis, f):
        for o in [self.root, self.hips, self.torso, self.neck, self.head] + self.acc + list(self.arm.values()) + list(self.leg.values()) + list(self.hand.values()) + list(self.foot.values()):
            o.hide_render = not vis; o.keyframe_insert('hide_render', frame=f)
            o.hide_viewport = not vis

    def pose(self, f, o):
        """o: dict in three-style world coords: x,y,z (y up), yaw, expr, blink, look, L, R, walk, stride, bob, lean, headTilt, headTurn, nod, swirl"""
        C = self.C; st = self.st
        self.root.location = T((o['x'], o.get('y', 0), o['z'])); self.root.rotation_euler = (0, 0, o.get('yaw', 0.0))
        bob = o.get('bob', 0.0); lean = o.get('lean', 0.0); walking = o.get('walk') is not None; p = o.get('walk') or 0.0; stride = o.get('stride', 0.34)
        if walking:
            c = abs(math.cos(math.pi * p)); bob += -0.05 * (1 - c); lean += 2 + 4 * (1 - c)
        self.hips.location = (0, 0, LEG + bob); self.hips.rotation_euler = (-math.radians(lean), math.radians(o.get('sway', 0)), 0)
        self.neck.rotation_euler = (-math.radians(o.get('nod', 0)), -math.radians(o.get('headTilt', 0)), math.radians(o.get('headTurn', 0)))
        for ob in (self.root, self.hips, self.neck): ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_euler', frame=f)
        # face: choose sequence index
        k = (o.get('expr', 'neutral'), o.get('blink', 0), round(o.get('look', 0.0), 1), round(o.get('swirl', 0.0), 1))
        if k in self.face_keys:
            loc = self.face_map.inputs['Location']; loc.default_value = self._face_offset(self.face_keys.index(k)); loc.keyframe_insert('default_value', frame=f)
        a = math.radians(lean)
        def rot(v):  # lean around hips (three-local)
            y = v[1] - LEG - bob; z = v[2]; return (v[0], LEG + bob + y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a))
        # legs (planted)
        for s in (1, -1):
            fz = fy = 0.0
            if walking:
                ph = (p + (0 if s > 0 else 1)) % 2
                if ph < 1: fz = stride * (0.5 - ph)
                else: t = ph - 1; fz = stride * (t - 0.5); fy = math.sin(math.pi * t) * 0.09
            hip = Vector((s * 0.08 * st, LEG + bob, 0)); foot = Vector((s * 0.1 * st, 0.035 + fy, fz))
            d = (foot - hip).length; l = LEG / 2 + 0.02; h = math.sqrt(max(0, l * l - (d / 2) ** 2))
            dr = (foot - hip).normalized(); fwd = Vector((0, 0, 1)); pole = (fwd - dr * dr.dot(fwd)).normalized(); knee = (hip + foot) / 2 + pole * h
            pts = [hip, knee, foot]
            for i, pt in enumerate(pts):
                bp = self.leg[s].data.splines[0].points[i]; bp.co = (*T(pt), 1.0); bp.keyframe_insert('co', frame=f)
            self.foot[s].location = T((foot.x, foot.y - 0.005, foot.z + 0.04)); self.foot[s].keyframe_insert('location', frame=f)
            if C.get('dress'): self.leg[s].hide_render = False
        # arms (2-bone IK)
        for s in (1, -1):
            name = (o.get('R') if s > 0 else o.get('L')) or 'hang'
            sh = Vector((s * 0.19 * st, LEG + bob + TORSO * 0.78, 0.0))
            swing = math.sin(math.pi * (p + (1 if s > 0 else 0))) * 0.12 if (walking and name == 'hang') else 0.0
            tg = POSE.get(name, POSE['hang'])(s); target = sh + Vector((tg[0], tg[1], tg[2] + swing))
            d = min((target - sh).length, ARM * 2 - 0.005); dr = (target - sh).normalized(); hand = sh + dr * d
            h = math.sqrt(max(0, ARM * ARM - (d / 2) ** 2)); pole = Vector((s, -0.6, -0.4)).normalized(); pole = (pole - dr * pole.dot(dr)).normalized()
            elbow = (sh + hand) / 2 + pole * h
            pts = [Vector(rot(v)) for v in (sh, elbow, hand)]
            for i, pt in enumerate(pts):
                bp = self.arm[s].data.splines[0].points[i]; bp.co = (*T(pt), 1.0); bp.keyframe_insert('co', frame=f)
            self.hand[s].location = T(pts[2]); self.hand[s].keyframe_insert('location', frame=f)
        self.last_hand = {s: self.root.matrix_world @ self.hand[s].location for s in (1, -1)}

def hand_world(ch, s, o):
    """world (three-style) position of a hand for prop placement, recomputed analytically"""
    st = ch.st; bob = o.get('bob', 0.0); lean = o.get('lean', 0.0); walking = o.get('walk') is not None; p = o.get('walk') or 0.0
    if walking: c = abs(math.cos(math.pi * p)); bob += -0.05 * (1 - c); lean += 2 + 4 * (1 - c)
    name = (o.get('R') if s > 0 else o.get('L')) or 'hang'
    sh = Vector((s * 0.19 * st, LEG + bob + TORSO * 0.78, 0.0)); tg = POSE.get(name, POSE['hang'])(s); target = sh + Vector(tg)
    d = min((target - sh).length, ARM * 2 - 0.005); hand = sh + (target - sh).normalized() * d
    a = math.radians(lean); y = hand.y - LEG - bob; z = hand.z; hl = Vector((hand.x, LEG + bob + y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)))
    yaw = o.get('yaw', 0.0); cx, sx = math.cos(yaw), math.sin(yaw)
    wx = o['x'] + hl.x * cx + hl.z * sx; wz = o['z'] - hl.x * sx + hl.z * cx
    return (wx, o.get('y', 0) + hl.y, wz)
