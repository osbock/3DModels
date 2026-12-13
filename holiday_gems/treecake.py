"""Snack-cake Christmas tree earring: white iced tree, red zigzag drizzle and
green sprinkles, three colours all the way through.

The earring is one thin slab (a rounded triangle with a chamfered top edge
and a hanging ring at the tip).  The red drizzle and green sprinkles are
vertical prisms cut out of it, so every colour runs from the bed to the top
and the three bodies meet side by side: no supports, no layer changes.

Usage (from this folder):
    ../millipod/python/.venv/bin/python treecake.py
    ../millipod/python/.venv/bin/python treecake.py --height 30    # overall, mm
    ../millipod/python/.venv/bin/python treecake.py --tools 2,3,4  # white,red,green

Writes out/treecake_earring.3mf (one OrcaSlicer object, three parts set to
filaments) and out/treecake_earring.png (preview).
"""
import argparse
import math
import os
import random

import numpy as np
import manifold3d as mf
from shapely.geometry import Polygon, LineString
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from snowflakes import render
from trees import to_trimesh
from santa import write_3mf, RING_R, HOLE_R, RING_Z, RING_BEVEL
from ornaments import ngon, stacked

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

HEIGHT = 30.0          # overall, ring included, mm
THICK = 2.4            # slab thickness, mm
CHAMFER = 0.4          # bevel round the top edge, mm
CORNER = 1.6           # corner rounding of the tree, mm
ASPECT = 0.80          # tree base width / tree height
STRIPES = 5            # rows of red drizzle
STRIPE_W = 1.2         # drizzle width, mm (3 nozzle widths)
PEAKS = 3.5            # zigzag periods across the widest row
SPRINKLE = (1.7, 0.9)  # sprinkle length, width, mm
SPRINKLE_GAP = 0.45    # clearance from drizzle, edge and each other, mm
SEED = 7


def tree_outline(h):
    """Rounded triangle, base on y=0, tip at y=h (after rounding)."""
    w = ASPECT * h
    tri = Polygon([(-w / 2, 0), (w / 2, 0), (0, h)])
    r = CORNER
    return tri.buffer(-r, join_style=2).buffer(r, resolution=12)


def section(p):
    """shapely polygon -> manifold CrossSection (counter-clockwise outer)."""
    p = orient(p, 1.0)
    return mf.CrossSection([list(p.exterior.coords)[:-1]]
                           + [list(i.coords)[:-1] for i in p.interiors])


def slab(poly):
    """Prism of poly with its top edge chamfered."""
    body = mf.Manifold.extrude(section(poly), THICK - CHAMFER)
    inner = poly.buffer(-CHAMFER, join_style=1, resolution=12)
    # chamfer as a loft between two outlines: hull works since both are convex
    top = stacked([(list(poly.exterior.coords)[:-1], THICK - CHAMFER - 0.01),
                   (list(inner.exterior.coords)[:-1], THICK)])
    return body + top


def ring_at(tip_y):
    """The Santa cap's ring, its foot sunk 1.2 mm into the rounded tip."""
    py = tip_y - 1.2
    cy = tip_y + HOLE_R + 0.6          # hole edge 0.6 mm clear of the tip
    foot = [(-1.4, py - 1.0), (1.4, py - 1.0)]
    b = RING_BEVEL
    pts = ([(x, y, z) for x, y in ngon(16, RING_R, 0, (0, cy)) + foot
            for z in (0.0, RING_Z - b)]
           + [(x, y, RING_Z) for x, y in ngon(16, RING_R - b, 0, (0, cy))]
           + [(x, y, RING_Z) for x, y in foot])
    tab = mf.Manifold.hull_points(np.array(pts, float))
    hole = stacked([(ngon(24, HOLE_R, 0, (0, cy)), -1.0),
                    (ngon(24, HOLE_R, 0, (0, cy)), 5.0)])
    return tab, hole, cy + RING_R


def drizzle(outline, h):
    """Zigzag red lines across the tree, clipped to the outline."""
    x0, _, x1, _ = outline.bounds
    span = x1 - x0
    lines = []
    for i in range(STRIPES):
        y = h * (0.13 + 0.75 * i / (STRIPES - 1))
        half = (x1 - x0) / 2 * (1 - y / h) + 1.0   # half-width at this height
        amp = 1.1
        period = span / PEAKS
        n = max(2, int(round(2 * half / (period / 2))))
        xs = np.linspace(-half - 0.5, half + 0.5, n + 1)
        pts = [(x, y + (amp if k % 2 else -amp) - 0.4 * x / max(half, 1))
               for k, x in enumerate(xs)]
        lines.append(LineString(pts).buffer(STRIPE_W / 2, join_style=2, mitre_limit=2.0))
    red = unary_union(lines).intersection(outline)
    return red


def sprinkles(outline, red, h):
    """Little capsules scattered on the white, clear of red, edge and ring."""
    rnd = random.Random(SEED)
    keep_in = outline.buffer(-(CHAMFER + SPRINKLE_GAP + 0.2))
    keep_out = red.buffer(SPRINKLE_GAP)
    L, W = SPRINKLE
    placed = []
    tries = 0
    while tries < 6000:
        tries += 1
        x0, y0, x1, y1 = keep_in.bounds
        c = (rnd.uniform(x0, x1), rnd.uniform(y0, min(y1, h - 3.5)))
        a = rnd.uniform(0, math.pi)
        dx, dy = (L - W) / 2 * math.cos(a), (L - W) / 2 * math.sin(a)
        s = LineString([(c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy)]).buffer(W / 2, resolution=6)
        if not keep_in.contains(s) or s.intersects(keep_out):
            continue
        if any(s.distance(p) < SPRINKLE_GAP + 0.6 for p in placed):
            continue
        placed.append(s)
    return unary_union(placed), len(placed)


def prism(geom):
    polys = getattr(geom, "geoms", [geom])
    parts = [mf.Manifold.extrude(section(p), THICK + 2.0).translate([0, 0, -1.0])
             for p in polys if not p.is_empty]
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def build(height):
    # tree height so that tree + ring comes to `height`
    h = height - 3.4
    outline = tree_outline(h)
    tip = outline.bounds[3]
    tab, hole, top = ring_at(tip)
    h += height - top            # one correction pass to hit the height exactly
    outline = tree_outline(h)
    tip = outline.bounds[3]
    tab, hole, top = ring_at(tip)

    whole = (slab(outline) + tab) - hole
    red_fp = drizzle(outline, h)
    green_fp, n = sprinkles(outline, red_fp, h)
    red = whole ^ prism(red_fp)
    green = whole ^ prism(green_fp)
    white = whole - prism(red_fp) - prism(green_fp)
    narrow = min((p.area for p in getattr(red_fp, "geoms", [red_fp])), default=0)
    return white, red, green, n, narrow


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--height", type=float, default=HEIGHT, help="overall height, mm")
    ap.add_argument("--tools", default="2,3,4", help="filaments for white,red,green")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    tw, tr, tg = (int(t) for t in args.tools.split(","))
    name = "treecake_earring"

    white, red, green, n, smallest = build(args.height)
    print(f"overlaps {(white ^ red).volume():.4f} {(white ^ green).volume():.4f} "
          f"{(red ^ green).volume():.4f} mm3 (should be 0); {n} sprinkles; "
          f"smallest red piece {smallest:.2f} mm2")
    ms = [to_trimesh(b) for b in (white, red, green)]
    lo = np.min([m.bounds[0] for m in ms], axis=0)
    for m in ms:
        m.apply_translation([-lo[0], -lo[1], 0])
    allm = ms[0] + ms[1] + ms[2]
    ex = allm.extents
    print(f"{name} {ex[0]:5.1f} x {ex[1]:5.1f} x {ex[2]:4.1f} mm  " + "  ".join(
        f"{c}: watertight={m.is_watertight} vol={m.volume:4.0f} mm3"
        for c, m in zip(("white", "red", "green"), ms)))
    write_3mf(os.path.join(OUT, name + ".3mf"),
              [(ms[0], "white cake", tw), (ms[1], "red drizzle", tr),
               (ms[2], "green sprinkles", tg)], name)
    face_rgb = np.r_[np.tile([0.96, 0.96, 0.94], (len(ms[0].faces), 1)),
                     np.tile([0.85, 0.12, 0.12], (len(ms[1].faces), 1)),
                     np.tile([0.15, 0.6, 0.2], (len(ms[2].faces), 1))]
    render(allm, os.path.join(OUT, name + ".png"),
           f"tree cake earring  {ex[0]:.1f} x {ex[1]:.1f} x {ex[2]:.1f} mm  "
           f"(white {tw}, red {tr}, green {tg})", face_rgb=face_rgb)


if __name__ == "__main__":
    main()
