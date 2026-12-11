"""Groups the print-oriented part STLs from build.py onto build plates for batch printing.

    python3 build.py out                       # makes out/stl/*.stl (one per part, print-oriented)
    python3 plates.py out ../plates             # packs them into plates, writes ../plates/

Writes to the destination folder:
    Pxx_<name>.3mf          one file per plate, each part a separate object (so per-object
                            settings such as layer height still work in the slicer)
    plates.json             plate contents, positions, material, grams and time estimates
    PLATES.md               the human-readable plate table
    plates_preview.png      top view of every plate

Plate grouping rules: one material and one colour per plate, parts that like the same layer
height together, tall parts with tall parts, food-contact parts on their own food-safe plates.
Packing is bounding-box MaxRects (parts may turn about Z; print orientation is never changed).
Edit PLATES below to regroup; the script fails loudly if a plate no longer fits the bed.
"""
import argparse, json, math, os, sys
import numpy as np
import trimesh
from shapely.geometry import MultiPoint

HERE = os.path.dirname(os.path.abspath(__file__))

# Default bed: 256 x 256 x 256 mm (Bambu Lab X1 / P1 / A1 class). Override with --bed.
BED = (256.0, 256.0, 256.0)
MARGIN = 6.0      # keep-out around the bed edge
GAP = 6.0         # space between parts

CHARCOAL, OAT, NATURAL, ANY = "charcoal", "oat (matte)", "natural, food-safe", "any"
# README print table: part prefix -> (layer mm, walls, infill %)
SETTINGS = {
    "01": (0.24, 4, 25), "02": (0.24, 4, 25), "03": (0.20, 3, 30), "04": (0.20, 3, 30),
    "05": (0.20, 3, 20), "06": (0.20, 4, 40), "07": (0.20, 3, 30), "08": (0.20, 2, 100),
    "09": (0.20, 3, 30), "10": (0.20, 4, 50), "11": (0.12, 4, 100), "12": (0.20, 3, 20),
    "13": (0.24, 3, 15), "14": (0.16, 4, 40), "15": (0.16, 4, 40), "16": (0.12, 4, 60),
    "17": (0.12, 4, 100), "18": (0.20, 2, 100), "19": (0.24, 2, 15), "20": (0.20, 3, 20),
    "21": (0.16, 4, 100), "22": (0.16, 3, 15), "23": (0.16, 3, 15), "24": (0.20, 3, 100),
    "25": (0.20, 3, 100)}

# id, name, material, colour, [part names (repeat a name for extra copies)], note
PLATES = [
    ("P01", "plinth_front", "PETG", CHARCOAL, ["01_base_front"], "Largest part; fills the bed."),
    ("P02", "plinth_rear", "PETG", CHARCOAL, ["02_base_rear", "04_rfid_cover"],
     "Base rear prints upside down (top on bed)."),
    ("P03", "window_bezel", "PETG or ASA", CHARCOAL, ["07_coil_frame", "08_coil_cover"],
     "Low, flat parts. Coil cover is 100 % infill."),
    ("P04", "hopper_cap", "PETG", CHARCOAL, ["20_hopper_lid"], "Top face on bed (45° chamfer)."),
    ("P05", "hood_and_lid", "PETG or ASA", OAT, ["05_hood_shell", "09_lid_shell"],
     "Two tall parts, each lying on its left wall."),
    ("P06", "hood_and_lid_sides", "PETG or ASA", OAT, ["06_hood_side_right", "10_lid_side_right"],
     "Two flat right-hand side plates."),
    ("P07", "tower", "PETG", CHARCOAL, ["13_tower"],
     "230 mm tall, deck on bed. Hidden by the column, so any colour works; charcoal keeps both "
     "the charcoal and oat spools inside 2 kg each with margin."),
    ("P08", "hopper_and_chute", "PETG, food-safe", NATURAL, ["19_hopper", "12_chute"],
     "Food path. Stainless nozzle. Hopper upside down: 155 mm tall on a thin rim, so add a 5 mm brim."),
    ("P09", "metering_parts", "PETG, food-safe", NATURAL,
     ["14_housing_left", "15_housing_right", "16_rotor", "16_rotor", "11_servo_coupler", "17_flag_axle",
      "21_hall_bracket", "03_base_rear_cover"],
     "Precision plate, with a spare rotor. Set the rotors, coupler and flag axle to 0.12 mm per object, "
     "the housings and hall bracket to 0.16, the base cover to 0.16 or 0.20. "
     "The coupler, flag axle, hall bracket and base cover are not food parts; food-safe PETG is "
     "just the material already loaded. The base cover sits under the plinth, so colour does not show."),
    ("P10", "hood_skin_left", "PETG or ASA", OAT, ["22_hood_skin_left"], "Outer face on bed."),
    ("P11", "hood_skin_right", "PETG or ASA", OAT, ["23_hood_skin_right"], "Outer face on bed."),
    ("P12", "column_lower", "PETG or ASA", OAT, ["24_column_lower"],
     "228 mm tall, upside down, on a thin rim: add a 5–8 mm brim. Vase-like shell: watch for wobble near the top."),
    ("P13", "column_upper", "PETG or ASA", OAT, ["25_column_upper"], "Upside down (top ring on bed)."),
    ("P14", "wiper_flaps", "TPU 95A", ANY, ["18_wiper_flap", "18_wiper_flap"],
     "One flap plus one spare. Slow (≈25 mm/s) for TPU."),
]

# Rough sustained PETG throughput (g/h) at quality speeds on a 256 mm Bambu/Prusa-MK4-class
# printer, by layer height. Tall thin shells print slower than this; expect +/-30 %.
RATE_G_PER_H = {0.24: 32.0, 0.20: 26.0, 0.16: 19.0, 0.12: 13.0}
TPU_RATE = 8.0
PLATE_OVERHEAD_H = 0.15   # heat-up, levelling, first layer


# ---------------------------------------------------------------- packing (MaxRects, best short side)
def pack(items, W, H):
    """items: list of (key, w, h). Returns {key: (x, y, rotated)} or None if they don't fit."""
    free = [(0.0, 0.0, W, H)]
    out = {}
    for key, w, h in sorted(items, key=lambda t: -t[1] * t[2]):
        best = None
        for (fx, fy, fw, fh) in free:
            for rw, rh, rot in ((w, h, False), (h, w, True)):
                if rw <= fw + 1e-6 and rh <= fh + 1e-6:
                    score = (min(fw - rw, fh - rh), max(fw - rw, fh - rh))
                    if best is None or score < best[0]:
                        best = (score, fx, fy, rw, rh, rot)
        if best is None:
            return None
        _, x, y, rw, rh, rot = best
        out[key] = (x, y, rot)
        placed = (x, y, rw, rh)
        nf = []
        for f in free:                          # split every free rect the new part overlaps
            fx, fy, fw, fh = f
            px, py, pw, ph = placed
            if px >= fx + fw or px + pw <= fx or py >= fy + fh or py + ph <= fy:
                nf.append(f)
                continue
            if px > fx:
                nf.append((fx, fy, px - fx, fh))
            if px + pw < fx + fw:
                nf.append((px + pw, fy, fx + fw - px - pw, fh))
            if py > fy:
                nf.append((fx, fy, fw, py - fy))
            if py + ph < fy + fh:
                nf.append((fx, py + ph, fw, fy + fh - py - ph))
        free = [a for a in nf if not any(a != b and a[0] >= b[0] and a[1] >= b[1]
                and a[0] + a[2] <= b[0] + b[2] and a[1] + a[3] <= b[1] + b[3] for b in nf)]
    return out


def min_rect_turn(mesh):
    """Z rotation (rad) that minimises the part's footprint rectangle."""
    hull = MultiPoint(mesh.vertices[:, :2]).convex_hull
    c = np.array(hull.minimum_rotated_rectangle.exterior.coords)
    e = c[1] - c[0]
    ang = -math.atan2(e[1], e[0])
    b = mesh.bounds
    test = mesh.copy()
    test.apply_transform(trimesh.transformations.rotation_matrix(ang, (0, 0, 1)))
    tb = test.bounds
    if np.prod((tb[1] - tb[0])[:2]) < np.prod((b[1] - b[0])[:2]) - 1.0:
        return ang
    return 0.0


def layer_of(name):
    return SETTINGS[name[:2]][0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", help="build.py output folder (has stl/ and report.json)")
    ap.add_argument("dest", nargs="?", help="where to write plates (default OUT/plates_out)")
    ap.add_argument("--bed", nargs=3, type=float, default=BED, metavar=("X", "Y", "Z"))
    a = ap.parse_args()
    dest = a.dest or os.path.join(a.out, "plates_out")
    os.makedirs(dest, exist_ok=True)
    bx, by, bz = a.bed

    fil_path = os.path.join(HERE, "..", "..", "docs", "bom", "filament.json")
    grams = {k: v["grams"] for k, v in json.load(open(fil_path)).items()}

    used = [n for pl in PLATES for n in pl[4]]
    all_parts = sorted(f[:-4] for f in os.listdir(os.path.join(a.out, "stl")) if f.endswith(".stl"))
    missing = sorted(set(all_parts) - set(used))
    unknown = sorted(set(used) - set(all_parts))
    if missing or unknown:
        sys.exit(f"plate list out of sync with CAD. Not on any plate: {missing}. Unknown: {unknown}")

    summary, failures = [], []
    for pid, pname, mat, colour, names, note in PLATES:
        meshes = []
        for i, n in enumerate(names):
            m = trimesh.load(os.path.join(a.out, "stl", f"{n}.stl"))
            m.apply_transform(trimesh.transformations.rotation_matrix(min_rect_turn(m), (0, 0, 1)))
            m.apply_translation(-m.bounds[0])
            meshes.append((f"{n}" if names.count(n) == 1 else f"{n}_{names[:i + 1].count(n)}", n, m))
        too_tall = [k for k, _, m in meshes if m.bounds[1][2] > bz + 1e-6]
        items = [(k, m.bounds[1][0] + GAP, m.bounds[1][1] + GAP) for k, _, m in meshes]
        pos = pack(items, bx - 2 * MARGIN + GAP, by - 2 * MARGIN + GAP)
        if pos is None or too_tall:
            failures.append(f"{pid} {pname}: " + ("too tall: %s" % too_tall if too_tall else "does not fit the bed"))
            continue
        # centre the packed group on the bed
        placed = []
        for k, n, m in meshes:
            x, y, rot = pos[k]
            mm = m.copy()
            if rot:
                mm.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, (0, 0, 1)))
                mm.apply_translation(-mm.bounds[0])
            mm.apply_translation((x, y, 0))
            placed.append((k, n, mm))
        lo = np.min([m.bounds[0] for _, _, m in placed], axis=0)
        hi = np.max([m.bounds[1] for _, _, m in placed], axis=0)
        shift = np.array([(bx - (hi[0] - lo[0])) / 2 - lo[0], (by - (hi[1] - lo[1])) / 2 - lo[1], 0])
        scene = trimesh.Scene()
        parts_out, g_total, hours = [], 0, PLATE_OVERHEAD_H
        for k, n, m in placed:
            m.apply_translation(shift)
            scene.add_geometry(m, node_name=k, geom_name=k)
            g = grams[n]
            g_total += g
            lh = layer_of(n)
            hours += g / (TPU_RATE if "TPU" in mat else RATE_G_PER_H[lh])
            parts_out.append({"part": n, "copy": k, "layer_mm": lh, "grams": g,
                              "xy_min": [round(float(v), 1) for v in m.bounds[0][:2]],
                              "size": [round(float(v), 1) for v in (m.bounds[1] - m.bounds[0])]})
        fname = f"{pid}_{pname}.3mf"
        scene.export(os.path.join(dest, fname))
        layers = sorted({p["layer_mm"] for p in parts_out}, reverse=True)
        summary.append({"id": pid, "name": pname, "file": fname, "material": mat,
                        "colour": colour, "layers_mm": layers, "grams": g_total,
                        "hours": round(hours, 1), "max_height_mm": round(float(hi[2]), 1),
                        "note": note, "parts": parts_out})
        print(f"{pid} {pname:20s} {len(names)} parts  {g_total:4d} g  ~{hours:4.1f} h")

    if failures:
        sys.exit("Plates that do not fit a %gx%gx%g bed:\n  " % (bx, by, bz) + "\n  ".join(failures))

    json.dump({"bed_mm": [bx, by, bz], "margin_mm": MARGIN, "gap_mm": GAP, "plates": summary},
              open(os.path.join(dest, "plates.json"), "w"), indent=1)
    write_md(summary, (bx, by, bz), os.path.join(dest, "PLATES.md"))
    preview(summary, dest, (bx, by), a.out)


def write_md(summary, bed, path):
    tot_g = sum(s["grams"] for s in summary)
    tot_h = sum(s["hours"] for s in summary)
    nparts = sum(len(s["parts"]) for s in summary)
    L = ["# Print plates", "",
         "Generated by `mechanical/source/plates.py` from the CAD. Do not edit by hand; regenerate:", "",
         "```", "cd mechanical/source", "python3 build.py out", "python3 plates.py out ../plates", "```", "",
         f"**{len(summary)} plates, {nparts} printed pieces, ≈{tot_g / 1000:.1f} kg, ≈{tot_h:.0f} h of printing.**", "",
         f"**Bed assumed: {bed[0]:g} × {bed[1]:g} × {bed[2]:g} mm** (Bambu Lab X1/P1/A1 class). "
         f"Parts keep {MARGIN:g} mm from the bed edge and {GAP:g} mm from each other. For another printer, "
         "run `python3 plates.py out ../plates --bed X Y Z`; it stops and names any plate that no longer fits. "
         "A Prusa MK4 (250 × 210) does not fit the base front at all.", "",
         "Each `.3mf` holds the parts as separate objects, already in print orientation. "
         "Open it in Bambu Studio, OrcaSlicer or PrusaSlicer, set the per-object layer heights listed below, slice, "
         "and print. **Supports off for every plate.** Single-part STLs are still in `out/stl/` "
         "if you want to print one part again.", "",
         "Times are rough: filament grams ÷ a typical PETG rate for the layer height, ±30 %. "
         "The slicer's estimate is the real number.", "",
         "| Plate | File | Parts | Material | Colour | Layer | Filament | Time | Notes |",
         "|---|---|---|---|---|---|---|---|---|"]
    for s in summary:
        parts = "<br>".join(f"{p['copy']} ({p['layer_mm']:.2f})" if len(s["layers_mm"]) > 1 else p["copy"]
                            for p in s["parts"])
        layer = " / ".join(f"{v:.2f}" for v in s["layers_mm"])
        L.append(f"| {s['id']} | [{s['file']}]({s['file']}) | {parts} | {s['material']} | "
                 f"{s['colour']} | {layer} | {s['grams']} g | ~{s['hours']:.1f} h | {s['note']} |")
    by_col = {}
    for s in summary:
        k = "TPU 95A" if "TPU" in s["material"] else f"{s['colour']} PETG"
        k = k.replace("natural, food-safe PETG", "natural food-safe PETG")
        by_col.setdefault(k, [0, []])
        by_col[k][0] += s["grams"]
        by_col[k][1].append(s["id"])
    L += ["", "## Filament per spool", "", "| Spool | Plates | Filament |", "|---|---|---|"]
    for k, (g, ids) in by_col.items():
        L.append(f"| {k} | {', '.join(ids)} | {g} g |")
    L += ["", "Suggested order: print P08 and P09 (food path and metering) first, so the mechanism can be "
          "bench-tested while the large cosmetic plates print.", "",
          "![plate preview](plates_preview.png)", ""]
    open(path, "w").write("\n".join(L))


def preview(summary, dest, bed, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Polygon
    cols = {CHARCOAL: "#4a4f53", OAT: "#d8d2c4", NATURAL: "#bfd8e6", ANY: "#d06b5f"}
    n = len(summary)
    nc = 5
    nr = math.ceil(n / nc)
    fig, axs = plt.subplots(nr, nc, figsize=(nc * 3.2, nr * 3.5))
    for ax in axs.flat:
        ax.axis("off")
    for ax, s in zip(axs.flat, summary):
        ax.add_patch(Rectangle((0, 0), bed[0], bed[1], fc="#f4f4f4", ec="#888"))
        scene = trimesh.load(os.path.join(dest, s["file"]), force="scene")
        for name, geom in scene.geometry.items():
            m = geom.copy()
            hull = MultiPoint(m.vertices[:, :2]).convex_hull
            ax.add_patch(Polygon(np.array(hull.exterior.coords), fc=cols[s["colour"]], ec="#222", lw=0.6))
            c = hull.centroid
            ax.text(c.x, c.y, name.split("_")[0], ha="center", va="center", fontsize=7,
                    color="white" if s["colour"] == CHARCOAL else "black")
        ax.set_xlim(-4, bed[0] + 4)
        ax.set_ylim(-4, bed[1] + 4)
        ax.set_aspect("equal")
        ax.set_title(f"{s['id']} {s['name'].replace('_', ' ')}\n{s['material']} · ~{s['hours']:.0f} h",
                     fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(dest, "plates_preview.png"), dpi=110)


if __name__ == "__main__":
    main()
