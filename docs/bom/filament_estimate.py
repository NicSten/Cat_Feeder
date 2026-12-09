"""Estimate filament per printed part from the CAD build output.

    cd mechanical/source && python3 build.py /tmp/out
    python3 docs/bom/filament_estimate.py /tmp/out > docs/bom/filament.json

Model: perimeter shell (walls x 0.45 mm, at least 1 mm, over the whole surface) is solid,
the rest of the volume is filled at the part's infill %, +3 % for seams/skirt, capped at the
solid volume. Walls/infill come from the print table in mechanical/README.md. Accuracy is
roughly +/-15 %; a slicer is the final word.
"""
import json, sys
import trimesh

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/out"
WALLS_INFILL = {  # part prefix: (walls, infill %)
    "01": (4, 25), "02": (4, 25), "03": (3, 30), "04": (3, 30), "05": (3, 20), "06": (4, 40),
    "07": (3, 30), "08": (2, 100), "09": (3, 30), "10": (4, 50), "11": (4, 100), "12": (3, 20),
    "13": (3, 15), "14": (4, 40), "15": (4, 40), "16": (4, 60), "17": (4, 100), "18": (2, 100),
    "19": (2, 15), "20": (3, 20), "21": (4, 100), "22": (3, 15), "23": (3, 15), "24": (3, 100),
    "25": (3, 100)}
report = json.load(open(f"{OUT}/report.json"))
res = {}
for name, info in report["parts"].items():
    m = trimesh.load(f"{OUT}/stl/{name}.stl")
    vol, area = m.volume / 1000, m.area / 100              # cm3, cm2
    walls, infill = WALLS_INFILL[name[:2]]
    shell = min(vol, area * max(walls * 0.45, 1.0) / 10)
    used = min(vol, (shell + (vol - shell) * infill / 100) * 1.03)
    rho = 1.21 if "TPU" in info["material"] else 1.27       # g/cm3 (PETG; ASA is ~1.07)
    res[name] = {"solid_cm3": round(vol, 1), "grams": round(used * rho),
                 "bbox_print_mm": report["print"][name]["bbox"]}
json.dump(res, sys.stdout, indent=1)
