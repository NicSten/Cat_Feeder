import json, glob, os, sys, math
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.colors import to_rgb

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
rep = json.load(open(f"{OUT}/report.json"))
cols = rep["colors"]
def _sub(m, size=7.0):
    v, f = trimesh.remesh.subdivide_to_size(m.vertices, m.faces, max_edge=size, max_iter=12)
    return trimesh.Trimesh(v, f, process=False)


M = {os.path.basename(f)[:-4]: _sub(trimesh.load(f)) for f in glob.glob(f"{OUT}/_mesh/*.stl")}
LIGHT = np.array([-0.4, -0.7, 0.8]); LIGHT /= np.linalg.norm(LIGHT)


def col_of(n):
    base = n.replace("_OPEN", "")
    if base.startswith("KO_"):
        return {"KO_bowl": "#b0b7bd", "KO_stepper": "#c0392b", "KO_servo": "#2c3e50", "KO_esp32": "#16a085"}[base]
    return cols[base]


def draw(ax, names, offsets=None, alpha=1.0, elev=22, azim=-125):
    tris, fc = [], []
    for n in names:
        m = M[n]
        v = m.vertices + (offsets.get(n, 0) if offsets else 0)
        t = v[m.faces]
        sh = np.clip(m.face_normals @ LIGHT, 0, 1) * 0.6 + 0.4
        c = np.array(to_rgb(col_of(n)))
        tris.append(t); fc.append(np.clip(c[None] * sh[:, None], 0, 1))
    T = np.concatenate(tris); C = np.concatenate(fc)
    # painter's sort along view direction
    e, a = math.radians(elev), math.radians(azim)
    view = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    order = np.argsort(T.mean(1) @ view)
    pc = Poly3DCollection(T[order], facecolors=C[order], edgecolors="none", linewidths=0, alpha=alpha)
    ax.add_collection3d(pc)
    allv = T.reshape(-1, 3)
    mn, mx = allv.min(0), allv.max(0)
    ctr, r = (mn + mx) / 2, (mx - mn).max() / 2
    ax.set_xlim(ctr[0] - r, ctr[0] + r); ax.set_ylim(ctr[1] - r, ctr[1] + r); ax.set_zlim(ctr[2] - r, ctr[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev, azim); ax.set_axis_off()


parts = sorted(k for k in M if not k.startswith("KO_") and not k.endswith("_OPEN"))
lid = ["09_lid_shell", "10_lid_side_right"]
ko = ["KO_bowl", "KO_stepper", "KO_servo"]
open_set = [n for n in parts if n not in lid] + [f"{n}_OPEN" for n in lid] + ko
closed_set = parts + ko

for name, names, elev, azim, title in [
        ("01_assembly_lid_open", open_set, 20, -125, "Assembled, lid open (feeding)"),
        ("02_assembly_lid_closed", closed_set, 20, -125, "Lid closed (wrong cat / no cat)"),
        ("03_rear_view", closed_set, 25, 55, "Rear: tower, hopper, servo side")]:
    fig = plt.figure(figsize=(9, 9), dpi=130)
    ax = fig.add_subplot(111, projection="3d")
    draw(ax, names, elev=elev, azim=azim)
    ax.set_title(title, fontsize=13)
    fig.tight_layout(); fig.savefig(f"{OUT}/renders/{name}.png", bbox_inches="tight"); plt.close(fig)
    print(name)

# exploded
off = {"20_hopper_lid": (0, 0, 190), "19_hopper": (0, 0, 120), "13_tower": (0, 60, 0),
       "14_housing_left": (-60, 60, 40), "15_housing_right": (60, 60, 40), "16_rotor": (0, 60, 40),
       "17_flag_axle": (-110, 60, 40), "21_hall_bracket": (-90, 60, 70), "18_wiper_flap": (0, 60, 80),
       "12_chute": (0, 20, 30), "05_hood_shell": (0, -40, 0), "06_hood_side_right": (90, -40, 0),
       "09_lid_shell_OPEN": (0, -40, 70), "10_lid_side_right_OPEN": (60, -40, 70),
       "11_servo_coupler": (130, -40, 0), "07_coil_frame": (0, -130, 0), "08_coil_cover": (0, -160, 0),
       "01_base_front": (0, -40, -70), "02_base_rear": (0, 60, -70), "03_base_rear_cover": (0, 60, -110),
       "04_rfid_cover": (0, -40, -110), "22_hood_skin_left": (-230, -60, 0), "23_hood_skin_right": (230, -60, 0),
       "24_column_lower": (0, 230, 0), "25_column_upper": (0, 230, 150)}
off = {k: np.array(v, float) for k, v in off.items()}
fig = plt.figure(figsize=(11, 11), dpi=130)
ax = fig.add_subplot(111, projection="3d")
draw(ax, [n for n in parts if n not in lid] + [f"{n}_OPEN" for n in lid], offsets=off, elev=18, azim=-130)
ax.set_title(f"Exploded view ({len(parts)} printed parts)", fontsize=13)
fig.tight_layout(); fig.savefig(f"{OUT}/renders/04_exploded.png", bbox_inches="tight"); plt.close(fig)
print("exploded")

# section at x = 0 (kibble path) and x = -45 (lid/hood)
for xs, nm in ((0.0, "05_section_x0_kibble_path"), (-62.0, "06_section_lid_open_vs_closed")):
    fig, ax = plt.subplots(figsize=(9, 11), dpi=130)
    names = (parts + ko) if xs == 0 else open_set + lid
    for n in names:
        m = M[n]
        sec = m.section(plane_origin=[xs, 0, 0], plane_normal=[1, 0, 0])
        if sec is None:
            continue
        p2, T = sec.to_2D(to_2D=np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -xs], [0, 0, 0, 1]], float))
        c = col_of(n)
        ls = "--" if n in lid else "-"
        for poly in p2.polygons_full:
            xy = np.array(poly.exterior.coords)
            ax.fill(xy[:, 0], xy[:, 1], color=c, alpha=0.25 if n in lid else 0.85, lw=0)
            ax.plot(xy[:, 0], xy[:, 1], color="k" if n not in lid else "#1f618d", lw=0.5, ls=ls)
            for h in poly.interiors:
                h = np.array(h.coords); ax.fill(h[:, 0], h[:, 1], color="white"); ax.plot(h[:, 0], h[:, 1], "k", lw=0.4)
    ax.set_aspect("equal"); ax.set_xlabel("Y (mm)  <- front (cat side)      rear ->"); ax.set_ylabel("Z (mm)")
    ax.grid(alpha=0.25)
    if xs == 0:
        ax.set_title("Section X=0: hopper -> metering rotor -> 45 deg chute -> bowl", fontsize=11)
        ax.annotate("6-pocket rotor\n7.39 mL / pocket", (150, 228), (205, 300), arrowprops=dict(arrowstyle="->"), fontsize=9)
        ax.annotate("TPU wiper", (132.5, 245), (60, 300), arrowprops=dict(arrowstyle="->"), fontsize=9)
        ax.annotate("chute", (90, 125), (150, 110), arrowprops=dict(arrowstyle="->"), fontsize=9)
        ax.annotate("RFID coil\nframe", (-95, 120), (-150, 180), arrowprops=dict(arrowstyle="->"), fontsize=9)
        ax.set_xlim(-170, 260)
    else:
        ax.set_title("Section X=-62: lid open (solid) vs closed (dashed)", fontsize=11)
    fig.tight_layout(); fig.savefig(f"{OUT}/renders/{nm}.png", bbox_inches="tight"); plt.close(fig)
    print(nm)

# print-plate thumbnails
stls = sorted(glob.glob(f"{OUT}/stl/*.stl"))
n = len(stls); cols_n = 6; rows = math.ceil(n / cols_n)
fig = plt.figure(figsize=(cols_n * 3, rows * 3.2), dpi=110)
for i, f in enumerate(stls):
    ax = fig.add_subplot(rows, cols_n, i + 1, projection="3d")
    nm = os.path.basename(f)[:-4]
    m = trimesh.load(f)
    if len(m.faces) > 60000:
        m = m.simplify_quadric_decimation(face_count=60000) if hasattr(m, "simplify_quadric_decimation") else m
    M[nm + "_P"] = _sub(m, 6.0)
    cols[nm + "_P"] = cols[nm]
    draw(ax, [nm + "_P"], elev=28, azim=-60)
    ax.set_title(nm, fontsize=8)
fig.suptitle("Print orientation (as exported, bed = Z0, no supports)", fontsize=12)
fig.tight_layout(); fig.savefig(f"{OUT}/renders/07_print_orientations.png", bbox_inches="tight"); plt.close(fig)
print("plates")
