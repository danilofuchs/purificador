# Purificador

DIY HEPA air purifier: a Xiaomi Mi 1/2/2S/3 filter (or a clone) under a printed head holding an Arctic P14 Pro, an ESP32, an OLED and a rotary encoder. Air comes in through the filter's sides and the fan blows it out the top.

## Build

```sh
uv run python -m purificador.build
```

This writes print-oriented `out/*.stl` and `out/*.step`, preview PNGs, two assembly sections (`out/section_*.png`), the named-part assembly `out/assembly.step` (for Claude 3D Builds, with `3d-builds-brief.md` as the prompt) and `viewer/models/models.json` for the 3D viewer. It fails if any part is not a single valid solid, exceeds the 250 mm bed, or collides with another part. It also measures the solids against the brief and lists what still has to be confirmed.

All dimensions are in `src/purificador/params.py`.

## Measure before printing

The bought-part values are nominal. Measure these, update `params.py`, then rebuild:

| Part | What to measure | Parameter |
|---|---|---|
| Filter | outer diameter, bore, height; whether the bottom is closed (if open, stick a ring of EVA on the base floor under the end cap) | `Filter` |
| Filter top | how high the end-cap rim is (the skirt's radial seal needs ≥ 12 mm) | `Head.skirt_h_mm` |
| Fan screws | thread outer diameter and head diameter | `Fan.screw_clear_d_mm`, `Fan.screw_head_d_mm` |
| OLED | PCB size, and where the glass sits relative to it | `Oled` |
| KY-040 | that it has a threaded bushing with a nut (the lid relies on it), bushing diameter, below-lid height | `Encoder` |
| ESP32 | header row spacing (25.4 or 22.86 mm), length | `Esp32Board` |
| DC jack | thread diameter of the DC-022B | `DcJack.panel_hole_d_mm` |

Print a test strip first: a fan corner, an insert boss and the jack hole.

## Printing (PETG)

| Part | Orientation | Notes |
|---|---|---|
| head | upside down, lid rim on the bed | supports on build plate only: the whole floor (~220 cm²) prints as a ceiling over the bays and the fan pocket, so the fan seat and the perfboard standoffs are formed on supports |
| lid | top face down | no supports |
| base | as exported | no supports |
| knob | top face down | no supports |

Four walls, 20 % gyroid infill. About 590 g in total.

### Proposal: a head that prints without supports

`head_deck` and `skirt_ring` replace `head`; every other part stays the same. The head is cut at the floor's underside (z = 15), so both pieces print with their wide flat face on the bed. Parameters are in `SplitHead`.

- Extra hardware: 6 M3 inserts in the ring and 6 M3×8 screws, driven from inside the bays before the electronics go in.
- Run a thin bead of silicone around the joint, or room air can pass the side seal through the seam.
- Each fan screw pierces a 0.3 mm skin on its first use.

The build exports both versions (`out/assembly.step` and `out/assembly_split.step`). To compare them, serve the viewer with `python -m http.server -d viewer`.

## Assembly

1. Press the M3 inserts into the head's six bosses (≈ 230 °C, flush, without forcing).
2. Fan into the pocket with the airflow arrow on its frame pointing up. Fix it with four 5×10 fan screws from under the floor; the heads sit in the recesses.
3. Run the fan cable through the notch at the top of the pocket wall into the left bay.
4. Seals: one ring of EVA 12×3 on the inner wall of the skirt, and one on the underside of the floor with its outer edge touching the screw-head recesses (tape from Ø142 to Ø166). It then overlaps the Ø144 filter by 11 mm all round.
5. Electronics: the perfboard with the ESP32 sockets goes on the left-bay standoffs (2× M3×6). The DC jack goes in the back wall, with the polyfuse, MP1584 (set to 5 V *before* connecting the ESP32) and capacitors beside it in the back bay. The OLED goes into the frame under the lid (a dab of hot glue holds it), and the encoder through the lid with its nut.
6. Lid on with 4× M3×6. Knob on.
7. Filter into the base, head on top. The head locates on the filter by its skirt and sits by weight. To change the filter, lift the head off.
8. Run the power cord down the back and snap it into the clip on the base, so a tug pulls on the base and not on the head.

The fan pocket is walled off from the bays, so a leak around the fan only recirculates clean air. The bays never open onto the filter's clean side.

## Sensors (later)

- **SenseAir S8 (CO₂):** right bay. That bay is walled off from the others and vented to the room through slots in the outer wall, so the S8 doesn't sample the fan's output (the filter doesn't change CO₂ anyway). Feed its wires through the notch in the divider and seal the notch with hot glue.
- **PMS5003 (PM2.5) and AHT20:** an external pod, to be designed. The PMS5003 doesn't fit in a bay, and inside the head it would measure the purifier's own clean exhaust.
