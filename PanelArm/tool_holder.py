"""Tool holder that slides into the clip's dovetail slot (clip.py, or the original SpoolClip).

One or two rows of open-topped compartments; the outer row is shorter, so you can
reach the inner one. Each row is divided by a list of widths in mm, where * takes
an equal share of what is left. "*,*,18" is two halves plus an 18 mm slot, which
is square because the rows are 18 mm deep.

    ../millipod/python/.venv/bin/python tool_holder.py
    ../millipod/python/.venv/bin/python tool_holder.py --rows 1 --back "*,*,*" --width 60
    ../millipod/python/.venv/bin/python tool_holder.py --depth 18,25 --height 110,50

Sizes are inside sizes. Writes out/tool_holder.stl (or --name), standing up as it
prints: no supports. Here +y is up and -z is out from the printer.
"""
import argparse
import os

import numpy as np
import manifold3d as mf

from panel_arm import FACE, KEY_Y0, OUT, SLOPE, key_and_plate, on_bed, rx, to_trimesh, xf

WALL_T = 2.4       # outside walls
BACK_T = 3.2       # wall that carries the key
DIV_T = 1.6        # dividers
FLOOR_T = 2.4
R_OUT, R_IN = 3.0, 1.0      # corner radii
KEY_TOP = 5.0      # top of the back wall above the top of the key


def widths(spec, total):
    """Compartment widths from "*,*,18"."""
    items = [s.strip() for s in spec.split(",")]
    left = total - DIV_T * (len(items) - 1) - sum(float(s) for s in items if s != "*")
    stars = items.count("*")
    if (stars and left / stars < 3) or left < -0.01:
        raise SystemExit(f"compartments {spec!r} don't fit in {total:g} mm")
    if not stars and left > 0.01:
        raise SystemExit(f"compartments {spec!r} leave {left:g} mm of {total:g} unused: make one of them *")
    return [left / stars if s == "*" else float(s) for s in items]


def block(x0, x1, z0, z1, y0, y1, r):
    """Upright box with rounded corners."""
    c = mf.CrossSection.square((x1 - x0 - 2 * r, z1 - z0 - 2 * r)).translate((x0 + r, z0 + r))
    c = c.offset(r, mf.JoinType.Round, circular_segments=48)
    m = c.extrude(y1 - y0)                  # (x, z, y)
    return xf(m, [[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0], [0, 0, 0, 1]])


def key(fit):
    """The arm base's key, straightened (the slot leans 2 degrees; seated() leans the
    whole holder instead) and turned so its 45 degree end is down."""
    k, _, _ = key_and_plate(fit)
    k = xf(k, [[1, 0, 0, 0], [0, 1, 0, 0], [0, -SLOPE, 1, SLOPE * 20], [0, 0, 0, 1]])
    return k.rotate((0, 0, 180))


def tool_holder(width, depths, heights, specs, fit):
    back = FACE - fit                       # the back wall's face, against the clip
    top = -KEY_Y0 + KEY_TOP
    bottom = top - heights[0] - FLOOR_T
    hw = width / 2 + WALL_T
    solid, cells, z = None, [], back - BACK_T
    for i, (d, h, spec) in enumerate(zip(depths, heights, specs)):
        front = z - d - WALL_T
        b = block(-hw, hw, front, back, bottom, bottom + FLOOR_T + h, R_OUT)
        solid = b if solid is None else solid + b
        x = -width / 2
        for w in widths(spec, width):
            cells.append(block(x, x + w, z - d, z, bottom + FLOOR_T, bottom + FLOOR_T + h + 1, R_IN))
            x += w + DIV_T
        z = front
    return mf.Manifold.batch_boolean([solid + key(fit)] + cells, mf.OpType.Subtract)


def seated(y=0.0):
    """Holder to clip coordinates (the original clip's; clip.py's slot is EXTRA further out)."""
    M = np.eye(4); M[:3, 3] = (0, 0, -FACE)
    N = np.eye(4); N[:3, 3] = (0, 46.3 + y, FACE + SLOPE * (26.3 + y))
    return N @ rx(np.degrees(np.arctan(SLOPE))) @ M


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", type=int, choices=[1, 2], default=2)
    ap.add_argument("--width", type=float, default=92.0, help="inside width of the whole holder (mm)")
    ap.add_argument("--depth", default="18", help="inside depth, front to back: one number, or back,front")
    ap.add_argument("--height", default="90,55", help="inside height: back,front")
    ap.add_argument("--back", default="*,*,18", help="compartments of the row by the printer")
    ap.add_argument("--front", default="*,*", help="compartments of the outer row")
    ap.add_argument("--fit", type=float, default=0.1, help="clearance per side of the key, as for panel_arm.py")
    ap.add_argument("--name", default="tool_holder")
    a = ap.parse_args()
    depths = [float(v) for v in a.depth.split(",")]
    heights = [float(v) for v in a.height.split(",")]
    depths = (depths * 2)[:a.rows]
    if len(heights) < a.rows:
        heights.append(heights[0] * 0.6)
    heights = heights[:a.rows]
    if a.rows == 2 and heights[1] > heights[0]:
        ap.error("the outer row can't be taller than the inner one")
    if heights[0] + FLOOR_T < 45:
        ap.error("the inner row must be at least 43 mm high, to carry the whole key")
    specs = [a.back, a.front][:a.rows]
    m = tool_holder(a.width, depths, heights, specs, a.fit)
    t = to_trimesh(on_bed(m, rx(90)))
    os.makedirs(OUT, exist_ok=True)
    t.export(os.path.join(OUT, a.name + ".stl"))
    for n, s in zip(("back", "front"), specs):
        print(f"{n:5s} row:", ", ".join(f"{w:.1f}" for w in widths(s, a.width)), "mm wide")
    print(f"{a.name}", np.round(t.extents, 1), f"mm  {m.volume() / 1000:.1f} cm3", len(m.decompose()), "piece",
          "ok" if t.is_watertight else "NOT WATERTIGHT")


if __name__ == "__main__":
    main()
