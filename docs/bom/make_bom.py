"""Generates docs/BOM.csv and docs/BOM.md for the whole feeder (v2 "Arch & Column").

    python3 docs/bom/make_bom.py

Edit the tables below, not the generated files. Printed-part grams come from
docs/bom/filament.json (see filament_estimate.py). Costs are rough USD street prices
(AliExpress / Amazon / Digi-Key class, late 2026) and are estimates, not quotes.
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
GRAMS = {k: v["grams"] for k, v in json.load(open(os.path.join(HERE, "filament.json"))).items()}

# filament price per gram (USD) by material key
FIL = {"PETG": 18 / 1000, "PETG-FS": 25 / 1000, "MATTE": 22 / 1000, "TPU": 28 / 1000}
FIL_NAME = {"PETG": "PETG", "PETG-FS": "PETG, food-safe (natural)",
            "MATTE": "Matte PETG or ASA", "TPU": "TPU 95A"}

# ---------------------------------------------------------------------------------------------
# 1. PRINTED PARTS: (part file, name, material key, colour, orientation, layer, walls, infill, notes)
# ---------------------------------------------------------------------------------------------
PRINTED = [
    ("01_base_front", "Base front (plinth)", "PETG", "Charcoal", "Upright", 0.24, 4, "25 % gyroid", "Largest footprint, 218 × 219 mm. 5 ballast channels"),
    ("02_base_rear", "Base rear (electronics bay)", "PETG", "Charcoal", "Upside down", 0.24, 4, "25 %", "Button + LED holes in rear wall"),
    ("03_base_rear_cover", "Bay cover", "PETG-FS", "Natural (hidden; on plate P09)", "Flat", 0.2, 3, "30 %", "Vent slots; ULN2003 + PCB1 stick to it"),
    ("04_rfid_cover", "RFID reader cover", "PETG", "Charcoal (hidden)", "Flat", 0.2, 3, "30 %", ""),
    ("05_hood_shell", "Hood shell (canopy + left wall)", "MATTE", "Oat (hidden by skin)", "Left wall on bed", 0.2, 3, "20 %", "PETG or ASA"),
    ("06_hood_side_right", "Hood right wall (servo mount)", "MATTE", "Oat (hidden)", "Inner face on bed", 0.2, 4, "40 %", "PETG or ASA"),
    ("07_coil_frame", "Coil frame / window bezel", "PETG", "Charcoal", "Back face on bed", 0.2, 3, "30 %", "Visible bezel; antenna groove"),
    ("08_coil_cover", "Coil cover", "PETG", "Charcoal", "Flat", 0.2, 2, "100 %", ""),
    ("09_lid_shell", "Lid shell", "MATTE", "Oat", "Left plate on bed", 0.2, 3, "30 %", "Visible when closed"),
    ("10_lid_side_right", "Lid right plate", "MATTE", "Oat", "Magnet face on bed", 0.2, 4, "50 %", "2 magnet pockets + dowel; 3 countersunk M3 holes"),
    ("11_servo_coupler", "Servo coupler", "PETG-FS", "Natural (on plate P09)", "Cone face on bed", 0.12, 4, "100 %", "2 magnet pockets + dowel"),
    ("12_chute", "Chute", "PETG-FS", "Natural", "Floor on bed", 0.2, 3, "20 %", "Food contact"),
    ("13_tower", "Tower", "PETG", "Charcoal (hidden by column)", "Deck on bed", 0.24, 3, "15 %", "230 mm tall"),
    ("14_housing_left", "Rotor housing left", "PETG-FS", "Natural", "Outer wall on bed", 0.16, 4, "40 %", "Food contact"),
    ("15_housing_right", "Rotor housing right", "PETG-FS", "Natural", "Outer wall on bed", 0.16, 4, "40 %", "Food contact; stepper mounts here"),
    ("16_rotor", "Rotor (6 × 7.39 mL)", "PETG-FS", "Natural", "Socket end on bed", 0.12, 4, "60 %", "Food contact; print 2 (spare)"),
    ("17_flag_axle", "Flag axle", "PETG-FS", "Natural (on plate P09)", "Flag on bed", 0.12, 4, "100 %", "Holds homing magnet"),
    ("18_wiper_flap", "Wiper flap", "TPU", "Any", "Flat", 0.2, 2, "100 %", "Food contact; TPU 95A"),
    ("19_hopper", "Hopper (2.0 L)", "PETG-FS", "Natural", "Upside down", 0.24, 2, "15 %", "Food contact; shows through level slot"),
    ("20_hopper_lid", "Cap (hopper lid)", "PETG", "Charcoal", "Top face on bed", 0.2, 3, "20 %", "Gasket channel + desiccant cage"),
    ("21_hall_bracket", "Hall sensor bracket", "PETG-FS", "Natural (on plate P09)", "Mounting face on bed", 0.16, 4, "100 %", ""),
    ("22_hood_skin_left", "Hood skin left", "MATTE", "Oat", "Outer side face on bed", 0.16, 3, "15 %", "Glued to right half at centre seam"),
    ("23_hood_skin_right", "Hood skin right", "MATTE", "Oat", "Outer side face on bed", 0.16, 3, "15 %", "Light-bar slot"),
    ("24_column_lower", "Column lower sleeve", "MATTE", "Oat", "Upside down", 0.2, 3, "shell", "228 mm tall"),
    ("25_column_upper", "Column upper sleeve", "MATTE", "Oat", "Upside down", 0.2, 3, "shell", "Food-level slot"),
]
EXTRA_PRINT = {"16_rotor": 1}   # spare copies

# ---------------------------------------------------------------------------------------------
# 2./3. PURCHASED: (section, ref, item, qty, unit, spec, source, cost_this_build, buy_cost, notes)
#   cost_this_build = share of the pack used here; buy_cost = what you actually pay for the
#   smallest sensible pack (0 if it comes from another line's pack).
# ---------------------------------------------------------------------------------------------
H = "Hardware"
HARDWARE = [
    (H, "", "M3 heat-set insert", 45, "pcs", "Ø4.0 hole × 6 deep, e.g. ruthex M3×5.7 (RX-M3x5.7)", "ruthex / Prusa / CNC Kitchen", 4.50, 10.00,
     "base front 9 (scarf 3, hood tabs 4, RFID cover 2), base rear 4 (bay cover), tower 4, housing 12, hood 10, hood skin 6; buy 100"),
    (H, "", "M2 heat-set insert", 6, "pcs", "Ø3.2 hole × 4 deep", "ruthex / AliExpress", 0.60, 6.00, "ESP32 standoffs 4, USB-C board 2"),
    (H, "", "M3 × 6 socket head cap screw", 8, "pcs", "A2 stainless, ISO 4762", "M3 SHCS assortment", 0.40, 0, "RFID cover 2, stepper 2, housing→deck 4"),
    (H, "", "M3 × 8 socket head cap screw", 20, "pcs", "A2 stainless, ISO 4762", "M3 SHCS assortment", 1.00, 0, "bay cover 4, tower→base 4, hall bracket 2, hood tabs→base 4, hood right wall 6"),
    (H, "", "M3 × 10 countersunk screw", 3, "pcs", "A2 stainless, flat head 90°, ISO 10642 / DIN 7991", "M3 countersunk pack", 0.30, 4.00, "lid right plate → lid ribs (Ø2.5 pilots, self-forming); heads sit flush because the plate runs 1 mm from the hood wall"),
    (H, "", "M3 × 12 socket head cap screw", 6, "pcs", "A2 stainless", "M3 SHCS assortment", 0.30, 0, "hood skin 6"),
    (H, "", "M3 × 12 nylon screw", 4, "pcs", "Nylon 6/6 pan or cheese head", "Amazon / AliExpress", 0.40, 5.00, "coil frame → hood; keeps metal out of the RFID field"),
    (H, "", "M3 × 16 socket head cap screw", 3, "pcs", "A2 stainless", "M3 SHCS assortment", 0.15, 0, "base scarf joint"),
    (H, "", "M3 × 25 socket head cap screw", 4, "pcs", "A2 stainless", "M3 SHCS assortment", 0.30, 0, "housing halves"),
    (H, "", "M3 SHCS assortment kit", 1, "kit", "6/8/10/12/16/20/25 mm, ≥ 20 each of 6 and 8 mm", "Amazon / AliExpress", 0, 12.00, "covers the M3 steel lines above; buy separately if lengths are missing"),
    (H, "", "M2 × 5 screw", 6, "pcs", "Pan or SHCS, steel", "M2 assortment", 0.30, 7.00, "ESP32 4, USB-C board 2"),
    (H, "", "M2 × 8 self-tapping screw", 2, "pcs", "Usually supplied with the servo", "Servo bag", 0, 0, "servo ears"),
    (H, "", "M5 × 20 screw + M5 nyloc + 2 washers", 1, "set", "A2 stainless", "Hardware store", 1.00, 3.00, "left lid pivot"),
    (H, "", "Dowel pin 3 × 10 mm", 1, "pcs", "Hardened steel, h6", "Amazon / AliExpress (pack)", 0.20, 5.00, "lid / coupler centring"),
    (H, "", "Disc magnet 6 × 3 mm N52", 5, "pcs", "Axially magnetised, Ni-plated", "Amazon / AliExpress (pack of 20+)", 1.00, 6.00, "lid coupling 4 (opposite poles facing), homing flag 1"),
    (H, "", "Stainless cat bowl", 1, "pcs", "Ø115 top / Ø90 base / 40 deep (measure; CAD is parametric)", "Pet store / Amazon", 6.00, 6.00, "the cat eats from this, not from plastic"),
    (H, "", "Silicone cord 2 mm", 1.1, "m", "Food-grade solid silicone", "Amazon / AliExpress", 2.00, 6.00, "hopper lid gasket"),
    (H, "", "Self-adhesive rubber feet 12.5 mm", 6, "pcs", "Ø12.5 × ~3.5 mm, e.g. 3M Bumpon SJ5302", "Amazon / Digi-Key", 1.50, 6.00, "1 mm pockets in base"),
    (H, "", "Ballast: steel shot", 0.8, "kg", "BB / steel shot ~2 mm, or dry sand", "Amazon / hardware store", 8.00, 12.00, "fill base channels, tape closed; sand is free and lighter"),
    (H, "", "Food-safe desiccant pack", 1, "pcs", "≈40 × 30 mm silica gel, food-grade", "Amazon", 0.50, 5.00, "hopper lid cage"),
    (H, "", "Glue: 2-part epoxy or CA", 1, "tube", "5-min epoxy preferred for the skin seam", "Hardware store", 1.00, 6.00, "hood skin centre seam"),
    (H, "", "Enamelled copper wire 0.3–0.4 mm", 10, "m", "For the antenna loop in the coil-frame groove", "Amazon / AliExpress", 1.00, 6.00,
     "wind to the reader's coil inductance (measure the supplied coil); skip if you keep the stock coil"),
    (H, "", "Lid leading-edge bumper", 1, "pcs", "Soft TPU strip ~3 × 1.5 mm (print from the TPU spool) or silicone edge trim", "Printed / Amazon", 0, 0,
     "recommended against lid pinch (mechanical/README risk list); not modelled"),
    (H, "", "Light-bar diffuser", 1, "pcs", "≈64 × 8 × 2 mm opal acrylic, or print in natural PETG", "Acrylic offcut / printed", 0.50, 3.00,
     "behind the 60 × 4 mm hood light-bar slot for LED2; no seat in CAD yet"),
]

E = "Electronics"
ELECTRONICS = [  # mirrors docs/electronics-build-manual.md (rev B)
    (E, "U1", "ESP32 DevKitC V4", 1, "pcs", "WROOM-32 (not WROVER: GPIO16 is the RFID input), 38-pin, ≈55 × 28 mm", "Espressif via Digi-Key/Mouser, or AliExpress clone", 8.00, 8.00, "clone ~$5, genuine ~$10. Bay standoffs are M2 at 50 × 23 mm: check the listing photo for 4 corner holes; if the board has none, fix it to the standoffs with foam tape"),
    (E, "M1", "28BYJ-48 stepper, 5 V", 1, "pcs", "5-wire unipolar, JST-XH lead", "AliExpress / Amazon (kit with U2)", 2.50, 4.00, "kit price covers M1 + U2"),
    (E, "U2", "ULN2003 driver board", 1, "pcs", "35 × 32 mm, IN1–IN4", "Kit with M1", 1.50, 0, ""),
    (E, "M2", "MG90S micro servo", 1, "pcs", "Metal gear, 4.8–6 V; trim single-arm horn to 11 mm", "AliExpress / Amazon", 4.00, 4.00, "SG90 also fits"),
    (E, "H1", "A3144 hall switch", 1, "pcs", "TO-92, unipolar, open-collector", "AliExpress / Amazon (pack of 10)", 0.50, 4.00, "SS49E alternative"),
    (E, "U3", "134.2 kHz FDX-B reader + coil", 1, "pcs", "WL-134 style, TTL UART 9600, ISO 11784/85", "AliExpress / eBay", 12.00, 12.00, "check 5 V vs 9 V supply on the listing"),
    (E, "J1", "USB-C 5 V breakout", 1, "pcs", "With 5.1 kΩ CC1/CC2 pull-downs, 2 × M2 holes at 13 mm", "AliExpress / Adafruit", 1.50, 4.00, "pack of 5; check the 2 holes are ≈13 mm apart (CAD standoffs), else foam-tape it behind the cutout"),
    (E, "PS1", "USB-C power adapter + cable", 1, "pcs", "5 V 3 A (15 W) min, USB-C cable ~1.5 m", "Amazon", 12.00, 12.00, "any 5 V 3 A charger you own works"),
    (E, "U4", "MT3608 boost module", 1, "pcs", "Set to 9.0 V for the reader", "AliExpress / Amazon (pack)", 1.00, 5.00, "delete if the reader is 5 V"),
    (E, "F1", "PTC resettable fuse 2.5 A hold", 1, "pcs", "Bourns MF-R250 or equivalent", "Digi-Key / Mouser", 0.50, 0.50, ""),
    (E, "D1", "SS14 Schottky", 1, "pcs", "Or 1N5819; 5 V rail into DevKitC 5V pin", "Diode assortment", 0.10, 0, ""),
    (E, "D2", "BAT54 Schottky", 1, "pcs", "Or 1N5819; RFID level shifter", "Diode assortment", 0.10, 0, ""),
    (E, "C1", "1000 µF 10 V electrolytic", 1, "pcs", "Bulk 5 V rail", "Capacitor assortment", 0.20, 0, ""),
    (E, "C2", "470 µF 10 V electrolytic", 1, "pcs", "At servo connector", "Capacitor assortment", 0.15, 0, ""),
    (E, "C3", "100 µF 16 V electrolytic", 1, "pcs", "Boost output", "Capacitor assortment", 0.10, 0, ""),
    (E, "C4–C7", "100 nF ceramic", 4, "pcs", "Hall, button, reader, WS2812B supply", "Capacitor assortment", 0.20, 0, ""),
    (E, "L1", "Ferrite bead or 10 µH inductor", 1, "pcs", "Boost output → reader VCC", "Digi-Key / assortment", 0.10, 0, ""),
    (E, "R1–R2", "10 kΩ resistor", 2, "pcs", "Hall and RFID RX pull-ups", "Resistor assortment", 0.05, 0, ""),
    (E, "R3", "220 Ω resistor", 1, "pcs", "Servo signal", "Resistor assortment", 0.02, 0, ""),
    (E, "R4–R5", "330 Ω resistor", 2, "pcs", "Status LED, WS2812B data", "Resistor assortment", 0.05, 0, ""),
    (E, "", "Passive + diode starter assortment", 1, "kit", "Resistors, electrolytic/ceramic caps, Schottky diodes", "Amazon / AliExpress", 0, 15.00, "skip if you have a parts bin"),
    (E, "SW1", "12 mm momentary push button", 1, "pcs", "Panel mount, NO, 12 mm hole", "AliExpress / Amazon", 1.00, 4.00, "rear wall"),
    (E, "LED1", "5 mm LED", 1, "pcs", "Any colour; 5 mm hole in rear wall", "LED assortment", 0.05, 0, ""),
    (E, "LED2", "WS2812B LED", 2, "pcs", "Single pixels or a 2-LED strip cut", "AliExpress / Amazon (strip)", 0.50, 5.00, "front light bar; set LIGHTBAR_PIXELS"),
    (E, "PCB1", "Perfboard ~40 × 60 mm", 1, "pcs", "2.54 mm pitch", "Amazon (pack)", 0.50, 6.00, "power/IO board"),
    (E, "", "Connectors", 1, "set", "2.54 mm headers + Dupont, or JST-XH 2/3/5-pin", "AliExpress / Amazon kit", 2.00, 10.00, ""),
    (E, "", "Wire", 2, "m", "22 AWG red/black for power; 26–28 AWG signals", "Amazon", 2.00, 10.00, ""),
    (E, "", "28BYJ-48 extension", 1, "pcs", "5-pin JST-XH, ~30 cm", "AliExpress", 0.50, 3.00, "or splice"),
    (E, "", "Servo extension", 1, "pcs", "3-pin, ~30 cm", "AliExpress", 0.30, 3.00, "or splice"),
    (E, "", "Heat-shrink, cable ties, double-sided foam tape", 1, "set", "Mount ULN2003 and PCB1 on the bay cover", "Amazon", 1.50, 8.00, ""),
]

# ---------------------------------------------------------------------------------------------
def money(x):
    return f"${x:,.2f}"


rows = []
fil_by_mat = {}
printed_cost = 0.0
for (pid, name, mat, colour, orient, layer, walls, infill, notes) in PRINTED:
    qty = 1 + EXTRA_PRINT.get(pid, 0)
    g = GRAMS[pid] * qty
    cost = g * FIL[mat]
    printed_cost += cost
    key = (FIL_NAME[mat], colour.split(" ")[0] if mat != "PETG-FS" else "Natural")
    fil_by_mat[key] = fil_by_mat.get(key, 0) + g
    rows.append(dict(section="Printed", ref=pid[:2], item=name, qty=qty, unit="pcs",
                     spec=f"{FIL_NAME[mat]}, {colour}; {orient}; {layer} mm, {walls} walls, {infill}; supports off",
                     source=f"STL: mechanical/source → build.py out/stl/{pid}.stl", grams=g,
                     cost=round(cost, 2), buy="", notes=notes))
# every part's spool must match the colour of the print plate it sits on
_plates = json.load(open(os.path.join(DOCS, "..", "mechanical", "plates", "plates.json")))["plates"]
_on_plate = {pt["part"]: pl["colour"].split(",")[0].split(" ")[0].lower() for pl in _plates for pt in pl["parts"]}
for (pid, name, mat, colour, *_rest) in PRINTED:
    want = "natural" if mat == "PETG-FS" else colour.split(" ")[0].lower()
    assert pid in _on_plate, f"{pid} is on no print plate"
    assert _on_plate[pid] in (want, "any"), f"{pid}: BOM says {want}, plate says {_on_plate[pid]}"
total_g = sum(GRAMS[p[0]] * (1 + EXTRA_PRINT.get(p[0], 0)) for p in PRINTED)

hw_cost = hw_buy = el_cost = el_buy = 0.0
for (sec, ref, item, qty, unit, spec, src, cost, buy, notes) in HARDWARE + ELECTRONICS:
    rows.append(dict(section=sec, ref=ref, item=item, qty=qty, unit=unit, spec=spec, source=src,
                     grams="", cost=cost, buy=buy, notes=notes))
    if sec == H:
        hw_cost += cost; hw_buy += buy
    else:
        el_cost += cost; el_buy += buy

# filament spools to buy (+10 % for purge, brim and a failed print, rounded up to 1 kg spools)
spool_cost = 0.0
spool_lines = []
for (mat, col), g in sorted(fil_by_mat.items()):
    need = g * 1.10
    n = max(1, -(-need // 1000)) if mat != "TPU 95A" else 1
    price = {"PETG": 18, "PETG, food-safe (natural)": 25, "Matte PETG or ASA": 22, "TPU 95A": 28}[mat]
    if mat == "TPU 95A":
        n, price = 1, 10          # a 250 g spool or sample; also covers the lid bumper strip
    spool_cost += n * price
    spool_lines.append((mat, col, g, need, int(n), n * price))

# ---------------------------------------------------------------------------------------------- CSV
with open(os.path.join(DOCS, "BOM.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Section", "Ref", "Item", "Qty", "Unit", "Spec", "Example source",
                "Filament (g)", "Est. cost this build (USD)", "Pack outlay (USD)", "Notes"])
    for r in rows:
        w.writerow([r["section"], r["ref"], r["item"], r["qty"], r["unit"], r["spec"], r["source"],
                    r["grams"], f"{r['cost']:.2f}", "" if r["buy"] == "" else f"{r['buy']:.2f}", r["notes"]])

# ---------------------------------------------------------------------------------------------- MD
total_build = printed_cost + hw_cost + el_cost
total_outlay = spool_cost + hw_buy + el_buy
L = []
L.append("# Cat Feeder: Complete Bill of Materials (v2 \"Arch & Column\")\n")
L.append("_Generated by `docs/bom/make_bom.py`; edit that file, not this one. Spreadsheet version: [BOM.csv](BOM.csv). "
         "Electronics lines mirror [electronics-build-manual.md](electronics-build-manual.md) rev B; printed parts and "
         "hardware come from the CAD in `mechanical/source/feeder.py`._\n")
L.append("## Summary\n")
L.append("| Group | Lines | Est. cost this build | Cash outlay (whole packs/spools) |")
L.append("| --- | --- | --- | --- |")
L.append(f"| Printed parts ({len(PRINTED)} parts + spare rotor, ≈{total_g/1000:.1f} kg filament) | {len(PRINTED)} | {money(printed_cost)} | {money(spool_cost)} |")
L.append(f"| Hardware | {len(HARDWARE)} | {money(hw_cost)} | {money(hw_buy)} |")
L.append(f"| Electronics | {len(ELECTRONICS)} | {money(el_cost)} | {money(el_buy)} |")
L.append(f"| **Total** | | **{money(total_build)}** | **{money(total_outlay)}** |")
L.append("| Budget build (see [Cutting the cost](#cutting-the-cost)) | | **@@BB@@** | **@@BO@@** |\n")
L.append("- **Est. cost this build** is the share of each pack the feeder uses. **Cash outlay** is what you pay "
         "if you own nothing and buy the smallest sensible pack or spool of everything. Prices are rough USD street "
         "prices (late 2026), not quotes; anything already in your parts bin comes off the outlay.")
L.append(f"- **Filament** is estimated from the CAD solids with each part's walls/infill (`docs/bom/filament_estimate.py`, "
         f"±15 %). The total, ≈{total_g/1000:.1f} kg, is higher than the earlier ~2.8 kg rough figure in PROJECT_STATUS; "
         "trust the slicer once the parts are sliced.")
L.append("- **Not included:** tools (soldering iron + insert tip, multimeter, printer), the cat's microchip, the "
         "phase-2 sensors (HX711 + load cell, hopper-level IR, DS3231), and Concept C's smoked side panels "
         "(render only, not in CAD).\n")

L.append("## Filament to buy\n")
L.append("| Material | Colour | Net (g) | With 10 % margin (g) | 1 kg spools | Est. cost |")
L.append("| --- | --- | --- | --- | --- | --- |")
for mat, col, g, need, n, c in spool_lines:
    if mat == "TPU 95A":
        L.append(f"| {mat} | {col} | {g:.0f} | {need:.0f} | 250 g spool or sample | {money(c)} |")
    else:
        L.append(f"| {mat} | {col} | {g:.0f} | {need:.0f} | {n} | {money(c)} |")
L.append("")
L.append("Spools follow the print plates. Charcoal = plinth, cap, bezel, plus the hidden tower; oat = hood skins, lid, "
         "column, plus the hidden hood shell; natural food-safe PETG = everything kibble touches (hopper, housing, rotor, "
         "chute) plus the small metering-plate parts. Hidden parts can use any leftovers instead. Swap matte PETG for ASA "
         "if the feeder sits in sun.\n")

L.append("## 1. Printed parts\n")
L.append("All parts print without supports. Each part fits a 220 × 220 × 250 bed on its own, but the base front "
         "(218 × 219 mm) leaves no room for a skirt or brim there, so plan on a 250 × 250 class bed or larger. The "
         "ready-made batch plates in [mechanical/plates](../mechanical/plates/PLATES.md) assume 256 × 256 × 256 and set "
         "the colour each part is printed in. Orientation is as exported by `build.py`.\n")
L.append("| # | Part | Qty | Material / colour | Orientation | Layer / walls / infill | Print bbox (mm) | Filament | Cost | Notes |")
L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
fj = json.load(open(os.path.join(HERE, "filament.json")))
for (pid, name, mat, colour, orient, layer, walls, infill, notes) in PRINTED:
    qty = 1 + EXTRA_PRINT.get(pid, 0)
    bb = " × ".join(f"{v:.0f}" for v in fj[pid]["bbox_print_mm"])
    g = GRAMS[pid] * qty
    L.append(f"| {pid[:2]} | {name} | {qty} | {FIL_NAME[mat]}, {colour} | {orient} | {layer} / {walls} / {infill} | "
             f"{bb} | {g} g | {money(g * FIL[mat])} | {notes} |")
L.append(f"| | **Total** | | | | | | **{total_g} g** | **{money(printed_cost)}** | |\n")


def table(lines, title, intro):
    L.append(f"## {title}\n")
    if intro:
        L.append(intro + "\n")
    L.append("| Ref | Item | Qty | Spec | Example source | Cost this build | Pack outlay | Notes |")
    L.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for (sec, ref, item, qty, unit, spec, src, cost, buy, notes) in lines:
        q = f"{qty:g} {unit}" if unit not in ("pcs",) else f"{qty:g}"
        L.append(f"| {ref} | {item} | {q} | {spec} | {src} | {money(cost)} | {money(buy) if buy else '—'} | {notes} |")
    L.append("")


n_m3 = 8 + 20 + 3 + 6 + 4 + 3 + 4
table(HARDWARE, "2. Hardware",
      f"Fastener counts come from the screw holes in the CAD and the assembly order in `mechanical/README.md`. Lengths "
      f"were checked against each blind insert hole (6 mm deep) so no screw bottoms out: "
      f"{n_m3} M3 screws ({n_m3 - 4} steel + 4 nylon), 45 M3 + 6 M2 heat-set inserts. Buy ~10 % spare screws.")
table(ELECTRONICS, "3. Electronics",
      "Same parts and reference designators as CF-E-001 and the build manual (rev B). Many passives come in "
      "assortments, so their pack outlay is carried on the assortment line.")

# ---------------------------------------------------------------------------------------------- savings
# (change, outlay saved, per-build saved, caveat)
SAVINGS = [
    ("Budget PETG multi-packs (~$14–16/kg) for charcoal, hidden and oat parts instead of $18–22/kg brands",
     2 * (18 - 14) + 2 * (22 - 16), (fil_by_mat.get(("PETG", "Charcoal"), 0) * 4
                                    + fil_by_mat.get(("Matte PETG or ASA", "Oat"), 0) * 6) / 1000,
     "Keep a food-safe natural PETG for the hopper, housing, rotor and chute"),
    ("Skip the TPU spool: get a sample coil or print the 1 g wiper at a friend's / makerspace", 10, 0,
     "The wiper must stay flexible; don't print it in PETG"),
    ("Reuse a phone charger (5 V 3 A USB-C) and cable", 12, 12, "Must be 3 A; a 2 A charger browns out when the servo moves"),
    ("Arduino starter kit you already own: passives, perfboard, jumpers/headers, wire, button, LEDs", 15 + 6 + 10 + 10 + 4, 6.4,
     "Most kits also include a 28BYJ-48 + ULN2003 (another $4)"),
    ("Silica gel packets saved from packaging; glue and heat-shrink from the drawer", 5 + 6 + 8, 3.0, ""),
    ("ESP32 DevKitC clone instead of genuine Espressif", 3, 3, "Pick a WROOM-32 clone with the same 55 × 28 mm footprint"),
    ("5 V FDX-B reader variant (if offered) and drop the MT3608 boost", 5, 1.4, "Only if the listing clearly says 5 V"),
]
L.append("## Cutting the cost\n")
L.append("Nothing below changes the design. The per-build figure is already modest; most of the cash outlay is whole "
         "spools and packs you only partly use.\n")
L.append("| Change | Saves (outlay) | Saves (per build) | Caveat |")
L.append("| --- | --- | --- | --- |")
s_out = s_build = 0.0
for (chg, so, sb, cav) in SAVINGS:
    s_out += so; s_build += sb
    L.append(f"| {chg} | {money(so)} | {money(sb)} | {cav} |")
L.append(f"| **Budget build** | **{money(total_outlay - s_out)} outlay** | **{money(total_build - s_build)} per build** | |\n")
L.append("Not recommended: lowering infill or walls on the base (it is the ballast, and stability already misses the "
         "20 N target), sand instead of steel shot for the same reason, SG90 instead of MG90S (the lid needs the "
         "metal gears), or dropping the PTC fuse and Schottky (cheap protection for the USB port and the board).\n")

L.append("## Open points\n")
L.append("- **RFID reader supply** decides whether U4 (MT3608) and C3/L1 are needed. Check the listing before ordering.")
L.append("- **Antenna coil:** the coil-frame groove assumes a loop wound around the window (≈150 × 101 mm). Match the "
         "inductance of the coil that ships with the reader, or the reader will not tune.")
L.append("- **Light-bar diffuser** and **lid bumper strip** are recommended but not modelled in CAD yet.")
L.append("- **Bowl:** measure before printing; `bowl_d_top`, `bowl_d_bot` and `bowl_h` in `feeder.py` re-fit the base.")
L.append("- **Stability:** the 20 N push test still fails (see `mechanical/README.md`). Budget for a base board or wall "
         "strap if your cat climbs.")
md = "\n".join(L) + "\n"
md = md.replace("@@BB@@", money(total_build - s_build)).replace("@@BO@@", money(total_outlay - s_out))
open(os.path.join(DOCS, "BOM.md"), "w").write(md)
print(f"printed {total_g} g {money(printed_cost)}; hardware {money(hw_cost)}/{money(hw_buy)}; "
      f"electronics {money(el_cost)}/{money(el_buy)}; total {money(total_build)} / outlay {money(total_outlay)}")
for s in spool_lines:
    print(s)
