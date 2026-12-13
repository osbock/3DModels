"""Snack-cake Christmas tree earring: tiered white iced tree, wavy red drizzle and
green sprinkles, three colours all the way through.

The earring is one thin slab (a tiered tree with a trunk stub, a chamfered top edge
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
from shapely import affinity

from snowflakes import render
from trees import to_trimesh
from santa import write_3mf, RING_R, HOLE_R, RING_Z, RING_BEVEL
from ornaments import ngon, stacked

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

HEIGHT = 30.0          # overall, ring included, mm
THICK = 2.4            # slab thickness, mm
CHAMFER = 0.4          # bevel round the top edge, mm
ROUND_OUT = 1.0        # rounding of the tier tips and the top, mm
ROUND_IN = 0.6         # rounding inside the notches between tiers, mm
# right half of the outline, as fractions of the tree height (y = 0 at the
# trunk's foot): trunk, then four tiers, each tier's lower corner sticking out
# past the top of the tier below and dipping slightly, like the cake.
SIDE = [(0.13, 0.0), (0.13, 0.07),
        (0.43, 0.05), (0.245, 0.29),
        (0.36, 0.26), (0.185, 0.50),
        (0.29, 0.47), (0.125, 0.70),
        (0.22, 0.67), (0.0, 1.0)]
STRIPES = 5            # rows of red drizzle
STRIPE_W = 1.2         # drizzle width, mm (3 nozzle widths)
WAVES = 1.5            # wave periods across a row
WAVE_AMP = 0.45        # wave height, mm
STRIPE_END = 1.3       # drizzle stops this far inside the edge, mm
SPRINKLE = (1.4, 0.85)  # sprinkle length, width, mm
SPRINKLE_GAP = 0.35    # clearance from drizzle, edge and each other, mm
SEED = 7


def tree_outline(h):
    """Tiered cake-tree outline with a trunk stub, foot on y=0, tip at y=h."""
    right = [(x * h, y * h) for x, y in SIDE]
    left = [(-x, y) for x, y in reversed(right[:-1])]
    p = Polygon(right + left)
    p = p.buffer(ROUND_IN, resolution=12).buffer(-ROUND_IN, resolution=12)
    p = p.buffer(-ROUND_OUT, resolution=12).buffer(ROUND_OUT, resolution=12)
    x0, y0, x1, y1 = p.bounds
    return affinity.scale(p, 1.0, h / (y1 - y0), origin=(0, y0)).buffer(0)


def section(p):
    """shapely polygon -> manifold CrossSection (counter-clockwise outer)."""
    p = orient(p, 1.0)
    return mf.CrossSection([list(p.exterior.coords)[:-1]]
                           + [list(i.coords)[:-1] for i in p.interiors])


def slab(poly):
    """Prism of poly, its top edge chamfered in two 0.2 mm layer steps."""
    steps = 2
    dz = CHAMFER / steps
    body = mf.Manifold.extrude(section(poly), THICK - CHAMFER)
    for i in range(1, steps + 1):
        p = poly.buffer(-CHAMFER * i / steps, resolution=12)
        body += mf.Manifold.extrude(section(p), dz).translate([0, 0, THICK - CHAMFER + (i - 1) * dz])
    return body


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
    """Gently wavy red rows across the tiers, ending short of the edge with
    round ends, alternately tilted a little like hand-piped icing."""
    inner = outline.buffer(-STRIPE_END)
    x0, _, x1, _ = outline.bounds
    period = (x1 - x0) / WAVES
    lines = []
    for i in range(STRIPES):
        y = h * (0.15 + 0.62 * i / (STRIPES - 1))
        tilt = 0.06 if i % 2 else -0.06
        xs = np.linspace(x0 - 1, x1 + 1, 120)
        pts = [(x, y + WAVE_AMP * math.sin(2 * math.pi * x / period + i) + tilt * x)
               for x in xs]
        c = LineString(pts).intersection(inner)
        for seg in getattr(c, "geoms", [c]):
            if seg.length > 2.0:
                lines.append(seg.buffer(STRIPE_W / 2, resolution=8))
    return unary_union(lines)


def sprinkles(outline, red, h):
    """Little capsules scattered on the white, clear of red, edge and ring."""
    rnd = random.Random(SEED)
    keep_in = outline.buffer(-(CHAMFER + SPRINKLE_GAP + 0.2))
    keep_out = red.buffer(SPRINKLE_GAP)
    L, W = SPRINKLE
    placed = []
    tries = 0
    while tries < 20000:
        tries += 1
        x0, y0, x1, y1 = keep_in.bounds
        c = (rnd.uniform(x0, x1), rnd.uniform(y0, min(y1, h - 3.0)))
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
