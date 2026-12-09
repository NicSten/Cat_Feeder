"""Studio render of STL sets with Blender (bpy).
usage (from repo root, after `python3 mechanical/source/build.py out` and `python3 design/concepts/concept.py`):
    python3 design/concepts/brender.py design/concepts/scenes/A_oat_front.json design/renders/A_oat_front.png
"""
import bpy, json, sys, math, mathutils
import os
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
_here = os.path.dirname(os.path.abspath(__file__))
_txt = open(argv[0]).read().replace("{MECH}", os.environ.get("MECH", os.path.join(_here, "..", "..", "out", "_mesh"))) \
    .replace("{CONCEPT}", os.environ.get("CONCEPT", os.path.join(_here, "out", "mesh")))
cfg = json.loads(_txt); out = argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.cycles.samples = cfg.get("samples", 96); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = cfg.get("res", [1400, 1400])
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.film_transparent = False

def mat(name, spec):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[c for c in spec["c"]], 1)
    b.inputs["Roughness"].default_value = spec.get("r", 0.45)
    b.inputs["Metallic"].default_value = spec.get("m", 0.0)
    if "coat" in spec: b.inputs["Coat Weight"].default_value = spec["coat"]
    if "trans" in spec:
        b.inputs["Transmission Weight"].default_value = spec["trans"]; b.inputs["IOR"].default_value = 1.5
    if "emit" in spec:
        b.inputs["Emission Color"].default_value = (*spec["c"], 1); b.inputs["Emission Strength"].default_value = spec["emit"]
    if "alpha" in spec: b.inputs["Alpha"].default_value = spec["alpha"]
    return m
def hexc(h):
    h = h.lstrip("#"); v = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in v]
mats = {}
for k, s in cfg["materials"].items():
    s = dict(s); s["c"] = hexc(s["c"]); mats[k] = mat(k, s)

objs = []
for it in cfg["parts"]:
    bpy.ops.wm.stl_import(filepath=it["stl"])
    o = bpy.context.selected_objects[0]
    o.scale = (0.001,)*3
    if "off" in it: o.location = [v*0.001 for v in it["off"]]
    o.data.materials.append(mats[it["mat"]])
    for poly in o.data.polygons: poly.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(cfg.get("smooth_deg", 35)))
    mod = o.modifiers.new("wn", "WEIGHTED_NORMAL"); mod.mode = "FACE_AREA"; mod.weight = 100; mod.keep_sharp = True
    objs.append(o)

# floor (infinite sweep)
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
fl = bpy.context.object; fl.data.materials.append(mat("floor", {"c": hexc(cfg.get("floor", "#eceae6")), "r": 0.6}))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (*hexc(cfg.get("bg", "#f2f1ee")), 1)
w.node_tree.nodes["Background"].inputs[1].default_value = cfg.get("world",0.12)
def area(loc, energy, size, rot_to=(0, 0, 0.15)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size
    d = mathutils.Vector(rot_to) - mathutils.Vector(loc)
    l.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
area((-0.9, -1.0, 1.1), 110*cfg.get("light",1), 1.2)     # key
area((1.1, -0.5, 0.6), 35*cfg.get("light",1), 1.5)      # fill
area((0.2, 1.2, 1.0), 70*cfg.get("light",1), 1.0)       # rim
# camera
cam = cfg["cam"]
bpy.ops.object.camera_add(location=[v*0.001 for v in cam["loc"]])
c = bpy.context.object; sc.camera = c
d = mathutils.Vector([v*0.001 for v in cam["target"]]) - c.location
c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
c.data.lens = cam.get("lens", 70)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
