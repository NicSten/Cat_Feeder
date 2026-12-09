# Industrial design review: v1 → product

_2026-12-09. **Status: Concept A is built into the CAD as v2 (see below).** Scope: exterior form, CMF, touchpoints and manufacturability. The mechanism, clearances and internal dimensions are treated as fixed._

![Current vs concepts](renders/comparison.png)

## 1. Why v1 reads as "primitive"

The engineering is solid. The look comes from a handful of specific things, and none of them are deep:

1. **Four unrelated primitives.** A slab, a box hood with an angled picture frame, a square neck, and a clear cube on top. They share no radius, no proportion and no alignment, so each part reads as its own print and not as one object.
2. **A top-heavy silhouette.** The widest volume, the 140 × 140 hopper, sits at the top on a 110 mm neck, and it overhangs the base at the rear by 14 mm. It *looks* like it will tip, and it does (≈7 N). Here the form problem and the engineering problem are the same problem.
3. **Every edge is a sharp 90°.** Nothing says "made on purpose" like a consistent radius family, and nothing says "prototype" like square edges.
4. **Function is exposed where it shouldn't be:**
   - The **chute** is visible and reachable in the gap between the hood and the tower (paws and crumbs).
   - The **servo and magnetic coupler** hang off the right side at X = 106 mm, past the base edge (105). A cat will bat at it, and the breakaway joint is right there.
   - **Screw heads** sit on the front face of the antenna frame, and the hood's base tabs are screwed on top of the base.
5. **Color is assigned per part, not per meaning.** Gold frame, grey base, white tower, clear hopper. A product uses one body color, one "technical" color for the interface, and lets material tell you what is food path.
6. **The clear hopper shows the funnel geometry.** You see a jumble of internal planes, not food. People want to know the level, not see the funnel.
7. **Parting lines fall wherever the split was convenient.** The base scarf, the hood shell / right side split on a visible face, and the lid/hood steps. Seams should land on intentional lines (shadow gaps, reveals, color breaks).
8. **No touchpoint affordances.** There's no grip on the hopper lid, no status feedback, no carry point, and no obvious bowl-removal path.

## 2. Design principles applied

- **Form follows the mechanism.** The new hood arch is **concentric with the lid pivot** (R105 about the bowl-rim axis), so the outside shape *is* the lid's motion. That's honest, and it's why it looks resolved.
- **One radius family:** R34 plan corners on the column, R42 on the plinth, R14 on profile corners, R8 on side edges, and ≥ R3 on anything a cat touches.
- **Low and planted:** a dark plinth with a 6 mm shadow-gap foot visually lowers the product and grounds it. The plinth now covers the full hopper footprint.
- **Hide the machine, show the status:** the chute, servo, coupler and screws are all enclosed. A slim light bar above the window shows reader state (allowed / denied / dispensing), and a smoked slot shows the food level.
- **The interface is dark:** the antenna bezel is charcoal. It frames the cat's "doorway", hides whisker grime, and visually explains where the chip reader is.

## 3. Concepts

All concepts wrap the **unchanged v1 mechanism**. An OpenCascade boolean check (`concepts/check_occ.py`) puts every mechanism part and keep-out inside each new envelope with **0 mm³ outside**. That covers the rotor, housing, chute, wiper, hopper, hopper lid, lid (open and closed), coupler, coil frame and cover, stepper, servo, ESP32 and bowl. The only exceptions are the base corners, which get rounded (see §5), and the RFID bottom cover. That cover already sits 1.6 mm below the base underside in v1 and clears the floor on the feet.

### Concept A: "Arch & Column" (recommended)
![A front](renders/A_oat_front.png)
![A rear](renders/A_oat_rear.png)

- The arch hood is concentric with the lid axis. The bezel is flush with the hood face, with a light bar above it.
- The column has R34 corners. A **flush cap** (the hopper lid) has a rear lift scoop. A smoked level slot runs on the front.
- Charcoal plinth with a shadow-gap foot.
- Colorways: **Oat / Charcoal** (above) and **Sage / Oat** (`renders/A_sage_front.png`).
- Envelope 220 W × 338 D × 421 H mm (v1: 210 × 306 × 415).

### Concept B: "Monolith"
![B front](renders/B_front.png)

- One soft block with a recessed feeding alcove and a warm-tone cap. It reads as the most "appliance", is the easiest to wipe clean, and hides everything.
- **Trade-off:** it's big (≈30 L envelope vs ≈18 L for A) with a lot of empty volume. It only makes sense paired with a **shorter, wider hopper** that fills the block. That would bring the height to about 340 mm and largely fix the tip-over issue, but it changes the hopper geometry, so it's your call.

## 4. What changes and what doesn't

| Unchanged (engineering) | Reshaped (exterior only, same interfaces) |
|---|---|
| Rotor, housing halves, wiper, flag axle, hall bracket | Hood shell + right side → arch skin, ±110 wide (now encloses the servo) |
| Chute path and 45° slope | Tower walls → column skin, R34 |
| Hopper interior funnel, throat, deck height | Hopper outside → upper column (lifts off at the deck line) |
| Lid, lid axis, 68° stroke, breakaway coupler | Hopper lid → flush cap with lift scoop |
| Coil frame, groove, window 140 × 91 at 31° | Base → plinth 220 × 338, R42 corners, shadow-gap foot |
| Bowl position and rim height (70 mm) | Gold frame → charcoal bezel. New light-bar slot |

## 5. Manufacturability (FDM now, molding later)

- **Bed fit is the main constraint.** The hood skin at 220 W is exactly the bed width. Options: (a) move the servo about 3 mm inboard via `servo_standoff_top` (needs a horn-stack check), giving 214 W; or (b) split the hood on the centreline, hidden under the bezel and arch reveal. I'd do (a).
- **Use the column seams.** At 370 mm it can't print in one piece. Split it at the **deck line (Z ≈ 260)**, so the upper column *is* the hopper and lifts off for refilling and washing. That makes the parting line functional instead of a seam.
- **Plinth:** keep the existing 45° scarf between base front and rear, but land it under the hood/column junction so it's mostly hidden. Rounding the corners to R42 means moving the **corner foot pockets (and any inserts near the corners) inboard by about 10 mm**. That needs checking in `make_base_front/rear`.
- **Radii vs orientation:** R8 side fillets on the hood become overhangs on the bed face if it prints on its side. Use a 45° chamfer on bed-facing edges and fillets on the rest, or print the hood skin front-face-up.
- **Visible surface quality:** use 0.12–0.16 mm layers on skins, keep large cosmetic faces vertical, put a textured PEI finish on bed faces, iron the cap top, and use a **matte** PETG/ASA (gloss white shows every layer line).
- **Fasteners:** none on any front or top face. The skins fix from below through the plinth or with snap hooks, and the bezel retains from behind.
- **If it goes to injection molding:** 2.0–2.5 mm nominal walls, 1–2° draft on the column and hood (pull direction ±Z for the column, ±X for the hood), parting lines at the plinth shadow gap and cap line, and no undercuts in the window. The light bar becomes a light pipe.
- **Cat safety:** exterior edges ≥ R3, and no 3–10 mm gaps around the lid sweep (paw and whisker traps). The light bar should be low-brightness and non-flashing.

## 6. Decisions needed

1. Concept **A** or **B** (B implies a hopper redesign), and which colorway.
2. OK to reshape the exterior parts in `feeder.py` as listed in §4, with the full check suite re-run?
3. Servo 3 mm inboard (214 W hood) or split hood (220 W)?
4. Add a status LED / light pipe to the electronics (one WS2812 or 2 LEDs behind the bar)?

## Files
- `concepts/concept.py`: concept skins built from `mechanical/source/feeder.py` coordinates.
- `concepts/check_occ.py`: containment check (mechanism parts vs. new envelopes) → `concepts/containment.json`.
- `concepts/open_concept.py`: Concept C meshes (writes `concepts/out/open/`).
- `concepts/brender.py` + `concepts/scenes/*.json`: Blender/Cycles studio renders (`pip install bpy cadquery trimesh shapely`).

## 7. v2: Concept A in the real CAD

![v2 front](renders/v2_front.png)
![v2 rear](renders/v2_rear.png)

Built in `mechanical/source/feeder.py` (parts 01, 02, 20 reshaped; 22–25 new). Every check passes: 0 static interferences, 0 lid-sweep hits and pocket 7.394 mL, and all 25 parts fit the bed without supports. Calls I made, open for review:

- **Hood width 218 with the servo left where it is.** The skin wall is thinned to 1.2 mm behind the servo body (0.2 mm air gap to the keep-out), so I didn't have to touch `servo_standoff_top`. The skin prints as two halves on their side faces, so bed width isn't a limit.
- **45° soft bevels instead of R8 fillets** on the hood side edges. Those edges sit on the bed, where a fillet would overhang.
- **Column corner R28, not R34.** At R34 the hopper's square corners poke through.
- **The column lower sleeve has no screws.** It sits in a plinth groove so it lifts off and you can reach the chute for cleaning.
- **The hood skin halves are glued** at the centre seam and screwed to the plinth from below (6 × M3).

## 8. Concept C: open sides (render only)

![C](renders/C_front.png)

Same v2 body, but large smoked-clear windows in the hood sides and a ring-and-spoke inner side wall, so the cat can see out to both sides while eating and the space feels less like a tunnel. The panels keep paws out of the lid sweep. Building it means redesigning the inner hood side walls (`05`, `06`), which carry the lid pivot and the servo. Script: `concepts/open_concept.py`.
