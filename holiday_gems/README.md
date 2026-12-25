# Holiday gems

Small faceted holiday shapes, about the size of `../Heart/heart-resized.stl` (20 × 17 × 5 mm), flat on the bottom and printable without supports on a 0.4 mm nozzle.

## Snowflakes

```bash
../millipod/python/.venv/bin/python snowflakes.py              # all five designs
../millipod/python/.venv/bin/python snowflakes.py star fern    # just some
../millipod/python/.venv/bin/python snowflakes.py --size 25    # tip-to-tip diameter, mm (default 22)
```

Outputs go to `out/`: one STL and one preview PNG per design, plus `snowflakes_all.stl` with all of them laid out on one plate.

### Earrings

```bash
../millipod/python/.venv/bin/python snowflakes.py --earring    # classic, plate and dendrite
```

`--earring` puts a ring on the tip of one long arm (the same ring as the Santa cap's: 2.2 mm hole, 1.1 mm walls, 1.6 mm thick), turned so it hangs ring-up. On `plate` the ring's tab bridges the two prongs of the fork. On `dendrite` the ring overlaps the arm by 0.9 mm, so the arm's tip fills part of the hole and leaves a 1.3 mm clear opening; the number per design is in `EARRING`, and each run prints the clear opening. It writes `snowflake_<name>_earring.stl/.png` and `snowflake_earrings_all.stl`. Only `classic`, `plate` and `dendrite` are in `EARRING` by default; name others to try them. The ring keeps its size when `--size` changes.

| design | look |
|---|---|
| `classic` | two pairs of 60° branches per arm |
| `fern` | short branches close to the centre, swept forward |
| `plate` | hexagon ring joining the arms, forked tips |
| `star` | six bold pointed arms around a faceted hexagon hub |
| `dendrite` | branches that fork again (the busiest one) |

Each stroke of a snowflake is a convex bar: 0.9 mm vertical walls, then two facets meeting in a sharp ridge. The ridge is 4.2 mm high at the centre and drops to 2.0 mm at the tips. Arms are 2.0 mm wide and branches 1.6 mm wide at the base (4–5 nozzle widths). All of these are in `P` at the top of the script.

The script prints a "worst notch" for each design: the largest gap area that a 0.8 mm closing would fill. Every junction leaves a wedge of about 0.1 mm²; above 0.2 mm² it flags a tight spot where two strokes run too close for the nozzle.

## Snowflake ornament (tree size)

```bash
../millipod/python/.venv/bin/python snowflake_ornament.py             # out/snowflake_ornament.stl + preview
../millipod/python/.venv/bin/python snowflake_ornament.py --size 80   # tip to tip in mm (default 100)
../millipod/python/.venv/bin/python snowflake_ornament.py --frame v   # out/snowflake_ornament_v.stl
../millipod/python/.venv/bin/python snowflake_ornament.py --design lace   # out/snowflake_ornament_lace.stl
../millipod/python/.venv/bin/python snowflake_ornament.py --design fern   # out/snowflake_ornament_fern.stl
```

A 99 × 100 × 3.4 mm snowflake with twelve arms: six strung with faceted beads and ending in a round gem, alternating with six needle arms that end in an open diamond. A hexagonal frame ties them to the hub. The back is flat, so it prints face up without supports. The top gem has a 3 mm hole for a hook or thread. `--size` scales the outline, bars and beads; the hole and heights stay put. Sizes other than 100 get their own file, such as `snowflake_ornament_v_70mm.stl`. At 70 mm the thinnest bars are 1.4 mm.

`--frame v` bends each side of the hexagon into a V pointing at the hub, so the frame becomes a six-pointed star. On the U1 it slices at about 40 minutes and 10 g, the same as the straight one.

Two more designs, same hole, thickness and flat back:

| design | look | U1 |
|---|---|---|
| `lace` | six ribbed leaves joined by two rings of pointed arches, with faceted drops between | 90 × 100 mm, about 33 min, 9 g |
| `fern` | six fern arms with twigs on every branch, spears between them, nested hexagons in the middle | 91 × 99 mm, about 34 min, 9 g |

The V-framed, lace and fern designs are also in `out/` at 70 and 125 mm (`--size 70`, `--size 125`), 3.4 mm thick like the rest. U1 slices:

| design | 70 mm | 125 mm |
|---|---|---|
| `--frame v` | 69 × 70 mm | 124 × 125 mm, 53 min, 15 g |
| `lace` | 63 × 70 mm, 26 min, 4.4 g | 113 × 125 mm, 43 min, 14 g |
| `fern` | 64 × 70 mm, 34 min, 4.7 g | 114 × 124 mm, 45 min, 13 g |

No bar goes under 1.25 mm, so the small lace and fern are slightly heavier in proportion.

## Christmas trees

```bash
../millipod/python/.venv/bin/python trees.py               # all four designs
../millipod/python/.venv/bin/python trees.py bough         # just one
../millipod/python/.venv/bin/python trees.py --size 22     # height in mm (default 24)
```

Writes `out/tree_<name>.stl`, preview PNGs and `trees_all.stl` (all four in a row).

| design | look |
|---|---|
| `classic` | three tiers, trunk, five-point star |
| `simple` | one tall faceted triangle with a star (sturdiest) |
| `bough` | tiers with drooping corners and a notch in the middle, like pine boughs |
| `ornaments` | the classic tree hung with seven faceted beads |

Same construction as the snowflakes: each tier is two convex halves with a sharp ridge up the middle (4.2 mm at its fattest, 1.8 mm at its tip), the trunk is a low block and the star is five ridged arms. About 17 × 24 × 4.2 mm. Size scales the outline only; heights stay put.

The "worst notch" check flags only above 0.5 mm² for trees. The V where each tier's base meets the tier below scores 0.2–0.5 by design, and only its very tip fills in. Each tree's tip runs just past the star's centre so there's no narrow V under the star's lower arms.

All four slice cleanly for the U1 (about 6½ minutes and 1.7 g together).

## Ornament balls

```bash
../millipod/python/.venv/bin/python ornaments.py              # all four designs
../millipod/python/.venv/bin/python ornaments.py teardrop     # just one
../millipod/python/.venv/bin/python ornaments.py --size 22    # total height in mm (default 24)
```

Writes `out/ornament_<name>.stl`, preview PNGs and `ornaments_all.stl`.

| design | look |
|---|---|
| `brilliant` | round brilliant cut: 16-sided girdle, 8 star facets, octagonal table on top |
| `geodesic` | low-poly sphere cap rising to a point |
| `striped` | the geodesic ball with two raised bands (1 mm proud) |
| `teardrop` | onion/drop ornament, pointed at the bottom |

Each ball is stacked polygons hulled into one convex dome, 5 mm tall like the heart (the striped one is 5.8 mm at the bands). A bevelled cap and an octagonal hanging loop sit on top. The loop is 1.8 mm thick with a 2.3 mm hole and 1.25 mm walls, so it can take a thread or jump ring. About 19 × 24 mm (teardrop 15 × 24). `--size` scales the ball only, so the cap and loop keep their printable size.

These are chunkier than the snowflakes and trees, but with the default infill all four together slice to about 8½ minutes and 3 g on the U1.

## Santa cap (two colours by layer)

```bash
../millipod/python/.venv/bin/python santa.py              # out/santa_cap.stl + preview
../millipod/python/.venv/bin/python santa.py --size 22    # width in mm (default 24)
```

A faceted red cap whose tip flops over to the right, a fur trim across the brim and a pompom on the tip. About 24 × 18.6 × 5 mm.

It is designed for **one colour change by height**: the red cap stays at or below 2.6 mm. The trim and pompom rise on vertical walls to 3.2 mm before their own bevels and facets, up to 4.0 mm (trim) and 5.0 mm (pompom).

**Change to white at layer 14 (Z = 2.85 mm)** with the U1 profile (0.25 mm first layer, 0.2 mm layers). Sliced, layer 14 is the first that contains only trim and pompom. Everything seen from above is then the right colour: the cap's top surface is red, and the trim and pompom tops are white. Only the sides of the trim and pompom are red below that height. With different layer heights, `santa.py` prints the right layer for the values at the top of the script.

With `print3d` (in ~/github/printer-tools), using the U1's red on tool 3 and white on tool 2:

```bash
print3d print u1 out/santa_cap.stl --tool 3 --change-at 2.85:2 --start
```

That comes to about 4¾ minutes and 1.5 g with the prime tower.

Or in the OrcaSlicer GUI: slice, then in the preview's layer slider go to layer 14, right-click the + and choose a filament change to the white filament (on the U1, the toolhead with white loaded). Single colour, it slices to about 3 minutes and 0.9 g.

### Earring version

```bash
../millipod/python/.venv/bin/python santa.py --earring    # out/santa_cap_earring.stl + preview
```

This is the same cap with a ring on its crown for a jump ring and an ear wire. The ring is 1.6 mm thick, low enough not to stand above the cap, with a 2.2 mm hole, 1.1 mm walls and a 0.3 mm chamfer round its top edge. It sits on a teardrop tab that sinks about 1 mm into the cap, and the hole stays 0.9 mm clear of the cap edge. The ring is below the colour change, so it prints red, and it keeps its size when `--size` scales the cap. The whole piece is 24 × 22.8 × 5 mm. Use the same change at Z 2.85; a pair slices to about 7¼ minutes and 2.4 g on the U1:

```bash
print3d print u1 out/santa_cap_earring.stl out/santa_cap_earring.stl --tool 3 --change-at 2.85:2 --start
```

### Two colours all the way through

```bash
../millipod/python/.venv/bin/python santa.py --parts             # out/santa_cap_2c.3mf + preview
../millipod/python/.venv/bin/python santa.py --parts --earring   # out/santa_cap_2c_earring.3mf
../millipod/python/.venv/bin/python santa.py --parts --tools 1,2 # filaments for red,white
```

This version splits the colours side by side instead of by height. The trim and pompom are cut out of the red cap, and the white trim and pompom fill the cuts as a second body. Both bodies stand on the bed, so neither needs supports and the design doesn't need flattening; it keeps the same shape and size (24 × 18.6 × 5 mm, or 24 × 22.8 × 5 mm with the ring). The sides of the trim and pompom are white all the way down.

The output is one 3MF object with two parts, `red cap` and `white trim`, already assigned to filaments 3 and 2 (the U1's red and white toolheads; `--tools` changes them). Open it in OrcaSlicer, copy it as many times as you want and slice. The toolhead switches on every layer up to the top of the red, so the U1 changes tools about a dozen times, but OrcaSlicer orders the tools per layer so a whole plate shares those changes. Sliced alone with the U1 profile, the earring comes to about 7½ minutes and 2 g.

With `print3d`, repeat the 3MF for copies. Leave out `--tool`, because the parts keep their own filaments. Four earrings come to about 16 minutes and 4.7 g on the U1. For a pair:

```bash
print3d print u1 out/santa_cap_2c_earring.3mf out/santa_cap_2c_earring.3mf --start
```

## Tree-cake earring (three colours all the way through)

```bash
../millipod/python/.venv/bin/python treecake.py                 # out/treecake_earring.3mf + preview
../millipod/python/.venv/bin/python treecake.py --height 28     # overall height, ring included (default 30)
../millipod/python/.venv/bin/python treecake.py --tools 2,3,1   # filaments for white,red,green
```

A snack-cake Christmas tree: a white iced tree with four stepped tiers and a short trunk stub, five rows of gently wavy red drizzle, green sprinkles, and the Santa cap's ring at the tip. It is a thin slab, 20.2 × 30 × 2.4 mm. The tier tips are rounded to 1 mm and the notches to 0.6 mm, and the top edge has a 0.4 mm chamfer in two 0.2 mm steps. The outline is `SIDE`, the right half as fractions of the tree height. The drizzle is 1.2 mm wide with round ends that stop 1.3 mm short of the edge. The sprinkles are 1.4 × 0.85 mm capsules placed at random (fixed seed `SEED`) at least 0.35 mm clear of the drizzle, the edge and each other.

The drizzle and sprinkles are vertical prisms cut out of the slab, so all three colours run from the bed to the top and sit side by side. The 3MF has one object with three parts, `white cake`, `red drizzle` and `green sprinkles`, set to filaments 2, 3 and 4 by default. The U1 has no green loaded at the moment (tool 4 is yellow), so load green on tool 4 or pass `--tools`. A pair slices to about 24½ minutes and 3.8 g on the U1:

```bash
print3d print u1 out/treecake_earring.3mf out/treecake_earring.3mf --start
```

### Gem version, swapped colours (three colours by layer)

```bash
../millipod/python/.venv/bin/python treecake_gem.py              # out/treecake_gem.stl + preview
../millipod/python/.venv/bin/python treecake_gem.py --size 26    # tree height in mm (default 30)
```

The same tiered tree as a faceted gem, with the colours swapped: a green tree, white garland (the drizzle rows) and red sprinkles. No ring. It is 24.7 × 30 × 4.1 mm. The trunk and each tier are convex pieces with 0.9 mm walls and facets rising to a flat table at 3.0 mm, so the tiers meet in V grooves. The garland is 1.3 mm wide with a flat top at 3.45 mm. The 23 sprinkles are 1.7 × 1.0 mm capsules that rise on vertical walls to 3.65 mm and facet to 4.05 mm.

**Print green, change to white at layer 16 (Z = 3.25) and to red at layer 18 (Z = 3.65)** with the U1 profile. Every top surface is then the right colour; only the sides of the sprinkles show a thin white band. With green on tool 4, white on 2 and red on 3, it slices to about 6½ minutes and 1.9 g:

```bash
print3d print u1 out/treecake_gem.stl --tool 4 --change-at 3.25:2 --change-at 3.65:3 --start
```

**Thin, colours side by side in the top layers** (intralayer changes):

```bash
../millipod/python/.venv/bin/python treecake_gem.py --parts              # out/treecake_gem_thin.3mf + preview
../millipod/python/.venv/bin/python treecake_gem.py --parts --tools 4,2,3   # filaments for green,white,red
```

The same gem with every height scaled by 0.6 (`THIN_Z`; the 0.9 mm walls stay): the tree's table is at 1.8 mm, the garland at 2.07 mm and the sprinkles at 2.43 mm, so 24.7 × 30 × 2.4 mm. Everything below Z 1.65 (`THIN_COLOUR_FROM`, a layer boundary) is green, the tree filled in under the garland and sprinkles. Above it the garland and sprinkles are cut out of the tree, so only layers 9 and 10 (Z 1.85 and 2.05) mix colours, and the last two layers are red sprinkles only. The 3MF has three parts, `green tree`, `white garland` and `red sprinkles`, set to filaments 4, 2 and 3. A pair slices to about 9 minutes and 2.6 g on the U1:

```bash
print3d print u1 out/treecake_gem_thin.3mf out/treecake_gem_thin.3mf --start
```

## Gingerbread man

```bash
../millipod/python/.venv/bin/python gingerbread.py              # gem: out/gingerbread.stl + preview
../millipod/python/.venv/bin/python gingerbread.py --earring    # earring: out/gingerbread_earring.3mf + preview
../millipod/python/.venv/bin/python gingerbread.py --size 36    # cookie height in mm (gem 38, earring 34)
../millipod/python/.venv/bin/python gingerbread.py --earring --tools 1,2   # filaments for brown,white
```

A faceted brown cookie with white icing: two eyes, a smile, three buttons and a squiggle across each wrist and ankle. The head, torso, arms and legs are each a convex piece with 0.9 mm walls and facets rising to a flat table. The icing lines are 1 mm wide, and the dots are 2.1 mm (eyes) and 2.5 mm (buttons).

**Gem: one colour change by height.** 35.6 × 37.8 × 3.9 mm. The cookie stays at or below 3.0 mm, and the icing rises on vertical walls to 3.5 mm and then chamfers to 3.9 mm. Print brown, and **change to white at layer 16 (Z = 3.25 mm)** with the U1 profile. It slices to about 6½ minutes and 2.3 g:

```bash
print3d print u1 out/gingerbread.stl --tool BROWN --change-at 3.25:WHITE --start
```

**Earring: brown and white all the way through.** 31.9 × 38.2 × 2.7 mm, ring included (the Santa cap's ring on top of the head). The icing is cut out of the cookie and fills the cuts as a second part, and all heights are scaled by 0.7 (`EARRING_Z`) to keep it light. The 3MF has two parts, `brown cookie` and `white icing`, set to filaments 1 and 2 by default. A pair slices to about 15 minutes and 3.3 g on the U1:

```bash
print3d print u1 out/gingerbread_earring.3mf out/gingerbread_earring.3mf --start
```

## Menorah

```bash
../millipod/python/.venv/bin/python menorah.py             # all designs
../millipod/python/.venv/bin/python menorah.py classic     # one design
../millipod/python/.venv/bin/python menorah.py --size 24   # width in mm (default 25)
```

A nine-candle hanukkiah with the shamash raised in the middle, about 25 mm wide and 3 mm tall:

| Design | Look | Size (mm) |
|---|---|---|
| `classic` | four nested curved branches meeting a central stem, on a flared base | 25 × 19.5 |
| `modern` | straight bar on a triangular bracket and a stepped stand | 25 × 17.2 |

Writes `out/menorah_<name>.stl` and `.png`, and `out/menorahs_all.stl` with both side by side.

It prints in one colour, but like the Santa cap it is also made for **one colour change by height**: the menorah stays at or below 2.6 mm and the nine flames are short, flat-topped plates that end at 3.05 mm, two layers higher. **Change at layer 14 (Z = 2.85 mm)** for different-coloured flames: layers 14 and 15 are flames only. For example, the menorah in purple on tool 4 and white flames on tool 2:

```bash
print3d print u1 out/menorah_classic.stl --tool 4 --change-at 2.85:2 --start
```

That slices to about 4 minutes and 1 g with the prime tower. On the Prusa (0.2 mm first layer), the change is at Z 2.8 instead, as an M600 filament swap: `print3d print markey out/menorah_classic.stl --change-at 2.8 --start`. `FLAME_LAYERS` at the top of `menorah.py` sets how many layers the flames stand above the body.
