"""Faceted snack-cake tree gem in swapped colours: green tree, white garland,
red sprinkles, three colours by layer.

The tree is the tree-cake earring's outline (four stepped tiers on a trunk
stub) built gem-style from convex faceted pieces: each tier and the trunk has
short vertical walls and facets rising to a flat table at GREEN_TOP, so the
tiers meet in V grooves.  The garland (the cake's wavy drizzle rows) and the
sprinkles are vertical prisms from the bed:

    green     everything up to GREEN_TOP
    white     garland, flat top at GARLAND_TOP
    red       sprinkles, vertical walls to SPRINKLE_WALL, then facets to
              SPRINKLE_TOP

So printing green, changing to white just above GREEN_TOP and to red just
above GARLAND_TOP colours every top surface right.  Only the sides of the
sprinkles show a thin white band.  No ring: this is the gem.

Usage (from this folder):
    ../millipod/python/.venv/bin/python treecake_gem.py              # 30 mm tall
    ../millipod/python/.venv/bin/python treecake_gem.py --size 26    # tree height, mm
    ../millipod/python/.venv/bin/python treecake_gem.py --parts      # thin, colours through

--parts makes a thinner version (heights scaled by THIN_Z), all green up to
THIN_COLOUR_FROM and the garland and sprinkles cut out of the tree above it, as one
OrcaSlicer 3MF object with three parts (--tools GREEN,WHITE,RED, default
4,2,3): out/treecake_gem_thin.3mf and .png.

Writes out/treecake_gem.stl and .png and prints the two change layers for
the U1 profile.
"""
import argparse
import math
import os
import random

import numpy as np
import manifold3d as mf
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union

from snowflakes import render
from trees import to_trimesh
from ornaments import stacked
from treecake import SIDE, section
from santa import write_3mf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

SIZE = 30.0            # tree height, mm
WALL = 0.9             # vertical walls of the tree, mm
GREEN_TOP = 3.0        # tree table height, mm
TABLE_IN = 2.0         # table inset from each piece's outline, mm
ROUND = 0.8            # rounding of the tier tips, mm
GARLAND_TOP = 3.45     # garland: flat top, two layers above the green
SPRINKLE_WALL = 3.65   # sprinkles: vertical up to here (above the red change)
SPRINKLE_TOP = 4.05    # sprinkles: faceted top
STRIPES = 5            # garland rows
STRIPE_W = 1.3         # garland width, mm
WAVES = 1.5            # wave periods across a row
WAVE_AMP = 0.5         # wave height, mm
STRIPE_END = 1.4       # garland stops this far inside the edge, mm
SPRINKLE = (1.7, 1.0)  # sprinkle length, width, mm
SPRINKLE_GAP = 0.4     # clearance from garland, edge and each other, mm
SEED = 7
THIN_Z = 0.6           # --parts: heights scaled by this (wall stays 0.9)
THIN_COLOUR_FROM = 1.65  # --parts: all green below this Z (a layer boundary)
FIRST_LAYER, LAYER = 0.25, 0.2   # U1 profile; used to report the change layers


def rounded(pts, r=ROUND):
    p = Polygon(pts).buffer(-r, join_style=2).buffer(r, resolution=4)
    return list(p.exterior.coords)[:-1]


def pieces(h):
    """Convex outlines (trunk, four tiers) from SIDE, at tree height h."""
    s = [(x * h, y * h) for x, y in SIDE]
    trunk = [(-s[0][0], 0.0), (s[0][0], 0.0), (s[1][0], s[1][1] + 2.0),
             (-s[1][0], s[1][1] + 2.0)]
    out = [trunk]
    for i in range(2, len(s) - 1, 2):
        (xb, yb), (xt, yt) = s[i], s[i + 1]
        if i + 1 == len(s) - 1:                    # top tier: up to the tip
            out.append([(-xb, yb), (xb, yb), (0.0, yt)])
        else:
            out.append([(-xb, yb), (xb, yb), (xt, yt), (-xt, yt)])
    return [rounded(p) for p in out]


def piece(outline, k=1.0):
    tbl = Polygon(outline).buffer(-TABLE_IN, join_style=2)
    if tbl.is_empty or tbl.area < 0.5:
        tbl = Polygon(outline).buffer(-TABLE_IN * 0.6, join_style=2)
    tbl = list(tbl.exterior.coords)[:-1]
    return stacked([(outline, 0.0), (outline, WALL), (tbl, GREEN_TOP * k)])


def tree(h, k=1.0):
    outs = pieces(h)
    body = mf.Manifold.batch_boolean([piece(o, k) for o in outs], mf.OpType.Add)
    return body, unary_union([Polygon(o) for o in outs])


def garland(outline, h):
    """Gently wavy rows across the tiers, round ends short of the edge."""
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


def sprinkle_shapes(outline, white, h):
    rnd = random.Random(SEED)
    keep_in = outline.buffer(-(SPRINKLE_GAP + 0.6))
    keep_out = white.buffer(SPRINKLE_GAP)
    L, W = SPRINKLE
    placed = []
    for _ in range(20000):
        x0, y0, x1, y1 = keep_in.bounds
        c = (rnd.uniform(x0, x1), rnd.uniform(y0, min(y1, h - 3.0)))
        a = rnd.uniform(0, math.pi)
        dx, dy = (L - W) / 2 * math.cos(a), (L - W) / 2 * math.sin(a)
        s = LineString([(c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy)]).buffer(W / 2, resolution=4)
        if not keep_in.contains(s) or s.intersects(keep_out):
            continue
        if any(s.distance(p) < SPRINKLE_GAP + 0.6 for p in placed):
            continue
        placed.append(s)
    return placed


def garland_solid(geom, top=GARLAND_TOP, z0=0.0):
    polys = getattr(geom, "geoms", [geom])
    return mf.Manifold.batch_boolean(
        [mf.Manifold.extrude(section(p), top - z0).translate([0, 0, z0]) for p in polys],
        mf.OpType.Add)


def sprinkle_solid(shapes, k=1.0):
    parts = []
    for s in shapes:
        p = list(s.exterior.coords)[:-1]
        q = list(s.buffer(-0.28).exterior.coords)[:-1]
        parts.append(stacked([(p, 0.0), (p, SPRINKLE_WALL * k), (q, SPRINKLE_TOP * k)]))
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def layer_after(z):
    """(layer number, top Z) of the first layer printed wholly above z."""
    n, top = 1, FIRST_LAYER
    while top - LAYER < z - 1e-6:
        n, top = n + 1, top + LAYER
    return n, round(top, 2)


def tree_height(size):
    """Drawn height that comes out at `size` once rounding trims the tip."""
    _, outline = tree(size)
    return size * size / (outline.bounds[3] - outline.bounds[1])


def main_parts(args):
    """Thin, colours side by side in the top layers only: below THIN_COLOUR_FROM
    everything is green (the tree filled in under the garland and sprinkles),
    above it the garland and sprinkles are cut out of the tree."""
    tg, tw, tr = (int(t) for t in args.tools.split(","))
    k = THIN_Z
    h = tree_height(args.size)
    body, outline = tree(h, k)
    white_fp = garland(outline, h)
    spr = sprinkle_shapes(outline, white_fp, h)
    z0 = THIN_COLOUR_FROM
    above = mf.Manifold.cube([200, 200, 10]).translate([-100, -100, z0])
    white = garland_solid(white_fp, GARLAND_TOP * k, z0)
    red = sprinkle_solid(spr, k) ^ above
    green = (body + garland_solid(white_fp, z0) + garland_solid(unary_union(spr), z0)
             - white - red)
    n0 = layer_after(z0)[0]
    print(f"green only up to Z {z0}; colours from layer {n0} "
          f"(green ends {GREEN_TOP * k:.2f}, garland {GARLAND_TOP * k:.2f}, "
          f"sprinkles {SPRINKLE_TOP * k:.2f})")
    print(f"overlaps {(green ^ white).volume():.4f} {(green ^ red).volume():.4f} "
          f"{(white ^ red).volume():.4f} mm3 (should be 0)")
    ms = [to_trimesh(b) for b in (green, white, red)]
    lo = np.min([m.bounds[0] for m in ms], axis=0)
    for m in ms:
        m.apply_translation([-lo[0], -lo[1], 0])
    allm = ms[0] + ms[1] + ms[2]
    ex = allm.extents
    name = "treecake_gem_thin"
    print(f"{name} {ex[0]:5.1f} x {ex[1]:5.1f} x {ex[2]:4.2f} mm  {len(spr)} sprinkles  " + "  ".join(
        f"{c}: watertight={m.is_watertight} vol={m.volume:4.0f} mm3"
        for c, m in zip(("green", "white", "red"), ms)))
    write_3mf(os.path.join(OUT, name + ".3mf"),
              [(ms[0], "green tree", tg), (ms[1], "white garland", tw),
               (ms[2], "red sprinkles", tr)], name)
    rgb = ([0.15, 0.6, 0.2], [0.96, 0.96, 0.94], [0.85, 0.12, 0.12])
    face_rgb = np.concatenate([np.tile(c, (len(m.faces), 1)) for c, m in zip(rgb, ms)])
    render(allm, os.path.join(OUT, name + ".png"),
           f"thin tree cake gem  {ex[0]:.1f} x {ex[1]:.1f} x {ex[2]:.1f} mm  "
           f"(green {tg}, white {tw}, red {tr})", face_rgb=face_rgb)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=float, default=SIZE, help="tree height, mm")
    ap.add_argument("--parts", action="store_true",
                    help="thinner, colours side by side (3MF, intralayer changes)")
    ap.add_argument("--tools", default="4,2,3", help="filaments for green,white,red (--parts)")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if args.parts:
        return main_parts(args)
    h = tree_height(args.size)

    body, outline = tree(h)
    white_fp = garland(outline, h)
    spr = sprinkle_shapes(outline, white_fp, h)
    solid = body + garland_solid(white_fp) + sprinkle_solid(spr)
    lo = solid.bounding_box()
    solid = solid.translate([-lo[0], -lo[1], 0])

    nw, zw = layer_after(GREEN_TOP)
    nr, zr = layer_after(GARLAND_TOP)
    assert zr <= SPRINKLE_WALL + 1e-6, "sprinkle walls must reach the red layer"
    mesh = to_trimesh(solid)
    ex = mesh.extents
    print(f"treecake_gem {ex[0]:5.1f} x {ex[1]:5.1f} x {ex[2]:4.1f} mm  "
          f"watertight={mesh.is_watertight}  vol={mesh.volume:5.0f} mm3  "
          f"{len(spr)} sprinkles")
    print(f"green up to {GREEN_TOP}; white at layer {nw} (Z = {zw}); "
          f"red at layer {nr} (Z = {zr}) for a {FIRST_LAYER} mm first layer "
          f"and {LAYER} mm layers")
    mesh.export(os.path.join(OUT, "treecake_gem.stl"))

    # preview: cut the solid at the layer boundaries so each band is its colour
    big = 100.0
    band = lambda z0, z1: solid ^ mf.Manifold.cube([big, big, z1 - z0]).translate([-1, -1, z0])
    zb_w, zb_r = round(zw - LAYER, 2), round(zr - LAYER, 2)
    ms = [to_trimesh(band(-1, zb_w)), to_trimesh(band(zb_w, zb_r)), to_trimesh(band(zb_r, 10))]
    rgb = ([0.15, 0.6, 0.2], [0.96, 0.96, 0.94], [0.85, 0.12, 0.12])
    face_rgb = np.concatenate([np.tile(c, (len(m.faces), 1)) for c, m in zip(rgb, ms)])
    render(ms[0] + ms[1] + ms[2], os.path.join(OUT, "treecake_gem.png"),
           f"tree cake gem  {ex[0]:.1f} x {ex[1]:.1f} x {ex[2]:.1f} mm  "
           f"(white from Z {zw}, red from Z {zr})", face_rgb=face_rgb)


if __name__ == "__main__":
    main()
