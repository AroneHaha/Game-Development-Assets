# Builds the child protagonist (7-8, ~1.20 m) from a copy of the mother's rig: same camera, lights, toon shader.
# usage: blender -b protagonist_mother.blend --python build_ch.py -- <out.blend> <ch_pose.py>
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix, Euler

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT_BLEND, POSE_PY = ARGS[0], ARGS[1]
K = 0.655          # body scale vs the mother
H = 1.38           # extra head scale on top of K (child proportions, ~4.4 heads)
PIV = Vector((0.0, 0.0, 1.385))   # head scale pivot (jaw / neck), mother space

sc = bpy.data.scenes['MotherSprite']; sc.name = 'ChildSprite'
for coll in (bpy.data.objects, bpy.data.materials, bpy.data.meshes, bpy.data.cameras, bpy.data.lights,
             bpy.data.armatures, bpy.data.worlds):
    for x in list(coll):
        if x.name.startswith('MO_'): x.name = 'CH_' + x.name[3:]
O = bpy.data.objects
rig = O['CH_Rig']
rig.rotation_euler = (0, 0, 0); rig.location = (0, 0, 0)
rig.data.pose_position = 'REST'
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
bpy.context.view_layer.update()
S = rig.matrix_world.to_scale().z

for n in (['BustL', 'BustR', 'Ponytail', 'PonyLockC', 'PonyLockL', 'PonyLockR', 'UnderSkirt', 'GloveCuffL', 'GloveCuffR']
          + [f'{p}{s}' for p in ('TailCoatBack', 'TailCoatFront', 'TailHemCoatBack', 'TailHemCoatFront') for s in 'LR']):
    bpy.data.objects.remove(O['CH_' + n], do_unlink=True)

def attach(ob, bone):
    B = rig.data.bones[bone]
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = bone
    ob.matrix_parent_inverse = (rig.matrix_world @ B.matrix_local @ Matrix.Translation((0, B.length, 0))).inverted()

def bake(ob):
    """Move an object's world transform into its mesh so it can be re-parented freely."""
    ob.data.transform(ob.matrix_world); ob.parent = None; ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)

def wscale(ob, c, s):
    Mw = ob.matrix_world; Mi = Mw.inverted(); c = Vector(c)
    for v in ob.data.vertices:
        d = (Mw @ v.co) - c
        v.co = Mi @ (c + Vector((d.x * s[0], d.y * s[1], d.z * s[2])))
    if s[0] * s[1] * s[2] < 0: ob.data.flip_normals()

def bbox(ob):
    pts = [ob.matrix_world @ Vector(b) for b in ob.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])

G = dict(linen=1, sleeve=2, shorts=3, boots=4, sash=5, slate=6, feather=7, trim=8, skin=10, hair=11, eye=12)
def gid(ob, g): ob.color = (G[g] / 16.0, 0.2, 0.2, 1.0)

def mk(name, verts, faces, m, g, bone=None, smooth=True, subsurf=0, solid=0.0):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.validate()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth
    me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); gid(ob, g)
    if solid:
        md = ob.modifiers.new('Solidify', 'SOLIDIFY'); md.thickness = solid; md.offset = 1.0
    if subsurf:
        md = ob.modifiers.new('Subsurf', 'SUBSURF'); md.levels = subsurf; md.render_levels = subsurf
    if bone: attach(ob, bone)
    return ob

def loft(name, cx, cy, rings, m, g, bone, seg=20, caps=(True, True), subsurf=1, solid=0.0):
    V, F = [], []
    for z, rx, ry in rings:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            V.append((cx + rx * math.cos(a), cy + ry * math.sin(a), z))
    R = len(rings)
    for k in range(R - 1):
        for i in range(seg):
            j = (i + 1) % seg
            F.append((k * seg + i, k * seg + j, (k + 1) * seg + j, (k + 1) * seg + i))
    for cap, k in ((caps[0], 0), (caps[1], R - 1)):
        if cap:
            V.append((cx, cy, rings[k][0])); c0 = len(V) - 1
            F += [(k * seg + i, k * seg + (i + 1) % seg, c0) for i in range(seg)]
    return mk(name, V, F, m, g, bone, subsurf=subsurf, solid=solid)

def ell(name, c, r, m, g, bone, rot=(0, 0, 0), keep=None, solid=0.0, u=20, v=12, smooth=True):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    if keep: bmesh.ops.delete(bm, geom=[x for x in bm.verts if not keep(x.co)], context='VERTS')
    bmesh.ops.scale(bm, vec=r, verts=bm.verts)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Euler(rot).to_matrix())
    bmesh.ops.translate(bm, vec=Vector(c), verts=bm.verts)
    V = [x.co.copy() for x in bm.verts]; idx = {x: i for i, x in enumerate(bm.verts)}
    F = [tuple(idx[x] for x in f.verts) for f in bm.faces]; bm.free()
    return mk(name, V, F, m, g, bone, solid=solid, smooth=smooth)

def panel(name, zt, zb, rt, rb, a0, a1, m, g, bone, sy=0.74, segs=12, rows=5, solid=0.008, wave=0.0):
    """Hanging tunic panel: a slice of a flared cone (angles in degrees, 0 = her left, 270 = front)."""
    V, F = [], []
    for k in range(rows + 1):
        t = k / rows; z = zt + (zb - zt) * t; r = rt + (rb - rt) * t
        for i in range(segs + 1):
            a = math.radians(a0 + (a1 - a0) * i / segs)
            rr = r * (1 + wave * t * math.sin(a * 7))
            V.append((rr * math.cos(a), rr * sy * math.sin(a), z))
    for k in range(rows):
        for i in range(segs):
            F.append((k * (segs + 1) + i, k * (segs + 1) + i + 1, (k + 1) * (segs + 1) + i + 1, (k + 1) * (segs + 1) + i))
    return mk(name, V, F, m, g, bone, solid=solid, subsurf=1)

# ---------- materials (keep the mother's toon ramps; shorts darker charcoal-slate, child skin ivory) ----------
def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def mat(name, cols, src):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials[src].copy(); m.name = name
    cr = next(n for n in m.node_tree.nodes if n.type == 'VALTORGB').color_ramp
    for e, c in zip(cr.elements, cols): e.color = (*[lin(v) for v in c], 1.0)
    return m
mat('CH_Shorts', [(30, 32, 42), (46, 49, 62), (66, 70, 86)], 'CH_Trousers')
mat('CH_Hair', [(188, 184, 214), (234, 234, 245), (250, 250, 254)], 'CH_Hair')
mat('CH_Skin', [(226, 178, 160), (248, 222, 204), (255, 240, 228)], 'CH_Skin')

# ---------- legs: bare, slimmer; dark shorts; short laced ankle boots ----------
for n in ('ThighL', 'ThighR', 'KneeL', 'KneeR', 'ShinL', 'ShinR'):
    o = O['CH_' + n]; a, b = bbox(o); wscale(o, ((a.x + b.x) / 2, (a.y + b.y) / 2, 0), (0.80, 0.80, 1))
    o.data.materials[0] = bpy.data.materials['CH_Skin']; gid(o, 'skin')
O['CH_Pelvis'].data.materials[0] = bpy.data.materials['CH_Shorts']; gid(O['CH_Pelvis'], 'shorts')
for side, sx in (('L', 1), ('R', -1)):
    x = sx * 0.08 * S
    loft(f'CH_Shorts{side}', x, 0, [(0.90, 0.080, 0.076), (0.78, 0.078, 0.074), (0.60, 0.074, 0.070), (0.530, 0.072, 0.068)],
         'CH_Shorts', 'shorts', f'Thigh.{side}', caps=(False, False), solid=0.006)
    sh, cu = O[f'CH_BootShaft{side}'], O[f'CH_BootCuff{side}']
    wscale(sh, (0, 0, 0.069), (1, 1, 0.45))
    a, b = bbox(cu); wscale(cu, (0, 0, a.z), (1, 1, 0.7)); a, b = bbox(cu)
    for v in cu.data.vertices: v.co += cu.matrix_world.inverted().to_3x3() @ Vector((0, 0, 0.165 - a.z))
    gid(sh, 'boots'); gid(cu, 'boots'); gid(O[f'CH_Foot{side}'], 'boots'); gid(O[f'CH_Sole{side}'], 'boots')
    # laces down the boot front
    o = ell(f'CH_Laces{side}', (x, -0.052, 0.125), (0.012, 0.006, 0.042), 'CH_Lash', 'trim', f'Shin.{side}')

# ---------- sleeves rolled to the elbow over bare forearms ----------
for side, sx in (('L', 1), ('R', -1)):
    fa = O[f'CH_Forearm{side}']; a, b = bbox(fa)
    wscale(fa, ((a.x + b.x) / 2, (a.y + b.y) / 2, 0), (0.62, 0.62, 1))
    fa.data.materials[0] = bpy.data.materials['CH_Skin']; gid(fa, 'skin')
    x = sx * 0.165 * S
    loft(f'CH_SleeveRoll{side}', x, 0, [(1.040, 0.050, 0.050), (1.020, 0.058, 0.058), (0.995, 0.057, 0.057),
                                        (0.982, 0.050, 0.050)], 'CH_Linen', 'sleeve', f'Forearm.{side}',
         caps=(False, False), solid=0.006)
    gid(O[f'CH_UpperArm{side}'], 'sleeve'); gid(O[f'CH_ElbowJoint{side}'], 'sleeve')

# ---------- tunic: cream panels to mid-thigh over a pale slate under-tunic (slit on her left side) ----------
ZT, ZB, ZBS = 0.965, 0.665, 0.615
for name, a0, a1, bone in (('FrontR', 182, 272, 'CoatFront.R'), ('FrontL', 268, 332, 'CoatFront.L'),
                           ('BackL', 22, 92, 'CoatBack.L'), ('BackR', 88, 182, 'CoatBack.R')):
    panel(f'CH_Tunic{name}', ZT, ZB, 0.130, 0.188, a0, a1, 'CH_Linen', 'linen', bone, wave=0.03)
    panel(f'CH_TunicHem{name}', ZB + 0.03, ZB - 0.002, 0.181, 0.190, a0, a1, 'CH_Embroidery', 'trim', bone,
          rows=1, solid=0.010)
for name, a0, a1, bone in (('FrontR', 176, 274, 'CoatFront.R'), ('FrontL', 266, 366, 'CoatFront.L'),
                           ('BackL', -6, 94, 'CoatBack.L'), ('BackR', 86, 184, 'CoatBack.R')):
    panel(f'CH_Under{name}', ZT - 0.01, ZBS, 0.124, 0.176, a0, a1, 'CH_Skirt', 'slate', bone)
    panel(f'CH_UnderHem{name}', ZBS + 0.022, ZBS - 0.002, 0.171, 0.178, a0, a1, 'CH_Embroidery', 'trim', bone,
          rows=1, solid=0.009)
gid(O['CH_Torso'], 'linen')

# ---------- sash knot and tails move to her LEFT hip ----------
for n in ('SashKnot', 'SashEndA', 'SashEndB'):
    o = O['CH_' + n]; bake(o)
    for v in o.data.vertices: v.co.x = -v.co.x
    o.data.flip_normals()
    attach(o, 'Hips' if n == 'SashKnot' else 'CoatFront.L')
for n in ('SashEndA', 'SashEndB'):
    wscale(O['CH_' + n], (0, 0, 0.976), (1, 1, 0.72))     # short tails ending near the tunic hem

# ---------- hair: fluffy chin-to-shoulder length, flipped-out tips, stray strand; feather clasp on her LEFT ----------
bpy.data.objects.remove(O['CH_FeatherClasp'], do_unlink=True)
# small silver feather clip lying flat on the left side of her head at the temple, tip pointing up and back
fc = ell('CH_FeatherClasp', (0.104, -0.050, 1.556), (0.007, 0.017, 0.046), 'CH_Feather', 'feather', 'Head',
         rot=(-0.62, 0.0, 0.18), u=12, v=10)
ell('CH_FeatherSpine', (0.110, -0.050, 1.556), (0.003, 0.004, 0.044), 'CH_Lash', 'trim', 'Head',
    rot=(-0.62, 0.0, 0.18), u=8, v=6)

def flare(ob, z0, k):
    """Push the lower part of a hair piece outward from the head axis (wavy, fluffy tips)."""
    Mw = ob.matrix_world; Mi = Mw.inverted()
    for v in ob.data.vertices:
        w = Mw @ v.co
        if w.z < z0:
            d = Vector((w.x, w.y - 0.02, 0)); n = d.length or 1
            w = w + d / n * (z0 - w.z) * k
            v.co = Mi @ w
for n, z0, k in (('SideLockL', 1.42, 0.22), ('SideLockR', 1.42, 0.22), ('BackLockL', 1.42, 0.30),
                 ('BackLockR', 1.42, 0.30)):
    flare(O['CH_' + n], z0, k)
for i in range(5):                                   # swept bangs end around the eyes, not the chin
    o = O[f'CH_Bang{i}']; a, b = bbox(o); wscale(o, (0, 0, b.z), (1, 1, 0.70))
    for v in o.data.vertices: v.co += o.matrix_world.inverted().to_3x3() @ Vector((0, 0.020, -0.016))
for side, sx in (('L', 1), ('R', -1)):               # fluffy volume over the ears, flicking out at the jaw
    o = ell(f'CH_SideFluff{side}', (sx * 0.097, 0.0, 1.43), (0.050, 0.086, 0.108), 'CH_Hair', 'hair', 'Head',
            rot=(0, sx * 0.22, 0))
    flare(o, 1.42, 0.45)
back = ell('CH_BackHair', (0, 0.030, 1.505), (0.126, 0.122, 0.180), 'CH_Hair', 'hair', None,
           keep=lambda co: co.y > -0.25 and co.z < 0.92, u=24, v=14)
flare(back, 1.44, 0.5)
Mw = back.matrix_world; Mi = Mw.inverted()
for v in back.data.vertices:                         # wavy bottom edge
    w = Mw @ v.co
    if w.z < 1.40:
        w.z += 0.014 * math.sin(7 * math.atan2(w.y, w.x)) * (1.40 - w.z) / 0.06
        v.co = Mi @ w
back.modifiers.new('Solidify', 'SOLIDIFY').thickness = 0.01
tips = []
# stray strand curling up from the crown, and a messy lock over the right bang
ahoge = ell('CH_Ahoge', (0.012, 0.010, 1.692), (0.010, 0.040, 0.012), 'CH_Hair', 'hair', 'Head', rot=(0.9, 0, 0.4))
ell('CH_Ahoge2', (-0.010, 0.038, 1.705), (0.009, 0.030, 0.010), 'CH_Hair', 'hair', 'Head', rot=(-0.5, 0, -0.5))
for o in (back, *tips):
    o.parent = rig; o.matrix_parent_inverse = rig.matrix_world.inverted()

# ---------- child head proportions: scale everything on the head around the jaw ----------
HEADED = [o for o in sc.objects if o.parent_bone == 'Head' or o in tips or o is back]
for o in HEADED:
    if o.type == 'MESH':
        wscale(o, PIV, (H, H, H))
    elif o.type == 'EMPTY':
        p = o.matrix_world.translation.copy(); mw = o.matrix_world.copy()
        mw.translation = PIV + (p - PIV) * H; o.matrix_world = mw
def hsp(p): return PIV + (Vector(p) - PIV) * H

# hair-tip chain behind the head
bpy.context.view_layer.objects.active = rig; rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = rig.data.edit_bones
pts = [hsp(p) for p in ((0, 0.05, 1.60), (0, 0.11, 1.47), (0, 0.13, 1.39), (0, 0.13, 1.32))]
for i in range(3):
    e = eb[f'Pony.0{i + 1}']; e.use_connect = False
    e.head = pts[i] / S; e.tail = pts[i + 1] / S
    e.use_connect = i > 0
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()

# back hair: top follows the head, lower part rides the springy chain; tips hang off the last bone
md = back.modifiers.new('Armature', 'ARMATURE'); md.object = rig; back.modifiers.move(len(back.modifiers) - 1, 0)
vh, v2, v3 = (back.vertex_groups.new(name=n) for n in ('Head', 'Pony.02', 'Pony.03'))
zt, zm = hsp((0, 0, 1.47)).z, hsp((0, 0, 1.36)).z
for v in back.data.vertices:
    z = (back.matrix_world @ v.co).z
    t = min(max((zt - z) / (zt - zm), 0.0), 1.0)
    vh.add([v.index], 1 - t, 'REPLACE')
    if t > 0: (v3 if t > 0.75 else v2).add([v.index], t, 'REPLACE')
for o in tips:
    bake(o); attach(o, 'Pony.03')

# ---------- final size: ~1.20 m child ----------
rig.scale = (S * K, S * K, S * K)
bpy.context.view_layer.update()
rig.data.pose_position = 'POSE'
for t in list(bpy.data.texts): bpy.data.texts.remove(t)
bpy.data.texts.new('ch_pose.py').write(open(POSE_PY, encoding='utf-8').read())
bpy.data.materials['CH_ID'].use_fake_user = True
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, copy=False)
top = max((o.matrix_world @ Vector(c)).z for o in sc.objects if o.type == 'MESH' for c in o.bound_box)
print("BUILT", OUT_BLEND, "top", round(top, 3), "objects", len(sc.objects))
