"""314 Main hype-chain pendant: an oversized credit card in Capital One colours.

A landscape card about 1.5x a real one (128 x 81 x 5 mm) with a navy
fan-chain bail on its top edge.  It prints face-down: the front artwork
(red swoosh, gold chip, white "314 MAIN", "CAMBRIDGE, MA" and contactless
icon) is inlaid flush into the first layers, so the face comes out smooth
off the plate.  The back has a gold magnetic stripe and a white signature
strip with "314" as the CVV, inlaid into the top layers.

Four bodies, one per filament: navy card and bail, red swoosh (traced from
swoosh.png), white text, gold chip and stripe.  They meet side by side and never overlap.

Usage (from this folder):
    ../millipod/python/.venv/bin/python card.py
    ../millipod/python/.venv/bin/python card.py --tools 1,2,3,4   # navy,red,white,gold
    ../millipod/python/.venv/bin/python card.py --scale 1.3       # x a real card

Writes out/card_314main.3mf (one OrcaSlicer object, four parts set to
filaments), out/card_314main_<colour>.stl and out/card_314main.png (preview).
"""
import argparse
import math
import os
import sys

import numpy as np
import manifold3d as mf
import trimesh
from shapely.geometry import Polygon, LineString, Point, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

FONTS = "/System/Library/Fonts/Supplemental"
FONT_BIG = f"{FONTS}/Arial Black.ttf"
FONT_SMALL = f"{FONTS}/Arial Bold.ttf"
CAP = 0.716            # Arial cap height as a fraction of the em
SWOOSH_PNG = os.path.join(HERE, "swoosh.png")
SWOOSH_W = 62.0        # swoosh width at 1.5x, mm

# real card, mm (ISO/IEC 7810 ID-1)
CARD_W, CARD_H, CARD_R = 85.6, 53.98, 3.18
SCALE = 1.5
BODY = 4.05            # body thickness, mm (0.25 first layer + 19 x 0.2)
PANEL = 1.05           # glued-on back panel (0.25 + 4 x 0.2): 5.1 mm together
CHAMFER_BED = 0.4      # bevel round each print's outer face (on the bed)
INLAY_FRONT = 0.65     # face inlay depth: first 3 layers (0.25 + 0.2 + 0.2)
INLAY_BACK = 0.65      # back-panel inlay depth: its first 3 layers

# pocket for a real card (85.6 x 53.98 x 0.76, metal ones up to ~0.9),
# open out of the left edge (seen from the front)
POCKET = (85.6 + 0.8, 53.98 + 0.8)
POCKET_R = 3.6         # corner radius at the closed end
POCKET_D = 1.0         # depth, mm
NOTCH_R = 10.0         # thumb notch in the panel at the opening
BUMP_H = 0.2           # friction ridge on the pocket floor (0 to leave out)
BUMP_W, BUMP_LEN, BUMP_AT = 1.2, 30.0, 16.0   # width, length, distance in from the opening
# grip ridge on the inside of the panel, further in than the floor ridge, so
# the card bends into a shallow S between them (0 to leave out).  The pocket
# leaves 0.24 mm over a 0.76 mm card; the floor ridge alone took 0.2 of it.
COVER_RIDGE_H = 0.4
COVER_RIDGE_AT = 28.0  # distance in from the opening, mm (floor ridge is at BUMP_AT)
TEST_BORDER = 8.0      # --pocket-test: land round the pocket, mm
TEST_FLOOR = 1.05      # --pocket-test: floor under the pocket (0.25 + 4 x 0.2)
# alignment pins on the panel, holes in the body (front-view coordinates)
PIN_D, PIN_H, PIN_CLEAR = 3.0, 1.4, 0.2
PINS = [(-45.0, 34.0), (-45.0, -34.0), (44.0, 31.0), (44.0, -31.0)]

# bail: a closed stadium loop on the top edge, in the card's plane, for the
# split fan-chain links (8 mm stock, 38 x 14 mm inner opening)
BAIL_HOLE = (24.0, 10.0)   # clear opening, w x h
BAIL_WALL = 5.0
BAIL_SINK = 4.0            # how far the loop's foot sinks into the card
BAIL_CHAMFER = 0.8


# ---------------------------------------------------------------- 2D helpers

def rounded_rect(w, h, r, c=(0.0, 0.0)):
    return box(c[0] - w / 2 + r, c[1] - h / 2 + r,
               c[0] + w / 2 - r, c[1] + h / 2 - r).buffer(r, resolution=24)


def stadium(w, h, c=(0.0, 0.0)):
    r = h / 2
    return LineString([(c[0] - w / 2 + r, c[1]), (c[0] + w / 2 - r, c[1])]).buffer(r, resolution=32)


def text(s, cap, font, x=0.0, y=0.0, align="left"):
    """Glyph outlines of s, cap height `cap`, baseline at y."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    tp = TextPath((0, 0), s, size=cap / CAP, prop=FontProperties(fname=font))
    shape = Polygon()
    for ring in tp.to_polygons(closed_only=True):
        if len(ring) >= 3:
            shape = shape.symmetric_difference(Polygon(ring).buffer(0))
    x0, _, x1, _ = shape.bounds
    dx = {"left": x - x0, "center": x - (x0 + x1) / 2, "right": x - x1}[align]
    return affinity.translate(shape, dx, y)


def swoosh(width, right, bottom, path=SWOOSH_PNG):
    """The swoosh traced from swoosh.png (red on transparent): `width` mm
    wide, right edge at x = right, lowest point at y = bottom."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    img = plt.imread(path)
    alpha = img[..., 3] if img.shape[2] == 4 else 1.0
    field = alpha * np.clip((img[..., 0] - img[..., 1]) * 2, 0, 1)   # red-ness, antialiased
    field = np.pad(field[::-1], 2)                                   # y up, closed contours
    cs = plt.contour(field, levels=[0.5])
    rings = [Polygon(seg) for seg in cs.allsegs[0] if len(seg) >= 3]
    plt.close("all")
    shape = Polygon()
    for r in rings:
        shape = shape.symmetric_difference(r.buffer(0))
    x0, y0, x1, y1 = shape.bounds
    k = width / (x1 - x0)
    shape = affinity.scale(shape, k, k, origin=(x0, y0))
    shape = affinity.translate(shape, right - width - x0, bottom - y0)
    return shape.simplify(0.02)


def arc(c, r, a0, a1, w):
    t = np.radians(np.linspace(a0, a1, 40))
    return LineString(np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)]).buffer(w / 2, resolution=12)


def chip(c, w, h):
    """Gold contact pads: rounded rectangle split by navy lines."""
    pad = rounded_rect(w, h, 1.8, c)
    g = 0.9  # line width, about 2 nozzle widths
    cuts = [box(c[0] + s * w / 6 - g / 2, c[1] - h, c[0] + s * w / 6 + g / 2, c[1] + h) for s in (-1, 1)]
    for s in (-1, 1):
        yl = c[1] + s * h / 6
        cuts.append(box(c[0] - w, yl - g / 2, c[0] - w / 6, yl + g / 2))
        cuts.append(box(c[0] + w / 6, yl - g / 2, c[0] + w, yl + g / 2))
    return pad.difference(unary_union(cuts))


# ---------------------------------------------------------------- artwork
# Front artwork in the coordinates of someone looking at the face,
# card centred on the origin, y up.

def front_art(W, H):
    k = W / (CARD_W * 1.5)                     # layout was drawn at 1.5x
    L = -W / 2
    chip_c = (L + 26 * k, 7 * k)
    red = swoosh(SWOOSH_W * k, 57 * k, -1 * k)
    gold = chip(chip_c, 19 * k, 14.5 * k)
    icon_c = (chip_c[0] + 13 * k, chip_c[1])
    white = [arc(icon_c, r * k, -38, 38, 1.3 * k) for r in (2.2, 4.4, 6.6, 8.8)]
    white.append(text("314 MAIN", 14.5 * k, FONT_BIG, L + 11 * k, -22 * k))
    white.append(text("CAMBRIDGE, MA", 5.5 * k, FONT_SMALL, L + 11.5 * k, -32.5 * k))
    return {"red": red, "gold": gold, "white": unary_union(white)}


def back_art(W, H):
    """In the coordinates of someone looking at the back (card turned round
    its vertical axis, bail still at the top)."""
    k = W / (CARD_W * 1.5)
    top = H / 2
    stripe = box(-W, top - 27.5 * k, W, top - 8.5 * k)
    sig = box(-W / 2 + 9 * k, top - 47 * k, -W / 2 + 84 * k, top - 34 * k)
    cvv_box = box(-W / 2 + 86 * k, top - 47 * k, -W / 2 + 106 * k, top - 34 * k)
    cvv = text("314", 6.5 * k, FONT_BIG, -W / 2 + 96 * k, top - 43.8 * k, align="center")
    lines = unary_union([box(-W / 2 + 12 * k, top - 41.3 * k + i * 3.5 * k,
                             -W / 2 + 81 * k, top - 40.7 * k + i * 3.5 * k) for i in (-1, 0, 1)])
    white = unary_union([sig.difference(lines), cvv_box.difference(cvv)])
    return {"gold": stripe, "white": white}


# ---------------------------------------------------------------- 3D

def section(p):
    polys = list(p.geoms) if hasattr(p, "geoms") else [p]
    rings = []
    for q in polys:
        q = orient(q, 1.0)
        rings.append(list(q.exterior.coords)[:-1])
        rings += [list(i.coords)[:-1] for i in q.interiors]
    return mf.CrossSection(rings, mf.FillRule.EvenOdd)


def prism(p, z0, z1):
    return mf.Manifold.extrude(section(p), z1 - z0).translate([0, 0, z0])


def bevelled(p, z0, z1, c0, c1, step=0.2):
    """Prism of p with stepped bevels of c0 at z0 and c1 at z1."""
    parts = [prism(p, z0 + c0, z1 - c1)]
    for z, c, down in ((z0, c0, True), (z1 - c1, c1, False)):
        if c <= 0:
            continue
        n = max(1, round(c / step))
        for i in range(n):
            d = c * ((n - i) / n if down else (i + 1) / n) - c / n / 2
            parts.append(prism(p.buffer(-d, resolution=16), z + i * c / n, z + (i + 1) * c / n))
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def mirror_x(p):
    return affinity.scale(p, -1, 1, origin=(0, 0))


def to_trimesh(solid):
    m = solid.to_mesh()
    return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)


def pocket_parts(W, H):
    """Card pocket, thumb notch, friction bump and pin spots, in front-view
    coordinates (looking at the face, y up).  The pocket opens out of the
    left edge."""
    L = -W / 2
    pw, ph = POCKET
    pocket = unary_union([rounded_rect(pw, ph, POCKET_R, (L + pw / 2, 0)),
                          box(L - 2, -ph / 2, L + pw / 2, ph / 2)])
    notch = Point(L, 0).buffer(NOTCH_R, resolution=48)
    bump = LineString([(L + BUMP_AT, -BUMP_LEN / 2), (L + BUMP_AT, BUMP_LEN / 2)]).buffer(BUMP_W / 2, resolution=12)
    k = W / (CARD_W * 1.5)
    return pocket, notch, bump, [(u * k, y * k) for u, y in PINS]


def cover_ridge(W):
    """The panel's grip ridge in front-view coordinates."""
    L = -W / 2
    return LineString([(L + COVER_RIDGE_AT, -BUMP_LEN / 2),
                       (L + COVER_RIDGE_AT, BUMP_LEN / 2)]).buffer(BUMP_W / 2, resolution=12)


def build(scale):
    """Two prints, each face-down on the bed:
    body:  the front art in its first layers, the card pocket in its top;
    panel: the back art in its first layers, the alignment pins on its top.
    Glue the panel's top onto the body's top."""
    W, H, R = CARD_W * scale, CARD_H * scale, CARD_R * scale
    outline = rounded_rect(W, H, R)
    inner = outline.buffer(-1.2)            # keep the art clear of the bevels
    pocket, notch, bump, pins = pocket_parts(W, H)

    # body: the face is on the bed, seen from below, so front-view u is world -u
    body = bevelled(outline, 0, BODY, CHAMFER_BED, 0)
    bw, bh = BAIL_HOLE[0] + 2 * BAIL_WALL, BAIL_HOLE[1] + 2 * BAIL_WALL
    by = H / 2 - BAIL_SINK + bh / 2
    loop = stadium(bw, bh, (0, by)).difference(stadium(*BAIL_HOLE, (0, by)))
    body = body + bevelled(loop, 0, BODY, BAIL_CHAMFER, BAIL_CHAMFER)
    body = body - prism(mirror_x(pocket), BODY - POCKET_D, BODY + 1)
    if BUMP_H > 0:
        body = body + prism(mirror_x(bump), BODY - POCKET_D - 0.01, BODY - POCKET_D + BUMP_H)
    holes = unary_union([Point(-u, y).buffer(PIN_D / 2 + PIN_CLEAR, resolution=24) for u, y in pins])
    body = body - prism(holes, BODY - PIN_H - 0.3, BODY + 1)

    fa, ba = front_art(W, H), back_art(W, H)
    body_parts = {c: prism(mirror_x(shape).intersection(inner), 0, INLAY_FRONT) for c, shape in fa.items()}
    body_parts = {c: m ^ body for c, m in body_parts.items()}
    body_parts["navy"] = body - body_parts["red"] - body_parts["white"] - body_parts["gold"]

    # panel: its outer face (the pendant's back) is on the bed, seen from
    # below; back-view x is front-view -u, so world x = front-view u
    panel = bevelled(outline.difference(notch), 0, PANEL, CHAMFER_BED, 0)
    panel = panel + prism(unary_union([Point(u, y).buffer(PIN_D / 2, resolution=24) for u, y in pins]),
                          PANEL - 0.01, PANEL + PIN_H)
    if COVER_RIDGE_H > 0:
        panel = panel + prism(cover_ridge(W), PANEL - 0.01, PANEL + COVER_RIDGE_H)
    panel_parts = {c: prism(mirror_x(shape).intersection(inner).difference(notch.buffer(1.2)), 0, INLAY_BACK)
                   for c, shape in ba.items()}
    panel_parts = {c: m ^ panel for c, m in panel_parts.items()}
    panel_parts["navy"] = panel - panel_parts["white"] - panel_parts["gold"]
    return body_parts, panel_parts, fa, ba, (W, H)


def build_test(scale, ridge_h=None, label=None):
    """Single-colour fit test: just the pocket with a TEST_BORDER land round it
    (open at the left edge as in the real thing), on a thin floor, and a
    matching cover with the thumb notch.  Same pocket, ridge, notch and pin
    numbers as the real body and panel.  ridge_h overrides COVER_RIDGE_H;
    label is engraved in the cover's inner face to tell test covers apart."""
    ridge_h = COVER_RIDGE_H if ridge_h is None else ridge_h
    W, H = CARD_W * scale, CARD_H * scale
    L = -W / 2
    pocket, notch, bump, _ = pocket_parts(W, H)
    pw, ph = POCKET
    b = TEST_BORDER
    outline = rounded_rect(pw + b, ph + 2 * b, POCKET_R + b, (L + (pw + b) / 2, 0))
    outline = outline.union(box(L, -ph / 2 - b, L + pw / 2, ph / 2 + b))   # square corners at the opening
    pins = [(L + 20, ph / 2 + b / 2), (L + 20, -ph / 2 - b / 2), (L + pw + b / 2, 0)]
    T = TEST_FLOOR + POCKET_D

    body = bevelled(mirror_x(outline), 0, T, CHAMFER_BED, 0)   # face down: front-view u is world -u
    body = body - prism(mirror_x(pocket), T - POCKET_D, T + 1)
    if BUMP_H > 0:
        body = body + prism(mirror_x(bump), T - POCKET_D - 0.01, T - POCKET_D + BUMP_H)
    holes = unary_union([Point(-u, y).buffer(PIN_D / 2 + PIN_CLEAR, resolution=24) for u, y in pins])
    body = body - prism(holes, max(0.45, T - PIN_H - 0.3), T + 1)

    cover = bevelled(outline.difference(notch), 0, PANEL, CHAMFER_BED, 0)
    cover = cover + prism(unary_union([Point(u, y).buffer(PIN_D / 2, resolution=24) for u, y in pins]),
                          PANEL - 0.01, PANEL + PIN_H)
    if ridge_h > 0:
        cover = cover + prism(cover_ridge(W), PANEL - 0.01, PANEL + ridge_h)
    if label:
        tag = text(label, 4.5, FONT_BIG, L + 50, ph / 2 + b / 2 - 2.25, align="center")
        cover = cover - prism(tag, PANEL - 0.4, PANEL + 1)
    return body, cover


def thin_spots(shape, w=0.8):
    """Area (mm2) that a w-wide opening removes: strokes thinner than w."""
    return shape.area - shape.buffer(-w / 2).buffer(w / 2).area


COLOURS = {"navy": (0.0, 0.22, 0.38), "red": (0.82, 0.19, 0.15),
           "white": (0.96, 0.96, 0.96), "gold": (0.85, 0.66, 0.2)}


def preview(fa, ba, WH, bail_loop, pocket, notch, bump, pins, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath

    def draw(ax, shape, col, **kw):
        for q in (shape.geoms if hasattr(shape, "geoms") else [shape]):
            if q.is_empty:
                continue
            verts, codes = [], []
            for ring in [q.exterior, *q.interiors]:
                c = np.asarray(ring.coords)
                verts += c.tolist()
                codes += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
            ax.add_patch(PathPatch(MPath(verts, codes), facecolor=col, edgecolor="none", **kw))

    W, H = WH
    outline = rounded_rect(W, H, CARD_R * W / CARD_W)
    inner = outline.buffer(-1.2)
    pin_dots = unary_union([Point(u, y).buffer(PIN_D / 2) for u, y in pins])
    fig, axs = plt.subplots(1, 3, figsize=(20, 5.6), dpi=100)
    views = [("front (body, prints face-down)", fa, None),
             ("body seen from the back: card pocket", None, "pocket"),
             ("back panel (prints face-down, glued on)", ba, "panel")]
    for ax, (title, art, kind) in zip(axs, views):
        flip = mirror_x if kind else (lambda g: g)       # back views: front-view u -> -u
        shape = outline.difference(flip(notch)) if kind == "panel" else outline
        draw(ax, shape, COLOURS["navy"])
        if kind != "panel":
            draw(ax, bail_loop, COLOURS["navy"])
        for col in ("red", "gold", "white"):
            if art and col in art:
                a = art[col].intersection(inner)
                if kind == "panel":
                    a = a.difference(flip(notch).buffer(1.2))
                draw(ax, a, COLOURS[col])
        if kind == "pocket":
            draw(ax, flip(pocket).intersection(outline), (0.25, 0.45, 0.62))
            draw(ax, flip(bump), (0.1, 0.32, 0.5))
            draw(ax, flip(pin_dots), "#222")
            ax.text(*flip(Point(-W / 2 + POCKET[0] / 2, 0)).coords[0], "pocket\nopens this way →",
                    ha="center", va="center", color="w", fontsize=12)
        ax.set_xlim(-W / 2 - 4, W / 2 + 4); ax.set_ylim(-H / 2 - 4, H / 2 + 22)
        ax.set_aspect("equal"); ax.set_facecolor("#ddd"); ax.set_title(title)
        ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def write_3mf_objects(path, objects):
    """objects: [(name, [(mesh, part name, filament), ...]), ...], each its own
    OrcaSlicer object with its parts set to filaments."""
    import zipfile
    res, items, cfg, oid = [], [], [], 0
    for name, parts in objects:
        comps, pcfg = [], []
        for mesh, pname, tool in parts:
            oid += 1
            v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in mesh.vertices)
            t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.faces)
            res.append(f'<object id="{oid}" type="model"><mesh><vertices>{v}</vertices>'
                       f'<triangles>{t}</triangles></mesh></object>')
            comps.append(f'<component objectid="{oid}"/>')
            pcfg.append(f'<part id="{oid}" subtype="normal_part"><metadata key="name" value="{pname}"/>'
                        f'<metadata key="extruder" value="{tool}"/></part>')
        oid += 1
        res.append(f'<object id="{oid}" type="model"><components>{"".join(comps)}</components></object>')
        items.append(f'<item objectid="{oid}"/>')
        cfg.append(f'<object id="{oid}"><metadata key="name" value="{name}"/>'
                   f'<metadata key="extruder" value="{parts[0][2]}"/>{"".join(pcfg)}</object>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(res)}</resources><build>{"".join(items)}</build></model>')
    config = '<?xml version="1.0" encoding="UTF-8"?>\n<config>' + "".join(cfg) + '</config>'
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=SCALE, help="x a real card (default 1.5)")
    ap.add_argument("--tools", default="1,2,3,4", help="filament numbers for navy,red,white,gold")
    ap.add_argument("--test-covers", metavar="H,H,...",
                    help="only test covers, one per grip-ridge height (mm), e.g. 0.2,0.4,0.6")
    ap.add_argument("--pocket-test", action="store_true",
                    help="single-colour pocket fit test (pocket + border, and its cover)")
    args = ap.parse_args()
    tools = dict(zip(("navy", "red", "white", "gold"), (int(t) for t in args.tools.split(","))))
    os.makedirs(OUT, exist_ok=True)
    name = "card_314main"
    if args.test_covers:
        return main_test_covers(args.scale, tools["navy"], [float(h) for h in args.test_covers.split(",")])
    if args.pocket_test:
        return main_test(args.scale, tools["navy"])

    body, panel, fa, ba, WH = build(args.scale)
    for label, solids in (("body", body), ("panel", panel)):
        n = list(solids)
        over = sum((solids[a] ^ solids[b]).volume() for i, a in enumerate(n) for b in n[i + 1:])
        print(f"{label}: overlap between colours {over:.4f} mm3 (should be 0)")
    for col, art in [*(("front " + c, s) for c, s in fa.items()), *(("back " + c, s) for c, s in ba.items())]:
        print(f"{col:12s} strokes under 0.8 mm: {thin_spots(art):5.2f} mm2")

    # body at the origin, panel beside it (+y) on the same plate
    objects, gap = [], 8.0
    y_next = 0.0
    for label, solids in (("body", body), ("panel", panel)):
        meshes = {c: to_trimesh(s) for c, s in solids.items() if not s.is_empty()}
        allm = trimesh.util.concatenate(list(meshes.values()))
        lo, hi = allm.bounds
        for c, m in meshes.items():
            m.apply_translation([-lo[0], y_next - lo[1], 0])
            m.export(os.path.join(OUT, f"{name}_{label}_{c}.stl"))
            print(f"{label:5s} {c:5s} watertight={m.is_watertight} vol={m.volume:7.0f} mm3")
        ex = allm.extents
        print(f"{label:5s} {ex[0]:5.1f} x {ex[1]:5.1f} x {ex[2]:4.2f} mm")
        y_next += ex[1] + gap
        order = [c for c in ("navy", "red", "white", "gold") if c in meshes]
        objects.append((f"{name}_{label}", [(meshes[c], c, tools[c]) for c in order]))
    write_3mf_objects(os.path.join(OUT, name + ".3mf"), objects)

    W, H = WH
    bw, bh = BAIL_HOLE[0] + 2 * BAIL_WALL, BAIL_HOLE[1] + 2 * BAIL_WALL
    by = H / 2 - BAIL_SINK + bh / 2
    loop = stadium(bw, bh, (0, by)).difference(stadium(*BAIL_HOLE, (0, by)))
    preview(fa, ba, WH, loop, *pocket_parts(W, H), os.path.join(OUT, name + ".png"))
    print("wrote", os.path.join(OUT, name + ".3mf"))


def main_test_covers(scale, tool, heights):
    """Covers for the pocket test body, each with its ridge height engraved."""
    objects, y_next = [], 0.0
    for h in heights:
        tag = f"{h:.1f}"
        _, cover = build_test(scale, ridge_h=h, label=tag)
        m = to_trimesh(cover)
        lo = m.bounds[0]
        m.apply_translation([-lo[0], y_next - lo[1], 0])
        m.export(os.path.join(OUT, f"test_cover_{tag}.stl"))
        print(f"test cover, ridge {tag} mm: {m.extents[0]:5.1f} x {m.extents[1]:5.1f} x {m.extents[2]:4.2f} mm "
              f"watertight={m.is_watertight}")
        y_next += m.extents[1] + 6.0
        objects.append((f"test_cover_{tag}", [(m, "cover", tool)]))
    write_3mf_objects(os.path.join(OUT, "test_covers.3mf"), objects)
    print("wrote", os.path.join(OUT, "test_covers.3mf"))


def main_test(scale, tool):
    body, cover = build_test(scale)
    objects, y_next = [], 0.0
    for label, solid in (("body", body), ("cover", cover)):
        m = to_trimesh(solid)
        lo = m.bounds[0]
        m.apply_translation([-lo[0], y_next - lo[1], 0])
        m.export(os.path.join(OUT, f"pocket_test_{label}.stl"))
        ex = m.extents
        print(f"pocket test {label:5s} {ex[0]:5.1f} x {ex[1]:5.1f} x {ex[2]:4.2f} mm  "
              f"watertight={m.is_watertight} vol={m.volume:6.0f} mm3")
        y_next += ex[1] + 8.0
        objects.append((f"pocket_test_{label}", [(m, label, tool)]))
    write_3mf_objects(os.path.join(OUT, "pocket_test.3mf"), objects)
    print("wrote", os.path.join(OUT, "pocket_test.3mf"))


if __name__ == "__main__":
    main()
