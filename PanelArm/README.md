# Panel arm for the Snapmaker U1

An articulating arm that holds a phone (or small tablet) running the
Printvoyant panel app. It hangs off the **SpoolClip** (`spoolclipprint.3mf`),
which plugs into one of the U1's spool-holder sockets. The arm's base has a
dovetail key that drops into the slot on the clip's outer face.

```bash
../millipod/python/.venv/bin/python panel_arm.py                   # phone holder, jaws 55–95 mm apart
../millipod/python/.venv/bin/python panel_arm.py --preset tablet   # jaws 90–140 mm apart
../millipod/python/.venv/bin/python panel_arm.py --fit 0.25 --arm 100 --device-t 12
```

Writes one STL per part to `out/`, already in print orientation, and renders
`out/assembly_a.png` / `assembly_b.png` with OpenSCAD. Pass `--clip <folder>`
with `slot.stl`, `body.stl` and `clips.stl` taken from the clip's 3MF to show
the clip in the renders as well.

## Parts and hardware

| Print | Qty | Notes |
|---|---|---|
| `key_test.stl` | 1 | Just the key. Print it first to check the fit in the clip's slot (`--fit`, default 0.2 mm a side). |
| `base.stl` | 1 | Stands on its top end. The key, plate and J1 disc need no supports. |
| `arm.stl` | 2 | 80 mm between joints (`--arm`). |
| `knuckle.stl` | 2 | An L with two discs at right angles. Prints on one of its flat sides. |
| `holder_phone.stl` | 1 | Prints back-down. The roll-joint teeth are on the bed side (45° flanks print fine). |
| `jaw.stl` | 2 | Prints on its side, pawl side up. The pawl prints in place over a 0.4 mm gap. If it fuses, free it with a fingernail. |
| `jaw_pad_tpu.stl` | 2 | TPU, glued or pressed into the jaw recess. It stands 1.2 mm proud and takes up the ratchet's 1.2 mm steps, so the phone ends up gripped, not rattling. |
| `knob.stl` | 7 | Five for the joints, two to hold the jaws on the bar. |

Hardware: M5 **hex-head** bolts, because the knob holds the head in a hex
pocket. You need 5 × M5×20 for the joints, 2 × M5×16 for the jaws, and 7 M5 nuts.

## Joints

All five are 30 mm rosette discs with 24 teeth (15° steps), clamped by a
knob. One disc of each pair holds the nut in a hex pocket (or, on the base,
in a side slot); the knob holds the bolt head.

1. **J1 base → arm 1**: yaw, vertical axis
2. **J2 arm 1 → arm 2**: yaw
3. **J3 arm 2 → knuckle**: yaw (pans the screen)
4. **J4 knuckle → knuckle**: tilt
5. **J5 knuckle → holder**: roll (portrait / landscape)

The three yaw joints never hold the weight as a torque. Only the tilt joint
does, and its teeth take that load.

## Clip interface (measured from `spoolclipprint.3mf`)

The slot is a 45° dovetail: 11.6 mm wide at the mouth, 17.0 mm inside,
4–5 mm deep and about 33 mm long. It is closed at the bottom and opens at the
rounded top. The whole channel leans 2° against the clip plate (0.035 mm per
mm). The key copies that lean, so it slides straight in and out. The key is
the slot's own profile, inset by `--fit`.

This assumes the clip goes in with the slot's open end up (the rounded end of
the clip plate), so the key drops in from above and gravity keeps it seated.

## Holding the device (no tools)

The jaws grip the device's two long edges and ratchet along the bar:

- **Put it in:** set the device against one jaw and push the other jaw in
  until it clicks snug. It moves in 1.2 mm steps, and the TPU pads take up
  the slack.
- **Take it out:** lift the release tab on the outer end of either jaw
  (hook a finger under its lip), slide the jaw out, and lift the device away.

Each jaw is held on the bar by an M5×16 bolt through its tongue and a knob
from behind. The tongue stands 0.3 mm proud of the bar's back, so the knob
clamps only the tongue. Do the knob up tight once: the jaw stays on the bar
and still slides. You never touch the knobs to swap devices.

Move the device along the jaws so they don't press the S21's side keys. Lip
clearance is `--device-t` (11 mm by default, enough for an S21 in a slim
case).
