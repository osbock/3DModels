"""Test plugs for the clip: the barrel and tabs on a round flange, no slot.

Three widths of tab, marked with 1, 2 or 3 notches in the flange, to find the
one that stops the clip turning in the U1's socket. clip_test_pin locks them.
"""
import os
import numpy as np
import manifold3d as mf
from panel_arm import box, cyl, on_bed, to_trimesh, OUT
from clip import snap, WALL_Z, YC, PIN_X, PIN_Y, ROOT_Z

WIDTHS = (14.0, 14.4, 14.8)
FLANGE = 3.0
PIN_END = 15.0


def plug(i):
    p = snap(WIDTHS[i]).translate((0, -YC, 0)) + cyl(FLANGE, 18.0, WALL_Z - FLANGE)
    p = p - box(-PIN_X - 0.2, PIN_X + 0.2, -PIN_Y - 0.2, PIN_Y + 0.2, -30, ROOT_Z + 0.01)
    for k in range(i + 1):
        x = 4 * (k - i / 2)
        p = p - box(x - 1, x + 1, 16.5, 20, -30, 0)
    return p


def pin():
    """Head down on the bed. Slightly tapered: it presses the tabs outward as it seats."""
    z0 = WALL_Z - FLANGE
    def slab(hx, hy, z):
        return [(sx * hx, sy * hy, z) for sx in (-1, 1) for sy in (-1, 1)]
    shaft = mf.Manifold.hull_points(slab(PIN_X + 0.15, PIN_Y, z0) + slab(PIN_X + 0.05, PIN_Y, 12.5) +
                                    slab(PIN_X - 1.5, PIN_Y - 1, PIN_END))
    head = box(-9, 9, -6, 6, z0 - 5.0, z0)
    grip = box(-10, 10, 4.8, 7, z0 - 3.4, z0 - 1.6) + box(-10, 10, -7, -4.8, z0 - 3.4, z0 - 1.6)
    return shaft + (head - grip)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    parts = {f"clip_test_{i + 1}": plug(i) for i in range(len(WIDTHS))}
    parts["clip_test_pin"] = pin()
    for n, m in parts.items():
        t = to_trimesh(on_bed(m)); t.export(os.path.join(OUT, n + ".stl"))
        print(n, np.round(t.extents, 1), len(m.decompose()), "piece", "ok" if t.is_watertight else "NOT WATERTIGHT")
