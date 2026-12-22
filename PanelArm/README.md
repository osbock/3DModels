# Panel arm for the Snapmaker U1

An articulating arm that holds a phone (or small tablet) running the
Printvoyant panel app. It hangs off the **SpoolClip** (`spoolclipprint.3mf`),
which plugs into one of the U1's spool-holder sockets. The arm's base has a
dovetail key that drops into the slot on the clip's outer face.

```bash
../millipod/python/.venv/bin/python panel_arm.py                   # phone holder, jaws 55–95 mm apart
../millipod/python/.venv/bin/python panel_arm.py --preset tablet   # jaws 90–140 mm apart
../millipod/python/.venv/bin/python panel_arm.py --fit 0.15 --arm 100 --device-t 12
```

Writes one STL per part to `out/`, already in print orientation, and renders
`out/assembly_standing_a.png` / `_b.png` and `out/assembly_kneeling_a.png` / `_b.png` with OpenSCAD. Pass `--clip <folder>`
with `slot.stl`, `body.stl` and `clips.stl` taken from the clip's 3MF to show
the clip in the renders as well.

## Parts and hardware

| Print | Qty | Notes |
|---|---|---|
| `key_test.stl` | 1 | Just the key. Print it first to check the fit in the clip's slot (`--fit`, default 0.1 mm a side: snug in a U1-printed clip; 0.15 was loose and 0.05 would not go in). |
| `base.stl` | 1 | Stands on its top end. The key, plate and J1 disc need no supports. |
| `arm.stl` | 2 | 80 mm between joints (`--arm`). |
| `arm_long.stl` | optional | 155 mm between joints (`--long-arm`), for more reach. Swaps for either arm. |
| `knuckle.stl` | 3 | An L with two discs at right angles. Prints on one of its flat sides. One goes on the base (swivel to shoulder), two at the wrist. |
| `holder_phone.stl` | 1 | Prints back-down, no supports. The roll-joint teeth are on the bed side (45° flanks print fine) and the hub inside them is solid down to the bed. The ratchet teeth are upright ridges on the bar's side edges. |
| `jaw.stl` | 2 | Prints on its outer side, no supports. The spring beam that carries the pawl lies flat on the bed and prints in place, with 0.4 mm gaps beside it, not under it. |
| `jaw_pad_tpu.stl` | 2 | TPU, glued or pressed into the jaw recess. It stands 1.2 mm proud and takes up the ratchet's 1.2 mm steps, so the phone ends up gripped, not rattling. |
| `knob.stl` | 8 | Six for the joints, two to hold the jaws on the bar. |

Hardware: M5 **hex-head** bolts, because the knob holds the head in a hex
pocket. You need 6 × M5×20 for the joints, 2 × M5×16 for the jaws, and 8 M5 nuts.

## Joints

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

- **Put it in:** set the device against one jaw, push the other jaw in until
  it clicks snug, then tighten its knob by hand. The TPU pads take up the
  slack.
- **Take it out:** loosen one knob, pull that jaw's release tab outward, and
  slide the jaw back. The tab is the end of a spring beam along the jaw's
  outer side. It hangs down behind the bar's edge, near the device.

The knob does the holding. The ratchet only keeps the jaw in place while you
tighten: with the knob loose the jaw can twist on its bolt and slip out of the
teeth.

![Phone holder assembly](out/holder_assembly.png)

To fit a jaw, drop an M5×16 bolt into its hex pocket, head up. Set the jaw on
the front of the bar with its lip toward the middle, its release tab beside
the toothed edge and the bolt through the slot. Put the knob on from behind,
flat face against the bar, with the nut in its outer pocket. The other jaw is
the same, turned 180°.

Move the device along the jaws so they don't press the S21's side keys. Lip
clearance is `--device-t` (11 mm by default, enough for an S21 in a slim
case).
