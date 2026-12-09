# Generates the cat-feeder MVP wiring diagram (A3 landscape, mm units)
import sys
OUT = sys.argv[1]
S = []
def add(s): S.append(s)
INK = "#111"; GRY = "#777"; RED = "#c62828"; BLK = "#111"
def ln(pts, c=INK, w=0.35, dash=None):
    d = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    da = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<polyline points="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"{da}/>')
def tx(x, y, s, sz=2.6, a="start", wt="normal", c=INK, it=False, fam=None):
    st = ' font-style="italic"' if it else ""
    f = f' font-family="{fam}"' if fam else ""
    add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" text-anchor="{a}" font-weight="{wt}" fill="{c}"{st}{f}>{s}</text>')
def rect(x, y, w, h, c=INK, sw=0.5, fill="none", dash=None, rx=0):
    da = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{c}" stroke-width="{sw}"{da}/>')
def dot(x, y, c=INK): add(f'<circle cx="{x}" cy="{y}" r="0.75" fill="{c}"/>')
def gnd(x, y):            # ground symbol hanging below (x,y)
    ln([(x, y), (x, y + 3)])
    for i, hw in enumerate((2.4, 1.6, 0.8)):
        ln([(x - hw, y + 3 + i * 0.9), (x + hw, y + 3 + i * 0.9)], w=0.4)
def flag(x, y, name, c=RED):   # power flag above (x,y)
    ln([(x, y), (x, y - 3)], c=c)
    ln([(x - 2.2, y - 3), (x + 2.2, y - 3)], c=c, w=0.5)
    tx(x, y - 4.2, name, 2.3, "middle", "bold", c)
def res_h(x0, y, ref, val):   # IEC resistor horizontal, 8 long starting x0
    ln([(x0, y), (x0 + 1.5, y)]); rect(x0 + 1.5, y - 1.1, 5, 2.2, sw=0.35); ln([(x0 + 6.5, y), (x0 + 8, y)])
    tx(x0 + 4, y - 1.8, ref, 2.0, "middle", "bold"); tx(x0 + 4, y + 3.6, val, 2.0, "middle")
def res_v(x, y0, ref, val):   # vertical, 8 long downward from y0
    ln([(x, y0), (x, y0 + 1.5)]); rect(x - 1.1, y0 + 1.5, 2.2, 5, sw=0.35); ln([(x, y0 + 6.5), (x, y0 + 8)])
    tx(x + 2, y0 + 3.8, ref, 2.0, "start", "bold"); tx(x + 2, y0 + 6.3, val, 2.0)
def cap_v(x, y0, ref, val, pol=True, L=10):   # vertical capacitor from y0 down L
    m = y0 + L / 2
    ln([(x, y0), (x, m - 0.7)]); ln([(x - 2.2, m - 0.7), (x + 2.2, m - 0.7)], w=0.5)
    if pol:
        add(f'<path d="M{x-2.2},{m+1.2} Q{x},{m+0.2} {x+2.2},{m+1.2}" fill="none" stroke="{INK}" stroke-width="0.5"/>')
        tx(x - 2.6, m - 1.2, "+", 2.0, "end")
    else:
        ln([(x - 2.2, m + 0.7), (x + 2.2, m + 0.7)], w=0.5)
    ln([(x, m + (1.0 if pol else 0.7)), (x, y0 + L)])
    tx(x + 3, m - 0.2, ref, 2.0, "start", "bold"); tx(x + 3, m + 2.3, val, 2.0)
def diode_h(x0, y, ref, val, rev=False):  # 8 long, arrow pointing +x (anode left) unless rev
    ln([(x0, y), (x0 + 2.5, y)]); ln([(x0 + 5.5, y), (x0 + 8, y)])
    if not rev:
        add(f'<path d="M{x0+2.5},{y-1.5} L{x0+5.2},{y} L{x0+2.5},{y+1.5} Z" fill="{INK}"/>'); ln([(x0 + 5.3, y - 1.6), (x0 + 5.3, y + 1.6)], w=0.5)
    else:
        add(f'<path d="M{x0+5.5},{y-1.5} L{x0+2.8},{y} L{x0+5.5},{y+1.5} Z" fill="{INK}"/>'); ln([(x0 + 2.7, y - 1.6), (x0 + 2.7, y + 1.6)], w=0.5)
    tx(x0 + 4, y - 2.4, ref, 2.0, "middle", "bold"); tx(x0 + 4, y + 4.0, val, 2.0, "middle")
def diode_v(x, y0, ref, val):   # anode top, cathode bottom, 8 long
    ln([(x, y0), (x, y0 + 2.5)]); ln([(x, y0 + 5.5), (x, y0 + 8)])
    add(f'<path d="M{x-1.5},{y0+2.5} L{x},{y0+5.2} L{x+1.5},{y0+2.5} Z" fill="{INK}"/>'); ln([(x - 1.6, y0 + 5.3), (x + 1.6, y0 + 5.3)], w=0.5)
    tx(x + 2.4, y0 + 3.6, ref, 2.0, "start", "bold"); tx(x + 2.4, y0 + 6.1, val, 2.0)
def fuse_h(x0, y, ref, val):
    ln([(x0, y), (x0 + 1.5, y)]); rect(x0 + 1.5, y - 1.2, 7, 2.4, sw=0.35); ln([(x0 + 1.5, y), (x0 + 8.5, y)], w=0.25); ln([(x0 + 8.5, y), (x0 + 10, y)])
    tx(x0 + 5, y - 2.0, ref, 2.0, "middle", "bold"); tx(x0 + 5, y + 4.0, val, 2.0, "middle")
def ind_h(x0, y, ref, val):
    ln([(x0, y), (x0 + 1, y)])
    d = f"M{x0+1},{y}" + "".join(f" a1.5,1.5 0 0 1 3,0" for _ in range(4))
    add(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="0.4"/>'); ln([(x0 + 13, y), (x0 + 14, y)])
    tx(x0 + 7, y - 2.6, ref, 2.0, "middle", "bold"); tx(x0 + 7, y + 3.6, val, 2.0, "middle")
def pin(x, y, side, name, num=None, c=INK, nc=INK):   # pin label inside a box edge
    if side == "R": tx(x - 1.2, y + 0.8, name, 2.2, "end", c=nc)
    elif side == "L": tx(x + 1.2, y + 0.8, name, 2.2, "start", c=nc)
    elif side == "T": tx(x, y + 3.2, name, 2.2, "middle", c=nc)
    elif side == "B": tx(x, y - 1.4, name, 2.2, "middle", c=nc)
    if num:
        if side == "R": tx(x + 1.0, y - 0.6, num, 1.7, "start", c=GRY)
        elif side == "L": tx(x - 1.0, y - 0.6, num, 1.7, "end", c=GRY)
        elif side == "T": tx(x + 0.8, y - 1.0, num, 1.7, "start", c=GRY)
        elif side == "B": tx(x + 0.8, y + 2.4, num, 1.7, "start", c=GRY)
def wlabel(x, y, s, c=INK): tx(x, y, s, 1.9, "middle", c=c, it=True)

# ---------------------------------------------------------------- sheet
add('<rect x="0" y="0" width="420" height="297" fill="white"/>')
rect(5, 5, 410, 287, sw=0.7); rect(10, 10, 400, 277, sw=0.35)
for i in range(8):     # zone marks
    x = 10 + 50 * i + 25
    tx(x, 8.6, str(8 - i if False else i + 1), 2.6, "middle"); tx(x, 290.4, str(i + 1), 2.6, "middle")
    if i: ln([(10 + 50 * i, 5), (10 + 50 * i, 10)], w=0.3); ln([(10 + 50 * i, 287), (10 + 50 * i, 292)], w=0.3)
for j, L in enumerate("ABCDEF"):
    y = 10 + 277 / 6 * j + 277 / 12
    tx(7.5, y + 1, L, 2.6, "middle"); tx(412.5, y + 1, L, 2.6, "middle")
    if j: yy = 10 + 277 / 6 * j; ln([(5, yy), (10, yy)], w=0.3); ln([(410, yy), (415, yy)], w=0.3)

# ---------------------------------------------------------------- bay boundary
rect(14, 14, 232, 224, c=GRY, sw=0.45, dash="3,1.5,0.6,1.5", rx=2)
tx(16.5, 19, "BASE REAR ELECTRONICS BAY (base_rear, under cover)", 2.4, wt="bold", c=GRY)

# ---------------------------------------------------------------- power input  (J1, F1, C1, D1)
rect(20, 26, 26, 38, sw=0.5); tx(33, 24.4, "J1", 2.6, "middle", "bold"); tx(33, 68, "USB-C breakout", 2.1, "middle")
tx(33, 70.8, "(rear wall cutout)", 1.9, "middle", c=GRY)
for yy, n in ((32, "VBUS"), (40, "CC1"), (48, "CC2"), (58, "GND")): pin(46, yy, "R", n)
ln([(46, 40), (50, 40), (50, 48), (46, 48)], w=0.25)
tx(51.5, 43.2, "5.1 kΩ Rd each to GND", 1.8, c=GRY, it=True); tx(51.5, 45.6, "(verify on breakout)", 1.8, c=GRY, it=True)
ln([(46, 58), (52, 58)]); gnd(52, 58)
ln([(46, 32), (56, 32)], c=RED, w=0.5); fuse_h(56, 32, "F1", "PTC 2.5 A"); ln([(66, 32), (104, 32)], c=RED, w=0.5)
dot(76, 32); flag(76, 32, "+5V")
cap_v(84, 32, "C1", "1000µF 10V", L=14); dot(84, 32); gnd(84, 46)
dot(96, 32); ln([(96, 32), (96, 74)], c=RED, w=0.5); diode_v(96, 74, "D1", "SS14"); ln([(96, 82), (96, 90), (82, 90), (82, 108)], c=RED, w=0.5)
tx(97.5, 88.5, "5V_ESP", 1.9, c=RED, it=True)

# ---------------------------------------------------------------- boost U4 -> +9V
rect(104, 24, 30, 26, sw=0.5); tx(119, 22.4, "U4", 2.6, "middle", "bold")
tx(119, 36.5, "MT3608", 2.2, "middle", "bold"); tx(119, 39.6, "boost", 2.0, "middle")
for yy, n in ((32, "IN+"), (44, "IN−")): pin(104, yy, "L", n)
for yy, n in ((32, "OUT+"), (44, "OUT−")): pin(134, yy, "R", n)
ln([(104, 44), (100, 44)]); gnd(100, 44)
ln([(134, 44), (138, 44)]); gnd(138, 44)
tx(119, 54, "set 9.0 V BEFORE connecting U3", 1.9, "middle", c=RED, it=True)
ln([(134, 32), (142, 32)], c="#6a1b9a", w=0.5); ind_h(142, 32, "L1", "ferrite / 10µH"); ln([(156, 32), (176, 32)], c="#6a1b9a", w=0.5)
dot(164, 32); cap_v(164, 32, "C3", "100µF 16V", L=12); gnd(164, 44)
flag(176, 32, "+9V", c="#6a1b9a")
tx(119, 60, "omit U4/L1/C3 if reader is a 5 V model", 1.8, "middle", c=GRY, it=True)

# ---------------------------------------------------------------- ESP32 U1
X0, X1, Y0, Y1 = 66, 112, 108, 224
rect(X0, Y0, X1 - X0, Y1 - Y0, sw=0.6)
tx((X0 + X1) / 2, 160, "U1", 3.0, "middle", "bold"); tx((X0 + X1) / 2, 164.5, "ESP32", 2.6, "middle", "bold")
tx((X0 + X1) / 2, 168.2, "DevKitC V4", 2.2, "middle"); tx((X0 + X1) / 2, 171.4, "(WROOM-32)", 2.0, "middle", c=GRY)
tx((X0 + X1) / 2, 176, "micro-USB = flashing", 1.8, "middle", c=GRY, it=True)
pin(82, Y0, "T", "5V", "J2-19"); pin(100, Y0, "T", "3V3", "J2-1")
ln([(100, Y0), (100, 102)]); flag(100, 102, "+3V3", c="#ef6c00")
pin(89, Y1, "B", "GND", "J2-14"); gnd(89, Y1)
rows = dict(in1=118, in2=125, in3=132, in4=139, servo=160, hall=182, rfid=204)
R = [("in1", "GPIO25", "J2-9"), ("in2", "GPIO26", "J2-10"), ("in3", "GPIO27", "J2-11"), ("in4", "GPIO33", "J2-8"),
     ("servo", "GPIO13", "J2-15"), ("hall", "GPIO32", "J2-7"), ("rfid", "GPIO16 RX2", "J3-12")]
for k, n, num in R: pin(X1, rows[k], "R", n, num)
# left side: button, LED, reserved
L = [(130, "GPIO21 SDA", "J3-6"), (136, "GPIO22 SCL", "J3-3"), (142, "GPIO35", "J3? ".replace("J3? ", "J2-6")), (148, "GPIO19", "J3-8"), (154, "GPIO39 VN", "J2-4")]
for yy, n, num in L:
    pin(X0, yy, "L", n, num, nc=GRY); ln([(X0, yy), (X0 - 4, yy)], c=GRY, w=0.25)
    add(f'<path d="M{X0-5},{yy-1} l2,2 M{X0-5},{yy+1} l2,-2" stroke="{GRY}" stroke-width="0.3"/>')
tx(X0 - 7, 127, "reserved, phase 2", 1.8, "end", c=GRY, it=True)
tx(X0 - 7, 133, "I²C: DS3231 / OLED", 1.8, "end", c=GRY); tx(X0 - 7, 145, "HX711 DOUT / SCK", 1.8, "end", c=GRY); tx(X0 - 7, 155, "hopper level (ADC1)", 1.8, "end", c=GRY)
# button SW1 on GPIO4
yb, yl = 196, 214
pin(X0, yb, "L", "GPIO4", "J3-13"); pin(X0, yl, "L", "GPIO23", "J3-2")
ln([(X0, yb), (34, yb)]); dot(48, yb)
# switch drawn vertical from (34,yb) down
ln([(34, yb), (34, yb + 3)]); add(f'<circle cx="34" cy="{yb+3.5}" r="0.5" fill="none" stroke="{INK}" stroke-width="0.3"/>')
ln([(34, yb + 4), (31.5, yb + 8.5)], w=0.4); add(f'<circle cx="34" cy="{yb+9}" r="0.5" fill="none" stroke="{INK}" stroke-width="0.3"/>')
ln([(34, yb + 9.5), (34, yb + 11)]); gnd(34, yb + 11)
tx(28, yb + 5, "SW1", 2.0, "end", "bold"); tx(28, yb + 7.5, "FEED", 1.9, "end"); tx(28, yb + 10, "(rear wall)", 1.8, "end", c=GRY)
cap_v(48, yb, "C5", "100nF", pol=False, L=9); gnd(48, yb + 9)
tx(52, yb - 1.6, "int. pull-up", 1.7, c=GRY, it=True)
# LED on GPIO23
ln([(X0, yl), (58, yl)]); res_h(50, yl, "R4", "330Ω"); ln([(50, yl), (40, yl)])
# LED symbol vertical
ln([(40, yl), (40, yl + 2.5)]); add(f'<path d="M38.5,{yl+2.5} L40,{yl+5.2} L41.5,{yl+2.5} Z" fill="{INK}"/>'); ln([(38.4, yl + 5.3), (41.6, yl + 5.3)], w=0.5)
add(f'<path d="M37.5,{yl+3} l-2,1.6 M37.5,{yl+4.4} l-2,1.6" stroke="{INK}" stroke-width="0.3"/>')
ln([(40, yl + 5.3), (40, yl + 8)]); gnd(40, yl + 8)
tx(34, yl + 3, "LED1", 2.0, "end", "bold"); tx(34, yl + 5.4, "status", 1.8, "end"); tx(34, yl + 7.6, "(rear wall)", 1.8, "end", c=GRY)

# ---------------------------------------------------------------- ULN2003 U2 + stepper M1
UX0, UX1, UY0, UY1 = 176, 214, 112, 150
rect(UX0, UY0, UX1 - UX0, UY1 - UY0, sw=0.5)
tx((UX0 + UX1) / 2, UY0 - 1.8, "U2  ULN2003 board", 2.4, "middle", "bold")
tx((UX0 + UX1) / 2, 147, "jumper ON", 1.8, "middle", c=GRY, it=True)
for k, n in (("in1", "IN1"), ("in2", "IN2"), ("in3", "IN3"), ("in4", "IN4")):
    pin(UX0, rows[k], "L", n); ln([(X1, rows[k]), (UX0, rows[k])], w=0.35)
# right side: motor header
mc = [("#1565c0", "1 BLU", 118), ("#ec407a", "2 PNK", 124), ("#f9a825", "3 YEL", 130), ("#ef6c00", "4 ORG", 136), (RED, "5 RED +", 142)]
for c, n, yy in mc: pin(UX1, yy, "R", n)
# power pins bottom-ish: put 5V and GND as left-bottom pins
pin(UX0, 143, "L", "+5V", nc=RED); ln([(UX0, 143), (170, 143), (170, 138)], c=RED); flag(170, 138, "+5V")
pin(UX0, 147.5, "L", "GND"); ln([(UX0, 147.5), (160, 147.5)]); gnd(160, 147.5)
# W1 cable
for c, n, yy in mc: ln([(UX1, yy), (300, yy)], c=c, w=0.6)
wlabel(262, 115.0, "W1  5-cond JST-XH extension ~30 cm, up through tower cable hole Ø14")
rect(300, 114, 30, 32, sw=0.5); add('<circle cx="315" cy="130" r="9" fill="none" stroke="#111" stroke-width="0.5"/>')
tx(315, 131.2, "M", 3.4, "middle", "bold"); tx(315, 112.4, "M1  28BYJ-48 5 V", 2.4, "middle", "bold")
tx(332, 125, "rotor drive", 2.0, c=INK); tx(332, 128, "tower, housing +X face", 1.8, c=GRY); tx(332, 131, "2048 steps/rev full-step", 1.8, c=GRY); tx(332, 134, "4096 half-step", 1.8, c=GRY)

# ---------------------------------------------------------------- servo M2
ys = rows["servo"]
ln([(X1, ys), (150, ys)], c="#ef6c00", w=0.5); res_h(150, ys, "R3", "220Ω"); ln([(158, ys), (300, ys)], c="#ef6c00", w=0.5)
rect(300, 153, 30, 17, sw=0.5); tx(315, 152.4, "M2  MG90S servo", 2.4, "middle", "bold")
pin(300, ys, "L", "SIG"); pin(330, ys, "R", "+5V", nc=RED); pin(330, 166, "R", "GND")
tx(315, 168.9, "lid drive, hood right", 1.7, "middle", c=GRY)
ln([(330, ys), (344, ys)], c=RED, w=0.5); flag(344, ys, "+5V"); dot(344, ys)
ln([(330, 166), (352, 166)], c="#5d4037", w=0.5); dot(352, 166)
ln([(344, ys), (352, ys)], c=RED); cap_v(352, ys, "C2", "470µF 10V", L=6); ln([(352, 166), (360, 166)]); gnd(360, 166)
tx(368, 160, "brn = GND", 1.8, c="#5d4037"); tx(368, 163, "red = +5V", 1.8, c=RED); tx(368, 166, "org = SIG", 1.8, c="#ef6c00")
wlabel(262, ys - 2.6, "W2  3-cond ~30 cm, base channel x=88 → drop hole Ø8", c=INK)

# ---------------------------------------------------------------- hall H1
yh = rows["hall"]
ln([(X1, yh), (300, yh)], c="#2e7d32", w=0.5); dot(134, yh)
res_v(134, yh - 12, "R1", "10kΩ"); ln([(134, yh - 4), (134, yh)]); flag(134, yh - 12, "+3V3", c="#ef6c00")
rect(300, 176, 30, 16, sw=0.5); tx(315, 174.4, "H1  A3144 hall (TO-92)", 2.4, "middle", "bold")
pin(300, yh, "L", "OUT (3)"); pin(330, 180, "R", "VCC (1)", nc=RED); pin(330, 188, "R", "GND (2)")
tx(315, 190.8, "home flag, housing −X", 1.7, "middle", c=GRY)
ln([(330, 180), (344, 180)], c=RED); flag(344, 180, "+5V"); dot(344, 180)
ln([(344, 180), (352, 180)], c=RED); cap_v(352, 180, "C4", "100nF", pol=False, L=8); ln([(330, 188), (352, 188)]); dot(352, 188); ln([(352, 188), (360, 188)]); gnd(360, 188)
tx(368, 182, "open-collector:", 1.8, c=GRY); tx(368, 185, "pull-up to 3V3 only", 1.8, c=GRY); tx(368, 188, "LOW = magnet present", 1.8, c=GRY)
wlabel(262, yh - 2.6, "W3  3-cond ~35 cm, up through tower cable hole")

# ---------------------------------------------------------------- RFID U3
yr = rows["rfid"]
ln([(X1, yr), (138, yr)], c="#0277bd", w=0.5); dot(130, yr)
res_v(130, yr - 12, "R2", "10kΩ"); ln([(130, yr - 4), (130, yr)]); flag(130, yr - 12, "+3V3", c="#ef6c00")
diode_h(138, yr, "D2", "BAT54", rev=True); ln([(146, yr), (300, yr)], c="#0277bd", w=0.5)
tx(142, yr + 5.6, "diode level-shift: safe for 3.3 V or 5 V TX", 1.7, "middle", c=GRY, it=True)
rect(300, 196, 34, 26, sw=0.5); tx(317, 194.4, "U3  134.2 kHz FDX-B reader", 2.4, "middle", "bold")
pin(300, yr, "L", "TX"); pin(334, 202, "R", "VCC", nc="#6a1b9a"); pin(334, 210, "R", "GND"); pin(300, 216, "L", "ANT")
tx(317, 220.4, "base_front pocket", 1.7, "middle", c=GRY)
ln([(334, 202), (346, 202)], c="#6a1b9a"); flag(346, 202, "+9V", c="#6a1b9a"); dot(346, 202)
ln([(346, 202), (354, 202)], c="#6a1b9a"); cap_v(354, 202, "C6", "100nF", pol=False, L=8); ln([(334, 210), (354, 210)]); dot(354, 210); ln([(354, 210), (362, 210)]); gnd(362, 210)
# coil
ln([(300, 216), (284, 216), (284, 226)], w=0.4); ln([(300, 219), (290, 219), (290, 226)], w=0.4)
add('<path d="M282,226 h10 M282,226 v6 a3,3 0 0 0 3,3 h4 a3,3 0 0 0 3,-3 v-6" fill="none" stroke="#111" stroke-width="0.4"/>')
for i in range(3): add(f'<path d="M{281.5-i*0.0},{228+i*1.5} h11" stroke="#b8860b" stroke-width="0.25" fill="none"/>')
tx(296, 230, "antenna coil, ~150×101 loop", 1.8, c=INK); tx(296, 232.6, "in coil_frame groove (match L to module)", 1.8, c=GRY)
wlabel(262, yr - 2.6, "W4  3-cond ~35 cm, base_rear → base_front channel x=88")
ln([(X1, yr), (X1, yr)])


# ---------------------------------------------------------------- LED2 hood light bar (WS2812B x2), GPIO18
yl2 = 112
pin(X1, yl2, "R", "GPIO18", "J3-9")
ln([(X1, yl2), (140, yl2), (140, 103), (310, 103)], c="#00897b", w=0.5)
res_h(150, 103, "R5", "330\u03a9")
rect(310, 96, 34, 14, sw=0.5); tx(327, 94.6, "LED2  2\u00d7 WS2812B", 2.4, "middle", "bold")
pin(310, 103, "L", "DIN"); pin(344, 100, "R", "+5V", nc=RED); pin(344, 106, "R", "GND")
tx(327, 108.6, "hood light-bar slot", 1.7, "middle", c=GRY)
ln([(344, 100), (352, 100)], c=RED); flag(352, 100, "+5V"); dot(352, 100)
ln([(352, 100), (358, 100)], c=RED); cap_v(358, 100, "C7", "100nF", pol=False, L=6); ln([(344, 106), (358, 106)]); dot(358, 106); ln([(358, 106), (366, 106)]); gnd(366, 106)
wlabel(262, 100.6, "W8  3-cond ~50 cm, with W2 then up inside hood")

# ---------------------------------------------------------------- harness table (top right)
TX0, TY0 = 252, 20
cols = [0, 12, 52, 96, 113, 132]
heads = ["Cable", "From (bay)", "To", "Cond.", "Length", ]
rect(TX0, TY0, 154, 70, sw=0.45)
tx(TX0 + 2, TY0 + 4.5, "HARNESS SCHEDULE", 2.6, wt="bold")
hdr = ["CBL", "FROM", "TO", "COND", "~LEN", "ROUTE"]
cx = [2, 13, 41, 72, 85, 98]
for c, h in zip(cx, hdr): tx(TX0 + c, TY0 + 10, h, 2.0, wt="bold")
ln([(TX0, TY0 + 11.5), (TX0 + 154, TY0 + 11.5)], w=0.3)
rows_t = [
 ("W1", "U2 motor hdr", "M1 28BYJ-48", "5", "30 cm", "tower hole Ø14 (0,185)"),
 ("W2", "PCB1 servo hdr", "M2 MG90S", "3", "30 cm", "channel x=88, drop Ø8"),
 ("W3", "PCB1 hall hdr", "H1 A3144", "3", "35 cm", "tower hole, −X face"),
 ("W4", "PCB1 RFID hdr", "U3 reader", "3", "35 cm", "channel x=88 → front"),
 ("W5", "U3 ANT", "coil", "2", "15 cm", "lead hole Ø5 (58,−83)"),
 ("W6", "PCB1", "SW1, LED1", "3", "10 cm", "rear wall, in bay"),
 ("W7", "J1", "PCB1", "2", "8 cm", "22 AWG red/black"),
 ("W8", "PCB1 LED hdr", "LED2 light bar", "3", "50 cm", "with W2, up inside hood"),
]
for i, r in enumerate(rows_t):
    y = TY0 + 16 + i * 6
    for c, s in zip(cx, r): tx(TX0 + c, y, s, 1.95)
    ln([(TX0, y + 1.8), (TX0 + 154, y + 1.8)], c="#ccc", w=0.2)
tx(TX0 + 2, TY0 + 63.5, "Signals 26–28 AWG; power 22 AWG. Keep W1 and W2 (motor) bundled away", 1.8, c=GRY)
tx(TX0 + 2, TY0 + 66.5, "from W4 / W5 (RFID). Twist each motor and RFID bundle.", 1.8, c=GRY)

# ---------------------------------------------------------------- PCB1 outline
rect(122, 96, 44, 120, c="#999", sw=0.3, dash="1.2,1", rx=1.5)
tx(124, 212.2, "PCB1 power/IO perfboard", 1.8, c="#888", it=True)
tx(124, 214.6, "(R1–R3, D1, D2, C1, C3, C5 here; C2/C4/C6 at device)", 1.6, c="#888", it=True)

# ---------------------------------------------------------------- notes
NX, NY = 14, 246
tx(NX, NY, "NOTES", 2.6, wt="bold")
notes = [
 "1. All GND symbols are one net. Star the grounds at PCB1; run motor/servo returns straight to PCB1, not through the ESP32.",
 "2. Supply: 5 V 3 A USB-C adapter. Peak ≈ 1.9 A if servo stalls during Wi-Fi TX; firmware never runs M1 and M2 together.",
 "3. D1 isolates the 5 V rail from the DevKitC micro-USB so the board can be flashed with the feeder powered. Never back-feed via 3V3.",
 "4. A3144 needs ≥ 4.5 V supply; its open-collector output is pulled up to 3V3 only. For SS49E use 3V3 supply + ADC1 pin.",
 "5. Set U4 to 9.0 V with no load before plugging U3. Verify the reader's rated voltage on its label/listing.",
 "6. Strapping pins (0, 2, 5, 12, 15) are left free. GPIO 34–39 are input-only, no pull-ups.",
 "7. Wire colours shown are the stock 28BYJ-48 and servo lead colours. Pin numbers J2-n / J3-n = DevKitC V4 headers.",
]
for i, n in enumerate(notes): tx(NX, NY + 4.6 + i * 4.6, n, 2.05)

# ---------------------------------------------------------------- title block
TBX, TBY = 268, 246
rect(TBX, TBY, 140, 39, sw=0.5)
ln([(TBX, TBY + 13), (TBX + 140, TBY + 13)], w=0.35); ln([(TBX, TBY + 26), (TBX + 140, TBY + 26)], w=0.35)
ln([(TBX + 70, TBY + 26), (TBX + 70, TBY + 39)], w=0.35); ln([(TBX + 105, TBY + 26), (TBX + 105, TBY + 39)], w=0.35)
tx(TBX + 2, TBY + 4, "TITLE", 1.7, c=GRY); tx(TBX + 2, TBY + 10.5, "CAT FEEDER — MVP WIRING DIAGRAM", 3.6, wt="bold")
tx(TBX + 2, TBY + 17, "PROJECT", 1.7, c=GRY); tx(TBX + 2, TBY + 23, "Microchip cat feeder · ESP32 · USB-C 5 V", 2.8)
tx(TBX + 2, TBY + 30, "DWG NO.", 1.7, c=GRY); tx(TBX + 2, TBY + 36, "CF-E-001", 3.0, wt="bold")
tx(TBX + 72, TBY + 30, "REV / DATE", 1.7, c=GRY); tx(TBX + 72, TBY + 36, "B · 2026-12-09", 2.6)
tx(TBX + 107, TBY + 30, "SHEET / SIZE", 1.7, c=GRY); tx(TBX + 107, TBY + 36, "1 of 1 · A3", 2.6)

svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297" '
       'font-family="DejaVu Sans, Arial, Helvetica, sans-serif">' + "\n".join(S) + "</svg>")
open(OUT, "w").write(svg)
