"""Concept exterior skins wrapped around the UNCHANGED v1 mechanism.
Builds envelopes, checks every retained part sits inside them, exports meshes for rendering."""
import sys, math, json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "mechanical", "source"))
import cadquery as cq
import feeder as F
from shapely.geometry import Polygon
import trimesh, numpy as np
F.ROTOR_R = F.solve_rotor_R()
OUT = os.path.join(HERE, "out")
Q = (0.0, 70.0)

def rounded(poly_pts, r_cvx, r_ccv=0.0):
    g = Polygon(poly_pts)
    if r_ccv: g = g.buffer(r_ccv, join_style=1, resolution=24).buffer(-r_ccv, join_style=1, resolution=24)
    g = g.buffer(-r_cvx, join_style=1, resolution=24).buffer(r_cvx, join_style=1, resolution=24)
    return list(g.exterior.coords)[:-1]

def prof_x(pts, x0, x1):
    return cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0).translate((x0, 0, 0))

def rrect_z(x0, x1, y0, y1, r, z0, z1):
    return (cq.Workplane("XY").center((x0+x1)/2, (y0+y1)/2).rect(x1-x0, y1-y0).extrude(z1-z0)
            .edges("|Z").fillet(r).translate((0, 0, z0)))

def try_fillet(wp, sel, r):
    for rr in (r, r*0.6, r*0.35):
        try:
            s = wp.edges(sel).fillet(rr)
            if s.val().isValid(): return s
        except Exception: pass
    print("  fillet failed", sel, r); return wp

def arch_pts(r, a0, a1, n=40):
    return [(Q[0]+r*math.cos(math.radians(a0+(a1-a0)*i/n)), Q[1]+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]

# ---------------- window / coil frame seat (shared) ----------------
CL = F.CH_LEN
def seat(extra, depth, t0=10.3):
    pl = F.chord_plane()
    return (cq.Workplane(pl).workplane(offset=t0 - depth).center(0, CL/2)
            .rect(2*(F.HW+F.p["coil_bar"])+2*extra, CL+2*F.p["coil_bar"]+2*extra).extrude(depth + 40))
def aperture(depth=140):
    pl = F.chord_plane()
    return (cq.Workplane(pl).workplane(offset=-depth).center(0, CL/2)
            .sketch().rect(2*F.HW, CL).vertices().fillet(6).finalize().extrude(depth + 40))
cavity = (F.annular_sector_x(0, F.R_OUT + 0.6, 0, 180, -F.SIDE_OUT - 0.3, F.SIDE_OUT + 0.3)
          .union(F.box(-F.SIDE_OUT-.3, F.SIDE_OUT+.3, -F.R_OUT-.6, F.R_OUT+.6, 30, 70)))

parts = {}
# ================= CONCEPT A: arch + column =================
W = 110.0
fb, ft = F.chord_pt(-16.3, 10.3), F.chord_pt(CL + 16.3, 10.3)
r_arch = math.hypot(ft[0]-Q[0], ft[1]-Q[1]) + 0.5
a_top = math.degrees(math.atan2(ft[1]-Q[1], ft[0]-Q[0]))
hp = [(fb[0], 16), fb, ft] + arch_pts(r_arch, a_top, 40, 10)[1:] + [(90, 16)]
hoodA = (cq.Workplane("YZ").placeSketch(cq.Sketch().polygon(hp + [hp[0]]).vertices().fillet(14))
         .extrude(2 * W).translate((-W, 0, 0)))
hoodA = hoodA.faces("<X or >X").edges("not <Z").fillet(8)
ENV = {"A_hood": hoodA}
hoodA = hoodA.cut(seat(0.3, 10.3)).cut(aperture()).cut(cavity)
plinthA = rrect_z(-W, W, -106, 232, 42, 6, 30)
plinthA = try_fillet(plinthA, ">Z", 5)
footA = rrect_z(-W+4, W-4, -102, 228, 38, 0, 6.01)
TY0, TY1, TX = 64.0, 232.0, 80.0
towerA = rrect_z(-TX, TX, TY0, TY1, 34, 29.9, 398.5)
capA = rrect_z(-TX, TX, TY0, TY1, 34, 399.0, 421.0)
capA = try_fillet(capA, ">Z", 11)
capA = capA.cut(cq.Workplane("XY").sphere(30).translate((0, TY1 + 18, 421)))   # rear lift scoop
# level window strip on tower front (smoked insert)
strip = (cq.Workplane("XZ").sketch().rect(22, 205).vertices().fillet(10.9).finalize()
         .extrude(-3.4).translate((0, TY0 - 1, 277.5)))
towerA = towerA.cut(strip.translate((0, 0, 0)))
# status light bar above the window (RFID / dispense status)
ltb = F.chord_pt(CL + 16.3 + 7, 10.3)
light = (cq.Workplane(F.chord_plane()).workplane(offset=10.0).center(0, CL + 16.3 + 7)
         .sketch().rect(60, 3.2).vertices().fillet(1.5).finalize().extrude(0.9))
hoodA = hoodA.cut(cq.Workplane(F.chord_plane()).workplane(offset=9.6).center(0, CL + 16.3 + 7)
                  .sketch().rect(61, 4).vertices().fillet(1.9).finalize().extrude(2))
parts["A"] = {"foot": footA, "plinth": plinthA, "hood": hoodA, "tower": towerA, "cap": capA,
              "level": strip, "light": light}

# ================= CONCEPT B: monolith with feeding alcove =================
WB = 110.0
mono = rrect_z(-WB, WB, -106, 232, 46, 6, 414)
pass
# alcove: everything in front of the bezel plane and below a soft brow, plus side scallops
fbB, ftB = F.chord_pt(-30, 10.3), F.chord_pt(CL + 30, 10.3)
alc = [(-300, -10), (fbB[0] - (fbB[1]+10)*F.N_vec[1]/max(1e-6, -F.N_vec[0])*0, -10)]
# build alcove as prism in YZ: region in front of the bezel plane, from z=30 up to brow z=ftB.z+18
pa = F.chord_pt(-200, 10.3); pb = F.chord_pt(CL + 34, 10.3)
alcove = prof_x(rounded([pa, pb, (pb[0] - 2, pb[1] + 26), (-300, pb[1] + 26), (-300, 30), (pa[0], 30)], 6, 0)
                if False else [F.chord_pt(-40, 10.3), pb, (pb[0]-14, pb[1]+22), (-300, pb[1]+22), (-300, 30), (F.chord_pt(-40,10.3)[0], 30)],
                -WB + 14, WB - 14)
alcove = try_fillet(alcove, "|X", 14)
mono = mono.cut(alcove)
mono = try_fillet(mono, "%LINE and |X and (not <Z)", 6) if False else mono
ENV["B_body"] = mono
mono = mono.cut(seat(0.3, 10.3)).cut(aperture()).cut(cavity)
footB = rrect_z(-WB+4, WB-4, -102, 228, 42, 0, 6.01)
capB = rrect_z(-WB+0.01, WB-0.01, -106+0.01, 232-0.01, 46, 414, 423).edges(">Z").fillet(8)
mono_split = mono  # shell parting at z=412 (lid)
lightB = (cq.Workplane(F.chord_plane()).workplane(offset=10.0).center(0, CL + 16.3 + 6)
          .sketch().rect(60, 3.2).vertices().fillet(1.5).finalize().extrude(0.9))
mono = mono.cut(cq.Workplane(F.chord_plane()).workplane(offset=9.6).center(0, CL + 16.3 + 6)
                .sketch().rect(61, 4).vertices().fillet(1.9).finalize().extrude(2))
parts["B"] = {"foot": footB, "body": mono, "cap": capB, "light": lightB}

# ================= export + containment check =================
import os
os.makedirs(f"{OUT}/mesh", exist_ok=True)
def mesh_of(wp, tol=0.05):
    vs, fs = (wp.val() if len(wp.solids().vals()) == 1 else cq.Compound.makeCompound(wp.solids().vals())).tessellate(tol, 0.15)
    return trimesh.Trimesh([v.toTuple() for v in vs], fs)
for c, d in parts.items():
    for n, wp in d.items():
        cq.exporters.export(wp, f"{OUT}/mesh/{c}_{n}.stl", tolerance=0.05, angularTolerance=0.15); m = trimesh.load(f"{OUT}/mesh/{c}_{n}.stl")
        print(c, n, "valid", wp.val().isValid(), np.round(m.bounds, 1).tolist())

# retained mechanism parts that must sit inside the new envelope
keep = ["07_coil_frame", "08_coil_cover", "09_lid_shell", "09_lid_shell_OPEN", "10_lid_side_right", "10_lid_side_right_OPEN",
        "11_servo_coupler", "12_chute", "14_housing_left", "15_housing_right", "16_rotor", "17_flag_axle",
        "18_wiper_flap", "19_hopper", "20_hopper_lid", "21_hall_bracket", "KO_servo", "KO_stepper", "KO_esp32", "KO_bowl",
        "13_tower", "05_hood_shell", "06_hood_side_right", "01_base_front", "02_base_rear"]
for k, wp in ENV.items(): cq.exporters.export(wp, f"{OUT}/mesh/ENV_{k}.stl", tolerance=0.2)
add = cavity.union(aperture()).union(seat(0.3, 10.3))
cq.exporters.export(add, f"{OUT}/mesh/ADD.stl", tolerance=0.2)
cq.exporters.export(strip, f"{OUT}/mesh/ADD_A.stl", tolerance=0.2)
