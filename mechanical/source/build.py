"""Builds every part, runs checks, exports STL (print-oriented) + STEP assembly + renders + report data."""
import json, math, os, sys, time, itertools
import cadquery as cq
import numpy as np
import trimesh
import feeder as F

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(f"{OUT}/stl", exist_ok=True)
os.makedirs(f"{OUT}/step", exist_ok=True)
os.makedirs(f"{OUT}/renders", exist_ok=True)
t0 = time.time()
p = F.P

# ---------------------------------------------------------------- build
F.ROTOR_R = F.solve_rotor_R()
pv = F.pocket_volume_ml(F.ROTOR_R)
print("rotor R", F.ROTOR_R, "pocket mL", pv)

hl, hr, hdims = F.make_housing_halves()
hood_shell, hood_right = F.make_hood_parts()
lid_shell_c, lid_right_c = F.lid_body(closed=True)
hopper, ztop, hg = F.make_hopper()
skin_l, skin_r = F.make_hood_skins()

# name: (workplane, material, print-down direction, colour)
PETG, TPU, ASA = "PETG", "TPU 95A", "PETG or ASA"
parts = {
    "01_base_front":        (F.make_base_front(),      PETG, (0, 0, -1), "#33373a"),
    "02_base_rear":         (F.make_base_rear(),       PETG, (0, 0, 1),  "#33373a"),
    "03_base_rear_cover":   (F.make_base_rear_cover(), PETG, (0, 0, -1), "#7d8a93"),
    "04_rfid_cover":        (F.make_rfid_cover(),      PETG, (0, 0, -1), "#7d8a93"),
    "05_hood_shell":        (hood_shell,               ASA,  (-1, 0, 0), "#e8e4da"),
    "06_hood_side_right":   (hood_right,               ASA,  (-1, 0, 0), "#e8e4da"),
    "07_coil_frame":        (F.make_coil_frame(),      ASA,  (0, -F.N_vec[0], -F.N_vec[1]), "#2a2d30"),
    "08_coil_cover":        (F.make_coil_cover(),      ASA,  (0, -F.N_vec[0], -F.N_vec[1]), "#2a2d30"),
    "09_lid_shell":         (lid_shell_c,              PETG, (-1, 0, 0), "#7fb3d5"),
    "10_lid_side_right":    (lid_right_c,              PETG, (1, 0, 0),  "#7fb3d5"),
    "11_servo_coupler":     (F.make_coupler(),         PETG, (-1, 0, 0), "#d35400"),
    "12_chute":             (F.chute_solid(),          PETG, (0, math.sqrt(.5), -math.sqrt(.5)), "#a3c586"),
    "13_tower":             (F.make_tower(),           PETG, (0, 0, 1),  "#e8e4da"),
    "14_housing_left":      (hl,                       PETG, (-1, 0, 0), "#a3c586"),
    "15_housing_right":     (hr,                       PETG, (1, 0, 0),  "#a3c586"),
    "16_rotor":             (F.make_rotor(),           PETG, (-1, 0, 0), "#27ae60"),
    "17_flag_axle":         (F.make_flag_axle(),       PETG, (-1, 0, 0), "#d35400"),
    "18_wiper_flap":        (F.make_flap(),            TPU,  (0, -1, 0), "#c0392b"),
    "21_hall_bracket":      (F.make_hall_bracket(),    PETG, (1, 0, 0),  "#d35400"),
    "19_hopper":            (hopper,                   PETG, (0, 0, 1),  "#dfe9ef"),
    "20_hopper_lid":        (F.make_hopper_lid(ztop, hg), PETG, (0, 0, 1), "#33373a"),
    "22_hood_skin_left":    (skin_l,                   ASA,  (-1, 0, 0), "#ece8df"),
    "23_hood_skin_right":   (skin_r,                   ASA,  (1, 0, 0),  "#ece8df"),
    "24_column_lower":      (F.make_column_lower(),    ASA,  (0, 0, 1),  "#ece8df"),
    "25_column_upper":      (F.make_column_upper(ztop), ASA, (0, 0, 1),  "#ece8df"),
}
keep = F.keepouts()
print(f"built {len(parts)} parts in {time.time()-t0:.0f}s")

report = {"rotor_R": F.ROTOR_R, "pocket_ml": pv, "target_ml": p["cup_ml"] * p["portion_frac"],
          "hopper": {"funnel_h": hg["hf"], "straight_h": hs if (hs := hg["hs"]) else 0,
                     "volume_l": (hg["vf"] + hg["vs"]) / 1e6, "top_z": ztop}}

# ---------------------------------------------------------------- validity
report["parts"] = {}
for n, (wp, mat, down, col) in parts.items():
    s = wp.val() if len(wp.solids().vals()) == 1 else cq.Compound.makeCompound(wp.solids().vals())
    report["parts"][n] = {"valid": s.isValid(), "solids": len(wp.solids().vals()),
                          "volume_cm3": round(s.Volume() / 1000, 1), "material": mat}

# ---------------------------------------------------------------- print orientation
def orient(shape, down):
    d = cq.Vector(*down).normalized()
    tgt = cq.Vector(0, 0, -1)
    ax = d.cross(tgt)
    ang = math.degrees(math.acos(max(-1, min(1, d.dot(tgt)))))
    s = shape
    if ax.Length > 1e-9:
        s = s.rotate(cq.Vector(0, 0, 0), ax.normalized(), ang)
    elif ang > 90:
        s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
    bb = s.BoundingBox()
    return s.translate(cq.Vector(-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


def to_mesh(shape, tol=0.08, ang=0.25):
    vs, fs = shape.tessellate(tol, ang)
    return trimesh.Trimesh(np.array([(v.x, v.y, v.z) for v in vs]), np.array(fs), process=True)


bed = p["bed"]
report["print"] = {}
for n, (wp, mat, down, col) in parts.items():
    s = wp.val() if len(wp.solids().vals()) == 1 else cq.Compound.makeCompound(wp.solids().vals())
    o = orient(s, down)
    bb = o.BoundingBox()
    fits = sorted([bb.xlen, bb.ylen])[1] <= max(bed[:2]) and min(bb.xlen, bb.ylen) <= min(bed[:2]) and bb.zlen <= bed[2]
    fits = (bb.xlen <= bed[0] and bb.ylen <= bed[1] or bb.ylen <= bed[0] and bb.xlen <= bed[1]) and bb.zlen <= bed[2]
    cq.exporters.export(cq.Workplane().add(o), f"{OUT}/stl/{n}.stl", tolerance=0.02, angularTolerance=0.1)
    m = to_mesh(o, 0.05, 0.2)
    # overhang analysis: down-facing triangles not on the bed
    nz = m.face_normals[:, 2]
    cz = m.triangles_center[:, 2]
    area = m.area_faces
    off_bed = cz > 0.3
    steep = off_bed & (nz < -math.cos(math.radians(45)) - 0.02)      # >45 deg overhang
    flat = steep & (nz < -0.995)                                     # bridges / ceilings
    tilted = steep & ~flat
    # bridge spans: connected flat-down regions, shortest in-plane extent
    spans = []
    if flat.any():
        sub = m.submesh([np.where(flat)[0]], append=True)
        for comp in sub.split(only_watertight=False):
            if comp.area < 1.0:
                continue
            pts = comp.vertices[:, :2]
            # min-width via PCA-aligned extents
            c = pts - pts.mean(0)
            _, _, vt = np.linalg.svd(c, full_matrices=False)
            ext = np.ptp(c @ vt.T, axis=0)
            spans.append(round(float(min(ext)), 1))
    report["print"][n] = {
        "bbox": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)], "fits_bed": bool(fits),
        "overhang_gt45_tilted_mm2": round(float(area[tilted].sum()), 1),
        "bridge_area_mm2": round(float(area[flat].sum()), 1),
        "max_bridge_span_mm": max(spans) if spans else 0.0,
        "n_bridges": len(spans)}
    print(n, report["print"][n])

# ---------------------------------------------------------------- interference
def vol_int(a, b):
    try:
        ba, bb_ = a.BoundingBox(), b.BoundingBox()
        if (ba.xmax < bb_.xmin or bb_.xmax < ba.xmin or ba.ymax < bb_.ymin or bb_.ymax < ba.ymin
                or ba.zmax < bb_.zmin or bb_.zmax < ba.zmin):
            return 0.0
        return a.intersect(b).Volume()
    except Exception as ex:
        return float("nan")


def S(wp):
    return wp.val() if len(wp.solids().vals()) == 1 else cq.Compound.makeCompound(wp.solids().vals())


static = {n: S(v[0]) for n, v in parts.items() if n not in ("09_lid_shell", "10_lid_side_right", "16_rotor", "18_wiper_flap")}
static.update({f"KO_{k}": S(v) for k, v in keep.items()})
inter = {}
names = list(static)
for a, b in itertools.combinations(names, 2):
    if a.startswith("KO_") and b.startswith("KO_"):
        continue
    v = vol_int(static[a], static[b])
    if v > 0.5 or v != v:
        inter[f"{a} x {b}"] = round(v, 2)
print("static interferences:", inter)
report["interference_static"] = inter

# lid sweep (closed -> open in 8 steps)
lid_sweep = {}
lidparts = {"09_lid_shell": S(lid_shell_c), "10_lid_side_right": S(lid_right_c)}
for k in range(0, 9):
    ang = -p["lid_open_rot"] * k / 8
    for ln, ls in lidparts.items():
        lr = ls.rotate(cq.Vector(0, F.Qy, F.Qz), cq.Vector(1, F.Qy, F.Qz), ang)
        for n, s in static.items():
            if n in ("11_servo_coupler",) and ln == "10_lid_side_right":
                continue
            v = vol_int(lr, s)
            if v > 0.5 or v != v:
                lid_sweep[f"{ln}@{ang:.1f}deg x {n}"] = round(v, 2)
print("lid sweep:", lid_sweep)
report["interference_lid_sweep"] = lid_sweep

# rotor sweep 0..60 deg in 6 steps vs housing (flap separately)
rot = S(parts["16_rotor"][0])
flap = S(parts["18_wiper_flap"][0])
rs = {}
for k in range(7):
    ang = 60 * k / 6
    rr = rot.rotate(cq.Vector(0, F.RY, F.RZ), cq.Vector(1, F.RY, F.RZ), ang)
    for n in ("14_housing_left", "15_housing_right", "13_tower", "19_hopper", "21_hall_bracket"):
        v = vol_int(rr, static[n])
        if v > 0.5:
            rs[f"rotor@{ang:.0f} x {n}"] = round(v, 2)
    vf = vol_int(rr, flap)
    rs[f"rotor@{ang:.0f} x flap (intended wipe)"] = round(vf, 2)
print("rotor sweep:", rs)
report["interference_rotor"] = rs
# flap vs housing
report["flap_x_housing"] = round(vol_int(flap, static["14_housing_left"]) + vol_int(flap, static["15_housing_right"]), 2)

# ---------------------------------------------------------------- STEP assembly
assy = cq.Assembly(name="cat_feeder")
for n, (wp, mat, down, col) in parts.items():
    assy.add(wp, name=n, color=cq.Color(col))
for k, v in keep.items():
    assy.add(v, name=f"KEEPOUT_{k}", color=cq.Color(0.9, 0.2, 0.2, 0.35))
assy.save(f"{OUT}/step/cat_feeder_assembly.step")
for n, (wp, *_r) in parts.items():
    cq.exporters.export(wp, f"{OUT}/step/{n}.step")

# meshes in assembly position for renders
os.makedirs(f"{OUT}/_mesh", exist_ok=True)
for n, (wp, mat, down, col) in parts.items():
    to_mesh(S(wp), 0.3, 0.4).export(f"{OUT}/_mesh/{n}.stl")
for k, v in keep.items():
    to_mesh(S(v), 0.3, 0.4).export(f"{OUT}/_mesh/KO_{k}.stl")
lo, ro = F.lid_body(closed=False)
to_mesh(S(lo), 0.3, 0.4).export(f"{OUT}/_mesh/09_lid_shell_OPEN.stl")
to_mesh(S(ro), 0.3, 0.4).export(f"{OUT}/_mesh/10_lid_side_right_OPEN.stl")

# geometry facts for the report
g = {}
g["window_w"], g["window_h"] = 2 * F.HW, F.CH_LEN
g["rim_z"] = F.RIM_Z
g["overall_h"] = ztop + 3
g["footprint"] = [p["base_x"], p["base_y1"] - p["base_y0"]]
g["chute_slope_deg"] = 45.0
g["rotor_c"] = [F.RY, F.RZ]
report["geom"] = g
report["colors"] = {n: v[3] for n, v in parts.items()}
json.dump(report, open(f"{OUT}/report.json", "w"), indent=1)
print(f"done in {time.time()-t0:.0f}s")
