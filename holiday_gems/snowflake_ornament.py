"""Tree-size snowflake ornament: six beaded arms alternating with six needle arms.

Flat back, faceted front, prints face up without supports.  The beaded arms
carry three pairs of branches strung with faceted beads and end in a round
gem; the needle arms carry three pairs of plain spines and end in an open
diamond.  A hexagonal frame ties all twelve to the hub.  The gem at the top
has a hole for a hook or thread.

Usage (from this folder):
    ../millipod/python/.venv/bin/python snowflake_ornament.py             # 100 mm
    ../millipod/python/.venv/bin/python snowflake_ornament.py --size 80   # mm
    ../millipod/python/.venv/bin/python snowflake_ornament.py --frame v   # V-sided frame

--size scales the outline, bars and beads; the hole and the heights stay put.
--frame v bends each side of the hexagon into a V pointing at the hub, so the
frame becomes a six-pointed star.
Writes out/snowflake_ornament.stl and .png (snowflake_ornament_v with --frame v;
other sizes add the size, e.g. snowflake_ornament_70mm).
"""
import argparse
import math
import os

import numpy as np
import manifold3d as mf
from shapely.affinity import scale
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ornaments import ngon, stacked
from snowflakes import render
from trees import to_trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

SIZE = 100.0           # tip to tip along the hanging axis, mm
WALL = 1.4             # vertical walls, mm
BAR_TOP = 2.6          # ridge of the bars, mm
BEAD_TOP = 3.0         # flat top of the beads, mm
GEM_TOP = 3.4          # tip gems and hub, mm
HOLE_R = 1.5           # hanging hole radius, mm
GEM_R = 4.2            # tip gem radius, mm
MIN_GAP = 0.8          # gaps narrower than this may close up, mm

# drawn at SIZE: (distance from centre, length) of each pair of branches
BEADED = [(22.0, 14.0), (30.0, 11.5), (37.5, 7.5)]    # at 60 degrees
NEEDLES = [(18.5, 5.0), (24.5, 5.5), (30.5, 7.0)]   # at 45 degrees
FRAME_R = 17.0         # hexagon frame, corners on the beaded arms
V_R = 11.5             # --frame v: how far out the point of each V sits


def polar(r, deg):
    return np.array([r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))])


class Flake:
    """Collects solids and their footprints."""

    def __init__(self):
        self.solids, self.fps = [], []

    def bar(self, a, b, w, top=BAR_TOP):
        a, b = np.asarray(a, float), np.asarray(b, float)
        line = LineString([a, b])
        out = list(line.buffer(w / 2, resolution=2).exterior.coords)[:-1]
        tbl = list(line.buffer(0.25, resolution=1).exterior.coords)[:-1]
        self.solids.append(stacked([(out, 0.0), (out, WALL), (tbl, top)]))
        self.fps.append(Polygon(out))

    def bead(self, c, r, top=BEAD_TOP, n=10):
        out, tbl = ngon(n, r, 0, c), ngon(n, r * 0.5, 180 / n, c)
        self.solids.append(stacked([(out, 0.0), (out, WALL), (tbl, top)]))
        self.fps.append(Polygon(out))

    def beaded_arm(self, deg):
        self.bar(polar(0, deg), polar(SIZE / 2 - GEM_R, deg), 3.6, 2.9)
        self.bead(polar(SIZE / 2 - GEM_R, deg), GEM_R, GEM_TOP, 12)
        for r, length in BEADED:
            for s in (-1, 1):
                a, d = polar(r, deg), polar(1, deg + 60 * s)
                self.bar(a, a + d * length, 2.2)
                n = max(2, round((length - 2.6) / 3.3))
                for i in range(n):            # beads grow towards the end
                    t = length - 3.3 * (n - 1 - i)
                    self.bead(a + d * t, 1.7 + 0.5 * (i + 1) / n)

    def needle_arm(self, deg, start):
        self.bar(polar(start, deg), polar(35, deg), 3.0)
        for r, length in NEEDLES:
            for s in (-1, 1):
                a = polar(r, deg)
                self.bar(a, a + polar(length, deg + 45 * s), 2.0)
        side = [polar(35, deg), None, polar(45, deg)]
        for s in (-1, 1):                     # open diamond
            m = polar(39.5, deg) + polar(4.0, deg + 90 * s)
            self.bar(side[0], m, 2.0)
            self.bar(m, side[2], 2.0)
        self.bar(side[2], polar(48.5, deg), 2.0)


def build(size, frame="hex"):
    k = size / SIZE                           # drawn at SIZE, scaled at the end
    mid = V_R if frame == "v" else FRAME_R * math.cos(math.pi / 6)
    f = Flake()
    f.solids.append(stacked([(ngon(12, 8), 0.0), (ngon(12, 8), WALL),
                             (ngon(6, 4.6), GEM_TOP)]))
    f.fps.append(Polygon(ngon(12, 8)))
    for i in range(6):
        deg = 90 + 60 * i                     # a beaded arm points up
        f.beaded_arm(deg)
        f.needle_arm(deg + 30, mid)
        for a in (deg, deg + 60):             # half a side each, meeting at mid
            f.bar(polar(FRAME_R, a), polar(mid, deg + 30), 3.2)
    c = polar((SIZE / 2 - GEM_R) * k, 90)
    hole = mf.Manifold.cylinder(10, HOLE_R, HOLE_R, 32).translate([c[0], c[1], -1])
    solid = mf.Manifold.batch_boolean(f.solids, mf.OpType.Add).scale([k, k, 1]) - hole
    fp = scale(unary_union(f.fps), k, k, origin=(0, 0)).difference(Point(c).buffer(HOLE_R))
    return solid, fp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=float, default=SIZE, help="tip to tip, mm")
    ap.add_argument("--frame", choices=("hex", "v"), default="hex",
                    help="straight or V-shaped sides on the centre hexagon")
    args = ap.parse_args()
    name = "snowflake_ornament" + ("_v" if args.frame == "v" else "")
    if args.size != SIZE:
        name += f"_{args.size:g}mm"
    os.makedirs(OUT, exist_ok=True)
    solid, fp = build(args.size, args.frame)
    g = MIN_GAP / 2
    filled = fp.buffer(g).buffer(-g).difference(fp)
    notch = max((p.area for p in getattr(filled, "geoms", [filled])), default=0)
    thin = fp.difference(fp.buffer(-0.6).buffer(0.62))
    mesh = to_trimesh(solid)
    mesh.apply_translation([-mesh.bounds[0][0], -mesh.bounds[0][1], 0])
    ex = mesh.extents
    print(f"{name} {ex[0]:.1f} x {ex[1]:.1f} x {ex[2]:.1f} mm  "
          f"watertight={mesh.is_watertight}  pieces={len(solid.decompose())}  "
          f"vol={mesh.volume:.0f} mm3  worst notch={notch:.2f} mm2  "
          f"under 1.2 mm wide={thin.area:.2f} mm2")
    mesh.export(os.path.join(OUT, name + ".stl"))
    render(mesh, os.path.join(OUT, name + ".png"),
           f"{name.replace('_', ' ')}  {ex[0]:.0f} x {ex[1]:.0f} x {ex[2]:.1f} mm")


if __name__ == "__main__":
    main()
