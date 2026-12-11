"""
Microchip cat feeder - parametric CadQuery model
=================================================
Global frame (assembly):  +X = right (viewed from the front, cat side)
                          -Y = front (cat side), +Y = rear
                          +Z = up, Z=0 = table
Origin X/Y = centre of the food bowl.

Every part is built in assembly coordinates, then re-oriented for printing
at export time (see PRINT_ORIENT at the bottom).

All dimensions in mm.  Edit the PARAMETERS block and re-run:
    python3 feeder.py            -> rebuilds STEP/STL/renders/report into ./out
"""
import math
import cadquery as cq
from cadquery import Vector as V

# =============================================================================
# PARAMETERS
# =============================================================================
P = dict(
    # ---- portioning -------------------------------------------------------
    cup_ml=236.588,
    portion_frac=1 / 32,          # 1/32 US cup per pocket
    rotor_pockets=6,              # 6 pockets -> 60 deg per portion (see report)
    rotor_len=36.0,               # pocket length along axis (= inlet throat width)
    rotor_hub_r=10.0,
    rotor_vane_t=3.2,             # 8 x 0.4 mm lines
    rotor_root_fillet=3.0,
    kibble_max=12.0,
    # ---- printer / fits ---------------------------------------------------
    bed=(220, 220, 250),
    clr_slide=0.25, clr_press=0.15, clr_rot=0.4,
    wall=2.4, wall_thin=1.6,
    ins_m3_d=4.0, ins_m3_depth=6.0, m3_clear=3.4, m3_head_d=6.5, m3_head_h=3.2,
    ins_m2_d=3.2, ins_m2_depth=4.0, m2_clear=2.4,
    # ---- bowl (purchased stainless) -----------------------------------------
    bowl_d_top=115.0, bowl_d_bot=90.0, bowl_h=40.0,
    # ---- base -------------------------------------------------------------
    base_h=30.0, base_x=218.0, base_y0=-106.0, base_split_y=98.0, base_y1=232.0,
    base_corner_r=42.0, base_shadow=5.0, base_top_chamfer=1.5, foot_inset=22.0,
    lap_h=15.0, lap_len=12.0,
    foot_d=12.5, foot_depth=1.0,
    # ---- hood / RFID -------------------------------------------------------
    hood_r=88.0,                  # canopy inner radius about lid axis Q
    hood_wall=2.4,
    hood_half_w=70.0,             # interior half width
    hood_side_t=4.0,
    canopy_edge_deg=118.0,        # fixed canopy covers 0..118 deg (0 = rear, 90 = top)
    front_wall_t=10.0,
    coil_groove_w=6.0, coil_groove_d=5.0, coil_frame_t=10.0, coil_bar=16.0,
    coil_rebate_w=9.0, coil_rebate_d=1.6,
    # ---- lid -----------------------------------------------------------------
    lid_r_in=83.6, lid_r_out=86.0, lid_closed=(114.0, 180.0), lid_open_rot=68.0,
    lid_plate_r_in=50.0, lid_plate_t=2.4,
    magnet_d=6.2, magnet_h=3.2,
    # ---- servo (SG90/MG90S placeholder) ---------------------------------------
    servo_body=(22.5, 12.2, 22.7), servo_ear_span=27.5, servo_shaft_off=5.35,
    servo_standoff_top=88.0,      # x of ear seating face (adjust to your horn stack)
    # ---- metering / tower ------------------------------------------------------
    rotor_c=(150.0, 228.0),       # (y, z) rotor axis
    housing_y=(118.0, 182.0), housing_wall_mx=7.0, housing_wall_px=7.0,
    inlet_y=(133.8, 168.0), outlet_y=(131.0, 160.0),
    flap_t=1.6, flap_interf=0.8,
    motor_ear_span=35.0, motor_body_off=8.0, motor_body_d=28.0, motor_body_h=19.0,
    tower_x=110.0, tower_y=(106.0, 196.0), tower_wall=3.2, deck_t=4.0,
    deck_y=(80.0, 220.0), deck_x=140.0,
    # ---- chute -------------------------------------------------------------------
    chute_in_w=34.0, chute_wall_h=18.0, chute_low_y=40.0, chute_low_z_above_rim=5.0,
    chute_high_y=166.0,
    # ---- hopper ------------------------------------------------------------------
    hopper_l=2.0, hopper_slope_min=55.0,
    # ---- exterior skins (v2 "Arch & Column" industrial design) ------------------------
    skin_t=2.4,                   # cosmetic shell wall
    skin_half_w=109.0,            # hood skin half width (encloses the servo at x<=106.4)
    skin_bevel=6.0,               # 45 deg soft bevel on hood side edges (prints on the bed edge)
    skin_profile_r=14.0,          # profile corner radius of the hood arch
    col_x=80.0, col_y=(64.0, 232.0), col_r=28.0,   # column plan (rounded rect)
    col_notch_z=154.0,            # column front wall starts here (arch of the hood skin meets it)
    col_side_notch_z=143.0,       # column side walls start here in front of the tower (clears hood side wall disc)
    level_slot=(22.0, 290.0, 395.0),               # width, z0, z1 of the food-level slot (upper column)
    light_bar=(60.0, 4.0),        # status light slot above the RFID window
    cap_t=6.0, cap_chamfer=3.0,
    # ---- rear panel (electronics, CF-E-002) ---------------------------------------
    button_d=12.0, button_x=-38.0, led_d=5.0, led_x=-14.0, panel_z=14.0,
)

TOL = 1e-6
p = P
Qy, Qz = 0.0, p["base_h"] + p["bowl_h"]          # lid axis = bowl rim height, bowl centre
RIM_Z = Qz
HW = p["hood_half_w"]
SIDE_OUT = HW + p["hood_side_t"]
RY, RZ = p["rotor_c"]


# =============================================================================
# helpers
# =============================================================================
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_x(r, x0, x1, y, z):
    return cq.Workplane("YZ").circle(r).extrude(x1 - x0).translate((x0, y, z))


def cyl_z(r, z0, z1, x, y):
    return cq.Workplane("XY").circle(r).extrude(z1 - z0).translate((x, y, z0))


def cyl_y(r, y0, y1, x, z):
    return cq.Workplane("XZ").circle(r).extrude(-(y1 - y0)).translate((x, y0, z))


def prism_x(pts_yz, x0, x1):
    """Extrude a YZ polygon along X."""
    return cq.Workplane("YZ").polyline(pts_yz).close().extrude(x1 - x0).translate((x0, 0, 0))


def arc_pts(r, a0, a1, n=48, cy=Qy, cz=Qz):
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        out.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    return out


def annular_sector_x(r_in, r_out, a0, a1, x0, x1, cy=Qy, cz=Qz, n=60):
    """Ring sector about an X-axis through (cy,cz). Angle 0 = +Y (rear), 90 = +Z (up)."""
    outer = arc_pts(r_out, a0, a1, n, cy, cz)
    inner = arc_pts(r_in, a1, a0, n, cy, cz) if r_in > 0 else [(cy, cz)]
    return prism_x(outer + inner, x0, x1)


def teardrop_cut(r, length, origin, axis, up):
    """Horizontal-hole teardrop (45 deg point toward print-up). axis, up = unit tuples."""
    ax, upv = V(*axis).normalized(), V(*up).normalized()
    side = upv.cross(ax).normalized()       # local +y of the sketch == print-up
    plane = cq.Plane(origin=V(*origin), xDir=side, normal=ax)
    tip = r * math.sqrt(2)
    pts = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(-225, 46, 15)]
    wp = (cq.Workplane(plane).polyline(pts + [(0, tip)]).close().extrude(length))
    return wp


def insert_hole(origin, axis, kind="m3", up=None):
    d = p["ins_m3_d"] if kind == "m3" else p["ins_m2_d"]
    depth = p["ins_m3_depth"] if kind == "m3" else p["ins_m2_depth"]
    if up is not None:
        return teardrop_cut(d / 2, depth, origin, axis, up)
    ax = V(*axis).normalized()
    plane = cq.Plane(origin=V(*origin), xDir=ax.cross(V(0, 0, 1)) if abs(ax.z) < 0.9 else V(1, 0, 0), normal=ax)
    return cq.Workplane(plane).circle(d / 2).extrude(depth)


def rot_about_Q(wp, deg):
    return wp.rotate((0, Qy, Qz), (1, Qy, Qz), deg)


# =============================================================================
# 1. ROTOR + metering geometry
# =============================================================================
def rotor_core(R, L=None):
    """hub + vanes (no bores), axis along X centred on x=0, rotor centre at (RY,RZ)."""
    L = L or p["rotor_len"]
    n, t, hub = p["rotor_pockets"], p["rotor_vane_t"], p["rotor_hub_r"]
    core = cyl_x(hub, -L / 2, L / 2, RY, RZ)
    for i in range(n):
        vane = box(-L / 2, L / 2, -t / 2, t / 2, 0, R + 2).translate((0, RY, RZ))
        vane = vane.rotate((0, RY, RZ), (1, RY, RZ), 90 + i * 360 / n)  # first vane straight up
        core = core.union(vane)
    core = core.intersect(cyl_x(R, -L / 2 - 1, L / 2 + 1, RY, RZ))
    # root fillets: edges parallel to X lying at hub radius
    solid = core.val()
    edges = []
    for e in solid.Edges():
        a, b = e.startPoint(), e.endPoint()
        if abs(a.y - b.y) < 1e-6 and abs(a.z - b.z) < 1e-6 and abs(a.x - b.x) > L - 0.1:
            r = math.hypot(a.y - RY, a.z - RZ)
            if abs(r - math.hypot(hub, t / 2)) < 0.3 or abs(r - hub) < 0.3:
                edges.append(e)
    if edges and p["rotor_root_fillet"] > 0:
        try:
            solid = solid.fillet(p["rotor_root_fillet"], edges)
        except Exception as ex:  # pragma: no cover
            print("root fillet failed:", ex)
    return cq.Workplane().add(solid)


def pocket_volume_ml(R):
    L = p["rotor_len"]
    core = rotor_core(R)
    env = math.pi * R * R * L
    return (env - core.val().Volume()) / p["rotor_pockets"] / 1000.0


def solve_rotor_R():
    target = p["cup_ml"] * p["portion_frac"]
    lo, hi = 15.0, 40.0
    for _ in range(30):
        mid = (lo + hi) / 2
        if pocket_volume_ml(mid) < target:
            lo = mid
        else:
            hi = mid
    return round((lo + hi) / 2, 2)


ROTOR_R = None  # filled by build()


def make_rotor():
    R, L = ROTOR_R, p["rotor_len"]
    r = rotor_core(R)
    # +X hub extension into the motor-side wall, with D-bore for 28BYJ-48 (5 mm, 3 mm flat)
    ext_x1 = L / 2 + p["housing_wall_px"] - 2.0           # stops 2.0 short of the motor flange face
    r = r.union(cyl_x(4.5, L / 2 - 0.5, ext_x1, RY, RZ))
    # D profile: circle d5.2 cut by flat at 0.6 from centre (=3.2 across flat)
    dprof = (cq.Workplane("YZ").circle(2.6).extrude(9.0)
             .cut(cq.Workplane("YZ").center(0, 0.6 + 2.0).rect(6, 4).extrude(9.0)))
    r = r.cut(dprof.translate((ext_x1 - 9.0, RY, RZ)))
    # -X D-socket for the flag/axle (axle d8, flat at 6.5 across)
    sock = (cq.Workplane("YZ").circle(4.15).extrude(8.0)
            .cut(cq.Workplane("YZ").center(0, 6.85 - 4.15 + 2.0).rect(10, 4).extrude(8.0)))
    r = r.cut(sock.translate((-L / 2, RY, RZ)))
    return r


def make_flag_axle():
    """Homing flag + -X axle in one part. Axle passes the -X housing wall into the rotor socket."""
    L = p["rotor_len"]
    wall_in, wall_out = -L / 2 - 0.4, -L / 2 - 0.4 - p["housing_wall_mx"]
    ax_x0 = -L / 2 + 7.5                       # depth into rotor socket
    flag_x1 = wall_out - 0.4
    flag_x0 = flag_x1 - 7.0
    axle = (cq.Workplane("YZ").circle(4.0).extrude(ax_x0 - flag_x1)
            .cut(cq.Workplane("YZ").center(0, 6.5 - 4.0 + 2.0).rect(10, 4).extrude(ax_x0 - flag_x1))
            .translate((flag_x1, RY, RZ)))
    flag = cyl_x(15.0, flag_x0, flag_x1, RY, RZ)
    part = flag.union(axle)
    # radial magnet pocket at the top of the flag rim (homing position), teardrop for print
    xm = (flag_x0 + flag_x1) / 2
    mag = teardrop_cut(p["magnet_d"] / 2, p["magnet_h"] + 1, (xm, RY, RZ + 16.0), (0, 0, -1), (1, 0, 0))
    part = part.cut(mag)
    return part


def housing_full():
    """Both halves in one solid (split later at x=0)."""
    L, R = p["rotor_len"], ROTOR_R
    rb = R + p["clr_rot"]
    xin = L / 2 + p["clr_rot"]                    # 18.4
    xm, xp = -(xin + p["housing_wall_mx"]), xin + p["housing_wall_px"]
    y0, y1 = p["housing_y"]
    z0, z1 = RZ - rb - 4.0, RZ + 28.5
    h = box(xm, xp, y0, y1, z0, z1)
    # bore
    h = h.cut(cyl_x(rb, -xin, xin, RY, RZ))
    # inlet & outlet
    iy0, iy1 = p["inlet_y"]
    h = h.cut(box(-xin, xin, iy0, iy1, RZ, z1 + 1))
    oy0, oy1 = p["outlet_y"]
    h = h.cut(box(-xin, xin, oy0, oy1, z0 - 1, RZ))
    # TPU wiper slot directly in front of the inlet (forms the inlet's front face)
    fy0 = iy0 - p["flap_t"] - 0.2
    h = h.cut(box(-xin - 1.0, xin + 1.0, fy0, iy0, RZ, z1 + 1))
    # relief behind flap tip so it can flex forward
    h = h.cut(prism_x([(fy0, RZ + 8), (fy0 - 4.0, RZ + 8), (fy0, RZ + 18)], -xin, xin))
    # bushing hole -X, hub-extension/motor boss hole +X
    h = h.cut(cyl_x(4.25, xm - 1, -xin + 0.01, RY, RZ))
    h = h.cut(cyl_x(4.8, xin - 0.01, xp + 1, RY, RZ))
    # motor insert holes on +X face (28BYJ-48 ears, body centre 8 mm above shaft)
    ez = RZ + p["motor_body_off"]
    for dy in (-p["motor_ear_span"] / 2, p["motor_ear_span"] / 2):
        h = h.cut(cyl_x(p["ins_m3_d"] / 2, xp - p["ins_m3_depth"], xp + 1, RY + dy, ez))
    # half-joint screws along X
    for dy in (-24, 24):
        for dz in (-21, 21):
            yy, zz = RY + dy, RZ + dz
            h = h.cut(cyl_x(p["m3_clear"] / 2, xm - 1, 0, yy, zz))
            h = h.cut(cyl_x(p["m3_head_d"] / 2, xm - 1, xm + p["m3_head_h"], yy, zz))
            h = h.cut(cyl_x(p["ins_m3_d"] / 2, 0, p["ins_m3_depth"], yy, zz))
    # deck screws: inserts in top face
    for x in (-10, 10):
        for y in (y0 + 4, y1 - 4):
            h = h.cut(teardrop_cut(p["ins_m3_d"] / 2, p["ins_m3_depth"] + 1, (x, y, z1 + 1), (0, 0, -1),
                                   (1 if x < 0 else -1, 0, 0)))
    # hall sensor post on -X face, above the flag rim (keep-out for TO-92 / A3144 / SS49E)
    for dy in (-11, 11):
        h = h.cut(cyl_x(p["ins_m3_d"] / 2, xm - 1, xm + p["ins_m3_depth"], RY + dy, RZ + 22))
    return h, (xm, xp, z0, z1)


def make_housing_halves():
    h, dims = housing_full()
    big = 500
    left = h.intersect(box(-big, 0, -big, big, -big, big))
    right = h.intersect(box(0, big, -big, big, -big, big))
    return left, right, dims


def make_hall_bracket():
    """separate bracket on the -X housing face; holds a TO-92 hall sensor (A3144/SS49E) over the flag rim."""
    xin = p["rotor_len"] / 2 + p["clr_rot"]
    xm = -(xin + p["housing_wall_mx"])
    flag_x1 = xm - 0.4
    flag_x0 = flag_x1 - 7.0
    plate = box(xm - 3.0, xm, RY - 16, RY + 16, RZ + 17.0, RZ + 27.0)
    arm = box(flag_x0 - 1.0, xm - 2.99, RY - 6, RY + 6, RZ + 16.0, RZ + 23.0)
    b = plate.union(arm)
    b = b.cut(box(flag_x0, flag_x1 - 1.0, RY - 2.6, RY + 2.6, RZ + 15.9, RZ + 17.6))   # sensor pocket (faces flag)
    b = b.cut(box(flag_x0 + 1.5, flag_x1 - 2.5, RY - 1.5, RY + 1.5, RZ + 17.5, RZ + 23.1))  # lead slot
    for dy in (-11, 11):
        b = b.cut(cyl_x(p["m3_clear"] / 2, xm - 4, xm + 1, RY + dy, RZ + 22))
    return b


def make_flap():
    xin = p["rotor_len"] / 2 + p["clr_rot"]
    iy0 = p["inlet_y"][0]
    fy0 = iy0 - p["flap_t"] - 0.2
    fy = fy0 + 0.1
    z1 = RZ + 28.5
    ymid = fy + p["flap_t"] / 2
    tip_z = RZ + math.sqrt(max(ROTOR_R ** 2 - (RY - ymid) ** 2, 0)) - p["flap_interf"]
    return box(-xin - 0.9, xin + 0.9, fy, fy + p["flap_t"], tip_z, z1)


# =============================================================================
# 2. HOOD, LID, COIL FRAME, SERVO COUPLER
# =============================================================================
a_edge = p["canopy_edge_deg"]
R_IN, R_OUT = p["hood_r"], p["hood_r"] + p["hood_wall"]
# chord plane of the feeding window (between canopy edge and front sill)
A_pt = (Qy + R_IN * math.cos(math.radians(a_edge)), Qz + R_IN * math.sin(math.radians(a_edge)))
B_pt = (Qy - R_IN, Qz)
_mid = math.radians((a_edge + 180) / 2)
N_vec = (math.cos(_mid), math.sin(_mid))               # outward normal (y,z)
CH_LEN = math.hypot(A_pt[0] - B_pt[0], A_pt[1] - B_pt[1])
U_vec = ((A_pt[0] - B_pt[0]) / CH_LEN, (A_pt[1] - B_pt[1]) / CH_LEN)
CH_D = R_IN * math.cos(math.radians((180 - a_edge) / 2))


def chord_pt(s, t):
    """point on the window plane: s along chord from B, t along outward normal."""
    return (B_pt[0] + s * U_vec[0] + t * N_vec[0], B_pt[1] + s * U_vec[1] + t * N_vec[1])


def chord_plane(x_origin=0.0):
    o = chord_pt(0, 0)
    return cq.Plane(origin=(x_origin, o[0], o[1]), xDir=(1, 0, 0), normal=(0, N_vec[0], N_vec[1]))


def front_halfspace(big=600):
    """solid occupying everything in front of the window plane (t>0) above the rim."""
    pts = [chord_pt(-big, 0), chord_pt(big, 0), chord_pt(big, big), chord_pt(-big, big)]
    return prism_x(pts, -big, big)


def chute_solid(grow=0.0, cut_top=True):
    """U-trough, floor top surface on line z = (y - chute_low_y) + rim + 5 (45 deg)."""
    w_in = p["chute_in_w"]
    wt = p["wall"]
    hwall = p["chute_wall_h"]
    y_lo, y_hi = p["chute_low_y"], p["chute_high_y"]
    z_lo = RIM_Z + p["chute_low_z_above_rim"]
    L = (y_hi - y_lo) * math.sqrt(2) + 20
    s2 = math.sqrt(2) / 2
    # local: u along slope, v = normal (up-back), x across
    ox = w_in / 2 + wt + grow
    if grow > 0:
        sec = [(-wt - grow, -ox), (hwall + grow, -ox), (hwall + grow, ox), (-wt - grow, ox)]
    else:
        sec = [(-wt, -ox), (hwall, -ox), (hwall, -w_in / 2), (0, -w_in / 2), (0, w_in / 2),
               (hwall, w_in / 2), (hwall, ox), (-wt, ox)]
    # build in a plane whose normal is the slope direction
    plane = cq.Plane(origin=(0, y_lo - 10 * s2, z_lo - 10 * s2), xDir=(0, -s2, s2), normal=(0, s2, s2))
    # local x = normal(up-back) component, local y = -X?  -> map: local (v, x)
    pts = [(v, -x) for (v, x) in sec]
    plane2 = cq.Plane(origin=plane.origin, xDir=plane.xDir, normal=plane.zDir)
    tr = cq.Workplane(plane2).polyline(pts).close().extrude(L)
    # trim ends
    keep = box(-200, 200, y_lo - grow * 0, y_hi + grow, -100, 600)
    if grow > 0:
        keep = box(-200, 200, y_lo - 30, y_hi + 30, -100, 600)
    tr = tr.intersect(keep)
    if cut_top:
        housing_bottom = RZ - (ROTOR_R + p["clr_rot"]) - 4.0
        tr = tr.cut(box(-200, 200, -200, 600, housing_bottom - 0.5, 900))
    return tr


def frame_envelope(extra=0.0):
    bar, t = p["coil_bar"], p["coil_frame_t"]
    pl = chord_plane()
    return (cq.Workplane(pl).workplane(offset=-0.01).center(0, CH_LEN / 2)
            .rect(2 * (HW + bar) + 2 * extra, CH_LEN + 2 * bar + 2 * extra).extrude(t + 20))


def hood_full():
    """complete hood (shell + both side walls) in assembly coordinates."""
    zb = p["base_h"]
    # canopy shell 0..edge
    h = annular_sector_x(R_IN, R_OUT, 0, a_edge, -SIDE_OUT, SIDE_OUT)
    # side walls: half disc r=96 + skirt, trimmed by window plane
    for x0 in (-SIDE_OUT, HW):
        wp =annular_sector_x(0, 96.0, 0, 180, x0, x0 + p["hood_side_t"], n=90).union(
            box(x0, x0 + p["hood_side_t"], -R_OUT, R_OUT, zb, Qz))
        wp = wp.cut(front_halfspace().intersect(box(-500, 500, -500, 500, Qz, 900)))
        h = h.union(wp)
    # front wall / sill (lid lands on it)
    h = h.union(box(-HW, HW, -R_OUT, -R_OUT + p["front_wall_t"], zb, Qz))
    # rear wall below the rim
    h = h.union(box(-HW, HW, R_IN - 2.0, R_OUT, zb, Qz))
    # rear corner blocks (insert bosses for right wall)
    h = h.union(box(-HW, -HW + 12, R_IN - 12, R_IN - 2.0, zb, zb + 30))
    wedge = (cq.Workplane("XY").polyline([(HW - 22, R_IN - 2.0), (HW - 12, R_IN - 12), (HW, R_IN - 12),
                                          (HW, R_IN - 2.0)]).close().extrude(30).translate((0, 0, zb)))
    h = h.union(wedge)
    # external stiffening ribs on canopy (carry inserts for right wall)
    for a in (62, 90, 108):
        h = h.union(annular_sector_x(R_OUT - 0.5, 96.0, a - 3.0, a + 3.0, -SIDE_OUT, HW, n=6))
    # coil-frame ledges (full width prisms, print along X with no overhang)
    s_cross = (-R_OUT - B_pt[0]) / U_vec[0]          # where window plane meets front-wall face
    pb = chord_pt(-p["coil_bar"], 0)
    bot = [chord_pt(s_cross + 0.5, 0), pb, (-R_OUT + 1.0, pb[1]), (-R_OUT + 1.0, chord_pt(s_cross + 0.5, 0)[1])]
    h = h.union(prism_x(bot, -HW, HW))
    top = [chord_pt(CH_LEN + s, 0) for s in (0, 4, 8, 12, p["coil_bar"])]
    a_far = math.degrees(math.atan2(top[-1][1] - Qz, top[-1][0] - Qy))
    top += list(reversed(arc_pts(R_IN, a_edge, a_far, 12)))
    h = h.union(prism_x(top, -HW, HW))
    # bottom tabs for base screws
    for sx in (-45, 45):
        h = h.union(box(sx - 8, sx + 8, -R_OUT - 9.6, -R_OUT + 0.01, zb, zb + 4))
        h = h.union(box(sx - 8, sx + 8, R_OUT - 0.01, R_OUT + 9.6, zb, zb + 4))
    # ---- cuts ---------------------------------------------------------------------------
    h = h.cut(box(-500, 500, -500, 500, -500, zb))                       # nothing below base top
    h = h.cut(frame_envelope(0.3))                                       # coil frame seat
    # bottom-tab screw holes (teardrop, print-up = +X)
    for sx in (-45, 45):
        for yy in (-R_OUT - 4.8, R_OUT + 4.8):
            h = h.cut(teardrop_cut(p["m3_clear"] / 2, 10, (sx, yy, zb - 1), (0, 0, 1), (1, 0, 0)))
    # chute pass-through (with 45 deg gable toward +X for printing)
    h = h.cut(chute_solid(grow=1.0, cut_top=False))
    # lid axle (left, M5) and drive hole (right)
    h = h.cut(cyl_x(2.65, -SIDE_OUT - 1, -HW + 1, Qy, Qz))
    h = h.cut(cyl_x(5.3, HW - 1, SIDE_OUT + 10, Qy, Qz))
    h = h.cut(cq.Workplane("YZ").circle(14.7).workplane(offset=9.4).circle(5.3).loft()
              .translate((HW - 0.01, Qy, Qz)))                                # 45 deg coupler seat (no bridge)
    # coil wire channel in front wall (x=58) up to the ledge
    h = h.cut(teardrop_cut(2.5, Qz - 2 - zb + 1, (58, -R_OUT + p["front_wall_t"] / 2, zb - 1), (0, 0, 1), (1, 0, 0)))
    # coil-frame insert holes along -normal (teardrop, print up = +X)
    for s in (-12.0, CH_LEN + 12.0):
        for x in (-50, 50):
            o = chord_pt(s, 0.01)
            h = h.cut(teardrop_cut(p["ins_m3_d"] / 2, p["ins_m3_depth"], (x, o[0], o[1]),
                                   (0, -N_vec[0], -N_vec[1]), (1, 0, 0)))
    # wire hole from groove into ledge to meet channel
    o = chord_pt(-5.0, 0.01)
    h = h.cut(teardrop_cut(2.0, 16, (58, o[0], o[1]), (0, -N_vec[0], -N_vec[1]), (1, 0, 0)))
    return h


def make_hood_parts():
    h = hood_full()
    big = 600
    shell = h.intersect(box(-big, HW, -big, big, -big, big))
    right = h.intersect(box(HW, big, -big, big, -big, big))
    # joint inserts: in shell, holes along -X from x=HW face
    joints = []
    for a in (62, 90, 108):
        r = (R_OUT + 96.0) / 2 - 0.25
        joints.append((Qy + r * math.cos(math.radians(a)), Qz + r * math.sin(math.radians(a))))
    fy = -R_OUT + p["front_wall_t"] / 2
    joints += [(fy, p["base_h"] + 10), (fy, Qz - 10), (R_IN - 7, p["base_h"] + 15)]
    for (yy, zz) in joints:
        shell = shell.cut(cyl_x(p["ins_m3_d"] / 2, HW - p["ins_m3_depth"], HW + 0.01, yy, zz))
        right = right.cut(cyl_x(p["m3_clear"] / 2, HW - 1, SIDE_OUT + 1, yy, zz))
        # shallow 1.6 mm counterbore: leaves 2.4 mm under the head and suits M3x8 into the 6 mm insert
        right = right.cut(cyl_x(p["m3_head_d"] / 2, SIDE_OUT - 1.6, SIDE_OUT + 1, yy, zz))
    # servo ear posts on outside of right wall. (The old shaft boss ring was removed: the 45 deg coupler
    # seat cuts through the wall under it, so it printed as a loose floating ring inside the horn clearance.)
    body_cz = Qz - p["servo_shaft_off"]
    ears = (body_cz + p["servo_ear_span"] / 2, body_cz - p["servo_ear_span"] / 2)
    top = p["servo_standoff_top"]
    zlo, zhi = min(ears) - 4.0, max(ears) + 4.0
    mount = box(SIDE_OUT - 0.01, top, -9.4, -6.4, zlo, zhi).union(box(SIDE_OUT - 0.01, top, 6.4, 9.4, zlo, zhi))
    for ez in ears:
        blk = box(top - 4.0, top, -9.4, 9.4, ez - 2.3, ez + 2.3)
        mount = mount.union(blk).cut(cyl_x(0.9, top - 8, top + 1, Qy, ez))   # M2 self-tap pilot
    # clearance for coupler + trimmed horn: cylinder, then 45 deg cone so nothing overhangs in print
    clear = cyl_x(11.5, SIDE_OUT - 1, SIDE_OUT + 6.5, Qy, Qz).union(
        cq.Workplane("YZ").circle(11.5).workplane(offset=5.5).circle(6.0).loft().translate((SIDE_OUT + 6.49, Qy, Qz)))
    mount = mount.cut(clear)
    right = right.union(mount)
    return shell, right


def lid_body(closed=True):
    """lid shell + left plate (one part) and right plate (separate), in CLOSED position."""
    a0, a1 = p["lid_closed"]
    x_in = HW - 1.0                     # 69
    t = p["lid_plate_t"]
    shell = annular_sector_x(p["lid_r_in"], p["lid_r_out"], a0, a1, -x_in, x_in - t)
    # internal ribs for right-plate inserts
    rib_angles = (a0 + 8, (a0 + a1) / 2, a1 - 8)
    for a in rib_angles:
        shell = shell.union(annular_sector_x(p["lid_r_in"] - 5.0, p["lid_r_in"] + 0.5, a - 2.2, a + 2.2,
                                             -x_in, x_in - t, n=4))
    # left plate: annular sector + spoke + hub
    def plate(x0, x1, hub_r, hub_x0, hub_x1):
        pl = annular_sector_x(p["lid_plate_r_in"], p["lid_r_in"] + 0.5, a0, a1, x0, x1)
        sp_a = a1 - 5.0
        spoke = box(x0, x1, 0, p["lid_plate_r_in"] + 1, -5, 5).translate((0, Qy, Qz))
        spoke = spoke.rotate((0, Qy, Qz), (1, Qy, Qz), sp_a)
        pl = pl.union(spoke).union(cyl_x(hub_r, hub_x0, hub_x1, Qy, Qz))
        return pl
    left = plate(-x_in, -x_in + t, 11.0, -x_in, -x_in + 7.0)
    left = left.cut(cyl_x(2.65, -x_in - 1, -x_in + 8, Qy, Qz))
    shell = shell.union(left)
    right = plate(x_in - t, x_in, 14.0, x_in - 7.0, x_in)
    # dowel hole + magnet pockets on +X face
    right = right.cut(cyl_x(1.55, x_in - 8, x_in + 1, Qy, Qz))
    for a in (0, 180):
        yy = Qy + 9 * math.cos(math.radians(a))
        zz = Qz + 9 * math.sin(math.radians(a))
        right = right.cut(cyl_x(p["magnet_d"] / 2, x_in - p["magnet_h"], x_in + 1, yy, zz))
    # rib inserts / clearance
    for a in rib_angles:
        r = p["lid_r_in"] - 2.25
        yy, zz = Qy + r * math.cos(math.radians(a)), Qz + r * math.sin(math.radians(a))
        shell = shell.cut(cyl_x(1.25, x_in - t - 10, x_in, yy, zz))              # M3 thread-forming pilot
        right = right.cut(cyl_x(p["m3_clear"] / 2, x_in - t - 1, x_in + 1, yy, zz))
        # 90 deg countersink for M3 flat-head screws: the plate face runs 1 mm from the hood wall,
        # so a socket head would scrape it as the lid swings
        right = right.cut(cq.Workplane("YZ").circle(1.7).workplane(offset=1.8).circle(3.5).loft()
                          .translate((x_in - 1.79, yy, zz)))
    # soft rounded leading edge already blunt (2.4 mm); add 1 mm chamfer-like relief by fillet attempt
    if not closed:
        shell = rot_about_Q(shell, -p["lid_open_rot"])
        right = rot_about_Q(right, -p["lid_open_rot"])
    return shell, right


def make_coupler():
    x_face = HW - 0.6                    # 69.4
    cone_len = 14.0 - 5.0 - 0.6
    disc = (cq.Workplane("YZ").circle(14.0).workplane(offset=cone_len).circle(5.6)
            .loft().translate((x_face, Qy, Qz)))
    shaft = cyl_x(5.0, x_face + cone_len - 0.01, SIDE_OUT + 7.0, Qy, Qz)
    c = disc.union(shaft)
    c = c.cut(cyl_x(1.55, x_face - 1, x_face + 6, Qy, Qz))         # 3 mm dowel
    for a in (0, 180):
        yy = Qy + 9 * math.cos(math.radians(a))
        zz = Qz + 9 * math.sin(math.radians(a))
        c = c.cut(cyl_x(p["magnet_d"] / 2, x_face - 1, x_face + p["magnet_h"], yy, zz))
    # single-arm horn recess at outer end (4.6 wide, 1.6 deep) + 2 pilot holes
    xe = SIDE_OUT + 7.0
    c = c.cut(box(xe - 1.6, xe + 1, Qy - 2.3, Qy + 2.3, Qz - 5.5, Qz + 5.5))
    c = c.cut(cyl_x(3.6, xe - 1.6, xe + 1, Qy, Qz))                # horn hub
    for dz in (-3.5, 3.5):
        c = c.cut(cyl_x(0.75, xe - 6, xe + 1, Qy, Qz + dz))
    return c


def make_coil_frame():
    """flat frame bolted in front of the feeding window; carries the antenna coil."""
    bar, t = p["coil_bar"], p["coil_frame_t"]
    xo = HW + bar
    pl = chord_plane()
    # local coords: x = X, y = s (along chord), z = outward normal
    f = (cq.Workplane(pl).center(0, CH_LEN / 2).rect(2 * xo, CH_LEN + 2 * bar).extrude(t)
         .cut(cq.Workplane(pl).center(0, CH_LEN / 2).rect(2 * HW, CH_LEN).extrude(t)))
    g_off = 5.0
    gx, gs0, gs1 = HW + g_off, -g_off, CH_LEN + g_off
    gw, gd = p["coil_groove_w"], p["coil_groove_d"]
    rw, rd = p["coil_rebate_w"], p["coil_rebate_d"]
    def ring(w, d):
        o = cq.Workplane(pl).workplane(offset=t - d).center(0, CH_LEN / 2).rect(2 * gx + w, gs1 - gs0 + w).extrude(d + 1)
        i = cq.Workplane(pl).workplane(offset=t - d).center(0, CH_LEN / 2).rect(2 * gx - w, gs1 - gs0 - w).extrude(d + 1)
        return o.cut(i)
    f = f.cut(ring(gw, gd)).cut(ring(rw, rd))
    # mounting holes + counterbores (from front face)
    for s in (-12.0, CH_LEN + 12.0):
        for x in (-50, 50):
            f = f.cut(cq.Workplane(pl).center(x, s).circle(p["m3_clear"] / 2).extrude(t + 1))
            f = f.cut(cq.Workplane(pl).workplane(offset=t - p["m3_head_h"]).center(x, s)
                      .circle(p["m3_head_d"] / 2).extrude(5))
    # coil lead-out hole at bottom groove
    f = f.cut(cq.Workplane(pl).center(58, -g_off).circle(2.0).extrude(t + 1))
    return f


def make_coil_cover():
    pl = chord_plane()
    t = p["coil_frame_t"]
    g_off = 5.0
    gx, gs0, gs1 = HW + g_off, -g_off, CH_LEN + g_off
    w = p["coil_rebate_w"] - 2 * p["clr_press"]
    d = p["coil_rebate_d"]
    o = cq.Workplane(pl).workplane(offset=t - d).center(0, CH_LEN / 2).rect(2 * gx + w, gs1 - gs0 + w).extrude(d)
    i = cq.Workplane(pl).workplane(offset=t - d).center(0, CH_LEN / 2).rect(2 * gx - w, gs1 - gs0 - w).extrude(d)
    return o.cut(i)


# =============================================================================
# 3. TOWER, HOPPER, LID, BASES
# =============================================================================
HOUSING_TOP = RZ + 28.5
DECK_Z0, DECK_Z1 = HOUSING_TOP, HOUSING_TOP + p["deck_t"]


def throat_rect():
    xin = p["rotor_len"] / 2 + p["clr_rot"]
    return (-xin, xin, p["inlet_y"][0], p["inlet_y"][1])


def make_tower():
    tx = p["tower_x"] / 2
    ty0, ty1 = p["tower_y"]
    w = p["tower_wall"]
    zb = p["base_h"]
    t = box(-tx, tx, ty0, ty1, zb, DECK_Z0).cut(box(-tx + w, tx - w, ty0 + w, ty1 - w, zb - 1, DECK_Z0 + 1))
    dy0, dy1 = p["deck_y"]
    dx = p["deck_x"] / 2
    t = t.union(box(-dx, dx, dy0, dy1, DECK_Z0, DECK_Z1))
    # corner posts with inserts at the bottom
    posts = []
    for sx in (-1, 1):
        for (yy, sy) in ((ty0 + w, 1), (ty1 - w, -1)):
            x0 = sx * (tx - w)
            px0, px1 = sorted((x0, x0 - sx * 9))
            py0, py1 = sorted((yy, yy + sy * 9))
            t = t.union(box(px0, px1, py0, py1, zb, DECK_Z0))
            posts.append(((px0 + px1) / 2, (py0 + py1) / 2))
    for (px, py) in posts:
        t = t.cut(cyl_z(p["ins_m3_d"] / 2, zb - 1, zb + p["ins_m3_depth"], px, py))
    # throat hole in deck (spigot + clearance)
    x0, x1, y0, y1 = throat_rect()
    s = p["wall"] + p["clr_slide"]
    t = t.cut(box(x0 - s, x1 + s, y0 - s, y1 + s, DECK_Z0 - 1, DECK_Z1 + 1))
    # deck screws into housing top (counterbored from top)
    hy0, hy1 = p["housing_y"]
    for x in (-10, 10):
        for y in (hy0 + 4, hy1 - 4):
            t = t.cut(cyl_z(p["m3_clear"] / 2, DECK_Z0 - 1, DECK_Z1 + 1, x, y))
            t = t.cut(cyl_z(p["m3_head_d"] / 2, DECK_Z1 - 2.0, DECK_Z1 + 1, x, y))
    # chute opening in front wall: clearance + 45deg peak at the bottom (print is upside down)
    t = t.cut(chute_solid(grow=1.0, cut_top=False).intersect(box(-200, 200, ty0 - 1, ty0 + w + 1, -100, 600)))
    cs = chute_solid(grow=1.0, cut_top=False).intersect(box(-200, 200, ty0 - 1, ty0 + w + 1, -100, 600))
    bb = cs.val().BoundingBox()
    hw_ = (bb.xmax - bb.xmin) / 2
    v = prism_x([(0, 0), (0, 0), (0, 0)], 0, 0) if False else None
    vshape = (cq.Workplane("XZ").polyline([(-hw_, bb.zmin), (hw_, bb.zmin), (0, bb.zmin - hw_)]).close()
              .extrude(-(w + 2)).translate((0, ty0 - 1, 0)))
    t = t.cut(vshape)
    # cable pass-through at the bottom rear (to base bay) and side vent/cable slots
    t = t.cut(box(-15, 15, ty1 - w - 1, ty1 + 1, zb - 1, zb + 12))
    return t


def hopper_geometry():
    x0, x1, y0, y1 = throat_rect()
    dx = p["deck_x"] / 2
    dy0, dy1 = p["deck_y"]
    w = p["wall"]
    ix0, ix1, iy0, iy1 = -dx + w, dx - w, dy0 + w, dy1 - w
    zf0 = DECK_Z1
    dmax = max(x0 - ix0, ix1 - x1, y0 - iy0, iy1 - y1)
    hf = math.ceil(dmax * math.tan(math.radians(p["hopper_slope_min"])) + 0.5)
    # funnel volume (exact prismatoid) then straight section height
    def rect_area(a, b, c, d):
        return (b - a) * (d - c)
    A1, A2 = rect_area(x0, x1, y0, y1), rect_area(ix0, ix1, iy0, iy1)
    Am = rect_area((x0 + ix0) / 2, (x1 + ix1) / 2, (y0 + iy0) / 2, (y1 + iy1) / 2)
    vf = hf / 6 * (A1 + 4 * Am + A2)
    hs = math.ceil((p["hopper_l"] * 1e6 - vf) / A2)
    return dict(x0=x0, x1=x1, y0=y0, y1=y1, ix0=ix0, ix1=ix1, iy0=iy0, iy1=iy1, zf0=zf0, hf=hf, hs=hs,
                vf=vf, vs=hs * A2, dx=dx, dy0=dy0, dy1=dy1)


def loft_rect(r0, z0, r1, z1):
    a = cq.Workplane("XY").workplane(offset=z0).center((r0[0] + r0[1]) / 2, (r0[2] + r0[3]) / 2) \
        .rect(r0[1] - r0[0], r0[3] - r0[2])
    a = a.workplane(offset=z1 - z0).center((r1[0] + r1[1]) / 2 - (r0[0] + r0[1]) / 2,
                                           (r1[2] + r1[3]) / 2 - (r0[2] + r0[3]) / 2) \
        .rect(r1[1] - r1[0], r1[3] - r1[2]).loft(combine=True)
    return a


def make_hopper():
    g = hopper_geometry()
    w = p["wall"]
    zf0, hf, hs = g["zf0"], g["hf"], g["hs"]
    ztop = zf0 + hf + hs
    outer = box(-g["dx"], g["dx"], g["dy0"], g["dy1"], zf0, ztop)
    th = (g["x0"], g["x1"], g["y0"], g["y1"])
    top_in = (g["ix0"], g["ix1"], g["iy0"], g["iy1"])
    k = w / math.sin(math.radians(p["hopper_slope_min"]))
    th_out = (th[0] - k, th[1] + k, th[2] - k, th[3] + k)
    top_out = (top_in[0] - k, top_in[1] + k, top_in[2] - k, top_in[3] + k)
    funnel_out = loft_rect(th_out, zf0, top_out, zf0 + hf)
    void = box(g["ix0"], g["ix1"], g["iy0"], g["iy1"], zf0 - 1, zf0 + hf).cut(funnel_out)
    def wire(r, z):
        return cq.Wire.makePolygon([cq.Vector(r[0], r[2], z), cq.Vector(r[1], r[2], z), cq.Vector(r[1], r[3], z),
                                    cq.Vector(r[0], r[3], z)], close=True)
    cavity = cq.Workplane().add(cq.Solid.makeLoft([wire(th, zf0 - 0.01), wire(top_in, zf0 + hf),
                                                   wire(top_in, ztop + 1)], True))
    h = outer.cut(void).cut(cavity)
    # spigot through the deck, holds the TPU flap down
    sp = box(th[0] - w, th[1] + w, th[2] - w, th[3] + w, DECK_Z0, zf0 + 0.01).cut(
        box(th[0], th[1], th[2], th[3], DECK_Z0 - 1, zf0 + 1))
    h = h.union(sp)
    return h, ztop, g


def make_hopper_lid(ztop, g):
    """v2: flush cap over the whole column (rounded rect), 45 deg top chamfer, rear finger scoop.
    Seal, locating lip and desiccant cage are unchanged from v1."""
    w = p["wall"]
    t = p["cap_t"]
    lid = col_rr(CX, ztop, ztop + t).faces(">Z").edges().chamfer(p["cap_chamfer"])
    lid = lid.cut(cyl_x(8.0, -30, 30, CY1 + 2.0, ztop - 4.0))                 # finger scoop under the rear edge
    # locating lip inside the hopper
    c = p["clr_slide"]
    lip = box(g["ix0"] + c, g["ix1"] - c, g["iy0"] + c, g["iy1"] - c, ztop - 8, ztop + 0.01).cut(
        box(g["ix0"] + c + 2, g["ix1"] - c - 2, g["iy0"] + c + 2, g["iy1"] - c - 2, ztop - 9, ztop + 1))
    lid = lid.union(lip)
    # gasket channel above the hopper rim (2 mm silicone cord)
    rim_mid = w / 2
    ring_o = box(-g["dx"] + rim_mid - 1.3, g["dx"] - rim_mid + 1.3, g["dy0"] + rim_mid - 1.3,
                 g["dy1"] - rim_mid + 1.3, ztop - 0.01, ztop + 1.4)
    ring_i = box(-g["dx"] + rim_mid + 1.3, g["dx"] - rim_mid - 1.3, g["dy0"] + rim_mid + 1.3,
                 g["dy1"] - rim_mid - 1.3, ztop - 1, ztop + 2)
    lid = lid.cut(ring_o.cut(ring_i))
    # desiccant cage under the lid (slotted)
    cy = (g["dy0"] + g["dy1"]) / 2
    cage = box(-22, 22, cy - 17, cy + 17, ztop - 14, ztop + 0.01).cut(box(-20.4, 20.4, cy - 15.4, cy + 15.4, ztop - 15, ztop + 1))
    for i in range(-3, 4):
        cage = cage.cut(box(i * 5.5 - 1.2, i * 5.5 + 1.2, cy - 20, cy + 20, ztop - 12, ztop - 2))
    lid = lid.union(cage)
    return lid


def gabled_pocket(x0, x1, y0, y1, h_vert, ridge="x"):
    """pocket open at z=0 whose ceiling is a 45 deg gable (prints upright with no bridge)."""
    if ridge == "x":
        w = y1 - y0
        pts = [(y0, -1), (y1, -1), (y1, h_vert), ((y0 + y1) / 2, h_vert + w / 2), (y0, h_vert)]
        return prism_x(pts, x0, x1)
    w = x1 - x0
    pts = [(x0, -1), (x1, -1), (x1, h_vert), ((x0 + x1) / 2, h_vert + w / 2), (x0, h_vert)]
    return cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0))


def scarf_wedge():
    ys, zb = p["base_split_y"], p["base_h"]
    pts = [(ys - zb / 2 - 1, -1), (ys + 400, -1), (ys + 400, 400 + zb / 2 - ys + ys - 0), (ys + zb / 2 + 1, zb + 1)]
    pts = [(ys - zb / 2 - 1, -1), (ys + 400, -1), (ys + 400, zb + 1), (ys + zb / 2 + 1, zb + 1)]
    return prism_x(pts, -500, 500)


def rrect_prism(x0, x1, y0, y1, r, z0, z1):
    """rounded-rectangle prism (vertical corner radius r)."""
    sk = cq.Sketch().rect(x1 - x0, y1 - y0).vertices().fillet(r)
    return cq.Workplane("XY").placeSketch(sk.moved(cq.Location(cq.Vector((x0 + x1) / 2, (y0 + y1) / 2, 0)))) \
        .extrude(z1 - z0).translate((0, 0, z0))


def base_outline():
    """plinth: rounded rectangle, 45 deg shadow-gap chamfer at the floor, small chamfer on top."""
    zb = p["base_h"]
    bx = p["base_x"] / 2
    b = rrect_prism(-bx, bx, p["base_y0"], p["base_y1"], p["base_corner_r"], 0, zb)
    b = b.faces("<Z").edges().chamfer(p["base_shadow"])
    b = b.faces(">Z").edges().chamfer(p["base_top_chamfer"])
    return b


def base_feet():
    bx, fi = p["base_x"] / 2, p["foot_inset"]
    y0, y1, ys = p["base_y0"], p["base_y1"], p["base_split_y"]
    return [(-bx + fi, y0 + fi), (bx - fi, y0 + fi), (-bx + 12, ys - 30), (bx - 12, ys - 30),
            (-bx + fi, y1 - fi), (bx - fi, y1 - fi)]


def base_full():
    """whole plinth with every feature, split later at the 45 deg scarf (front part on top at the joint)."""
    zb = p["base_h"]
    bx = p["base_x"] / 2
    y0, ys, y1 = p["base_y0"], p["base_split_y"], p["base_y1"]
    b = base_outline()
    # ---------------- front (feeding station) features ----------------
    b = b.cut(cyl_z(p["bowl_d_bot"] / 2 + 1.0, zb - 3, zb + 1, 0, 0))          # bowl locating recess
    for sx in (-45, 45):                                                        # hood tab inserts
        for yy in (-R_OUT - 4.8, R_OUT + 4.8):
            b = b.cut(cyl_z(p["ins_m3_d"] / 2, zb - p["ins_m3_depth"], zb + 1, sx, yy))
    b = b.cut(box(-SIDE_OUT - 0.3, SIDE_OUT + 0.3, -R_OUT - 0.3, R_OUT + 0.3, zb - 1, zb + 1)
              .cut(box(-SIDE_OUT + 4.3, SIDE_OUT - 4.3, -R_OUT + p["front_wall_t"] + 0.3, R_IN - 2.3, zb - 2, zb + 2)))
    b = b.cut(gabled_pocket(30, 76, -96, -64, 10.0, "x"))                       # RFID reader pocket
    for (xx, yy) in ((26, -92), (80, -68)):
        b = b.cut(cyl_z(p["ins_m3_d"] / 2, -1, p["ins_m3_depth"], xx, yy))
    b = b.cut(cyl_z(2.5, 10, zb + 1, 58, -R_OUT + p["front_wall_t"] / 2))        # coil lead
    b = b.cut(box(70, 92, -84, -76, -1, 5))                                     # RFID -> side channel
    b = b.cut(box(84, 92, -84, ys + 12, -1, 5))                                 # side channel to bay
    b = b.cut(box(55, 92, ys + 6, ys + 12, -1, 5))
    b = b.cut(cyl_z(4.0, 4, zb + 1, 88, -8))                                    # servo drop hole
    for i in range(5):                                                          # ballast channels
        b = b.cut(gabled_pocket(-80 + i * 20, -62 + i * 20, -70, 70, 9.0, "y"))
    # ---------------- rear (electronics bay) features ----------------
    b = b.cut(box(-62, 62, ys + 6, y1 - 6, -1, zb - 4))                         # bay from below
    b = b.cut(box(-70, 70, ys + 2, y1 - 2, -1, 3.0))                            # cover recess
    for (xx, yy) in ((-66, ys + 6), (66, ys + 6), (-66, y1 - 6), (66, y1 - 6)):
        b = b.cut(cyl_z(p["ins_m3_d"] / 2, 2.99, 3.0 + p["ins_m3_depth"], xx, yy))
    jz = zb - 4 - 3 - 1.6 - 1.6                                                 # USB-C cutout (under board)
    b = b.cut(box(30 - 4.9, 30 + 4.9, y1 - 7, y1 + 1, jz - 1.95, jz + 1.95))
    # feed button + status LED through the rear wall (teardrop, print-up = -Z: base_rear prints upside down)
    for d, x in ((p["button_d"], p["button_x"]), (p["led_d"], p["led_x"])):
        b = b.cut(teardrop_cut(d / 2, 8, (x, y1 - 7, p["panel_z"]), (0, 1, 0), (0, 0, -1)))
    tx = p["tower_x"] / 2
    ty0, ty1 = p["tower_y"]
    w = p["tower_wall"]
    for sx in (-1, 1):                                                          # tower screws from the bay
        for (yy, sy) in ((ty0 + w, 1), (ty1 - w, -1)):
            b = b.cut(cyl_z(p["m3_clear"] / 2, zb - 6, zb + 1, sx * (tx - w) - sx * 4.5, yy + sy * 4.5))
    b = b.cut(cyl_z(7.0, zb - 6, zb + 1, 0, 185))                               # cable hole into tower
    # ---------------- skin fixings: clearance + counterbore from below ----------------
    for (xx, yy) in SKIN_SCREWS:
        b = b.cut(cyl_z(p["m3_clear"] / 2, -1, zb + 1, xx, yy))
        b = b.cut(cyl_z(p["m3_head_d"] / 2, -1, zb - 8, xx, yy))
    for (xx, yy) in base_feet():
        b = b.cut(cyl_z(p["foot_d"] / 2, -1, p["foot_depth"], xx, yy))
    # locating groove for the lower column sleeve (side + rear walls only)
    c = p["clr_slide"]
    grv = col_rr(CX + c, zb - COL_GROOVE, zb + 1).cut(col_rr(CX - p["skin_t"] - c, zb - 2, zb + 2))
    b = b.cut(grv.intersect(box(-500, 500, p["tower_y"][0] - c, 500, -1, 99)))
    # ---------------- unions: board standoffs ----------------
    cx, cy = -20, 150
    for dx in (-25, 25):
        for dy in (-11.5, 11.5):
            st = cyl_z(3.0, zb - 4 - 6, zb - 3.99, cx + dx, cy + dy)
            b = b.union(st.cut(cyl_z(p["ins_m2_d"] / 2, zb - 11, zb - 10 + p["ins_m2_depth"], cx + dx, cy + dy)))
    for dx in (-6.5, 6.5):
        st = cyl_z(2.6, zb - 4 - 3, zb - 3.99, 30 + dx, y1 - 15)
        b = b.union(st.cut(cyl_z(p["ins_m2_d"] / 2, zb - 8, zb - 7 + p["ins_m2_depth"], 30 + dx, y1 - 15)))
    return b


def make_base_front():
    zb, ys = p["base_h"], p["base_split_y"]
    b = base_full().cut(scarf_wedge())
    for x in (-70, 0, 70):                                                      # scarf joint inserts
        b = b.cut(cyl_z(p["ins_m3_d"] / 2, zb / 2 - 0.5, zb / 2 + p["ins_m3_depth"], x, ys))
    return b


def make_base_rear():
    zb, ys = p["base_h"], p["base_split_y"]
    b = base_full().intersect(scarf_wedge())
    for x in (-70, 0, 70):
        b = b.cut(cyl_z(p["m3_clear"] / 2, -1, zb / 2 + 1, x, ys))
        b = b.cut(cyl_z(p["m3_head_d"] / 2, -1, p["m3_head_h"], x, ys))
    return b


def make_base_rear_cover():
    ys, y1 = p["base_split_y"], p["base_y1"]
    c = box(-70 + 0.3, 70 - 0.3, ys + 2.3, y1 - 2.3, 0, 3.0)
    for (xx, yy) in ((-66, ys + 6), (66, ys + 6), (-66, y1 - 6), (66, y1 - 6)):
        c = c.cut(cyl_z(p["m3_clear"] / 2, -1, 4, xx, yy))
    for i in range(8):                                     # vent slots
        c = c.cut(box(-45 + i * 12, -45 + i * 12 + 4, 125, 185, -1, 4))
    return c


def make_rfid_cover():
    c = box(21, 85, -97, -63, -1.6, 0)
    for (xx, yy) in ((26, -92), (80, -68)):
        c = c.cut(cyl_z(p["m3_clear"] / 2, -3, 3, xx, yy))
    return c


# =============================================================================
# EXTERIOR SKINS  (v2 industrial design: "Arch & Column")
#   Cosmetic shells around the unchanged v1 mechanism. Hood skin arch is concentric
#   with the lid pivot Q. All skins screw to the plinth from below (M3 into inserts).
# =============================================================================
SW = p["skin_half_w"]
CX, (CY0, CY1), CR = p["col_x"], p["col_y"], p["col_r"]
SKIN_SCREWS = [(-101.0, -40.0), (101.0, -40.0), (-101.0, 40.0), (101.0, 40.0), (-95.0, 100.0), (95.0, 100.0)]
COL_GROOVE = 1.5                     # lower column sits in a groove in the plinth top (no screws: lifts off for cleaning)


def _round_poly(pts, r, res=16):
    from shapely.geometry import Polygon
    g = Polygon(pts)
    g = g.buffer(r, join_style=1, resolution=res).buffer(-r, join_style=1, resolution=res)        # concave
    g = g.buffer(-r, join_style=1, resolution=res).buffer(r, join_style=1, resolution=res)        # convex
    return g


def hood_skin_profile():
    """outer YZ profile of the hood skin (before rounding). Bottom runs to z=16 so the rounding there is trimmed."""
    t = 10.3                                              # coil-frame face + 0.3
    fb = chord_pt(-p["coil_bar"] - 0.3, t)
    ft = chord_pt(CH_LEN + p["coil_bar"] + 0.3, t)
    r = math.hypot(ft[0] - Qy, ft[1] - Qz) + 0.5
    a0 = math.degrees(math.atan2(ft[1] - Qz, ft[0] - Qy))
    zc = p["col_notch_z"]
    a1 = math.degrees(math.asin((zc - Qz) / r))          # arch meets the notch height at the column front
    arch = [(Qy + r * math.cos(math.radians(a0 + (a1 - a0) * i / 10)), Qz + r * math.sin(math.radians(a0 + (a1 - a0) * i / 10)))
            for i in range(11)]
    yb = p["tower_y"][0]                                 # rear block ends at the tower front
    return [(fb[0], 16.0), fb, ft] + arch[1:] + [(yb, zc), (yb, 16.0)], r


def hood_skin_full():
    zb, t = p["base_h"], p["skin_t"]
    pts, r_arch = hood_skin_profile()
    rr = p["skin_profile_r"]
    sk = cq.Sketch().polygon(pts + [pts[0]]).vertices().fillet(rr)
    outer = cq.Workplane("YZ").placeSketch(sk).extrude(2 * SW).translate((-SW, 0, 0))
    outer = outer.faces("<X or >X").edges("not <Z").chamfer(p["skin_bevel"])
    # inner void: mitred inward offset of the raw profile, corners filleted (rr - t), side bevel offset by t
    from shapely.geometry import Polygon
    ip = list(Polygon(pts).buffer(-t, join_style=2).exterior.coords)[:-1]
    sk_i = cq.Sketch().polygon(ip + [ip[0]]).vertices().fillet(rr - t)
    inner = cq.Workplane("YZ").placeSketch(sk_i).extrude(2 * (SW - t)).translate((-(SW - t), 0, 0))
    inner = inner.faces("<X or >X").edges("not <Z").chamfer(p["skin_bevel"] + t * math.sqrt(2) - 2 * t)
    skin = outer.cut(inner)
    skin = skin.cut(box(-500, 500, -500, 500, -500, zb))                     # sits on the plinth top
    skin = skin.cut(col_rr(CX, zb - 1, 900))                                 # column takes over inside its outline
    # RFID window: frame seat (frame face flush with the skin) and through-aperture
    pl = chord_plane()
    seat = (cq.Workplane(pl).workplane(offset=-20).center(0, CH_LEN / 2)
            .rect(2 * (HW + p["coil_bar"]) + 0.6, CH_LEN + 2 * p["coil_bar"] + 0.6).extrude(60))
    skin = skin.cut(seat)
    # status light-bar slot above the window
    lw, lh = p["light_bar"]
    s_l = CH_LEN + p["coil_bar"] + 7.0
    skin = skin.cut(cq.Workplane(pl).workplane(offset=0).center(0, s_l)
                    .sketch().rect(lw, lh).vertices().fillet(lh / 2 - 0.05).finalize().extrude(30))
    # screw tabs (inserts from below), attached to the side walls
    for (xx, yy) in SKIN_SCREWS:
        sx = 1 if xx > 0 else -1
        xa, xb = sorted((sx * (SW - t + 0.01), xx - sx * 6.0))
        tab = box(xa, xb, yy - 6, yy + 6, zb, zb + 10)
        skin = skin.union(tab)
        skin = skin.cut(teardrop_cut(p["ins_m3_d"] / 2, p["ins_m3_depth"] + 1, (xx, yy, zb - 1), (0, 0, 1), (sx * -1, 0, 0)))
    # servo clearance: thin the right wall locally to 1.2 mm behind the servo body
    L, W, H = p["servo_body"]
    sx0 = p["servo_standoff_top"] - 4.3
    bcz = Qz - p["servo_shaft_off"]
    skin = skin.cut(box(sx0 + H - 1, SW - 1.2, Qy - W / 2 - 2, Qy + W / 2 + 2, bcz - L / 2 - 2, bcz + L / 2 + 2))
    return skin


def make_hood_skins():
    s = hood_skin_full()
    left = s.intersect(box(-500, 0, -500, 500, -500, 900))
    right = s.intersect(box(0, 500, -500, 500, -500, 900))
    return left, right


def col_rr(off, z0, z1):
    """column rounded rect shrunk by (CX - off) on every side."""
    d = CX - off
    return rrect_prism(-off, off, CY0 + d, CY1 - d, max(1.0, CR - d), z0, z1)


def make_column_lower():
    """sleeve around the tower, plinth top -> deck. Open in front below the notch where the hood skin is."""
    zb, t = p["base_h"], p["skin_t"]
    zt = DECK_Z0
    c = col_rr(CX, zb - COL_GROOVE, zt).cut(col_rr(CX - t, zb - 9, zt + 1))
    # open in front of the tower where the hood skin is: front wall from the arch line up, side walls from
    # just above the hood's right side wall (r=96 disc) so they close behind the hood skin's rounded rear corner
    c = c.cut(box(-(CX - t + 0.01), CX - t + 0.01, -500, p["tower_y"][0], zb - 9, p["col_notch_z"]))
    c = c.cut(box(-500, 500, -500, p["tower_y"][0], zb - 9, p["col_side_notch_z"]))
    return c


def make_column_upper(ztop):
    """sleeve around the (unchanged) hopper, deck -> just under the cap. Rests on the lower sleeve via a lip."""
    t = p["skin_t"]
    z0, z1 = DECK_Z0 + 0.5, ztop - 0.5
    c = col_rr(CX, z0, z1).cut(col_rr(CX - t, z0 - 1, z1 + 1))
    # top ring closing the gap to the hopper (prints on the bed: sleeve prints upside down)
    g = hopper_geometry()
    ring = col_rr(CX - 0.01, z1 - t, z1).cut(box(-g["dx"] - 0.5, g["dx"] + 0.5, g["dy0"] - 0.5, g["dy1"] + 0.5, z1 - t - 1, z1 + 1))
    c = c.union(ring)
    # locating lip into the lower sleeve, 45 deg transitions (no overhang upside down)
    ci = CX - t - p["clr_slide"]
    lip_o = col_rr(ci, z0 - 4.5, z0 + 0.01).union(
        cq.Workplane().add(cq.Solid.makeLoft([col_rr(ci, z0, z0 + 1).faces("<Z").wires().val(),
                                              col_rr(CX - 0.01, z0 + (CX - ci), z0 + 99).faces("<Z").wires().val()], True)))
    li = ci - 1.6
    lip_i = col_rr(li, z0 - 6, z0 + 0.6).union(
        cq.Workplane().add(cq.Solid.makeLoft([col_rr(li, z0 + 0.6, z0 + 1).faces("<Z").wires().val(),
                                              col_rr(CX - t, z0 + 0.6 + (CX - t - li), z0 + 99).faces("<Z").wires().val()], True))).union(
        col_rr(CX - t, z0 + 0.6 + (CX - t - li) - 0.01, z0 + 20))
    lip = lip_o.cut(lip_i).intersect(box(-500, 500, -500, 500, z0 - 5, z0 + 6))
    c = c.union(lip)
    # food-level slot (the natural-PETG hopper wall shows through)
    w, za, zb_ = p["level_slot"]
    c = c.cut(cq.Workplane("XZ").sketch().rect(w, zb_ - za).vertices().fillet(w / 2 - 0.05).finalize()
              .extrude(-(t + 2)).translate((0, CY0 - 1, (za + zb_) / 2)))
    return c


# =============================================================================
# keep-outs (purchased parts, for interference checks / renders)
# =============================================================================
def keepouts():
    k = {}
    # bowl (truncated cone)
    k["bowl"] = (cq.Workplane("XY").workplane(offset=p["base_h"] - 3).circle(p["bowl_d_bot"] / 2)
                 .workplane(offset=p["bowl_h"] + 3).circle(p["bowl_d_top"] / 2).loft())
    # 28BYJ-48
    xp = p["rotor_len"] / 2 + p["clr_rot"] + p["housing_wall_px"]
    k["stepper"] = cyl_x(p["motor_body_d"] / 2, xp, xp + p["motor_body_h"], RY, RZ + p["motor_body_off"]).union(
        box(xp, xp + 1, RY - 21, RY + 21, RZ + p["motor_body_off"] - 3.5, RZ + p["motor_body_off"] + 3.5))
    # SG90
    L, W, H = p["servo_body"]
    sx0 = p["servo_standoff_top"] - 4.3
    bcz = Qz - p["servo_shaft_off"]
    k["servo"] = box(sx0, sx0 + H, Qy - W / 2, Qy + W / 2, bcz - L / 2, bcz + L / 2)
    # ESP32 devkit
    k["esp32"] = box(-20 - 27.5, -20 + 27.5, 150 - 14, 150 + 14, p["base_h"] - 10 - 15, p["base_h"] - 10)
    return k
