"""Export 2D silhouettes (side/top/front) of every feeder part from the CadQuery model.
Run from mechanical/source:  python3 ../../electronics/tools/export_silhouettes.py OUT.json"""
import sys, json, math
sys.path.insert(0, '.')
import feeder as F
from shapely.geometry import Polygon
from shapely.ops import unary_union
F.ROTOR_R = F.solve_rotor_R()
hl, hr, _ = F.make_housing_halves()
hood_shell, hood_right = F.make_hood_parts()
lid_s, lid_r = F.lid_body(closed=False) if 'closed' in F.lid_body.__code__.co_varnames else F.lid_body()
hopper, ztop, hg = F.make_hopper()
parts = {"base_front":F.make_base_front(),"base_rear":F.make_base_rear(),"hood_shell":hood_shell,"hood_right":hood_right,
 "coil_frame":F.make_coil_frame(),"lid":lid_s,"lid_r":lid_r,"chute":F.chute_solid(),"tower":F.make_tower(),"housing_l":hl,"housing_r":hr,
 "rotor":F.make_rotor(),"hopper":hopper,"hopper_lid":F.make_hopper_lid(ztop,hg),"hall_bracket":F.make_hall_bracket(),"coupler":F.make_coupler()}
skin_l, skin_r = F.make_hood_skins()
parts.update({"skin_l": skin_l, "skin_r": skin_r, "column_lower": F.make_column_lower(), "column_upper": F.make_column_upper(ztop)})
parts.update({"K_"+k:v for k,v in F.keepouts().items()})
out={}
for n,wp in parts.items():
    sh = wp.val() if len(wp.solids().vals())==1 else __import__('cadquery').Compound.makeCompound(wp.solids().vals())
    vs, tris = sh.tessellate(0.5, 0.5)
    V=[(v.x,v.y,v.z) for v in vs]
    res={}
    for view,(a,b) in {"side":(1,2),"top":(0,1),"front":(0,2)}.items():
        polys=[]
        for t in tris:
            P=[(V[i][a],V[i][b]) for i in t]
            pg=Polygon(P)
            if pg.area>1e-4: polys.append(pg.buffer(0.05))
        u=unary_union(polys).simplify(0.2)
        geoms = getattr(u,'geoms',[u])
        res[view]=[[list(g.exterior.coords)]+[list(r.coords) for r in g.interiors] for g in geoms]
    bb=sh.BoundingBox(); res["bb"]=[bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax]
    out[n]=res; print(n, [round(x) for x in res["bb"]], flush=True)
# key parameters for the drawing (bay, panel holes, light bar)
lb = F.chord_plane().toWorldCoords((0, F.CH_LEN + F.P["coil_bar"] + 7.0))
out["_params"] = {k: F.P[k] for k in ("base_x", "base_y0", "base_y1", "base_split_y", "base_h", "button_d", "button_x",
                                      "led_d", "led_x", "panel_z", "light_bar") if k in F.P}
out["_params"]["light_bar_center"] = [lb.x, lb.y, lb.z]
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else 'feeder_silhouettes.json', 'w'))
