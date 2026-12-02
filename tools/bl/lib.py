# lib.py — Blender building blocks for the Ricks-style pipeline (semi-real lit 3D world + toon characters)
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Euler

ASSETS = os.environ.get('TS_ASSETS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets'))
PH = os.environ.get('TS_PH', os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'ph')))
# Images the build asks for by their old names -> free Poly Haven (CC0) files from GET-ASSETS.bat.
# (The original wood texture came from a code sample with no clear licence, so the free version uses Poly Haven wood.)
SUBST = {'hardwood2_diffuse.jpg': ('textures', 'old_wood_floor', 'old_wood_floor_Diffuse.jpg'),
         'hardwood2_bump.jpg': ('textures', 'old_wood_floor', 'old_wood_floor_Rough.jpg')}

# average linear colour of the original texture, and the substitute's average luminance
RECOLOR = {'hardwood2_diffuse.jpg': ((0.7059, 0.4266, 0.2092), 0.0725)}


def asset(name):
    p = os.path.join(ASSETS, name)
    if os.path.isfile(p): return p
    if name in SUBST:
        q = os.path.join(PH, *SUBST[name])
        if os.path.isfile(q): return q
    sk = os.path.join(PH, 'skies', name)
    if os.path.isfile(sk): return sk
    raise FileNotFoundError(f'{name} not found in {ASSETS} or {PH} - run GET-ASSETS.bat first')

def hexrgb(h, a=1.0):
    h = h.lstrip('#'); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), a)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c

def link(ob, c='World'):
    coll(c).objects.link(ob); return ob

# ---------------- render setup ----------------
def setup_render(w=1080, h=1920, fps=30, samples=32, fast=False):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.fps = fps
    ee = sc.eevee
    ee.taa_render_samples = samples
    try:
        ee.use_raytracing = not fast
        ee.ray_tracing_options.resolution_scale = '2'
        ee.use_shadows = True
        ee.shadow_ray_count = 1; ee.shadow_step_count = 6
        ee.use_volumetric_shadows = True
        ee.volumetric_tile_size = '8'; ee.volumetric_samples = 48 if not fast else 24
        ee.volumetric_end = 80
        ee.fast_gi_method = 'GLOBAL_ILLUMINATION'
    except Exception as e:
        print('eevee opt', e)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Punchy'
    sc.view_settings.exposure = 0.0
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    # compositor: soft bloom (glare) + slight vignette via lens distortion off
    sc.use_nodes = True; nt = sc.node_tree; nt.nodes.clear()
    rl = nt.nodes.new('CompositorNodeRLayers'); comp = nt.nodes.new('CompositorNodeComposite')
    gl = nt.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.quality = 'MEDIUM'; gl.threshold = 0.9; gl.mix = -0.82; gl.size = 8
    nt.links.new(rl.outputs['Image'], gl.inputs['Image']); nt.links.new(gl.outputs['Image'], comp.inputs['Image'])
    return sc

def world_hdri(name, strength=1.0, rot=0.0, bg_strength=None, haze=0.0, haze_col='#ffffff'):
    wd = bpy.data.worlds.get('W') or bpy.data.worlds.new('W'); bpy.context.scene.world = wd
    wd.use_nodes = True; nt = wd.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = rot
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(asset(name), check_existing=True)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = strength
    nt.links.new(env.outputs['Color'], bg.inputs['Color']); nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    if haze > 0:
        vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = haze; vs.inputs['Color'].default_value = hexrgb(haze_col); vs.inputs['Anisotropy'].default_value = 0.6
        nt.links.new(vs.outputs['Volume'], out.inputs['Volume'])
    return wd

def world_sky(sun_el=40, sun_rot=130, strength=0.6, haze=0.0):
    wd = bpy.data.worlds.get('W') or bpy.data.worlds.new('W'); bpy.context.scene.world = wd
    wd.use_nodes = True; nt = wd.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(sun_el); sky.sun_rotation = math.radians(sun_rot); sky.sun_disc = False; sky.air_density = 1.2; sky.dust_density = 0.6; sky.ozone_density = 3.0
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = strength
    nt.links.new(sky.outputs['Color'], bg.inputs['Color']); nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    if haze > 0:
        vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = haze; vs.inputs['Anisotropy'].default_value = 0.6
        nt.links.new(vs.outputs['Volume'], out.inputs['Volume'])

def sun(el=45, az=130, energy=4.0, color='#fff3e0', angle=2.0, name='Sun'):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.color = hexrgb(color)[:3]; d.angle = math.radians(angle)
    try: d.use_shadow = True; d.shadow_jitter = False
    except Exception: pass
    o = bpy.data.objects.new(name, d); link(o, 'Lights')
    o.rotation_euler = Euler((math.radians(90 - el), 0, math.radians(az)), 'XYZ'); return o

def area(loc, rot, size=2, energy=200, color='#ffffff', name='Area'):
    d = bpy.data.lights.new(name, 'AREA'); d.size = size; d.energy = energy; d.color = hexrgb(color)[:3]
    o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = rot; link(o, 'Lights'); return o

def point(loc, energy=100, color='#ffd28a', radius=0.1, name='Pt'):
    d = bpy.data.lights.new(name, 'POINT'); d.energy = energy; d.color = hexrgb(color)[:3]; d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d); o.location = loc; link(o, 'Lights'); return o

# ---------------- materials ----------------
def _bsdf(m):
    nt = m.node_tree; return nt, nt.nodes.get('Principled BSDF')

def mat_basic(name, col, rough=0.6, metal=0.0, emit=None, emit_str=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, b = _bsdf(m)
    b.inputs['Base Color'].default_value = hexrgb(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = hexrgb(emit); b.inputs['Emission Strength'].default_value = emit_str
    return m

def _coord(nt, scale=1.0, use='Object'):
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs[use], mp.inputs['Vector']); return mp.outputs['Vector']

def mat_noise_plaster(name, c1, c2, scale=3.0, bump=0.15, rough=0.85):
    """painted plaster / stucco with dirt variation"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, b = _bsdf(m)
    v = _coord(nt, 1.0)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 8; n.inputs['Roughness'].default_value = 0.6
    nt.links.new(v, n.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = hexrgb(c2); cr.color_ramp.elements[1].color = hexrgb(c1); cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[1].position = 0.65
    nt.links.new(n.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = scale * 12; n2.inputs['Detail'].default_value = 4
    nt.links.new(v, n2.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; nt.links.new(n2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough
    return m

def mat_bricks(name, brick='#a45a3c', brick2='#8a4630', mortar='#cfc6b4', scale=2.5, bump=0.5, w=0.5, h=0.25, rough=0.8, mortar_size=0.02):
    """bricks / paving / tiles via Brick Texture"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, b = _bsdf(m)
    v = _coord(nt, 1.0)
    bt = nt.nodes.new('ShaderNodeTexBrick'); bt.inputs['Scale'].default_value = scale; bt.inputs['Mortar Size'].default_value = mortar_size
    bt.inputs['Brick Width'].default_value = w; bt.inputs['Row Height'].default_value = h; bt.inputs['Color1'].default_value = hexrgb(brick); bt.inputs['Color2'].default_value = hexrgb(brick2); bt.inputs['Mortar'].default_value = hexrgb(mortar)
    bt.offset = 0.5; bt.squash = 1.0
    nt.links.new(v, bt.inputs['Vector'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 40; n.inputs['Detail'].default_value = 6; nt.links.new(v, n.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 0.25
    nt.links.new(bt.outputs['Color'], mix.inputs['A']); nt.links.new(n.outputs['Color'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(bt.outputs['Fac'], inv.inputs[1])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; nt.links.new(inv.outputs[0], add.inputs[0]); mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.15; nt.links.new(n.outputs['Fac'], mul.inputs[0]); nt.links.new(mul.outputs[0], add.inputs[1])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; nt.links.new(add.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough
    return m

def mat_cobble(name, c1='#8d8a84', c2='#6f6a64', gap='#4a4540', scale=6.0, bump=0.8):
    """rounded cobblestones via Voronoi distance-to-edge"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, b = _bsdf(m)
    v = _coord(nt, 1.0)
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = scale; nt.links.new(v, vo.inputs['Vector'])
    vc = nt.nodes.new('ShaderNodeTexVoronoi'); vc.inputs['Scale'].default_value = scale; nt.links.new(v, vc.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = hexrgb(gap); cr.color_ramp.elements[1].color = (1, 1, 1, 1); cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[1].position = 0.12
    nt.links.new(vo.outputs['Distance'], cr.inputs['Fac'])
    cr2 = nt.nodes.new('ShaderNodeValToRGB'); cr2.color_ramp.elements[0].color = hexrgb(c2); cr2.color_ramp.elements[1].color = hexrgb(c1); nt.links.new(vc.outputs['Color'], cr2.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
    nt.links.new(cr2.outputs['Color'], mix.inputs['A']); nt.links.new(cr.outputs['Color'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    hm = nt.nodes.new('ShaderNodeMath'); hm.operation = 'POWER'; hm.inputs[1].default_value = 0.4; nt.links.new(vo.outputs['Distance'], hm.inputs[0])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.05; nt.links.new(hm.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.75
    return m

def mat_image(name, img, scale=1.0, bump_img=None, bump=0.3, rough=0.7, tint=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, b = _bsdf(m)
    v = _coord(nt, scale, 'UV')
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(asset(img), check_existing=True); nt.links.new(v, t.inputs['Vector'])
    col = t.outputs['Color']
    if img in RECOLOR and not os.path.exists(os.path.join(ASSETS, img)):
        # substitute texture: keep its grain (luminance), give it the original's average colour
        target, lum = RECOLOR[img]
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(col, bw.inputs['Color'])
        rc = nt.nodes.new('ShaderNodeMix'); rc.data_type = 'RGBA'; rc.blend_type = 'MULTIPLY'; rc.inputs['Factor'].default_value = 1
        rc.inputs['B'].default_value = (*(c / lum for c in target), 1.0); nt.links.new(bw.outputs['Val'], rc.inputs['A']); col = rc.outputs['Result']
    if tint:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1; mx.inputs['B'].default_value = hexrgb(tint)
        nt.links.new(col, mx.inputs['A']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    else: nt.links.new(col, b.inputs['Base Color'])
    if bump_img:
        t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = bpy.data.images.load(asset(bump_img), check_existing=True); t2.image.colorspace_settings.name = 'Non-Color'; nt.links.new(v, t2.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; nt.links.new(t2.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough
    return m

def mat_roof_tiles(name, c1='#b5502f', c2='#8f3a22', scale=4.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat_bricks(name, c1, c2, '#5a2a18', scale=scale, bump=0.9, w=0.35, h=0.25, mortar_size=0.015)
    return m

def mat_foliage(name, c1='#4f8a3a', c2='#2f5a24'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, b = _bsdf(m)
    v = _coord(nt, 1.0)
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 14; nt.links.new(v, vo.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = hexrgb(c2); cr.color_ramp.elements[1].color = hexrgb(c1); nt.links.new(vo.outputs['Distance'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.8; nt.links.new(vo.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.7
    try: b.inputs['Subsurface Weight'].default_value = 0.15; b.inputs['Subsurface Radius'].default_value = (0.2, 0.5, 0.1)
    except Exception: pass
    return m

def mat_water(name, col='#3d6a64'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat_basic(name, col, rough=0.08)
    nt, b = _bsdf(m); v = _coord(nt, 1.0)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 6; nt.links.new(v, n.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.2; nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def mat_glow(name, col, strength=8.0):
    return mat_basic(name, col, emit=col, emit_str=strength)

def mat_beam(name, col='#fff2d6', density=0.6):
    """volumetric light-beam material (box/cylinder volume)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = density; vs.inputs['Color'].default_value = hexrgb(col); vs.inputs['Anisotropy'].default_value = 0.5
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hexrgb(col); em.inputs['Strength'].default_value = 0.0
    nt.links.new(vs.outputs['Volume'], out.inputs['Volume'])
    return m

# ---------------- toon (characters) ----------------
def mat_toon(name, col, shade=0.62, img=None, rim=0.0):
    """cel shading: 2 bands from the diffuse light, plus optional image (face/body decal)"""
    m = bpy.data.materials.get(name)
    if m and not img: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse'); dif.inputs['Color'].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new('ShaderNodeShaderToRGB'); nt.links.new(dif.outputs['BSDF'], s2r.inputs['Shader'])
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(s2r.outputs['Color'], bw.inputs['Color'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'EASE'
    cr.color_ramp.elements[0].position = 0.10; cr.color_ramp.elements[0].color = (shade, shade, shade * 1.02, 1)
    cr.color_ramp.elements[1].position = 0.22; cr.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1)
    nt.links.new(bw.outputs['Val'], cr.inputs['Fac'])
    if img is not None:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Linear'; tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['UV'], t.inputs['Vector']); base = t.outputs['Color']
    else:
        rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = hexrgb(col); base = rgb.outputs[0]
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(base, mul.inputs['A']); nt.links.new(cr.outputs['Color'], mul.inputs['B'])
    # light the toon a touch from the ambient so shadow side keeps colour
    em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(mul.outputs['Result'], em.inputs['Color']); em.inputs['Strength'].default_value = 1.0
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    m['toon'] = True
    return m

def mat_ink(name='Ink', col='#241726'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hexrgb(col)
    gm = nt.nodes.new('ShaderNodeNewGeometry'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(gm.outputs['Backfacing'], mx.inputs['Fac']); nt.links.new(em.outputs['Emission'], mx.inputs[1]); nt.links.new(tr.outputs['BSDF'], mx.inputs[2])
    nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    m.use_backface_culling = False
    try: m.surface_render_method = 'DITHERED'
    except Exception: pass
    return m

def add_outline(ob, thickness=0.012):
    """inverted-hull ink outline"""
    ink = mat_ink()
    if ink.name not in [s.name for s in ob.data.materials if s]: ob.data.materials.append(ink)
    sm = ob.modifiers.new('Outline', 'SOLIDIFY'); sm.thickness = -thickness; sm.offset = 1.0; sm.use_flip_normals = True; sm.material_offset = len(ob.data.materials) - 1; sm.use_rim = False
    return sm

# ---------------- geometry helpers ----------------
def box(name, size, loc, mat=None, c='World', bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.active_object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2
    if mat: o.data.materials.append(mat)
    _relink(o, c); smooth_auto(o); return o

def cyl(name, r, h, loc, mat=None, c='World', verts=24, rot=(0, 0, 0), r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=loc, rotation=rot)
    else: bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, vertices=verts, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if mat: o.data.materials.append(mat)
    _relink(o, c); smooth_auto(o); return o

def sphere(name, r, loc, mat=None, c='World', seg=24, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2, location=loc); o = bpy.context.active_object; o.name = name; o.scale = scale
    if mat: o.data.materials.append(mat)
    bpy.ops.object.shade_smooth(); _relink(o, c); return o

def plane(name, size, loc, mat=None, c='World', rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); o = bpy.context.active_object; o.name = name; o.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(scale=True)
    if mat: o.data.materials.append(mat)
    _relink(o, c); return o

def _relink(o, c):
    for cc in list(o.users_collection): cc.objects.unlink(o)
    coll(c).objects.link(o)

def smooth_auto(o):
    try:
        bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    except Exception:
        pass

def uv_cube(o, scale=1.0):
    bpy.context.view_layer.objects.active = o
    for ob in bpy.context.selected_objects: ob.select_set(False)
    o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.cube_project(cube_size=scale); bpy.ops.object.mode_set(mode='OBJECT')

def camera(name='Cam', lens=35, dof=None, fstop=2.8):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
    cd.clip_start = 0.05; cd.clip_end = 800
    if dof: cd.dof.use_dof = True; cd.dof.focus_distance = dof; cd.dof.aperture_fstop = fstop
    o = bpy.data.objects.new(name, cd); link(o, 'Cams'); bpy.context.scene.camera = o; return o

def look_at(o, target, roll=0.0):
    d = Vector(target) - o.location; q = d.to_track_quat('-Z', 'Y'); o.rotation_euler = q.to_euler()
    if roll: o.rotation_euler.rotate_axis('Z', math.radians(roll))

def vfov_to_lens(vfov_deg):
    return 18.0 / math.tan(math.radians(vfov_deg) / 2)

def cloud_layer(height=140, size=1600, cover=0.45, scale=0.004, col='#ffffff', strength=1.6, name='Clouds'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.0 / 1.0; n.inputs['Detail'].default_value = 10; n.inputs['Roughness'].default_value = 0.62
    mp.inputs['Scale'].default_value = (size * scale, size * scale, size * scale)
    nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = cover; cr.color_ramp.elements[1].position = cover + 0.18
    cr.color_ramp.elements[0].color = (0, 0, 0, 1); cr.color_ramp.elements[1].color = (1, 1, 1, 1); nt.links.new(n.outputs['Fac'], cr.inputs['Fac'])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hexrgb(col); em.inputs['Strength'].default_value = strength
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(cr.outputs['Color'], mx.inputs['Fac']); nt.links.new(tr.outputs['BSDF'], mx.inputs[1]); nt.links.new(em.outputs['Emission'], mx.inputs[2]); nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    m.use_backface_culling = False
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, height)); o = bpy.context.active_object; o.name = name; o.data.materials.append(m)
    o.visible_shadow = False
    _relink(o, 'Sky'); return o, m
