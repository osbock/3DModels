# 314 Main hype necklace

An oversized credit card in Capital One colours for a fan / hype chain
(the "Large Fan Chain Necklace" links from MakerWorld, 54 × 30 mm, 8 mm stock).
A real card slides into a pocket inside it, so you can tap the necklace on a
payment terminal.

```bash
../millipod/python/.venv/bin/python card.py                  # 1.5x a real card
../millipod/python/.venv/bin/python card.py --tools 1,2,3,4  # navy,red,white,gold
```

Writes `out/card_314main.3mf` (two OrcaSlicer objects, body and back panel, each
with its parts set to filaments), one STL per print and colour
(`out/card_314main_<body|panel>_<colour>.stl`) and `out/card_314main.png`
(front, the pocket, and the back panel).

## Design

Two prints, both **face-down**, so both outer faces come off the plate smooth with
their art inlaid flush in the first 3 layers (0.65 mm = 0.25 + 0.2 + 0.2 on the U1).
Glue the back panel onto the body and the pocket is closed except at the left edge.

- **Body**: 128.4 × 81 × 4.05 mm (1.5 × ISO ID-1) plus a navy stadium bail on the
  top edge (34 × 20 mm, 24 × 10 mm opening, 5 mm wall, foot sunk 4 mm into the card),
  97 mm tall overall. Open a split chain link and clip it through the bail.
  Front art: red swoosh (traced from `swoosh.png`, red on transparent), gold chip,
  white contactless icon, "314 MAIN" (Arial Black) and "CAMBRIDGE, MA" (Arial Bold).
- **Card pocket** in the body's top: 86.4 × 54.8 × 1.0 mm, open out of the **left
  edge** (as seen from the front). A 0.2 mm friction ridge on the floor, 16 mm in
  from the opening, presses the card against the panel: a 0.76 mm plastic card
  has 0.04 mm to spare, so on its own it barely touches the card: the first test card
  fell out when shaken. A second ridge on the panel's inside, `COVER_RIDGE_H`
  (0.4 mm for now) at 28 mm in, bends the card into a shallow S between the two.
- **Back panel**: 1.05 mm, the same outline without the bail, with a 10 mm thumb
  notch at the opening to push the card out. Back art: gold magnetic stripe, white
  signature strip, and a white CVV box reading "314". Four 3 mm pins on its inner
  face drop into 3.4 mm holes in the body to line it up for gluing.
- Assembled: 5.1 mm thick. All inlays stay 1.2 mm inside the edge, clear of the
  0.4 mm bevels.
- NFC reads fine through 1 mm of PLA. Don't use carbon-fibre or metal-filled
  filament for the panel.

| tool | colour | part |
|---|---|---|
| 1 | navy | card, bail, panel |
| 2 | red | swoosh |
| 3 | white | text, icon, signature strip |
| 4 | gold | chip, stripe |

## Printing (Snapmaker U1)

```bash
print3d print u1 out/card_314main.3mf --name card_314main
```

Body and panel go on one plate: about 1 h 15 min and 42 g with the prime tower.
Colour changes happen only in the first 3 layers; the rest is navy.

## Pocket fit test

```bash
../millipod/python/.venv/bin/python card.py --pocket-test
print3d print u1 out/pocket_test.3mf --name pocket_test
```

Single colour: just the pocket with an 8 mm border on a 1.05 mm floor (94.4 ×
70.8 × 2.05 mm), and its 1.05 mm cover with the thumb notch and three pins
(`out/pocket_test_body.stl`, `out/pocket_test_cover.stl`). Same pocket, ridge,
notch and pin sizes as the real thing. About 28 min and 19 g on the U1. Try it
dry (pins only) and taped before gluing the real one.

```bash
../millipod/python/.venv/bin/python card.py --test-covers 0.2,0.4,0.6 --tools 4,2,3,1
```

Just covers for that test body, one per cover-ridge height, with the height
engraved on the inside (`out/test_covers.3mf`, `out/test_cover_<h>.stl`).
About 36 min and 25 g for three. Put the winner in `COVER_RIDGE_H`.

## Assembly

Gel superglue or thin double-sided tape (VHB) on the land round the pocket. Keep
glue a few mm clear of the pocket. Press the pins into their holes and clamp flat
until set. Tape adds about 0.1–0.25 mm of headroom over the card, so the friction
ridge matters more there.
