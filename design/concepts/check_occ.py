import sys, json, math
sys.argv=[sys.argv[0]]
import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "concept.py")).read().split("# ================= export")[0])   # rebuild concept solids
import cadquery as cq
hl, hr, _ = F.make_housing_halves()
hs, hright = F.make_hood_parts()
lc = F.lid_body(closed=True); lo = list(F.lid_body(closed=False))
hop, ztop, hg = F.make_hopper()
ko = F.keepouts()
R = {"coil_frame": F.make_coil_frame(), "coil_cover": F.make_coil_cover(), "lid_shell": lc[0], "lid_right": lc[1],
     "coupler": F.make_coupler(), "chute": F.chute_solid(), "tower": F.make_tower(), "housing_L": hl, "housing_R": hr,
     "rotor": F.make_rotor(), "flag_axle": F.make_flag_axle(), "flap": F.make_flap(), "hall_bracket": F.make_hall_bracket(),
     "hopper": hop, "hopper_lid": F.make_hopper_lid(ztop, hg), "hood_shell": hs, "hood_right": hright,
     "base_front": F.make_base_front(), "base_rear": F.make_base_rear(), "base_rear_cover": F.make_base_rear_cover(),
     "rfid_cover": F.make_rfid_cover()}
for i, w in enumerate(lo): R[f"lid_open_{i}"] = w
for k, w in ko.items(): R["KO_" + k] = w
add = cavity.union(aperture()).union(seat(0.3, 10.3))
envs = {"A": ENV["A_hood"].union(plinthA).union(footA).union(towerA).union(strip).union(capA).union(F.box(-TX, TX, TY0, TY1, 398, 400)).union(add),
        "B": ENV["B_body"].union(footB).union(capB).union(add)}
out = {}
for c, env in envs.items():
    e = env.val() if len(env.solids().vals())==1 else env.combine().val()
    print(c, "nsolids", len(env.solids().vals()), "hood valid", ENV["A_hood"].val().isValid())
    out[c] = {}
    for k, w in R.items():
        s = w.val() if len(w.solids().vals()) == 1 else cq.Compound.makeCompound(w.solids().vals())
        out[c][k] = round(s.cut(e).Volume(), 2)
    print(c, {k: v for k, v in out[c].items() if v > 0.5} or "ALL retained parts inside envelope")
json.dump(out, open(os.path.join(HERE, "containment.json"), "w"), indent=1)
for c in "AB":
    e = envs[c].val()
    for k in [k for k in R if out[c][k] > 0.5]:
        w = R[k]; s = w.val()
        d = s.cut(e)
        if d.Volume() > 0.5:
            print(c, k, [round(v, 1) for v in (d.BoundingBox().xmin, d.BoundingBox().xmax, d.BoundingBox().ymin, d.BoundingBox().ymax, d.BoundingBox().zmin, d.BoundingBox().zmax)])
    print(c, "env valid", e.isValid(), round(e.Volume()/1e6, 2))
for c in "AB":
    e = envs[c].val()
    for k in ("base_front", "base_rear"):
        d = R[k].val().cut(e)
        print(c, k, "cut-off corner faces:", sorted(set(f.geomType() for f in d.Faces())))
