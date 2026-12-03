"""Adult protagonist attacks: sword, bow and magic (lives inside protagonist.blend as mc_attacks.py).

Same 15 attack slots as the teen (sword1-3, bow1-3, wind1-3, fire1-3, ice1-3), re-choreographed for the adult:
wider grounded stances, longer wind-ups and follow-throughs, bigger hits. Base anims stay in mc_pose.py.
Attacks render the whole 256 px cell at 4x (1024 px, ortho 4.4): the adult longsword and lunges reach past the
teen's 192 px body box. Same 58.18 px per metre as the base sheet; the cell centre is the camera centre.
"""
import bpy, math, os, json
from mathutils import Euler, Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
sc = bpy.data.scenes["ProtagonistSprite"]; arm = sc.objects["MC_Rig"]; O = sc.objects
MP = {}; exec(bpy.data.texts["mc_pose.py"].as_string(), MP)          # adult base anims (idle pose to start from)
DIRS = {"N": 180, "NE": 135, "E": 90, "SE": 45, "S": 0, "SW": -45, "W": -90, "NW": -135}
Z3 = (0.0, 0.0, 0.0)

def setrot(b, e):
    pb = arm.pose.bones[b]; R = arm.data.bones[b].matrix_local.to_3x3()
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = (R.inverted() @ Euler(e).to_matrix() @ R).to_quaternion()

def setloc(b, v):
    arm.pose.bones[b].location = arm.data.bones[b].matrix_local.to_3x3().inverted() @ Vector(v)

def base():
    return dict(hloc=(0.0, 0.0), hrot=Z3, chest=Z3, head=Z3, uaL=(0.0, -0.12, 0.0), uaR=(0.0, 0.12, 0.0),
                faL=(-0.15, 0.0, 0.0), faR=(-0.15, 0.0, 0.0), hdL=0.0, hdR=0.0, thL=Z3, thR=Z3, shL=0.04, shR=0.04,
                tlL=0.0, tlR=0.0, flare=0.03, spread=0.0, fwd=0.0, side=0.0, crouch=0.0, air=0.0, breath=0.0, spin=0.0,
                sw=(0.0, -25.0, 0.0),        # sword blade direction in character space: yaw (+ = her left), pitch, edge roll (deg)
                bw=(0.0, -55.0, 0.0),        # bow aim in character space: yaw, pitch, cant (deg)
                draw=0.0, nock=0.0, ik=0.0)  # string pull (1 = at the jaw anchor), arrow on the string (>0.5), string hand IK

def with_(P, **kw):
    Q = dict(P)
    for k, v in kw.items():
        Q[k] = (v, 0.0, 0.0) if k in ("faL", "faR") and not isinstance(v, tuple) else v
    Q["tlL"], Q["tlR"] = Q["thL"][0], Q["thR"][0]
    return Q

def head_lock(P):    # eyes stay on the target while hips and chest wind and unwind
    P["head"] = (-P["chest"][0] * 0.6 + P["head"][0] * 0.3, 0.0, -(P["hrot"][2] + P["chest"][2]) * 0.85)
    return P

def L(P, **kw): return head_lock(with_(P, **kw))

I0 = with_(base(), **{k: v for k, v in MP["idle_params"](0).items() if k in base()})

def ease(t, kind):
    if kind == "in": return t * t
    if kind == "out": return 1 - (1 - t) ** 2
    if kind == "inout": return t * t * (3 - 2 * t)
    return t

def mix(a, b, t):
    if isinstance(a, tuple): return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t

def keyed(K, f):
    for (f0, a, kind), (f1, b, _) in zip(K, K[1:]):
        if f0 <= f < f1:
            t = ease((f - f0) / (f1 - f0), kind)
            return {k: mix(a[k], b[k], t) for k in a}
    return dict(K[-1][1])

# ready poses: arms only, legs stay on the idle frame 0 so switching from idle does not pop
S_R = with_(I0, uaR=(-0.45, 0.16, 0.0), faR=-0.80, sw=(-15.0, -35.0, 0.0), uaL=(-0.32, -0.16, 0.10), faL=-0.80)
B_R = with_(I0, uaL=(-0.42, -0.14, 0.0), faL=-0.45, bw=(0.0, -55.0, 0.0), uaR=(-0.25, 0.16, 0.0), faR=-0.55)
M_R = with_(I0, uaL=(-0.34, -0.12, 0.0), faL=-0.95, uaR=(-0.34, 0.12, 0.0), faR=-0.95)

# ===================== sword (longsword) =====================
# sword1 "Twin Crescent": rising diagonal cut from her low right to high left, the blade turns over, then a driving
# horizontal return cut back to her right on a pivot step. Two cuts in one attack.
K_S1 = [
    (0, S_R, "inout"),
    (3, L(S_R, hrot=(0.0, 0.0, -0.35), chest=(0.18, 0.02, -0.62), uaR=(-0.25, 1.05, 0.0), faR=-0.45, sw=(-140.0, -42.0, 30.0),
          uaL=(-0.95, -0.10, -0.45), faL=-1.20, thL=(-0.30, -0.08, 0.0), shL=0.58, thR=(0.26, 0.08, 0.0), shR=0.46,
          crouch=0.07, fwd=-0.02, flare=0.05), "in"),
    (4, L(S_R, hrot=(0.0, 0.0, -0.05), chest=(0.06, 0.0, -0.10), uaR=(-1.25, 0.65, 0.0), faR=-0.15, sw=(-50.0, -8.0, 30.0),
          uaL=(-0.80, -0.25, -0.30), faL=-1.10, thL=(-0.42, -0.08, 0.0), shL=0.55, thR=(0.34, 0.08, 0.0), shR=0.30,
          crouch=0.07, fwd=0.10, flare=0.15), "linear"),
    (5, L(S_R, hrot=(0.0, 0.0, 0.30), chest=(-0.10, 0.0, 0.55), uaR=(-2.25, -0.25, 0.0), faR=-0.20, sw=(55.0, 42.0, 30.0),
          uaL=(-0.40, -0.60, -0.20), faL=-0.90, thL=(-0.44, -0.08, 0.0), shL=0.52, thR=(0.36, 0.08, 0.0), shR=0.26,
          crouch=0.05, fwd=0.16, flare=0.26, spread=0.05), "out"),
    (6, L(S_R, hrot=(0.0, 0.0, 0.32), chest=(-0.12, 0.0, 0.62), uaR=(-2.45, -0.15, 0.0), faR=-0.70, sw=(95.0, 30.0, 180.0),
          uaL=(-0.40, -0.60, -0.20), faL=-0.90, thL=(-0.44, -0.08, 0.0), shL=0.52, thR=(0.36, 0.08, 0.0), shR=0.26,
          crouch=0.05, fwd=0.17, flare=0.22, spread=0.05), "inout"),
    (7, L(S_R, hrot=(0.0, 0.0, 0.18), chest=(0.06, 0.0, 0.42), uaR=(-1.75, -0.55, 0.0), faR=-0.30, sw=(72.0, 12.0, 180.0),
          uaL=(-0.45, -0.55, -0.20), faL=-0.90, thL=(-0.48, -0.08, 0.0), shL=0.62, thR=(0.42, 0.08, -0.15), shR=0.24,
          crouch=0.08, fwd=0.22, flare=0.25), "linear"),
    (8, L(S_R, hrot=(0.0, 0.0, -0.12), chest=(0.18, 0.0, -0.12), uaR=(-1.45, 0.40, 0.0), faR=-0.05, sw=(-20.0, -6.0, 180.0),
          uaL=(-0.30, -0.75, -0.10), faL=-0.75, thL=(-0.50, -0.08, 0.0), shL=0.64, thR=(0.44, 0.08, -0.20), shR=0.22,
          crouch=0.09, fwd=0.26, flare=0.30, spread=0.06), "linear"),
    (9, L(S_R, hrot=(0.0, 0.0, -0.36), chest=(0.20, 0.0, -0.66), uaR=(-1.20, 1.30, 0.0), faR=-0.08, sw=(-112.0, -10.0, 180.0),
          uaL=(-0.20, -0.90, 0.0), faL=-0.60, thL=(-0.50, -0.08, 0.0), shL=0.66, thR=(0.44, 0.08, -0.22), shR=0.22,
          crouch=0.09, fwd=0.28, flare=0.36, spread=0.07), "out"),
    (10, L(S_R, hrot=(0.0, 0.0, -0.38), chest=(0.17, 0.0, -0.74), uaR=(-1.05, 1.35, 0.15), faR=-0.12, sw=(-128.0, -20.0, 180.0),
           uaL=(-0.20, -0.90, 0.0), faL=-0.60, thL=(-0.48, -0.08, 0.0), shL=0.62, thR=(0.42, 0.08, -0.20), shR=0.22,
           crouch=0.08, fwd=0.28, flare=0.30, spread=0.06), "inout"),
    (14, S_R, None),
]

# sword2 "Earthsplitter": gather low, leap with the blade raised two-handed over her head, arch at the top, and
# drive the blade into the ground on landing; a fissure of light runs forward from the point.
K_S2 = [
    (0, S_R, "inout"),
    (2, L(S_R, chest=(0.32, 0.0, -0.30), hrot=(0.0, 0.0, -0.15), uaR=(0.25, 0.55, 0.0), faR=-0.60, sw=(-165.0, -30.0, 90.0),
          uaL=(0.10, -0.45, 0.25), faL=-0.70, thL=(-0.58, -0.06, 0.0), shL=1.00, thR=(0.12, 0.06, 0.0), shR=0.95,
          crouch=0.04, flare=0.10), "in"),
    (4, L(S_R, chest=(-0.20, 0.0, 0.0), uaR=(-2.70, 0.10, 0.0), faR=-1.00, uaL=(-2.62, -0.28, 0.0), faL=-1.10, sw=(0.0, 128.0, 90.0),
          thL=(-0.75, -0.05, 0.0), shL=1.15, thR=(-0.15, 0.05, 0.0), shR=1.25, air=0.10, fwd=0.12, flare=0.42, spread=0.06), "out"),
    (6, L(S_R, chest=(-0.30, 0.0, 0.0), head=(0.12, 0.0, 0.0), uaR=(-2.85, 0.10, 0.0), faR=-0.95, uaL=(-2.80, -0.25, 0.0), faL=-1.05,
          sw=(0.0, 150.0, 90.0), thL=(-0.70, -0.05, 0.0), shL=1.10, thR=(-0.05, 0.05, 0.0), shR=1.20, air=0.13, fwd=0.20,
          flare=0.45, spread=0.06), "in"),
    (7, L(S_R, chest=(0.30, 0.0, 0.0), uaR=(-1.45, 0.0, 0.30), faR=-0.15, uaL=(-1.47, 0.0, -0.30), faL=-0.20, sw=(0.0, 5.0, 90.0),
          thL=(-0.62, -0.05, 0.0), shL=0.85, thR=(0.30, 0.05, 0.0), shR=0.65, air=0.05, fwd=0.26, flare=0.40), "linear"),
    (8, L(S_R, chest=(0.62, 0.0, 0.05), uaR=(-0.85, 0.0, 0.34), faR=-0.10, uaL=(-0.90, 0.0, -0.34), faL=-0.14, sw=(0.0, -58.0, 90.0),
          thL=(-0.75, -0.05, 0.0), shL=1.05, thR=(0.55, 0.05, 0.0), shR=0.90, crouch=0.05, fwd=0.30, flare=0.50, spread=0.10), "out"),
    (9, L(S_R, chest=(0.66, 0.0, 0.05), uaR=(-0.82, 0.0, 0.34), faR=-0.12, uaL=(-0.88, 0.0, -0.34), faL=-0.16, sw=(0.0, -60.0, 90.0),
          thL=(-0.76, -0.05, 0.0), shL=1.08, thR=(0.56, 0.05, 0.0), shR=0.92, crouch=0.06, fwd=0.30, flare=0.42, spread=0.09), "inout"),
    (11, L(S_R, chest=(0.48, 0.0, 0.04), uaR=(-0.80, 0.0, 0.32), faR=-0.20, uaL=(-0.82, 0.0, -0.30), faL=-0.25, sw=(0.0, -55.0, 90.0),
           thL=(-0.65, -0.05, 0.0), shL=0.90, thR=(0.48, 0.05, 0.0), shR=0.80, crouch=0.05, fwd=0.29, flare=0.22, spread=0.05), "inout"),
    (13, L(S_R, chest=(0.20, 0.0, 0.10), uaR=(-1.00, 0.30, 0.20), faR=-0.60, uaL=(-0.50, -0.30, 0.0), faL=-0.80, sw=(-10.0, -20.0, 40.0),
           thL=(-0.40, -0.05, 0.0), shL=0.55, thR=(0.30, 0.05, 0.0), shR=0.35, crouch=0.03, fwd=0.20, flare=0.12), "inout"),
    (16, S_R, None),
]

# sword3 "Piercing Tempest" (finisher): coiled back stance, explosive lunge thrust, then a full turn with a hop that
# ends in a wide horizontal cut; the cut sends a crescent wave forward.
SPIN_ARM = dict(uaR=(-0.12, 1.45, 0.0), faR=-0.06, sw=(-90.0, 0.0, 0.0), uaL=(-0.35, -0.95, 0.0), faL=-0.55)
def _spin(deg, air, thl, shl, thr, shr, fl, **kw):
    return with_(S_R, chest=(0.10, 0.0, 0.0), spin=deg, air=air, fwd=0.37, thL=(thl, -0.08, 0.0), shL=shl, thR=(thr, 0.08, 0.0), shR=shr,
                 flare=fl, spread=0.07, **dict(SPIN_ARM, **kw))
K_S3 = [
    (0, S_R, "inout"),
    (3, L(S_R, hrot=(0.0, 0.0, -0.30), chest=(0.10, 0.0, -0.55), uaR=(0.30, 0.30, 0.0), faR=-1.55, sw=(0.0, -4.0, 90.0),
          uaL=(-1.30, -0.10, 0.30), faL=-0.20, thL=(-0.35, -0.08, 0.0), shL=0.62, thR=(0.36, 0.08, 0.0), shR=0.72,
          crouch=0.08, fwd=-0.05, flare=0.06), "in"),
    (4, L(S_R, hrot=(0.0, 0.0, 0.22), chest=(0.26, 0.0, 0.32), uaR=(-1.55, 0.05, 0.10), faR=-0.03, sw=(0.0, -3.0, 90.0),
          uaL=(0.10, -0.60, 0.0), faL=-0.50, thL=(-0.70, -0.08, 0.0), shL=0.78, thR=(0.70, 0.08, 0.0), shR=0.12,
          crouch=0.10, fwd=0.36, flare=0.42, spread=0.07), "out"),
    (6, L(S_R, hrot=(0.0, 0.0, 0.24), chest=(0.28, 0.0, 0.34), uaR=(-1.55, 0.05, 0.10), faR=-0.05, sw=(0.0, -4.0, 90.0),
          uaL=(0.10, -0.60, 0.0), faL=-0.50, thL=(-0.70, -0.08, 0.0), shL=0.78, thR=(0.70, 0.08, 0.0), shR=0.12,
          crouch=0.10, fwd=0.38, flare=0.36, spread=0.06), "inout"),
    (7, _spin(20.0, 0.0, -0.30, 0.50, 0.20, 0.40, 0.25), "linear"),
    (8, _spin(105.0, 0.05, -0.35, 0.65, 0.0, 0.75, 0.40), "linear"),
    (9, _spin(195.0, 0.08, -0.40, 0.80, -0.05, 0.85, 0.48), "linear"),
    (10, _spin(280.0, 0.07, -0.38, 0.78, 0.0, 0.80, 0.48), "linear"),
    (11, _spin(335.0, 0.03, -0.32, 0.60, 0.14, 0.50, 0.42, uaR=(-0.70, 1.05, 0.0), faR=-0.10, sw=(-75.0, -10.0, 0.0)), "linear"),
    (12, L(S_R, spin=360.0, hrot=(0.0, 0.0, 0.40), chest=(0.20, 0.0, 0.75), uaR=(-1.35, -0.50, 0.0), faR=-0.08, sw=(72.0, -8.0, 0.0),
           uaL=(-0.20, -0.68, -0.30), faL=-0.90, thL=(-0.55, -0.08, 0.0), shL=0.80, thR=(0.50, 0.08, 0.0), shR=0.45,
           crouch=0.10, fwd=0.40, flare=0.50, spread=0.08), "out"),
    (14, L(S_R, spin=360.0, hrot=(0.0, 0.0, 0.42), chest=(0.18, 0.0, 0.82), uaR=(-1.25, -0.62, 0.0), faR=-0.10, sw=(85.0, -12.0, 0.0),
           uaL=(-0.20, -0.68, -0.30), faL=-0.90, thL=(-0.55, -0.08, 0.0), shL=0.80, thR=(0.50, 0.08, 0.0), shR=0.45,
           crouch=0.10, fwd=0.40, flare=0.40, spread=0.07), "inout"),
    (16, L(S_R, spin=360.0, hrot=(0.0, 0.0, 0.25), chest=(0.10, 0.0, 0.45), uaR=(-0.95, -0.30, 0.10), faR=-0.60, sw=(30.0, -30.0, 0.0),
           uaL=(-0.30, -0.50, 0.0), faL=-0.80, thL=(-0.40, -0.08, 0.0), shL=0.55, thR=(0.32, 0.08, 0.0), shR=0.32,
           crouch=0.06, fwd=0.30, flare=0.20), "inout"),
    (20, with_(S_R, spin=360.0), None),
]

# ===================== bow (longbow) =====================
def aim(P, draw=1.0, twist=1.25, **kw):
    q = with_(P, hrot=(0.0, 0.0, -twist * 0.42), chest=(0.02, 0.0, -twist * 0.58), uaL=(-1.50, 0.0, twist - 0.05), faL=-0.04,
              uaR=(-1.50, -1.50, -1.90 + 0.35 * (1 - draw)), faR=-2.30 + 0.9 * (1 - draw), bw=(0.0, 0.0, 0.0), draw=draw, nock=1.0, ik=1.0)
    return head_lock(with_(q, **kw))

def released(P, **kw):        # string hand flies back past the jaw after the shot
    return dict(uaR=(-1.45, -1.50, -2.30), faR=-1.20, nock=0.0, ik=0.0, **kw)

BOW_STANCE = dict(thL=(-0.18, -0.12, 0.0), shL=0.26, thR=(0.16, 0.12, 0.0), shR=0.24, crouch=0.035)
NOCK = dict(hrot=(0.0, 0.0, -0.30), chest=(0.02, 0.0, -0.40), uaL=(-1.10, 0.0, 0.55), faL=-0.30, bw=(0.0, -18.0, 0.0),
            uaR=(-1.20, 0.0, 0.30), faR=-0.80, nock=1.0, draw=0.05)
# bow1 "normal shot": the adult draws in one smooth pull (full draw a frame earlier than the teen), holds steady,
# and the release kicks her back half a step.
K_B1 = [
    (0, B_R, "inout"),
    (2, L(B_R, **NOCK, **BOW_STANCE), "inout"),
    (4, aim(with_(B_R, **BOW_STANCE), 1.0), "linear"),
    (7, aim(with_(B_R, **BOW_STANCE), 1.04), "linear"),
    (8, aim(with_(B_R, **BOW_STANCE), 0.0, fwd=-0.04, flare=0.20, **released(None, bw=(0.0, 5.0, 0.0))), "out"),
    (9, aim(with_(B_R, **BOW_STANCE), 0.0, fwd=-0.05, flare=0.14, uaR=(-1.40, -1.50, -2.35), faR=-1.05, nock=0.0, ik=0.0, bw=(0.0, 3.0, 0.0)), "inout"),
    (12, B_R, None),
]

# bow2 "spin-slide volley": full turn with a hop, lands sliding backward into a kneel, three-arrow fan.
KNEEL = dict(thL=(-1.25, -0.08, 0.0), shL=1.30, thR=(0.12, 0.10, 0.0), shR=1.55, crouch=0.0)
TURN = dict(uaL=(-0.90, -0.30, 0.20), faL=-0.40, bw=(0.0, -30.0, 0.0), uaR=(-0.80, 0.30, 0.0), faR=-0.90, nock=1.0, draw=0.05)
K_B2 = [
    (0, B_R, "inout"),
    (1, with_(B_R, spin=25.0, crouch=0.05, thL=(-0.20, -0.06, 0.0), shL=0.40, thR=(0.10, 0.06, 0.0), shR=0.40, **TURN), "linear"),
    (2, with_(B_R, spin=110.0, air=0.06, thL=(-0.35, -0.06, 0.0), shL=0.70, thR=(-0.05, 0.06, 0.0), shR=0.80, flare=0.30, **TURN), "linear"),
    (3, with_(B_R, spin=200.0, air=0.08, thL=(-0.35, -0.06, 0.0), shL=0.75, thR=(-0.05, 0.06, 0.0), shR=0.85, flare=0.40, **TURN), "linear"),
    (4, with_(B_R, spin=290.0, air=0.04, fwd=-0.05, thL=(-0.30, -0.06, 0.0), shL=0.60, thR=(0.05, 0.06, 0.0), shR=0.60, flare=0.35, **TURN), "linear"),
    (5, with_(B_R, spin=345.0, crouch=0.10, fwd=-0.15, thL=(-0.60, -0.06, 0.0), shL=0.90, thR=(0.10, 0.08, 0.0), shR=0.90, flare=0.45, spread=0.06, **TURN), "out"),
    (7, aim(with_(B_R, spin=360.0, fwd=-0.26, **KNEEL), 0.10, flare=0.30), "inout"),
    (10, aim(with_(B_R, spin=360.0, fwd=-0.27, **KNEEL), 1.0), "linear"),
    (11, aim(with_(B_R, spin=360.0, fwd=-0.27, **KNEEL), 1.03), "linear"),
    (12, aim(with_(B_R, spin=360.0, fwd=-0.29, **KNEEL), 0.0, flare=0.25, **released(None, bw=(0.0, 5.0, 0.0))), "out"),
    (13, aim(with_(B_R, spin=360.0, fwd=-0.29, **KNEEL), 0.0, uaR=(-1.40, -1.50, -2.35), faR=-1.05, nock=0.0, ik=0.0, bw=(0.0, 3.0, 0.0)), "inout"),
    (16, with_(B_R, spin=360.0), None),
]

# bow3 "heavy shot": same frame count and timing as the teen's, but the weight comes from building momentum:
# she raises the bow high, brings it down into the draw while her torso winds back, rocks onto her rear leg as the
# over-draw charges, then drives her weight forward through the release (a step in, not a slide back).
HEAVY = dict(thL=(-0.34, -0.18, 0.0), shL=0.50, thR=(0.32, 0.18, 0.0), shR=0.44, crouch=0.07)
K_B3 = [
    (0, B_R, "inout"),
    (2, L(B_R, hrot=(0.0, 0.0, -0.30), chest=(-0.12, 0.0, -0.45), uaL=(-2.35, 0.0, 0.55), faL=-0.15, bw=(0.0, 38.0, 0.0),
          uaR=(-2.25, 0.0, 0.35), faR=-0.95, nock=1.0, draw=0.05, **HEAVY), "inout"),
    (4, aim(with_(B_R, **HEAVY), 0.50, twist=1.32, bw=(0.0, 16.0, 0.0), chest=(-0.08, 0.0, -1.32 * 0.58)), "linear"),
    (6, aim(with_(B_R, **HEAVY), 1.05, twist=1.45, chest=(-0.12, 0.0, -1.45 * 0.58), fwd=-0.05, shR=0.58, shL=0.36), "linear"),
    (8, aim(with_(B_R, **HEAVY), 1.25, twist=1.56, chest=(-0.20, 0.0, -1.56 * 0.58), fwd=-0.10, shR=0.66, shL=0.30, crouch=0.09, flare=0.02), "linear"),
    (9, aim(with_(B_R, **HEAVY), 1.25, twist=1.44, chest=(0.02, 0.0, -1.44 * 0.58), fwd=-0.03, shR=0.50, shL=0.45), "linear"),
    (10, aim(with_(B_R, **HEAVY), 0.0, twist=1.25, chest=(0.22, 0.0, -1.25 * 0.58), uaR=(-1.40, -1.50, -2.45), faR=-0.90, nock=0.0, ik=0.0,
             bw=(0.0, 10.0, 0.0), fwd=0.10, thL=(-0.56, -0.18, 0.0), shL=0.72, thR=(0.52, 0.18, 0.0), shR=0.22, flare=0.50, spread=0.08), "out"),
    (11, aim(with_(B_R, **HEAVY), 0.0, twist=1.25, chest=(0.08, 0.0, -1.25 * 0.58), uaR=(-1.35, -1.50, -2.45), faR=-0.95, nock=0.0, ik=0.0,
             bw=(0.0, 24.0, 0.0), fwd=0.04, thL=(-0.50, -0.18, 0.0), shL=0.64, thR=(0.46, 0.18, 0.0), shR=0.26, flare=0.38, spread=0.06), "inout"),
    (13, L(B_R, hrot=(0.0, 0.0, -0.25), chest=(0.06, 0.0, -0.30), uaL=(-0.80, -0.10, 0.35), faL=-0.35, bw=(0.0, -30.0, 0.0), fwd=0.02, **HEAVY), "inout"),
    (16, B_R, None),
]

# ===================== magic =====================
GATHER = dict(uaL=(-0.42, 0.0, -0.42), faL=-1.55, uaR=(-0.42, 0.0, 0.42), faR=-1.55)
PUSH = dict(uaL=(-1.42, 0.0, -0.16), faL=-0.10, uaR=(-1.42, 0.0, 0.16), faR=-0.10)
LOWPUSH = dict(uaL=(-0.95, 0.0, -0.20), faL=-0.15, uaR=(-0.95, 0.0, 0.20), faR=-0.15)
UP = dict(uaL=(-2.85, -0.25, 0.0), faL=-0.35, uaR=(-2.85, 0.25, 0.0), faR=-0.35)
OPEN = dict(uaL=(-0.35, -0.95, 0.0), faL=-0.30, uaR=(-0.35, 0.95, 0.0), faR=-0.30)
T_ARMS = dict(uaL=(-0.10, -1.45, 0.0), faL=-0.08, uaR=(-0.10, 1.45, 0.0), faR=-0.08)
CAST = dict(thL=(-0.26, -0.11, 0.0), shL=0.40, thR=(0.22, 0.11, 0.0), shR=0.34, crouch=0.05)
LUNGE = dict(thL=(-0.48, -0.11, 0.0), shL=0.58, thR=(0.44, 0.11, 0.0), shR=0.18, crouch=0.07)

# wind1 "Tempest Burst": arms sweep open, wind spirals up around her and lifts her off her heels, she pulls it in to
# her chest and blasts it out in a wide cone.
K_W1 = [
    (0, M_R, "inout"),
    (2, L(M_R, chest=(0.12, 0.0, 0.0), **OPEN, **CAST), "inout"),
    (5, L(M_R, chest=(-0.16, 0.0, 0.0), head=(0.15, 0.0, 0.0), uaL=(-2.60, -0.55, 0.0), faL=-0.40, uaR=(-2.60, 0.55, 0.0), faR=-0.40,
          thL=(-0.10, -0.08, 0.0), shL=0.12, thR=(0.08, 0.08, 0.0), shR=0.10, air=0.05, flare=0.40, spread=0.08), "inout"),
    (8, L(M_R, chest=(0.22, 0.0, 0.0), **GATHER, thL=(-0.30, -0.11, 0.0), shL=0.60, thR=(0.26, 0.11, 0.0), shR=0.54, crouch=0.09, flare=0.30), "in"),
    (9, L(M_R, chest=(0.05, 0.0, 0.0), **PUSH, **dict(LUNGE, crouch=0.06), fwd=0.14, flare=0.45, spread=0.08), "out"),
    (11, L(M_R, chest=(0.02, 0.0, 0.0), uaL=(-1.55, -0.30, -0.10), faL=-0.10, uaR=(-1.55, 0.30, 0.10), faR=-0.10,
           **dict(LUNGE, crouch=0.06), fwd=0.14, flare=0.32), "inout"),
    (14, M_R, None),
]
# wind2 "Twin Cyclone": both hands wind opposite circles overhead, then both arms throw down-forward; two tornadoes
# braid around each other as they travel.
K_W2 = [
    (0, M_R, "inout"),
    (2, L(M_R, uaR=(-2.75, 0.40, 0.0), faR=-0.45, uaL=(-2.75, -0.40, 0.0), faL=-0.45, chest=(-0.08, 0.0, 0.0), **CAST), "inout"),
    (3, L(M_R, uaR=(-2.85, 0.15, 0.6), faR=-0.55, uaL=(-2.85, -0.15, -0.6), faL=-0.55, chest=(-0.08, 0.0, 0.10), **CAST), "linear"),
    (4, L(M_R, uaR=(-2.75, 0.45, -0.6), faR=-0.45, uaL=(-2.75, -0.45, 0.6), faL=-0.45, chest=(-0.08, 0.0, -0.10), **CAST), "in"),
    (5, L(M_R, chest=(0.25, 0.0, 0.0), uaR=(-1.40, 0.30, 0.05), faR=-0.05, uaL=(-1.40, -0.30, -0.05), faL=-0.05, **LUNGE, fwd=0.10, flare=0.30), "out"),
    (8, L(M_R, chest=(0.22, 0.0, 0.0), uaR=(-1.35, 0.30, 0.05), faR=-0.10, uaL=(-1.35, -0.30, -0.05), faL=-0.10, **LUNGE, fwd=0.10, flare=0.20), "inout"),
    (14, M_R, None),
]
# wind3 "Gale Waltz": a full spinning turn with arms flung wide throws wind blades out all around her, then she
# crosses her arms and flings a giant crossed pair forward.
SWEEP_R0 = dict(hrot=(0.0, 0.0, 0.30), chest=(0.10, 0.0, 0.50), uaR=(-1.10, -0.40, 0.0), faR=-1.40)
def _waltz(deg, air):
    return with_(M_R, spin=deg, air=air, chest=(0.10, 0.0, 0.0), thL=(-0.30, -0.08, 0.0), shL=0.45, thR=(0.10, 0.08, 0.0), shR=0.50,
                 crouch=0.03, flare=0.35, spread=0.07, **T_ARMS)
K_W3 = [
    (0, M_R, "inout"),
    (2, L(M_R, **SWEEP_R0, **CAST), "in"),
    (3, _waltz(60.0, 0.02), "linear"),
    (4, _waltz(160.0, 0.05), "linear"),
    (5, _waltz(260.0, 0.05), "linear"),
    (6, _waltz(340.0, 0.02), "out"),
    (8, L(M_R, spin=360.0, chest=(0.16, 0.0, 0.0), uaL=(-1.15, 0.45, 0.0), faL=-1.35, uaR=(-1.15, -0.45, 0.0), faR=-1.35,
          thL=(-0.30, -0.11, 0.0), shL=0.55, thR=(0.26, 0.11, 0.0), shR=0.48, crouch=0.09, fwd=0.08), "in"),
    (9, L(M_R, spin=360.0, chest=(0.05, 0.0, 0.0), uaL=(-1.35, -0.95, 0.0), faL=-0.08, uaR=(-1.35, 0.95, 0.0), faR=-0.08,
          **LUNGE, fwd=0.16, flare=0.40, spread=0.08), "out"),
    (11, L(M_R, spin=360.0, chest=(0.03, 0.0, 0.0), uaL=(-1.25, -1.00, 0.0), faL=-0.15, uaR=(-1.25, 1.00, 0.0), faR=-0.15,
           **LUNGE, fwd=0.16, flare=0.28), "inout"),
    (14, with_(M_R, spin=360.0), None),
]
# fire1 "Blazing Comet": fire gathered between the hands is wound back to her right hip and compressed white-hot, then
# both palms drive it out as a comet that detonates down range.
HIP = dict(uaL=(-0.55, 0.20, 0.70), faL=-1.50, uaR=(0.10, 0.30, 0.30), faR=-1.55)
K_F1 = [
    (0, M_R, "inout"),
    (2, L(M_R, **GATHER, chest=(0.06, 0.0, -0.10), **CAST), "inout"),
    (6, L(M_R, **HIP, chest=(0.12, 0.0, -0.70), hrot=(0.0, 0.0, -0.30), thL=(-0.26, -0.11, 0.0), shL=0.52, thR=(0.30, 0.11, 0.0), shR=0.55,
          crouch=0.09, fwd=-0.03), "in"),
    (7, L(M_R, **PUSH, chest=(0.22, 0.0, 0.10), hrot=(0.0, 0.0, 0.08), thL=(-0.50, -0.11, 0.0), shL=0.62, thR=(0.46, 0.11, 0.0), shR=0.18,
          crouch=0.08, fwd=0.16, flare=0.42, spread=0.07), "out"),
    (9, L(M_R, **PUSH, chest=(0.20, 0.0, 0.08), thL=(-0.50, -0.11, 0.0), shL=0.62, thR=(0.46, 0.11, 0.0), shR=0.18,
          crouch=0.08, fwd=0.16, flare=0.30), "inout"),
    (14, M_R, None),
]
# fire2 "Inferno Crescent": low twist back with fire in the right palm, a sweeping arm drags a crescent wall of flame
# across her front, and the wall rolls outward.
K_F2 = [
    (0, M_R, "inout"),
    (2, L(M_R, hrot=(0.0, 0.0, -0.35), chest=(0.20, 0.0, -0.70), uaR=(-0.55, 0.95, 0.0), faR=-1.10, uaL=(-0.85, -0.20, -0.45), faL=-1.10,
          thL=(-0.34, -0.11, 0.0), shL=0.62, thR=(0.30, 0.11, 0.0), shR=0.58, crouch=0.09), "in"),
    (4, L(M_R, hrot=(0.0, 0.0, -0.20), chest=(0.24, 0.0, -0.30), uaR=(-1.10, 0.85, 0.0), faR=-0.10, uaL=(-0.60, -0.40, -0.20), faL=-1.00,
          thL=(-0.40, -0.11, 0.0), shL=0.62, thR=(0.36, 0.11, 0.0), shR=0.40, crouch=0.09, fwd=0.06, flare=0.20), "linear"),
    (8, L(M_R, hrot=(0.0, 0.0, 0.35), chest=(0.18, 0.0, 0.70), uaR=(-1.45, -0.60, 0.0), faR=-0.10, uaL=(-0.30, -0.75, -0.20), faL=-0.90,
          **LUNGE, fwd=0.12, flare=0.40, spread=0.07), "out"),
    (10, L(M_R, hrot=(0.0, 0.0, 0.37), chest=(0.15, 0.0, 0.75), uaR=(-1.35, -0.70, 0.0), faR=-0.20, uaL=(-0.30, -0.75, -0.20), faL=-0.90,
           **LUNGE, fwd=0.12, flare=0.26), "inout"),
    (14, M_R, None),
]
# fire3 "Sunfall": both hands raise a growing sun overhead, a small hop, and she slams it down; three pillars of fire
# erupt one after another marching away from her.
K_F3 = [
    (0, M_R, "inout"),
    (3, L(M_R, **UP, chest=(-0.14, 0.0, 0.0), head=(0.25, 0.0, 0.0), thL=(-0.10, -0.09, 0.0), shL=0.12, thR=(0.08, 0.09, 0.0), shR=0.10), "inout"),
    (6, L(M_R, uaL=(-2.95, -0.18, 0.0), faL=-0.25, uaR=(-2.95, 0.18, 0.0), faR=-0.25, chest=(-0.22, 0.0, 0.0), head=(0.30, 0.0, 0.0),
          thL=(-0.30, -0.09, 0.0), shL=0.55, thR=(0.0, 0.09, 0.0), shR=0.60, air=0.07, flare=0.35), "in"),
    (8, L(M_R, **LOWPUSH, chest=(0.62, 0.0, 0.0), thL=(-0.58, -0.10, 0.0), shL=0.95, thR=(0.36, 0.10, 0.0), shR=0.90, crouch=0.10,
          fwd=0.12, flare=0.45, spread=0.08), "out"),
    (10, L(M_R, uaL=(-1.00, -0.10, -0.20), faL=-0.20, uaR=(-1.00, 0.10, 0.20), faR=-0.20, chest=(0.55, 0.0, 0.0), thL=(-0.58, -0.10, 0.0),
           shL=0.95, thR=(0.36, 0.10, 0.0), shR=0.90, crouch=0.10, fwd=0.12, flare=0.30), "inout"),
    (16, M_R, None),
]
# ice1 "Glacial Domain": both hands up, then she drops to a knee and slams both palms to the ground; frost spreads in a
# full circle around her, crystals rise along the rim and everything shatters outward.
PALMS = dict(chest=(0.62, 0.0, 0.0), uaR=(-0.75, 0.15, 0.20), faR=-0.10, uaL=(-0.75, -0.15, -0.20), faL=-0.10,
             thL=(-0.75, -0.10, 0.0), shL=1.20, thR=(0.10, 0.12, 0.0), shR=1.25, crouch=0.0)
K_I1 = [
    (0, M_R, "inout"),
    (3, L(M_R, **UP, chest=(-0.14, 0.0, 0.0), **CAST), "in"),
    (5, L(M_R, **PALMS), "out"),
    (11, L(M_R, **dict(PALMS, chest=(0.58, 0.0, 0.0))), "in"),
    (12, L(M_R, chest=(0.15, 0.0, 0.0), uaR=(-0.90, 0.90, 0.0), faR=-0.30, uaL=(-0.90, -0.90, 0.0), faL=-0.30,
           thL=(-0.40, -0.10, 0.0), shL=0.60, thR=(0.20, 0.12, 0.0), shR=0.55, crouch=0.06, flare=0.30, spread=0.07), "out"),
    (16, M_R, None),
]
# ice2 "Glacier Rampart": both arms rise, then drive down-forward; two lines of spikes erupt and converge in a V, and a
# giant spike bursts up where they meet the target.
K_I2 = [
    (0, M_R, "inout"),
    (2, L(M_R, **UP, chest=(-0.10, 0.0, 0.0), **CAST), "in"),
    (4, L(M_R, chest=(0.45, 0.0, 0.0), uaR=(-0.95, 0.10, 0.15), faR=-0.05, uaL=(-0.95, -0.10, -0.15), faL=-0.05, **LUNGE,
          fwd=0.10, flare=0.32, spread=0.06), "out"),
    (10, L(M_R, chest=(0.40, 0.0, 0.0), uaR=(-0.95, 0.10, 0.15), faR=-0.10, uaL=(-0.95, -0.10, -0.15), faL=-0.10, **LUNGE,
           fwd=0.10, flare=0.18), "inout"),
    (11, L(M_R, chest=(0.15, 0.0, 0.0), uaR=(-1.60, 0.30, 0.10), faR=-0.30, uaL=(-1.60, -0.30, -0.10), faL=-0.30, **CAST, fwd=0.08), "out"),
    (12, L(M_R, chest=(0.35, 0.0, 0.0), uaR=(-1.05, 0.20, 0.15), faR=-0.10, uaL=(-1.05, -0.20, -0.15), faL=-0.10, **LUNGE,
           fwd=0.10, flare=0.28), "inout"),
    (16, M_R, None),
]
# ice3 "Frost Javelins": the right hand rises while three lances form in a fan above her, the left hand aims, and she
# hurls them one after another.
K_I3 = [
    (0, M_R, "inout"),
    (2, L(M_R, uaR=(-2.60, 0.40, 0.0), faR=-0.30, uaL=(-1.20, -0.10, -0.20), faL=-0.30, chest=(-0.05, 0.0, -0.25), hrot=(0.0, 0.0, -0.15),
          **CAST), "inout"),
    (6, L(M_R, uaR=(-2.55, 0.60, 0.0), faR=-0.55, uaL=(-1.45, 0.0, -0.10), faL=-0.05, chest=(-0.12, 0.0, -0.50), hrot=(0.0, 0.0, -0.28),
          thL=(-0.22, -0.11, 0.0), shL=0.32, thR=(0.26, 0.11, 0.0), shR=0.48, crouch=0.06), "in"),
    (7, L(M_R, uaR=(-1.55, 0.05, 0.0), faR=-0.05, uaL=(-0.30, -0.70, -0.20), faL=-0.80, chest=(0.28, 0.0, 0.45), hrot=(0.0, 0.0, 0.28),
          **LUNGE, fwd=0.14, flare=0.36, spread=0.06), "out"),
    (10, L(M_R, uaR=(-1.25, -0.30, 0.0), faR=-0.20, uaL=(-0.30, -0.70, -0.20), faL=-0.80, chest=(0.30, 0.0, 0.60), hrot=(0.0, 0.0, 0.32),
           **LUNGE, fwd=0.14, flare=0.24), "inout"),
    (16, M_R, None),
]

# name: (kind, keys, per-frame ms); frame count = last key frame
ATTACKS = {
    "sword1": ("sword", K_S1, [70, 70, 80, 90, 40, 40, 60, 40, 40, 130, 70, 80, 90, 100]),
    "sword2": ("sword", K_S2, [70, 70, 80, 90, 70, 70, 80, 40, 40, 170, 80, 80, 90, 90, 100, 100]),
    "sword3": ("sword", K_S3, [70, 70, 80, 90, 40, 40, 120, 60, 50, 40, 40, 40, 40, 50, 170, 80, 80, 90, 100, 100]),
    "bow1": ("bow", K_B1, [70, 70, 80, 80, 90, 100, 110, 40, 90, 80, 90, 100]),
    "bow2": ("bow", K_B2, [60, 60, 60, 60, 60, 70, 80, 80, 90, 90, 100, 40, 100, 80, 90, 100]),
    "bow3": ("bow", K_B3, [70, 70, 80, 80, 90, 90, 100, 110, 110, 40, 150, 90, 90, 90, 100, 100]),     # = teen bow3 timing
    "wind1": ("magic", K_W1, [80, 70, 70, 70, 70, 70, 70, 80, 90, 40, 90, 80, 80, 90]),
    "wind2": ("magic", K_W2, [70, 70, 70, 70, 60, 70, 70, 70, 70, 70, 80, 80, 90, 100]),
    "wind3": ("magic", K_W3, [70, 70, 50, 50, 50, 50, 80, 80, 40, 120, 80, 80, 90, 100]),
    "fire1": ("magic", K_F1, [70, 70, 80, 80, 80, 90, 100, 40, 60, 60, 80, 90, 90, 100]),
    "fire2": ("magic", K_F2, [70, 70, 80, 60, 60, 60, 60, 70, 90, 90, 90, 90, 100, 100]),
    "fire3": ("magic", K_F3, [70, 70, 80, 90, 90, 100, 110, 40, 60, 120, 90, 90, 90, 100, 100, 100]),
    "ice1": ("magic", K_I1, [70, 70, 80, 60, 70, 80, 80, 80, 80, 90, 120, 130, 40, 90, 100, 100]),
    "ice2": ("magic", K_I2, [70, 70, 80, 40, 60, 60, 60, 70, 90, 100, 120, 40, 90, 90, 100, 100]),
    "ice3": ("magic", K_I3, [70, 70, 80, 90, 100, 100, 110, 40, 50, 50, 140, 90, 90, 90, 100, 100]),
}
ANIMS = {k: v[1][-1][0] for k, v in ATTACKS.items()}
DUR = {k: [m / 1000 for m in v[2]] for k, v in ATTACKS.items()}
for k in ATTACKS: assert len(DUR[k]) == ANIMS[k], k
# sword trails, one or more strike windows: (start, end, fade frames, width px, halo)
TRAIL = {"sword1": [(3.5, 5.0, 1.5, 4.5, False), (6.6, 9.0, 2.0, 5.0, False)],
         "sword2": [(6.2, 8.0, 2.0, 5.5, False)],
         "sword3": [(7.0, 12.0, 2.5, 6.5, True)]}         # the thrust is drawn by mc_fx, not a smear

def kind(anim): return ATTACKS[anim][0] if anim in ATTACKS else HELD[anim][0] if anim in HELD else None
def params(anim, f): return held_params(anim, f) if anim in HELD else keyed(ATTACKS[anim][1], f)

# ---------------- rig application ----------------
def tup(v): return v if isinstance(v, tuple) else (v, 0.0, 0.0)

# ===================== held weapon locomotion: sword_/bow_ idle, walk, run (128 px cells like the base sheet) =====================
# Legs, torso and ponytail are the base anims from mc_pose.py, so an armed and an empty-handed loop line up frame for frame;
# only the weapon arm is re-posed, with the weapon gripped rigidly so it follows the arm.
HELD = {f"{w}_{b}": (w, b) for w in ("sword", "bow") for b in ("idle", "walk", "run")}

def ext(P):          # mc_pose param dict -> this script's dict (keeps the base's own coat-tail values)
    Q = base(); Q.update({k: (tup(v) if k in ("faL", "faR") else v) for k, v in P.items() if k in Q}); return Q

def _grip_sword(P, ua_x, ua_y, fa, beta, yaw=-165.0):
    """Right hand holds the sword rigidly, blade hanging down and back beside the leg. The blade turns with the
    forearm (phi = how far the forearm has swung forward), so it moves with the arm instead of staying fixed, and the
    pitch is capped so it never tips forward into a cane."""
    phi = math.degrees(-(ua_x + fa))
    P.update(uaR=(ua_x, ua_y, 0.0), faR=(fa, 0.0, 0.0), sw=(yaw, -min(62.0, max(10.0, beta + phi)), 0.0))

def _grip_bow(P, ua_x, ua_y, fa):
    """Left hand holds the bow rigidly by the grip, limbs along the leg; the bow tilts with the forearm (top back as
    the hand swings forward), slightly turned and canted out so it reads beside the body."""
    phi = math.degrees(-(ua_x + fa))
    P.update(uaL=(ua_x, ua_y, 0.0), faL=(fa, 0.0, 0.0), bw=(10.0, 5.0 + phi, 10.0))

def held_params(anim, f):
    w, b = HELD[anim]
    P = ext(MP["idle_params"](f) if b == "idle" else MP["loco"](f, b == "run"))
    s = math.sin(2 * math.pi * f / 8)
    if w == "sword":       # relaxed arm, blade low and back; on the run the arm stays back and the blade trails behind
        if b == "idle": _grip_sword(P, 0.03 + 0.01 * s, 0.20, -0.30, 40.0)
        elif b == "walk": _grip_sword(P, 0.05 + 0.45 * P["uaR"][0], 0.20, -0.35, 38.0)
        else: _grip_sword(P, 0.30 + 0.12 * P["uaR"][0], 0.22, -0.20, 25.0, -170.0)
    else:                  # relaxed arm, bow along the leg; on the run the forearm is bent and the bow is carried on a diagonal
        if b == "idle": _grip_bow(P, 0.03 + 0.01 * s, -0.20, -0.25)
        elif b == "walk": _grip_bow(P, 0.05 + 0.45 * P["uaL"][0], -0.20, -0.30)
        else: _grip_bow(P, -0.10 + 0.20 * P["uaL"][0], -0.20, -0.85)
    return P

for _k in HELD:
    ANIMS[_k] = 8; DUR[_k] = MP["DUR"][HELD[_k][1]]

def lowest_sole():
    zs = []
    for n in ("MC_SoleL", "MC_SoleR"):
        ob = O[n]; zs += [(ob.matrix_world @ Vector(c)).z for c in ob.bound_box]
    return min(zs)

CUR = {"anim": None}

def apply(P, facing_deg):
    yaw = math.radians(facing_deg + P["spin"])
    arm.rotation_euler = (0, 0, yaw)
    arm.location = Matrix.Rotation(math.radians(facing_deg), 3, 'Z') @ Vector((P["side"], -P["fwd"], 0)) * arm.scale.x
    setloc("Hips", (P["hloc"][0], P["hloc"][1], 0.0))
    setrot("Hips", P["hrot"]); setrot("Chest", P["chest"]); setrot("Head", P["head"])
    setloc("Chest", (0.0, 0.0, P["breath"]))
    for sd in ("L", "R"):
        setrot("UpperArm." + sd, P["ua" + sd]); setrot("Forearm." + sd, tup(P["fa" + sd])); setrot("Hand." + sd, (P["hd" + sd], 0, 0))
        setrot("Thigh." + sd, P["th" + sd]); setrot("Shin." + sd, (P["sh" + sd], 0, 0))
    sp = P["spread"]
    setrot("CoatFront.L", (min(0.0, P["tlL"]) * 0.75, -sp, 0)); setrot("CoatFront.R", (min(0.0, P["tlR"]) * 0.75, sp, 0))
    setrot("CoatBack.L", (P["flare"] + max(0.0, P["tlL"]) * 0.8, -sp * 0.5, 0))
    setrot("CoatBack.R", (P["flare"] + max(0.0, P["tlR"]) * 0.8, sp * 0.5, 0))
    bpy.context.view_layer.update()
    dz = -lowest_sole() / arm.scale.z - P["crouch"] + P["air"]
    setloc("Hips", (P["hloc"][0], P["hloc"][1], dz))
    bpy.context.view_layer.update()
    if kind(CUR["anim"]) == "bow": draw_ik(P, facing_deg)
    else: arm.pose.bones["Forearm.R"].constraints["DrawIK"].influence = 0.0
    place_weapons(P, facing_deg)

# ---------------- weapons ----------------
SWORD_PARTS = ["MC_SwordBlade", "MC_SwordGuard", "MC_SwordGrip", "MC_SwordPommel", "MC_Scabbard"]
BOW_PARTS = ["MC_Bow", "MC_String", "MC_Quiver"] + [f"MC_QuiverFletch{i}" for i in range(5)]
ARROW_PARTS = ["MC_ArrowShaft", "MC_ArrowHead", "MC_ArrowVane0", "MC_ArrowVane120", "MC_ArrowVane240"]
BLADE_TIP, BOW_HALF = 0.825, 0.65          # adult longsword tip and longbow half-length (metres from the grip)
WP = {}

def hide_weapons():
    for n in SWORD_PARTS + BOW_PARTS + ARROW_PARTS: O[n].hide_render = True
    arm.pose.bones["Forearm.R"].constraints["DrawIK"].influence = 0.0

def grip(side):
    pb = arm.pose.bones["Hand." + side]
    return arm.matrix_world @ ((pb.head + pb.tail) / 2)

def cdir(yaw_deg, pitch_deg, face_rad):
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    v = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
    return Matrix.Rotation(face_rad, 3, 'Z') @ v

def frame_from(Y, up, roll_deg, origin):
    Y = Y.normalized(); X = Y.cross(up)
    if X.length < 1e-4: X = Y.cross(Vector((0, -1, 0)))
    X.normalize(); X = Matrix.Rotation(math.radians(roll_deg), 3, Y) @ X; Z = X.cross(Y)
    s = arm.scale.x
    return Matrix(((X.x * s, Y.x * s, Z.x * s, origin.x), (X.y * s, Y.y * s, Z.y * s, origin.y),
                   (X.z * s, Y.z * s, Z.z * s, origin.z), (0, 0, 0, 1)))

def string_mesh(pts, r=0.0075):
    me = O["MC_String"].data; verts, faces = [], []
    for a, b in zip(pts, pts[1:]):
        d = (b - a).normalized(); u = d.cross(Vector((0, 0, 1)))
        if u.length < 1e-4: u = d.cross(Vector((1, 0, 0)))
        u.normalize(); w = d.cross(u)
        o = len(verts)
        for p in (a, b): verts += [p + u * r, p + w * r, p - u * r, p - w * r]
        faces += [[o + i, o + (i + 1) % 4, o + 4 + (i + 1) % 4, o + 4 + i] for i in range(4)]
    me.clear_geometry(); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()

POLE_ANGLE = -90.0
def ensure_ik():
    for n in ("MC_DrawTarget", "MC_DrawPole"):
        if n not in O:
            e = bpy.data.objects.new(n, None); e.empty_display_size = 0.03; sc.collection.objects.link(e)
    pb = arm.pose.bones["Forearm.R"]
    c = pb.constraints.get("DrawIK") or pb.constraints.new('IK')
    c.name = "DrawIK"; c.target = O["MC_DrawTarget"]; c.pole_target = O["MC_DrawPole"]
    c.pole_angle = math.radians(POLE_ANGLE); c.chain_count = 2; c.influence = 0.0
ensure_ik()

def bow_frame(P, face):
    g = grip("L"); aimv = cdir(P["bw"][0], P["bw"][1], face); s = arm.scale.x
    up = Vector((0, 0, 1)) - aimv * aimv.z
    Xb = aimv.cross(up).normalized(); Zb = Xb.cross(aimv).normalized()
    Zb = Matrix.Rotation(math.radians(P["bw"][2]), 3, aimv) @ Zb; Xb = aimv.cross(Zb)
    return g, aimv, Zb, Matrix(((Xb.x * s, aimv.x * s, Zb.x * s, g.x), (Xb.y * s, aimv.y * s, Zb.y * s, g.y),
                                (Xb.z * s, aimv.z * s, Zb.z * s, g.z), (0, 0, 0, 1)))

def draw_ik(P, facing_deg):
    c = arm.pose.bones["Forearm.R"].constraints["DrawIK"]; c.influence = P["ik"]
    if P["ik"] <= 0.0: return
    face = math.radians(facing_deg + P["spin"]); s = arm.scale.x
    g, aimv, Zb, M = bow_frame(P, face)
    a = Vector((aimv.x, aimv.y, 0)).normalized(); up = Vector((0, 0, 1)); right = a.cross(up)
    hd = arm.matrix_world @ arm.pose.bones["Head"].head
    anchor = hd + (a * 0.06 + right * 0.045 - up * 0.02) * s - aimv * max(0.0, P["draw"] - 1.0) * 0.4 * s
    rest = M @ Vector((0, -0.035, 0.0))
    wrist = rest.lerp(anchor, min(1.0, P["draw"])) - aimv * 0.045 * s
    sh = arm.matrix_world @ arm.pose.bones["UpperArm.R"].head
    O["MC_DrawTarget"].location = wrist
    O["MC_DrawPole"].location = sh + (-a * 0.35 + right * 0.30 + up * 0.02) * s
    bpy.context.view_layer.update()

def place_weapons(P, facing_deg):
    k = kind(CUR["anim"]); face = math.radians(facing_deg + P["spin"]); s = arm.scale.x
    for n in SWORD_PARTS: O[n].hide_render = k != "sword"
    for n in BOW_PARTS: O[n].hide_render = k != "bow"
    for n in ARROW_PARTS: O[n].hide_render = not (k == "bow" and P["nock"] > 0.5)
    WP.clear()
    if k == "sword":
        g = grip("R"); d = cdir(P["sw"][0], P["sw"][1], face)
        O["MC_Sword"].matrix_world = frame_from(d, Vector((0, 0, 1)), P["sw"][2], g)
        WP["hilt"] = g + d * 0.20 * s; WP["tip"] = g + d * BLADE_TIP * s; WP["grip"] = g
    if k == "bow":
        g, aimv, Zb, M = bow_frame(P, face)
        O["MC_Bow"].matrix_world = M
        top, bot = M @ Vector((0, -0.035, BOW_HALF)), M @ Vector((0, -0.035, -BOW_HALF))
        rest = M @ Vector((0, -0.035, 0.0))
        nockp = grip("R") if P["ik"] > 0.5 else rest
        string_mesh([top, nockp, bot])
        fwd = (g - nockp).normalized() if (g - nockp).length > 0.02 else aimv
        O["MC_Arrow"].matrix_world = frame_from(fwd, Zb, 0.0, nockp)
        WP.update(bow=g, nock=nockp, aim=aimv, arrow_tip=nockp + fwd * 0.72 * s, top=top, bot=bot)

# ---------------- ponytail spring (wrapped yaw so spins do not explode it) ----------------
_cache = {}
def wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi

def pony_track(anim):
    if anim not in _cache:
        _cache[anim] = pony_sim([params(anim, f) for f in range(ANIMS[anim])], DUR[anim], anim)
    return _cache[anim]

def pony_sim(Ps, T, anim):
    CUR["anim"] = anim
    n = len(Ps); pos, pitch, yaw = [], [], []
    for f in range(n):
        apply(Ps[f], 0)
        for b in ("Pony.01", "Pony.02", "Pony.03"): arm.pose.bones[b].rotation_quaternion = (1, 0, 0, 0)
        bpy.context.view_layer.update()
        hb = arm.pose.bones["Head"]; R = arm.data.bones["Head"].matrix_local.to_3x3()
        rot = arm.matrix_world.to_3x3().normalized() @ hb.matrix.to_3x3() @ R.inverted()
        up = rot @ Vector((0, 0, 1)); fw = rot @ Vector((0, -1, 0)); yw = math.atan2(fw.x, -fw.y)
        pos.append(arm.matrix_world @ arm.pose.bones["Pony.01"].head)
        pitch.append(math.atan2(-up.y * math.cos(yw) + up.x * math.sin(yw), up.z)); yaw.append(yw)
    times = [sum(T[:i]) for i in range(n)]; period = sum(T)
    def acc(vals, i, ang=False):
        a, b, c = vals[(i - 1) % n], vals[i], vals[(i + 1) % n]
        t0, t1 = T[(i - 1) % n], T[i]; d1, d0 = (c - b), (b - a)
        if ang: d1, d0 = wrap(d1), wrap(d0)
        return (d1 / t1 - d0 / t0) / ((t0 + t1) / 2)
    ax = [acc([p.x for p in pos], i) for i in range(n)]; ay = [acc([p.y for p in pos], i) for i in range(n)]
    az = [acc([p.z for p in pos], i) for i in range(n)]; ayaw = [acc(yaw, i, True) for i in range(n)]
    def at(arr, t):
        t %= period
        for i in range(n):
            if times[i] <= t < times[i] + T[i]:
                u = (t - times[i]) / T[i]; return arr[i] + (arr[(i + 1) % n] - arr[i]) * u
        return arr[0]
    def at_yaw(t):
        t %= period
        for i in range(n):
            if times[i] <= t < times[i] + T[i]:
                u = (t - times[i]) / T[i]; return yaw[i] + wrap(yaw[(i + 1) % n] - yaw[i]) * u
        return yaw[0]
    K, C, G, Ln, dt = 45.0, 5.0, 1.0, 0.5, 0.002
    th = om = ph = pw = 0.0; hist = []; t = 0.0; loops = 4
    while t < period * loops:
        y_ = at_yaw(t); fx_, fy_ = at(ax, t), at(ay, t)
        a_fwd = max(-30.0, min(30.0, math.sin(y_) * fx_ - math.cos(y_) * fy_))
        a_side = max(-30.0, min(30.0, math.cos(y_) * fx_ + math.sin(y_) * fy_ - 0.06 * at(ayaw, t)))
        th_acc = -K * th - C * om + G * a_fwd / Ln - 0.3 * at(az, t) / Ln
        ph_acc = -K * ph - C * pw + G * a_side / Ln
        om += th_acc * dt; th += om * dt; pw += ph_acc * dt; ph += pw * dt
        if t >= period * (loops - 1): hist.append((t - period * (loops - 1), th, ph))
        t += dt
    def sample(tq):
        tq %= period; best = min(hist, key=lambda h: abs(h[0] - tq)); return best[1], best[2]
    out = []
    for f in range(n):
        segs = []
        for k, (share, delay) in enumerate(((0.45, 0.0), (0.35, 0.05), (0.30, 0.10))):
            dth, dph = sample(times[f] - delay)
            x = share * dth * 1.2 + 0.05 * (0.6, 0.25, 0.15)[k] + (0.6 * pitch[f] if k == 0 else 0.0)
            segs.append((max(-0.9, min(0.9, x)), max(-0.7, min(0.7, share * dph * 1.6))))
        out.append(segs)
    return out

def pose(anim, f, facing_deg):
    CUR["anim"] = anim
    tr = MP["pony_track"](HELD[anim][1]) if anim in HELD else pony_track(anim)    # held: same hair as the base loop
    CUR["anim"] = anim
    apply(params(anim, f), facing_deg)
    for b, (x, yv) in zip(("Pony.01", "Pony.02", "Pony.03"), tr[f]): setrot(b, (x, -yv, 0.0))
    bpy.context.view_layer.update()

# ---------------- camera, projections, fx data ----------------
def set_cam(big):
    sc.render.resolution_x = sc.render.resolution_y = 1024 if big else 512
    sc.camera.data.ortho_scale = 4.4 if big else 2.2

def proj(p):
    v = world_to_camera_view(sc, sc.camera, p); return [v.x, v.y, v.z]

def eyes():
    cam = sc.camera
    to_cam = (cam.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    hc = O["MC_HeadCenter"].matrix_world.translation
    out = {}
    for name in ("MC_EyeLoc.L", "MC_EyeLoc.R"):
        w = O[name].matrix_world.translation; v = world_to_camera_view(sc, cam, w)
        out[name] = [v.x, v.y, (w - hc).normalized().dot(to_cam)]
    return out

def fx_data(anim, f, d):
    out = {"face": DIRS[d], "chest": proj(arm.matrix_world @ arm.pose.bones["Chest"].tail),
           "head": proj(arm.matrix_world @ arm.pose.bones["Head"].tail),
           "handR": proj(grip("R")), "handL": proj(grip("L")), "feet": proj(arm.location.copy())}
    for k, v in WP.items():
        if isinstance(v, Vector) and k != "aim": out[k] = proj(v)
    if "aim" in WP: out["aim"] = list(WP["aim"])
    return out

def sword_trail(anim, f, d):
    for ts, te, fade, w, halo in TRAIL.get(anim, []):
        if f - ts < 0.5 or f - te >= fade: continue        # under half a frame of swing is just a blob
        s1 = min(f, te); ts = max(ts, s1 - 2.0); n = 20; pts = []    # at most 2 frames of swing, so the spin reads as a sweeping arc, not a ring
        CUR["anim"] = anim
        for i in range(n):
            apply(params(anim, ts + (s1 - ts) * i / (n - 1)), DIRS[d])
            pts.append([proj(WP["hilt"]), proj(WP["tip"])])
        return {"pts": pts, "fade": 1.0 if f <= te else 1.0 - (f - te) / fade, "w": w, "halo": halo}
    return None

def meta():
    set_cam(True)
    o = Vector(proj(Vector((0, 0, 0))))
    cols = [Vector(proj(Vector(e))) - o for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    return {"origin": list(o), "ex": list(cols[0]), "ey": list(cols[1]), "ez": list(cols[2]), "scale": arm.scale.x}

def render(anim, f, d, folder, with_id=True):
    set_cam(anim in ATTACKS)
    tr = sword_trail(anim, f, d)
    pose(anim, f, DIRS[d])
    fx = fx_data(anim, f, d)
    if tr: fx["trail"] = tr
    base_path = os.path.join(folder, f"{anim}_{d}_{f:02d}")
    vl = sc.view_layers[0]
    vl.material_override = None; sc.eevee.taa_render_samples = 8; sc.render.filter_size = 1.0
    sc.render.filepath = base_path + ".png"; bpy.ops.render.render(write_still=True, scene=sc.name)
    if with_id:
        vl.material_override = bpy.data.materials["MC_ID"]; sc.eevee.taa_render_samples = 1; sc.render.filter_size = 0.0
        sc.render.filepath = base_path + "_id.png"; bpy.ops.render.render(write_still=True, scene=sc.name)
        vl.material_override = None; sc.eevee.taa_render_samples = 8; sc.render.filter_size = 1.0
    return eyes(), fx

def reset():
    """Leave the scene as the base-anim script expects: rest pose, small camera, weapons hidden."""
    hide_weapons(); set_cam(False)
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    arm.rotation_euler = (0, 0, 0); arm.location = (0, 0, 0)
    bpy.context.view_layer.update()

def render_all(folder, anims=None, dirs=None, frames=None):
    os.makedirs(folder, exist_ok=True)
    tag = "_".join(anims or ["all"]) + "__" + "_".join(dirs or ["all"])
    eye_d, fx_d = {}, {}
    for a in (anims or list(ATTACKS)):
        for d in (dirs or list(DIRS)):
            for f in (frames if frames is not None else range(ANIMS[a])):
                if f >= ANIMS[a]: continue
                k = f"{a}_{d}_{f:02d}"
                eye_d[k], fx_d[k] = render(a, f, d, folder)
    json.dump(eye_d, open(os.path.join(folder, f"eyes_{tag}.json"), "w"))
    json.dump(fx_d, open(os.path.join(folder, f"fx_{tag}.json"), "w"))
    json.dump({"meta": meta(), "anims": ANIMS, "dur": DUR}, open(os.path.join(folder, "meta.json"), "w"))
    reset()
