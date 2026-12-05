# Builds the Lieutenant Boss (Act 3 finale humanoid monster) from a copy of the mentor's rig: same camera, lights,
# toon shader. Obsidian chitin exoskeleton with midnight-violet highlights, glowing crimson vein fissures, swept-back
# horns and cheek fins, three glowing eyes, spiked shoulders, tattered maroon waist wrap with rigged flap and tails,
# 3-toed clawed feet. Weaponless base form; the morphed crimson-core left forearm is a second, hidden mesh state on
# bone_l_morph_arm (collection LT_LeftArm_Morph) that the pose script swaps in for the morphed sheet.
# Scaled so the top of the skull is 1.94 m above the claw soles (the horn crests rise ~0.12 m above that).
# usage: blender -b mentor.blend --python build_lt.py -- <out.blend> <lt_pose.py>
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT_BLEND, POSE_PY = ARGS[0], ARGS[1]
HEIGHT = 1.94                               # sole to the top of the skull (horns excluded)

sc = bpy.data.scenes['MentorSprite']; sc.name = 'LieutenantSprite'
for coll in (bpy.data.objects, bpy.data.materials, bpy.data.meshes, bpy.data.cameras, bpy.data.lights,
             bpy.data.armatures, bpy.data.worlds, bpy.data.collections):
    for x in list(coll):
        if x.name.startswith('MN_'): x.name = 'LT_' + x.name[3:]
O = bpy.data.objects
rig = O['LT_Rig']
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
       'Nose', 'BrowL', 'BrowR', 'BootCuffL', 'BootCuffR', 'FootL', 'FootR', 'Socket_UpperBack', 'Socket_LeftHip',
       'Socket_LeftHand']
for n in DEL:
    bpy.data.objects.remove(O['LT_' + n], do_unlink=True)

S = rig.matrix_world.to_scale().z           # mentor rig scale; everything below is built in world metres
AX = 0.215                                  # arm axis |x|: lean, a little narrower than the mentor

# ---------- bones: arms in; chains for the front flap and the side/back tails; modular morph-arm bone ----------
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = rig.data.edit_bones
for side, sx in (('L', 1), ('R', -1)):
    for b in ('UpperArm', 'Forearm', 'Hand'):
        e = eb[f'{b}.{side}']; e.head.x = sx * AX / S; e.tail.x = sx * AX / S
for n in ('Wrap.01', 'Wrap.02', 'Wrap.03'): eb.remove(eb[n])
CHAINS = {'Flap': ('Hips', [(0.0, -0.132, 0.960), (0.0, -0.150, 0.735), (0.0, -0.162, 0.510)]),
          'TailL': ('Hips', [(0.150, 0.030, 0.965), (0.192, 0.080, 0.740), (0.226, 0.120, 0.505), (0.250, 0.150, 0.270)]),
          'TailR': ('Hips', [(-0.150, 0.030, 0.965), (-0.192, 0.080, 0.740), (-0.226, 0.120, 0.505), (-0.250, 0.150, 0.270)]),
          'TailB': ('Hips', [(0.0, 0.122, 0.965), (0.0, 0.160, 0.700), (0.0, 0.186, 0.430)])}
for pre, (par, pts) in CHAINS.items():
    for i in range(len(pts) - 1):
        e = eb.new(f'{pre}.0{i + 1}')
        e.head = Vector(pts[i]) / S; e.tail = Vector(pts[i + 1]) / S
        e.parent = eb[par] if i == 0 else eb[f'{pre}.0{i}']
        e.use_connect = i > 0
        e.use_deform = True
fl = eb['Forearm.L']
e = eb.new('bone_l_morph_arm'); e.head = fl.head.copy(); e.tail = fl.tail.copy()
e.parent = fl; e.use_connect = False; e.use_deform = False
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

# ---------- materials (3-band toon from the mentor's shader; metal gets 4 bands + specular) ----------
def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def mat(name, cols, src='LT_Leather'):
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


mat('LT_Chitin',  [(22, 19, 38), (46, 40, 76), (84, 76, 134), (142, 134, 200)], 'LT_Plate')   # obsidian, violet sheen
mat('LT_ChitinL', [(19, 17, 34), (41, 36, 68), (76, 68, 122), (130, 122, 186)], 'LT_Plate')      # legs, a touch darker
mat('LT_Horn',    [(16, 13, 28), (36, 30, 60), (78, 70, 128), (150, 142, 206)], 'LT_Plate')   # glossy horns, spikes, fins
mat('LT_Claw',    [(22, 20, 32), (52, 48, 76), (100, 94, 134)])                              # claw tips
mat('LT_Vein',    [(176, 16, 36), (228, 36, 58), (255, 110, 120)])                           # glowing crimson fissures
mat('LT_Core',    [(236, 46, 66), (255, 102, 112), (255, 196, 196)])                         # morph mana core
mat('LT_Sash',    [(58, 20, 30), (92, 32, 46), (124, 52, 68)])                               # tattered dark maroon
mat('LT_SashIn',  [(44, 15, 24), (70, 26, 38), (98, 40, 54)])                                # inner layer / loincloth
mat('LT_Sole',    [(10, 9, 19), (26, 22, 44), (50, 45, 84)])

# ---------- ID groups (pixel pass creases): see lt_pixelize.py ----------
G = dict(legs=1, torso=2, sash=3, sashin=4, arm=5, hand=6, spike=7, vein=8, claw=9, head=10, horn=11, eye=12,
         morph=13, core=14)
def gid(ob, g): ob.color = (G[g] / 16.0, 0.2, 0.2, 1.0)

def remat(n, m, g):
    o = O['LT_' + n]; o.data.materials.clear(); o.data.materials.append(bpy.data.materials[m]); gid(o, g)


for n in ('Pelvis', 'ThighL', 'ThighR', 'KneeL', 'KneeR', 'ShinL', 'ShinR', 'BootShaftL', 'BootShaftR'):
    remat(n, 'LT_ChitinL', 'legs')
for s, sx in (('L', 1), ('R', -1)):          # sinewy legs: slimmer thighs and calves
    for n, f in (('Thigh', 0.92), ('Knee', 0.92), ('Shin', 0.90), ('BootShaft', 0.84)):
        o = O[f'LT_{n}{s}']; a, b = bbox(o); wscale(o, ((a.x + b.x) / 2, (a.y + b.y) / 2, 0), (f, f, 1))
for n in ('SoleL', 'SoleR'):                  # kept only as the ground reference for the pose script
    remat(n, 'LT_Sole', 'legs'); O['LT_' + n].hide_render = True
for s in 'LR':
    for n in ('UpperArm', 'Deltoid', 'Bicep', 'Tricep'):
        o = O[f'LT_{n}{s}']; wscale(o, ((1 if s == 'L' else -1) * AX, 0, 0), (0.80, 0.82, 1)); remat(n + s, 'LT_Chitin', 'arm')
for n in ('ForearmL', 'BrachioL'):
    o = O['LT_' + n]; wscale(o, (AX, 0, 0), (0.80, 0.82, 1)); remat(n, 'LT_Chitin', 'arm')
for n in ('GloveL', 'ThumbL', 'FingersL'): remat(n, 'LT_Chitin', 'hand')
for n in ('Cranium', 'Jaw'): remat(n, 'LT_Chitin', 'head')
remat('Neck', 'LT_Chitin', 'torso')
o = O['LT_Neck']; wscale(o, (0, 0, 0), (0.86, 0.86, 1))
o = O['LT_Jaw']; a, b = bbox(o); wscale(o, (0, (a.y + b.y) / 2, b.z), (0.84, 0.96, 1.06))      # narrow, long jaw
o = O['LT_Cranium']; a, b = bbox(o); wscale(o, (0, 0, a.z), (0.94, 1.04, 1.02))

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


def cone(name, p0, p1, r0, m, g, bone, r1=0.0015, mid=None):
    pts = [Vector(p0), Vector(mid), Vector(p1)] if mid else [Vector(p0), Vector(p1)]
    w = [2 * r0, r0 * 1.1, 2 * r1] if mid else [2 * r0, 2 * r1]
    ob = slab(name, pts, w, w, m, g, seg=8, per=4)
    if bone: attach(ob, bone)
    return ob

def blade(name, pts, widths, thick, m, g, bone, side, core=None):
    """Flat curved blade (fins, horns' cheek fins, morph prongs); core=True adds a glowing crimson centre groove."""
    ob = slab(name, pts, widths, [thick] * len(pts), m, g, seg=10, per=5, side=side)
    if bone: attach(ob, bone)
    if core:
        c = slab(name + 'Glow', pts[:-1] + [Vector(pts[-2]).lerp(Vector(pts[-1]), 0.7)],
                 [w * 0.42 for w in widths[:-1]] + [widths[-1] * 0.5 + 0.002], [thick * 1.5] * len(pts), 'LT_Vein', 'vein',
                 seg=10, per=5, side=side)
        if bone: attach(c, bone)
    return ob

def chain_wn(chain, zs, root='Hips'):
    """Weights for an n-bone hanging chain with bone k spanning zs[k] -> zs[k + 1]."""
    n = len(zs) - 1
    def w(z):
        if z >= zs[0]: s = 0.0
        else:
            s = n
            for k in range(n):
                if z >= zs[k + 1]:
                    s = k + (zs[k] - z) / (zs[k] - zs[k + 1]); break
        out = {root: clamp(1 - s * 2.2)}
        for k in range(n):
            out[f'{chain}.0{k + 1}'] = max(0.0, 1 - abs(s - (k + 0.5)) * 1.25) * clamp(s * 2.2)
        tot = sum(out.values()) or 1.0
        return {b: v / tot for b, v in out.items()}
    return w

# ---------- torso: lean V-taper chitin exoskeleton, sculpted pecs and abs ----------
TORSO = [(0.940, 0.140, 0.100, 0.096), (1.020, 0.122, 0.088, 0.086), (1.100, 0.132, 0.094, 0.090),
         (1.200, 0.160, 0.106, 0.100), (1.290, 0.184, 0.114, 0.106), (1.360, 0.186, 0.110, 0.104),
         (1.410, 0.160, 0.096, 0.094), (1.450, 0.110, 0.072, 0.076), (1.480, 0.062, 0.054, 0.056)]
torso = loft('LT_Torso', 0, 0, TORSO, 'LT_Chitin', 'torso', 'Chest', seg=32, n=2.2, caps=(True, False))
body = [torso]
for s, sx in (('L', 1), ('R', -1)):
    body.append(ell(f'LT_Pec{s}', (sx * 0.072, -0.090, 1.302), (0.076, 0.036, 0.056), 'LT_Chitin', 'torso', 'Chest',
                    rot=(0.15, 0, sx * -0.10)))
    for i, z in enumerate((1.205, 1.135, 1.065)):
        body.append(ell(f'LT_Ab{s}{i}', (sx * 0.031, -0.084 + 0.004 * i, z), (0.027, 0.018, 0.030), 'LT_Chitin',
                        'torso', 'Chest'))
    for i, z in enumerate((1.245, 1.195, 1.145)):       # serratus ridges along the ribcage
        body.append(ell(f'LT_Rib{s}{i}', (sx * (0.118 - 0.010 * i), -0.068, z), (0.030, 0.020, 0.014), 'LT_Chitin',
                        'torso', 'Chest', rot=(0, sx * 0.45, 0)))
    body.append(ell(f'LT_Lat{s}', (sx * 0.110, 0.050, 1.280), (0.070, 0.050, 0.110), 'LT_Chitin', 'torso', 'Chest'))
    body.append(ell(f'LT_Trap{s}', (sx * 0.075, 0.020, 1.440), (0.070, 0.050, 0.030), 'LT_Chitin', 'torso', 'Chest',
                    rot=(0, sx * 0.35, 0)))

# ---------- spiked obsidian shoulder ridges on both shoulders ----------
for s, sx in (('L', 1), ('R', -1)):
    ub = f'UpperArm.{s}'
    cone(f'LT_ShoulderSpike{s}0', (sx * (AX + 0.020), 0.000, 1.420), (sx * (AX + 0.075), 0.040, 1.535), 0.024,
         'LT_Horn', 'spike', ub, mid=(sx * (AX + 0.046), 0.012, 1.480))
    cone(f'LT_ShoulderSpike{s}1', (sx * (AX - 0.012), 0.030, 1.430), (sx * (AX + 0.010), 0.085, 1.520), 0.018,
         'LT_Horn', 'spike', ub)
    cone(f'LT_ShoulderSpike{s}2', (sx * (AX + 0.045), 0.010, 1.380), (sx * (AX + 0.105), 0.040, 1.420), 0.016,
         'LT_Horn', 'spike', ub)
    ell(f'LT_ShoulderPlate{s}', (sx * (AX + 0.012), 0.004, 1.405), (0.056, 0.054, 0.038), 'LT_Horn', 'spike', ub,
        rot=(0, sx * -0.35, 0), keep=lambda co: co.z > -0.2)

# ---------- arms: right arm mirrored from the left (the mentor's right is a stump), claws, spurs, fins ----------
for n, b in (('ForearmL', 'Forearm.R'), ('BrachioL', 'Forearm.R'), ('GloveL', 'Hand.R'), ('ThumbL', 'Hand.R'),
             ('FingersL', 'Hand.R')):
    mirror_copy(O['LT_' + n], 'LT_' + n[:-1] + 'R', b)
claws = {'L': [], 'R': []}
for s, sx in (('L', 1), ('R', -1)):
    fa, fb = bbox(O[f'LT_Fingers{s}'])
    xc = (fa.x + fb.x) / 2
    for i, y in enumerate((-0.026, -0.013, 0.000, 0.013)):        # four curved finger claws
        claws[s].append(cone(f'LT_Claw{s}{i}', (xc + sx * 0.004, y, fa.z + 0.010), (xc - sx * 0.004, y - 0.016, fa.z - 0.036),
                             0.0075, 'LT_Claw', 'claw', f'Hand.{s}', mid=(xc + sx * 0.002, y - 0.004, fa.z - 0.014)))
    ta, tb = bbox(O[f'LT_Thumb{s}'])
    claws[s].append(cone(f'LT_ClawThumb{s}', ((ta.x + tb.x) / 2, ta.y + 0.004, ta.z + 0.008),
                         ((ta.x + tb.x) / 2 - sx * 0.010, ta.y - 0.018, ta.z - 0.020), 0.007, 'LT_Claw', 'claw', f'Hand.{s}'))
    # sharp elbow spur
    cone(f'LT_ElbowSpur{s}', (sx * AX, 0.036, 1.112), (sx * (AX + 0.012), 0.118, 1.060), 0.020, 'LT_Horn', 'spike',
         f'Forearm.{s}', mid=(sx * (AX + 0.006), 0.075, 1.094))
# right forearm: two small spikes on the outer edge
for i, (z, h) in enumerate(((1.020, 0.060), (0.955, 0.048))):
    cone(f'LT_ForearmSpikeR{i}', (-(AX + 0.036), 0.018, z), (-(AX + 0.036 + h * 0.6), 0.018 + h * 0.6, z + h * 0.6),
         0.014, 'LT_Horn', 'spike', 'Forearm.R')
# left base forearm: two curved obsidian blade-fins jutting up and back, glowing crimson inner edges
finA = blade('LT_FinA', [(AX + 0.038, 0.012, 0.915), (AX + 0.060, 0.040, 1.010), (AX + 0.070, 0.080, 1.105),
                         (AX + 0.064, 0.122, 1.190)], [0.056, 0.050, 0.034, 0.004], 0.011, 'LT_Horn', 'spike',
             'Forearm.L', (0, 1, -0.4), core=True)
finB = blade('LT_FinB', [(AX + 0.042, -0.012, 0.880), (AX + 0.060, 0.012, 0.950), (AX + 0.066, 0.046, 1.025)],
             [0.040, 0.030, 0.004], 0.010, 'LT_Horn', 'spike', 'Forearm.L', (0, 1, -0.4), core=True)

# ---------- crimson energy vein fissures: throat, sternum, pecs, ribcage, abs, arms ----------
bpy.context.view_layer.update()
bvh_b = world_bvh(body + [O['LT_Neck']])
VEINS = [[(0.0, 1.480), (0.0, 1.420), (0.0, 1.330)], [(0.0, 1.330), (0.0, 1.240), (0.0, 1.040)],
         [(0.0, 1.400), (0.050, 1.365), (0.105, 1.335), (0.150, 1.300)], [(0.010, 1.320), (0.065, 1.280), (0.112, 1.240)],
         [(0.0, 1.240), (0.050, 1.190), (0.088, 1.120), (0.100, 1.050)]]
for i, pts in enumerate(VEINS):
    surf_strap(f'LT_VeinT{i}L', bvh_b, pts, 0.017, 0.004, 'LT_Vein', 'vein', 'Chest', steps=24, solid=0.003)
    if pts[-1][0] != 0.0 or pts[0][0] != 0.0:
        surf_strap(f'LT_VeinT{i}R', bvh_b, [(-x, z) for x, z in pts], 0.017, 0.004, 'LT_Vein', 'vein', 'Chest',
                   steps=24, solid=0.003)
base_left = [O['LT_ForearmL'], O['LT_BrachioL'], O['LT_GloveL'], O['LT_ThumbL'], O['LT_FingersL'], finA, finB,
             O['LT_FinAGlow'], O['LT_FinBGlow']] + claws['L']
for s, sx in (('L', 1), ('R', -1)):
    bvh_u = world_bvh([O[f'LT_{n}{s}'] for n in ('UpperArm', 'Deltoid', 'Bicep')])
    surf_strap(f'LT_VeinU{s}', bvh_u, [(sx * (AX + 0.020), 1.330), (sx * (AX + 0.004), 1.230), (sx * (AX - 0.014), 1.130)],
               0.015, 0.004, 'LT_Vein', 'vein', f'UpperArm.{s}', steps=18, solid=0.003)
    bvh_f = world_bvh([O[f'LT_Forearm{s}'], O[f'LT_Brachio{s}']])
    v = surf_strap(f'LT_VeinF{s}', bvh_f, [(sx * (AX + 0.018), 1.080), (sx * (AX - 0.004), 0.990), (sx * (AX + 0.010), 0.915)],
                   0.014, 0.004, 'LT_Vein', 'vein', f'Forearm.{s}', steps=16, solid=0.003)
    if s == 'L': base_left.append(v)

# ---------- legs: sinewy chitin, diagonal crimson thigh veins, 3-toed clawed bare feet ----------
for s, sx in (('L', 1), ('R', -1)):
    bvh_l = world_bvh([O[f'LT_Thigh{s}']])
    surf_strap(f'LT_VeinThigh{s}', bvh_l, [(sx * 0.140, 0.880), (sx * 0.128, 0.760), (sx * 0.104, 0.620)], 0.017, 0.004,
               'LT_Vein', 'vein', f'Thigh.{s}', steps=18, solid=0.003)
    surf_strap(f'LT_VeinThighB{s}', bvh_l, [(sx * 0.130, 0.800), (sx * 0.100, 0.700)], 0.014, 0.004,
               'LT_Vein', 'vein', f'Thigh.{s}', steps=12, solid=0.003)
    x0 = sx * 0.086; sb = f'Shin.{s}'
    ell(f'LT_FootPad{s}', (x0, -0.028, 0.040), (0.044, 0.066, 0.036), 'LT_ChitinL', 'legs', sb)
    ell(f'LT_Ankle{s}', (x0, 0.000, 0.090), (0.042, 0.044, 0.050), 'LT_ChitinL', 'legs', sb)
    for i, dx in enumerate((-0.030, 0.0, 0.030)):
        tip = Vector((x0 + dx * 1.35, -0.142, 0.016))
        cone(f'LT_Toe{s}{i}', (x0 + dx * 0.8, -0.050, 0.036), tip, 0.017, 'LT_ChitinL', 'legs', sb, r1=0.010,
             mid=(x0 + dx * 1.1, -0.100, 0.034))
        cone(f'LT_ToeClaw{s}{i}', tip + Vector((0, 0.004, 0.002)), tip + Vector((dx * 0.15, -0.036, -0.012)), 0.010,
             'LT_Claw', 'claw', sb, mid=tip + Vector((dx * 0.08, -0.018, 0.002)))
    cone(f'LT_HeelSpur{s}', (x0, 0.030, 0.060), (x0, 0.082, 0.012), 0.014, 'LT_Claw', 'claw', sb)

# ---------- tattered dark-maroon waist wrap: front knot, jagged front loincloth, long ragged side/back tails ----------
bpy.context.view_layer.update()
bvh_w = world_bvh([torso, O['LT_Pelvis']])
wrap_ring('LT_Wrap', bvh_w, 1.010, 0.930, 0.008, 'LT_Sash', 'sash', 'Hips', solid=0.012)
wrap_ring('LT_Wrap2', bvh_w, 0.968, 0.944, 0.020, 'LT_SashIn', 'sashin', 'Hips', solid=0.008)
ell('LT_Knot', (0.0, -0.128, 0.982), (0.042, 0.026, 0.034), 'LT_Sash', 'sash', 'Hips')
ell('LT_KnotFold', (0.018, -0.140, 0.960), (0.024, 0.016, 0.028), 'LT_Sash', 'sash', 'Hips', rot=(0, 0.5, 0))
random.seed(7)

def rag_panel(name, a0, a1, zbot, fx, ff, fb, m, g, weights, jag=0.05, cols=26, rows=16, ztop=0.975):
    hem = [zbot + (random.uniform(-1, 1) * jag) + (jag * 0.8 if i % 2 else -jag * 0.3) for i in range(cols + 1)]
    hem[0] += jag * 0.5; hem[-1] += jag * 0.5
    V, F = [], []
    for r in range(rows + 1):
        for i in range(cols + 1):
            z = ztop + (hem[i] - ztop) * r / rows
            a = math.radians(a0 + (a1 - a0) * i / cols); d = max(0.0, 0.97 - z)
            rx, rf, rb = 0.162 + fx * d, 0.124 + ff * d, 0.122 + fb * d
            s = math.sin(a)
            V.append((rx * math.cos(a), -(rf if s > 0 else rb) * s, z))
    for r in range(rows):
        for i in range(cols):
            F.append((r * (cols + 1) + i, r * (cols + 1) + i + 1, (r + 1) * (cols + 1) + i + 1, (r + 1) * (cols + 1) + i))
    ob = mk(name, V, F, m, g, None, solid=0.006, subsurf=1)
    skin_to(ob, lambda co: weights(co.z))
    return ob

rag_panel('LT_Loincloth', 64, 116, 0.505, 0.03, 0.10, 0.0, 'LT_SashIn', 'sashin',
          chain_wn('Flap', [0.960, 0.735, 0.510]), jag=0.035, cols=14)
rag_panel('LT_TailLeft', -62, 34, 0.280, 0.22, 0.04, 0.12, 'LT_Sash', 'sash',
          chain_wn('TailL', [0.965, 0.740, 0.505, 0.270]), jag=0.060)
rag_panel('LT_TailRight', 146, 242, 0.300, 0.22, 0.04, 0.12, 'LT_Sash', 'sash',
          chain_wn('TailR', [0.965, 0.740, 0.505, 0.270]), jag=0.060)
rag_panel('LT_TailBack', 236, 304, 0.430, 0.0, 0.0, 0.10, 'LT_SashIn', 'sashin',
          chain_wn('TailB', [0.965, 0.700, 0.430]), jag=0.045, cols=16, ztop=0.965)

# ---------- head: smooth armored noseless skull, swept-back horns, cheek fins, crest, three glowing eyes ----------
cr = O['LT_Cranium']; cmn, cmx = bbox(cr)
bvh_h = world_bvh([cr, O['LT_Jaw']])
for s, sx in (('L', 1), ('R', -1)):
    h = slab(f'LT_Horn{s}', [(sx * 0.084, -0.036, 1.742), (sx * 0.110, -0.024, 1.792), (sx * 0.124, 0.002, 1.842),
                             (sx * 0.120, 0.036, 1.888), (sx * 0.102, 0.060, 1.922)],
             [0.052, 0.044, 0.034, 0.022, 0.006], [0.044, 0.038, 0.030, 0.019, 0.006], 'LT_Horn', 'horn', seg=10, per=6)
    attach(h, 'Head')
    blade(f'LT_CheekFin{s}', [(sx * 0.094, -0.010, 1.630), (sx * 0.118, 0.040, 1.652), (sx * 0.132, 0.100, 1.684)],
          [0.040, 0.028, 0.004], 0.010, 'LT_Horn', 'horn', 'Head', (0, 0, 1))
    blade(f'LT_EarFin{s}', [(sx * 0.098, 0.030, 1.700), (sx * 0.114, 0.080, 1.728), (sx * 0.118, 0.128, 1.760)],
          [0.034, 0.024, 0.004], 0.009, 'LT_Horn', 'horn', 'Head', (0, 0, 1))
    hit = bvh_h.ray_cast(Vector((sx * 0.048, -0.4, 1.618)), Vector((0, 1, 0)))
    ell(f'LT_Eye{s}', hit[0] + Vector((0, -0.002, 0)), (0.020, 0.006, 0.0065), 'LT_Vein', 'eye', 'Head',
        rot=(0, sx * -0.28, sx * -0.15))
crest = slab('LT_Crest', [(0, -0.100, 1.728), (0, -0.070, 1.790), (0, -0.010, 1.820), (0, 0.060, 1.808)],
             [0.026, 0.032, 0.030, 0.010], [0.024, 0.030, 0.030, 0.012], 'LT_Horn', 'horn', side=(1, 0, 0))
attach(crest, 'Head')
ell('LT_BrowRidge', (0, -0.104, 1.646), (0.088, 0.020, 0.014), 'LT_Chitin', 'head', 'Head', rot=(0.25, 0, 0))
hit = bvh_h.ray_cast(Vector((0.0, -0.4, 1.690)), Vector((0, 1, 0)))
TE = hit[0] + Vector((0, -0.004, 0))
ell('LT_ThirdEyeGem', TE, (0.009, 0.006, 0.022), 'LT_Core', 'eye', 'Head')
te = bpy.data.objects.new('LT_ThirdEye', None); sc.collection.objects.link(te)
te.parent = rig; te.parent_type = 'BONE'; te.parent_bone = 'Head'; te.matrix_world = Matrix.Translation(TE + Vector((0, -0.006, 0)))
mo = O['LT_LipScar']; mo.name = 'LT_Mouth'
el = O['LT_EyeLoc.L'].matrix_world.translation
mw = mo.matrix_world.copy(); mw.translation = Vector((0.0, el.y + 0.004, el.z - 0.080)); mo.matrix_world = mw
for i, x in enumerate((-0.030, -0.010, 0.010, 0.030)):      # closed jagged fang line across the lower jaw
    cone(f'LT_Fang{i}', (x, el.y + 0.006, el.z - 0.076), (x + 0.002, el.y + 0.002, el.z - 0.090), 0.005, 'LT_Claw',
         'claw', 'Head')

# ---------- morphed combat variant: crimson-core obsidian weapon forearm on bone_l_morph_arm (hidden by default) ----------
MB = 'bone_l_morph_arm'
morph = [loft('LT_MorphElbow', AX, 0, [(1.110, 0.050, 0.050, 0.050), (1.060, 0.060, 0.060, 0.060),
                                       (1.020, 0.052, 0.052, 0.052)], 'LT_Chitin', 'morph', MB, caps=(False, True))]
morph.append(ell('LT_MorphCore', (AX, 0, 0.962), (0.044, 0.044, 0.086), 'LT_Core', 'core', MB))
for i, ph in enumerate((25, 115, 205, 295)):                 # forearm plates parted and unfurled around the core
    c, s_ = math.cos(math.radians(ph)), math.sin(math.radians(ph))
    pts = [(AX + 0.046 * c, 0.046 * s_, 1.085), (AX + 0.084 * c, 0.084 * s_, 0.990), (AX + 0.080 * c, 0.080 * s_, 0.905),
           (AX + 0.052 * c, 0.052 * s_, 0.840)]
    morph.append(blade(f'LT_MorphPlate{i}', pts, [0.060, 0.074, 0.064, 0.036], 0.014, 'LT_Horn', 'morph', MB,
                       (-s_, c, 0)))
for i, ph in enumerate((0, 120, 240)):                       # elongated split blade-prongs / emitter claws
    c, s_ = math.cos(math.radians(ph)), math.sin(math.radians(ph))
    pts = [(AX + 0.030 * c, 0.030 * s_, 0.880), (AX + 0.060 * c, 0.060 * s_, 0.770), (AX + 0.048 * c, 0.048 * s_, 0.660),
           (AX + 0.016 * c, 0.016 * s_, 0.575)]
    morph.append(blade(f'LT_MorphProng{i}', pts, [0.042, 0.038, 0.024, 0.004], 0.014, 'LT_Horn', 'morph', MB,
                       (-s_, c, 0), core=True))
    morph.append(O[f'LT_MorphProng{i}Glow'])
morph.append(ell('LT_MorphCoreTip', (AX, 0, 0.840), (0.020, 0.020, 0.040), 'LT_Core', 'core', MB))
for nm, pts, w in (('A', [(AX + 0.060, 0.020, 0.930), (AX + 0.088, 0.060, 1.030), (AX + 0.092, 0.110, 1.130),
                          (AX + 0.080, 0.150, 1.205)], [0.056, 0.050, 0.032, 0.004]),
                   ('B', [(AX + 0.064, -0.020, 0.900), (AX + 0.088, 0.010, 0.975), (AX + 0.094, 0.050, 1.050)],
                    [0.040, 0.030, 0.004])):
    morph.append(blade(f'LT_MorphFin{nm}', pts, w, 0.011, 'LT_Horn', 'morph', MB, (0, 1, -0.4), core=True))
    morph.append(O[f'LT_MorphFin{nm}Glow'])

def to_coll(objs, name, hidden):
    c = bpy.data.collections.new(name); sc.collection.children.link(c)
    for o in objs:
        for oc in list(o.users_collection): oc.objects.unlink(o)
        c.objects.link(o)
    c.hide_render = hidden; c.hide_viewport = hidden
    return c
to_coll(base_left, 'LT_LeftArm_Base', False)
to_coll(morph, 'LT_LeftArm_Morph', True)

# ---------- sockets (empty): laser, mana weapon, projectile muzzle, forearm wisps ----------
def socket(name, bone, loc):
    e = bpy.data.objects.new(name, None); e.empty_display_type = 'ARROWS'; sc.collection.objects.link(e)
    e.parent = rig; e.parent_type = 'BONE'; e.parent_bone = bone
    e.matrix_world = Matrix.Translation(loc)
    e.hide_render = True; e.empty_display_size = 0.08
    return e
bpy.data.objects.remove(O['LT_Socket_RightHand'], do_unlink=True)
HR = rig.data.bones['Hand.R']
socket('LT_Socket_RightHandManaWeapon', 'Hand.R', rig.matrix_world @ ((HR.head_local + HR.tail_local) / 2))
socket('LT_Socket_ThirdEyeLaser', 'Head', TE + Vector((0, -0.012, 0)))
socket('LT_Socket_LProjectileMuzzle', MB, Vector((AX, 0.0, 0.560)))
socket('LT_Socket_LForearmFX', 'Forearm.L', Vector((AX, 0.0, 0.962)))

# ---------- height: 1.94 m from the claw soles to the top of the skull (horns and crest excluded) ----------
bpy.context.view_layer.update()
SKIP = ('LT_Horn', 'LT_Crest', 'LT_EarFin', 'LT_CheekFin', 'LT_ShoulderSpike')
def height(skull_only=True):
    dg = bpy.context.evaluated_depsgraph_get()
    zs, top = [], []
    for o in sc.objects:
        if o.type != 'MESH' or o.hide_render or 'LT_LeftArm_Morph' in [c.name for c in o.users_collection]: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        z = [(o.matrix_world @ v.co).z for v in me.vertices]; oe.to_mesh_clear()
        zs += z
        if not o.name.startswith(SKIP): top += z
    return min(zs), max(top), max(zs)
lo, hi, hh = height(); H0 = hi - lo
rig.scale = rig.scale * (HEIGHT / H0)
bpy.context.view_layer.update()
lo, hi, hh = height()
print("HEIGHT", round(H0, 4), "->", round(hi - lo, 4), "with horns", round(hh - lo, 4))

rig.data.pose_position = 'POSE'
for t in list(bpy.data.texts): bpy.data.texts.remove(t)
bpy.data.texts.new('lt_pose.py').write(open(POSE_PY, encoding='utf-8').read())
bpy.data.materials['LT_ID'].use_fake_user = True
for c in list(bpy.data.collections):
    if not c.objects and not c.children: bpy.data.collections.remove(c)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, copy=False)
print("BUILT", OUT_BLEND, "objects", len(sc.objects))
