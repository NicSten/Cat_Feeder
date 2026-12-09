# Cat Feeder: Project Status

_Last updated: 2026-12-09_

## Goal
An automatic dry-food cat feeder:
- Dispenses in 1/32-cup increments.
- Powered over USB-C, controlled by an ESP32.
- Reads each cat's 134.2 kHz microchip and closes a lid over the bowl when the wrong cat shows up.
- 3D-printed, designed so nothing needs supports.

## Where we're at

Software work is currently limited to **Phase 1 (MVP)**. Competitor features and
owner-wishlist features are separately locked; see [FEATURE_PHASES.md](FEATURE_PHASES.md)
and [MVP_VALIDATION.md](MVP_VALIDATION.md). Product design remains with Claude.
| Phase | Status | Notes |
|---|---|---|
| 1. Mechanical design | **Done (v1)** | 21 printed parts. Parametric CadQuery source in `source/feeder.py` |
| 2. Design verification | **Done (v1)** | 0 part interferences (static, lid sweep, rotor sweep). Pocket = 7.394 mL. All parts fit a 220×220×250 bed with no supports |
| 3. FreeCAD model | **Done** | `Cat Feeder Assembly.FCStd` (rebuild with `build_assembly.FCMacro`) |
| 4. BOM | **Done** | "Cat Feeder BOM" Claude Sheet: 54 lines, prices still blank |
| 5. Order parts | Not started | Fill in prices and tick "Have it" in the BOM sheet |
| 6. Print + fit check | Not started | Print rotor + housing + flap first to test portioning before the big parts |
| 7. Electronics / wiring | **Designed (MVP)** | Wiring CF-E-001, placement CF-E-002, BOM + bring-up in `docs/electronics-build-manual.md`. Not yet built |
| 8. Firmware | **Hardening in progress** | Host tests cover settings, command validation, bounded feeds, RFID field widths, and restart/clock guards. ESP32 build currently blocked by registry network policy; untested on hardware |
| 9. Calibration + testing | Not started | Weigh 32 portions, tune steps/portion; RFID read range; lid safety |
| 10. App + cloud software | **Phase 1 local prototype tested** | `software/`: browser app, SQLite API, HTTP simulator, revisioned schedule/cat settings, push outbox. ESP32 transport/config application, HTTPS deployment, and real phone push delivery remain |

## Key design numbers
- Rotor: 6 pockets, Ø48.3 × 36 mm, **60° = one 1/32-cup portion (7.39 mL)**
- Rotor axis at (Y 150, Z 228). Lid axis at the bowl rim (Z 70), bowl centre.
- Hopper 2.0 L. Overall 210 W × 306 D × ~415 H mm. About 1.75 kg PETG.
- Feeding window 140 × 91 mm. Coil loop ≈150 × 101 mm.
- Lid: rotates 68°, closes from the top-rear, downward over the front. Driven by an MG90S through a magnetic breakaway coupler.

## Open issues / decisions
- [ ] **Tip stability:** about 7 N side push at the top tips it over (target was 20 N). Options: fill the ballast, screw the base to a board, or use a shorter/wider hopper (~340 mm tall).
- [ ] **RFID coil:** the module's coil probably needs rewinding to fit the frame groove. Match the module's specified inductance.
- [ ] **Servo stack:** `servo_standoff_top = 88` assumes a trimmed horn. Measure the real one.
- [ ] **Lid pinch at end of stroke:** close slowly, close only after the tag has been lost for more than 1 s, and consider a soft TPU strip on the edge.
- [ ] Portion accuracy will be ±10–15% with irregular kibble. Calibrate by weight.

## Change log
- 2026-12-09: MVP electronics added: 9 V boost for the FDX-B reader, diode level shift on RFID TX, SS14 back-feed diode, PTC fuse. CAD still needs button/LED holes in the base_rear rear wall.
- 2026-12-08: v1 design generated. Then fixed:
  - teardrop hole direction
  - housing printed outer-face down; hall sensor moved to a separate bracket
  - 45° scarf joint between the two bases
  - hopper printed upside down
  - servo rail mount and cone coupler seat
  - lid rib screw holes (M3 thread-forming)

## Where things live
- **This Claude Project:** status, README, project instructions, and the parametric source (`source/feeder.py`, `build.py`, `render.py`).
- **BOM:** the "Cat Feeder BOM" Claude Sheet: https://claude.ai/artifact/L8kNPRYkPiCSRykuuAT2vS
- **CAD files (binary):** on Nic's PC at `C:\Users\nicst\Documents\Cat Feeder\`.

## Folder map (PC folder)
- `stl/`: print-ready STLs (already oriented)
- `step/`: per-part STEP files in assembly position
- `renders/`: assembly, exploded and section images
- `source/`: `feeder.py` (parameters + geometry), `build.py` (checks + export), `render.py`
- `README.md`: full design notes, print settings, assembly order, verification
- `Cat Feeder Assembly.FCStd`: FreeCAD assembly
