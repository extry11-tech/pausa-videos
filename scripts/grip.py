# Natural phone grip for the MPFB rigs: the hand is posed FROM the phone (palm behind it, fingers on the back,
# thumb along the side edge, never over the screen), or the phone is placed FROM the hand (carried while walking).
# Phone frame: x = right edge, y = up along the screen, z = out of the screen (towards whoever looks at it).
import math
from mathutils import Matrix, Vector

# fingers wrap the back of the phone; thumb rests on the edge (deg per joint, + = curl towards the palm)
GRIP_CURLS = {"1": (-22, -4, 0), "2": (22, 30, 16), "3": (38, 42, 16), "4": (42, 46, 18), "5": (46, 48, 18)}
TILT = 52                   # hand across the back of the phone: fingers point up-and-over to the far edge (deg from the phone's y)
PALM_OFF = 0.032            # palm to phone back (m)
SLIDE = 0.062               # wrist to phone centre along the fingers (m)
SIDE_OFF = -0.011           # phone centre shift towards the pinky (m)
LOWER = 0.025               # hand holds the lower part of the phone: wrist this much further down the phone's y (m)
_cache = {}

def _local_axes(arm, side):
    """palm normal of the wrist bone in its own (rest) space, from the middle metacarpal's rest frame"""
    k = (arm.name, side)
    if k not in _cache:
        B = arm.data.bones; w = B["wrist." + side]; mc = B.get("metacarpal2." + side) or B.get("metacarpal1." + side)
        n_arm = mc.matrix_local.to_3x3() @ Vector((0, 0, 1))
        n = w.matrix_local.to_3x3().inverted() @ n_arm
        y = Vector((0, 1, 0)); n = (n - y * n.dot(y)).normalized()
        _cache[k] = (y, n, y.cross(n))
    return _cache[k]

def _frame(a, b):
    a = a.normalized(); b = (b - a * b.dot(a)).normalized(); return Matrix((a, b, a.cross(b))).transposed()

def grip_matrices(arm, side, phone_m):
    """wrist world matrix (rotation + head position) that holds a phone with world matrix phone_m"""
    R = phone_m.to_3x3().normalized(); x, y, z = R.col[0], R.col[1], R.col[2]; c = phone_m.translation
    sgn = 1 if side == "R" else -1
    a = math.radians(TILT); d = (y * math.cos(a) - x * math.sin(a) * sgn).normalized(); n = z   # diagonal across the back, palm behind it
    head = c - d * SLIDE - n * PALM_OFF + x * (-SIDE_OFF * sgn) - y * LOWER
    yl, nl, _ = _local_axes(arm, side)
    Rw = _frame(d, n) @ _frame(yl, nl).inverted()
    return Rw, head

def set_wrist(arm, side, Rw, upd):
    pb = arm.pose.bones["wrist." + side]; upd()
    head = (arm.matrix_world @ pb.matrix).translation
    pb.matrix = arm.matrix_world.inverted() @ (Matrix.Translation(head) @ Rw.to_4x4()); upd()

def curl(arm, side, curls=GRIP_CURLS):
    P = arm.pose.bones
    for f, angs in curls.items():
        for j, a in zip((1, 2, 3), angs):
            pb = P.get(f"finger{f}-{j}.{side}")
            if pb: pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(a), 0, 0)

def phone_from_hand(arm, side, upd):
    """phone world matrix for a phone carried in a hand that is posed some other way (e.g. swinging while walking)"""
    upd(); pb = arm.pose.bones["wrist." + side]; Mw = arm.matrix_world @ pb.matrix
    yl, nl, _ = _local_axes(arm, side); Rw = Mw.to_3x3().normalized()
    d = Rw @ yl; n = Rw @ nl; sgn = 1 if side == "R" else -1; a = math.radians(TILT)
    z = n; xd = d.cross(z)                             # undo the diagonal: rotate d back by TILT around the screen normal
    y = (d * math.cos(a) + xd * math.sin(a) * sgn).normalized(); x = y.cross(z)
    c = Mw.translation + d * SLIDE + n * PALM_OFF + x * (SIDE_OFF * sgn) + y * LOWER
    return Matrix.Translation(c) @ Matrix((x, y, z)).transposed().to_4x4()
