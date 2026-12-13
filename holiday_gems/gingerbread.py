"""Faceted gingerbread-man gem: brown cookie, white icing features.

The cookie is built from convex faceted pieces (head, torso, arms, legs),
each with short vertical walls and facets rising to a flat table at
BROWN_TOP.  The icing (eyes, smile, three buttons, squiggles at the wrists
and ankles) is vertical prisms from the bed up to ICING_TOP with a small
chamfer, so it stands proud of the cookie everywhere.

Two ways to get the colours:

  gem (default)  one body, one colour change by height.  Everything at or
                 below BROWN_TOP is brown; the icing rises on vertical walls
                 to at least the change layer, so all top surfaces above it
                 are white.  Writes out/gingerbread.stl and .png and prints
                 the change layer for the U1 profile.
  --earring      brown and white all the way through, as one OrcaSlicer 3MF
                 object with two parts (--tools BROWN,WHITE), the icing cut
                 out of the cookie and filling the cuts.  Adds the hanging
                 ring on top of the head and is thinner (EARRING_Z) to keep
                 it light.  Writes out/gingerbread_earring.3mf and .png.

Usage (from this folder):
    ../millipod/python/.venv/bin/python gingerbread.py               # gem, 38 mm tall
    ../millipod/python/.venv/bin/python gingerbread.py --earring     # 3MF, 38 mm with ring
    ../millipod/python/.venv/bin/python gingerbread.py --size 36     # cookie height, mm
"""
import argparse
import math
import os

import numpy as np
import manifold3d as mf
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union

from snowflakes import render
from trees import to_trimesh
from ornaments import ngon, stacked
from santa import write_3mf, ring

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

BASE_H = 38.0          # drawn cookie height, mm
GEM_SIZE = 38.0        # default gem height (cookie only)
EARRING_SIZE = 34.0    # default earring cookie height; the ring adds ~4 mm
WALL = 0.9             # vertical walls of the cookie, mm
BROWN_TOP = 3.0        # cookie table height, mm
ICING_WALL = 3.5       # icing is vertical up to here, mm (above the change)
ICING_TOP = 3.9        # icing top, mm
EARRING_Z = 0.7        # earring heights are scaled by this (lighter)
LINE = 1.0             # icing line width, mm
FIRST_LAYER, LAYER = 0.25, 0.2   # U1 profile; used to report the change layer

# drawn at BASE_H: y = 0 at the feet, head on top
HEAD_C, HEAD_R = (0.0, 30.6), 7.3
TORSO = [(-6.4, 24.0), (6.4, 24.0), (7.4, 9.6), (-7.4, 9.6)]
ARMS = [((5.0, 21.0), (14.6, 17.2), 6.4)]       # shoulder, hand, width (mirrored)
LEGS = [((4.0, 10.6), (8.4, 3.4), 7.0)]         # hip, foot, width (mirrored)
BUTTONS = (21.2, 17.0, 12.8)                    # button heights on the torso


def mirror(parts):
    return parts + [((-a[0], a[1]), (-b[0], b[1]), w) for a, b, w in parts]


def capsule(a, b, w, n=8):
    """Outline of a bar from a to b with octagonal (gem-cut) ends."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ang = math.degrees(math.atan2(*(b - a)[::-1]))
    pts = ngon(n, w / 2, ang + 180 / n, a) + ngon(n, w / 2, ang + 180 / n, b)
    return list(Polygon(pts).convex_hull.exterior.coords)[:-1]


def limb(a, b, w, top):
    """Convex faceted limb: walls, then facets to a narrow table along the axis."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    out = capsule(a, b, w)
    tbl = capsule(a, b, w * 0.42, 6)
    pts = ([(x, y, z) for x, y in out for z in (0.0, WALL)]
           + [(x, y, top) for x, y in tbl])
    return mf.Manifold.hull_points(np.array(pts, float))


def table_piece(outline, inset, top):
    """Convex piece: walls, then facets in to a flat table inset by `inset`."""
    tbl = list(Polygon(outline).buffer(-inset, join_style=2).exterior.coords)[:-1]
    return stacked([(outline, 0.0), (outline, WALL), (tbl, top)])


def cookie(top):
    head = stacked([(ngon(16, HEAD_R, 11.25, HEAD_C), 0.0),
                    (ngon(16, HEAD_R, 11.25, HEAD_C), WALL),
                    (ngon(8, HEAD_R * 0.62, 22.5, HEAD_C), top)])
    pieces = [head, table_piece(TORSO, 3.0, top)]
    pieces += [limb(a, b, w, top) for a, b, w in mirror(ARMS) + mirror(LEGS)]
    fp = [Polygon(ngon(16, HEAD_R, 11.25, HEAD_C)), Polygon(TORSO)] + [
        Polygon(capsule(a, b, w)) for a, b, w in mirror(ARMS) + mirror(LEGS)]
    return mf.Manifold.batch_boolean(pieces, mf.OpType.Add), unary_union(fp)


def zigzag_across(a, b, w, at, peaks=2):
    """Icing squiggle across the limb a->b at fraction `at` of its length."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.hypot(*(b - a))
    n = np.array([-d[1], d[0]])
    c = a + (b - a) * at
    half = w / 2 - 0.9
    k = 2 * peaks
    pts = [c + n * (-half + 2 * half * i / k) + d * (0.7 if i % 2 else -0.7)
           for i in range(k + 1)]
    return LineString(pts).buffer(LINE / 2, resolution=6, join_style=1)


def icing_shapes():
    hx, hy = HEAD_C
    f = HEAD_R / 8.4                    # face drawn for an 8.4 mm head
    eyes = [Point(hx + s * 2.9 * f, hy + 1.6 * f).buffer(1.05, resolution=8) for s in (-1, 1)]
    arc = [(hx + 3.6 * f * math.cos(math.radians(t)),
            hy - 0.6 * f + 3.6 * f * math.sin(math.radians(t)))
           for t in np.linspace(215, 325, 12)]
    smile = [LineString(arc).buffer(LINE / 2, resolution=6)]
    buttons = [Point(0, y).buffer(1.25, resolution=8) for y in BUTTONS]
    squig = [zigzag_across(a, b, w, 0.78) for a, b, w in mirror(ARMS) + mirror(LEGS)]
    return eyes + smile + buttons + squig


def icing(k, zk=1.0, from_z=0.0):
    """Icing prisms with a 0.4 mm chamfer (scaled in x/y by k)."""
    parts = []
    for s in icing_shapes():
        p = [(x * k, y * k) for x, y in s.exterior.coords[:-1]]
        inner = Polygon(p).buffer(-0.3)
        q = list(inner.exterior.coords)[:-1] if not inner.is_empty else p
        if Polygon(p).convex_hull.area - Polygon(p).area > 0.05:
            # concave (smile, squiggles): no hull; plain prism, no chamfer
            parts.append(prism(Polygon(p), from_z, ICING_TOP * zk))
        else:
            parts.append(stacked([(p, from_z), (p, ICING_WALL * zk), (q, ICING_TOP * zk)]))
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def prism(poly, z0, z1):
    from shapely.geometry.polygon import orient
    p = orient(poly, 1.0)
    cs = mf.CrossSection([list(p.exterior.coords)[:-1]])
    return mf.Manifold.extrude(cs, z1 - z0).translate([0, 0, z0])


def change_layer():
    n, top = 1, FIRST_LAYER
    while top - LAYER < BROWN_TOP + 1e-6 or top <= BROWN_TOP:
        n, top = n + 1, top + LAYER
    return n, round(top, 2)


def main_gem(args):
    k = args.size / BASE_H
    body, fp = cookie(BROWN_TOP)
    solid = body.scale([k, k, 1.0]) + icing(k)
    mesh = to_trimesh(solid)
    mesh.apply_translation([-mesh.bounds[0][0], -mesh.bounds[0][1], 0])
    n, z = change_layer()
    assert z <= ICING_WALL, "icing walls must reach the change layer"
    ex = mesh.extents
    print(f"gingerbread {ex[0]:5.1f} x {ex[1]:5.1f} x {ex[2]:4.1f} mm  "
          f"watertight={mesh.is_watertight}  vol={mesh.volume:5.0f} mm3")
    print(f"brown up to {BROWN_TOP} mm; change to white at layer {n} (Z = {z} mm) "
          f"for a {FIRST_LAYER} mm first layer and {LAYER} mm layers")
    mesh.export(os.path.join(OUT, "gingerbread.stl"))
    zc = mesh.triangles_center[:, 2]
    up = mesh.face_normals[:, 2] > 0.05
    white = (zc > BROWN_TOP + 0.05) | (up & (zc > BROWN_TOP))
    face_rgb = np.where(white[:, None], [0.96, 0.96, 0.94], [0.55, 0.32, 0.14])
    render(mesh, os.path.join(OUT, "gingerbread.png"),
           f"gingerbread gem  {ex[0]:.1f} x {ex[1]:.1f} x {ex[2]:.1f} mm  (white from Z {z})",
           face_rgb=face_rgb)


def main_earring(args):
    brown_tool, white_tool = (int(t) for t in args.tools.split(","))
    k = args.size / BASE_H
    body, _ = cookie(BROWN_TOP * EARRING_Z)
    white = icing(k, EARRING_Z, 0.0)
    brown = body.scale([k, k, 1.0])
    top = (HEAD_C[1] + HEAD_R) * k
    brown = brown + ring(0.0, top)[0]
    brown = brown - icing(k, EARRING_Z * 1.5, -1.0)   # cutter: taller than the icing
    print(f"overlap {(brown ^ white).volume():.4f} mm3 (should be 0)")
    bm, wm = to_trimesh(brown), to_trimesh(white)
    lo = np.minimum(bm.bounds[0], wm.bounds[0])
    for m in (bm, wm):
        m.apply_translation([-lo[0], -lo[1], 0])
    both = bm + wm
    ex = both.extents
    print(f"gingerbread_earring {ex[0]:5.1f} x {ex[1]:5.1f} x {ex[2]:4.1f} mm  "
          f"brown: watertight={bm.is_watertight} vol={bm.volume:4.0f} mm3, "
          f"white: watertight={wm.is_watertight} vol={wm.volume:4.0f} mm3")
    write_3mf(os.path.join(OUT, "gingerbread_earring.3mf"),
              [(bm, "brown cookie", brown_tool), (wm, "white icing", white_tool)],
              "gingerbread_earring")
    face_rgb = np.r_[np.tile([0.55, 0.32, 0.14], (len(bm.faces), 1)),
                     np.tile([0.96, 0.96, 0.94], (len(wm.faces), 1))]
    render(both, os.path.join(OUT, "gingerbread_earring.png"),
           f"gingerbread earring  {ex[0]:.1f} x {ex[1]:.1f} x {ex[2]:.1f} mm  "
           f"(brown tool {brown_tool}, white tool {white_tool})", face_rgb=face_rgb)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=float, help="cookie height, mm "
                    f"(default {GEM_SIZE:g} gem, {EARRING_SIZE:g} earring)")
    ap.add_argument("--earring", action="store_true",
                    help="through-colour 3MF with a hanging ring")
    ap.add_argument("--tools", default="1,2", help="filaments for brown,white (--earring)")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if args.size is None:
        args.size = EARRING_SIZE if args.earring else GEM_SIZE
    (main_earring if args.earring else main_gem)(args)


if __name__ == "__main__":
    main()
