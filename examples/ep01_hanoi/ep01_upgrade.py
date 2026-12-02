"""ep01_upgrade.py - turns the V1 Hanoi build (ep01.blend) into the final EP01 look.

    blender -b ep01.blend --python examples/ep01_hanoi/ep01_upgrade.py -- ep01_final.blend

Steps: Poly Haven materials (ph.upgrade_materials), street lamps swapped for a Poly Haven lamp,
78 Poly Haven props placed, four HDRI skies keyed to the light arc, softer glare, then the
story fixes found after V1 (camera framing, Benji's walk, coins, crown, labels).
Every value comes from the final file; nothing is hand-tuned here.
"""
import bpy, sys, os, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'bl'))
import ph  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out_path = args[0] if args else bpy.data.filepath.replace('.blend', '_final.blend')
root = args[1] if len(args) > 1 else None          # assets/ph folder; default: next to the project
data = json.load(open(os.path.join(HERE, 'ep01_upgrade_data.json'), encoding='utf-8'))

# 1. photo materials, lamps, props
swaps = ph.upgrade_materials(root)
lamps = ph.swap_instances('plamp', 'street_lamp_01', root)
for p in data['props']:
    e = ph.place(p['id'], p['loc'], 0.0, 1.0, into=p['col'], name=p['name'], root=root)
    e.rotation_euler = p['rot']; e.scale = p['scale']
    if p.get('parent'):
        e.parent = bpy.data.objects[p['parent']]

# 2. sky and finish
ph.sky_hdris({int(k): v for k, v in data['sky'].items()}, {int(k): v for k, v in data['strength'].items()}, root)
ph.finish(0.10)

# 3. story fixes found after V1 (character pieces come from ep01_extras.blend, our own asset)
with bpy.data.libraries.load(os.path.join(HERE, 'ep01_extras.blend'), link=False) as (src, dst):
    dst.objects = ['benji_crown']; dst.materials = ['coin_gold']
for o in dst.objects:
    bpy.data.collections['Chars'].objects.link(o)
crown = bpy.data.objects['benji_crown']
crown.parent = bpy.data.objects[data['crown']['parent']]
crown.location = data['crown']['loc']; crown.rotation_euler = data['crown']['rot']; crown.scale = data['crown']['scale']
old_head = bpy.data.materials.get('benji_headmat')     # head atlas: replace the image in place
with bpy.data.libraries.load(os.path.join(HERE, 'ep01_extras.blend'), link=False) as (src, dst2):
    dst2.images = ['atlas_benji.png']
if old_head:
    for n in old_head.node_tree.nodes:
        if n.bl_idname == 'ShaderNodeTexImage' and n.image and 'atlas_benji' in n.image.name:
            n.image = dst2.images[0]
    for n in old_head.node_tree.nodes:           # the new atlas has 9 face rows (V1 had 8)
        if n.bl_idname == 'ShaderNodeMapping':
            n.inputs['Scale'].default_value[1] = 1 / 9
for slot in crown.material_slots:                 # reuse the scene's own materials, not the appended copies
    base = slot.material.name.rsplit('.', 1)[0] if slot.material else None
    if base and slot.material.name != base and bpy.data.materials.get(base):
        slot.material = bpy.data.materials[base]
gold = bpy.data.materials.get('gold'); coin = bpy.data.materials['coin_gold']
for o in bpy.data.objects:
    for s in o.material_slots:
        if gold and s.material == gold:
            s.material = coin


import lib  # noqa: E402

# coins get the same ink outline as everything else; depth of field off on every camera (the final is sharp)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith('coin') and o.material_slots and o.material_slots[0].material == coin \
            and not any(m.type == 'SOLIDIFY' for m in o.modifiers):
        sm = lib.add_outline(o, 0.0035)
        while o.modifiers[0] != sm:
            o.modifiers.move(o.modifiers.find(sm.name), 0)
for cam in bpy.data.cameras:
    cam.dof.use_dof = False

from bpy_extras.anim_utils import action_get_channelbag_for_slot, _ensure_channelbag_exists  # noqa: E402

KIND = {'OB': bpy.data.objects, 'CA': bpy.data.cameras, 'LA': bpy.data.lights, 'WO': bpy.data.worlds,
        'MA': bpy.data.materials, 'SC': bpy.data.scenes, 'NT': bpy.data.node_groups}


def channelbag(idb):
    """The curve list Blender 4.4+ actually animates this datablock with (one slot per user of an action)."""
    ad = idb.animation_data or idb.animation_data_create()
    if not ad.action:
        ad.action = bpy.data.actions.new(idb.name + '_anim')
    if not ad.action_slot:
        ad.action_slot = ad.action.slots.new(idb.id_type, idb.name)
    return action_get_channelbag_for_slot(ad.action, ad.action_slot) or _ensure_channelbag_exists(ad.action, ad.action_slot)


def put_curve(idb, path, index, c):
    cb = channelbag(idb)
    old = cb.fcurves.find(path, index=index)
    if old:
        cb.fcurves.remove(old)
    fc = cb.fcurves.new(path, index=index)
    fc.keyframe_points.add(len(c['co']))
    fc.keyframe_points.foreach_set('co', [v for xy in c['co'] for v in xy])
    for n, kp in enumerate(fc.keyframe_points):
        kp.interpolation = c['i'] if isinstance(c['i'], str) else c['i'][n]
        if 'e' in c:
            kp.easing = c['e'][n]
        kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    fc.extrapolation = c['x']
    fc.update()


for f in data['fixes']:
    o = bpy.data.objects[f['name']]
    if 'loc' in f: o.location = f['loc']
    if 'rot' in f: o.rotation_euler = f['rot']
    if 'scale' in f: o.scale = f['scale']
    if 'hide_render' in f: o.hide_render = f['hide_render']

# every animation curve that changed between V1 and the final (cameras, lens, focus, walks, coins, crown)
curves = json.load(open(os.path.join(HERE, 'ep01_curves.json'), encoding='utf-8'))
done = missing = 0
for key, c in curves.items():
    kind, name, sub, path, index = key.split('|')
    idb = KIND[kind].get(name)
    if idb is not None and sub == 'nt':
        idb = idb.node_tree
    if idb is None:
        missing += 1; continue
    put_curve(idb, path, int(index), c); done += 1
print('curves', done, 'missing', missing)

bpy.ops.wm.save_as_mainfile(filepath=out_path, compress=True)
print('UPGRADED', out_path, 'materials', swaps, 'lamps', lamps, 'props', len(data['props']))
