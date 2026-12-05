# Builds the Red-Eyed Villain (ageless aristocrat mastermind) from a copy of the mentor's rig: same camera, lights,
# toon shader. Ankle-length charcoal robe-coat with a burgundy crossover lapel, maroon waist sash pinned on his LEFT hip,
# floor-length black overcoat draped over the shoulders (maroon lining, empty hanging sleeves), long swept-back black
# hair, glowing ruby third eye. Weaponless and FX-free; scaled to 1.88 m (sole to the top of the hair) at the end.
# usage: blender -b mentor.blend --python build_vl.py -- <out.blend> <vl_pose.py>
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT_BLEND, POSE_PY = ARGS[0], ARGS[1]
HEIGHT = 1.88

sc = bpy.data.scenes['MentorSprite']; sc.name = 'VillainSprite'
for coll in (bpy.data.objects, bpy.data.materials, bpy.data.meshes, bpy.data.cameras, bpy.data.lights,
             bpy.data.armatures, bpy.data.worlds, bpy.data.collections):
    for x in list(coll):
        if x.name.startswith('MN_'): x.name = 'VL_' + x.name[3:]
O = bpy.data.objects
rig = O['VL_Rig']
rig.rotation_euler = (0, 0, 0); rig.location = (0, 0, 0)
rig.data.pose_position = 'REST'
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
bpy.context.view_layer.update()

DEL = ['AbPlate', 'BandageR', 'BandageWrap0', 'BandageWrap1', 'BandageWrap2', 'Belt1', 'Belt2', 'BrachioR',
       'Breastplate', 'Buckle1', 'Buckle2', 'ChestBuckle1', 'ChestBuckle2', 'EyeR', 'Gorget', 'HairFade', 'HairSpikes',
       'HairTop', 'Keel', 'Lame1L', 'Lame1R', 'Lame2L', 'Lame2R', 'LashL', 'LashR', 'PauldronL', 'PauldronR',
       'PauldronRimL', 'PauldronRimR', 'PecL', 'PecR', 'PlateLip', 'PouchFlapL', 'PouchFlapR', 'PouchFlapR2', 'PouchL',
       'PouchR', 'PouchR2', 'StrapA', 'StrapABack', 'StrapB', 'StrapBBack', 'StumpR', 'TailA', 'TailB', 'VambraceL',
       'Socket_UpperBack', 'Socket_LeftHip']
for n in DEL:
    bpy.data.objects.remove(O['VL_' + n], do_unlink=True)

S = rig.matrix_world.to_scale().z           # mentor rig scale; everything below is built in world metres
AX = 0.205                                  # arm axis |x|: lean aristocrat, narrower than the mentor

# ---------- bones: narrower arms; chains for the hair, the sash tails and three overcoat panels ----------
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = rig.data.edit_bones
for side, sx in (('L', 1), ('R', -1)):
    for b in ('UpperArm', 'Forearm', 'Hand'):
        e = eb[f'{b}.{side}']; e.head.x = sx * AX / S; e.tail.x = sx * AX / S
for n in ('Wrap.01', 'Wrap.02', 'Wrap.03'): eb.remove(eb[n])
CHAINS = {'Hair': ('Head', [(0, 0.168, 1.500), (0, 0.198, 1.340), (0, 0.212, 1.170)]),
          'Sash': ('Hips', [(0.098, -0.128, 0.975), (0.108, -0.150, 0.760), (0.116, -0.170, 0.540)]),
          'Cloak.L': ('Chest', [(0.270, 0.010, 1.400), (0.315, 0.040, 0.780), (0.350, 0.060, 0.110)]),
          'Cloak.R': ('Chest', [(-0.270, 0.010, 1.400), (-0.315, 0.040, 0.780), (-0.350, 0.060, 0.110)]),
          'Cloak.B': ('Chest', [(0.0, 0.160, 1.420), (0.0, 0.200, 0.780), (0.0, 0.250, 0.110)])}
for pre, (par, pts) in CHAINS.items():
    for i in range(2):
        e = eb.new(f'{pre}.0{i + 1}')
        e.head = Vector(pts[i]) / S; e.tail = Vector(pts[i + 1]) / S
        e.parent = eb[par] if i == 0 else eb[f'{pre}.01']
        e.use_connect = i > 0
        e.use_deform = True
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

def bbox(ob):
    pts = [ob.matrix_world @ Vector(b) for b in ob.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])

# ---------- materials (3-band toon from the mentor's shader; silver gets 4 bands + specular) ----------
def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def mat(name, cols, src='VL_Leather'):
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

mat('VL_Silver',   [(92, 96, 112), (156, 162, 178), (208, 212, 224), (246, 248, 252)], 'VL_Plate')
mat('VL_Robe',     [(24, 24, 32), (48, 48, 62), (86, 86, 106)])               # matte charcoal-black robe-coat
mat('VL_Shirt',    [(30, 30, 40), (56, 56, 70), (90, 90, 108)])               # dark charcoal mandarin-collar shirt
mat('VL_Over',     [(16, 16, 23), (34, 34, 46), (66, 68, 88)])               # matte black overcoat (outside)
mat('VL_Lining',   [(54, 16, 28), (86, 26, 42), (114, 40, 58)])              # deep burgundy lining
mat('VL_Maroon',   [(66, 18, 32), (104, 30, 48), (136, 48, 66)])             # burgundy-maroon lapel and cuffs
mat('VL_Sash',     [(72, 20, 36), (112, 34, 54), (146, 54, 74)])             # maroon waist sash
mat('VL_Cuff',     [(176, 174, 182), (222, 220, 228), (244, 244, 248)])      # white inner shirt cuffs
mat('VL_Ruby',     [(150, 12, 28), (222, 32, 52), (255, 96, 108)])           # glowing crimson (third eye, brooch)
mat('VL_Glove',    [(16, 16, 20), (32, 32, 40), (58, 58, 70)], 'VL_Glove')   # matte black leather gloves
mat('VL_Skin',     [(184, 174, 188), (224, 216, 222), (246, 242, 244)], 'VL_Skin')   # cool pale alabaster
mat('VL_Hair',     [(10, 10, 16), (30, 32, 46), (100, 116, 148)], 'VL_Hair')   # jet black, blue-slate shine band
mat('VL_HairSheen', [(64, 76, 102), (98, 114, 146), (136, 152, 182)], 'VL_Hair')   # blue-slate shine
mat('VL_Brow',     [(12, 12, 16), (20, 20, 26), (30, 30, 38)], 'VL_Brow')
mat('VL_Trousers', [(18, 18, 24), (32, 32, 42), (54, 54, 68)], 'VL_Trousers')
mat('VL_Boots',    [(14, 14, 18), (30, 30, 38), (60, 60, 74)], 'VL_Boots')  # streamlined black leather boots
mat('VL_Sole',     [(10, 10, 12), (18, 18, 22), (28, 28, 34)], 'VL_Boots')

# ---------- ID groups (pixel pass creases): see vl_pixelize.py ----------
G = dict(trousers=1, robe=2, over=3, lining=4, maroon=5, sash=6, glove=7, trim=8, shirt=9, skin=10, hair=11, eye=12,
         cuff=13, ruby=14, boots=15)
def gid(ob, g): ob.color = (G[g] / 16.0, 0.2, 0.2, 1.0)

def remat(n, m, g):
    o = O['VL_' + n]; o.data.materials.clear(); o.data.materials.append(bpy.data.materials[m]); gid(o, g)

for n in ('Pelvis', 'ThighL', 'ThighR', 'KneeL', 'KneeR', 'ShinL', 'ShinR'): remat(n, 'VL_Trousers', 'trousers')
for n in ('BootShaftL', 'BootShaftR', 'FootL', 'FootR', 'BootCuffL', 'BootCuffR'): remat(n, 'VL_Boots', 'boots')
for n in ('SoleL', 'SoleR'): remat(n, 'VL_Sole', 'boots')
for s in 'LR':                                   # robe-coat sleeves: slimmed mentor arm shapes in charcoal
    for n in ('UpperArm', 'Deltoid', 'Bicep', 'Tricep'):
        o = O[f'VL_{n}{s}']; wscale(o, ((1 if s == 'L' else -1) * AX, 0, 0), (0.86, 0.86, 1)); remat(n + s, 'VL_Robe', 'robe')
o = O['VL_ForearmL']; wscale(o, (AX, 0, 0), (0.90, 0.90, 1)); remat('ForearmL', 'VL_Robe', 'robe')
o = O['VL_BrachioL']; wscale(o, (AX, 0, 0), (0.86, 0.86, 1)); remat('BrachioL', 'VL_Robe', 'robe')
for n in ('GloveL', 'ThumbL', 'FingersL'): remat(n, 'VL_Glove', 'glove')
for n in ('Cranium', 'Jaw', 'Nose', 'Neck'): remat(n, 'VL_Skin', 'skin')
for n in ('BrowL', 'BrowR'): remat(n, 'VL_Brow', 'eye')
for n in ('BrowL', 'BrowR'):                     # sharper, slightly angled brows
    o = O['VL_' + n]; a, b = bbox(o); wscale(o, ((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2), (1.0, 1.0, 0.7))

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
    """Vertical tube; rings = (z, rx, ry_front, ry_back)."""
    V, F = [], []
    for z, rx, ryf, ryb in rings:
        for i in range(seg):
            c, s = se(2 * math.pi * i / seg, n)
            V.append((cx + rx * c, cy - (ryf if s > 0 else ryb) * s, z))
    R = len(rings)
    for k in range(R - 1):
        for i in range(seg):
            j = (i + 1) % seg
            F.append((k * seg + i, k * seg + j, (k + 1) * seg + j, (k + 1) * seg + i))
    for cap, k in ((caps[0], 0), (caps[1], R - 1)):
        if cap:
            V.append((cx, cy, rings[k][0])); c0 = len(V) - 1
            for i in range(seg):
                F.append((k * seg + i, k * seg + (i + 1) % seg, c0))
    return mk(name, V, F, m, g, bone, subsurf=subsurf, solid=solid)

def ell(name, c, r, m, g, bone, rot=(0, 0, 0), keep=None, solid=0.0, u=20, v=12):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    if keep:
        bmesh.ops.delete(bm, geom=[x for x in bm.verts if not keep(x.co)], context='VERTS')
    bmesh.ops.scale(bm, vec=r, verts=bm.verts)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Euler(rot).to_matrix())
    bmesh.ops.translate(bm, vec=Vector(c), verts=bm.verts)
    V = [x.co.copy() for x in bm.verts]; idx = {x: i for i, x in enumerate(bm.verts)}
    F = [tuple(idx[x] for x in f.verts) for f in bm.faces]; bm.free()
    return mk(name, V, F, m, g, bone, solid=solid)

def band(name, cx, cy, zt, zb, rt, rb, a0, a1, m, g, bone, seg=16, sy=1.0, solid=0.01):
    """Open partial cone around a vertical axis; angles in degrees from +X (270 = front)."""
    V, F = [], []
    for z, r in ((zt, rt), (zb, rb)):
        for i in range(seg + 1):
            a = math.radians(a0 + (a1 - a0) * i / seg)
            V.append((cx + r * math.cos(a), cy + r * sy * math.sin(a), z))
    for i in range(seg):
        F.append((i, i + 1, seg + 2 + i, seg + 1 + i))
    return mk(name, V, F, m, g, bone, solid=solid, subsurf=1)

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

def wrap_ring(name, bvh, zt, zb, off, m, g, bone, seg=40, solid=0.007):
    V, F = [], []
    for i in range(seg):
        th = 360 * i / seg; a = math.radians(th)
        for z in (zb, zt):
            r = (surf_r(bvh, th, z) or 0.14) + off
            V.append((r * math.cos(a), -r * math.sin(a), z))
    for i in range(seg):
        j = (i + 1) % seg
        F.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    return mk(name, V, F, m, g, bone, solid=solid, subsurf=1)

def surf_strap(name, bvh, pts, w, off, m, g, bone, side=-1, steps=30, solid=0.005):
    """Strip lying on the surface seen from the front (side=-1) along (x, z) points."""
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
            if w <= 0: continue
            if b not in groups: groups[b] = ob.vertex_groups.new(name=b)
            groups[b].add([v.index], w, 'REPLACE')

def clamp(x, a=0.0, b=1.0): return min(max(x, a), b)

def slab(name, pts, widths, thick, m, g, seg=12, per=5, side=None):
    """Flattened tapering tube along a polyline (Catmull-Rom): width across X (or `side`), thickness across the rest."""
    P = [Vector(p) for p in pts]
    path, wd, th = [], [], []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(per):
            t = k / per
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            path.append(q); wd.append(widths[i] + (widths[i + 1] - widths[i]) * t); th.append(thick[i] + (thick[i + 1] - thick[i]) * t)
    path.append(P[-1]); wd.append(widths[-1]); th.append(thick[-1])
    V, F = [], []
    sv = Vector(side) if side else Vector((1, 0, 0))
    for i, p in enumerate(path):
        T = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        n1 = (sv - T * sv.dot(T)).normalized(); n2 = T.cross(n1)
        for j in range(seg):
            a = 2 * math.pi * j / seg
            V.append(p + n1 * math.cos(a) * wd[i] / 2 + n2 * math.sin(a) * th[i] / 2)
    for i in range(len(path) - 1):
        for j in range(seg):
            j2 = (j + 1) % seg
            F.append((i * seg + j, i * seg + j2, (i + 1) * seg + j2, (i + 1) * seg + j))
    V.append(path[-1]); c1 = len(V) - 1
    for j in range(seg):
        F.append((len(path) * seg - seg + j, len(path) * seg - seg + (j + 1) % seg, c1))
    return mk(name, V, F, m, g, None)

def chain_w(chain, z_top, z_mid, z_bot, root='Chest'):
    """Weights for a 2-bone hanging chain: root above z_top, blend over the two segments below."""
    def w(z):
        t = clamp((z_top - z) / (z_top - z_mid) * 1.0)
        u = clamp((z_mid - z) / (z_mid - z_bot))
        return {root: 1 - t, chain + '.01': t * (1 - u), chain + '.02': t * u}
    return w

# ---------- robe-coat torso: fitted, lean, double-breasted ----------
TORSO = [(0.930, 0.150, 0.112, 0.108), (1.000, 0.138, 0.102, 0.098), (1.100, 0.144, 0.104, 0.098),
         (1.200, 0.156, 0.110, 0.102), (1.300, 0.164, 0.112, 0.104), (1.370, 0.160, 0.104, 0.100),
         (1.420, 0.138, 0.090, 0.090), (1.455, 0.098, 0.070, 0.072), (1.475, 0.066, 0.058, 0.060)]
torso = loft('VL_Torso', 0, 0, TORSO, 'VL_Robe', 'robe', 'Chest', seg=32, n=2.3, caps=(True, False))
# mandarin collar of the inner shirt, thin silver front seam, glowing crimson teardrop brooch at the throat
band('VL_Collar', 0, 0.002, 1.530, 1.462, 0.060, 0.066, -84, 264, 'VL_Shirt', 'shirt', 'Chest', seg=28, solid=0.008)
bpy.context.view_layer.update()
bvh_t = world_bvh([torso])
surf_strap('VL_ShirtFront', bvh_t, [(0.0, 1.468), (0.0, 1.300)], 0.050, 0.004, 'VL_Shirt', 'shirt', 'Chest')
surf_strap('VL_ShirtSeam', bvh_t, [(0.0, 1.462), (0.0, 1.300)], 0.007, 0.007, 'VL_Silver', 'trim', 'Chest',
           solid=0.003)
ell('VL_BroochRim', (0.0, -0.070, 1.468), (0.016, 0.006, 0.020), 'VL_Silver', 'trim', 'Chest')
ell('VL_Brooch', (0.0, -0.076, 1.464), (0.010, 0.005, 0.015), 'VL_Ruby', 'ruby', 'Chest')
# bold burgundy asymmetric crossover lapel with silver vine trim: the wide front flap crosses from his right
# shoulder down to his left waist; a narrower lapel turns back on his right
LAP_L = [(0.050, 1.462), (0.092, 1.405), (0.084, 1.320), (0.058, 1.200), (0.036, 1.070)]
LAP_R = [(-0.050, 1.462), (-0.090, 1.405), (-0.072, 1.330), (-0.030, 1.255)]
surf_strap('VL_LapelL', bvh_t, LAP_L, 0.058, 0.006, 'VL_Maroon', 'maroon', 'Chest', solid=0.006)
surf_strap('VL_LapelR', bvh_t, LAP_R, 0.050, 0.006, 'VL_Maroon', 'maroon', 'Chest', solid=0.006)
surf_strap('VL_LapelTrimL', bvh_t, [(x + 0.030, z) for x, z in LAP_L], 0.008, 0.010, 'VL_Silver', 'trim', 'Chest',
           solid=0.003)
surf_strap('VL_LapelTrimR', bvh_t, [(x - 0.026, z) for x, z in LAP_R], 0.008, 0.010, 'VL_Silver', 'trim', 'Chest',
           solid=0.003)
for i, z in enumerate((1.290, 1.200, 1.110)):    # small silver buttons, double-breasted, beside the crossover edge
    for j, x in enumerate((-0.052, -0.006)):
        r = surf_r(bvh_t, math.degrees(math.atan2(0.10, x)), z) or 0.10
        ell(f'VL_Button{i}{j}', (x, -math.sqrt(max(r * r - x * x, 0.0)) - 0.006, z), (0.008, 0.005, 0.008),
            'VL_Silver', 'trim', 'Chest')

# ---------- ankle-length robe skirt with a front split just right of centre, silver vine filigree at the hem ----------
SK = [(1.030, 0.142, 0.106, 0.102), (0.920, 0.160, 0.118, 0.112), (0.750, 0.178, 0.128, 0.124),
      (0.500, 0.198, 0.140, 0.140), (0.250, 0.214, 0.150, 0.152), (0.105, 0.222, 0.156, 0.158)]
SPLIT = 102.0                                    # degrees: 90 = front centre, >90 = toward his right

def sk_pt(z, adeg, off=0.0):
    k = max(i for i in range(len(SK) - 1) if SK[i][0] >= z) if z <= SK[0][0] else 0
    k = min(k, len(SK) - 2)
    t = clamp((SK[k][0] - z) / (SK[k][0] - SK[k + 1][0]))
    rx, rf, rb = [SK[k][j] + (SK[k + 1][j] - SK[k][j]) * t for j in (1, 2, 3)]
    a = math.radians(adeg); s = math.sin(a)
    return Vector(((rx + off) * math.cos(a), -((rf if s > 0 else rb) + off) * s, z))

def sk_gap(z):                                   # closed above the knee, opening toward the hem
    return 7.0 * clamp((0.62 - z) / (0.62 - SK[-1][0])) ** 1.2

def sk_sheet(name, zs, a_of, m, g, off=0.0, cols=56, solid=0.008):
    V, F = [], []
    for z in zs:
        a0, a1 = a_of(sk_gap(z))
        for i in range(cols + 1):
            V.append(sk_pt(z, a0 + (a1 - a0) * i / cols, off))
    for r in range(len(zs) - 1):
        for i in range(cols):
            F.append((r * (cols + 1) + i, r * (cols + 1) + i + 1, (r + 1) * (cols + 1) + i + 1, (r + 1) * (cols + 1) + i))
    return mk(name, V, F, m, g, None, solid=solid, subsurf=1)

ZS = [SK[0][0] - (SK[0][0] - SK[-1][0]) * k / 20 for k in range(21)]
def skirt_w(co):
    t = clamp((0.92 - co.z) / 0.80) * 0.45
    sl = clamp(co.x / 0.12 * 0.5 + 0.5)
    return {'Hips': 1 - t, 'Thigh.L': t * sl, 'Thigh.R': t * (1 - sl)}
parts = [sk_sheet('VL_Skirt', ZS, lambda g: (SPLIT + g, SPLIT + 360 - g), 'VL_Robe', 'robe')]
for nm, f in (('A', lambda g: (SPLIT + g, SPLIT + g + 2.6)), ('B', lambda g: (SPLIT + 360 - g - 2.6, SPLIT + 360 - g))):
    parts.append(sk_sheet(f'VL_SplitTrim{nm}', ZS, f, 'VL_Silver', 'trim', off=0.004, cols=2, solid=0.003))
parts.append(sk_sheet('VL_HemTrim', [SK[-1][0] + 0.020, SK[-1][0] + 0.004],
                      lambda g: (SPLIT + g, SPLIT + 360 - g), 'VL_Silver', 'trim', off=0.004, solid=0.003))
# withered-vine filigree climbing the lower front corners beside the split (thin zig-zag silver sprigs)
for nm, a0, sgn in (('A', SPLIT + 9, 1), ('B', SPLIT - 9, -1), ('C', SPLIT + 24, 1), ('D', SPLIT - 26, -1)):
    zs = [SK[-1][0] + 0.02 + 0.026 * k for k in range(8 if nm in 'AB' else 5)]
    V, F = [], []
    for k, z in enumerate(zs):
        a = a0 + sgn * 3.0 * (k % 2)
        p = sk_pt(z, a, 0.004); q = sk_pt(z, a + 1.6, 0.004)
        V += [p, q]
    for k in range(len(zs) - 1):
        F.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
    parts.append(mk(f'VL_Vine{nm}', V, F, 'VL_Silver', 'trim', None, solid=0.003))
for o in parts: skin_to(o, skirt_w)

# ---------- maroon cloth sash pinned on his LEFT hip by a silver medallion, two long tails down his left thigh ----------
bpy.context.view_layer.update()
bvh_w = world_bvh([torso, parts[0]])
wrap_ring('VL_Sash', bvh_w, 1.048, 0.968, 0.007, 'VL_Sash', 'sash', 'Hips', solid=0.010)
MED = Vector((0.090, -0.124, 1.004))
ell('VL_MedallionRim', MED, (0.030, 0.010, 0.030), 'VL_Silver', 'trim', 'Hips', rot=(0, 0, 0.55))
ell('VL_Medallion', MED + Vector((0.003, -0.006, 0)), (0.016, 0.006, 0.016), 'VL_Lining', 'maroon', 'Hips',
    rot=(0, 0, 0.55))

def tail(name, top, length, w0, w1, yaw, out):
    V, F = [], []
    d = Vector((math.cos(yaw), math.sin(yaw), 0)); rows = 12
    for k in range(rows + 1):
        t = k / rows; c = Vector(top) + Vector((0, 0, -length * t)) + Vector(out) * t
        w = w0 + (w1 - w0) * t
        V += [c + d * w / 2, c - d * w / 2]
    V[-2].z -= 0.020; V[-1].z += 0.006          # cut at a slant
    for k in range(rows):
        F.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
    ob = mk(name, V, F, 'VL_Sash', 'sash', None, solid=0.006, subsurf=1)
    skin_to(ob, lambda co: chain_w('Sash', top[2] - 0.015, top[2] - length * 0.48, top[2] - length, 'Hips')(co.z))
    return ob
tail('VL_SashTailA', MED + Vector((-0.010, -0.010, -0.022)), 0.440, 0.064, 0.056, 0.30, (0.010, -0.050, 0))
tail('VL_SashTailB', MED + Vector((0.016, -0.004, -0.030)), 0.380, 0.056, 0.050, 0.55, (0.030, -0.040, 0))

# ---------- sleeves: burgundy cuffs with silver trim over white shirt cuffs, black dress gloves ----------
loft('VL_CuffL', AX, 0, [(0.972, 0.050, 0.050, 0.050), (0.962, 0.060, 0.060, 0.060), (0.912, 0.064, 0.064, 0.064),
                         (0.904, 0.060, 0.060, 0.060)], 'VL_Maroon', 'maroon', 'Forearm.L', caps=(False, False),
     solid=0.006)
loft('VL_CuffTrimL', AX, 0, [(0.976, 0.058, 0.058, 0.058), (0.966, 0.062, 0.062, 0.062)], 'VL_Silver', 'trim',
     'Forearm.L', caps=(False, False), solid=0.004)
loft('VL_ShirtCuffL', AX, 0, [(0.912, 0.046, 0.046, 0.046), (0.892, 0.045, 0.045, 0.045)], 'VL_Cuff', 'cuff',
     'Forearm.L', caps=(False, False), solid=0.005)
for n, b in (('ForearmL', 'Forearm.R'), ('BrachioL', 'Forearm.R'), ('GloveL', 'Hand.R'), ('ThumbL', 'Hand.R'),
             ('FingersL', 'Hand.R'), ('CuffL', 'Forearm.R'), ('CuffTrimL', 'Forearm.R'), ('ShirtCuffL', 'Forearm.R')):
    mirror_copy(O['VL_' + n], 'VL_' + n[:-1] + 'R', b)

# ---------- floor-length black overcoat draped over the shoulders: maroon lining, open front, empty sleeves ----------
MR = [(1.540, 0.072, 0.064, 0.074, 78), (1.490, 0.150, 0.096, 0.104, 56), (1.445, 0.250, 0.132, 0.140, 52),
      (1.390, 0.292, 0.150, 0.160, 58), (1.300, 0.300, 0.156, 0.170, 62), (1.000, 0.312, 0.166, 0.188, 63),
      (0.650, 0.330, 0.180, 0.214, 64), (0.300, 0.352, 0.196, 0.244, 66), (0.075, 0.366, 0.204, 0.260, 68)]
HEM = MR[-1][0]

def mantle_pt(z, adeg, off=0.0):
    k = max(i for i in range(len(MR) - 1) if MR[i][0] >= z) if z <= MR[0][0] else 0
    k = min(k, len(MR) - 2)
    t = clamp((MR[k][0] - z) / (MR[k][0] - MR[k + 1][0]))
    rx, rf, rb, gap = [MR[k][j] + (MR[k + 1][j] - MR[k][j]) * t for j in (1, 2, 3, 4)]
    a = math.radians(adeg); s = math.sin(a)
    return Vector(((rx + off) * math.cos(a), -((rf if s > 0 else rb) + off) * s, z)), gap

def mantle_sheet(name, zs, a_of, m, g, off=0.0, cols=48, solid=0.006):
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

def cloak_w(co):
    """Upper coat rides the chest; lower coat splits into left, back and right panels (2-bone chains each)."""
    a = math.degrees(math.atan2(-co.y, co.x)) % 360          # 0 = his left, 90 = front, 180 = right, 270 = back
    def near(c): return max(0.0, 1 - min(abs(a - c), 360 - abs(a - c)) / 90.0)
    wl, wr, wb = near(0) + near(60) * 0.6, near(180) + near(120) * 0.6, near(270)
    s = wl + wr + wb or 1.0
    wl, wr, wb = wl / s, wr / s, wb / s
    t = clamp((1.40 - co.z) / 0.62); u = clamp((0.78 - co.z) / 0.67)
    out = {'Chest': 1 - t}
    for ch, w in (('Cloak.L', wl), ('Cloak.R', wr), ('Cloak.B', wb)):
        out[ch + '.01'] = t * (1 - u) * w; out[ch + '.02'] = t * u * w
    return out

ZC = [MR[0][0] - (MR[0][0] - HEM) * (k / 26) ** 1.15 for k in range(27)]
cape = [mantle_sheet('VL_Overcoat', ZC, lambda g: (90 + g, 450 - g), 'VL_Over', 'over'),
        mantle_sheet('VL_OvercoatLining', ZC[1:], lambda g: (90 + g + 1, 450 - g - 1), 'VL_Lining', 'lining',
                     off=-0.016, solid=0.004)]
for side, sgn in (('L', -1), ('R', 1)):          # lining turned out along the front edges so the maroon reads from the front
    cape.append(mantle_sheet(f'VL_Facing{side}', ZC[1:],
                             (lambda g, s=sgn: (90 + g - 0.5, 90 + g + 6) if s > 0 else (450 - g - 6, 450 - g + 0.5)),
                             'VL_Lining', 'lining', off=0.006, cols=4, solid=0.004))
for o in cape: skin_to(o, cloak_w)
# empty overcoat sleeves hanging at his sides, maroon-and-silver cuffs
for side, sx in (('L', 1), ('R', -1)):
    top = Vector((sx * 0.300, 0.004, 1.395)); bot = Vector((sx * 0.352, 0.014, 0.800))
    pts = [top.lerp(bot, k / 6) for k in range(7)]
    sl = slab(f'VL_HangSleeve{side}', pts, [0.118, 0.122, 0.128, 0.132, 0.138, 0.142, 0.146],
              [0.100, 0.104, 0.108, 0.112, 0.116, 0.120, 0.124], 'VL_Over', 'over', side=(0, 1, 0))
    cf = slab(f'VL_HangCuff{side}', [bot + Vector((0, 0, 0.070)), bot + Vector((0, 0, -0.004))],
              [0.156, 0.160], [0.132, 0.136], 'VL_Maroon', 'maroon', side=(0, 1, 0))
    tr = slab(f'VL_HangCuffTrim{side}', [bot + Vector((0, 0, 0.078)), bot + Vector((0, 0, 0.064))],
              [0.160, 0.162], [0.136, 0.138], 'VL_Silver', 'trim', side=(0, 1, 0))
    ch = 'Cloak.' + side
    for o in (sl, cf, tr):
        skin_to(o, lambda co, c=ch: chain_w(c, 1.40, 0.78, 0.11)(co.z))

# ---------- hair: sleek swept-back jet black, falling long past the shoulders down his upper back ----------
cr = O['VL_Cranium']; cmn, cmx = bbox(cr)
hc = (cmn + cmx) / 2
CV = [cr.matrix_world @ v.co for v in cr.data.vertices]
CF = [tuple(p.vertices) for p in cr.data.polygons]
bvh_h = BVHTree.FromPolygons(CV, CF)

def shell(name, s, keep, m, g, solid, push=None):
    V = [hc + Vector(((v - hc).x * s[0], (v - hc).y * s[1], (v - hc).z * s[2])) for v in CV]
    if push: V = [push(v) for v in V]
    F = [f for f in CF if keep(sum((V[i] for i in f), Vector()) / len(f))]
    used = sorted({i for f in F for i in f}); remap = {o: n for n, o in enumerate(used)}
    return mk(name, [V[i] for i in used], [tuple(remap[i] for i in f) for f in F], m, g, 'Head', solid=solid)

def hairline(c):                               # high swept-back hairline: clear forehead, temples, ears free
    if c.y < -0.040: return c.z > 1.712 - 0.030 * (abs(c.x) / 0.11)
    if c.y < 0.030: return c.z > 1.640
    return c.z > 1.520
shell('VL_HairCap', (1.035, 1.035, 1.03), hairline, 'VL_Hair', 'hair', 0.008)
# swept-back volume over the crown, slightly lifted at the front
shell('VL_HairSweep', (1.055, 1.06, 1.05), lambda c: c.z > 1.745 and c.y > -0.060, 'VL_Hair', 'hair', 0.008,
      push=lambda v: v + Vector((0, 0.006, 0.002)))
# crisp blue-slate shine bands combed back over the crown, so the hair never merges with the black coat
bpy.context.view_layer.update()
bvh_hair = world_bvh([O['VL_HairCap'], O['VL_HairSweep']])
for nm, x0, x1 in (('A', -0.050, -0.062), ('B', 0.034, 0.046)):
    P = []
    for k in range(13):
        y = -0.080 + 0.200 * k / 12; x = x0 + (x1 - x0) * k / 12
        hit = bvh_hair.ray_cast(Vector((x, y, 2.2)), Vector((0, 0, -1)))
        if hit[0] is None or hit[0].z < 1.62: continue
        P.append((hit[0] + hit[1] * 0.004, hit[1]))
    V, F = [], []
    for i, (q, nrm) in enumerate(P):
        T = (P[min(i + 1, len(P) - 1)][0] - P[max(i - 1, 0)][0]).normalized()
        B = T.cross(nrm).normalized(); w = 0.018 * math.sin(math.pi * (i + 0.5) / len(P)) + 0.004
        V += [q + B * w / 2, q - B * w / 2]
    for i in range(len(P) - 1):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    mk(f'VL_HairSheen{nm}', V, F, 'VL_HairSheen', 'hair', 'Head', solid=0.002)
# long back fall from the crown down over the overcoat collar to the upper back (rides the Hair chain)
back = slab('VL_HairBack', [(0, 0.080, 1.735), (0, 0.112, 1.640), (0, 0.140, 1.560), (0, 0.172, 1.480),
                            (0, 0.196, 1.380), (0, 0.208, 1.270), (0, 0.214, 1.175)],
            [0.170, 0.172, 0.160, 0.146, 0.128, 0.104, 0.064], [0.044, 0.040, 0.036, 0.032, 0.028, 0.022, 0.014],
            'VL_Hair', 'hair')
def hair_w(co):
    t = clamp((1.540 - co.z) / 0.06)
    w = chain_w('Hair', 1.500, 1.340, 1.170, 'Head')(co.z)
    return {k: (v * t if k != 'Head' else 1 - t + v * t) for k, v in w.items()}
skin_to(back, hair_w)
# long side strands swept behind the ears, falling to the shoulders
for side, sx in (('L', 1), ('R', -1)):
    st = slab(f'VL_HairSide{side}', [(sx * 0.098, -0.030, 1.700), (sx * 0.112, 0.000, 1.640), (sx * 0.118, 0.030, 1.580),
                                     (sx * 0.122, 0.056, 1.520), (sx * 0.128, 0.078, 1.470)],
              [0.036, 0.040, 0.038, 0.032, 0.020], [0.022, 0.022, 0.020, 0.018, 0.012], 'VL_Hair', 'hair',
              side=(0, 1, 0))
    attach(st, 'Head')

# ---------- face: glowing ruby third eye on the forehead; helpers for the painted eyes, smirk and third eye ----------
hit = bvh_h.ray_cast(Vector((0.0, -0.4, 1.698)), Vector((0, 1, 0)))
TE = hit[0] + Vector((0, -0.003, 0))
ell('VL_ThirdEyeGem', TE, (0.010, 0.005, 0.019), 'VL_Ruby', 'ruby', 'Head')
te = bpy.data.objects.new('VL_ThirdEye', None); sc.collection.objects.link(te)
te.parent = rig; te.parent_type = 'BONE'; te.parent_bone = 'Head'; te.matrix_world = Matrix.Translation(TE + Vector((0, -0.006, 0)))
mo = O['VL_LipScar']; mo.name = 'VL_Mouth'
el = O['VL_EyeLoc.L'].matrix_world.translation
mw = mo.matrix_world.copy(); mw.translation = Vector((0.0, el.y - 0.004, el.z - 0.066)); mo.matrix_world = mw

# ---------- sockets (empty; spawn the black-crimson flame / energy VFX here in Godot) ----------
def socket(name, bone, loc):
    e = bpy.data.objects.new(name, None); e.empty_display_type = 'ARROWS'; sc.collection.objects.link(e)
    e.parent = rig; e.parent_type = 'BONE'; e.parent_bone = bone
    e.matrix_world = Matrix.Translation(loc)
    return e
sk = O['VL_Socket_LeftHand']; sk.name = 'VL_Socket_LeftHandMagic'
HL = rig.data.bones['Hand.L']
mw = sk.matrix_world.copy(); mw.translation = rig.matrix_world @ ((HL.head_local + HL.tail_local) / 2) + Vector((-0.012, -0.020, 0))
sk.matrix_world = mw
HR = rig.data.bones['Hand.R']; sr = O['VL_Socket_RightHand']
mw = sr.matrix_world.copy(); mw.translation = rig.matrix_world @ ((HR.head_local + HR.tail_local) / 2); sr.matrix_world = mw
socket('VL_Socket_ThirdEyeFX', 'Head', TE + Vector((0, -0.010, 0)))
for n in ('Socket_RightHand', 'Socket_LeftHandMagic', 'Socket_ThirdEyeFX'):
    O['VL_' + n].hide_render = True; O['VL_' + n].empty_display_size = 0.08

# ---------- height: 1.88 m from sole to the top of the hair ----------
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
bpy.data.texts.new('vl_pose.py').write(open(POSE_PY, encoding='utf-8').read())
bpy.data.materials['VL_ID'].use_fake_user = True
for c in list(bpy.data.collections):
    if not c.objects and not c.children: bpy.data.collections.remove(c)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, copy=False)
print("BUILT", OUT_BLEND, "objects", len(sc.objects))
