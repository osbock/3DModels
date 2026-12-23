# Panel arm for the Snapmaker U1

An articulating arm that holds a phone (or small tablet) running the
Printvoyant panel app. It hangs off a clip that plugs into one of the U1's
spool-holder sockets. The arm's base has a dovetail key that drops into the
slot on the clip's outer face. Use the pin-locked clip from `clip.py` (below),
or the original **SpoolClip** (`spoolclipprint.3mf`), which has the same slot
but turned in the socket because its tabs barely caught.

```bash
../millipod/python/.venv/bin/python panel_arm.py                   # phone holder, jaws 55–95 mm apart
../millipod/python/.venv/bin/python panel_arm.py --preset tablet   # jaws 90–140 mm apart
../millipod/python/.venv/bin/python panel_arm.py --fit 0.15 --arm 100 --device-t 12
```

Writes one STL per part to `out/`, already in print orientation, and renders
`out/assembly_standing_a.png` / `_b.png` and `out/assembly_kneeling_a.png` / `_b.png` with OpenSCAD. Pass `--clip <folder>`
with `slot.stl`, `body.stl` and `clips.stl` taken from the clip's 3MF to show
the clip in the renders as well (they show the original clip, not the one from
`clip.py`).

## Parts and hardware

| Print | Qty | Notes |
|---|---|---|
| `key_test.stl` | 1 | Just the key. Print it first to check the fit in the clip's slot (`--fit`, default 0.1 mm a side: snug in a U1-printed clip; 0.15 was loose and 0.05 would not go in). |
| `clip.stl` | 1 | From `clip.py`. PETG, 4 walls, with a brim and no supports: it prints leaning on its bottom edge so the layers run along the tabs. |
| `clip_pin.stl` | 1 | From `clip.py`. Locks the clip. PETG, prints on its side. |
| `base.stl` | 1 | Stands on its top end. The key, plate and J1 disc need no supports. |
| `arm.stl` | 2 | 80 mm between joints (`--arm`). |
| `arm_long.stl` | optional | 155 mm between joints (`--long-arm`), for more reach. Swaps for either arm. |
| `knuckle.stl` | 3 | An L with two discs at right angles. Prints on one of its flat sides. One goes on the base (swivel to shoulder), two at the wrist. The dot marks the face that goes toward the printer. |
| `knuckle_both.stl` | optional | Use instead of the base's knuckle if arm 1 is an older print with no dot. |
| `holder_phone.stl` | 1 | Prints back-down, no supports. The roll-joint teeth are on the bed side (45° flanks print fine) and the hub inside them is solid down to the bed. The ratchet teeth are upright ridges on the bar's side edges. |
| `jaw.stl` | 2 | Prints standing on its outer end, no supports. The spring beam prints as a thin upright, joined to the jaw at its top. |
| `ratchet_test.stl` | 1 | A short end of the bar. Print it with one jaw to try the click and the fit before printing the holder. |
| `jaw_pad_tpu.stl` | 2 | TPU, glued or pressed into the jaw recess. It stands 1.2 mm proud and takes up the ratchet's 1 mm steps, so the phone ends up gripped, not rattling. |
| `knob.stl` | 8 | Six for the joints, two to hold the jaws on the bar. |

Hardware: M5 **hex-head** bolts, because the knob holds the head in a hex
pocket. You need 6 × M5×20 for the joints, 2 × M5×16 for the jaws, and 8 M5 nuts.

## Joints

Two discs with the same teeth only mesh half a step off (7.5°, 82.5°, 97.5°),
never at 90°. So each joint pairs a plain disc with one whose teeth are turned
half a tooth. **The turned end of a knuckle or arm has a small dot: put it toward
the printer.** The base is plain and the holder is turned.

Parts printed before the dots were added have plain teeth throughout. The base
and holder are still right. To get 90° between knuckles and arms while keeping two
old arms, print two `knuckle.stl` for the wrist and one `knuckle_both.stl` for the
base. The elbow between two old arms stays half a step off until arm 2 is
replaced with a new one.

All six are 30 mm rosette discs with 24 teeth (15° steps), clamped by a
knob. One disc of each pair holds the nut in a hex pocket (or, on the base,
in a side slot); the knob holds the bolt head.

1. **J0 base → knuckle 0**: swivel, vertical axis. Swings the whole arm sideways.
2. **J1 knuckle 0 → arm 1**: shoulder, horizontal axis. Raises and lowers the arm.
3. **J2 arm 1 → arm 2**: elbow, parallel to the shoulder.
4. **J3 arm 2 → knuckle 1**: pans the screen.
5. **J4 knuckle 1 → knuckle 2**: tilt.
6. **J5 knuckle 2 → holder**: roll (portrait / landscape).

It works like a desk lamp. The shoulder and elbow lift the phone to standing
height, or drop it for when you're kneeling at a low socket. They carry the
phone's weight as a torque, but rosette teeth lock positively, so they hold
as long as the knobs are tight.

## Pin-locked clip

```bash
../millipod/python/.venv/bin/python clip.py        # out/clip.stl, out/clip_pin.stl
../millipod/python/.venv/bin/python clip_test.py   # plugs in three tab widths, to check the socket
```

Two sprung tabs hook under the ledge near the bottom of the socket, and a pin
between them stops them bending back.

- **Fit it:** push the clip in until it snaps, push the pin in with its tongue
  up, then slide the arm's base in. The base covers the tongue, so the pin
  can't work loose while the arm is on.
- **Remove it:** lift the arm out. Lift the pin's tongue and lever the notch at
  its bottom edge with a flat screwdriver, so it comes out straight. Then pull
  the clip out.

The socket on a U1 is 26.4 mm across at the surface, 25.6 mm at 10 mm in, and
30.9-31 mm deep. The tab width is what stops the clip turning: 12.9 mm turned
about 10 degrees, 14.0 barely moved, and at 14.4 and 14.8 the pin would not go
all the way in. A clip printed flat, barrel up, fitted, but its tabs broke when
pushed by hand. The leaning version (13.9 mm tabs, black PETG on the U1)
printed cleanly and turns about half as much as the 12.9 mm one. It turns less
counterclockwise, the way the arm's load pushes it, than clockwise.

`clip_test_1/2/3.stl` (1, 2 or 3 notches: 14.0, 14.4, 14.8 mm) use the straight
`clip_test_pin.stl`, not the clip's own pin.

## Tool holder

```bash
../millipod/python/.venv/bin/python tool_holder.py                                        # out/tool_holder.stl
../millipod/python/.venv/bin/python tool_holder.py --rows 1 --back "*,*,*" --width 60     # one row, three equal slots
```

![Tool holder on the clip](out/tool_holder.png)

A box of open compartments that slides into the same clip as the arm. By default
it has two rows, 92 mm wide and 18 mm deep inside. The inner row is 90 mm high,
with two equal slots and an 18 mm square one for a wire brush. The outer row is
55 mm high, with two 45 mm slots, for a 43 mm razor scraper. `--width`, `--depth`,
`--height`, `--back` and `--front` change that; in a row's list of widths, `*`
takes an equal share of what is left. It prints standing up, no supports.

## Clip interface (measured from `spoolclipprint.3mf`)

The slot is a 45° dovetail: 11.6 mm wide at the mouth, 17.0 mm inside,
4–5 mm deep and about 33 mm long. It is closed at the bottom and opens at the
rounded top. The whole channel leans 2° against the clip plate (0.035 mm per
mm). The key copies that lean, so it slides straight in and out. The key is
the slot's own profile, inset by `--fit`.

This assumes the clip goes in with the slot's open end up (the rounded end of
the clip plate), so the key drops in from above and gravity keeps it seated.

**Put the base in with the key's ramped (45°) end down and the toothed disc
facing up.** The bottom of the slot is a matching 45° ramp, and the key rests
on it.

## Holding the device (no tools)

The jaws grip the device's two long edges and ratchet along the bar:

- **Put it in:** set the device against one jaw and push the other jaw in until
  it clicks snug. Each jaw moves in 2 mm steps, and the two sides are offset
  by half a step, so choosing which jaw to click gives 1 mm steps. The TPU
  pads take up the rest.
- **Take it out:** pull one jaw's release tab outward and slide the jaw back.

Each jaw has a sprung pawl on one edge of the bar and a key that runs in the
slot. The key keeps the jaw straight, so it can't twist its pawl out of the
teeth. The bolt and knob stop the jaw lifting off: leave the knob just loose
for click-in and quick release, or tighten it to lock the jaw.

![Phone holder assembly](out/holder_assembly.png)

To fit a jaw, set it on the front of the bar with its lip toward the middle,
its key in the slot and its pawl on the toothed edge (pull the tab outward if
the teeth don't line up). Drop an M5×16 bolt into its hex pocket, through the
slot, and put the knob on from behind, flat face against the bar, with the nut
in its outer pocket. The other jaw is the same, turned 180°.

Move the device along the jaws so they don't press the S21's side keys. Lip
clearance is `--device-t` (11 mm by default, enough for an S21 in a slim
case).
