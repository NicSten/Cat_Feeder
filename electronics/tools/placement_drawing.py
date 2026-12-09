"""Generates CF-E-002, the rough electronics placement drawing.
Input: silhouettes JSON exported from the CadQuery model by export_silhouettes.py."""
import sys, json
SIL = json.load(open(sys.argv[1])); OUT = sys.argv[2]
S = []; add = S.append
INK = "#111"; GRY = "#888"; RED = "#c62828"; BLU = "#1565c0"; GRN = "#2e7d32"; ORG = "#ef6c00"; PUR = "#6a1b9a"
def tx(x, y, s, sz=2.4, a="start", wt="normal", c=INK, it=False):
    add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" text-anchor="{a}" font-weight="{wt}" fill="{c}"{" font-style=\"italic\"" if it else ""}>{s}</text>')
def ln(pts, c=INK, w=0.3, dash=None):
    add(f'<polyline points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="{w}"{f" stroke-dasharray=\"{dash}\"" if dash else ""} stroke-linejoin="round"/>')
def rect(x, y, w, h, c=INK, sw=0.4, fill="none", dash=None, op=1, rx=0):
    add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" fill="{fill}" fill-opacity="{op}" stroke="{c}" stroke-width="{sw}"{f" stroke-dasharray=\"{dash}\"" if dash else ""}/>')
def circ(x, y, r, c=INK, sw=0.35, fill="none", op=1, dash=None):
    add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}" fill-opacity="{op}" stroke="{c}" stroke-width="{sw}"{f" stroke-dasharray=\"{dash}\"" if dash else ""}/>')
def silhouette(name, view, M, c="#9aa5ad", fill="#eef1f3", sw=0.25, dash=None, op=1):
    for poly in SIL[name][view]:
        d = ""
        for ring in poly:
            pts = [M(u, v) for u, v in ring]
            d += "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z "
        add(f'<path d="{d}" fill="{fill}" fill-opacity="{op}" fill-rule="evenodd" stroke="{c}" stroke-width="{sw}"{f" stroke-dasharray=\"{dash}\"" if dash else ""}/>')
def balloon(n, bx, by, px, py, c=INK):
    ln([(bx, by), (px, py)], c=c, w=0.25); circ(px, py, 0.6, c=c, fill=c)
    circ(bx, by, 3.0, c=c, sw=0.4, fill="white"); tx(bx, by + 1.0, str(n), 2.6, "middle", "bold", c)
def comp(M, x0, x1, y0, y1, c, op=0.25, dash=None):
    (a, b), (e, f) = M(x0, y0), M(x1, y1)
    rect(min(a, e), min(b, f), abs(e - a), abs(f - b), c=c, sw=0.45, fill=c, op=op, dash=dash)

# ------------------------------------------------ sheet frame
add('<rect x="0" y="0" width="420" height="297" fill="white"/>')
rect(5, 5, 410, 287, sw=0.7); rect(10, 10, 400, 277, sw=0.35)
for i in range(8):
    x = 35 + 50 * i; tx(x, 8.6, str(i + 1), 2.6, "middle"); tx(x, 290.4, str(i + 1), 2.6, "middle")
    if i: ln([(10 + 50 * i, 5), (10 + 50 * i, 10)]); ln([(10 + 50 * i, 287), (10 + 50 * i, 292)])
for j, L in enumerate("ABCDEF"):
    y = 10 + 277 / 12 * (2 * j + 1); tx(7.5, y + 1, L, 2.6, "middle"); tx(412.5, y + 1, L, 2.6, "middle")
    if j: yy = 10 + 277 / 6 * j; ln([(5, yy), (10, yy)]); ln([(410, yy), (415, yy)])

# ------------------------------------------------ VIEW A: right side elevation, 1:2.5 (Y right = rear, Z up)
s = 0.4; SX0, SZ0 = 62, 236
MS = lambda y, z: (SX0 + (y + 105) * s, SZ0 - z * s)
order = ["base_front", "base_rear", "tower", "hopper", "hopper_lid", "housing_l", "chute", "hood_shell", "coil_frame", "lid", "hood_right", "coupler"]
for n in order: silhouette(n, "side", MS)
silhouette("K_bowl", "side", MS, c="#b0b0b0", fill="#f6f6f6", dash="1,0.8")
ln([MS(-110, 0), MS(250, 0)], w=0.5)
# bay and pockets (hidden detail)
comp(MS, 110, 200, 3, 26, GRY, 0.08, "1.5,0.8")
comp(MS, -96, -64, 0, 10, BLU, 0.35)                 # RFID reader pocket
comp(MS, 125, 171, 222, 250, RED, 0.45)              # stepper
comp(MS, 134, 166, 244, 255, GRN, 0.45, "1,0.6")     # hall (hidden, -X face)
comp(MS, -6, 6, 53, 76, ORG, 0.5)                    # servo
comp(MS, 136, 164, 5, 20, PUR, 0.5)                  # esp32
comp(MS, 186, 202, 8, 14, RED, 0.5)                  # usb-c
# coil loop: tilted window, draw frame silhouette tinted
silhouette("coil_frame", "side", MS, c="#b8860b", fill="#f3d36b", op=0.55)
# cable routes
ln([MS(185, 26), MS(185, 200), MS(165, 222)], c=RED, w=0.6, dash="2,1")             # W1/W3 up tower
ln([MS(116, 2.5), MS(-80, 2.5)], c=ORG, w=0.6, dash="2,1")                           # channel x=88
ln([MS(-8, 2.5), MS(-8, 30), MS(-2, 53)], c=ORG, w=0.6, dash="2,1")                  # servo drop hole
ln([MS(-80, 2.5), MS(-83, 10), MS(-83, 30), MS(-70, 60)], c=BLU, w=0.6, dash="2,1")  # coil lead
tx(SX0 - 50, 20, "VIEW A — RIGHT SIDE ELEVATION", 3.0, wt="bold"); tx(SX0 - 50, 24, "scale 1:2.5 · cat side (front) at left · lid shown open", 2.1, c=GRY)
tx(MS(-100, 0)[0], SZ0 + 4.5, "FRONT (cat)", 2.0, c=GRY); tx(MS(206, 0)[0], SZ0 + 4.5, "REAR", 2.0, "end", c=GRY)
# balloons view A
balloon(7, 196, 100, *MS(171, 236), c=RED)
balloon(8, 120, 50, *MS(150, 255), c=GRN)
balloon(9, 30, 190, *MS(-6, 64), c=ORG)
balloon(10, 30, 228, *MS(-90, 5), c=BLU)
balloon(11, 30, 160, *MS(-70, 110), c="#b8860b")
balloon(1, 150, 248 - 4, *MS(150, 12), c=PUR)
balloon(5, 196, 230, *MS(202, 11), c=RED)
balloon(12, 196, 170, *MS(185, 120), c=RED)
balloon(13, 120, 244, *MS(40, 2.5), c=ORG)

# ------------------------------------------------ VIEW B: base plan, 1:2.5 (X right, Y up = rear)
PX0, PY0 = 210, 34
MP = lambda x, y: (PX0 + (x + 105) * s, PY0 + (206 - y) * s)
silhouette("base_front", "top", MP); silhouette("base_rear", "top", MP)
circ(*MP(0, 0), 57.5 * s, c="#b0b0b0", dash="1,0.8")
for n in ("hood_shell", "hood_right"): silhouette(n, "top", MP, c="#7a8a96", fill="none", dash="1.5,0.8")
silhouette("tower", "top", MP, c="#7a8a96", fill="none", dash="1.5,0.8")
comp(MP, -62, 62, 110, 200, GRY, 0.10, "1.5,0.8")
comp(MP, 30, 76, -96, -64, BLU, 0.35)
ln([MP(70, -80), MP(88, -80), MP(88, 113), MP(58, 113)], c=ORG, w=0.8, dash="2,1")
circ(*MP(88, -8), 4 * s, c=ORG, sw=0.5); circ(*MP(0, 185), 7 * s, c=RED, sw=0.5); circ(*MP(58, -83), 2.5 * s, c=BLU, sw=0.5)
comp(MP, -47.5, 7.5, 136, 164, PUR, 0.5)
tx(PX0, 20, "VIEW B — BASE PLAN", 3.0, wt="bold"); tx(PX0, 24, "scale 1:2.5 · rear at top · hood, tower dashed", 2.1, c=GRY)
balloon(10, PX0 - 6, 140, *MP(60, -90), c=BLU)
balloon(13, PX0 - 6, 100, *MP(88, 40), c=ORG)
balloon(14, PX0 - 6, 115, *MP(88, -8), c=ORG)
tx(MP(0, -100)[0], MP(0, -100)[1] + 5, "FRONT (cat)", 2.0, "middle", c=GRY)

# ------------------------------------------------ VIEW C: bay detail, 1:1 (from below, cover removed, mirrored to read as plan)
K = 0.82
BX0, BY0 = 302, 40
MB = lambda x, y: (BX0 + (x + 64) * K, BY0 + (206 - y) * K)
rect(*MB(-62, 200), 124 * K, 90 * K, c=INK, sw=0.5, fill="#fafafa")
rect(*MB(-70, 204), 140 * K, 98 * K, c=GRY, sw=0.25, dash="1,0.8")
for (x, y) in ((-66, 110), (66, 110), (-66, 200), (66, 200)): circ(*MB(x, y), 2 * K, c=GRY)
for (x, y) in ((-47.3, 113.7), (47.3, 113.7), (-47.3, 188.3), (47.3, 188.3)): circ(*MB(x, y), 3.25 * K, c=GRY, fill="#ddd")
circ(*MB(0, 185), 7 * K, c=RED, sw=0.5); tx(*MB(0, 186.2), "Ø14", 1.8, "middle", c=RED)
comp(MB, 55, 62, 110, 116, ORG, 0.4)
# components
comp(MB, -47.5, 7.5, 136, 164, PUR, 0.35); tx(*MB(-20, 151), "U1 ESP32 DevKitC", 2.2, "middle", "bold")
tx(*MB(-20, 146.5), "M2 standoffs (CAD)", 1.8, "middle", c=GRY)
comp(MB, -59, -24, 168, 199, RED, 0.25); tx(*MB(-41.5, 185), "U2 ULN2003", 2.1, "middle", "bold"); tx(*MB(-41.5, 181), "foam tape to cover", 1.7, "middle", c=GRY)
comp(MB, 14, 58, 117, 160, GRN, 0.2); tx(*MB(36, 140), "PCB1 power/IO", 2.1, "middle", "bold"); tx(*MB(36, 136), "perfboard ~44×43", 1.7, "middle", c=GRY)
comp(MB, 20, 56, 163, 180, PUR, 0.2); tx(*MB(38, 170.5), "U4 MT3608", 2.0, "middle", "bold")
comp(MB, 22, 38, 186, 202, RED, 0.35); tx(*MB(30, 193), "J1 USB-C", 1.9, "middle", "bold")
circ(*MB(-38, 203), 6 * K, c=INK, sw=0.5); tx(*MB(-38, 196), "SW1 ×12", 1.8, "middle")
circ(*MB(-14, 203), 2.5 * K, c=INK, sw=0.5); tx(*MB(-14, 196), "LED1", 1.8, "middle")
tx(BX0, 20, "VIEW C — ELECTRONICS BAY LAYOUT", 3.0, wt="bold"); tx(BX0, 24, "scale ≈1:1.2 · from above · rear wall at top", 2.1, c=GRY)
tx(*MB(-62, 99), "grey = tower screw heads, cover inserts · clear height ≈ 23 mm", 1.7, c=GRY)
tx(*MB(-62, 95), "orange = channel from front (W2, W4) \u00b7 red \u00d714 = tower hole (W1, W3)", 1.7, c=GRY)

# ------------------------------------------------ parts / location table
TX0, TY0 = 210, 160
rect(TX0, TY0, 198, 80, sw=0.45)
tx(TX0 + 2, TY0 + 4.6, "ITEM LIST (balloon numbers)", 2.6, wt="bold")
cx = [2, 9, 48, 104]
for c, h in zip(cx, ["#", "PART", "LOCATION", "NOTES / CONSTRAINTS"]): tx(TX0 + c, TY0 + 10, h, 2.0, wt="bold")
ln([(TX0, TY0 + 11.5), (TX0 + 198, TY0 + 11.5)])
items = [
 ("1", "U1 ESP32, U2, PCB1, U4", "base_rear bay (View C)", "ESP32 hangs from 4 CAD standoffs; others on cover"),
 ("5", "J1 USB-C breakout", "bay rear wall cutout", "2×M2 standoffs in CAD, 13 mm pitch"),
 ("6", "SW1 feed button, LED1", "bay rear wall", "NEW: ×12 + ×5 holes not yet in CAD"),
 ("7", "M1 28BYJ-48 stepper", "housing +X face, tower", "ears on 35 mm inserts; lead needs extension"),
 ("8", "H1 A3144 hall", "hall_bracket, housing −X", "faces flag magnet on flag_axle"),
 ("9", "M2 MG90S servo", "hood_side_right, lid axis", "drives lid via magnetic coupler"),
 ("10", "U3 FDX-B reader", "base_front pocket, front", "keep ≥ 60 mm from motor leads"),
 ("11", "Antenna coil", "coil_frame groove", "~150×101 loop round feeding window"),
 ("12", "W1 + W3 harness", "tower cable hole ×14", "stepper 5-cond + hall 3-cond"),
 ("13", "W2 + W4 harness", "base_front channel x=88", "8×5 mm channel, servo + RFID"),
 ("14", "Servo drop hole", "base_front (88, −8)", "×8; Dupont housing just fits"),
]
for i, r in enumerate(items):
    y = TY0 + 16 + i * 5.7
    for c, t in zip(cx, r): tx(TX0 + c, y, t, 1.95, wt="bold" if c == 2 else "normal")
    ln([(TX0, y + 2), (TX0 + 198, y + 2)], c="#ddd", w=0.2)

# ------------------------------------------------ notes + title block
NX, NY = 14, 250
tx(NX, NY, "NOTES", 2.6, wt="bold")
notes = [
 "1. Placement is rough. Outlines are projected from feeder.py v1; the enclosure is being restyled, so re-check every location against the new shells.",
 "2. Constraints to keep in any redesign: bay ≥ 124×90×23 mm clear; ×14 tower cable hole; 8×5 mm channel front→bay; ×8 servo drop hole.",
 "3. Keep the RFID coil, reader and W4 away from the stepper and its leads; no metal screws in the coil frame zone except the 4 frame screws.",
 "4. Add to CAD: ×12 button + ×5 LED holes in base_rear rear wall; mounting bosses for ULN2003 / PCB1 / MT3608 on the bay cover (or use foam tape).",
 "5. Wire lengths in CF-E-001 harness schedule include ~30 % slack for service loops.",
]
for i, n in enumerate(notes): tx(NX, NY + 4.6 + i * 4.6, n, 2.0)
TBX, TBY = 268, 246
rect(TBX, TBY, 140, 39, sw=0.5)
ln([(TBX, TBY + 13), (TBX + 140, TBY + 13)]); ln([(TBX, TBY + 26), (TBX + 140, TBY + 26)])
ln([(TBX + 70, TBY + 26), (TBX + 70, TBY + 39)]); ln([(TBX + 105, TBY + 26), (TBX + 105, TBY + 39)])
tx(TBX + 2, TBY + 4, "TITLE", 1.7, c=GRY); tx(TBX + 2, TBY + 10.5, "CAT FEEDER — ELECTRONICS PLACEMENT", 3.4, wt="bold")
tx(TBX + 2, TBY + 17, "PROJECT", 1.7, c=GRY); tx(TBX + 2, TBY + 23, "Microchip cat feeder · rough layout, not for fab", 2.8)
tx(TBX + 2, TBY + 30, "DWG NO.", 1.7, c=GRY); tx(TBX + 2, TBY + 36, "CF-E-002", 3.0, wt="bold")
tx(TBX + 72, TBY + 30, "REV / DATE", 1.7, c=GRY); tx(TBX + 72, TBY + 36, "A · 2026-12-09", 2.6)
tx(TBX + 107, TBY + 30, "SHEET / SIZE", 1.7, c=GRY); tx(TBX + 107, TBY + 36, "1 of 1 · A3", 2.6)
open(OUT, "w").write('<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297" font-family="DejaVu Sans, Arial, Helvetica, sans-serif">' + "\n".join(S) + "</svg>")
