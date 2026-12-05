# Builds Guild Teammate B (methodical defender) from a copy of the father's rig: same camera, lights, toon shader.
# Quilted olive tunic with a front split over full cream sleeves, loaded utility belt, neat dark hair; 1.73 m at the end.
# The round glasses and eyes are painted in the pixel pass (tb_pixelize.py).
# usage: blender -b protagonist_father.blend --python build_tb.py -- <out.blend> <tb_pose.py>
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT_BLEND, POSE_PY = ARGS[0], ARGS[1]
HEIGHT = 1.73

sc = bpy.data.scenes['FatherSprite']; sc.name = 'TeammateBSprite'
for coll in (bpy.data.objects, bpy.data.materials, bpy.data.meshes, bpy.data.cameras, bpy.data.lights,
             bpy.data.armatures, bpy.data.worlds):
    for x in list(coll):
        if x.name.startswith('FA_'): x.name = 'TB_' + x.name[3:]
O = bpy.data.objects
rig = O['TB_Rig']
rig.rotation_euler = (0, 0, 0); rig.location = (0, 0, 0)
rig.data.pose_position = 'REST'
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
bpy.context.view_layer.update()
S = rig.matrix_world.to_scale().z
AX = 0.189

for n in ('Sash', 'SashKnot', 'SashEndA', 'SashEndB', 'TunicFront', 'TunicFrontHem', 'CollarTrimL', 'CollarTrimR',
          'ShirtInset', 'Collar', 'SleeveRollL', 'SleeveRollR', 'EyeL', 'EyeR'):
    bpy.data.objects.remove(O['TB_' + n], do_unlink=True)

bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for b in ('Sash.03', 'Sash.02', 'Sash.01'):
    rig.data.edit_bones.remove(rig.data.edit_bones[b])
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
    """Move each vertex by fn(world position) -> new world position."""
    Mw = ob.matrix_world; Mi = Mw.inverted()
    for v in ob.data.vertices:
        v.co = Mi @ fn(Mw @ v.co)

def bbox(ob):
    pts = [ob.matrix_world @ Vector(b) for b in ob.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])

# ---------- materials (keep the father's toon ramps) ----------
def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def mat(name, cols, src='TB_Vest'):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials[src].copy(); m.name = name
    cr = next(n for n in m.node_tree.nodes if n.type == 'VALTORGB').color_ramp
    pos = [0.0, 0.2, 0.55]
    while len(cr.elements) < 3: cr.elements.new(0.95)
    while len(cr.elements) > 3: cr.elements.remove(cr.elements[-1])
    for e, p, c in zip(cr.elements, pos, cols):
        e.position = p; e.color = (*[lin(v) for v in c], 1.0)
    return m

mat('TB_Vest',       [(70, 78, 38), (106, 116, 58), (136, 146, 78)])         # sage-olive quilted gambeson tunic
mat('TB_Embroidery', [(56, 60, 70), (88, 92, 104), (116, 122, 134)])             # dark charcoal-slate piping and yoke
mat('TB_Shirt',      [(178, 164, 134), (226, 214, 186), (244, 236, 216)])    # warm cream linen
mat('TB_Skin',       [(214, 160, 138), (246, 214, 190), (255, 234, 214)], 'TB_Skin')
mat('TB_Hair',       [(28, 19, 17), (48, 33, 27), (70, 50, 40)], 'TB_Hair')  # dark espresso brown
mat('TB_Brow',       [(36, 24, 20), (50, 34, 28), (64, 46, 38)], 'TB_Hair')
mat('TB_Trousers',   [(102, 94, 80), (144, 136, 118), (172, 164, 146)], 'TB_Trousers')   # warm taupe / khaki-grey
mat('TB_Boots',      [(68, 37, 23), (108, 63, 38), (140, 90, 58)], 'TB_Boots')           # chestnut leather
mat('TB_Sole',       [(30, 22, 18), (44, 34, 28), (58, 46, 38)], 'TB_Boots')
mat('TB_Leather',    [(44, 29, 21), (72, 49, 34), (98, 69, 48)])             # dark brown belt and strap
mat('TB_Pouch',      [(66, 43, 28), (102, 69, 45), (130, 93, 62)])           # brown leather pouches
mat('TB_Parchment',  [(186, 172, 136), (230, 220, 188), (246, 240, 220)])    # rolled scrolls
mat('TB_Amber',      [(196, 104, 22), (246, 158, 44), (255, 206, 104)])      # amber-orange vials (boosted)
mat('TB_Green',      [(26, 140, 58), (60, 204, 92), (148, 246, 156)])        # emerald-green vials (boosted)
mat('TB_Cork',       [(118, 86, 56), (156, 120, 82), (182, 148, 108)])
mat('TB_Lace',       [(40, 28, 22), (58, 42, 32), (74, 56, 44)])

G = dict(tunic=1, sleeve=2, trousers=3, boots=4, leather=5, slate=6, amber=7, trim=8, green=9, skin=10, hair=11,
         eye=12, scroll=13)
def gid(ob, g): ob.color = (G[g] / 16.0, 0.2, 0.2, 1.0)

def remat(n, m, g):
    o = O['TB_' + n]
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
    """Vertical tube; rings = (z, rx, ry_front, ry_back)."""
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

def cyl(name, c, r, h, m, g, bone, tilt=(0, 0, 0), seg=10):
    rings = [(-h / 2, r, r, r), (h / 2, r, r, r)]
    o = loft(name, 0, 0, rings, m, g, None, seg=seg, subsurf=0)
    R = Euler(tilt).to_matrix()
    for v in o.data.vertices: v.co = R @ v.co + Vector(c)
    attach(o, bone)
    return o

def ring_tube(name, c, ry, rz, tube, m, g, bone, seg=24, tseg=6):
    """Thin closed tube on an ellipse in the YZ plane at x = c.x (armhole piping)."""
    V, F = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        p = Vector((c[0], c[1] + ry * math.cos(a), c[2] + rz * math.sin(a)))
        t = Vector((0, -ry * math.sin(a), rz * math.cos(a))).normalized(); n1 = Vector((1, 0, 0)); n2 = t.cross(n1)
        for j in range(tseg):
            b = 2 * math.pi * j / tseg
            V.append(p + (n1 * math.cos(b) + n2 * math.sin(b)) * tube)
    for i in range(seg):
        for j in range(tseg):
            i2, j2 = (i + 1) % seg, (j + 1) % tseg
            F.append((i * tseg + j, i2 * tseg + j, i2 * tseg + j2, i * tseg + j2))
    return mk(name, V, F, m, g, bone)

def world_bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get(); V, F = [], []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); off = len(V)
        V += [o.matrix_world @ v.co for v in me.vertices]
        F += [tuple(off + i for i in p.vertices) for p in me.polygons]
        oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)

def surf_r(bvh, theta, z, cx=0.0, cy=0.0):
    d = Vector((math.cos(math.radians(theta)), -math.sin(math.radians(theta)), 0)); o = Vector((cx, cy, z))
    hit = bvh.ray_cast(o + d * 0.6, -d)
    return (hit[0] - o).length if hit[0] else None

def wrap_ring(name, bvh, zt, zb, off, m, g, bone, seg=40, solid=0.007, tilt=0.0):
    """Band hugging the surface found by bvh between heights zb and zt (belts); tilt raises his left side."""
    V, F = [], []
    for i in range(seg):
        th = 360 * i / seg; a = math.radians(th); dz = tilt * math.cos(a)
        for z in (zb + dz, zt + dz):
            r = (surf_r(bvh, th, z) or 0.15) + off
            V.append((r * math.cos(a), -r * math.sin(a), z))
    for i in range(seg):
        j = (i + 1) % seg
        F.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    return mk(name, V, F, m, g, bone, solid=solid, subsurf=1)

def surf_strap(name, bvh, pts, w, off, m, g, bone, side=-1, steps=30, solid=0.005):
    """Strap laid on the surface: pts = [(x, z), ...] polyline seen from the front (side=-1) or back (side=+1)."""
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

# ---------- tunic: quilted sage-olive, sleeveless, mid-thigh, front split, slate piping on the armholes and hem ----------
PANELS = [f'{p}{s}' for p in ('TailCoatBack', 'TailCoatFront') for s in 'LR']
HEMS = [f'{p}{s}' for p in ('TailHemCoatBack', 'TailHemCoatFront') for s in 'LR']
for n in PANELS + HEMS:
    wscale(O['TB_' + n], (0, 0, 1.037), (1.02, 1.02, 1.26))      # down to mid-thigh, a touch fuller over the hips
for n in PANELS + ['Torso']:
    remat(n, None, 'tunic')
for n in HEMS:
    remat(n, None, 'slate')

def quilt(ob, n, amp, zmin, zmax):
    """Vertical quilting channels: a gentle radial ripple the cel bands turn into stripes."""
    def fn(w):
        if not (zmin < w.z < zmax): return w
        a = math.atan2(w.y, w.x); k = abs(math.cos(n * a / 2))
        d = Vector((w.x, w.y, 0)); L = d.length or 1
        return w + d / L * amp * (k - 0.6)
    wedit(ob, fn)
quilt(O['TB_Torso'], 18, 0.012, 0.98, 1.36)
for n in PANELS: quilt(O['TB_' + n], 18, 0.008, 0.76, 1.04)
bpy.context.view_layer.update()

# rounded dark slate collar yoke on the shoulders, armhole piping
loft('TB_Yoke', 0, 0, [(1.452, 0.058, 0.056, 0.058), (1.438, 0.088, 0.076, 0.082), (1.415, 0.116, 0.096, 0.098)], 'TB_Embroidery', 'slate', 'Chest', seg=28, caps=(False, False),
     solid=0.008)
for side, sx in (('L', 1), ('R', -1)):
    ring_tube(f'TB_Armhole{side}', (sx * 0.150, 0.002, 1.325), 0.072, 0.088, 0.008, 'TB_Embroidery', 'slate', 'Chest')

# ---------- sleeves: full-length cream linen to the wrists; buckler mounting strap around the left forearm ----------
for side, sx in (('L', 1), ('R', -1)):
    fa = O[f'TB_Forearm{side}']; a, b = bbox(fa)
    wscale(fa, ((a.x + b.x) / 2, (a.y + b.y) / 2, 0), (1.28, 1.28, 1))
    remat(f'Forearm{side}', 'TB_Shirt', 'sleeve')
    remat(f'GloveCuff{side}', 'TB_Shirt', 'sleeve')
    for n in ('UpperArm', 'ShoulderCap', 'ElbowJoint'): remat(n + side, None, 'sleeve')
for side in 'LR':
    for n in ('Hand', 'Thumb'): remat(n + side, None, 'skin')
loft('TB_BucklerBand', AX, 0, [(1.022, 0.052, 0.052, 0.052), (0.994, 0.053, 0.053, 0.053)], 'TB_Leather', 'leather',
     'Forearm.L', caps=(False, False), solid=0.006)
box('TB_BucklerBuckle', (AX + 0.052, -0.004, 1.008), (0.010, 0.022, 0.020), 'TB_Cork', 'trim', 'Forearm.L', bev=0.002)

# ---------- legs: taupe trousers into chestnut laced mid-calf boots ----------
for n in ('Pelvis', 'ThighL', 'ThighR', 'KneeL', 'KneeR', 'ShinL', 'ShinR'): remat(n, 'TB_Trousers', 'trousers')
for n in ('BootShaftL', 'BootShaftR', 'BootCuffL', 'BootCuffR', 'FootL', 'FootR'): remat(n, 'TB_Boots', 'boots')
for n in ('SoleL', 'SoleR'): remat(n, 'TB_Sole', 'boots')
for side, sx in (('L', 1), ('R', -1)):
    x = sx * 0.085
    for i, z in enumerate((0.300, 0.250, 0.200, 0.150, 0.110)):
        box(f'TB_Lace{side}{i}', (x, -0.060 + 0.010 * (z < 0.13), z), (0.034, 0.010, 0.008), 'TB_Lace', 'trim',
            f'Shin.{side}', rot=(0.2, 0, 0.4 * (-1) ** i), bev=0.002)

# ---------- crossbody strap: his RIGHT shoulder -> LEFT hip, front and back ----------
bpy.context.view_layer.update()
tunic_bvh = world_bvh([O['TB_' + n] for n in ['Torso', 'Yoke'] + PANELS])
surf_strap('TB_StrapFront', tunic_bvh, [(-0.118, 1.43), (-0.06, 1.30), (0.10, 1.06), (0.150, 0.99)], 0.026, 0.006,
           'TB_Leather', 'leather', 'Chest')
surf_strap('TB_StrapBack', tunic_bvh, [(-0.118, 1.43), (-0.06, 1.30), (0.10, 1.06), (0.150, 0.99)], 0.026, 0.006,
           'TB_Leather', 'leather', 'Chest', side=1)
V = []
for k in range(9):
    a = math.pi * k / 8
    p = Vector((-0.118, -math.cos(a) * 0.080, 1.43 + math.sin(a) * 0.040))
    V += [p + Vector((0.013, 0, 0)), p - Vector((0.013, 0, 0))]
mk('TB_StrapTop', V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(8)], 'TB_Leather', 'leather', 'Chest',
   solid=0.005)

# ---------- signature utility belt ----------
belt = wrap_ring('TB_Belt', tunic_bvh, 1.000, 0.948, 0.004, 'TB_Leather', 'leather', 'Hips', solid=0.010)
bpy.context.view_layer.update()
belt_bvh = world_bvh([belt])
def belt_front(x, z=0.974):
    hit = belt_bvh.ray_cast(Vector((x, -0.8, z)), Vector((0, 1, 0)))
    return hit[0].y if hit[0] else -0.13
box('TB_Buckle', (0.0, belt_front(0.0) - 0.004, 0.974), (0.034, 0.010, 0.040), 'TB_Cork', 'trim', 'Hips', bev=0.003)
# chunky pouch on his RIGHT hip with two rolled parchment scrolls sticking out the top
pc = Vector((-0.150, -0.080, 0.935))
box('TB_PouchR', pc, (0.074, 0.060, 0.094), 'TB_Pouch', 'leather', 'Hips', rot=(0, 0, -0.85), bev=0.010)
box('TB_PouchFlapR', pc + Vector((-0.004, -0.005, 0.030)), (0.078, 0.064, 0.040), 'TB_Leather', 'leather', 'Hips',
    rot=(0, 0, -0.85), bev=0.008)
for i, (dx, dy, tl) in enumerate(((0.010, 0.012, (0.10, 0.18, 0)), (-0.014, -0.010, (-0.06, -0.20, 0)))):
    cyl(f'TB_Scroll{i}', pc + Vector((dx, dy, 0.072)), 0.017, 0.110, 'TB_Parchment', 'scroll', 'Hips', tilt=tl)
# three amber vials front-right, three emerald vials front-left, standing in belt loops
for nm, sx, m, g in (('Amber', -1, 'TB_Amber', 'amber'), ('Green', 1, 'TB_Green', 'green')):
    for i, x in enumerate((0.040, 0.068, 0.096)):
        y = belt_front(sx * x) - 0.014
        cyl(f'TB_Vial{nm}{i}', (sx * x, y, 0.982), 0.0145, 0.060, m, g, 'Hips')
        cyl(f'TB_Cork{nm}{i}', (sx * x, y, 1.018), 0.010, 0.014, 'TB_Cork', 'trim', 'Hips')
# secondary pouch on his LEFT hip
pl = Vector((0.152, -0.072, 0.940))
box('TB_PouchL', pl, (0.064, 0.050, 0.078), 'TB_Pouch', 'leather', 'Hips', rot=(0, 0, 0.85), bev=0.009)
box('TB_PouchFlapL', pl + Vector((0.004, -0.004, 0.024)), (0.068, 0.054, 0.034), 'TB_Leather', 'leather', 'Hips',
    rot=(0, 0, 0.85), bev=0.007)

# ---------- head: neat dark espresso hair, parted slightly off-centre (his right) with tidy swept bangs ----------
for n in ('HairCap', 'BackHair', 'SideLockL', 'SideLockR') + tuple(f'Bang{i}' for i in range(5)):
    remat(n, None, 'hair')
for n in ('BrowL', 'BrowR'): remat(n, 'TB_Brow', 'eye')
for n in ('SideLockL', 'SideLockR'):                    # short and tidy: sideburns above the jaw, ears free
    o = O['TB_' + n]; a, b = bbox(o); wscale(o, (0, 0, b.z), (0.92, 0.92, 0.50))
o = O['TB_BackHair']; a, b = bbox(o); wscale(o, (0, 0.02, b.z), (0.97, 0.94, 0.80))
for i in range(5):                                      # bangs swept from the part on his right toward his left
    o = O[f'TB_Bang{i}']; a, b = bbox(o)
    wscale(o, (0, 0, b.z), (1, 1, 0.62))
    wedit(o, lambda w, top=b.z: w + Vector(((top - w.z) * 0.22, 0, 0.014)))
ell('TB_PartTuft', (-0.040, -0.050, 1.785), (0.042, 0.060, 0.020), 'TB_Hair', 'hair', 'Head', rot=(0.2, 0.20, 0))

# ---------- sockets (empty; parent the spear and buckler later) ----------
O['TB_Socket_UpperBack'].name = 'TB_Socket_UpperBackSpear'
sk = O['TB_Socket_UpperBackSpear']
d = Vector((-0.30, 0.0, 1.0)).normalized()     # spear shaft over his right shoulder, point up
yb = Vector((0, 1, 0)); xb = yb.cross(d).normalized()
mw = Matrix((xb, yb, d)).transposed().to_4x4(); mw.translation = Vector((-0.07, 0.150, 1.30)); sk.matrix_world = mw
fb = bpy.data.objects.new('TB_Socket_LeftForearmBuckler', None); fb.empty_display_type = 'ARROWS'
sc.collection.objects.link(fb)
fb.parent = rig; fb.parent_type = 'BONE'; fb.parent_bone = 'Forearm.L'
fm = Matrix.Translation((AX + 0.060, 0.0, 1.008)) @ Euler((0, math.pi / 2, 0)).to_matrix().to_4x4()   # Z out of the outer forearm
fb.matrix_world = fm
for n in ('Socket_RightHand', 'Socket_LeftHip', 'Socket_UpperBackSpear', 'Socket_LeftForearmBuckler'):
    O['TB_' + n].hide_render = True; O['TB_' + n].empty_display_size = 0.08

# ---------- height: 1.73 m from sole to the top of the hair ----------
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

rig.data.pose_position = 'POSE'
for t in list(bpy.data.texts): bpy.data.texts.remove(t)
bpy.data.texts.new('tb_pose.py').write(open(POSE_PY, encoding='utf-8').read())
bpy.data.materials['TB_ID'].use_fake_user = True
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, copy=False)
print("BUILT", OUT_BLEND, "objects", len(sc.objects))
