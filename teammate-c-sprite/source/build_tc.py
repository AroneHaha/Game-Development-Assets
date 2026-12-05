# Builds Guild Teammate C (pragmatic crossbowman) from a copy of the adult protagonist's rig: same camera, lights, toon shader.
# Navy hooded shoulder mantle over a brown leather vest and cream shirt, low side ponytail over her right shoulder,
# laced bracer on the left forearm only, angled hip belt; 1.67 m at the end. Eyes are painted in tc_pixelize.py.
# usage: blender -b protagonist.blend --python build_tc.py -- <out.blend> <tc_pose.py>
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT_BLEND, POSE_PY = ARGS[0], ARGS[1]
HEIGHT = 1.67

sc = bpy.data.scenes['ProtagonistSprite']; sc.name = 'TeammateCSprite'
O = bpy.data.objects
# weapons, draw rig and the coat/scarf/armour layers of the protagonist go; the body, face, legs and boots stay
for n in (('Sword', 'SwordBlade', 'SwordGrip', 'SwordGuard', 'SwordPommel', 'Bow', 'String', 'Arrow', 'ArrowHead',
          'ArrowShaft', 'ArrowVane0', 'ArrowVane120', 'ArrowVane240', 'Quiver', 'Scabbard', 'DrawTarget', 'DrawPole',
          'BackLockL', 'BackLockR', 'BeltLower', 'BeltUpper', 'BuckleLower', 'BuckleUpper', 'CenterPiping', 'ChestStrap',
          'Cowl', 'ElbowGuardR', 'ArmBandR', 'FeatherClasp', 'FlapTrim', 'FrontFlap', 'HairTie', 'LapelTrimL',
          'LapelTrimR', 'PauldronLower', 'PauldronUpper', 'PlateL', 'PlateR', 'BracerR', 'PonyLockC', 'PonyLockL',
          'PonyLockR', 'Ponytail', 'ScarfDrape', 'ScarfRoll1', 'ScarfRoll2', 'ScarfRoll3', 'StrapBuckle', 'EyeL', 'EyeR',
          'Bang2')
          + tuple(f'QuiverFletch{i}' for i in range(5)) + tuple(f'Button{s}{i}' for s in 'LR' for i in range(4))
          + tuple(f'{p}{s}' for p in ('TailCoatBack', 'TailCoatFront', 'TailHemCoatBack', 'TailHemCoatFront', 'TailTrimF')
                  for s in 'LR')):
    o = O.get('MC_' + n)
    if o: bpy.data.objects.remove(o, do_unlink=True)
for coll in (bpy.data.objects, bpy.data.materials, bpy.data.meshes, bpy.data.cameras, bpy.data.lights,
             bpy.data.armatures, bpy.data.worlds, bpy.data.collections):
    for x in list(coll):
        if x.name.startswith('MC_'): x.name = 'TC_' + x.name[3:]
rig = O['TC_Rig']
rig.rotation_euler = (0, 0, 0); rig.location = (0, 0, 0)
rig.data.pose_position = 'REST'
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    for c in list(pb.constraints): pb.constraints.remove(c)
bpy.context.view_layer.update()
S = rig.matrix_world.to_scale().z
AX = 0.165

# ---------- bones: ponytail chain re-laid low over her RIGHT shoulder, two short bones for the mantle hem ----------
PONY = [(-0.062, 0.070, 1.440), (-0.108, -0.030, 1.372), (-0.112, -0.168, 1.262), (-0.100, -0.182, 1.140)]
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = rig.data.edit_bones
for i in range(3):
    e = eb[f'Pony.0{i + 1}']; e.use_connect = False
    e.head = Vector(PONY[i]) / S; e.tail = Vector(PONY[i + 1]) / S
    e.use_connect = i > 0
for side, sx in (('L', 1), ('R', -1)):
    e = eb.new(f'Mantle.{side}'); e.parent = eb['Chest']
    e.head = Vector((sx * 0.150, 0.0, 1.335)) / S; e.tail = Vector((sx * 0.215, 0.0, 1.085)) / S
for b in eb: b.use_deform = True
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()

def attach(ob, bone):
    B = rig.data.bones[bone]
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = bone
    ob.matrix_parent_inverse = (rig.matrix_world @ B.matrix_local @ Matrix.Translation((0, B.length, 0))).inverted()

def wscale(ob, c, s):
    Mw = ob.matrix_world; Mi = Mw.inverted(); c = Vector(c)
    for v in ob.data.vertices:
        d = (Mw @ v.co) - c
        v.co = Mi @ (c + Vector((d.x * s[0], d.y * s[1], d.z * s[2])))

def wedit(ob, fn):
    Mw = ob.matrix_world; Mi = Mw.inverted()
    for v in ob.data.vertices:
        v.co = Mi @ fn(Mw @ v.co)

def bbox(ob):
    pts = [ob.matrix_world @ Vector(b) for b in ob.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])

# ---------- materials ----------
def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def mat(name, cols, src='TC_Leather'):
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

mat('TC_Mantle',   [(26, 32, 60), (42, 52, 92), (62, 76, 122)])             # deep muted navy
mat('TC_Trim',     [(138, 120, 96), (186, 168, 138), (212, 198, 170)])      # warm taupe-beige trim band
mat('TC_Clasp',    [(84, 62, 38), (138, 104, 62), (184, 148, 96), (232, 206, 156)], 'TC_Silver')   # bronze clasp
mat('TC_Vest',     [(44, 27, 21), (70, 45, 33), (96, 64, 46)])              # dark chocolate leather vest
mat('TC_Button',   [(30, 20, 16), (46, 32, 24), (60, 44, 34)])
mat('TC_Shirt',    [(176, 164, 136), (226, 216, 190), (244, 238, 220)])     # cream-white linen
mat('TC_Leather',  [(44, 29, 21), (72, 49, 34), (98, 69, 48)])              # dark brown strap, belt, bracer
mat('TC_Lace',     [(120, 100, 76), (160, 140, 110), (186, 168, 138)])
mat('TC_Gloves',   [(24, 26, 36), (38, 42, 56), (56, 62, 80)], 'TC_Gloves')    # charcoal-navy fingerless gloves
mat('TC_Skin',     [(220, 166, 146), (248, 218, 198), (255, 236, 220)], 'TC_Skin')
mat('TC_Hair',     [(110, 44, 22), (166, 78, 36), (204, 114, 60)], 'TC_Hair')    # rich copper-auburn
mat('TC_Brow',     [(104, 46, 26), (128, 60, 32), (150, 76, 42)], 'TC_Hair')
mat('TC_Trousers', [(38, 27, 23), (60, 43, 35), (84, 62, 50)], 'TC_Trousers')   # dark espresso
mat('TC_Boots',    [(88, 54, 31), (132, 87, 51), (164, 116, 74)], 'TC_Boots')   # warm medium brown
mat('TC_BootCuff', [(100, 64, 38), (146, 100, 62), (176, 130, 86)], 'TC_Boots')
mat('TC_Toe',      [(146, 132, 112), (184, 170, 148), (206, 194, 174)], 'TC_Boots')   # weathered dusty toes
mat('TC_Sole',     [(30, 22, 18), (44, 34, 28), (58, 46, 38)], 'TC_Boots')

G = dict(mantle=1, shirt=2, trousers=3, boots=4, leather=5, vest=6, glove=7, trim=8, hood=9, skin=10, hair=11,
         eye=12)
def gid(ob, g): ob.color = (G[g] / 16.0, 0.2, 0.2, 1.0)

def remat(n, m, g):
    o = O['TC_' + n]
    if m:
        o.data.materials.clear(); o.data.materials.append(bpy.data.materials[m])
    gid(o, g)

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

def loft(name, cx, cy, rings, m, g, bone, seg=24, caps=(True, True), subsurf=1, solid=0.0):
    V, F = [], []
    for z, rx, ryf, ryb in rings:
        for i in range(seg):
            a = 2 * math.pi * i / seg; s = math.sin(a)
            V.append((cx + rx * math.cos(a), cy - (ryf if s > 0 else ryb) * s, z))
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

def ell(name, c, r, m, g, bone, rot=(0, 0, 0), keep=None, solid=0.0, u=20, v=12):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    if keep: bmesh.ops.delete(bm, geom=[x for x in bm.verts if not keep(x.co)], context='VERTS')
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

def world_bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get(); V, F = [], []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); off = len(V)
        V += [o.matrix_world @ v.co for v in me.vertices]
        F += [tuple(off + i for i in p.vertices) for p in me.polygons]
        oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)

def surf_r(bvh, theta, z):
    d = Vector((math.cos(math.radians(theta)), -math.sin(math.radians(theta)), 0)); o = Vector((0, 0, z))
    hit = bvh.ray_cast(o + d * 0.6, -d)
    return (hit[0] - o).length if hit[0] else None

def wrap_ring(name, bvh, zt, zb, off, m, g, bone, seg=40, solid=0.007, tilt=0.0):
    """Band hugging the surface between heights zb and zt; tilt raises her left (+X) side, drops her right."""
    V, F = [], []
    for i in range(seg):
        th = 360 * i / seg; a = math.radians(th); dz = tilt * math.cos(a)
        for z in (zb + dz, zt + dz):
            r = (surf_r(bvh, th, z) or 0.14) + off
            V.append((r * math.cos(a), -r * math.sin(a), z))
    for i in range(seg):
        j = (i + 1) % seg
        F.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    return mk(name, V, F, m, g, bone, solid=solid, subsurf=1)

def surf_strap(name, bvh, pts, w, off, m, g, bone, side=-1, steps=30, solid=0.005):
    P = []
    seglen = [((Vector(pts[i + 1]) - Vector(pts[i])).length) for i in range(len(pts) - 1)]; tot = sum(seglen)
    for k in range(steps + 1):
        t = tot * k / steps; i = 0
        while i < len(seglen) - 1 and t > seglen[i]: t -= seglen[i]; i += 1
        u = t / seglen[i]; x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u; z = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u
        hit = bvh.ray_cast(Vector((x, side * 0.8, z)), Vector((0, -side, 0)))
        if hit[0] is None: continue
        P.append((hit[0] + hit[1] * off, hit[1]))
    V, F = [], []
    for i, (p, nrm) in enumerate(P):
        T = (P[min(i + 1, len(P) - 1)][0] - P[max(i - 1, 0)][0]).normalized()
        B = T.cross(nrm).normalized()
        V += [p + B * w / 2, p - B * w / 2]
    for i in range(len(P) - 1):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    return mk(name, V, F, m, g, bone, solid=solid)

def skin_to(ob, weights):
    """Parent to the rig through an Armature modifier; weights(world_co) -> {bone: w}."""
    ob.parent = rig; ob.matrix_parent_inverse = rig.matrix_world.inverted()
    md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = rig
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    groups = {}
    for v in ob.data.vertices:
        for b, w in weights(v.co).items():
            if b not in groups: groups[b] = ob.vertex_groups.new(name=b)
            groups[b].add([v.index], w, 'REPLACE')

# ---------- body layers: brown leather vest, cream shirt sleeves rolled below the elbow, bare right forearm ----------
for n in ('Torso', 'BustL', 'BustR'): remat(n, 'TC_Vest', 'vest')
for s in 'LR':
    for n in ('UpperArm', 'ShoulderCap', 'ElbowJoint'): remat(n + s, 'TC_Shirt', 'shirt')
    fa = O[f'TC_Forearm{s}']; a, b = bbox(fa)
    wscale(fa, ((a.x + b.x) / 2, (a.y + b.y) / 2, 0), (0.82, 0.82, 1))
    remat(f'Forearm{s}', 'TC_Skin', 'skin')
    for n in ('Hand', 'Thumb', 'GloveCuff'): remat(n + s, 'TC_Gloves', 'glove')
for side, sx in (('L', 1), ('R', -1)):
    loft(f'TC_SleeveRoll{side}', sx * AX, 0, [(1.022, 0.046, 0.046, 0.046), (1.008, 0.053, 0.053, 0.052),
                                             (0.986, 0.052, 0.052, 0.051), (0.976, 0.046, 0.046, 0.046)],
         'TC_Shirt', 'shirt', f'Forearm.{side}', caps=(False, False), solid=0.006)
# laced crossbowman bracer on her LEFT forearm only
remat('BracerL', 'TC_Leather', 'leather')
o = O['TC_BracerL']; a, b = bbox(o); wscale(o, ((a.x + b.x) / 2, 0, a.z), (1.0, 1.0, 1.25))
for i, z in enumerate((0.875, 0.905, 0.935, 0.962)):
    box(f'TC_BracerLace{i}', (AX + 0.002, -0.050, z), (0.030, 0.006, 0.006), 'TC_Lace', 'trim', 'Forearm.L',
        rot=(0, 0, 0.35 * (-1) ** i), bev=0.0015)
# vest buttons down the centre, shirt collar points at the throat, pointed shirt tails under the vest hem
for i, z in enumerate((1.010, 1.070, 1.130, 1.190)):
    box(f'TC_VestButton{i}', (0.0, -0.110 - 0.006 * (z > 1.1), z), (0.014, 0.008, 0.014), 'TC_Button', 'trim', 'Chest',
        bev=0.003)
for side, sx in (('L', 1), ('R', -1)):
    V = [(sx * 0.008, -0.058, 1.392), (sx * 0.050, -0.040, 1.398), (sx * 0.030, -0.074, 1.338)]
    mk(f'TC_ShirtCollar{side}', V, [(0, 1, 2)], 'TC_Shirt', 'shirt', 'Chest', solid=0.006)
    V = [(sx * 0.012, -0.108, 0.962), (sx * 0.118, -0.082, 0.962), (sx * 0.050, -0.112, 0.880)]
    mk(f'TC_ShirtTail{side}', V, [(0, 1, 2)], 'TC_Shirt', 'shirt', 'Hips', solid=0.006)

# ---------- legs: espresso trousers into cuffed medium-brown boots with dusty taupe toes ----------
for n in ('Pelvis', 'ThighL', 'ThighR', 'KneeL', 'KneeR', 'ShinL', 'ShinR'): remat(n, 'TC_Trousers', 'trousers')
for n in ('BootShaftL', 'BootShaftR', 'FootL', 'FootR'): remat(n, 'TC_Boots', 'boots')
for n in ('BootCuffL', 'BootCuffR'): remat(n, 'TC_BootCuff', 'boots')
for n in ('SoleL', 'SoleR'): remat(n, 'TC_Sole', 'boots')
for side, sx in (('L', 1), ('R', -1)):
    ell(f'TC_Toe{side}', (sx * 0.080, -0.100, 0.040), (0.040, 0.026, 0.032), 'TC_Toe', 'boots', f'Shin.{side}',
        keep=lambda co: co.y < 0.2)

# ---------- crossbody strap (her RIGHT shoulder -> LEFT hip) and the angled hip belt buckled on her RIGHT hip ----------
bpy.context.view_layer.update()
body = world_bvh([O['TC_' + n] for n in ('Torso', 'BustL', 'BustR', 'Pelvis')])
surf_strap('TC_Strap', body, [(-0.100, 1.345), (-0.05, 1.25), (0.08, 1.04), (0.130, 0.960)], 0.024, 0.006,
           'TC_Leather', 'leather', 'Chest')
surf_strap('TC_StrapBack', body, [(-0.100, 1.345), (-0.05, 1.25), (0.08, 1.04), (0.130, 0.960)], 0.024, 0.006,
           'TC_Leather', 'leather', 'Chest', side=1)
belt = wrap_ring('TC_Belt', body, 0.945, 0.910, 0.006, 'TC_Leather', 'leather', 'Hips', tilt=0.026, solid=0.008)
a = math.radians(140); r = surf_r(body, 140, 0.928 + 0.026 * math.cos(a)) or 0.13
bc = Vector((r * math.cos(a), -r * math.sin(a), 0.928 + 0.026 * math.cos(a))) * Vector((1.06, 1.06, 1))
box('TC_BeltBuckle', bc, (0.032, 0.010, 0.032), 'TC_Clasp', 'trim', 'Hips', rot=(0, 0.2, math.radians(140 - 90)),
    bev=0.003)

# ---------- hooded navy shoulder mantle: open front, taupe trim on the hem and front edges, hood resting on the back ----------
MR = [(1.405, 0.066, 0.060, 0.066, 7), (1.378, 0.150, 0.112, 0.120, 9), (1.338, 0.222, 0.140, 0.148, 12),
      (1.260, 0.240, 0.152, 0.160, 16), (1.165, 0.244, 0.158, 0.170, 20), (1.080, 0.246, 0.162, 0.176, 24)]
HEM = MR[-1][0]

def mantle_pt(z, adeg, off=0.0):
    k = max(i for i in range(len(MR) - 1) if MR[i][0] >= z) if z <= MR[0][0] else 0
    k = min(k, len(MR) - 2)
    t = (MR[k][0] - z) / (MR[k][0] - MR[k + 1][0]); t = min(max(t, 0.0), 1.0)
    rx, rf, rb, gap = [MR[k][j] + (MR[k + 1][j] - MR[k][j]) * t for j in (1, 2, 3, 4)]
    a = math.radians(adeg); s = math.sin(a)
    return Vector(((rx + off) * math.cos(a), -((rf if s > 0 else rb) + off) * s, z)), gap

def mantle_sheet(name, zs, a_of, m, g, off=0.0, cols=40, solid=0.010):
    """Sheet over the mantle surface: rows at heights zs, columns spanning a_of(gap) = (a0, a1) in degrees."""
    V, F = [], []
    for z in zs:
        _, gap = mantle_pt(z, 0)
        a0, a1 = a_of(gap)
        for i in range(cols + 1):
            V.append(mantle_pt(z, a0 + (a1 - a0) * i / cols, off)[0])
    for r in range(len(zs) - 1):
        for i in range(cols):
            F.append((r * (cols + 1) + i, r * (cols + 1) + i + 1, (r + 1) * (cols + 1) + i + 1, (r + 1) * (cols + 1) + i))
    return mk(name, V, F, m, g, None, solid=solid, subsurf=1)

ZS = [MR[0][0] - (MR[0][0] - HEM) * k / 14 for k in range(15)]
def mantle_w(co):
    t = min(max((1.330 - co.z) / (1.330 - HEM), 0.0), 1.0) ** 1.4          # lower edge rides two light bones
    side = min(max(co.x / 0.10 * 0.5 + 0.5, 0.0), 1.0)
    return {'Chest': 1 - t, 'Mantle.L': t * side, 'Mantle.R': t * (1 - side)}
parts = [mantle_sheet('TC_Mantle', ZS, lambda g: (90 + g, 450 - g), 'TC_Mantle', 'mantle'),
         mantle_sheet('TC_MantleHem', [HEM + 0.026, HEM + 0.002], lambda g: (90 + g, 450 - g), 'TC_Trim', 'trim',
                      off=0.004, solid=0.006)]
for side, sgn in (('L', -1), ('R', 1)):          # front edges: her right edge is at angles just above 90
    parts.append(mantle_sheet(f'TC_MantleEdge{side}', ZS,
                              (lambda g, s=sgn: (90 + g, 90 + g + 7) if s > 0 else (450 - g - 7, 450 - g)),
                              'TC_Trim', 'trim', off=0.004, cols=3, solid=0.006))
for o in parts: skin_to(o, mantle_w)
# hood lying folded on her upper back, with a trim edge round the neck
hood = ell('TC_Hood', (0.0, 0.090, 1.372), (0.150, 0.080, 0.070), 'TC_Mantle', 'hood', None,
           keep=lambda co: co.y > -0.15 and co.z > -0.55, solid=0.008)
ell('TC_HoodTrim', (0.0, 0.074, 1.408), (0.132, 0.066, 0.026), 'TC_Trim', 'trim', 'Chest', keep=lambda co: co.y > 0.0)
attach(hood, 'Chest')
box('TC_Clasp', (0.0, -0.072, 1.384), (0.054, 0.012, 0.016), 'TC_Clasp', 'trim', 'Chest', bev=0.004)

# ---------- hair: copper-auburn, centre part, face-framing strands, low side ponytail draped over her RIGHT shoulder ----------
for n in ('HairCap', 'SideLockL', 'SideLockR', 'Bang0', 'Bang1', 'Bang3', 'Bang4'): remat(n, None, 'hair')
for n in ('BrowL', 'BrowR'): remat(n, 'TC_Brow', 'eye')
for n, dx, sz in (('Bang1', -0.020, 0.66), ('Bang3', 0.020, 0.66), ('Bang0', -0.008, 0.85), ('Bang4', 0.008, 0.85)):
    o = O['TC_' + n]; a, b = bbox(o)             # part opens in the middle; centre bangs shortened to show the forehead
    wedit(o, lambda w, top=b.z, d=dx, k=sz: Vector((w.x + d * (1 + (top - w.z) * 6), w.y, top - (top - w.z) * k + 0.004)))
ell('TC_PartL', (0.030, -0.050, 1.700), (0.048, 0.070, 0.016), 'TC_Hair', 'hair', 'Head', rot=(0.25, -0.30, 0))
ell('TC_PartR', (-0.030, -0.050, 1.700), (0.048, 0.070, 0.016), 'TC_Hair', 'hair', 'Head', rot=(0.25, 0.30, 0))
ell('TC_HairGather', (-0.040, 0.080, 1.455), (0.060, 0.050, 0.050), 'TC_Hair', 'hair', 'Head')

def tube(name, pts, radii, m, g, seg=12, per=6):
    """Tapered tube along a polyline (Catmull-Rom smoothed), skinned to the ponytail chain."""
    P = [Vector(p) for p in pts]
    path, rad = [], []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(per):
            t = k / per
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            path.append(q); rad.append(radii[i] + (radii[i + 1] - radii[i]) * t)
    path.append(P[-1]); rad.append(radii[-1])
    V, F = [], []
    for i, p in enumerate(path):
        T = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        n1 = T.orthogonal().normalized(); n2 = T.cross(n1)
        for j in range(seg):
            a = 2 * math.pi * j / seg
            V.append(p + (n1 * math.cos(a) + n2 * math.sin(a)) * rad[i])
    for i in range(len(path) - 1):
        for j in range(seg):
            j2 = (j + 1) % seg
            F.append((i * seg + j, i * seg + j2, (i + 1) * seg + j2, (i + 1) * seg + j))
    V.append(path[-1] + (path[-1] - path[-2]).normalized() * 0.01); c0 = len(V) - 1
    F += [((len(path) - 1) * seg + j, (len(path) - 1) * seg + (j + 1) % seg, c0) for j in range(seg)]
    return mk(name, V, F, m, g, None, subsurf=1)

pony_pts = [(-0.050, 0.080, 1.450), (-0.100, 0.020, 1.395), (-0.118, -0.080, 1.355), (-0.120, -0.172, 1.290),
            (-0.112, -0.188, 1.210), (-0.098, -0.180, 1.130)]
pony = tube('TC_Ponytail', pony_pts, [0.032, 0.034, 0.033, 0.030, 0.022, 0.008], 'TC_Hair', 'hair')
segs = [(Vector(PONY[i]), Vector(PONY[i + 1])) for i in range(3)]
def pony_w(co):
    best = None
    for i, (a, b) in enumerate(segs):
        ab = b - a; t = min(max((co - a).dot(ab) / ab.length_squared, 0.0), 1.0)
        d = (co - (a + ab * t)).length
        if best is None or d < best[0]: best = (d, i, t)
    _, i, t = best
    if i == 0 and t < 0.35: return {'Head': 1 - t / 0.35, 'Pony.01': t / 0.35}
    return {f'Pony.0{i + 1}': 1.0}
skin_to(pony, pony_w)
tie = loft('TC_HairTie', 0, 0, [(0.012, 0.035, 0.035, 0.035), (-0.012, 0.035, 0.035, 0.035)], 'TC_Leather', 'leather',
           None, seg=12, caps=(False, False), subsurf=0, solid=0.004)
p0, p1 = Vector(pony_pts[1]), Vector(pony_pts[2])
R = (p1 - p0).normalized().to_track_quat('Z', 'Y').to_matrix()
for v in tie.data.vertices: v.co = R @ v.co + p0 + (p1 - p0) * 0.15
skin_to(tie, lambda co: {'Pony.01': 1.0})

# ---------- sockets (empty; parent the crossbow and the bolt quivers later) ----------
O['TC_Socket_UpperBack'].name = 'TC_Socket_UpperBackCrossbow'
sk = O['TC_Socket_UpperBackCrossbow']
d = Vector((-0.35, 0.0, 1.0)).normalized()          # crossbow slung over her right shoulder, stock down
yb = Vector((0, 1, 0)); xb = yb.cross(d).normalized()
mw = Matrix((xb, yb, d)).transposed().to_4x4(); mw.translation = Vector((-0.06, 0.205, 1.26)); sk.matrix_world = mw
def socket(name, bone, loc):
    e = bpy.data.objects.new(name, None); e.empty_display_type = 'ARROWS'; sc.collection.objects.link(e)
    e.parent = rig; e.parent_type = 'BONE'; e.parent_bone = bone
    e.matrix_world = Matrix.Translation(loc)
    return e
HL = rig.data.bones['Hand.L']
socket('TC_Socket_LeftHand', 'Hand.L', rig.matrix_world @ ((HL.head_local + HL.tail_local) / 2))
socket('TC_Socket_RightHipQuiver', 'Hips', Vector((-0.170, 0.020, 0.900)))
for n in ('Socket_RightHand', 'Socket_LeftHand', 'Socket_LeftHip', 'Socket_UpperBackCrossbow', 'Socket_RightHipQuiver'):
    O['TC_' + n].hide_render = True; O['TC_' + n].empty_display_size = 0.08

# ---------- height: 1.67 m from sole to the top of the hair ----------
bpy.context.view_layer.update()
def height():
    dg = bpy.context.evaluated_depsgraph_get()
    zs = []
    for o in sc.objects:
        if o.type == 'MESH' and not o.hide_render:
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            zs += [(o.matrix_world @ v.co).z for v in me.vertices]; oe.to_mesh_clear()
    return min(zs), max(zs)
lo, hi = height(); H0 = hi - lo
rig.scale = rig.scale * (HEIGHT / H0)
bpy.context.view_layer.update()
lo, hi = height()
print("HEIGHT", round(H0, 4), "->", round(hi - lo, 4))

rig.data.pose_position = 'POSE'
for t in list(bpy.data.texts): bpy.data.texts.remove(t)
bpy.data.texts.new('tc_pose.py').write(open(POSE_PY, encoding='utf-8').read())
bpy.data.materials['TC_ID'].use_fake_user = True
for c in list(bpy.data.collections):
    if not c.objects and not c.children: bpy.data.collections.remove(c)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, copy=False)
print("BUILT", OUT_BLEND, "objects", len(sc.objects))
