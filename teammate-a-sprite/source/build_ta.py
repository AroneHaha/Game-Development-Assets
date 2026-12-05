# Builds Guild Teammate A (frontline vanguard) from a copy of the mentor's rig: same camera, lights, toon shader.
# Left pauldron only, both arms, quilted gambeson sleeves, bandana; scaled to 1.79 m (sole to top of the hair) at the end.
# usage: blender -b mentor.blend --python build_ta.py -- <out.blend> <ta_pose.py>
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT_BLEND, POSE_PY = ARGS[0], ARGS[1]
HEIGHT = 1.79

sc = bpy.data.scenes['MentorSprite']; sc.name = 'TeammateASprite'
for coll in (bpy.data.objects, bpy.data.materials, bpy.data.meshes, bpy.data.cameras, bpy.data.lights,
             bpy.data.armatures, bpy.data.worlds):
    for x in list(coll):
        if x.name.startswith('MN_'): x.name = 'TA_' + x.name[3:]
O = bpy.data.objects
rig = O['TA_Rig']
rig.rotation_euler = (0, 0, 0); rig.location = (0, 0, 0)
rig.data.pose_position = 'REST'
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
bpy.context.view_layer.update()

DEL = ['StumpR', 'BandageR', 'BandageWrap0', 'BandageWrap1', 'BandageWrap2', 'TailA', 'TailB', 'PauldronR',
       'PauldronRimR', 'Lame1R', 'Lame2R', 'Lame1L', 'Lame2L', 'PauldronL', 'PauldronRimL', 'HairFade', 'HairSpikes',
       'HairTop', 'EyeR', 'Breastplate', 'PlateLip', 'Gorget', 'PecL', 'PecR', 'AbPlate', 'Keel', 'StrapA', 'StrapB',
       'StrapABack', 'StrapBBack', 'ChestBuckle1', 'ChestBuckle2', 'Belt1', 'Belt2', 'Buckle1', 'Buckle2', 'PouchL',
       'PouchR', 'PouchR2', 'PouchFlapL', 'PouchFlapR', 'PouchFlapR2', 'VambraceL']
for n in DEL:
    bpy.data.objects.remove(O['TA_' + n], do_unlink=True)

S = rig.matrix_world.to_scale().z           # mentor rig scale; everything below is built in world metres
AX = 0.215                                  # arm axis |x|: a little narrower than the mentor

# ---------- bones: narrower arms, bandana-tail chain on the head, belt-tail chain on the hips ----------
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = rig.data.edit_bones
for side, sx in (('L', 1), ('R', -1)):
    for b in ('UpperArm', 'Forearm', 'Hand'):
        e = eb[f'{b}.{side}']; e.head.x = sx * AX / S; e.tail.x = sx * AX / S
eb.remove(eb['Wrap.03'])
CHAINS = {'Band': ('Head', [(0, 0.140, 1.692), (0, 0.158, 1.640), (0, 0.170, 1.588)]),
          'Strap': ('Hips', [(0.078, -0.142, 0.945), (0.078, -0.142, 0.868), (0.078, -0.140, 0.792)])}
for i, nm in enumerate(('Band.01', 'Band.02')):
    e = eb[f'Wrap.0{i + 1}']; e.name = nm
for i in range(2):
    eb.new(f'Strap.0{i + 1}')
for pre, (par, pts) in CHAINS.items():
    for i in range(2):
        e = eb[f'{pre}.0{i + 1}']
        e.use_connect = False
        e.parent = eb[par] if i == 0 else eb[f'{pre}.01']
        e.head = Vector(pts[i]) / S; e.tail = Vector(pts[i + 1]) / S
        e.use_connect = i > 0
        e.use_deform = True
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()

def attach(ob, bone):
    B = rig.data.bones[bone]
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = bone
    ob.matrix_parent_inverse = (rig.matrix_world @ B.matrix_local @ Matrix.Translation((0, B.length, 0))).inverted()

def bake(ob):
    """Move an object's world transform into its mesh so it can be re-parented freely."""
    ob.data.transform(ob.matrix_world); ob.parent = None; ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)

# ---------- materials (3-band toon from the mentor's shader; metal gets 4 bands + specular) ----------
def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def mat(name, cols, src='TA_Leather'):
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

mat('TA_Plate',    [(86, 92, 104), (142, 148, 160), (186, 192, 202), (238, 241, 245)], 'TA_Plate')   # brushed gunmetal
mat('TA_Buckle',   [(58, 62, 74), (128, 134, 148), (182, 188, 200), (240, 244, 250)], 'TA_Buckle')
mat('TA_Leather',  [(50, 31, 22), (84, 54, 36), (112, 76, 50)])            # dark brown straps
mat('TA_Belt',     [(72, 44, 27), (112, 72, 44), (142, 98, 62)])           # medium brown belt, pouch, belt tail
mat('TA_Bracer',   [(76, 46, 27), (120, 78, 46), (152, 106, 66)])          # medium brown flared bracers
mat('TA_Glove',    [(38, 25, 19), (60, 41, 30), (82, 58, 42)], 'TA_Glove')  # dark brown fingerless gloves
mat('TA_Gambeson', [(112, 50, 32), (162, 82, 50), (194, 110, 68)])         # quilted rust-orange / terracotta
mat('TA_Collar',   [(68, 32, 24), (98, 50, 36), (124, 68, 46)])            # dark rust-brown collar
mat('TA_Cuff',     [(170, 158, 134), (220, 210, 188), (240, 234, 218)])    # cream rolled cuffs
mat('TA_Bandana',  [(112, 34, 30), (162, 56, 44), (194, 82, 62)])           # muted crimson cloth (bandana, waist wrap)
mat('TA_Skin',     [(198, 132, 96), (228, 168, 126), (246, 200, 160)], 'TA_Skin')   # warm sunlit peach-tan
mat('TA_Hair',     [(86, 40, 24), (132, 66, 36), (168, 94, 54)], 'TA_Hair')         # russet / chestnut
mat('TA_Brow',     [(46, 28, 20), (62, 38, 26), (78, 50, 34)], 'TA_Brow')
mat('TA_Trousers', [(50, 54, 32), (78, 82, 46), (102, 106, 64)], 'TA_Trousers')     # olive drab
mat('TA_Boots',    [(68, 41, 25), (110, 70, 42), (146, 100, 64)], 'TA_Boots')       # warm brown leather
mat('TA_BootCuff', [(84, 52, 32), (130, 86, 54), (164, 118, 78)], 'TA_Boots')
mat('TA_Sole',     [(30, 22, 18), (44, 34, 28), (58, 46, 38)], 'TA_Boots')

# ---------- ID groups (pixel pass creases): see ta_pixelize.py ----------
G = dict(trousers=1, boots=2, plate=3, leather=4, glove=5, bracer=6, pauldron=7, trim=8, gambeson=9, skin=10,
         hair=11, eye=12, bandana=13, cloth=14, cuff=15)
def gid(ob, g): ob.color = (G[g] / 16.0, 0.2, 0.2, 1.0)

def remat(n, m, g):
    o = O['TA_' + n]; o.data.materials.clear(); o.data.materials.append(bpy.data.materials[m]); gid(o, g)

for n in ('Pelvis', 'ThighL', 'ThighR', 'KneeL', 'KneeR', 'ShinL', 'ShinR'): remat(n, 'TA_Trousers', 'trousers')
for n in ('BootShaftL', 'BootShaftR', 'FootL', 'FootR'): remat(n, 'TA_Boots', 'boots')
for n in ('BootCuffL', 'BootCuffR'): remat(n, 'TA_BootCuff', 'boots')
for n in ('SoleL', 'SoleR'): remat(n, 'TA_Sole', 'boots')
for s in 'LR':                                            # gambeson sleeves over the shoulders and upper arms
    for n in ('UpperArm', 'Deltoid', 'Bicep', 'Tricep'): remat(n + s, 'TA_Gambeson', 'gambeson')
for n in ('GloveL', 'ThumbL'): remat(n, 'TA_Glove', 'glove')
for n in ('BrowL', 'BrowR'): remat(n, 'TA_Brow', 'eye')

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

def loft(name, cx, cy, rings, m, g, bone, seg=24, n=2.0, caps=(True, True), subsurf=1, solid=0.0, warp=None):
    """Vertical tube; rings = (z, rx, ry_front, ry_back[, dy]); warp(x, y, z) -> dz bends rings (V-point hems)."""
    V, F = [], []
    for r in rings:
        z, rx, ryf, ryb = r[:4]; dy = r[4] if len(r) > 4 else 0.0
        for i in range(seg):
            c, s = se(2 * math.pi * i / seg, n)
            x, y = cx + rx * c, cy + dy - (ryf if s > 0 else ryb) * s
            V.append((x, y, z + (warp(x, y, z) if warp else 0.0)))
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
    """Open partial cone around a vertical axis (pauldron lame, open collar); angles in degrees from +X."""
    V, F = [], []
    for z, r in ((zt, rt), (zb, rb)):
        for i in range(seg + 1):
            a = math.radians(a0 + (a1 - a0) * i / seg)
            V.append((cx + r * math.cos(a), cy + r * sy * math.sin(a), z))
    for i in range(seg):
        F.append((i, i + 1, seg + 2 + i, seg + 1 + i))
    return mk(name, V, F, m, g, bone, solid=solid, subsurf=1)

def chain_strip(name, top, length, w0, w1, yaw, bones, m, g, rows=8, out=Vector((0, 0, 0))):
    """Flat hanging strip (bandana tail, belt tail) skinned to a 2-bone chain."""
    V, F = [], []
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    for k in range(rows + 1):
        t = k / rows; c = Vector(top) + Vector((0, 0, -length * t)) + out * t
        w = w0 + (w1 - w0) * t
        V += [c + d * w / 2, c - d * w / 2]
    V[-2].z -= 0.012; V[-1].z += 0.004          # cut at a slant
    for k in range(rows):
        F.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
    ob = mk(name, V, F, m, g, None, solid=0.005)
    ob.parent = rig; ob.matrix_parent_inverse = rig.matrix_world.inverted()
    md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = rig
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    vg = [ob.vertex_groups.new(name=b) for b in bones]
    z0 = top[2]
    for v in ob.data.vertices:
        u = min(max((z0 - v.co.z) / length * 2 - 0.5, 0.0), 1.0)    # blend between the two segment centres
        vg[0].add([v.index], 1 - u, 'REPLACE'); vg[1].add([v.index], u, 'REPLACE')
    return ob

def mirror_copy(src, name, bone):
    me = src.data.copy(); me.name = name
    me.transform(src.matrix_world)
    me.transform(Matrix.Scale(-1, 4, (1, 0, 0))); me.flip_normals()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.color = src.color
    for md in src.modifiers:
        nm = ob.modifiers.new(md.name, md.type)
        for a in ('levels', 'render_levels', 'thickness', 'offset'):
            if hasattr(md, a): setattr(nm, a, getattr(md, a))
    attach(ob, bone)
    return ob

# ---------- breastplate: sleeveless, tapering to a slight V-point at the waist, top cut below the collarbones ----------
K = 1.0108                                   # mentor build space -> this file's world
PN = 2.6
PLATE = [(z * K, hw * K * 0.95, df * K, db * K) for z, hw, df, db in
         [(0.996, 0.150, 0.112, 0.106), (1.03, 0.153, 0.118, 0.108), (1.10, 0.160, 0.126, 0.112),
          (1.18, 0.170, 0.135, 0.117), (1.26, 0.175, 0.138, 0.120), (1.33, 0.171, 0.128, 0.116),
          (1.375, 0.156, 0.114, 0.106), (1.395, 0.140, 0.104, 0.100)]]
Z0 = PLATE[0][0]

def vpoint(x, y, z):
    if y > 0: return 0.0
    return -0.034 * max(0.0, 1 - abs(x) / 0.135) * max(0.0, 1 - (z - Z0) / 0.07)

loft('TA_Breastplate', 0, 0, PLATE, 'TA_Plate', 'plate', 'Chest', seg=32, n=PN, caps=(True, False), warp=vpoint,
     solid=0.006)
loft('TA_PlateLip', 0, 0, [(Z0 + 0.012, PLATE[0][1] + 0.005, PLATE[0][2] + 0.005, PLATE[0][3] + 0.005),
                           (Z0 - 0.002, PLATE[0][1] + 0.004, PLATE[0][2] + 0.004, PLATE[0][3] + 0.004)],
     'TA_Plate', 'plate', 'Chest', seg=32, n=PN, caps=(False, False), solid=0.006, warp=vpoint)
ell('TA_PlateRidge', (0, -PLATE[4][2] - 0.002, 1.19), (0.008, 0.008, 0.15), 'TA_Plate', 'plate', 'Chest')

def plate_pt(z, a, off):
    zs = [r[0] for r in PLATE]; z = min(max(z, zs[0]), zs[-1])
    k = max(i for i in range(len(zs) - 1) if zs[i] <= z) if z < zs[-1] else len(zs) - 2
    t = (z - zs[k]) / (zs[k + 1] - zs[k])
    hw, df, db = [PLATE[k][j] + (PLATE[k + 1][j] - PLATE[k][j]) * t for j in (1, 2, 3)]
    c, s = se(math.radians(a), PN)
    p = Vector(((hw + off) * c, -((df if s > 0 else db) + off) * s, z))
    p.z += vpoint(p.x, p.y, z) if z < Z0 + 0.07 else 0.0
    return p

# gambeson under the plate: shoulders and chest above the plate edge, plus the dark rust-brown open stand collar
loft('TA_GambesonYoke', 0, 0, [(1.30, 0.172, 0.126, 0.114), (1.38, 0.160, 0.112, 0.104), (1.425, 0.130, 0.094, 0.092),
                               (1.452, 0.090, 0.076, 0.078), (1.462, 0.070, 0.066, 0.068)],
     'TA_Gambeson', 'gambeson', 'Chest', seg=28, n=2.3, caps=(False, False))
for side, sx in (('L', 1), ('R', -1)):
    ell(f'TA_ShoulderPad{side}', (sx * 0.160, 0.0, 1.405), (0.075, 0.072, 0.048), 'TA_Gambeson', 'gambeson', 'Chest',
        rot=(0, sx * 0.30, 0))
band('TA_Collar', 0, 0.004, 1.512, 1.452, 0.064, 0.074, -62, 242, 'TA_Collar', 'cloth', 'Chest', seg=24, solid=0.008)

# ---------- crossed straps: thick baldric right shoulder -> left hip, thinner pauldron strap the other way, one centre buckle ----------
def strap(name, z0, a0, z1, a1, w, steps=26, off=0.008):
    P = [plate_pt(z0 + (z1 - z0) * i / steps, a0 + (a1 - a0) * i / steps, off) for i in range(steps + 1)]
    V, F = [], []
    for i, p in enumerate(P):
        T = (P[min(i + 1, steps)] - P[max(i - 1, 0)]).normalized()
        N = Vector((p.x, p.y, 0)).normalized()
        B = T.cross(N).normalized()
        V += [p + B * w / 2, p - B * w / 2]
    for i in range(steps):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    mk(name, V, F, 'TA_Leather', 'leather', 'Chest', solid=0.005)

strap('TA_Baldric', 1.392, 118, 1.0, 36, 0.050)
strap('TA_PauldronStrap', 1.392, 62, 1.06, 146, 0.030, off=0.014)
strap('TA_BaldricBack', 1.392, -118, 1.0, -36, 0.050)
strap('TA_PauldronStrapBack', 1.392, -62, 1.06, -146, 0.030, off=0.014)
pc = plate_pt(1.235, 90, 0.022)                # the straps cross on the sternum: rectangular buckle on top
box('TA_ChestBuckle', pc, (0.040, 0.010, 0.030), 'TA_Buckle', 'trim', 'Chest', bev=0.003)
# baldric over the shoulder top, joining front and back
for nm, x, w in (('TA_BaldricTop', -0.118, 0.050), ('TA_PauldronStrapTop', 0.118, 0.030)):
    V = []
    for k in range(9):
        a = math.pi * k / 8
        p = Vector((x, -math.cos(a) * 0.108, 1.392 + math.sin(a) * 0.050))
        V += [p + Vector((w / 2, 0, 0)), p - Vector((w / 2, 0, 0))]
    mk(nm, V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(8)], 'TA_Leather', 'leather', 'Chest',
       solid=0.005)

# ---------- layered 2-plate pauldron on his LEFT shoulder only (viewer's right on S) ----------
PC = Vector((AX + 0.004, 0.0, 1.405))
ell('TA_Pauldron', PC, (0.104, 0.112, 0.068), 'TA_Plate', 'pauldron', 'Chest', rot=(0, -0.38, 0),
    keep=lambda co: co.z > -0.12, solid=0.010)
ell('TA_PauldronRim', PC + Vector((0, 0, -0.002)), (0.108, 0.116, 0.070), 'TA_Plate', 'pauldron', 'Chest',
    rot=(0, -0.38, 0), keep=lambda co: -0.12 < co.z < 0.10, solid=0.006)
band('TA_PauldronLame', AX + 0.012, 0, 1.372, 1.326, 0.086, 0.094, -105, 105, 'TA_Plate', 'pauldron', 'UpperArm.L',
     solid=0.010)

# ---------- arms: cream rolled cuffs at the elbows, bare forearms, flared brown bracers, fingerless gloves ----------
for side, sx in (('L', 1), ('R', -1)):
    loft(f'TA_Cuff{side}', sx * AX, 0, [(1.122, 0.052, 0.052, 0.052), (1.108, 0.059, 0.059, 0.058),
                                        (1.084, 0.059, 0.059, 0.058), (1.072, 0.052, 0.052, 0.052)],
         'TA_Cuff', 'cuff', f'UpperArm.{side}', caps=(False, False), solid=0.006)
    loft(f'TA_Bracer{side}', sx * AX, 0, [(1.050, 0.062, 0.061, 0.060), (1.038, 0.060, 0.059, 0.058),
                                          (0.990, 0.052, 0.051, 0.050), (0.940, 0.046, 0.045, 0.045),
                                          (0.912, 0.043, 0.042, 0.042), (0.904, 0.041, 0.040, 0.040)],
         'TA_Bracer', 'bracer', f'Forearm.{side}', caps=(False, False), solid=0.005)
    loft(f'TA_BracerLip{side}', sx * AX, 0, [(1.056, 0.064, 0.063, 0.062), (1.044, 0.064, 0.063, 0.062)],
         'TA_Glove', 'bracer', f'Forearm.{side}', caps=(False, False), solid=0.006)
for n, b in (('ForearmL', 'Forearm.R'), ('GloveL', 'Hand.R'), ('ThumbL', 'Hand.R'), ('FingersL', 'Hand.R')):
    mirror_copy(O['TA_' + n], 'TA_' + n[:-1] + 'R', b)

# ---------- waist: rust cloth wrap under a thick brown belt, silver buckle, one chunky pouch on his RIGHT hip ----------
loft('TA_WaistWrap', 0, 0, [(1.018, 0.158, 0.121, 0.117), (0.990, 0.163, 0.126, 0.121), (0.918, 0.164, 0.127, 0.122),
                            (0.902, 0.160, 0.123, 0.119)], 'TA_Bandana', 'cloth', 'Hips', seg=32, n=2.4,
     caps=(False, False), solid=0.006)
loft('TA_Belt', 0, 0, [(0.978, 0.170, 0.133, 0.127), (0.926, 0.170, 0.133, 0.127)], 'TA_Belt', 'leather', 'Hips',
     seg=32, n=2.4, caps=(False, False), solid=0.007)
box('TA_Buckle', (0.0, -0.141, 0.952), (0.054, 0.012, 0.044), 'TA_Buckle', 'trim', 'Hips', bev=0.004)
box('TA_BuckleHole', (0.0, -0.147, 0.952), (0.030, 0.004, 0.022), 'TA_Leather', 'leather', 'Hips', bev=0.0)
for n, c, d, rz in (('', (-0.140, -0.098, 0.918), (0.084, 0.058, 0.096), -0.72),):
    box(f'TA_Pouch{n}', c, d, 'TA_Belt', 'leather', 'Hips', rot=(0, 0, rz), bev=0.010)
    fo = Vector((math.sin(rz), -math.cos(rz), 0)) * 0.005
    box(f'TA_PouchFlap{n}', Vector(c) + fo + Vector((0, 0, d[2] * 0.30)), (d[0] * 1.05, d[1] * 1.10, d[2] * 0.40),
        'TA_Leather', 'leather', 'Hips', rot=(0, 0, rz), bev=0.008)
chain_strip('TA_BeltTail', (0.078, -0.142, 0.945), 0.150, 0.028, 0.024, 0.0, ('Strap.01', 'Strap.02'),
            'TA_Belt', 'leather', out=Vector((0.004, -0.004, 0)))

# ---------- head: messy spiky russet hair over and under a wide crimson bandana knotted at the back ----------
cr = O['TA_Cranium']; cmn, cmx = (Vector([f(p[i] for p in [cr.matrix_world @ Vector(b) for b in cr.bound_box])
                                          for i in range(3)]) for f in (min, max))
hc = (cmn + cmx) / 2
CV = [cr.matrix_world @ v.co for v in cr.data.vertices]
CF = [tuple(p.vertices) for p in cr.data.polygons]
bvh = BVHTree.FromPolygons(CV, CF)

def shell(name, s, keep, m, g, solid):
    V = [hc + Vector(((v - hc).x * s[0], (v - hc).y * s[1], (v - hc).z * s[2])) for v in CV]
    F = [f for f in CF if keep(sum((V[i] for i in f), Vector()) / len(f))]
    used = sorted({i for f in F for i in f}); remap = {o: n for n, o in enumerate(used)}
    return mk(name, [V[i] for i in used], [tuple(remap[i] for i in f) for f in F], m, g, 'Head', solid=solid)

def head_r(theta, z):
    """Distance from the head axis to the skull surface at angle theta (0 = +X, 90 = front) and height z."""
    d = Vector((math.cos(math.radians(theta)), -math.sin(math.radians(theta)), 0))
    o = Vector((hc.x, hc.y, z))
    hit = bvh.ray_cast(o + d * 0.4, -d)
    return (hit[0] - o).length if hit[0] else 0.1

def BZ(y):          # bandana centre height: just above the brows in front, a little lower at the back
    return 1.712 - 0.085 * y
BH = 0.034          # half height of the band

shell('TA_HairBack', (1.05, 1.05, 1.03),
      lambda c: c.z > 1.585 and not (c.y < -0.050 and c.z < BZ(c.y) + 0.03) and c.z < BZ(c.y) + 0.004,
      'TA_Hair', 'hair', 0.006)
shell('TA_HairCrown', (1.09, 1.08, 1.06), lambda c: c.z > BZ(c.y) + BH - 0.010, 'TA_Hair', 'hair', 0.010)

seg = 40; V = []; F = []
for i in range(seg):
    th = 360 * i / seg; a = math.radians(th)
    y0 = -math.sin(a) * 0.11
    for z in (BZ(y0) - BH, BZ(y0) + BH):
        r = head_r(th, z) + 0.013
        V.append((hc.x + r * math.cos(a), hc.y - r * math.sin(a), z))
for i in range(seg):
    j = (i + 1) % seg
    F.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
mk('TA_Bandana', V, F, 'TA_Bandana', 'bandana', 'Head', solid=0.007, subsurf=1)
KN = Vector((0.0, hc.y + head_r(270, BZ(0.11)) + 0.020, BZ(0.11)))
ell('TA_BandanaKnot', KN, (0.030, 0.020, 0.024), 'TA_Bandana', 'bandana', 'Head')
for nm, dx, yaw in (('A', -0.011, 0.25), ('B', 0.013, -0.30)):
    chain_strip(f'TA_BandanaTail{nm}', KN + Vector((dx, 0.004, -0.008)), 0.108, 0.030, 0.020, yaw,
                ('Band.01', 'Band.02'), 'TA_Bandana', 'bandana', out=Vector((dx * 2.0, 0.030, 0)))

random.seed(11)
V, F = [], []
rx, ry, rz = (cmx.x - cmn.x) / 2 * 1.08, (cmx.y - cmn.y) / 2 * 1.07, (cmx.z - cmn.z) / 2 * 1.05

def spike(p, d, h, br):
    a = d.orthogonal().normalized(); b = d.cross(a)
    base = p - d * 0.008; i0 = len(V)
    for j in range(5):
        an = 2 * math.pi * j / 5
        V.append(base + (a * math.cos(an) + b * math.sin(an)) * br)
    V.append(p + d * h)
    for j in range(5):
        F.append((i0 + j, i0 + (j + 1) % 5, i0 + 5))

N_SP = 44
for k in range(N_SP):
    yv = 1 - (k + 0.5) / N_SP
    r = math.sqrt(max(0.0, 1 - yv * yv)); th = k * 2.39996
    nrm = Vector((r * math.cos(th), r * math.sin(th), yv))
    p = hc + Vector((nrm.x * rx, nrm.y * ry, nrm.z * rz))
    if p.z < BZ(p.y) + BH - 0.004: continue
    grad = Vector((nrm.x / rx, nrm.y / ry, nrm.z / rz)).normalized()
    jit = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.3, 0.6))) * 0.35
    d = (grad * 0.75 + Vector((0, 0.10, 0.55)) + jit).normalized()          # messy: up and out, a bit back
    if p.y < -0.05: d = (grad * 0.6 + Vector((0, -0.25, 0.65)) + jit * 0.6).normalized()   # front tufts lift forward
    spike(p, d, 0.046 + 0.030 * random.random(), 0.027 + 0.006 * random.random())
# a few loose strands fall over the front of the bandana, and short tufts poke out under it at the nape
for x, h in ((-0.030, 0.036), (0.022, 0.040)):
    p = Vector((x, hc.y - head_r(90, BZ(-0.11) + BH) - 0.004, BZ(-0.11) + BH + 0.008))
    spike(p, Vector((x * 1.5, -0.45, -1.0)).normalized(), h, 0.016)
for th, z, h in ((240, 1.615, 0.032), (270, 1.610, 0.034), (300, 1.615, 0.032)):
    a = math.radians(th); dvec = Vector((math.cos(a), -math.sin(a), 0))
    p = Vector((hc.x, hc.y, z)) + dvec * (head_r(th, z) + 0.004)
    spike(p, (dvec + Vector((0, 0, -0.6))).normalized(), h, 0.018)
mk('TA_HairSpikes', V, F, 'TA_Hair', 'hair', 'Head', smooth=True)

# ---------- face helpers: mouth (the pixel pass paints the grin there) ----------
mo = O['TA_LipScar']; mo.name = 'TA_Mouth'
el = O['TA_EyeLoc.L'].matrix_world.translation
mw = mo.matrix_world.copy(); mw.translation = Vector((0.0, el.y - 0.004, el.z - 0.064)); mo.matrix_world = mw

# ---------- sockets (empty; parent the greatsword and its scabbard later) ----------
sk = O['TA_Socket_UpperBack']; sk.name = 'TA_Socket_UpperBackSword'
d = Vector((-0.20, 0.0, 0.34)).normalized()     # along the back: left hip (down) -> right shoulder (up, grip end)
yb = Vector((0, 1, 0)); xb = yb.cross(d).normalized()
mw = Matrix((xb, yb, d)).transposed().to_4x4(); mw.translation = sk.matrix_world.translation + Vector((0, 0.006, 0))
sk.matrix_world = mw
for n in ('Socket_RightHand', 'Socket_LeftHand', 'Socket_LeftHip', 'Socket_UpperBackSword'):
    O['TA_' + n].hide_render = True; O['TA_' + n].empty_display_size = 0.08
hb = rig.data.bones['Hand.R']                    # recentre the hand sockets on the narrower arms
for n, b in (('Socket_RightHand', 'Hand.R'), ('Socket_LeftHand', 'Hand.L')):
    B = rig.data.bones[b]; s = O['TA_' + n]; m2 = s.matrix_world.copy()
    m2.translation = rig.matrix_world @ ((B.head_local + B.tail_local) / 2); s.matrix_world = m2

# ---------- height: 1.79 m from sole to the top of the hair ----------
bpy.context.view_layer.update()
def height():
    zs = [(o.matrix_world @ Vector(c)).z for o in sc.objects if o.type == 'MESH' and not o.hide_render
          for c in o.bound_box]
    return min(zs), max(zs)
lo, hi = height(); H0 = hi - lo
rig.scale = rig.scale * (HEIGHT / H0)
bpy.context.view_layer.update()
lo, hi = height()
print("HEIGHT", round(H0, 4), "->", round(hi - lo, 4))

# ---------- finish: pose script, purge, save ----------
rig.data.pose_position = 'POSE'
for t in list(bpy.data.texts): bpy.data.texts.remove(t)
bpy.data.texts.new('ta_pose.py').write(open(POSE_PY, encoding='utf-8').read())
bpy.data.materials["TA_ID"].use_fake_user = True
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, copy=False)
print("BUILT", OUT_BLEND, "objects", len(sc.objects))
