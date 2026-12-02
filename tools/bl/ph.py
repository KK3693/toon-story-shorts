"""ph.py - the photo-real upgrade layer (the look of the final EP01).

What it does to any episode built with sets.py / chars.py / props.py:
  1. upgrade_materials(): swaps the procedural set materials for Poly Haven photo textures
     (colour + normal + roughness, box-projected in world space, through the scene's Haze group),
     with the same scale, normal strength and colour tint the final used.
  2. load_model() / place(): imports a Poly Haven glTF prop once into a hidden PH_<id> collection
     and places instances of it (collection-instance empties: cheap, many copies).
  3. sky_hdris(): adds four real HDRI skies (day, golden, dusk, night) behind the procedural sky
     and lets each shot pick one with keyframes, so the light arc keeps real clouds and colour.
  4. finish(): softer glare (0.10, final value) and hides the procedural cloud layer.

All assets are CC0 from polyhaven.com, downloaded by GET-ASSETS.bat into assets/ph/.
Values below were read out of the final EP01 file (ep01v5.blend), not guessed.
"""
import bpy, os, math

# procedural material name made by sets.py/props.py -> (new name, Poly Haven texture id, scale, normal, tint, tint amount)
# tint = multiply colour (linear RGB) applied over the photo texture; None = photo colour as is.
LOOK = {
    'cobble':     ('ph_cobble',   'cobblestone_01',         0.625, 0.8, None, 0),
    'curb':       ('ph_curb',     'brushed_concrete',       0.667, 0.4, None, 0),
    'dirt':       ('ph_dirt',     'brown_mud',              0.4,   0.8, None, 0),
    'lawn':       ('ph_lawn',     'aerial_grass_rock',      0.333, 0.6, (0.342, 0.631, 0.117), 0.5),
    'roof':       ('ph_roof',     'clay_roof_tiles',        0.625, 0.9, None, 0),
    'slab':       ('ph_slab',     'brick_pavement',         0.714, 0.6, None, 0),
    'wood':       ('ph_wood',     'old_wood_floor',         0.667, 0.5, None, 0),
    'whitetrim':  ('ph_white',    'white_stucco',           0.5,   0.3, None, 0),
    'shutter':    ('ph_shutter',  'blue_painted_planks',    1.0,   0.5, (0.078, 0.352, 0.162), 0.8),
    'ochre':      ('ph_ochre',    'beige_wall_001',         0.4,   0.5, (0.888, 0.527, 0.117), 0.85),
    'ochre2':     ('ph_coral',    'white_stucco',           0.4,   0.5, (0.871, 0.352, 0.216), 0.9),
    'cream':      ('ph_blue',     'blue_plaster_weathered', 0.4,   0.5, None, 0),
    'offwall':    ('ph_offwall',  'beige_wall_002',         0.5,   0.4, (0.922, 0.791, 0.565), 0.5),
    'ftile':      ('ph_btfloor',  'blue_floor_tiles_01',    0.833, 0.5, None, 0),
    'sewerbrick': ('ph_sewbrick', 'brick_wall_001',         0.625, 1.0, (0.254, 0.323, 0.254), 0.45),
    'sewerdark':  ('ph_sewconc',  'brushed_concrete',       0.667, 0.7, (0.144, 0.175, 0.133), 0.6),
}

# sky presets: (HDRI file, world node that switches it on)
SKIES = {'day': 'aristea_wreck_puresky', 'golden': 'belfast_sunset', 'dusk': 'aarfontein_dusk', 'night': 'blue_lagoon_night'}


def asset_root():
    """assets/ph next to the project root (two folders above this file's tools/bl)."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(here, '..', '..', 'assets', 'ph'))


def _img(path, noncolor):
    if not os.path.isfile(path):
        raise FileNotFoundError(f'missing Poly Haven file {path} - run GET-ASSETS.bat first')
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor:
        im.colorspace_settings.name = 'Non-Color'
    return im


def ph_material(name, tex_id, scale, normal, tint=None, tint_amount=0.0, root=None):
    """Photo-texture material: world-space box projection, colour/normal/rough, optional tint, Haze group."""
    root = root or asset_root()
    d = os.path.join(root, 'textures', tex_id)
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(geo.outputs['Position'], mp.inputs['Vector'])
    texs = {}
    for key, suffix, nc in (('col', 'Diffuse', False), ('nor', 'nor_gl', True), ('rough', 'Rough', True)):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(os.path.join(d, f'{tex_id}_{suffix}.jpg'), nc)
        t.projection = 'BOX'; t.projection_blend = 0.25
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); texs[key] = t
    col = texs['col'].outputs['Color']
    if tint:
        mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'
        mix.inputs['Fac'].default_value = tint_amount; mix.inputs['Color2'].default_value = (*tint, 1.0)
        nt.links.new(col, mix.inputs['Color1']); col = mix.outputs['Color']
    nt.links.new(col, bsdf.inputs['Base Color'])
    nt.links.new(texs['rough'].outputs['Color'], bsdf.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = normal
    nt.links.new(texs['nor'].outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    haze = bpy.data.node_groups.get('Haze')
    if haze:   # sets.py makes the distance-haze group; keep it so photo materials fade into the air like the rest
        g = nt.nodes.new('ShaderNodeGroup'); g.node_tree = haze
        nt.links.new(bsdf.outputs['BSDF'], g.inputs[0]); nt.links.new(g.outputs[0], out.inputs['Surface'])
    else:
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


def upgrade_materials(root=None, look=LOOK):
    """Swap every procedural set material listed in LOOK on every object. Returns {old: count}."""
    made, count = {}, {}
    for old, (new, tex, sc, nor, tint, amt) in look.items():
        if old not in bpy.data.materials:
            continue
        made[old] = ph_material(new, tex, sc, nor, tint, amt, root)
    for o in bpy.data.objects:
        for s in o.material_slots:
            if s.material and s.material.name in made:
                count[s.material.name] = count.get(s.material.name, 0) + 1
                s.material = made[s.material.name]
    return count


def load_model(asset_id, root=None):
    """Import a Poly Haven glTF prop once into a hidden collection PH_<id>; returns the collection."""
    cname = f'PH_{asset_id}'
    if cname in bpy.data.collections:
        return bpy.data.collections[cname]
    root = root or asset_root()
    path = os.path.join(root, 'models', asset_id, f'{asset_id}.gltf')
    if not os.path.isfile(path):
        raise FileNotFoundError(f'missing Poly Haven model {path} - run GET-ASSETS.bat first')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    col = bpy.data.collections.new(cname)          # not linked to the scene: only its instances render
    for o in new:
        if o.type == 'EMPTY' and not o.children:
            bpy.data.objects.remove(o); continue
        mw = o.matrix_world.copy()
        for c in list(o.users_collection):
            c.objects.unlink(o)
        o.parent = None; o.matrix_world = mw
        if o.type == 'MESH':
            col.objects.link(o)
    for o in [o for o in new if o.name in bpy.data.objects and o.type == 'EMPTY']:
        bpy.data.objects.remove(o)
    return col


def place(asset_id, loc, rot_z=0.0, scale=1.0, into='Set', name=None, root=None):
    """One instance of a Poly Haven prop. loc in metres (Blender coordinates), rot_z in radians."""
    col = load_model(asset_id, root)
    e = bpy.data.objects.new(name or f'{asset_id}_i', None)
    e.instance_type = 'COLLECTION'; e.instance_collection = col
    e.location = loc; e.rotation_euler = (0, 0, rot_z); e.scale = (scale, scale, scale)
    target = bpy.data.collections.get(into) or bpy.context.scene.collection
    target.objects.link(e)
    return e


def swap_instances(old_collection, asset_id, root=None):
    """Point every instance of a procedural prop collection (e.g. 'plamp') at a Poly Haven model instead."""
    col = load_model(asset_id, root); n = 0
    for o in bpy.data.objects:
        if o.instance_type == 'COLLECTION' and o.instance_collection and o.instance_collection.name == old_collection:
            o.instance_collection = col; n += 1
    return n


def sky_hdris(keys, strength_keys=None, root=None):
    """Add the four HDRI skies behind the world's sky/flat mix.
    keys: {frame: 'day'|'golden'|'dusk'|'night'}  (constant keys, one per shot start)
    strength_keys: {frame: background strength} (final EP01 used 0.6-1.32)."""
    root = root or asset_root()
    w = bpy.context.scene.world; nt = w.node_tree
    mix = nt.nodes['mix']
    env = {}
    for k, fname in SKIES.items():
        n = nt.nodes.new('ShaderNodeTexEnvironment'); n.image = _img(os.path.join(root, 'skies', f'{fname}.hdr'), False)
        env[k] = n
    chain = env['day'].outputs['Color']
    for k in ('golden', 'dusk', 'night'):
        m = nt.nodes.new('ShaderNodeMixRGB'); m.name = f'hdr_{k}'; m.blend_type = 'MIX'; m.inputs['Fac'].default_value = 0
        nt.links.new(chain, m.inputs['Color1']); nt.links.new(env[k].outputs['Color'], m.inputs['Color2']); chain = m.outputs['Color']
    for l in list(nt.links):              # the HDRI chain replaces the procedural sky in the sky/flat mix
        if l.to_node == mix and l.to_socket.identifier == mix.inputs['Color1'].identifier:
            nt.links.remove(l)
    nt.links.new(chain, mix.inputs['Color1'])
    for f, preset in sorted(keys.items()):
        for k in ('golden', 'dusk', 'night'):
            s = nt.nodes[f'hdr_{k}'].inputs['Fac']; s.default_value = 1.0 if preset == k else 0.0
            s.keyframe_insert('default_value', frame=f)
    if strength_keys:
        bg = nt.nodes['bg'].inputs[1]
        for f, v in sorted(strength_keys.items()):
            bg.default_value = v; bg.keyframe_insert('default_value', frame=f)
    if nt.animation_data and nt.animation_data.action:
        for fc in nt.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


def finish(glare=0.10):
    """Final EP01 finishing values: softer glare, no procedural cloud cards (the HDRIs carry real clouds)."""
    sc = bpy.context.scene
    if sc.node_tree:
        for n in sc.node_tree.nodes:
            if n.bl_idname == 'CompositorNodeGlare':
                n.inputs['Strength'].default_value = glare
    if 'Clouds' in bpy.data.objects:
        bpy.data.objects['Clouds'].hide_render = True
