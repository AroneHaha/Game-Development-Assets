# Builds the armoured mentor from a copy of the father's rig (camera, lights, toon shader), scaled to 1.85 m at the end.
# usage: blender -b protagonist_father.blend --python build_mn.py -- <out.blend> <mn_pose.py>
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix, Euler

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT_BLEND, POSE_PY = ARGS[0], ARGS[1]

sc = bpy.data.scenes['FatherSprite']; sc.name = 'MentorSprite'
for coll in (bpy.data.objects, bpy.data.materials, bpy.data.meshes, bpy.data.cameras, bpy.data.lights,
             bpy.data.armatures, bpy.data.worlds):
    for x in list(coll):
        if x.name.startswith('FA_'): x.name = 'MN_' + x.name[3:]
O = bpy.data.objects
rig = O['MN_Rig']
rig.rotation_euler = (0, 0, 0); rig.location = (0, 0, 0)
rig.data.pose_position = 'REST'
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)

DEL = (['BackHair', 'HairCap', 'SideLockL', 'SideLockR', 'Sash', 'SashEndA', 'SashEndB', 'SashKnot', 'TunicFront',
        'TunicFrontHem', 'CollarTrimL', 'CollarTrimR', 'ShirtInset', 'Collar', 'Torso', 'EyeL', 'BrowL', 'BrowR']
       + [f'Bang{i}' for i in range(5)]
       + [f'{p}{s}' for p in ('TailCoatBack', 'TailCoatFront', 'TailHemCoatBack', 'TailHemCoatFront') for s in 'LR']
       + [f'{p}{s}' for p in ('ShoulderCap', 'SleeveRoll', 'ElbowJoint', 'UpperArm', 'Forearm', 'Hand', 'Thumb',
                              'GloveCuff') for s in 'LR'])
for n in DEL:
    bpy.data.objects.remove(O['MN_' + n], do_unlink=True)

S = rig.matrix_world.to_scale().z           # father rig is scaled up; build in world metres
AX = 0.225                                  # arm axis |x| in world (broader shoulders than the father)

# ---------- bones: wider arms, sash chain becomes the bandage-tail chain on the stump ----------
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = rig.data.edit_bones
for side, sx in (('L', 1), ('R', -1)):
    for b in ('UpperArm', 'Forearm', 'Hand'):
        e = eb[f'{b}.{side}']; e.head.x = sx * AX / S; e.tail.x = sx * AX / S
STUMP_Z = 0.985
for i in range(3):
    e = eb[f'Sash.0{i + 1}']; e.name = f'Wrap.0{i + 1}'
for i in range(3):
    e = eb[f'Wrap.0{i + 1}']
    e.use_connect = False
    e.parent = eb['Forearm.R'] if i == 0 else eb[f'Wrap.0{i}']
    z0 = STUMP_Z - 0.05 * i
    e.head = Vector((-AX, 0.0, z0)) / S; e.tail = Vector((-AX, 0.0, z0 - 0.05)) / S
    e.use_connect = i > 0
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()

def attach(ob, bone):
    B = rig.data.bones[bone]
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = bone
    ob.matrix_parent_inverse = (rig.matrix_world @ B.matrix_local @ Matrix.Translation((0, B.length, 0))).inverted()

# ---------- materials (3-band toon from the father's shader; metal gets 4 bands + specular) ----------
def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def mat(name, cols, src='MN_Vest'):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials[src].copy(); m.name = name
    cr = next(n for n in m.node_tree.nodes if n.type == 'VALTORGB').color_ramp
    pos = [0.0, 0.2, 0.55] if len(cols) == 3 else [0.0, 0.18, 0.45, 0.82]
    while len(cr.elements) < len(cols): cr.elements.new(0.95)
    while len(cr.elements) > len(cols): cr.elements.remove(cr.elements[-1])
    for e, p, c in zip(cr.elements, pos, cols):
        e.position = p; e.color = (*[lin(v) for v in c], 1.0)
    return m

mat('MN_Plate',   [(50, 53, 60), (94, 98, 106), (138, 142, 150), (216, 220, 226)])
mat('MN_Buckle',  [(52, 58, 76), (122, 130, 148), (176, 184, 198), (240, 244, 250)])
mat('MN_Leather', [(56, 36, 24), (92, 62, 40), (126, 90, 60)])
mat('MN_Bracer',  [(48, 33, 24), (80, 57, 40), (108, 80, 56)])
mat('MN_Glove',   [(18, 18, 22), (32, 32, 38), (50, 50, 58)])
mat('MN_Bandage', [(150, 144, 134), (204, 199, 188), (234, 231, 222)])
mat('MN_HairFade', [(64, 60, 68), (86, 82, 90), (104, 99, 104)])
mat('MN_Brow',    [(40, 40, 48), (56, 56, 64), (70, 70, 78)])
mat('MN_Skin',    [(104, 60, 40), (146, 94, 62), (190, 134, 92)])          # deep warm brown: umber shadow, bronze highlight
mat('MN_Hair',    [(92, 92, 104), (142, 143, 148), (182, 183, 186)])
mat('MN_Trousers', [(24, 24, 28), (40, 40, 46), (60, 60, 68)])
mat('MN_Boots',   [(26, 21, 19), (44, 36, 31), (66, 54, 45)])
mat('MN_EyeViolet', [(40, 40, 46), (70, 70, 78), (96, 96, 104)]).name = 'MN_EyeGray'

# ---------- ID groups (pixel pass creases): see mn_pixelize.py ----------
G = dict(trousers=1, boots=2, plate=3, leather=4, glove=5, bandage=6, pauldron=7, trim=8, fade=9, skin=10,
         hair=11, eye=12, pec=13)
def gid(ob, g): ob.color = (G[g] / 16.0, 0.2, 0.2, 1.0)
for o in sc.objects:
    if o.type != 'MESH': continue
    n = o.name[3:]
    if n.startswith(('Pelvis', 'Thigh', 'Knee', 'Shin')): gid(o, 'trousers')
    elif n.startswith(('Boot', 'Foot', 'Sole')): gid(o, 'boots')

# ---------- mesh helpers (all built in world space, rest pose, facing -Y; +X = his left) ----------
def mk(name, verts, faces, m, g, bone=None, smooth=True, subsurf=0, solid=0.0):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.validate()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth
    me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); gid(ob, g)
    if solid:
        md = ob.modifiers.new('Solidify', 'SOLIDIFY'); md.thickness = solid; md.offset = 1.0
    if subsurf:
        md = ob.modifiers.new('Subsurf', 'SUBSURF'); md.levels = subsurf; md.render_levels = subsurf
    if bone: attach(ob, bone)
    return ob

def se(a, n):
    c, s = math.cos(a), math.sin(a)
    return math.copysign(abs(c) ** (2 / n), c), math.copysign(abs(s) ** (2 / n), s)

def loft(name, cx, cy, rings, m, g, bone, seg=24, n=2.0, caps=(True, True), subsurf=1, solid=0.0):
    """Vertical tube; rings = (z, rx, ry_front, ry_back[, dy])."""
    V, F = [], []
    for r in rings:
        z, rx, ryf, ryb = r[:4]; dy = r[4] if len(r) > 4 else 0.0
        for i in range(seg):
            c, s = se(2 * math.pi * i / seg, n)
            V.append((cx + rx * c, cy + dy - (ryf if s > 0 else ryb) * s, z))
    R = len(rings)
    for k in range(R - 1):
        for i in range(seg):
            j = (i + 1) % seg
            F.append((k * seg + i, k * seg + j, (k + 1) * seg + j, (k + 1) * seg + i))
    for cap, k in ((caps[0], 0), (caps[1], R - 1)):
        if cap:
            z = rings[k][0]; V.append((cx, cy + (rings[k][4] if len(rings[k]) > 4 else 0.0), z)); c0 = len(V) - 1
            for i in range(seg):
                F.append((k * seg + i, k * seg + (i + 1) % seg, c0))
    return mk(name, V, F, m, g, bone, subsurf=subsurf, solid=solid)

def ell(name, c, r, m, g, bone, rot=(0, 0, 0), keep=None, solid=0.0, u=24, v=14):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    if keep:
        bmesh.ops.delete(bm, geom=[x for x in bm.verts if not keep(x.co)], context='VERTS')
    bmesh.ops.scale(bm, vec=r, verts=bm.verts)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Euler(rot).to_matrix())
    bmesh.ops.translate(bm, vec=Vector(c), verts=bm.verts)
    V = [x.co.copy() for x in bm.verts]; idx = {x: i for i, x in enumerate(bm.verts)}
    F = [tuple(idx[x] for x in f.verts) for f in bm.faces]; bm.free()
    return mk(name, V, F, m, g, bone, solid=solid)

def box(name, c, d, m, g, bone, rot=(0, 0, 0), bev=0.006):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=d, verts=bm.verts)
    if bev: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, profile=0.5, affect='EDGES',
                            clamp_overlap=True)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Euler(rot).to_matrix())
    bmesh.ops.translate(bm, vec=Vector(c), verts=bm.verts)
    V = [x.co.copy() for x in bm.verts]; idx = {x: i for i, x in enumerate(bm.verts)}
    F = [tuple(idx[x] for x in f.verts) for f in bm.faces]; bm.free()
    return mk(name, V, F, m, g, bone)

def band(name, cx, cy, zt, zb, rt, rb, a0, a1, m, g, bone, seg=16, sy=1.0, solid=0.01):
    """Open partial cone around a vertical axis (pauldron lames); angles in degrees from +X."""
    V, F = [], []
    for z, r in ((zt, rt), (zb, rb)):
        for i in range(seg + 1):
            a = math.radians(a0 + (a1 - a0) * i / seg)
            V.append((cx + r * math.cos(a), cy + r * sy * math.sin(a), z))
    for i in range(seg):
        F.append((i, i + 1, seg + 2 + i, seg + 1 + i))
    return mk(name, V, F, m, g, bone, solid=solid, subsurf=1)

def wscale(ob, c, s):
    Mw = ob.matrix_world; Mi = Mw.inverted(); c = Vector(c)
    for v in ob.data.vertices:
        w = Mw @ v.co; d = w - c
        v.co = Mi @ (c + Vector((d.x * s[0], d.y * s[1], d.z * s[2])))

def bbox(ob):
    pts = [ob.matrix_world @ Vector(b) for b in ob.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])

# ---------- heavier body: thicker legs, neck, jaw ----------
for n, s in (('ThighL', 1.13), ('ThighR', 1.13), ('KneeL', 1.13), ('KneeR', 1.13), ('ShinL', 1.10), ('ShinR', 1.10),
             ('BootShaftL', 1.07), ('BootShaftR', 1.07), ('BootCuffL', 1.07), ('BootCuffR', 1.07)):
    o = O['MN_' + n]; a, b = bbox(o); wscale(o, ((a.x + b.x) / 2, (a.y + b.y) / 2, 0), (s, s, 1))
for n in ('FootL', 'FootR', 'SoleL', 'SoleR'):
    o = O['MN_' + n]; a, b = bbox(o); wscale(o, ((a.x + b.x) / 2, 0, 0), (1.08, 1.04, 1))
wscale(O['MN_Pelvis'], (0, 0, 0), (1.08, 1.08, 1))
wscale(O['MN_Neck'], (0, 0, 0), (1.25, 1.25, 1))
wscale(O['MN_Jaw'], (0, 0, 0), (1.07, 1.0, 1))

# ---------- breastplate + high collar ----------
PN = 2.6
PLATE = [(0.992, 0.150, 0.112, 0.106), (1.03, 0.153, 0.118, 0.108), (1.10, 0.160, 0.126, 0.112),
         (1.18, 0.170, 0.136, 0.117), (1.26, 0.176, 0.140, 0.120), (1.33, 0.172, 0.130, 0.116),
         (1.39, 0.152, 0.112, 0.104), (1.43, 0.118, 0.090, 0.090), (1.448, 0.085, 0.075, 0.078)]
loft('MN_Breastplate', 0, 0, PLATE, 'MN_Plate', 'plate', 'Chest', seg=32, n=PN)
loft('MN_PlateLip', 0, 0, [(1.002, 0.156, 0.118, 0.111), (0.988, 0.153, 0.115, 0.109)], 'MN_Plate', 'plate',
     'Chest', seg=32, n=PN, caps=(False, False), solid=0.006)
loft('MN_Gorget', 0, 0.004, [(1.415, 0.082, 0.084, 0.080), (1.45, 0.076, 0.078, 0.074), (1.488, 0.073, 0.072, 0.071)],
     'MN_Plate', 'plate', 'Chest', seg=28, caps=(False, False), solid=0.008)

def plate_pt(z, a, off):
    zs = [r[0] for r in PLATE]; z = min(max(z, zs[0]), zs[-1])
    k = max(i for i in range(len(zs) - 1) if zs[i] <= z) if z < zs[-1] else len(zs) - 2
    t = (z - zs[k]) / (zs[k + 1] - zs[k])
    hw, df, db = [PLATE[k][j] + (PLATE[k + 1][j] - PLATE[k][j]) * t for j in (1, 2, 3)]
    c, s = se(math.radians(a), PN)
    return Vector(((hw + off) * c, -((df if s > 0 else db) + off) * s, z))

# muscle-cuirass relief on the plate front: pecs with a lower edge, a centre keel and an ab bulge
PECS = []
for sx in (1, -1):
    c, r, rz = Vector((sx * 0.076, -0.098, 1.258)), Vector((0.090, 0.062, 0.076)), sx * 0.20
    ell(f'MN_Pec{"L" if sx > 0 else "R"}', c, r, 'MN_Plate', 'pec', 'Chest', rot=(0.12, 0, rz),
        keep=lambda co: co.y < 0.25)
    PECS.append((c, r, Euler((0.12, 0, rz)).to_matrix()))
ell('MN_AbPlate', (0, -0.086, 1.100), (0.118, 0.050, 0.088), 'MN_Plate', 'plate', 'Chest', keep=lambda co: co.y < 0.3)
PECS.append((Vector((0, -0.086, 1.100)), Vector((0.118, 0.050, 0.088)), Matrix.Identity(3)))
ell('MN_Keel', (0, -0.142, 1.20), (0.012, 0.016, 0.150), 'MN_Plate', 'plate', 'Chest')

def above_relief(p, N, off):
    # push a strap point out along the plate normal until it clears the pec / ab relief
    for _ in range(40):
        if not any(((M.transposed() @ (p - c)) / 1.0).x ** 2 / (r.x + off) ** 2
                   + (M.transposed() @ (p - c)).y ** 2 / (r.y + off) ** 2
                   + (M.transposed() @ (p - c)).z ** 2 / (r.z + off) ** 2 < 1.0 for c, r, M in PECS):
            return p
        p = p + N * 0.002
    return p

def strap(name, z0, a0, z1, a1, w, buckle_t=None, steps=26, off=0.009):
    P = [plate_pt(z0 + (z1 - z0) * i / steps, a0 + (a1 - a0) * i / steps, off) for i in range(steps + 1)]
    P = [above_relief(p, Vector((p.x, p.y, 0)).normalized(), 0.008) for p in P]
    V, F, frames = [], [], []
    for i, p in enumerate(P):
        T = (P[min(i + 1, steps)] - P[max(i - 1, 0)]).normalized()
        N = Vector((p.x, p.y, 0)).normalized()
        B = T.cross(N).normalized()
        frames.append((p, T, N, B))
        V += [p + B * w / 2, p - B * w / 2]
    for i in range(steps):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    mk(name, V, F, 'MN_Leather', 'leather', 'Chest', solid=0.005)
    if buckle_t is not None:
        p, T, N, B = frames[int(buckle_t * steps)]
        hb, ht, hn = w * 0.62, 0.016, 0.009
        V = [p + B * x + T * y + N * zz for zz in (0.0, hn) for y in (-ht, ht) for x in (-hb, hb)]
        F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        mk(name + 'Buckle', V, F, 'MN_Buckle', 'trim', 'Chest', smooth=False)

# crossed straps: right shoulder -> left hip (wider, buckled) and left shoulder -> right hip, front and back
strap('MN_StrapA', 1.425, 116, 1.0, 34, 0.044)
strap('MN_StrapB', 1.425, 64, 1.02, 148, 0.036)
# the straps cross on the keel at about z 1.30: two stacked buckles join them there
for i, z in enumerate((1.334, 1.262)):        # ~1.5 px apart so they read as two
    p = above_relief(plate_pt(z, 90, 0.0), Vector((0, -1, 0)), 0.016)
    p.y = min(p.y, -0.142 - 0.016 * math.sqrt(max(0.0, 1 - ((z - 1.20) / 0.150) ** 2)) - 0.010)    # clear the keel
    box(f'MN_ChestBuckle{i + 1}', p, (0.040, 0.012, 0.028), 'MN_Buckle', 'trim', 'Chest', bev=0.003)
strap('MN_StrapABack', 1.425, -116, 1.0, -34, 0.044)
strap('MN_StrapBBack', 1.425, -64, 1.02, -148, 0.036)

# ---------- pauldrons: a low cap over the top of the shoulder plus two short lames (3 plates); deltoid and bicep stay bare ----------
for side, sx in (('L', 1), ('R', -1)):
    ell(f'MN_Pauldron{side}', (sx * 0.228, 0.0, 1.385), (0.088, 0.095, 0.058), 'MN_Plate', 'pauldron', 'Chest',
        rot=(0, -sx * 0.35, 0), keep=lambda co: co.z > -0.10, solid=0.010)
    ell(f'MN_PauldronRim{side}', (sx * 0.228, 0.0, 1.385), (0.092, 0.099, 0.061), 'MN_Plate', 'pauldron', 'Chest',
        rot=(0, -sx * 0.35, 0), keep=lambda co: -0.10 < co.z < 0.12, solid=0.006)
    a0, a1 = (-100, 100) if sx > 0 else (80, 280)
    band(f'MN_Lame1{side}', sx * AX, 0, 1.377, 1.348, 0.071, 0.075, a0, a1, 'MN_Plate', 'pauldron', f'UpperArm.{side}')
    b0, b1 = (-75, 75) if sx > 0 else (105, 255)          # narrower arc: only the outer shoulder
    band(f'MN_Lame2{side}', sx * (AX + 0.010), 0, 1.354, 1.326, 0.080, 0.084, b0, b1, 'MN_Plate', 'pauldron',
         f'UpperArm.{side}')

# ---------- muscular bare arms ----------
UPPER = [(1.405, 0.040, 0.040, 0.040), (1.375, 0.052, 0.050, 0.050), (1.30, 0.049, 0.048, 0.048),
         (1.22, 0.046, 0.046, 0.046), (1.15, 0.042, 0.042, 0.042), (1.10, 0.039, 0.039, 0.039),
         (1.072, 0.036, 0.036, 0.036)]
for side, sx in (('L', 1), ('R', -1)):
    b = f'UpperArm.{side}'
    loft(f'MN_UpperArm{side}', sx * AX, 0, UPPER, 'MN_Skin', 'skin', b)
    ell(f'MN_Deltoid{side}', (sx * (AX + 0.020), -0.004, 1.335), (0.060, 0.068, 0.078), 'MN_Skin', 'skin', b,
        rot=(0, sx * 0.22, 0))
    ell(f'MN_Bicep{side}', (sx * (AX + 0.004), -0.028, 1.228), (0.051, 0.050, 0.080), 'MN_Skin', 'skin', b,
        rot=(-0.08, 0, 0))
    ell(f'MN_Tricep{side}', (sx * (AX + 0.010), 0.024, 1.248), (0.049, 0.047, 0.094), 'MN_Skin', 'skin', b,
        rot=(0.06, 0, 0))
    ell(f'MN_Brachio{side}', (sx * (AX + 0.014), -0.010, 1.072), (0.036, 0.034, 0.058), 'MN_Skin', 'skin',
        f'Forearm.{side}', rot=(0, sx * 0.12, 0))

# left forearm, leather vambrace, black fingerless glove
loft('MN_ForearmL', AX, 0, [(1.112, 0.040, 0.040, 0.040), (1.085, 0.047, 0.047, 0.046), (1.05, 0.051, 0.050, 0.048),
                            (1.00, 0.047, 0.046, 0.045), (0.95, 0.040, 0.039, 0.039), (0.905, 0.035, 0.034, 0.034),
                            (0.893, 0.032, 0.031, 0.031)], 'MN_Skin', 'skin', 'Forearm.L')
loft('MN_VambraceL', AX, 0, [(1.048, 0.055, 0.054, 0.053), (1.035, 0.057, 0.056, 0.055), (0.985, 0.053, 0.052, 0.051),
                             (0.935, 0.047, 0.046, 0.046), (0.905, 0.043, 0.042, 0.042), (0.897, 0.041, 0.040, 0.040)],
     'MN_Bracer', 'leather', 'Forearm.L', caps=(False, False), solid=0.005)
ell('MN_GloveL', (AX, -0.004, 0.848), (0.031, 0.027, 0.050), 'MN_Glove', 'glove', 'Hand.L')
ell('MN_ThumbL', (AX - 0.020, -0.020, 0.845), (0.012, 0.014, 0.025), 'MN_Glove', 'glove', 'Hand.L', rot=(0.2, 0, 0))
ell('MN_FingersL', (AX, -0.010, 0.802), (0.027, 0.022, 0.022), 'MN_Skin', 'skin', 'Hand.L')

# right arm ends below the elbow: skin stub under a dirty bandage with two ragged hanging tails
loft('MN_StumpR', -AX, 0, [(1.112, 0.040, 0.040, 0.040), (1.085, 0.047, 0.047, 0.046), (1.05, 0.049, 0.048, 0.047),
                           (1.00, 0.045, 0.044, 0.044), (0.988, 0.030, 0.030, 0.030)], 'MN_Skin', 'skin', 'Forearm.R')
loft('MN_BandageR', -AX, 0, [(1.138, 0.050, 0.050, 0.049), (1.10, 0.055, 0.055, 0.053), (1.05, 0.056, 0.055, 0.054),
                             (1.005, 0.053, 0.052, 0.051), (0.988, 0.046, 0.045, 0.045), (0.978, 0.030, 0.030, 0.030)],
     'MN_Bandage', 'bandage', 'Forearm.R', caps=(True, True))
for i, (z, tilt) in enumerate(((1.112, 0.18), (1.062, -0.16), (1.018, 0.14))):
    o = loft(f'MN_BandageWrap{i}', 0, 0, [(0.008, 0.058, 0.058, 0.057), (-0.008, 0.058, 0.058, 0.057)], 'MN_Bandage',
             'bandage', None, caps=(False, False), subsurf=0)
    for v in o.data.vertices:
        v.co = Euler((tilt, tilt * 0.6, 0)).to_matrix() @ v.co + Vector((-AX, 0, z))
    attach(o, 'Forearm.R')

def tail(name, x0, y0, length, w0, w1, yaw, rows=8):
    V, F = [], []
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    for k in range(rows + 1):
        t = k / rows; z = STUMP_Z + 0.004 - length * t; w = w0 + (w1 - w0) * t
        if k == rows: z -= 0.0
        c = Vector((x0, y0, z))
        V += [c + d * w / 2, c - d * w / 2]
    V[-2].z -= 0.018; V[-1].z += 0.004          # ragged, torn end
    for k in range(rows):
        F.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
    ob = mk(name, V, F, 'MN_Bandage', 'bandage', None, solid=0.004)
    ob.parent = rig; ob.matrix_parent_inverse = rig.matrix_world.inverted()
    md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = rig
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    vg = [ob.vertex_groups.new(name=f'Wrap.0{i + 1}') for i in range(3)]
    for v in ob.data.vertices:
        u = min(max((STUMP_Z - v.co.z) / 0.05 - 0.5, 0.0), 2.0)   # blend between segment centres
        i = min(int(u), 1); f = u - i
        vg[i].add([v.index], 1 - f, 'REPLACE'); vg[i + 1].add([v.index], f, 'REPLACE')
    return ob

tail('MN_TailA', -AX - 0.014, -0.014, 0.155, 0.024, 0.013, 0.5)
tail('MN_TailB', -AX + 0.016, 0.012, 0.118, 0.019, 0.011, 1.25)

# ---------- double belt, buckles, hip pouches ----------
loft('MN_Belt1', 0, 0, [(0.988, 0.158, 0.121, 0.118), (0.952, 0.158, 0.121, 0.118)], 'MN_Leather', 'leather', 'Hips',
     seg=32, n=2.4, caps=(False, False), solid=0.006)
loft('MN_Belt2', 0, 0, [(0.944, 0.161, 0.124, 0.120), (0.910, 0.161, 0.124, 0.120)], 'MN_Leather', 'leather', 'Hips',
     seg=32, n=2.4, caps=(False, False), solid=0.006)
box('MN_Buckle1', (0.032, -0.128, 0.970), (0.044, 0.012, 0.032), 'MN_Buckle', 'trim', 'Hips', bev=0.003)
box('MN_Buckle2', (0.032, -0.131, 0.927), (0.044, 0.012, 0.030), 'MN_Buckle', 'trim', 'Hips', bev=0.003)
for n, c, d, rz in (('R', (-0.092, -0.130, 0.902), (0.080, 0.048, 0.100), -0.42),     # two larger pouches on his right hip
                    ('R2', (-0.158, -0.074, 0.900), (0.078, 0.046, 0.096), -1.00),
                    ('L', (0.142, -0.086, 0.910), (0.058, 0.040, 0.070), 0.86)):      # one smaller on his left
    box(f'MN_Pouch{n}', c, d, 'MN_Leather', 'leather', 'Hips', rot=(0, 0, rz), bev=0.008)
    fo = Vector((math.sin(rz), -math.cos(rz), 0)) * 0.004
    box(f'MN_PouchFlap{n}', Vector(c) + fo + Vector((0, 0, d[2] * 0.36)), (d[0] * 1.04, d[1] * 1.08, d[2] * 0.34),
        'MN_Bracer', 'leather', 'Hips', rot=(0, 0, rz), bev=0.006)

# ---------- head: grey spiky crew cut over a short fade, dark stern brows, grey eye ----------
cr = O['MN_Cranium']; cmn, cmx = bbox(cr); hc = (cmn + cmx) / 2
CV = [cr.matrix_world @ v.co for v in cr.data.vertices]
CF = [tuple(p.vertices) for p in cr.data.polygons]

def shell(name, s, keep, m, g, solid):
    V = [hc + Vector(((v - hc).x * s[0], (v - hc).y * s[1], (v - hc).z * s[2])) for v in CV]
    F = [f for f in CF if keep(sum((V[i] for i in f), Vector()) / len(f))]
    used = sorted({i for f in F for i in f}); remap = {o: n for n, o in enumerate(used)}
    return mk(name, [V[i] for i in used], [tuple(remap[i] for i in f) for f in F], m, g, 'Head', solid=solid)

HL = 1.713       # hairline height at the forehead
shell('MN_HairFade', (1.03, 1.03, 1.02), lambda c: c.z > 1.585 and not (c.y < -0.062 and c.z < HL + 0.004),
      'MN_HairFade', 'fade', 0.004)
shell('MN_HairTop', (1.07, 1.06, 1.045), lambda c: c.z > HL + (0.006 if c.y > -0.05 else 0.0), 'MN_Hair', 'hair',
      0.010)
random.seed(7)
V, F = [], []
rx, ry, rz = (cmx.x - cmn.x) / 2 * 1.07, (cmx.y - cmn.y) / 2 * 1.06, (cmx.z - cmn.z) / 2 * 1.045
N_SP = 48
for k in range(N_SP):
    yv = 1 - (k + 0.5) / N_SP                     # fibonacci points on the upper part of the skull
    r = math.sqrt(max(0.0, 1 - yv * yv)); th = k * 2.39996
    nrm = Vector((r * math.cos(th), r * math.sin(th), yv))
    p = hc + Vector((nrm.x * rx, nrm.y * ry, nrm.z * rz))
    if p.z < HL + 0.012: continue
    grad = Vector((nrm.x / rx, nrm.y / ry, nrm.z / rz)).normalized()
    d = (grad * 0.55 + Vector((0, 0.32, 0.75))).normalized()
    if p.y < -0.06: d = (grad * 0.4 + Vector((0, -0.05, 1.0))).normalized()    # front spikes stand up
    h = 0.034 + 0.016 * random.random(); br = 0.021 + 0.005 * random.random()
    a = d.orthogonal().normalized(); b = d.cross(a)
    base = p - d * 0.006; i0 = len(V)
    for j in range(5):
        an = 2 * math.pi * j / 5
        V.append(base + (a * math.cos(an) + b * math.sin(an)) * br)
    V.append(p + d * h)
    for j in range(5):
        F.append((i0 + j, i0 + (j + 1) % 5, i0 + 5))
mk('MN_HairSpikes', V, F, 'MN_Hair', 'hair', 'Head', smooth=True)

for side, sx in (('L', 1), ('R', -1)):
    box(f'MN_Brow{side}', (sx * 0.047, -0.116, 1.636), (0.054, 0.012, 0.013), 'MN_Brow', 'eye', 'Head',
        rot=(0, -sx * 0.28, 0), bev=0.003)

# ---------- left-hand socket for the one-handed greatsword (empty; parent the weapon to it later) ----------
hb = rig.data.bones['Hand.L']
sk = bpy.data.objects.new('MN_Socket_LeftHand', None); sk.empty_display_type = 'ARROWS'; sk.empty_display_size = 0.08
sc.collection.objects.link(sk)
sk.parent = rig; sk.parent_type = 'BONE'; sk.parent_bone = 'Hand.L'
sk.matrix_world = Matrix.Translation(rig.matrix_world @ ((hb.head_local + hb.tail_local) / 2))
sk.hide_render = True

# ---------- lip-scar helper on the lower-left (his left) corner of the mouth; the pixel pass draws the scar there ----------
el = O['MN_EyeLoc.L'].matrix_world.translation
ls = bpy.data.objects.new('MN_LipScar', None); ls.empty_display_size = 0.01
sc.collection.objects.link(ls)
ls.parent = rig; ls.parent_type = 'BONE'; ls.parent_bone = 'Head'
ls.matrix_world = Matrix.Translation(Vector((0.016, el.y - 0.006, el.z - 0.064)))
ls.hide_render = True

# ---------- height: 1.85 m from sole to the top of the hair ----------
bpy.context.view_layer.update()
zs = [(o.matrix_world @ Vector(c)).z for o in sc.objects if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
H0 = max(zs) - min(zs)
rig.scale = rig.scale * (1.85 / H0)
bpy.context.view_layer.update()
zs = [(o.matrix_world @ Vector(c)).z for o in sc.objects if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
print("HEIGHT", round(H0, 4), "->", round(max(zs) - min(zs), 4))

# ---------- finish: pose script, purge, save ----------
rig.data.pose_position = 'POSE'
for t in list(bpy.data.texts): bpy.data.texts.remove(t)
bpy.data.texts.new('mn_pose.py').write(open(POSE_PY, encoding='utf-8').read())
bpy.data.materials["MN_ID"].use_fake_user = True
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, copy=False)
print("BUILT", OUT_BLEND, "scale", S, "objects", len(sc.objects))
