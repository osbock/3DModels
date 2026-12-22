"""Removable, pin-locked clip for the U1's spool-holder socket, with the arm's dovetail slot.

Two sprung tabs hook under a ledge near the bottom of the socket. A pin pushed
in from the front, between the tabs, stops them bending inward, so the clip
can't let go. The pin has a flat tongue that lies in the floor of the dovetail
slot and sticks out at the top; the arm's base slides in over it and traps it.
To take the clip out: lift the arm out, lever the pin out straight (tongue at
the top, a flat screwdriver in the notch at the bottom), then pull the clip.

Coordinates are the original clip's (see panel_arm.py): +y up when mounted,
the printer's side is z = WALL_Z with +z into the socket, slot outward (-z).
Prints leaning, standing on its bottom edge with the barrel pointing up at
LEAN degrees, so its layers run along the tabs: printed upright, they snapped
between layers. Needs a brim but no supports (automatic ones fill the barrel).
The pin prints lying on its side.

Writes out/clip.stl and out/clip_pin.stl:
    ../millipod/python/.venv/bin/python clip.py
"""
import os
import numpy as np
import manifold3d as mf
from panel_arm import (box, on_bed, to_trimesh, xf, _xz, OUT, SLOPE, CEIL, WALL, MOUTH, CHAMF_C, FACE)

# socket, measured on a U1: 26.4 mm across at the surface, 25.6 at 10 mm in, 30.9-31 deep
WALL_Z = -10.1
YC = 15.63                    # height of the socket's centre
BARREL_END = 14.0
R0, TAPER = 13.12, 0.0425     # barrel radius at the wall, and how much it narrows per mm
FLAT0 = 12.83                 # its flats, top and bottom
TAB_Y = YC + 0.25
TAB_W = 13.9                  # stops it turning. Test plugs: 14.0 fit and barely turned; at 14.4 and
                              # 14.8 the hooks couldn't spring out. 0.1 less, as it prints leaning
TAB_OUT = 9.65
TAB_T = 1.6
TAB_GAP = 0.5
FOOT = 1.2                    # the tab widens this much each side at its root
HOOK = 2.2
HOOK_Z = 16.3                 # where the hook's back starts; test plugs at 16.0 and 16.6 both fit
TIP_Z = 20.4                  # 30.5 mm into the socket
ROOT_Z = -9.5                 # tabs run free from here
LEAN = 40.0                   # barrel's angle above level when printing
PIN_X, PIN_Y = 5.5, 4.0       # pin half sizes
PIN_END = 15.0
TONGUE_T = 2.55
DRIVER_W = 9.0                # room for the screwdriver
LIP = 1.3                     # pin's lip over the screwdriver notch
GROOVE = 2.85                 # depth of the tongue's groove in the slot's ceiling

EXTRA = 3.0                   # slot sits this much further out than the original's, for a thicker floor
SLOT_FIT = 0.0                # added to the slot, each side
Y_BOT, Y_TOP = -39.4, 39.4
HALF_W = 22.0


def shear(m):
    """The slot leans 2 degrees."""
    return xf(m, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, SLOPE, 1, -SLOPE * 20 - EXTRA], [0, 0, 0, 1]]))


def ccw(prof):
    """CrossSection wants its outline counterclockwise."""
    a = np.array(prof, float)
    area = np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1])
    return a if area > 0 else a[::-1]


def along_y(prof, y0, y1):
    """Extrude an (x, z) profile along y."""
    return _xz(ccw(prof), y0, y1)


def side(prof, x0, x1):
    """Extrude a (y, z) profile along x."""
    m = mf.CrossSection([ccw(prof)]).extrude(x1 - x0)
    return xf(m, [[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]])


def slot():
    c = SLOT_FIT
    xs, xm, zc = WALL + c, MOUTH + c, CHAMF_C - c * (2 ** 0.5 - 1)
    g = PIN_X + 0.2
    zg = CEIL + xs - g                                      # ceiling's 45 degree sides, up to the groove
    half = [(g, CEIL + GROOVE), (g, zg), (xs, CEIL), (xs, xs + zc), (xm, xm + zc),
            (xm, FACE + 0.5), (xm + 0.5, FACE), (xm + 0.5, FACE - 6)]      # bevel: the bed squashes this edge
    prof = half + [(-x, z) for x, z in half[::-1]]
    s = along_y(prof, -5, Y_TOP + 5)
    # 45 degree ramp at the bottom: the base rests on it
    d = np.array([5.1, -4.92]) / np.hypot(5.1, 4.92)        # (y, z) normal
    s = s.trim_by_plane((0, d[0], d[1]), d[0] * 7.23 + d[1] * CEIL)
    # pocket through the middle of the ramp, for a screwdriver under the pin
    k, y1, top = 4.92 / 5.1, YC - PIN_Y, CEIL + 4.4
    y = lambda z: 7.23 - 3.0 + k * (z - CEIL)
    s = s + side([(y(FACE - 2), FACE - 2), (y(top), top), (y1, top), (y1, FACE - 2)], -DRIVER_W / 2, DRIVER_W / 2)
    return shear(s)


def plate():
    zf = lambda y: FACE - EXTRA + SLOPE * (y - 20)
    p = side([(Y_BOT, WALL_Z), (Y_BOT, zf(Y_BOT)), (Y_TOP, zf(Y_TOP)), (Y_TOP, WALL_Z)], -30, 30)
    yk = 20 - (HALF_W - 19.9) / 0.65                        # shoulders slope like the original's
    top = 12.0
    yt = 20 + (19.9 - top) / 0.65
    out = mf.CrossSection([[(-HALF_W, Y_BOT - 1), (HALF_W, Y_BOT - 1), (HALF_W, yk), (top, yt), (top, Y_TOP),
                            (-top, Y_TOP), (-top, yt), (-HALF_W, yk)]]).extrude(40).translate((0, 0, -35))
    # flat foot to stand on while printing
    a = np.radians(LEAN)
    return (p ^ out).trim_by_plane((0, np.cos(a), np.sin(a)), Y_BOT * np.cos(a) + WALL_Z * np.sin(a))


def barrel():
    r = lambda z, a: a - TAPER * (z - WALL_Z)
    z0 = WALL_Z - 1
    c = mf.Manifold.cylinder(BARREL_END - z0, r(z0, R0), r(BARREL_END, R0), 128).translate((0, 0, z0))
    f = mf.Manifold.hull_points([(x, s * r(z, FLAT0), z) for x in (-20, 20) for s in (-1, 1) for z in (z0, BARREL_END)])
    return (c ^ f).translate((0, YC, 0))


def tab(w):
    # the root flares on both sides: a square corner there is where it would crack
    xi, xo, apex = TAB_OUT - TAB_T, TAB_OUT, HOOK_Z + HOOK
    prof = [(xi - FOOT, ROOT_Z - 1), (xo + FOOT, ROOT_Z - 1), (xo + FOOT, ROOT_Z), (xo + 0.35, ROOT_Z + 0.85),
            (xo, ROOT_Z + 2.4), (xo, HOOK_Z), (xo + HOOK, apex), (xo + HOOK, apex + 0.2),
            (xo + 0.1, TIP_Z), (xi, TIP_Z), (xi, 14.0), (PIN_X, 14.0), (PIN_X, 9.5), (xi, 9.5 - (xi - PIN_X)),
            (xi, ROOT_Z + 2.4), (xi - 0.35, ROOT_Z + 0.85), (xi - FOOT, ROOT_Z)]
    t = along_y(prof, TAB_Y - w / 2, TAB_Y + w / 2)
    # trim the corners to the socket's bore: the leaf as it stands, the hook as
    # it is while bent in to pass the ledge
    leaf = mf.Manifold.cylinder(60, R0 + TAPER * 10, R0 - TAPER * 50, 128).translate((0, YC, WALL_Z - 10))
    hook = mf.Manifold.cylinder(20, 11.9, 11.9, 128).translate((HOOK + 0.1, YC, HOOK_Z))
    return t ^ (leaf.trim_by_plane((0, 0, -1), -HOOK_Z) + hook)


def floor_z(y):
    return CEIL - EXTRA + SLOPE * (y - 20)


def pin_shape(gx, gy, y_end, z_end):
    """The pin's shaft and its tongue, which lies in the slot's groove."""
    y0, y1 = YC - PIN_Y - gy, YC + PIN_Y + gy
    lo, hi = 0.1, 0.1 + TONGUE_T
    prof = [(y0, floor_z(y0) + lo), (y_end, floor_z(y_end) + lo), (y_end, floor_z(y_end) + hi),
            (y1 + 1.5, floor_z(y1 + 1.5) + hi), (y1, floor_z(y1) + hi + 1.5), (y1, z_end), (y0, z_end)]
    return side(prof, -PIN_X - gx, PIN_X + gx)


def snap(w=TAB_W):
    """The barrel with its two sprung tabs."""
    b = barrel() - box(-20, 20, TAB_Y - w / 2 - TAB_GAP, TAB_Y + w / 2 + TAB_GAP, ROOT_Z, 40)
    return b + tab(w) + tab(w).mirror((1, 0, 0))


def clip():
    c = plate() + snap()
    y0, y1 = YC - PIN_Y - 0.2, YC + PIN_Y + 0.2
    zr = floor_z(y1) + GROOVE
    room = side([(y0, zr - 3), (y1 + 2.5, zr - 3), (y1 + 2.5, zr + 0.05), (y1, zr + 2.55), (y1, -5),
                 (y0, -5)], -PIN_X - 0.2, PIN_X + 0.2)
    return c - slot() - room


def pin():
    p = pin_shape(0.08, 0, Y_TOP + 9, PIN_END)
    # lead-in at the tip, and a bump to grip at the tongue's end, on the printer's
    # side so the arm's base slides past
    x, z = PIN_X + 0.08, PIN_END
    lead = along_y([(-x, -40), (x, -40), (x, z - 1.5), (x - 1.5, z), (-x + 1.5, z), (-x, z - 1.5)], -10, 70)
    ye = Y_TOP + 9
    z1 = floor_z(ye) + 0.1 + TONGUE_T
    grip = side([(ye - 2.5, z1 - 1), (ye - 2.5, z1 + 1.5), (ye, z1 + 1.5), (ye, z1 - 1)], -x, x)
    # notch under its bottom edge, where the groove is open, for a screwdriver:
    # lifting only the tongue tilts the pin and it jams
    y0 = YC - PIN_Y
    zn = floor_z(y0) + 0.1 + LIP
    notch = side([(y0 - 1, zn), (y0 + 2.5, zn), (y0 + 2.5, zn + 1.2), (y0 - 1, zn + 4.7)], -x - 1, x + 1)
    return (p ^ lead) + grip - notch


def main():
    os.makedirs(OUT, exist_ok=True)
    for n, m in (("clip", clip().rotate((90 - LEAN, 0, 0))), ("clip_pin", pin().rotate((0, 90, 0)))):
        t = to_trimesh(on_bed(m)); t.export(os.path.join(OUT, n + ".stl"))
        print(f"{n:9s}", np.round(t.extents, 1), f"{m.volume() / 1000:.1f} cm3", len(m.decompose()), "piece",
              "ok" if t.is_watertight else "NOT WATERTIGHT")


if __name__ == "__main__":
    main()
