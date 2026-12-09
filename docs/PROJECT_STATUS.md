# Cat Feeder: Project Status

_Last updated: 2026-12-09_

## Goal
An automatic dry-food cat feeder:
- Dispenses in 1/32-cup increments.
- Powered over USB-C, controlled by an ESP32.
- Reads each cat's 134.2 kHz microchip and closes a lid over the bowl when the wrong cat shows up.
- 3D-printed, designed so nothing needs supports.

## Where we're at

Features ship in deployment phases: 1 core feeding, 2 cat access, 3 local web page,
4 cloud app (together the MVP); 5 and 6 are locked. See [FEATURE_PHASES.md](FEATURE_PHASES.md)
and [MVP_VALIDATION.md](MVP_VALIDATION.md).

| Step | Status | Notes |
|---|---|---|
| 1. Mechanical design | **Done (v2 exterior)** | 25 printed parts. v2 "Arch & Column" skins around the unchanged v1 mechanism. Parametric CadQuery source in `mechanical/source/feeder.py`. Review + renders in `design/` |
| 2. Design verification | **Done (v2)** | 0 part interferences (static, lid sweep, rotor sweep). Pocket = 7.394 mL. All 25 parts fit a 220×220×250 bed with no supports |
| 3. FreeCAD model | **Needs refresh (v1)** | `Cat Feeder Assembly.FCStd` on Nic's PC is v1. Re-export STEP from v2 and rerun `build_assembly.FCMacro` |
| 4. BOM | **Needs update (v2)** | "Cat Feeder BOM" Claude Sheet: 54 lines, prices blank. v2 adds 4 printed skins, 6 M3 inserts + 6 M3×12, ~1 kg more filament, a 12 mm button + 5 mm LED |
| 5. Order parts | Not started | Fill in prices and tick "Have it" in the BOM sheet |
| 6. Print + fit check | Not started | Print rotor + housing + flap first to test portioning before the big parts |
| 7. Electronics / wiring | **Designed (MVP)** | Wiring CF-E-001, placement CF-E-002, BOM + bring-up in `docs/electronics-build-manual.md`. Not yet built |
| 8. Firmware | **Phases 1–3 written** | `firmware/feeder`, one PlatformIO env per phase (`phase1` core feeding, `phase2` cat access, `phase3` web page). Host tests cover control, settings, schedule, lid rule, RFID and phase flags; CI compiles every phase. Untested on hardware |
| 9. Calibration + testing | Not started | Weigh 32 portions, tune steps/portion; RFID read range; lid safety |
| 10. App + cloud software | **Phase 4 local prototype tested** | `software/`: browser app, SQLite API, HTTP simulator, revisioned schedule/cat settings, push outbox. ESP32 transport/config application, HTTPS deployment, and real phone push delivery remain |

## Key design numbers
- Rotor: 6 pockets, Ø48.3 × 36 mm, **60° = one 1/32-cup portion (7.39 mL)**
- Rotor axis at (Y 150, Z 228). Lid axis at the bowl rim (Z 70), bowl centre.
- Hopper 2.0 L. Overall **218 W × 338 D × 417.5 H mm** (v2). About 2.8 kg filament (v1 was 1.75 kg).
- Feeding window 140 × 91 mm. Coil loop ≈150 × 101 mm.
- Lid: rotates 68°, closes from the top-rear, downward over the front. Driven by an MG90S through a magnetic breakaway coupler.

## Open issues / decisions
- [ ] **Tip stability:** v2 ≈8.6 N side / 11 N rear / 18 N forward push at the top (v1 ≈7 N side; target 20 N). Options: fill the ballast, screw the base to a board, or use a shorter/wider hopper (~340 mm tall).
- [ ] **RFID coil:** the module's coil probably needs rewinding to fit the frame groove. Match the module's specified inductance.
- [ ] **Servo stack:** `servo_standoff_top = 88` assumes a trimmed horn. Measure the real one.
- [ ] **Lid pinch at end of stroke:** close slowly, close only after the tag has been lost for more than 1 s, and consider a soft TPU strip on the edge.
- [ ] Portion accuracy will be ±10–15% with irregular kibble. Calibrate by weight.
- [ ] **v2 to verify on the first print:** hood-skin centre seam (glued butt joint, consider adding internal splice tabs), servo body to skin wall clearance is 0.2 mm + a 1.2 mm thinned pocket (check with the real servo), light-bar slot needs a light pipe/LED (electronics), column lower sits in the groove by gravity only.
- [ ] **Open-sides variant (Concept C render):** see-through hood sides need the inner hood side walls redesigned as a ring-and-spoke frame. Not in CAD.

## Change log
- 2026-12-09: **v2 exterior ("Arch & Column", Concept A from `design/DESIGN_REVIEW.md`).** Mechanism, internal dimensions and food-path parts unchanged.
  - Base → rounded plinth 218 × 338 (R42 corners, 45° shadow-gap chamfer), bay extended to y 232, feet moved inboard, **Ø12 feed-button + Ø5 LED holes in the rear wall** (CF-E-002), groove for the column.
  - New parts: hood skin L/R (arch concentric with the lid pivot, encloses servo + coupler + chute, light-bar slot above the window, 6 × M3 from below), column lower (tool-free, lifts off for chute cleaning), column upper (around the unchanged hopper, food-level slot).
  - Hopper lid → flush cap over the column with a rear finger scoop (seal, lip and desiccant cage unchanged).
  - Coil frame/cover now charcoal (CMF only).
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
