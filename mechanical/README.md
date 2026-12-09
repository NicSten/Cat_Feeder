# Microchip Cat Feeder: Parametric 3D Model

ESP32 + USB-C · 1/32-cup portions · 134.2 kHz FDX-B RFID lid lock · 21 printed parts · no supports.

Everything is generated from `feeder.py` (CadQuery). To change something, edit the `P = dict(...)` parameter block, then run:

```
pip install cadquery trimesh manifold3d shapely networkx rtree
python3 build.py out      # parts, checks, STL/STEP, report.json (~30 s)
python3 render.py out     # renders
```

## Folders
| Folder | Contents |
|---|---|
| `stl/` | One STL per printed part, **already oriented for printing** (bed = Z0) |
| `step/` | `cat_feeder_assembly.step` (all parts plus red keep-out volumes for the purchased parts), plus one STEP per part in assembly position |
| `renders/` | Assembly (lid open and closed), rear, exploded, two cross-sections, print-orientation sheet |
| `report.json` | Machine-readable verification results |

## Key numbers
| Item | Value |
|---|---|
| Portion | 1/32 US cup = **7.39 mL**. Modeled pocket = **7.394 mL** (+0.04 %) |
| Rotor | 6 pockets, Ø48.3 × 36 mm, hub Ø20, 3.2 mm vanes, R3 root fillets. **60° of rotation = 1 portion** |
| Hopper | **2.01 L** (funnel 74 mm at ≥55° plus 77 mm straight section) |
| Feeding window | 140 × 91 mm, tilted 31°. The antenna loop runs around it (≈150 × 101 mm coil centreline) |
| Bowl | Standard stainless bowl, Ø115 top / Ø90 base / 40 deep (parameters) |
| Lid | Pivots about the bowl-rim axis and rotates 68°. It closes from the top-rear, downward over the front |
| Overall size | 210 W × 306 D × ~415 H mm |
| Largest print | Base front, 210 × 219 × 30. Every part fits a 220 × 220 × 250 bed |

## How it works
Kibble flows from the hopper through a 36.8 × 34.2 mm throat into the rotor. The rotor turns, and as it does the top of the rotor moves toward the cat. A TPU wiper strikes off the overfill at the front edge of the inlet. Each pocket then dumps through the bottom outlet onto a 45° trough, which passes through the back of the hood and drops kibble into the rear of the bowl.

The cat puts its head through the window. The antenna coil sits in a groove in the gold frame around that window. When the wrong chip is read, the servo rotates the curved lid forward and down over the bowl. Fully closed, the bowl is sealed: the fixed canopy covers 0–118°, the lid covers 114–180°, and the lid's side plates fill the side gaps. When the lid opens, it nests inside the canopy.

The servo drives the lid through a **magnetic breakaway coupling**: two 6 × 3 mm magnet pairs plus a 3 mm dowel. If a cat forces the lid, the coupling slips instead of stripping the servo or pinching the cat.

## Bill of materials (purchased)
| Qty | Item | Used in |
|---|---|---|
| 39 | M3 heat-set insert, Ø4.0 hole × 6 deep (e.g. Ruthex M3×5.7) | base front 9, base rear 4, tower 4, housing 12, hood 10 (full BOM: Cat Feeder BOM sheet) |
| 4 | M2 heat-set insert (Ø3.2 × 4) | ESP32 standoffs. USB-C board uses 2 more |
| ~40 | M3 SHCS, 8–25 mm (lengths noted below) | all joints |
| 1 | M5 × 20 screw + nyloc + 2 washers | left lid pivot |
| 1 | 3 × 10 mm steel dowel | lid / coupler centring |
| 5 | 6 × 3 mm N52 disc magnets | lid coupling (4, opposite poles facing), homing flag (1) |
| 1 | 28BYJ-48 5 V stepper (+ ULN2003) | rotor drive |
| 1 | SG90 / MG90S servo, **single-arm horn trimmed to 11 mm**, 2 × M2 self-tap | lid |
| 1 | A3144 or SS49E hall sensor (TO-92) | rotor home |
| 1 | 134.2 kHz FDX-B reader module (e.g. WL-134) + coil | RFID |
| 1 | ESP32 DevKitC (55 × 28) | control |
| 1 | USB-C breakout (2 × M2 holes, 13 mm pitch) | power |
| 1 | Stainless cat bowl Ø115 × 40 | bowl |
| ~1.1 m | 2 mm silicone cord | hopper lid gasket |
| 6 | 12.5 mm self-adhesive rubber feet | base |
| — | Steel shot (~0.8 kg) or sand | ballast channels |
| 1 | Desiccant pack (≈40 × 30 mm) | hopper lid cage |

## Print settings (all parts: **supports OFF**)
| # | Part | Material | Orientation (as exported) | Layer | Walls | Infill |
|---|---|---|---|---|---|---|
| 01 | base_front | PETG | upright | 0.24 | 4 | 25 % gyroid |
| 02 | base_rear | PETG | upside-down (top on bed) | 0.24 | 4 | 25 % |
| 03 | base_rear_cover | PETG | flat | 0.2 | 3 | 30 % |
| 04 | rfid_cover | PETG | flat | 0.2 | 3 | 30 % |
| 05 | hood_shell | PETG or ASA | left wall on bed | 0.2 | 3 | 20 % |
| 06 | hood_side_right | PETG or ASA | inner face on bed | 0.2 | 4 | 40 % |
| 07 | coil_frame | PETG or ASA | back face on bed | 0.2 | 3 | 30 % |
| 08 | coil_cover | PETG or ASA | flat | 0.2 | 2 | 100 % |
| 09 | lid_shell | PETG | left plate on bed | 0.2 | 3 | 30 % |
| 10 | lid_side_right | PETG | magnet face on bed | 0.2 | 4 | 50 % |
| 11 | servo_coupler | PETG | cone face on bed | 0.12 | 4 | 100 % |
| 12 | chute | **PETG, food-safe** | floor on bed | 0.2 | 3 | 20 % |
| 13 | tower | PETG | **deck on bed** (upside down) | 0.24 | 3 | 15 % |
| 14/15 | housing L/R | **PETG, food-safe** | outer wall on bed, split face up | 0.16 | 4 | 40 % |
| 16 | rotor | **PETG, food-safe** | socket end on bed | 0.12 | 4 | 60 % |
| 17 | flag_axle | PETG | flag on bed | 0.12 | 4 | 100 % |
| 18 | wiper_flap | **TPU 95A** | flat | 0.2 | — | 100 % |
| 19 | hopper | **PETG, food-safe** | **upside down** (top rim on bed) | 0.24 | 2 (=2.4 mm) | 15 % |
| 20 | hopper_lid | PETG | top face on bed | 0.2 | 3 | 20 % |
| 21 | hall_bracket | PETG | mounting face on bed | 0.16 | 4 | 100 % |

Food-contact parts are the hopper, housing, rotor, chute and wiper. Use a food-safe PETG and a stainless or brass nozzle (not standard brass if lead is a concern). Hand-wash only: FDM layer lines trap oils, so swap the rotor/chute every year or so. The cat actually eats from the **stainless bowl**, not from printed plastic.

## Assembly order
1. Press in all heat-set inserts.
2. **Bases:** join base_front and base_rear at the 45° scarf with 3 × M3×16 from below. Fill the ballast channels and tape them closed. Stick on the feet.
3. **Electronics:** mount the ESP32 and USB-C board in the rear bay, then fit the cover (4 × M3×8). Mount the RFID reader in its front pocket, then the cover (2 × M3×8).
4. **Metering:** put the rotor in housing_right, fit housing_left, and fasten 4 × M3×25 through from the left. Push the flag_axle through the left wall into the rotor D-socket. Fit the hall_bracket (2 × M3×10). Drop the TPU flap into its slot. Bolt the stepper to the right face (2 × M3×8).
5. **Tower:** bolt the housing under the deck (4 × M3×10 from above), then fasten the tower to base_rear (4 × M3×12 from inside the bay).
6. **Hood:** wind the coil in the coil_frame groove, press on the coil_cover, and bolt the frame to the hood_shell ledges (4 × M3×12). Put the bowl in its recess. Fit the lid (M5 pivot on the left). Seat the coupler with its magnets attracting the lid hub. Fit hood_side_right (6 × M3×12) and the servo. Screw the hood tabs to the base (4 × M3×10).
7. **Last:** slide the chute down through the hood's rear opening until it rests under the housing outlet, then set the hopper on the deck and fit the lid.

## Verification results
| Check | Result |
|---|---|
| Solid validity | All 21 parts are valid single solids, and every STL is watertight |
| Pocket volume | 7.394 mL vs 7.393 mL target (bisection on the real filleted solid) |
| Static interference (all part pairs + keep-outs) | **0** |
| Lid sweep (9 positions, closed → open) vs every part | **0** |
| Rotor sweep (7 positions over 60°) vs housing, tower, hopper | **0** |
| Rotor vs TPU wiper | 6–9 mm³ engagement at 10–20° (intended wipe, 0.8 mm) |
| Bed fit (220 × 220 × 250) | All parts fit |
| Overhangs > 45° | ≈0 on every part. Horizontal holes are teardrops |
| Bridges | All ≤ 12.5 mm real span (feet pockets, 8 mm cable channels, Ø6.5 counterbores). The script reports 16.6 mm on base_front, but that is an L-shaped 8 mm channel junction measured as one region. On the hopper it reports 34 mm, which is a 1.9 mm² meshing sliver, not a real bridge |

## Deviations from the original prompt (and why)
- **6 pockets, not 8.** With 8 pockets, a 36 mm rotor gives a 16 mm pocket mouth, which is too narrow for 12 mm kibble and causes jamming. With 6 pockets the mouth is 22 mm.
- **Chute at 45°, not ≥50°.** 50° would add about 30 mm of tower height. Dry kibble's angle of repose is about 30–35°, so 45° on smooth PETG still slides reliably.
- **No 608 bearing.** At this speed, PETG running in a printed PETG bushing is fine.
- **Twist-lock hopper lid → press-fit lid** with a gasket cord and a locating lip.
- **Stability target not met.** The 20 N push-at-top requirement fails. Estimated tip forces at the hopper top (2 L of kibble, ballast empty): **~7 N sideways, ~8 N rearward, ~13 N forward.** Filling the ballast channels with steel shot adds about 2 N. For a cat that climbs, screw the base to a board or mat, or add a wall strap. Lowering the tower would mean a shallower chute.

## Risks to watch
- **Portion accuracy.** Kibble is irregular, so expect ±10–15 % per portion. Calibrate by weight in firmware: dispense 32 portions and weigh them.
- **Kibble larger than about 14 mm** may bridge at the throat. A small-kibble rotor is just a parameter change.
- **Lid pinch.** At the end of its stroke the lid's leading edge lands on the front sill. Use low servo speed, the magnetic slip coupling, and close only after the reader loses the authorized tag for more than 1 s. A soft TPU strip glued on the leading edge is recommended.
- **Servo standoff.** `servo_standoff_top = 88` assumes a trimmed SG90 horn. Measure your horn stack and adjust that parameter.
- **RFID range.** Keep metal screws out of the coil frame zone except the 4 frame screws. Swap those for nylon if read range is short.
