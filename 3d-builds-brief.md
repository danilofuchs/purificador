# Handoff: DIY HEPA purifier, printed enclosure

Use 3D Builds. I'm attaching `assembly.step` (millimetres), the current design from a parametric CAD script. Rebuild it as an editable multi-part design with the dimensions below as named parameters. Parts named `print_*` are 3D printed; parts named `bought_*` are simple stand-ins for components I already have, there to check fit. If the import merges the parts, tell me and I'll attach them as separate files.

## What it is

A bedroom air purifier. A cylindrical Xiaomi-type HEPA filter stands in a shallow base cup. A printed head rests on top and holds the fan, an ESP32 and the controls. Air enters through the filter's sides, rises through its bore, and the fan blows it out of the top. It runs on 12 V from an external adapter. About 35 cm tall and 22 cm wide.

Nothing has been printed yet.

## Bought parts

| Part | Dimensions | Status |
|---|---|---|
| Filter | Ø200 outside, Ø144 bore, 293 high | bore measured; the rest from a datasheet |
| Fan, Arctic P14 Pro | 140 × 140 × 27, holes on a 124.5 square, throat Ø134 | not measured |
| ESP32 on perfboard | perfboard 58 × 30 × 1.6; ESP32 55 × 28, 18 stack height on pin sockets | not measured |
| OLED 0.96" | board 27.5 × 27.8, 4 thick, visible window 23 × 12 | not measured |
| KY-040 encoder | board 26 × 19, 18 below the lid, 6 mm D-shaft (4.5 across the flat) | not measured |
| DC jack, DC-022B | panel hole Ø8.2, body Ø11 × 16 | not measured |
| SenseAir S8 CO₂ sensor (future) | 34 × 20 × 9 | not measured |
| M3 inserts, D5 × L4 | hole Ø4.2 × 5.5 in a Ø9 boss, with M3 × 6 pan-head screws | not measured |
| Fan screws 5 × 10 | clearance hole Ø5.4, head Ø10 | not measured |
| EVA foam tape | 12 wide × 3 thick | nominal |
| Silicone feet | recess Ø10.5 × 0.6 | not measured |

Also in the back bay, not modelled: an MP1584 buck converter, a polyfuse and two capacitors.

## Printed parts

Coordinates: z = 0 at the bottom of the head's skirt, origin on the filter axis, front = −Y.

**Head, Ø224 × 50**
- Outer wall 2.4. Floor from z = 15 to 19, with a Ø134 opening for the fan.
- Skirt below the floor: inner Ø204, wall 2.4, 15 high. It locates the head on the filter.
- Square fan pocket: 140.6 inside, 2 mm walls, up to z = 50. That leaves 4 mm above the fan.
- Fan screws go in from below, with the heads recessed 2.5 into the floor.
- Left bay (−X): perfboard centred at x = −87.8, on two 6 mm insert standoffs at y = ±26. A wire notch in the pocket wall lets the fan cable through.
- Front bay (−Y): room for the OLED and encoder, which mount in the lid.
- Back bay (+Y): DC jack through the outer wall at z = 34.5, plus the power parts.
- Right bay (+X): closed off by two dividers, with five 2.5 × 14 vent slots to the room, for the S8.
- Four lid bosses at (75.8, 62) and its 90° rotations.

**Lid, Ø224 × 3**
- Locating lip 2 deep, 0.3 clearance. Fan grille with 4.5 mm slots and 1.8 mm bars.
- OLED window and frame centred at (−15, −87.9). Encoder hole Ø7.4 at (24, −88.3).
- Four flat-bottomed recesses for the M3 pan heads, leaving 2 mm under each head.

**Base cup, 15 high**
- Inner Ø204, wall 2.4, floor 3. Four foot recesses underneath.
- Snap-in clip at the back for the Ø3.8 power cord, so a tug pulls on the base and not on the head.

**Knob, Ø24 × 16**, knurled, with a 12 deep D-bore.

## Decisions to keep

- The head sits on the filter by weight and lifts off to change it. No bayonet, no latches.
- Two EVA seals: one ring inside the skirt (squeezed about 1 mm against the filter rim), and one flat ring under the floor from Ø142 to Ø166, between the filter bore and the fan screw heads. That gives 11 mm of overlap on the filter, so don't move the screw heads inwards or widen the bore.
- No gasket under the fan. The walled pocket means a leak around it only recirculates clean air.
- The four bays must never open onto the space inside the filter, because air leaking in there would bypass it.
- The ESP32 stays removable on its sockets.
- PM2.5 and temperature sensors go in a separate external pod later, not in the head.
- No exposed electrical connectors other than the DC jack.

## Printing

PETG, 0.4 nozzle assumed. My printer's volume is 260 × 260 × 260; keep every part under 250 in each direction. Current total is about 590 g.

## What I want from you

1. Rebuild the design with editable parameters, and confirm each part matches the sizes above.
2. The head prints upside down and needs supports under its whole floor (about 220 cm²), including the surfaces the fan and perfboard sit on. Propose a version that prints without them. One idea is printing it floor-down with the skirt as a separate glued ring. Show me the proposal beside the current one before replacing it.
3. Check for collisions between all parts, and show me an exploded view and a section through the middle.
4. Tell me about anything weak, hard to print or hard to assemble.

## Still open

I still have to measure the filter's outer diameter, total height and solid top rim (the side seal needs at least 12 mm of it), and whether its bottom is closed. If it's open, the base needs an EVA ring on its floor. I'll send these and the other measurements as I take them. Don't treat the design as ready to print until the "not measured" rows are confirmed.
