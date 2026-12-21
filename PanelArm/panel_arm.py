"""Articulating phone / tablet arm for the Snapmaker U1, for the Printvoyant panel app.

It hangs off the SpoolClip (spoolclipprint.3mf), which plugs into a U1
spool-holder socket. The clip's outer face has a dovetail slot that opens
upward, and this arm's base has a matching key that drops into it.

Joints, from the printer out:
    J1  base   -> arm 1   yaw (vertical axis)
    J2  arm 1  -> arm 2   yaw
    J3  arm 2  -> knuckle 1 yaw (pans the screen)
    J4  knuckle 1 -> knuckle 2  tilt (horizontal axis)
    J5  knuckle 2 -> holder     roll (portrait / landscape)
Each joint is a pair of 30 mm rosette discs (24 teeth, 15 degree steps)
clamped by an M5 bolt and a printed knob. The yaw joints never carry the
weight as torque, so only the tilt joint has to hold against gravity, and its
teeth do that.

The holder is a bar with two ratcheting jaws: push a jaw in until it clicks
snug on the device, lift its tab to let it slide back out. No tools to swap
the device. One holder takes any phone (or, with --preset tablet, a small tablet).

Usage (from this folder):
    ../millipod/python/.venv/bin/python panel_arm.py                   # phone holder, 55-95 mm wide
    ../millipod/python/.venv/bin/python panel_arm.py --preset tablet   # 90-140 mm
    ../millipod/python/.venv/bin/python panel_arm.py --fit 0.25 --arm 100 --device-t 12

Writes out/<part>.stl in print orientation, out/key_test.stl (just the
dovetail key, to check the fit in the clip's slot first), and, if OpenSCAD is
installed, out/assembly.png.
"""
import argparse
import math
import os
import shutil
import subprocess

import numpy as np
import manifold3d as mf
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SEG = 72

# ---------- rosette joint ----------
R = 15.0          # disc radius
R_IN = 7.5        # teeth run from R_IN to R
N_TEETH = 24      # 15 degree steps
T = 7.0           # disc thickness, outer face to pitch plane
TRUNC = 0.25      # ridges cut down this much so flanks, not tips, carry load
H_OUT = R * math.pi / N_TEETH      # tooth height at R (90 degree teeth)
H_IN = R_IN * math.pi / N_TEETH
BODY_TOP = T - H_OUT / 2           # top of the plain disc body (lowest valley)
TIP = T + H_OUT / 2 - TRUNC        # highest point of the teeth

BOLT_D = 5.5      # M5 clearance
HEX_AF = 8.4      # M5 nut / hex head across flats, plus clearance
HEX_DEPTH = 4.2

KNOB_D = 22.0
KNOB_BASE = 3.0


def cyl(h, r, z0=0.0, seg=SEG):
    return mf.Manifold.cylinder(h, r, r, seg).translate((0, 0, z0))


def box(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def hexagon(h, af=HEX_AF, z0=0.0):
    return mf.Manifold.cylinder(h, af / math.sqrt(3), af / math.sqrt(3), 6).translate((0, 0, z0))


def union(parts):
    return mf.Manifold.batch_boolean(list(parts), mf.OpType.Add)


def tooth(k):
    """One 90-degree tooth, flanks are planes through the axis at the pitch plane."""
    p = 2 * math.pi / N_TEETH
    a0, am, a1 = k * p, (k + 0.5) * p, (k + 1) * p
    pts = []
    for r in (R_IN, R):
        H = r * math.pi / N_TEETH
        da = TRUNC / r                     # 45 degree flank: TRUNC down = TRUNC/r rad aside
        for a, z in ((a0, T - H / 2), (am - da, T + H / 2 - TRUNC),
                     (am + da, T + H / 2 - TRUNC), (a1, T - H / 2)):
            pts.append((r * math.cos(a), r * math.sin(a), z))
        for a in (a0, a1):
            pts.append((r * math.cos(a), r * math.sin(a), BODY_TOP - 0.01))
    return mf.Manifold.hull_points(pts)


_DISC = None


def disc():
    """Rosette disc: outer face z=0, teeth up, pitch plane z=T. No holes."""
    global _DISC
    if _DISC is None:
        body = cyl(BODY_TOP, R)
        teeth = union(tooth(k) for k in range(N_TEETH))
        # keep the hub below the mating disc's hub
        hub_cut = cyl(5, R_IN, T - H_IN / 2 - 0.4)
        _DISC = (body + teeth - hub_cut)
    return _DISC


def joint_holes(depth_below=0.0, pocket=True):
    """Bolt hole through a disc (local coords) with a hex pocket in the outer face."""
    h = cyl(T + 4 + depth_below, BOLT_D / 2, -depth_below - 1, 32)
    if pocket:
        h = h + hexagon(HEX_DEPTH + 1, z0=-1)
    return h


# ---------- frames ----------
def mat(origin, xaxis, zaxis):
    x = np.array(xaxis, float); z = np.array(zaxis, float)
    y = np.cross(z, x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, origin
    return M


def rz(deg):
    a = math.radians(deg); M = np.eye(4)
    M[0, 0], M[0, 1], M[1, 0], M[1, 1] = math.cos(a), -math.sin(a), math.sin(a), math.cos(a)
    return M


RX180 = np.diag([1.0, -1.0, -1.0, 1.0])


def xf(m, M):
    return m.transform(np.asarray(M, float)[:3, :])


# ---------- the clip's slot (measured from spoolclipprint.3mf) ----------
# Clip coordinates: +Y up when mounted, -Z out from the printer, slot open at
# the top (y = 39.4). The whole channel leans 2 degrees: everything in it
# rises 0.035 mm per mm of Y. Numbers are its profile at y = 20.
SLOPE = 0.035
CEIL = -12.73      # slot ceiling
WALL = 8.52        # half width inside
MOUTH = 5.78       # half width of the opening
CHAMF_C = -22.11   # lip chamfer: z = x + CHAMF_C
FACE = -17.84      # outer face of the clip around the slot
KEY_Y0, KEY_Y1 = 9.0, 38.5


def key_and_plate(fit, plate_t=5.0, plate_y0=6.0, plate_y1=45.0, plate_hw=20.0):
    c = fit
    xs, xm = WALL - c, MOUTH - c
    zt = CEIL - c
    zch = CHAMF_C + c * math.sqrt(2)
    zpi = FACE - c                        # plate's inner face
    prof = [(-xs, zt), (xs, zt), (xs, xs + zch), (xm, xm + zch), (xm, zpi - 1),
            (-xm, zpi - 1), (-xm, xm + zch), (-xs, xs + zch)]
    # extrude the (x, z) profile along Y
    key = mf.CrossSection([prof[::-1]]).extrude(KEY_Y1 - KEY_Y0)  # (x, z_prof, y)
    key = xf(key, [[1, 0, 0, 0], [0, 0, 1, KEY_Y0], [0, 1, 0, 0], [0, 0, 0, 1]])
    # lead-in: chamfer the key's bottom end so it finds the slot
    plate = box(-plate_hw, plate_hw, plate_y0, plate_y1, zpi - plate_t, zpi)
    shear = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, SLOPE, 1, -SLOPE * 20], [0, 0, 0, 1]])
    return xf(key, shear), xf(plate, shear), zpi - plate_t


def base(fit):
    key, plate, z_out = key_and_plate(fit)
    yp = 5.0                              # J1 pitch plane, just under the plate
    zc = z_out - 3.0 - R                  # disc centre, clear of the clip face
    F = mat((0, yp, zc), (1, 0, 0), (0, -1, 0))     # pitch frame, teeth face down
    FD = F @ _tz(-T)                                  # disc's own coordinates
    d = xf(disc(), FD)
    # web: hull of the disc body and a strip of the plate's outer face
    body = xf(cyl(BODY_TOP, R), FD)
    strip = xf(box(-13, 13, yp + T - BODY_TOP, 45.0, z_out - 0.01, z_out + 0.5),
               np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, SLOPE, 1, -SLOPE * 20], [0, 0, 0, 1]]))
    web = mf.Manifold.batch_hull([body, strip])
    solid = key + plate + web + d
    # bolt hole (blind, into the web) and a nut slot opening outward (-Z)
    hole = cyl(T + 25, BOLT_D / 2, -24, 32)
    nut_hex = hexagon(4.4, z0=T - 7.4).rotate((0, 0, 30))   # flats against the slot walls
    nut = mf.Manifold.batch_hull([nut_hex, nut_hex.translate((0, -40, 0))])
    solid = solid - xf(hole + nut, FD)
    return solid, F


def arm(L):
    W = 20.0
    a = disc() + disc().translate((L, 0, 0)) + box(0, L, -W / 2, W / 2, 0, BODY_TOP)
    a = a - joint_holes() - joint_holes().translate((L, 0, 0))
    F0 = mat((0, 0, T), (1, 0, 0), (0, 0, 1))
    F1 = mat((L, 0, T), (1, 0, 0), (0, 0, 1))
    return a, F0, F1


KD = 22.0   # knuckle offsets: Q disc face at x=KD, its centre at z=-KD
HW = 13.0   # knuckle half width (flat sides to print on)


def knuckle():
    P = disc().translate((0, 0, -T)) - joint_holes().translate((0, 0, -T))
    QF = mat((KD, 0, -KD), (0, 0, 1), (1, 0, 0))
    Q = xf(disc() - joint_holes(), QF @ _tz(-T))
    top = -T + BODY_TOP                     # top of the plain bodies
    flange_p = box(0, KD - H_OUT / 2, -R, R, -T, top)
    flange_q = box(KD - T, KD - H_OUT / 2, -R, R, -KD, top)
    k = P + Q + flange_p + flange_q
    # put the holes back through the flanges
    k = k - joint_holes().translate((0, 0, -T)) - xf(joint_holes(), QF @ _tz(-T))
    k = k ^ box(-R - 1, KD + 1, -HW, HW, -KD - R - 1, 5)
    FP = mat((0, 0, 0), (1, 0, 0), (0, 0, 1))
    FQ = mat((KD, 0, -KD), (0, 0, 1), (1, 0, 0))
    return k, FP, FQ


def _tz(z):
    M = np.eye(4); M[2, 3] = z
    return M


BAR_T = 5.0
BAR_W = 30.0
JAW_BASE = 6.0
SEAT = BAR_T + JAW_BASE          # device back rests here (front of the centre pad too)
JAW_BOLT_X = 10.5                # bolt position behind the jaw's inner face
SLOT_W = 5.6


# ratchet: sawtooth band on the bar's front face, a print-in-place pawl in each jaw
RP = 1.2          # tooth pitch
RH = 0.8          # tooth height
BAND = (-14.6, -8.4)             # y range of the band under the right-hand jaw (left: mirrored)
PAWL_X = 12.5                    # pawl tooth's blocking face, from the jaw's inner face
TAB_X = (16.6, 19.0)             # release tab, beyond the jaw body
HALF_EXTRA = 24.0                # bar runs this far past the widest jaw position


def ratchet_band(x0, x1):
    """Right-hand band: each tooth rises vertically at its -x side and ramps down
    toward +x, so the jaw's pawl rides over the ramps moving in (-x, toward the
    device) and catches moving out (+x)."""
    n = int((x1 - x0) // RP)
    pts = [(x0, BAR_T - 0.5)]
    for k in range(n):
        xk = x0 + k * RP
        pts += [(xk, BAR_T + RH), (xk + RP, BAR_T)]
    pts.append((x0 + n * RP, BAR_T - 0.5))
    band = mf.CrossSection([pts[::-1]]).extrude(BAND[1] - BAND[0])    # (x, z, y)
    return xf(band, [[1, 0, 0, 0], [0, 0, 1, BAND[0]], [0, 1, 0, 0], [0, 0, 0, 1]])


def holder(wmin, wmax):
    half = wmax / 2 + HALF_EXTRA
    bar = box(-half, half, -BAR_W / 2, BAR_W / 2, 0, BAR_T)
    pad = cyl(SEAT, R + 1)
    h = bar + pad
    # roll disc, teeth facing the back (-z), tips flush with the back face
    D = disc().mirror((0, 0, 1)).translate((0, 0, TIP))
    h = h - cyl(TIP + 0.01, R, -0.01) + D
    h = h - cyl(SEAT + 2, BOLT_D / 2, -1, 32) - hexagon(SEAT, z0=SEAT - 6.5)
    x0 = wmin / 2 - 3.5               # slot ends are round: leave room for the square tongue
    x1 = wmax / 2 + 14 + 3.0
    slot = mf.Manifold.batch_hull([cyl(BAR_T + 2, SLOT_W / 2, -1, 32).translate((x0 + SLOT_W / 2, 0, 0)),
                                   cyl(BAR_T + 2, SLOT_W / 2, -1, 32).translate((x1 - SLOT_W / 2, 0, 0))])
    band = ratchet_band(wmin / 2 + PAWL_X - 3, half - 0.5)
    right = slot
    h = h - right - right.rotate((0, 0, 180))
    h = h + band + band.rotate((0, 0, 180))
    F = mat((0, 0, TIP - T), (1, 0, 0), (0, 0, -1))
    return h, F


PAD_T = 2.2       # TPU grip pad; it stands 1.2 proud of the jaw and soaks up the ratchet's steps
PAD_PROUD = 1.2
PAD_W = 20.0


def jaw_pad_size(device_t):
    return PAD_W, device_t - 1.5          # (along y, along z)


def _xz(prof, y0, y1):
    """Extrude an (x, z) profile from y0 to y1."""
    m = mf.CrossSection([prof]).extrude(y1 - y0)
    return xf(m, [[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0], [0, 0, 0, 1]])


def jaw(device_t):
    """Right-hand jaw in holder coordinates, inner face at x=0, device seat at z=SEAT.

    It slides on the bar, held down by a bolt through the tongue and a knob
    that clamps the tongue only (the tongue stands 0.3 mm proud of the bar's
    back), so the knob stays tight and the jaw still slides. Push the jaw
    toward the phone and the pawl clicks over the ratchet; lift the tab to
    let it slide back out. The pawl prints in place, on the bed, beside the
    jaw body.
    """
    under = SEAT + device_t + 0.5         # underside of the lip
    top = under + 2.5
    prof = [(-8, BAR_T), (16, BAR_T), (16, SEAT), (5, SEAT), (5, top), (-3.0, top),
            (-3.0, under + 0.6), (-2.4, under), (0, under), (0, SEAT), (-8, SEAT)]
    j = _xz(prof, -BAR_W / 2, BAR_W / 2)
    tongue = box(-0.5, 14, -SLOT_W / 2 + 0.3, SLOT_W / 2 - 0.3, -0.3, BAR_T + 0.1)
    j = j + tongue
    # window for the pawl along the y = -15 side, and clearance over the teeth
    w_y0, w_y1 = -BAR_W / 2 - 0.1, BAND[1] + 0.5
    j = j - box(-5.0, 16.1, w_y0, w_y1, BAR_T - 0.1, SEAT + 0.1)
    j = j - box(-8.1, -4.9, w_y0, w_y1, BAR_T - 0.1, BAR_T + RH + 0.4)
    # pawl: beam anchored at x = -5, tooth near its free end, tab past the jaw
    b0, b1 = BAR_T + 2.2, BAR_T + 4.2
    a = PAWL_X
    py0, py1 = -BAR_W / 2, BAND[1] + 0.1
    beam = _xz([(-5.6, b0), (TAB_X[1], b0), (TAB_X[1], b1), (-5.6, b1)], py0, py1)
    tip = BAR_T + 0.1
    tooth = _xz([(a - 2 * RP, b0 + 0.1), (a - 2 * RP, tip + RH + 0.2), (a - RP, tip + RH),
                 (a, tip), (a, b0 + 0.1)], py0, py1)
    tab = _xz([(TAB_X[0], b0), (TAB_X[1], b0), (TAB_X[1], top - 4), (TAB_X[1] + 4.5, top - 4),
               (TAB_X[1] + 4.5, top - 2.5), (TAB_X[0], top - 2.5)], py0, py1)
    j = j + beam + tooth + tab
    pw, ph = jaw_pad_size(device_t)
    recess = box(-0.01, PAD_T - PAD_PROUD, -pw / 2 - 0.15 + 2.5, pw / 2 + 0.15 + 2.5,
                 SEAT + 0.6, SEAT + 0.6 + ph + 0.3)
    hole = cyl(30, BOLT_D / 2, -5, 32).translate((JAW_BOLT_X, 0, 0))
    head = hexagon(10, z0=SEAT - HEX_DEPTH).translate((JAW_BOLT_X, 0, 0))
    return j - recess - hole - head


def jaw_pad(device_t):
    pw, ph = jaw_pad_size(device_t)
    return box(0, pw, 0, ph, 0, PAD_T)


def knob():
    k = cyl(KNOB_BASE + 4.6, KNOB_D / 2)
    for i in range(6):
        a = 2 * math.pi * i / 6
        k = k - cyl(20, 3.2, -1, 32).translate((KNOB_D / 2 + 1.2) * np.array([math.cos(a), math.sin(a), 0]))
    k = k - cyl(20, BOLT_D / 2, -1, 32) - hexagon(10, z0=KNOB_BASE)
    # soften the top edge
    k = k - (cyl(3, KNOB_D, KNOB_BASE + 4.6 - 1) - mf.Manifold.cylinder(1.01, KNOB_D / 2, KNOB_D / 2 - 1, SEG)
             .translate((0, 0, KNOB_BASE + 4.6 - 1)))
    return k


# ---------- output ----------
def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)


def on_bed(m, M=None):
    if M is not None:
        m = xf(m, M)
    x0, y0, z0, x1, y1, z1 = m.bounding_box()
    return m.translate((-(x0 + x1) / 2, -(y0 + y1) / 2, -z0))


def rx(deg):
    a = math.radians(deg); M = np.eye(4)
    M[1, 1], M[1, 2], M[2, 1], M[2, 2] = math.cos(a), -math.sin(a), math.sin(a), math.cos(a)
    return M


def mate(world_a, frame_a, frame_b, angle):
    """World transform for part B so that its frame_b disc meets part A's frame_a disc."""
    # angle is in whole teeth (15 degree steps); half a tooth puts ridges into valleys
    return world_a @ frame_a @ rz(angle + 180 / N_TEETH) @ RX180 @ np.linalg.inv(frame_b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", choices=["phone", "tablet"], default="phone")
    ap.add_argument("--wmin", type=float, help="narrowest device the jaws close to (mm)")
    ap.add_argument("--wmax", type=float, help="widest device the jaws open to (mm)")
    ap.add_argument("--device-t", type=float, default=11.0, help="device thickness the jaw lips clear (mm)")
    ap.add_argument("--arm", type=float, default=80.0, help="arm length, joint to joint (mm)")
    ap.add_argument("--fit", type=float, default=0.2, help="clearance per side, key in the clip slot (mm)")
    ap.add_argument("--clip", default=os.path.join(HERE, "clip"),
                    help="folder with slot.stl, body.stl, clips.stl from the clip, to show it in the preview")
    a = ap.parse_args()
    wmin, wmax = {"phone": (55, 95), "tablet": (90, 140)}[a.preset]
    wmin = a.wmin or wmin
    wmax = a.wmax or wmax

    os.makedirs(OUT, exist_ok=True)
    b, FB = base(a.fit)
    ar, FA0, FA1 = arm(a.arm)
    kn, FP, FQ = knuckle()
    ho, FH = holder(wmin, wmax)
    jw = jaw(a.device_t)
    kb = knob()
    key, plate, _ = key_and_plate(a.fit, plate_y0=KEY_Y0 - 1, plate_y1=KEY_Y1 + 1, plate_hw=13)

    prints = {
        "base": on_bed(b, rx(-90)),
        "arm": on_bed(ar),
        "knuckle": on_bed(kn, rx(90)),
        f"holder_{a.preset}": on_bed(ho),
        "jaw": on_bed(jw, rx(-90)),       # pawl side up: it prints over a 0.4 mm gap
        "knob": on_bed(kb),
        "jaw_pad_tpu": on_bed(jaw_pad(a.device_t)),
        "key_test": on_bed(key + plate, rx(-90)),
    }
    for name, m in prints.items():
        t = to_trimesh(m)
        t.export(os.path.join(OUT, f"{name}.stl"))
        bb = t.bounds[1] - t.bounds[0]
        print(f"{name:14s} {bb[0]:6.1f} x {bb[1]:6.1f} x {bb[2]:5.1f} mm  {t.volume / 1000:6.1f} cm3"
              f"  {'ok' if t.is_watertight else 'NOT WATERTIGHT'}")

    # ---- assembly preview, in the clip's coordinates ----
    Wb = np.eye(4)
    # preview pose: the printer's side wall is the plane z = -10 (printer at +z),
    # its front is toward -x. Arm 1 out from the wall, arm 2 toward the front,
    # the S21 facing forward and tipped back, in portrait.
    W1 = mate(Wb, FB, FA0, 225)
    W2 = mate(W1, FA1, FA1, 210)
    WK1 = mate(W2, FA0, FP, 90)
    WK2 = mate(WK1, FQ, FP, 60)
    WH = mate(WK2, FQ, FH, 0)
    dev_w = 71.2
    asm = {
        "base": (b, Wb), "arm1": (ar, W1), "arm2": (ar, W2), "knuckle1": (kn, WK1),
        "knuckle2": (kn, WK2), "holder": (ho, WH),
        "jawR": (jw.translate((dev_w / 2, 0, 0)), WH),
        "jawL": (jw.translate((dev_w / 2, 0, 0)).rotate((0, 0, 180)), WH),
        "phone": (box(-dev_w / 2, dev_w / 2, -75.85, 75.85, SEAT, SEAT + 7.9), WH),
    }
    adir = os.path.join(OUT, "assembly")
    os.makedirs(adir, exist_ok=True)
    for n, (m, M) in asm.items():
        to_trimesh(xf(m, M)).export(os.path.join(adir, f"{n}.stl"))
    check_clearance(asm)
    render_preview(adir, a.clip)


def check_clearance(asm):
    """Report parts that overlap in the preview pose (mating teeth touch, so allow a little)."""
    placed = {n: xf(m, M) for n, (m, M) in asm.items()}
    names = list(placed)
    for i, n1 in enumerate(names):
        for n2 in names[i + 1:]:
            v = (placed[n1] ^ placed[n2]).volume()
            if v > 5:
                print(f"  overlap in preview pose: {n1} / {n2}: {v:.0f} mm3")


COLOURS = {"base": "orange", "arm1": "steelblue", "arm2": "cornflowerblue", "knuckle1": "orange",
           "knuckle2": "darkorange", "holder": "steelblue", "jawR": "orange", "jawL": "orange",
           "phone": [0.15, 0.15, 0.18, 0.85]}


def render_preview(adir, clipdir):
    scad = shutil.which("openscad") or "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD"
    if not os.path.exists(scad):
        return
    lines = ['color([0.85, 0.8, 0.7, 0.35]) translate([-180, -120, -10]) cube([260, 200, 1]);']
    for n, col in COLOURS.items():
        c = f'"{col}"' if isinstance(col, str) else str(col)
        lines.append(f'color({c}) import("{adir}/{n}.stl");')
    for n in ("slot", "body", "clips"):
        p = os.path.join(clipdir, f"{n}.stl")
        if os.path.exists(p):
            lines.append(f'color("lightgray") import("{p}");')
    src = os.path.join(adir, "assembly.scad")
    with open(src, "w") as f:   # clip coordinates have +y up; OpenSCAD wants +z up
        f.write("rotate([90, 0, 0]) {\n" + "\n".join(lines) + "\n}\n")
    for tag, cam in (("a", "0,0,0,70,0,215,0"), ("b", "0,0,0,75,0,305,0")):
        subprocess.run([scad, "-o", os.path.join(OUT, f"assembly_{tag}.png"), f"--camera={cam}", "--viewall",
                        "--autocenter", "--imgsize=1000,800", "--colorscheme=Tomorrow", src],
                       check=False, capture_output=True)


if __name__ == "__main__":
    main()
