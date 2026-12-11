# Cat Feeder: Step-by-Step Build Guide

_v2 "Arch & Column" enclosure, electronics rev B, firmware phases 1–3. Written 2026-12-09._

This is the one guide to follow from an empty desk to a feeder your cat eats from. It puts every step in order and links to the detailed reference docs where you need more depth:

| Reference | Use it for |
| --- | --- |
| [`BOM.md`](BOM.md) / [`BOM.csv`](BOM.csv) | Exactly what to buy, quantities and rough prices |
| [`mechanical/README.md`](../mechanical/README.md) | Print settings per part, design notes, known risks |
| [`electronics-build-manual.md`](electronics-build-manual.md) | Full wiring detail, pin map, power budget |
| [CF-E-001 wiring](../electronics/drawings/CF-E-001_wiring.pdf), [CF-E-002 placement](../electronics/drawings/CF-E-002_placement.pdf) | Wiring diagram and where each board sits |
| [`FEATURE_PHASES.md`](FEATURE_PHASES.md) | What each firmware phase turns on |
| [`MVP_VALIDATION.md`](MVP_VALIDATION.md) | Sign-off checklist; record your results there |

**How long:** about 130 hours of printing (14 plates) (≈3.4 kg of filament), plus 2–3 evenings of electronics and 1 evening of assembly and calibration. Start printing first; do the electronics while the printer runs.

**Golden rule:** build the electronics on the bench and prove each part works **before** it goes inside the printed body. Every stage below ends with a check. Do not move on until it passes.

---

## Stage 0: Tools and workspace

- 3D printer with at least a 250 × 250 × 250 mm build volume (the base front is 218 × 219 mm, which technically fits 220 × 220 but leaves no room for a skirt; the ready-made plates assume 256 × 256), a hardened or stainless nozzle for food-safe PETG, and TPU capability (only for one 1 g part).
- Soldering iron, plus a heat-set insert tip (M3 and M2) or a spare conical tip.
- Multimeter. A bench power supply with current limit (5.0 V, up to 2.5 A) is strongly recommended for bring-up.
- Hex keys 2.5 mm (M3) and 1.5 mm (M2), an 8 mm spanner for the M5 nyloc, flush cutters, wire strippers, crimper if you use Dupont or JST-XH.
- Computer with VS Code + PlatformIO, and a micro-USB data cable for the ESP32.
- 5-minute epoxy or CA glue, heat-shrink, cable ties, double-sided foam tape, masking tape.

---

## Stage 1: Decide and order

Make these three checks **before** you order, because they change what you buy or print.

1. **RFID reader voltage.** Read the FDX-B reader listing. If it says 5 V, you can drop the MT3608 boost, C3 and L1. If it says 9 V (most WL-134 modules), keep them.
2. **Measure your bowl.** The CAD assumes a stainless bowl Ø115 mm top, Ø90 mm base, 40 mm deep. If yours differs, change `bowl_d_top`, `bowl_d_bot` and `bowl_h` in `mechanical/source/feeder.py` and regenerate the STLs (Stage 2, step 1).
3. **Servo horn.** The lid servo needs a single-arm horn trimmed to 11 mm. The CAD assumes an SG90/MG90S horn stack (`servo_standoff_top = 88`). If your servo is a different brand, measure the horn stack and adjust that parameter.

Then order everything in [`BOM.md`](BOM.md). The [Cutting the cost](BOM.md#cutting-the-cost) table lists safe substitutions from a parts bin. Long-lead items from AliExpress are the FDX-B reader, the M3 heat-set inserts and the 6 × 3 mm magnets, so order those first.

**Filament** (four materials, matching the [print plates](../mechanical/plates/PLATES.md#filament-per-spool)): 2 kg charcoal PETG (≈1.5 kg used, including the hidden tower), 2 kg oat matte PETG/ASA (≈1.35 kg used), 1 kg natural **food-safe** PETG (≈0.6 kg used), and a TPU 95A sample. Each spool keeps ≥ 0.4 kg spare for a failed print.

**Screws:** besides the M3 socket-head assortment (it must include **6 mm and 8 mm**, the lengths used most), buy 3 × **M3×10 countersunk** (flat head) screws for the lid plate and 4 × M3×12 nylon screws. Screw lengths are matched to the 6 mm deep insert holes; a longer screw bottoms out before it clamps.

---

## Stage 2: Print the parts

1. **Get the STL files.** Generated files are not committed to the repo. Build them once:
   ```
   pip install cadquery trimesh manifold3d shapely networkx rtree
   python3 mechanical/source/build.py out
   ```
   This writes one STL per part to `out/stl/`, already oriented for printing (bed = Z0), and runs the fit checks (~30 s).

2. **Use the batch print plates.** The 25 parts are grouped onto **14 print plates** in [`mechanical/plates/`](../mechanical/plates/PLATES.md): one material and colour per plate, so the whole build needs only four spools. Each plate is a `.3mf` with the parts already placed and oriented for a 256 × 256 mm bed (Bambu X1/P1/A1 class). The [plate list](../mechanical/plates/PLATES.md) gives each plate's parts, filament, layer heights and time (≈3.4 kg and ≈130 h in total). For a smaller bed, regenerate them with `python3 plates.py out ../plates --bed X Y Z` from `mechanical/source`.

   | Spool | Plates |
   | --- | --- |
   | Natural **food-safe** PETG | P08 hopper + chute, P09 metering parts (housings, rotor + spare, coupler, flag axle, hall bracket, base cover) |
   | Charcoal PETG | P01 base front, P02 base rear + RFID cover, P03 coil frame + cover, P04 cap, P07 tower (hidden) |
   | Oat matte PETG or ASA | P05 hood shell + lid, P06 hood and lid right plates, P10/P11 hood skins, P12/P13 column |
   | TPU 95A | P14 wiper flap + spare |

3. **Slicer settings.** Supports **OFF** for every part. Use the per-part layer height, walls and infill from the [print settings table](../mechanical/README.md#print-settings-all-parts-supports-off). Plates that mix layer heights (P02, P08, P09) list a height per part: set them as per-object settings in the slicer.
4. **Print order.** Start with P08, P09 and P07 (food path, metering parts and tower): you need them first for the metering test in Stage 6. Print the skins last; they are cosmetic.
5. **Brims:** add a 5–8 mm brim to the hopper (P08) and the lower column (P12); both stand tall on a thin rim.
6. **After printing:** remove brims, clean every hole with a drill bit by hand, and test-fit the rotor in the housing halves (it should spin freely with a little play). Keep food-contact parts clean and do not use release agents on them.

**Check:** 27 printed pieces (25 parts + spare rotor + spare wiper flap), nothing warped. Lay the base front and base rear together: the 45° scarf joint should close without a gap.

---

## Stage 3: Prepare the printed parts

Do these jobs while the parts are loose; they are much harder after assembly.

### 3.1 Heat-set inserts

Set the iron to roughly 220–240 °C for PETG. Press each insert straight down until it is flush, then hold a flat tool on it for a few seconds while it cools.

| Part | M3 inserts | What screws into them |
| --- | --- | --- |
| 01 base front | 9 | scarf joint 3, hood tabs 4, RFID cover 2 |
| 02 base rear | 4 | bay cover |
| 13 tower | 4 | tower to base |
| 14/15 housing | 12 | housing halves, stepper, hall bracket, deck |
| 05/06 hood | 10 | right wall 6, coil frame 4 |
| 22/23 hood skin tabs | 6 | skin to plinth |
| **Total** | **45** | |

Plus **6 × M2 inserts** in base rear: 4 ESP32 standoffs and 2 for the USB-C board.

### 3.2 Magnets (polarity matters)

You need 5 × 6 × 3 mm magnets.

1. Push 2 magnets into the pockets of **10 lid right plate** and 2 into **11 servo coupler**. Before gluing, stack each coupler magnet on the lid magnet it will face: they must **attract**. Mark the faces with a marker, then fix each with a drop of CA.
2. Push the 5th magnet into the rim pocket of **17 flag axle** (this is the rotor home flag). Either pole works with an A3144, but note which face points out.
3. Press the 3 × 10 mm steel dowel into the lid right plate so it sticks out toward the coupler.

### 3.3 Base, gasket and odds and ends

1. Join **01 base front** and **02 base rear** at the scarf with 3 × M3×16 from below.
2. Fill the ballast channels with ~0.8 kg steel shot (or dry sand), then tape them closed with strong tape.
3. Stick the 6 rubber feet into their 1 mm pockets.
4. Press the 2 mm silicone cord into the gasket channel of **20 cap**, and drop the desiccant pack into the cap's cage.
5. Fit the TPU wiper (18) later, in Stage 6.

**Check:** the joined base sits flat on a table and does not rock.

---

## Stage 4: Bench electronics

Follow **Stage 1 of the [electronics build manual](electronics-build-manual.md#assembly)** with the [CF-E-001 wiring diagram](../electronics/drawings/CF-E-001_wiring.pdf) open next to you. The short version:

1. If the reader is 9 V: power the MT3608 alone from 5 V and trim it to **9.0 V** before anything is connected to its output.
2. Build the power/IO perfboard (PCB1): PTC fuse F1 on VBUS, C1 1000 µF across the 5 V rail, D1 into the ESP32 5V pin, R1/R2 10 k pull-ups to 3V3, D2 for the RFID level shift, R3 220 Ω in the servo signal, C5 across the button. One star ground point.
3. Wire the boards and parts to the ESP32:

   | Part | ESP32 GPIO |
   | --- | --- |
   | ULN2003 IN1 / IN2 / IN3 / IN4 | 25 / 26 / 27 / 33 |
   | Servo signal (via R3) | 13 |
   | A3144 hall OUT (R1 to 3V3) | 32 |
   | RFID TX (via D2, R2 to 3V3) | 16 |
   | Feed button to GND | 4 |
   | Status LED (via R4) | 23 |
   | WS2812B light bar DIN (via R5) | 18 |

4. Solder the stock reader coil to the reader for now. You will wind the final antenna in Stage 7.
5. Leave the USB-C supply unplugged.

**Check:** with the multimeter, no short between +5V, +9V or 3V3 and GND (reads above 100 Ω once the caps charge).

---

## Stage 5: Flash firmware and bring it up on the bench

### 5.1 Set up the firmware once

1. Install VS Code and the **PlatformIO IDE** extension.
2. Clone the repo: `git clone https://github.com/NicSten/Cat_Feeder.git` and open `firmware/feeder`.
3. Copy `include/secrets.h.example` to `include/secrets.h` and fill in your Wi-Fi name and password. This file stays on your computer (it is git-ignored).
4. If your time zone is not US Central, change `TZ_INFO` in `include/config.h`.
5. If the ESP32 does not appear as a serial port, install the CP210x or CH340 USB driver (whichever chip is on your board).

### 5.2 Phase 1: core feeding

Flash with the 5 V rail **off** and the ESP32 on micro-USB only:

```
pio run -e phase1 -t upload
pio device monitor        # 115200 baud
```

If the upload hangs at `Connecting…`, hold **BOOT** on the board until it starts writing. You should see `== Cat Feeder MVP ==`. Then work through the [bring-up table](electronics-build-manual.md#bring-up) rows 1–9, one at a time:

| Do | Pass |
| --- | --- |
| Bench supply 5.0 V, 500 mA limit, ESP32 and motor unplugged | Draw under 50 mA; +9V reads 9.0 V |
| 5 V rail on, unplug and replug micro-USB | Board stays up, nothing gets warm |
| `hall`, wave the flag axle magnet past the sensor | `MAGNET` only within ~3 mm |
| Plug in the motor, limit 1.5 A, `jog 679` | Shaft turns 60° smoothly |
| `home`, then wave the flag magnet past the sensor while the motor turns | Motor stops at the magnet; `status` shows `homed=1` |
| `feed 6`, waving the magnet past the sensor once per turn | One full turn, no `jam?` fault |
| Press the FEED button | One portion; the status LED goes solid while moving |

If the motor buzzes without turning, the IN1–IN4 order or the motor colour order is wrong.

### 5.3 Phase 2: cat access

```
pio run -e phase2 -t upload
```

| Do | Pass |
| --- | --- |
| Plug in the reader; hold a chip (or test FDX-B tag) at the coil | Draw rises 100–200 mA |
| Plug in the servo **without its horn**: `servo 20`, `servo 88`, `lid auto` | Moves slowly both ways, goes quiet ~1 s after stopping |
| `learn`, present your cat's chip | `[rfid] learned 985…` |
| Present a different tag | `NOT allowed`, the servo moves to closed |
| Switch to the USB-C 5 V 3 A adapter; `feed 4` while triggering the lid | No reset (the banner does not reprint) |

### 5.4 Phase 3: local web page

```
pio run -e esp32dev -t upload
```

On your phone, on the same Wi-Fi, open `http://catfeeder.local` (or the IP that `status` prints). Press **Feed now** and check the rotor turns.

**Check:** every row above passed. Do not install anything in the printed body until they do.

---

## Stage 6: Mechanical assembly

Unplug power before each step. Keep [CF-E-002](../electronics/drawings/CF-E-002_placement.pdf) open for where each board and cable goes.

### 6.1 Electronics into the base

1. Screw the ESP32 to the 4 M2 standoffs in the rear bay (4 × M2×5). Fit the USB-C breakout with its socket in the rear-wall cutout (2 × M2×5).
2. Fix PCB1, the ULN2003 and the MT3608 to the inside of the **bay cover (03)** with foam tape, as in CF-E-002 view C.
3. Fit the feed button and status LED in the rear-wall holes.
4. Put the FDX-B reader in its pocket under the front right of base front. Leave the RFID cover off for now.
5. Lay the servo + RFID harness (W2, W4) in the 8 × 5 mm underside channel at x = 88, through the drop hole, into the bay. Keep it away from the motor cables. Do not tape the channel closed yet.

### 6.2 Metering unit

1. Put a **rotor (16)** into **housing right (15)**, close it with **housing left (14)**, and fasten with 4 × M3×25 from the left side.
2. Push the **flag axle (17)** through the left wall into the rotor's D-socket.
3. Fit the A3144 into the **hall bracket (21)**, flat face toward the flag, and screw the bracket to the left face (2 × M3×8). The sensor should sit about 2–3 mm from the magnet as it passes.
4. Drop the **TPU wiper (18)** into its slot at the inlet.
5. Bolt the 28BYJ-48 to the right face (2 × M3×6; longer screws push through the thin floor of the insert hole into the rotor bore). Its shaft engages the rotor.
6. Fit the 30 cm motor extension lead.

**Check:** turn the motor shaft by hand: the rotor turns, the wiper brushes the vanes lightly, nothing binds.

### 6.3 Tower

1. Bolt the metering housing under the tower deck (4 × M3×6 from above).
2. Feed the stepper and hall cables (W1, W3) down through the Ø14 cable hole at the back of the tower **before** the tower goes on.
3. Fasten the **tower (13)** to base rear with 4 × M3×8 from inside the bay.
4. Connect the motor and hall to the electronics. Run `home` and `feed 1` once with the cover off to confirm.

### 6.4 Hood, antenna, lid and servo

1. **Antenna:** for the first build, keep the stock reader coil and tape it inside the coil frame groove. Winding a custom loop is optional (see Stage 7). Bring the coil leads through the Ø5 hole to the reader pocket.
2. Press the **coil cover (08)** onto the **coil frame (07)**, then fix the frame to the hood shell ledges with **4 × M3×12 nylon screws** (metal screws here cut RFID range).
3. Put the stainless bowl in its recess in the base.
4. Fit the **lid shell (09)** with its **lid right plate (10)** (3 × M3×10 **countersunk**: the plate runs 1 mm from the hood wall, so the heads must sit flush). Mount the lid's left side on the hood with the M5×20 pivot, washers and nyloc: snug, but the lid must still swing freely.
5. Seat the **servo coupler (11)** on the lid hub so its magnets grab the lid plate magnets and the dowel centres it.
6. Fit the **hood right wall (06)** with 6 × M3×8.
7. **Servo:** trim a single-arm horn to 11 mm. Run `servo 20` (open), then push the horn into the coupler with the lid fully open. Screw the servo to the right wall with its 2 self-tapping screws. Drop its lead through the Ø8 hole into the base channel.
8. Glue the 2 WS2812B pixels behind the light-bar slot with a diffuser strip in front (opal acrylic or natural PETG, ~64 × 8 × 2 mm). Run the light-bar cable (W8) with the servo cable.
9. Screw the hood tabs to the base (4 × M3×8). The two front tabs sit under the coil-frame ledge with about 20 mm of headroom: turn them with the short arm of a 2.5 mm L-key.
10. Stick the TPU bumper strip on the lid's leading edge (recommended against pinching).

**Check:** `lid close`, `lid open`, `lid auto`. The lid closes slowly, seals the bowl, and you can push it open by hand against the magnets without forcing the servo.

### 6.5 Chute and close up

1. Slide the **chute (12)** down through the hood's rear opening until it rests under the housing outlet.
2. Tape the underside cable channel closed. Fit the RFID cover (2 × M3×6).
3. Check no wire touches the rotor, the flag or the lid sweep. Then fit the bay cover (4 × M3×8).

### 6.6 Skins (v2 exterior)

1. Glue the two **hood skin halves (22, 23)** along the centre seam with 5-minute epoxy. Tape them while it cures.
2. Lower the joined skin over the hood and fasten it with 6 × M3×12 from below into its tab inserts.
3. Drop the **column lower sleeve (24)** over the tower into the plinth groove (no screws).
4. Set the **hopper (19)** on the tower deck, slide the **column upper sleeve (25)** down over it until its lip sits in the lower sleeve, then fit the **cap (20)**.

**Check:** cap, upper column, hopper and lower column all lift off without tools, and the chute is reachable through the tower front for cleaning.

---

## Stage 7: Calibrate

1. **Lid angles.** `servo 20` and `servo 88`. Adjust until open is fully open (nested in the canopy) and closed seals the bowl. Put the numbers in `LID_OPEN_DEG` and `LID_CLOSED_DEG` in `include/config.h`, reflash, then `lid auto`.
2. **Home position.** `home`, then look down the hopper throat. If a pocket is not lined up with the throat, set `HOME_OFFSET_STEPS` and reflash.
3. **Portion size.** Fill the hopper with your cat's kibble. Put a container under the bowl position, `feed 32`, and weigh it. 32 portions should be about 1 cup (≈7.4 mL each; expect ±10–15 % per portion). Only change `spp N` if you want a different effective portion.
4. **Motor skips with a full hopper?** Lower `STEP_RATE_HZ` to 350.
5. **RFID range.** Hold the cat's chip (or the tag) where the cat's neck will be, about 5–10 cm into the window. If it reads only at 1–2 cm, the coil is mistuned or the motor cables are too close. Move bundles apart, confirm the frame screws are nylon. If you wind your own loop in the groove (≈150 × 101 mm, 0.3–0.4 mm enamelled wire), match the inductance of the stock coil.

---

## Stage 8: First run

1. **Without the cat, one full day.** Set your schedule: `sched clear`, then e.g. `sched add 07:00 4` and `sched add 18:00 4` (4 portions = 1/8 cup). Watch at least one scheduled feed happen and check the bowl.
2. **Restart test.** Pull the USB-C plug and put it back. The feeder should re-home, keep its schedule and chips, and not feed an extra meal.
3. **Lid test with a stranger tag.** With your cat's chip learned, hold a different tag in the window: the lid closes slowly and reopens ~5 s after the tag leaves.
4. **With the cat.** Leave the lid on `lid open` (hold open) for the first few days so the cat gets used to the feeder, then switch to `lid auto`.
5. **Stability.** The feeder can tip if a cat climbs on it (the 20 N push target is not met). If your cat climbs, screw the base to a board or mat, or add a wall strap.

Record each result in [`MVP_VALIDATION.md`](MVP_VALIDATION.md).

**LED meanings:** short heartbeat = OK, slow blink = no Wi-Fi, solid = moving, fast blink = fault. Front light bar: green = allowed cat, red = lid closed against another cat, blue = dispensing, amber blink = fault.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| USB-C adapter gives 0 V | Breakout has no 5.1 kΩ CC resistors | Add 5.1 kΩ from CC1 and CC2 to GND |
| Board resets when the servo moves | Weak adapter or missing C1/C2 | Use a 5 V **3 A** supply, check C1 and C2 |
| Motor buzzes, does not turn | IN order or motor plug order wrong | Re-check IN1–IN4 against GPIO 25/26/27/33 |
| `jam?` fault | Kibble jam, or hall never sees the flag | Clear the throat, check magnet-to-sensor gap, hold FEED 2 s to re-home |
| Short RFID range | Coil mistuned, metal near the coil, motor noise | Nylon frame screws, separate the cable bundles, match coil inductance |
| Lid hums | Servo not detaching | Make sure you flashed phase 2 or newer; `lid auto` |
| Portions vary a lot | Kibble bigger than ~14 mm bridges at the throat | Use smaller kibble, or a small-kibble rotor (CAD parameter) |
| `catfeeder.local` does not open | Phone on another network, or mDNS blocked | Use the IP shown by `status` |

## Cleaning and upkeep

- The food path lifts out without tools: cap, column upper, hopper, column lower, then the chute. Hand-wash only (no dishwasher).
- Swap the rotor and chute about once a year; FDM layer lines trap oil. A spare rotor is already in the print list.
- Replace the desiccant pack in the cap when it saturates.
