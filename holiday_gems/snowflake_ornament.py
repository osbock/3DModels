"""Tree-size snowflake ornaments in three designs, flat back, faceted front.

  beaded  six beaded arms alternating with six needle arms around a hexagon
          (--frame v bends its sides into Vs, making a six-pointed star)
  lace    six ribbed leaves joined by two rings of pointed arches, with drops
  fern    six fern arms with twigs on every branch, small spears in between

All print face up without supports.  The gem at the top has a hole for a hook
or thread.

Usage (from this folder):
    ../millipod/python/.venv/bin/python snowflake_ornament.py                 # beaded, 100 mm
    ../millipod/python/.venv/bin/python snowflake_ornament.py --design lace
    ../millipod/python/.venv/bin/python snowflake_ornament.py --size 80       # mm
    ../millipod/python/.venv/bin/python snowflake_ornament.py --frame v       # V-sided frame

--size scales the outline, bars and beads; the hole and the heights stay put,
and no bar goes under 1.25 mm.
Writes out/snowflake_ornament[_DESIGN][_v][_SIZEmm].stl and .png.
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
MIN_BAR = 1.25         # bars never print thinner than this, mm (small sizes)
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

    def __init__(self, k=1.0):
        self.k = k                            # printed size / drawn size
        self.solids, self.fps = [], []

    def bar(self, a, b, w, top=BAR_TOP):
        a, b = np.asarray(a, float), np.asarray(b, float)
        w = max(w, MIN_BAR / self.k)
        line = LineString([a, b])
        out = list(line.buffer(w / 2, resolution=2).exterior.coords)[:-1]
        tbl = list(line.buffer(0.25, resolution=1).exterior.coords)[:-1]
        self.solids.append(stacked([(out, 0.0), (out, WALL), (tbl, top)]))
        self.fps.append(Polygon(out))

    def bead(self, c, r, top=BEAD_TOP, n=10):
        out, tbl = ngon(n, r, 0, c), ngon(n, r * 0.5, 180 / n, c)
        self.solids.append(stacked([(out, 0.0), (out, WALL), (tbl, top)]))
        self.fps.append(Polygon(out))

    def path(self, pts, w, top=BAR_TOP):
        for a, b in zip(pts, pts[1:]):
            self.bar(a, b, w, top)

    def gem(self, deg, r0, r1, half, wide=0.4, top=BEAD_TOP):
        """Faceted kite from r0 to r1 along an arm, widest at `wide` of its length."""
        def kite(f):
            m = r0 + wide * (r1 - r0)
            pts = [(m + f * (r0 - m), 0), (m, -f * half), (m + f * (r1 - m), 0), (m, f * half)]
            return [tuple(polar(x, deg) + polar(y, deg + 90)) for x, y in pts]
        self.solids.append(stacked([(kite(1), 0.0), (kite(1), WALL), (kite(0.4), top)]))
        self.fps.append(Polygon(kite(1)))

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


def beaded(f, frame="hex"):
    mid = V_R if frame == "v" else FRAME_R * math.cos(math.pi / 6)
    f.solids.append(stacked([(ngon(12, 8), 0.0), (ngon(12, 8), WALL),
                             (ngon(6, 4.6), GEM_TOP)]))
    f.fps.append(Polygon(ngon(12, 8)))
    for i in range(6):
        deg = 90 + 60 * i                     # a beaded arm points up
        f.beaded_arm(deg)
        f.needle_arm(deg + 30, mid)
        for a in (deg, deg + 60):             # half a side each, meeting at mid
            f.bar(polar(FRAME_R, a), polar(mid, deg + 30), 3.2)


def at(deg, x, y):
    """Point x along an arm and y to its left."""
    return polar(x, deg) + polar(y, deg + 90)


def lace(f):
    """Six ribbed leaves joined by two rings of pointed arches, like cut lace."""
    f.bead((0, 0), 4.0, GEM_TOP, 12)
    for i in range(6):
        deg = 90 + 60 * i
        f.bar(polar(0, deg), polar(SIZE / 2 - GEM_R, deg), 2.8, 2.9)
        f.gem(deg + 30, 2.5, 12.5, 2.5)       # flower in the middle
        # leaf: two bowed sides around the arm, with ribs
        def side(t):
            return 8.0 * math.sin(math.pi * t ** 0.85) ** 0.9
        for s in (-1, 1):
            f.path([at(deg, 17 + 25 * t, s * side(t)) for t in np.linspace(0, 1, 11)], 2.0)
            for x in (22.0, 26.5, 31.0):      # each rib runs out to the leaf's edge
                y = next(y for y in np.arange(1, 9, 0.05)
                         if y >= side((x + 0.7 * y - 17) / 25))
                f.bar(at(deg, x, 0), at(deg, x + 0.7 * y, s * y), 1.6)
            # inner arch up to the point between two arms, outer arch leaf to leaf
            m = deg + 30 * s
            f.path([polar(15.0, deg), at(m, 16.0, -s * 4.2), polar(20.5, m)], 2.2)
            f.path([at(deg, 28.5, s * 8.0), at(m, 31.0, -s * 4.2), polar(36.5, m)], 2.0)
            # trefoil at the tip
            f.bar(at(deg, 40.0, 0), at(deg, 43.5, s * 4.6), 1.8)
            f.bead(at(deg, 43.5, s * 4.6), 2.1)
        f.bead(polar(SIZE / 2 - GEM_R, deg), GEM_R, GEM_TOP, 12)
        m = deg + 30
        f.bar(polar(11, m), polar(24, m), 1.8)
        f.gem(m, 21.0, 31.5, 2.4, 0.6)        # drop hanging in the outer arch
        f.gem(m, 35.0, 45.0, 2.8, 0.45, GEM_TOP)
        for s in (-1, 1):
            f.bar(polar(36.5, m), at(m, 39.5, s * 4.6), 1.8)
            f.bead(at(m, 39.5, s * 4.6), 1.7)


FERN = [(19.0, 11.0), (26.5, 14.0), (34.0, 10.0), (40.5, 5.5)]   # (from centre, length)


def fern(f):
    """Six fern arms, every branch with its own twigs, around nested hexagons."""
    f.bead((0, 0), 4.4, GEM_TOP, 6)
    for i in range(6):
        deg = 90 + 60 * i
        f.bar(polar(0, deg), polar(SIZE / 2 - GEM_R, deg), 3.0, 2.9)
        f.bar(polar(8.5, deg), polar(8.5, deg + 60), 2.0)
        f.bar(polar(15.0, deg), polar(15.0, deg + 60), 2.6)
        f.gem(deg + 30, 11.5, 24.5, 3.0, 0.45, GEM_TOP)
        for r, length in FERN:
            for s in (-1, 1):
                a, u = polar(r, deg), polar(1, deg + 60 * s)
                f.bar(a, a + u * length, 2.0)
                # twigs on the two sides are staggered so they mesh with the
                # next branch's instead of meeting them head on
                for t0, turn in ((5.0, 0), (3.4, 120 * s)):
                    for t in np.arange(t0, length - 1.5, 4.2):
                        b = a + u * t
                        f.bar(b, b + polar(min(3.0, length - t + 0.4), deg + turn), 1.5)
        m = deg + 30                          # a small spear between the arms
        f.bar(polar(20, m), polar(39, m), 1.8)
        for r, length in ((29.5, 3.6), (33.5, 4.6)):
            for s in (-1, 1):
                f.bar(polar(r, m), polar(r, m) + polar(length, m + 50 * s), 1.5)
        f.gem(m, 36.0, 45.5, 2.6, 0.45, GEM_TOP)
        # a hexagon needs a little more at small sizes to keep a wall round the hole
        f.bead(polar(SIZE / 2 - GEM_R, deg), max(GEM_R, 3.3 / f.k), GEM_TOP, 6)


DESIGNS = {"beaded": beaded, "lace": lace, "fern": fern}


def build(size, design="beaded", frame="hex"):
    k = size / SIZE                           # drawn at SIZE, scaled at the end
    f = Flake(k)
    DESIGNS[design](f, frame) if design == "beaded" else DESIGNS[design](f)
    c = polar((SIZE / 2 - GEM_R) * k, 90)     # every design has a gem here
    hole = mf.Manifold.cylinder(10, HOLE_R, HOLE_R, 32).translate([c[0], c[1], -1])
    solid = mf.Manifold.batch_boolean(f.solids, mf.OpType.Add).scale([k, k, 1]) - hole
    fp = scale(unary_union(f.fps), k, k, origin=(0, 0)).difference(Point(c).buffer(HOLE_R))
    return solid, fp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=float, default=SIZE, help="tip to tip, mm")
    ap.add_argument("--design", choices=list(DESIGNS), default="beaded")
    ap.add_argument("--frame", choices=("hex", "v"), default="hex",
                    help="beaded: straight or V-shaped sides on the centre hexagon")
    args = ap.parse_args()
    if args.frame == "v" and args.design != "beaded":
        ap.error("--frame v is only for the beaded design")
    name = "snowflake_ornament" + ("" if args.design == "beaded" else f"_{args.design}")
    if args.frame == "v":
        name += "_v"
    if args.size != SIZE:
        name += f"_{args.size:g}mm"
    os.makedirs(OUT, exist_ok=True)
    solid, fp = build(args.size, args.design, args.frame)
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
