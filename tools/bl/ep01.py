# ep01.py — full EP01 "The Rat Bounty That Bred More Rats" in Blender (Eevee Next), 1991 frames @30 fps.
# Build + save packed .blend:   python3.11 ep01.py
# Look-gate stills:             python3.11 ep01.py --preview W H SAMPLES "f1,f2,..."
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from mathutils import Vector, Matrix
SCI_ROT = tuple(Matrix(((0, -1, 0), (0, 0, 1), (-1, 0, 0))).to_euler('XYZ'))
import lib, sets, chars, props
from sets import P
import ep01_cams as K
from ep01_cams import TX, BX, OX, VX, SX, smooth, lerp, lerp3

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
PREVIEW = '--preview' in ARGS
lib.reset()
if PREVIEW:
    i = ARGS.index('--preview'); W, H, SMP = int(ARGS[i + 1]), int(ARGS[i + 2]), int(ARGS[i + 3]); PF = [int(x) for x in ARGS[i + 4].split(',')]
else:
    W, H, SMP, PF = 1080, 1920, 24, None
sc = lib.setup_render(W, H, samples=SMP)
NF = K.NF
FRAMES = sorted(set(PF)) if PREVIEW else list(range(NF))
sc.frame_start, sc.frame_end = 1, NF

def ramp(f, a, b): return max(0.0, min(1.0, (f - a) / (b - a)))
def easeOut(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def back(t): t = max(0.0, min(1.0, t)); c = 1.9; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
def yaw_to(x, z, tx, tz): return math.atan2(tx - x, tz - z)
def ryaw(dx, dz): return math.atan2(dx, dz)          # prop/rat heading (default faces +z three = toward camera)

# ======================= WORLD =======================
Mt = sets.M(); sets.street(Mt, extra_rows=True)
mh = bpy.data.objects.get('manhole'); mh.data.materials.clear(); mh.data.materials.append(lib.mat_basic('hole', '#0c0a12', 0.9))
lib.cyl('mhring', 0.6, 0.05, P(2, 0.03, 1.6), Mt['iron'], 'Set', verts=32)
for k in range(-2, 3): lib.box('mhbar', sets.S(1.0, 0.04, 0.06), P(2, 0.05, 1.6 + k * 0.2), Mt['iron'], 'Set')
sets.tunnel(Mt)
for i in range(-3, 6):
    pl = lib.point(P(TX + i * 3.0, 2.2, (1 if i % 2 else -1) * 1.6), 160, '#ffcf8a' if i % 2 else '#9fe0d0', 0.15, 'tunlamp'); lib.box('tunlampg', sets.S(0.16, 0.22, 0.16), P(TX + i * 3.0, 2.2, (1 if i % 2 else -1) * 2.1), lib.mat_glow('tunglow', '#ffe2a8', 6), 'Set')
sets.bath(Mt); fan = sets.office(Mt); sets.village(Mt); stage_m = sets.stage()
for x_, z_ in ((VX + 0.2, 0.3), (VX - 2.2, 2.0), (VX + 2.6, 1.0)): lib.point(P(x_, 2.4, z_), 220, '#ffb35c', 0.2, 'villamp')
lib.point(P(TX + 6.4, 1.9, -0.4), 140, '#ffd9a0', 0.2, 'snipkey')
for i in range(3):   # rat crates where the farms/boom cameras look
    sets.crate(Mt, VX - 1.1 + i * 1.0, 0.0, -0.75, 0.7, i * 0.2); sets.crate(Mt, VX - 0.6 + i * 0.9, 0.7, -0.85, 0.6, i * 0.5)

# distant-haze node group (atmospheric perspective): mixes every set material toward a keyed haze colour by view distance
HZ = bpy.data.node_groups.new('Haze', 'ShaderNodeTree')
HZ.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); HZ.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
gi = HZ.nodes.new('NodeGroupInput'); go = HZ.nodes.new('NodeGroupOutput'); cd = HZ.nodes.new('ShaderNodeCameraData')
mr = HZ.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value = 70; mr.inputs['From Max'].default_value = 650; mr.inputs['To Max'].default_value = 0.6
hcol = HZ.nodes.new('ShaderNodeRGB'); hcol.name = 'hazecol'; hcol.outputs[0].default_value = lib.hexrgb('#c9dcf0')
em = HZ.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0; mx = HZ.nodes.new('ShaderNodeMixShader')
HZ.links.new(cd.outputs['View Distance'], mr.inputs['Value']); HZ.links.new(mr.outputs['Result'], mx.inputs['Fac']); HZ.links.new(hcol.outputs[0], em.inputs['Color'])
HZ.links.new(gi.outputs[0], mx.inputs[1]); HZ.links.new(em.outputs[0], mx.inputs[2]); HZ.links.new(mx.outputs[0], go.inputs[0])
SKIPM = ('Ink', 'toon', 'face', 'glow', 'Clouds', 'beam', 'haze', 'limb', 'rat', 'hen', 'egg', 'gold', 'steel', 'ring')
for m in list(bpy.data.materials):
    if not m.node_tree or any(s.lower() in m.name.lower() for s in SKIPM): continue
    outn = next((n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not outn or not outn.inputs['Surface'].is_linked: continue
    lk = outn.inputs['Surface'].links[0]; src = lk.from_socket; m.node_tree.links.remove(lk)
    g = m.node_tree.nodes.new('ShaderNodeGroup'); g.node_tree = HZ; m.node_tree.links.new(src, g.inputs[0]); m.node_tree.links.new(g.outputs[0], outn.inputs['Surface'])

# world: Nishita sky mixed with a flat colour (night/stage/sewer), all keyed per shot
wd = bpy.data.worlds.get('W') or bpy.data.worlds.new('W'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; nt.nodes.clear()
wo = nt.nodes.new('ShaderNodeOutputWorld'); sky = nt.nodes.new('ShaderNodeTexSky'); sky.name = 'sky'; sky.sky_type = 'NISHITA'; sky.sun_disc = False
sky.air_density = 1.0; sky.dust_density = 0.4; sky.ozone_density = 4.0
flat = nt.nodes.new('ShaderNodeRGB'); flat.name = 'flat'; mixw = nt.nodes.new('ShaderNodeMixRGB'); mixw.name = 'mix'; bg = nt.nodes.new('ShaderNodeBackground'); bg.name = 'bg'
nt.links.new(sky.outputs['Color'], mixw.inputs[1]); nt.links.new(flat.outputs[0], mixw.inputs[2]); nt.links.new(mixw.outputs[0], bg.inputs['Color']); nt.links.new(bg.outputs[0], wo.inputs['Surface'])
lib.cloud_layer(120, 2400, 0.55, col='#f6f8fc', strength=1.6)
SUN = lib.sun(48, 140, 4.5, '#fff1dc', 1.2)
LP = {   # el, az, sun energy, sun colour, sky strength, flat mix, flat colour, haze colour, stage colour
    'day': (50, 140, 4.6, '#fff1dc', 0.40, 0.0, '#8fbcea', '#bcd4ee', '#4fb0aa'),
    'interior': (50, 140, 4.0, '#ffe9c8', 0.40, 0.0, '#8fbcea', '#bcd4ee', '#4fb0aa'),
    'sewer': (70, 140, 0.0, '#ffffff', 1.0, 1.0, '#2a5260', '#0c1a20', '#4fb0aa'),
    'stage': (55, 140, 2.8, '#ffffff', 0.7, 1.0, '#2f8f8a', '#2f8f8a', '#52c2ba'),
    'stageDark': (60, 140, 3.0, '#d8ffc8', 0.8, 1.0, '#1c3c2a', '#1c3c2a', '#3f7a52'),
    'stageGold': (50, 140, 2.6, '#fff0d0', 0.6, 1.0, '#d8a24a', '#d8a24a', '#f2c46a'),
    'night': (34, 160, 4.0, '#a3b6ff', 1.0, 1.0, '#24357a', '#1a2a5c', '#4fb0aa'),
    'golden': (13, 150, 5.5, '#ffab66', 0.5, 0.15, '#ffb070', '#f2b98c', '#4fb0aa'),
    'dusk': (3, 10, 2.6, '#ff7d52', 0.55, 0.55, '#4a3a7a', '#8a6a90', '#4fb0aa'),
    'morning': (38, 100, 5.0, '#fff4d8', 0.42, 0.0, '#8fbcea', '#cfe2f6', '#4fb0aa'),
}
def key_light(fr, lt):
    el, az, en, col, sks, mx_, fl, hz, stc = LP[lt]
    sky.sun_elevation = math.radians(el); sky.sun_rotation = math.radians(az); sky.keyframe_insert('sun_elevation', frame=fr); sky.keyframe_insert('sun_rotation', frame=fr)
    bg.inputs['Strength'].default_value = sks; bg.inputs['Strength'].keyframe_insert('default_value', frame=fr)
    mixw.inputs['Fac'].default_value = mx_; mixw.inputs['Fac'].keyframe_insert('default_value', frame=fr)
    flat.outputs[0].default_value = lib.hexrgb(fl); flat.outputs[0].keyframe_insert('default_value', frame=fr)
    SUN.rotation_euler = (math.radians(90 - el), 0, math.radians(az)); SUN.keyframe_insert('rotation_euler', frame=fr)
    SUN.data.energy = en; SUN.data.color = lib.hexrgb(col)[:3]; SUN.data.keyframe_insert('energy', frame=fr); SUN.data.keyframe_insert('color', frame=fr)
    hcol.outputs[0].default_value = lib.hexrgb(hz); hcol.outputs[0].keyframe_insert('default_value', frame=fr)
    bc = stage_m.node_tree.nodes['Principled BSDF'].inputs['Base Color']; bc.default_value = lib.hexrgb(stc); bc.keyframe_insert('default_value', frame=fr)

# ======================= CAST =======================
FD = os.path.join(HERE, 'faces'); os.makedirs(FD, exist_ok=True)
MAIN = ['benji', 'boss', 'clerk', 'cop', 'madame', 'hunterA', 'hunterB', 'hunterC', 'farmer']
CH = {k: chars.Char(k, facedir=FD) for k in MAIN}
WALK = [('hunterC', -14, 6.9, 1), ('madame', 18, 6.7, -1), ('farmer', -20, -6.9, 1), ('clerk', 24, -6.6, -1), ('hunterA', -8, 6.5, 1), ('hunterB', 30, 6.6, -1)]
for i, (k, *_r) in enumerate(WALK): CH[f'w{i}'] = chars.Char(k, inst=f'w{i}', facedir=FD)
SEED = dict(benji=5, boss=11, clerk=14, cop=17, madame=23, hunterA=31, hunterB=37, hunterC=41, farmer=43)
STREET = {'hook', 'hookB', 'aerial', 'street', 'hire', 'laugh', 'rules', 'rulesB', 'cancel'}
CUES = [6, 17, 33, 59, 91, 219, 287, 324, 425, 453, 519, 572, 603, 644, 677, 716, 807, 870, 894, 936, 996, 1062, 1106, 1138, 1212, 1239, 1255, 1300, 1328, 1372, 1399, 1436, 1473, 1548, 1589, 1656, 1698, 1734, 1774, 1822, 1868, 1949, 1971]
LEAD = dict(hook='benji', hookB='benji', hire='boss', laugh='boss', june='boss', juneB='boss', rules='boss', rulesB='boss', tail='boss', tailB='boss', count='clerk', up='boss', how='boss',
            reveal='benji', revealB='benji', snip='benji', snipB='benji', eggs='benji', farms='cop', farmsB='cop', cancel='boss', boom='benji', bath='madame', bathB='madame')
def pulse(f):
    p = 0.0
    for c in CUES:
        d = f - c
        if -1 <= d < 9: p = max(p, 0.6 if d < 1 else math.exp(-(d - 1) / 2.5))
    return p
def blink(f, seed):
    per = 38 + (seed * 17) % 31; ph = (f + seed * 13) % per
    return 0.5 if ph < 1 else (1 if ph < 3 else (0.5 if ph < 4 else 0))

# ======================= PROPS =======================
class Prop:
    def __init__(self, ob, card=False): self.o = ob; self.objs = [ob] + list(ob.children_recursive); self.vis = None; self.base = tuple(ob.scale); self.card = card
ALL = []
def mk(ob, card=False): p = Prop(ob, card); ALL.append(p); return p
RATS = [mk(props.rat(f'rat{i}', tail=True, s=1.0)[0]) for i in range(14)]
RATFULL = mk(props.rat('ratFull', tail=True, s=1.3)[0]); RATRUN = mk(props.rat('ratRun', tail=False, s=1.3)[0])
cu = bpy.data.curves.new('heldTail', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0105; sp = cu.splines.new('NURBS'); sp.points.add(3); sp.order_u = 3; sp.use_endpoint_u = True
for i, p_ in enumerate([(0, 0, 0), (0.03, 0, -0.12), (-0.02, 0, -0.26), (0.02, 0, -0.4)]): sp.points[i].co = (*p_, 1)
tob = bpy.data.objects.new('heldTail', cu); lib.link(tob, 'Props'); cu.materials.append(lib.mat_toon('ratpink', '#e7a0a0')); TAIL = mk(tob)
sci_o, BLADES = props.scissors('sci'); sci_o.scale = (1.6, 1.6, 1.6); SCI = mk(sci_o)
COINS = [mk(props.coin(f'coin{i}', 0.05)) for i in range(12)]
LANT = [mk(props.lantern(f'lant{i}')) for i in range(3)]
SACKS = [mk(props.sack(f'sack{i}')) for i in range(7)]
tray_o, TRAY_T = props.tray_tails('tray', 14); TRAY = mk(tray_o)
hen_o, hen_head = props.hen('hen'); HEN = mk(hen_o)
PLAG = mk(props.plague_cloud('plague'))
CD = os.path.join(HERE, 'cards')
def card(name, path, h, loc3, emit=0.0):
    o, _ = props.img_plane(name, path, h, P(*loc3), emit=emit); return mk(o, card=True)
POSTER = card('poster', props.card_poster(os.path.join(CD, 'poster.png')), 1.1, (-3.5, 1.55, -10.93))
STAMP = card('stamp', props.card_stamp(os.path.join(CD, 'stamp.png')), 0.6, (-3.5, 1.6, -10.9))
BOARD_N = [('7,985', 'IN A WEEK'), ('8,000', 'IN ONE DAY'), ('11,400', 'IN ONE DAY'), ('14,900', 'IN ONE DAY'), ('17,600', 'IN ONE DAY'), ('20,112', 'IN ONE DAY')]
BOARDS = [card(f'board{i}', props.card_board(os.path.join(CD, f'board{i}.png'), n, s_), 1.25, (OX - 0.7, 2.05, -3.92)) for i, (n, s_) in enumerate(BOARD_N)]
CAL = card('cal', props.card_calendar(os.path.join(CD, 'cal.png')), 0.75, (OX + 1.0, 2.35, -3.92))
GRAPHS = [card(f'graph{i}', props.card_graph(os.path.join(CD, f'graph{i}.png'), k), 1.45, (OX + 0.0, 2.05, -3.91)) for i, k in enumerate([0.1, 0.28, 0.46, 0.64, 0.82, 1.0])]
DEAD = card('lblDead', props.card_label(os.path.join(CD, 'dead.png'), 'DEAD', (242, 238, 226)), 0.24, (SX - 0.5, 1.05, 0.6))
ALIVE = card('lblAlive', props.card_label(os.path.join(CD, 'alive.png'), 'ALIVE', (232, 178, 58)), 0.24, (SX + 0.5, 1.05, 0.6))

# ======================= ACTION (pure: returns chars + prop states) =======================
B0 = (2.9, 0.0, 1.4); MH = (2.0, 0.0, 1.6)
def benji_hook(f):
    expr = 'squint' if f < 17 else ('neutral' if f < 92 else 'grin')
    nod = turn = 0.0
    if 17 <= f < 60: nod = 14 * smooth(ramp(f, 17, 26)) * (1 - smooth(ramp(f, 52, 62))); turn = -18 * smooth(ramp(f, 30, 50)) * (1 - smooth(ramp(f, 62, 75)))
    if 70 <= f: turn = 22 * smooth(ramp(f, 70, 84)) * (1 - smooth(ramp(f, 96, 108)))
    L = 'reach' if 80 <= f else ('snip' if f < 40 else 'hang')
    return dict(x=B0[0], y=0.0, z=B0[2], yaw=math.radians(14), expr=expr, blink=blink(f, 5) if not (15 <= f < 19) else 1, look=0.0, L=L, R='hold' if f < 60 else 'lift',
                nod=nod, headTurn=turn, sway=3 * math.sin(f * 0.11) if f < 17 else 0, lean=-3 * smooth(ramp(f, 0, 14)) * (1 - smooth(ramp(f, 17, 30))))

def scene(f):
    s = K.shot_at(f); sid = s[0]; C = {}; Pp = {}
    def put(k, o):
        sd = SEED.get(k.split('_')[0], 5)
        if 'blink' not in o: o['blink'] = blink(f, sd)
        if LEAD.get(sid) == k:
            pu = pulse(f); o['bob'] = o.get('bob', 0) + pu * 0.03; o['headTilt'] = o.get('headTilt', 0) + pu * 4 * (1 if (f // 8) % 2 else -1)
        o.setdefault('headTilt', 0); o['headTilt'] += math.sin((f + sd * 7) * 0.07) * 1.5
        C[k] = o
    def prop(p, loc3=None, rot=None, scale=1.0): Pp[p] = (P(*loc3) if loc3 is not None else None, rot if rot is not None else ((math.pi / 2, 0, 0) if p.card else (0, 0, 0)), scale)
    def hand(k, side): return chars.hand_world(CH[k], side, C[k])
    if sid in STREET:
        for i, (k, x0, z, dr) in enumerate(WALK):
            x = x0 + dr * f * 0.043; st_ = 0.43
            C[f'w{i}'] = dict(x=x, y=0.2, z=z, yaw=dr * math.pi / 2, expr='smile' if i % 2 else 'neutral', blink=blink(f, 9 + i), look=0.0, walk=(abs(f * 0.043) / st_) % 2, stride=st_, L='hang', R='hang')
    if sid in ('hook', 'hookB'):
        put('benji', benji_hook(f)); hR = hand('benji', 1); hL = hand('benji', -1); sw = math.sin(f * 0.25) * 0.12
        if f < 17: prop(RATFULL, (hR[0], hR[1] - 0.47, hR[2]), (math.radians(90) + sw * 0.3, sw, 0))
        elif f <= 110: prop(TAIL, hR, (0, sw, 0))
        if f < 40:
            op = 0.55 if f < 13 else (0.0 if f < 19 else 0.35); prop(SCI, (hL[0], hL[1] + 0.01, hL[2] + 0.03), SCI_ROT)
            Pp['blades'] = op
        if 17 <= f < 105:
            t = (f - 17) / 30.0; y0 = hR[1] - 0.47
            if f < 34:
                y = max(0.0, y0 - 0.5 * 9.8 * t * t); x = lerp(hR[0], 3.15, ramp(f, 17, 34))
                prop(RATRUN, (x, y, hR[2]), (math.radians(90) * (1 - smooth(ramp(f, 20, 32))), 0, math.radians(-40) * ramp(f, 17, 34)))
            else:
                run = smooth(ramp(f, 40, 100)); x = lerp(3.15, MH[0], run); z = lerp(hR[2], MH[2], run); hop = abs(math.sin(f * 0.9)) * 0.03 if f < 100 else 0
                prop(RATRUN, (x, hop - ramp(f, 98, 105) * 0.35, z), (0, 0, ryaw(MH[0] - 3.15, MH[2] - hR[2])))
        if 72 <= f:
            if f < 88: t = ramp(f, 72, 88); prop(COINS[0], (lerp(5.4, hL[0], easeOut(t)), lerp(2.4, hL[1] + 0.05, t) + math.sin(t * math.pi) * 0.45, lerp(1.2, hL[2], t)), (math.radians(90), 0, f * 0.6))
            else: prop(COINS[0], (hL[0], hL[1] + 0.06, hL[2]), (math.radians(90), 0, math.radians(20)))
    elif sid == 'street':
        put('madame', dict(x=-3 + (f - 229) * 0.03, y=0.2, z=6.0, yaw=math.pi / 2, expr='smile', walk=((f - 229) * 0.03 / 0.4) % 2, stride=0.4, look=0.3))
        put('clerk', dict(x=6 - (f - 229) * 0.03, y=0.2, z=-6.2, yaw=-math.pi / 2, expr='neutral', walk=((f - 229) * 0.03 / 0.4) % 2, stride=0.4))
    elif sid == 'tunnel':
        for i in range(9):
            ph = ((f - 304) * 0.012 + i / 9) % 1; x = TX + 9 - ph * 6 + (i % 3) * 0.3; z = (1 if i % 2 else -1) * (1.35 + (i % 3) * 0.1); dr = -1 if i % 3 else 1
            if dr > 0: x = TX + 3 + ph * 6
            prop(RATS[i], (x, abs(math.sin((f + i * 3) * 0.9)) * 0.025, z), (0, 0, ryaw(dr, 0)), 0.9 + (i % 3) * 0.12)
    elif sid in ('bath', 'bathB'):
        up = smooth(ramp(f, 418, 432)); sh = f >= 448
        if f >= 418: prop(RATS[0], (BX - 0.4, 0.28 + up * 0.24, -2.22), (0, 0, ryaw(1, 1)), 1.1)
        put('madame', dict(x=BX + 0.8, z=-1.2, yaw=0.9 if f < 447 else yaw_to(BX + 0.8, -1.2, BX + 2.0, 2.3) - 0.35, expr='shock' if sh else 'smile', L='cheek' if sh else 'hang', R='cheek' if sh else 'hang',
                           look=-0.5 if sh else 0.3, bob=0.03 if 448 <= f < 456 else 0, lean=-6 * smooth(ramp(f, 448, 454)) if sh else 0))
    elif sid == 'plague':
        prop(RATS[0], (SX + 0.05, 0, 0.7), (0, 0, 0), 1.7)
        k = easeOut(ramp(f, 505, 522))
        if k > 0: prop(PLAG, (SX - 0.1, 1.05, -0.9), (0, 0, f * 0.02), 0.55 * k)
    elif sid == 'hire':
        go = ramp(f, 556, 584); sink = smooth(ramp(f, 584, 598))
        put('boss', dict(x=4.4, z=-0.4, yaw=yaw_to(4.4, -0.4, 3.4, 2.4), L='point', R='hip', expr='stern', look=-0.4))
        bx, bz = lerp(3.4, MH[0], go), lerp(2.6, MH[2], go)
        put('benji', dict(x=bx, y=-sink * 1.1, z=bz, yaw=yaw_to(3.4, 2.6, MH[0], MH[2]), walk=(f * 0.1) % 2 if go < 1 else None, stride=0.36, L='hang', R='lift', look=0.3))
        put('hunterA', dict(x=lerp(4.8, 3.6, go), z=3.4, yaw=-math.pi / 2, walk=((f + 6) * 0.1) % 2, stride=0.36, R='lift', expr='smile'))
        put('hunterC', dict(x=lerp(6.2, 5.0, go), z=4.1, yaw=-math.pi / 2, walk=((f + 11) * 0.1) % 2, stride=0.36, expr='neutral'))
        for j, k in enumerate(('benji', 'hunterA')): h = hand(k, 1); prop(LANT[j], (h[0], h[1] - 0.02, h[2]))
    elif sid == 'laugh':
        lb = abs(math.sin(f * 0.55)) * 0.025; la = 625 <= f < 662
        put('boss', dict(x=5.0, z=1.6, yaw=yaw_to(5.0, 1.6, 6.9, 4.7) - 0.25, expr='laugh' if la else ('grin' if f >= 662 else 'smile'), L='belly' if la else 'point', R='belly' if la else 'hip',
                         bob=lb if la else 0, headTilt=4 * math.sin(f * 0.5) if la else 0, lean=-5 if la else 0, look=-0.3))
        put('benji', dict(x=5.15, z=2.85, yaw=yaw_to(5.15, 2.85, 5.0, 1.6), expr='squint', R='lift', look=0.4))
        h = hand('benji', 1); prop(LANT[0], (h[0], h[1] - 0.02, h[2]))
    elif sid in ('june', 'juneB'):
        nerv = f >= 786
        put('boss', dict(x=OX - 1.6, z=-1.6, yaw=0.5, expr='nervous' if nerv else 'stern', L='temple' if nerv else 'hip', R='hip', swirl=round(((f * 0.35) % 6.283) / 0.8) * 0.8 if nerv else 0, look=0.5))
        hx = OX + 2.4 - (f - 691) * 0.012
        put('hunterB', dict(x=hx, z=-0.4, yaw=-math.pi / 2, walk=(f * 0.1) % 2, stride=0.34, R='carry', L='carry', expr='neutral'))
        h = hand('hunterB', 1); prop(SACKS[6], (h[0] - 0.12, h[1] - 0.25, h[2]), (0, 0, 0), 0.8)
        n2 = int(ramp(f, 716, 810) * 5)
        for i in range(n2 + 1): prop(SACKS[i], (OX - 3.6 + (i % 3) * 0.5, 0 if i < 3 else 0.38, -2.4 + (i // 3) * 0.3))
        bi = 0 if f < 716 else (5 if f >= 745 else 1 + min(3, int(ramp(f, 716, 745) * 4)))
        prop(BOARDS[bi], (OX - 0.7, 2.05, -3.92)); prop(CAL, (OX + 1.0, 2.35, -3.92))
    elif sid in ('rules', 'rulesB'):
        slap = f >= 866; crowd = ramp(f, 890, 940)
        put('boss', dict(x=-2.95, z=-9.6, yaw=yaw_to(-2.95, -9.6, -2.0, -5.4) if f < 891 else yaw_to(-2.85, -9.6, 2.5, -1.6), expr='grin' if slap else 'stern', L='reach' if 862 <= f < 880 else 'hip', R='hip', look=-0.4))
        if f >= 870: k = back(ramp(f, 870, 880)); prop(POSTER, (-3.5, 1.55, -10.93), (math.radians(90), 0, 0), max(0.01, k))
        for i, who in enumerate(['hunterA', 'hunterB', 'hunterC', 'farmer', 'clerk']):
            if crowd <= 0: break
            x0, z0 = 6.7 + i * 1.6, -2 + i * 0.6; x1, z1 = 1.7 - i * 0.9, -7.0 + (i % 3) * 0.5; t = smooth(crowd)
            put(who, dict(x=lerp(x0, x1, t), z=lerp(z0, z1, t), yaw=yaw_to(x0, z0, x1, z1) if t < 1 else yaw_to(x1, z1, -2.4, -9.7), walk=((f + i * 5) * 0.14) % 2 if t < 1 else None, stride=0.5, expr='grin', L='up' if i % 2 else 'hang', R='wave' if i == 2 else 'hang'))
        if f >= 930: t = ramp(f, 930, 950); prop(COINS[0], (1.9, 1.6, -2.4), (math.radians(90), 0, f * 0.3), 6.0 * back(t))
    elif sid in ('tail', 'tailB'):
        dump = f >= 990; tray = f >= 1041
        put('boss', dict(x=OX - 0.7, z=-0.95, yaw=0.25, expr='pained' if dump and not tray else ('smile' if tray else 'stern'), L='reach' if dump and not tray else 'hip', R='hip', look=0.4, headTilt=-6 if dump and not tray else 0, lean=6 * smooth(ramp(f, 990, 998)) if dump and not tray else 0))
        put('hunterA', dict(x=OX + 0.85, z=1.15, yaw=yaw_to(OX + 0.85, 1.15, OX - 0.7, -0.95), expr='grin' if tray else 'neutral', R='reach' if (dump and f < 1000) or tray else 'lift'))
        if dump and not tray:
            for i in range(3):
                fall = ramp(f, 990 + i * 2, 998 + i * 2); prop(RATS[i], (OX - 0.4 + i * 0.35, lerp(1.6, 1.12, fall ** 2), 0.1 + i * 0.1), (math.radians(180) * fall, 0, i * 1.3), 1.0)
        if tray: prop(TRAY, (OX + 0.45, 1.0, 0.55), (0, 0, 0.2)); Pp['trayN'] = 14
        prop(BOARDS[5], (OX - 0.7, 2.05, -3.92)); prop(CAL, (OX + 1.0, 2.35, -3.92))
    elif sid == 'count':
        put('clerk', dict(x=OX + 0.1, z=-0.95, yaw=0.0, expr='grin', L='reach' if (f % 12) < 6 else 'belly', R='belly' if (f % 12) < 6 else 'reach', bob=math.sin(f * 0.5) * 0.008))
        prop(TRAY, (OX + 0.1, 1.0, 0.1), (0, 0, 0)); Pp['trayN'] = 2 + int(ramp(f, 1100, 1160) * 12)
        for j, k in enumerate([1119, 1125, 1138, 1150]):
            if k <= f < k + 14: t = ramp(f, k, k + 14); prop(COINS[j], (OX + 0.4 + j * 0.05, 1.05 + t * 0.6, 0.3), (math.radians(90), 0, f * 0.5), 1.4)
        prop(BOARDS[5], (OX - 0.7, 2.05, -3.92)); prop(CAL, (OX + 1.0, 2.35, -3.92))
    elif sid in ('up', 'how'):
        if sid == 'up':
            pour = ramp(f, 1226, 1250); sh = f >= 1226
            put('boss', dict(x=OX - 0.35, z=1.8, yaw=0.0, expr='shock' if sh else 'nervous', L='up' if sh else 'temple', R='up' if sh else 'hip', swirl=0 if sh else round(((f * 0.35) % 6.283) / 0.8) * 0.8, look=0.3, bob=0.03 * smooth(ramp(f, 1226, 1230))))
            put('clerk', dict(x=OX + 0.7, z=-0.95, yaw=-0.3, expr='nervous', L='temple', look=-0.3))
            for i in range(int(pour * 10)):
                prop(RATS[i], (OX - 1.4 + (i % 5) * 0.7 + ((f * 0.02 * (1 if i % 2 else -1)) % 0.5), 1.0 if i < 5 else 0, 0.2 + (i % 3) * 0.25 + (0.8 if i >= 5 else 0)), (0, 0, ryaw(1 if i % 2 else -1, 0.3)), 0.9)
            gk = min(5, int(ramp(f, 1183, 1245) * 6))
        else:
            put('boss', dict(x=OX - 0.35, z=1.8, yaw=0.0, expr='dazed', L='temple', R='hip', swirl=round(((f * 0.4) % 6.283) / 0.8) * 0.8, look=0.0, sway=4 * math.sin(f * 0.3))); gk = 5
        prop(GRAPHS[gk], (OX + 0.0, 2.05, -3.91)); prop(CAL, (OX + 1.0, 2.35, -3.92))
    elif sid in ('reveal', 'revealB'):
        live = f >= 1341
        prop(RATS[0], (SX - 0.5, 0.24, 0.6), (0, math.radians(180), 0.4), 1.6); prop(DEAD, (SX - 0.45, 0.66, 0.65))
        put('benji', dict(x=SX, z=-1.3, yaw=0.0, expr='grin' if live else 'neutral', L='point', R='point' if live else 'hip', look=0.5 if live else -0.5))
        if f >= 1314: prop(COINS[0], (SX - 0.5, 0.6, 0.65), (math.radians(90), 0, f * 0.1), 3.0 * back(ramp(f, 1314, 1324)))
        if live:
            prop(RATS[1], (SX + 0.35, abs(math.sin(f * 0.9)) * 0.03, 0.6), (0, 0, ryaw(-1, 0.4)), 1.6)
            prop(ALIVE, (SX + 0.32, 0.66, 0.65), (math.radians(90), 0, 0), max(0.01, back(ramp(f, 1346, 1356))))
            if f >= 1360:
                for i in range(6):
                    t = ((f - 1360) / 25 + i / 6) % 1; prop(COINS[1 + i], (SX + 0.5 + math.sin(i * 2) * 0.15, 0.35 + t * 1.1, 0.65), (math.radians(90), 0, f * 0.4 + i), 2.2 * min(1, (1 - t) * 4))
    elif sid in ('snip', 'snipB'):
        o = dict(x=TX + 6.0, z=-1.5, yaw=0.15, expr='grin' if f >= 1436 else 'squint', L='snip' if f < 1428 else 'hang', R='hold' if f < 1446 else 'lift', look=0.2)
        put('benji', o); hR = hand('benji', 1); sw = math.sin(f * 0.25) * 0.12
        if f < 1430: prop(RATS[0], (hR[0], hR[1] - 0.37, hR[2]), (math.radians(90) + sw * 0.3, sw, 0), 1.0)
        if f >= 1406 and f < 1446: prop(TAIL, hR, (0, sw, 0))
        if f < 1428:
            hL = hand('benji', -1); Pp['blades'] = 0.55 if f < 1404 else (0.0 if f < 1409 else 0.35); prop(SCI, (hL[0], hL[1] + 0.01, hL[2] + 0.03), SCI_ROT)
        if f >= 1430:
            t = ramp(f, 1430, 1470); y0 = max(0.0, hR[1] - 0.37 - 0.5 * 9.8 * ((f - 1430) / 30) ** 2)
            prop(RATS[1], (TX + 6.3 + t * 0.6, y0 + abs(math.sin(f * 0.9)) * 0.02, -1.35 + t * 0.1), (0, 0, ryaw(1, 0.2)), 0.95)
        if f >= 1468:
            n = min(8, 1 + (f - 1468) // 4)
            for i in range(n):
                a = i * 0.8; r_ = 0.18 + (i % 3) * 0.07
                prop(RATS[2 + i], (TX + 6.95 + math.cos(a) * r_, abs(math.sin((f + i * 5) * 0.8)) * 0.02, -1.3 + math.sin(a) * r_ * 0.6), (0, 0, a + math.sin(f * 0.2 + i)), 0.45 * min(1, (f - 1468 - i * 4) / 4 + 0.3))
    elif sid == 'eggs':
        prop(HEN, (SX - 0.35, 0, 0.2), (0, 0, math.radians(-25)), 1.15)
        put('benji', dict(x=SX + 0.75, z=-0.4, yaw=-0.5, expr='smile' if f >= 1578 else 'grin', L='hip', R='point' if f >= 1578 else 'hang', look=-0.4))
        if f >= 1540:
            for i in range(4):
                t = ((f - 1540) / 22 + i * 0.25) % 1; prop(COINS[i], (SX - 0.5 + i * 0.25, 0.45 + t * 1.2, 0.5), (math.radians(90), 0, t * 6.28), 2.2 * min(1, (1 - t) * 3.3))
    elif sid in ('farms', 'farmsB', 'boom'):
        for i in range(6):   # rats in the crates
            prop(RATS[i], (VX - 1.1 + (i % 3) * 1.0 + (0.5 if i >= 3 else 0), 0.7 + (0.6 if i >= 3 else 0) + abs(math.sin((f + i * 7) * 0.3)) * 0.04, -0.75 - (0.1 if i >= 3 else 0)), (0, 0, math.sin(f * 0.1 + i) * 0.8), 0.9)
        if sid != 'boom':
            walk = smooth(ramp(f, 1606, 1690)); shock = f >= 1656
            cx, cz = lerp(VX + 1.0, VX + 0.7, walk), lerp(8.5, 2.7, walk)
            put('cop', dict(x=cx, z=cz, yaw=math.pi if f < 1690 else yaw_to(cx, cz, VX - 0.9, 0.8), expr='shock' if shock else 'squint', walk=(f * 0.1) % 2 if f < 1690 else None, stride=0.36, R='lift', L='cheek' if shock else 'hang', look=0.0, lean=-5 if 1656 <= f < 1664 else 0))
            h = hand('cop', 1); prop(LANT[2], (h[0], h[1] - 0.02, h[2]))
            if f >= 1690: put('farmer', dict(x=VX + 1.7, z=3.6, yaw=yaw_to(VX + 1.7, 3.6, VX - 0.9, 0.8), expr='nervous', L='cheek', look=0.4))
        else:
            o = dict(x=VX + 0.6, z=1.2, yaw=0.2, expr='grin', L='reach', R='up' if f >= 1946 else 'hip', look=0.3, bob=abs(math.sin(f * 0.2)) * 0.01)
            put('benji', o); hL = hand('benji', -1); prop(COINS[11], (hL[0], hL[1] + 0.06, hL[2]), (math.radians(90), 0, f * 0.3))
            if f >= 1946:
                for i in range(10):
                    t = ((f - 1946) / 30 + i / 10) % 1; prop(COINS[i], (VX + 0.6 + math.sin(i * 2.3) * 0.9, 2.6 - t * 2.4, 1.3 + math.cos(i) * 0.3), (math.radians(90), f * 0.2, f * 0.35 + i), 1.4)
    elif sid == 'cancel':
        put('boss', dict(x=-2.85, z=-9.6, yaw=yaw_to(-2.85, -9.6, -0.6, -6.0), expr='stern' if f >= 1776 else 'pained', L='reach' if 1770 <= f < 1782 else 'hip', R='hip', look=-0.4))
        prop(POSTER, (-3.5, 1.55, -10.93))
        if f >= 1774: prop(STAMP, (-3.5, 1.6, -10.9), (math.radians(90), 0, 0), max(0.01, 1.6 - 0.6 * easeOut(ramp(f, 1774, 1780))))
    elif sid == 'dread':
        t = ramp(f, 1836, 1893); prop(PLAG, (lerp(14, -6, t), 1.6, 0.3), (0, 0, f * 0.01), 4.5)
    return sid, s[3], C, Pp

# ======================= PASS 1: faces =======================
faces = {k: set() for k in CH}
for f in FRAMES:
    _, _, C, _ = scene(f)
    for k, o in C.items(): faces[k].add((o.get('expr', 'neutral'), o.get('blink', 0), round(o.get('look', 0.0), 1), round(o.get('swirl', 0.0), 1)))
for k, ch in CH.items():
    if faces[k]: ch.set_faces(sorted(faces[k], key=str))
print('faces', {k: len(v) for k, v in faces.items()})

# ======================= CAMERAS =======================
cams = {}
for sid, a, b, lt, tr in K.SHOTS:
    cam = lib.camera('Cam_' + sid, 35); cams[sid] = cam; m = sc.timeline_markers.new('m_' + sid, frame=a + 1); m.camera = cam

def set_hidden(objs, fr, hidden):
    for x in objs: x.hide_render = hidden; x.keyframe_insert('hide_render', frame=fr)
CHOBJ = {k: [ch.root] + list(ch.root.children_recursive) for k, ch in CH.items()}
chvis = {k: None for k in CH}
for k in CH: set_hidden(CHOBJ[k], 1, True); chvis[k] = False
for p_ in ALL: set_hidden(p_.objs, 1, True); p_.vis = False
last_lt = None
for f in FRAMES:
    fr = f + 1; sid, lt, C, Pp = scene(f)
    if lt != last_lt or PREVIEW: key_light(fr, lt); last_lt = lt
    pos, look, fov, roll, _, (kp, kr) = K.cam_at(f)
    cam = cams[sid]; d = math.dist(pos, look)
    look = [look[0], look[1] + kp * d * 0.0175, look[2]]
    cam.location = P(*pos); lib.look_at(cam, P(*look), roll + kr); cam.data.lens = lib.vfov_to_lens(fov)
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = d; cam.data.dof.aperture_fstop = 11 if sid in K.WIDE else (2.8 if d < 3.2 else 4.0)
    cam.keyframe_insert('location', frame=fr); cam.keyframe_insert('rotation_euler', frame=fr); cam.data.keyframe_insert('lens', frame=fr)
    cam.data.dof.keyframe_insert('focus_distance', frame=fr); cam.data.dof.keyframe_insert('aperture_fstop', frame=fr)
    for k in CH:
        on = k in C
        if on != chvis[k]: set_hidden(CHOBJ[k], fr, not on); chvis[k] = on
        if on: CH[k].pose(fr, C[k])
    for p_ in ALL:
        on = p_ in Pp
        if on:
            loc, rot, scl = Pp[p_]
            if loc is not None: p_.o.location = loc; p_.o.keyframe_insert('location', frame=fr)
            p_.o.rotation_euler = rot; p_.o.keyframe_insert('rotation_euler', frame=fr)
            p_.o.scale = tuple(b_ * scl for b_ in p_.base); p_.o.keyframe_insert('scale', frame=fr)
        if on != p_.vis: set_hidden(p_.objs, fr, not on); p_.vis = on
    if 'blades' in Pp:
        for k_, bl in enumerate(BLADES): bl.rotation_euler = (0, 0, (1 if k_ else -1) * Pp['blades'] * 0.5); bl.keyframe_insert('rotation_euler', frame=fr)
    if 'trayN' in Pp:
        for i, t_ in enumerate(TRAY_T): t_.hide_render = i >= Pp['trayN']; t_.keyframe_insert('hide_render', frame=fr)
    fan.rotation_euler = (0, 0, f * 0.12); fan.keyframe_insert('rotation_euler', frame=fr)
    if f % 100 == 0: print('baked', f, flush=True)

# ======================= interpolation =======================
def const(idb, pred=lambda fc: True):
    ad = getattr(idb, 'animation_data', None)
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if pred(fc):
                for kp_ in fc.keyframe_points: kp_.interpolation = 'CONSTANT'
for m in bpy.data.materials:
    if m.node_tree: const(m.node_tree)
for idb in [wd.node_tree, HZ, SUN, SUN.data]: const(idb)
for o in bpy.data.objects: const(o, lambda fc: fc.data_path == 'hide_render')

sc.render.filepath = '//ep01_frames/f'; sc.render.use_overwrite = False; sc.render.use_placeholder = True   # resumable
if PREVIEW:
    outd = os.path.join(HERE, 'out', 'stills'); os.makedirs(outd, exist_ok=True)
    for pf in PF:
        sc.frame_set(pf + 1); sc.render.filepath = os.path.join(outd, f's{pf:04d}.jpg'); bpy.ops.render.render(write_still=True); print('still', pf, flush=True)
else:
    out = os.environ.get('TS_OUT') or os.path.join(HERE, 'out', 'ep01'); os.makedirs(out, exist_ok=True)
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'ep01.blend'), compress=True); print('SAVED')
