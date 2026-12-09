"""Concept C "Open": v2 Arch & Column with see-through hood sides (render-only study).
Cuts large side windows in the v2 hood skins and in the inner hood side walls (keeping a hub ring around
the lid pivot and the canopy rim), and adds smoked panels in the skin windows. Exports meshes for rendering.
usage: python3 design/concepts/open_concept.py OUTDIR"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "mechanical", "source"))
import cadquery as cq
import feeder as F
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out", "open")
os.makedirs(OUT, exist_ok=True)
F.ROTOR_R = F.solve_rotor_R()
p = F.p
pts, _ = F.hood_skin_profile()
from shapely.geometry import Polygon
g = F._round_poly(pts, p["skin_profile_r"])
win = g.buffer(-16, join_style=1).intersection(Polygon([(-300, p["base_h"] + 14), (300, p["base_h"] + 14), (300, 400), (-300, 400)]))
win = win.intersection(Polygon([(-300, 0), (F.CY0 - 6, 0), (F.CY0 - 6, 400), (-300, 400)]))
wpts = list(win.buffer(6).buffer(-6).exterior.coords)[:-1]
def prism(xa, xb, ptsyz):
    return cq.Workplane("YZ").polyline(ptsyz).close().extrude(xb - xa).translate((xa, 0, 0))
SW, t = F.SW, p["skin_t"]
l, r = F.make_hood_skins()
l = l.cut(prism(-SW - 5, -SW + t + 8, wpts)); r = r.cut(prism(SW - t - 8, SW + 5, wpts))
pan_l = prism(-SW + t + 0.2, -SW + t + 2.2, list(win.buffer(8).buffer(-2).exterior.coords)[:-1])
pan_r = prism(SW - t - 2.2, SW - t - 0.2, list(win.buffer(8).buffer(-2).exterior.coords)[:-1])
# inner hood side walls: open everything between a hub ring (r<22 about the pivot) and the canopy (r>R_IN-6)
ring = (cq.Workplane("YZ").circle(F.R_IN - 6).circle(22).extrude(1).val())
cutter = F.annular_sector_x(22, F.R_IN - 6, 8, 172, -200, 200)
cutter = cutter.union(F.box(-200, 200, -F.R_IN + 14, F.R_IN - 14, p["base_h"] + 8, F.Qz - 2))
spokes = None
for a in (30, 90, 150):
    s_ = (cq.Workplane("YZ").rect(2 * (F.R_IN), 8).extrude(400).translate((-200, 0, 0))
          .rotate((0, 0, 0), (1, 0, 0), a).translate((0, F.Qy, F.Qz)))
    spokes = s_ if spokes is None else spokes.union(s_)
cutter = cutter.cut(spokes)
hs, hr = F.make_hood_parts()
hs = hs.cut(cutter.intersect(F.box(-200, -F.HW + 0.01, -500, 500, -500, 900)))
hr = hr.cut(cutter.intersect(F.box(F.HW - 0.01, F.HW + 4.5, -500, 500, -500, 900)))
for n, w in (("skin_l", l), ("skin_r", r), ("panel_l", pan_l), ("panel_r", pan_r), ("hood_shell", hs), ("hood_right", hr)):
    cq.exporters.export(w, f"{OUT}/{n}.stl", tolerance=0.05, angularTolerance=0.15)
    print(n, w.val().isValid())
