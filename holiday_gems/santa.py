"""Faceted Santa-cap gem, made for a single layer colour change.

Printed flat, so colour goes by height: the red cap is kept at or below
RED_TOP, and the fur trim and pompom stand on vertical walls up to at least
WHITE_WALL before their own facets start.  Change filament (or toolhead) to
white at the first layer above RED_TOP and every top surface above that is
white; only the sides of the trim and pompom below that height stay red.

Usage (from this folder):
    ../millipod/python/.venv/bin/python santa.py
    ../millipod/python/.venv/bin/python santa.py --size 24   # width, mm
    ../millipod/python/.venv/bin/python santa.py --earring   # with a hanging ring

Writes out/santa_cap.stl and out/santa_cap.png (two-colour preview), and prints
the colour-change height for the U1 profile's layers.  --earring writes
out/santa_cap_earring.stl/.png instead: the same cap with a sturdy ring on the
crown for a jump ring and an ear wire.  The ring keeps its size when --size
scales the cap, and stays below RED_TOP, so it prints red.

--parts writes a two-colour-all-through version instead: the red cap with the
trim and pompom cut out of it, and the white trim and pompom as a second body
filling the cuts.  Both stand on the bed, so neither needs supports, and there
is no layer change: the colours meet side by side.  Saved as one OrcaSlicer
3MF object with two parts, each set to a filament (--tools RED,WHITE,
default 3,2 for the U1).  Combine with --earring for the ring.
"""
import argparse
import math
import os

import numpy as np
import manifold3d as mf
from shapely.geometry import Polygon
from shapely import affinity
from shapely.ops import unary_union

from snowflakes import render
from trees import to_trimesh
from ornaments import ngon, stacked

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
BASE_WIDTH = 24.0      # mm, drawn width

WALL = 0.9             # cap side walls, mm
RED_TOP = 2.6          # highest point of the red cap, mm
WHITE_WALL = 3.2       # white parts are vertical up to here, mm
TRIM_TOP = 4.0         # fur trim top, mm
POM_TOP = 5.0          # pompom apex, mm
RING_R, HOLE_R = 2.2, 1.1   # earring ring: 2.2 mm hole, 1.1 mm walls
RING_Z = 1.6           # ring thickness, mm: low, so it doesn't stand above the cap
RING_BEVEL = 0.3       # chamfer round the ring's top edge, mm
CROWN = (0.8, 15.2)    # top of the cap outline, where the ring attaches
FIRST_LAYER, LAYER = 0.25, 0.2   # U1 profile; used to report the change layer


def ridge_piece(outline, ridge):
    """Convex piece: outline with WALL-high sides, facets up to the ridge."""
    pts = [(x, y, z) for x, y in outline for z in (0.0, WALL)] + list(ridge)
    return mf.Manifold.hull_points(np.array(pts, float))


def cap_parts():
    """Red cap: a wide lower body and a tip that flops over to the right."""
    lower = [(-8.6, 1.0), (8.6, 1.0), (6.2, 11.2), (-4.2, 13.2)]
    flop = [(-4.2, 13.2), (0.8, 15.2), (6.0, 13.6), (10.6, 8.4), (6.2, 11.2)]
    return [
        (lower, [(0.0, 2.2, RED_TOP), (0.8, 11.6, RED_TOP)]),
        (flop, [(0.8, 12.6, RED_TOP), (8.6, 9.6, RED_TOP - 0.5)]),
    ]


def trim_outline():
    """Fur band across the brim: a long octagon."""
    w, y0, y1, c = 21.0, -3.2, 2.4, 1.4
    return [(-w / 2 + c, y0), (w / 2 - c, y0), (w / 2, y0 + c), (w / 2, y1 - c),
            (w / 2 - c, y1), (-w / 2 + c, y1), (-w / 2, y1 - c), (-w / 2, y0 + c)]


def inset(poly, d):
    return list(Polygon(poly).buffer(-d, join_style=2).exterior.coords)[:-1]


POM_C, POM_R = (10.0, 7.8), 3.3   # overlaps the cap edge: no thin sliver


def build(parts=False):
    red = [ridge_piece(o, r) for o, r in cap_parts()]
    trim = trim_outline()
    white = [
        stacked([(trim, 0.0), (trim, WHITE_WALL), (inset(trim, 0.7), TRIM_TOP)]),
        stacked([(ngon(10, POM_R, 0, POM_C), 0.0), (ngon(10, POM_R, 0, POM_C), WHITE_WALL),
                 (ngon(5, POM_R * 0.55, 18, POM_C), POM_TOP - 0.5),
                 ([POM_C], POM_TOP)]),
    ]
    footprint = [Polygon(o).convex_hull for o, _ in cap_parts()] + [
        Polygon(trim), Polygon(ngon(10, POM_R, 0, POM_C))]
    if parts:
        return (mf.Manifold.batch_boolean(red, mf.OpType.Add),
                mf.Manifold.batch_boolean(white, mf.OpType.Add), footprint)
    return mf.Manifold.batch_boolean(red + white, mf.OpType.Add), footprint


def ring(px, py):
    """Ring on a teardrop tab whose foot sinks into the cap below (px, py)."""
    cy = py + HOLE_R + 0.9                 # hole edge sits 0.9 mm clear of the cap
    foot = [(px - 1.5, py - 1.0), (px + 1.5, py - 1.0)]
    b = RING_BEVEL
    pts = ([(x, y, z) for x, y in ngon(16, RING_R, 0, (px, cy)) + foot
            for z in (0.0, RING_Z - b)]
           + [(x, y, RING_Z) for x, y in ngon(16, RING_R - b, 0, (px, cy))]
           + [(x, y, RING_Z) for x, y in foot])
    tab = mf.Manifold.hull_points(np.array(pts, float))
    hole = stacked([(ngon(16, HOLE_R, 0, (px, cy)), -1.0),
                    (ngon(16, HOLE_R, 0, (px, cy)), RING_Z + 1.0)])
    return tab - hole, Polygon([(x, y) for x, y, _ in pts]).convex_hull


def white_cutter(white, k):
    """Vertical prism over the white parts' footprint (their bases are their
    widest outline: walls rise straight, then the facets step in)."""
    polys = [trim_outline(), ngon(10, POM_R, 0, POM_C)]
    cut = [stacked([([(x * k, y * k) for x, y in p], -1.0),
                    ([(x * k, y * k) for x, y in p], POM_TOP + 1.0)]) for p in polys]
    return mf.Manifold.batch_boolean(cut, mf.OpType.Add)


def write_3mf(path, bodies, name):
    """One object with a part per (mesh, part name, filament) for OrcaSlicer."""
    import zipfile
    objs, comps, cfg = [], [], []
    for i, (mesh, pname, tool) in enumerate(bodies, start=1):
        v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in mesh.vertices)
        t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.faces)
        objs.append(f'<object id="{i}" type="model"><mesh><vertices>{v}</vertices>'
                    f'<triangles>{t}</triangles></mesh></object>')
        comps.append(f'<component objectid="{i}"/>')
        cfg.append(f'<part id="{i}" subtype="normal_part"><metadata key="name" value="{pname}"/>'
                   f'<metadata key="extruder" value="{tool}"/></part>')
    oid = len(bodies) + 1
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(objs)}<object id="{oid}" type="model">'
             f'<components>{"".join(comps)}</components></object></resources>'
             f'<build><item objectid="{oid}"/></build></model>')
    config = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>'
              f'<object id="{oid}"><metadata key="name" value="{name}"/>'
              f'<metadata key="extruder" value="{bodies[0][2]}"/>{"".join(cfg)}</object></config>')
    types = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
             '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", config)


def main_parts(args):
    red_tool, white_tool = (int(t) for t in args.tools.split(","))
    name = "santa_cap_2c" + ("_earring" if args.earring else "")
    red, white, _ = build(parts=True)
    bb = (red + white).bounding_box()
    k = args.size / (bb[3] - bb[0])
    red, white = red.scale([k, k, 1.0]), white.scale([k, k, 1.0])
    if args.earring:
        red = red + ring(CROWN[0] * k, CROWN[1] * k)[0]
    red = red - white_cutter(white, k)
    print(f"overlap {(red ^ white).volume():.4f} mm3 (should be 0)")
    rm, wm = to_trimesh(red), to_trimesh(white)
    lo = np.minimum(rm.bounds[0], wm.bounds[0])
    for m in (rm, wm):
        m.apply_translation([-lo[0], -lo[1], 0])
    both = rm + wm
    ex = both.extents
    print(f"{name} {ex[0]:5.1f} x {ex[1]:5.1f} x {ex[2]:4.1f} mm  "
          f"red: watertight={rm.is_watertight} vol={rm.volume:4.0f} mm3, "
          f"white: watertight={wm.is_watertight} vol={wm.volume:4.0f} mm3")
    write_3mf(os.path.join(OUT, name + ".3mf"),
              [(rm, "red cap", red_tool), (wm, "white trim", white_tool)], name)
    face_rgb = np.r_[np.tile([0.85, 0.12, 0.12], (len(rm.faces), 1)),
                     np.tile([0.95, 0.95, 0.95], (len(wm.faces), 1))]
    render(both, os.path.join(OUT, name + ".png"),
           f"{name.replace('_', ' ')}  {ex[0]:.1f} x {ex[1]:.1f} x {ex[2]:.1f} mm  "
           f"(red tool {red_tool}, white tool {white_tool})", face_rgb=face_rgb)


def change_layer():
    """First layer (1-based) and its top Z that lies wholly above RED_TOP."""
    n, top = 1, FIRST_LAYER
    while top - LAYER < RED_TOP + 1e-6 or top <= RED_TOP:
        n, top = n + 1, top + LAYER
    return n, round(top, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=float, default=BASE_WIDTH, help="width, mm")
    ap.add_argument("--earring", action="store_true", help="add a hanging ring")
    ap.add_argument("--parts", action="store_true",
                    help="two colours all through: red and white parts in a 3MF")
    ap.add_argument("--tools", default="3,2", help="filaments for red,white (--parts)")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if args.parts:
        return main_parts(args)
    name = "santa_cap_earring" if args.earring else "santa_cap"

    solid, fp = build()
    bb = solid.bounding_box()
    k = args.size / (bb[3] - bb[0])
    solid = solid.scale([k, k, 1.0])
    fp = [affinity.scale(p, k, k, origin=(0, 0)) for p in fp]
    if args.earring:
        r, rfp = ring(CROWN[0] * k, CROWN[1] * k)
        solid, fp = solid + r, fp + [rfp]
    mesh = to_trimesh(solid)
    mesh.apply_translation([-mesh.bounds[0][0], -mesh.bounds[0][1], 0])
    k = 1.0

    fpu = unary_union(fp)
    filled = fpu.buffer(0.4).buffer(-0.4).difference(fpu)
    notch = max((p.area for p in getattr(filled, "geoms", [filled])), default=0.0) * k * k
    ex = mesh.extents
    n, z = change_layer()
    print(f"{name} {ex[0]:5.1f} x {ex[1]:5.1f} x {ex[2]:4.1f} mm  "
          f"watertight={mesh.is_watertight}  vol={mesh.volume:5.0f} mm3  "
          f"worst notch={notch:.2f} mm2")
    print(f"red up to {RED_TOP} mm; change to white at layer {n} (Z = {z} mm) "
          f"for a {FIRST_LAYER} mm first layer and {LAYER} mm layers")
    mesh.export(os.path.join(OUT, name + ".stl"))

    # preview: what each face will look like after the colour change
    zc = mesh.triangles_center[:, 2]
    up = mesh.face_normals[:, 2] > 0.05
    white_face = (zc > RED_TOP + 0.05) | (up & (zc > RED_TOP))
    face_rgb = np.where(white_face[:, None], [0.95, 0.95, 0.95], [0.85, 0.12, 0.12])
    render(mesh, os.path.join(OUT, name + ".png"),
           f"{name.replace('_', ' ')}  {ex[0]:.1f} x {ex[1]:.1f} x {ex[2]:.1f} mm  (white from Z {z})",
           face_rgb=face_rgb)


if __name__ == "__main__":
    main()
