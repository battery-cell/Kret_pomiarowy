"""
Subsystem 01: Rigid, Weight-Effective UNDER-CHASSIS S355 Frame & Triangulated Mast Gantry
for Kret Pomiarowy V4.

Steel Stock Budget (Strictly within 1x 6.0 m bar each):
  - BOM #53: 50x50x3 S355J2H <= 6.00 m (actual: 3.98 m, ~17.6 kg)
  - BOM #54: 40x40x2 S355J2H <= 6.00 m (actual: ~5.65 m incl. miter stock allowance, ~13.0 kg)
  - BOM #55: S355 laser-cut gussets (wezlowki), trays, recessed battery cradle & splash guards
  - BOM #56: Plastic tube end caps (4x 50x50 + 6x 40x40) sealing all open profile ends
"""

import math
import sys

if "/usr/lib/freecad-python3/lib" not in sys.path:
    sys.path.append("/usr/lib/freecad-python3/lib")

import FreeCAD as App
import Part

from params import (
    PROF_LOW,
    PROF_LOW_WALL,
    PROF_UP,
    PROF_UP_WALL,
    Z_DECK_BOT,
    Z_DECK_TOP,
    X_RAIL_CENTER,
    X_RAIL_IN,
    X_RAIL_OUT,
    Y_RAIL_REAR,
    Y_RAIL_FRONT,
    Y_REAR,
    Y_FRONT,
    Y_XBEAM_REAR_AXLE,
    Y_XBEAM_MAST,
    Y_XBEAM_BAY_FRONT,
    Y_XBEAM_FRONT_AXLE,
    Z_MAST_SPINE_TOP,
    Z_BRACE_NODE,
    RAIL_X_OFFSET,
    Y_BACKPLATE_BACK,
    BAT_W_X,
    BAT_D_Y,
    BAT_Z_BOT,
    BOX_PWR_W,
    BOX_PWR_D,
    BOX_PWR_Z_BOT,
    BOX_IOT_Z_BOT,
    make_box,
    make_hollow_tube_x,
    make_hollow_tube_y,
    make_hollow_tube_z,
    make_cyl,
    add_part,
)


# ------------------------------------------------------------------------------
# Local Geometry Helpers
# ------------------------------------------------------------------------------
def _make_mitered_hollow_strut(p_bot, p_top, section, wall, z_clip_bot, z_clip_top,
                               extra_cuts=None):
    """Create a hollow square-section diagonal strut cleanly miter-trimmed at
    z_clip_bot and z_clip_top (and optional extra_cuts solids).
    Returns (shape, centerline_len_mm, stock_cut_len_mm).
    """
    v1 = App.Vector(*p_bot)
    v2 = App.Vector(*p_top)
    diff = v2 - v1
    center_len = diff.Length
    d = diff / center_len

    # Build orthonormal frame with local X horizontal (perpendicular to d & global Z)
    # so the tube faces sit cleanly without arbitrary twist.
    z_glob = App.Vector(0, 0, 1)
    u_x = z_glob.cross(d)
    if u_x.Length < 1e-6:
        u_x = App.Vector(1, 0, 0)
    else:
        u_x.normalize()
    u_y = d.cross(u_x)
    u_y.normalize()

    # Rotation matrix mapping local (X, Y, Z) -> global (u_x, u_y, d)
    m = App.Matrix()
    m.A11, m.A12, m.A13 = u_x.x, u_y.x, d.x
    m.A21, m.A22, m.A23 = u_x.y, u_y.y, d.y
    m.A31, m.A32, m.A33 = u_x.z, u_y.z, d.z
    rot = App.Rotation(m)

    # Extend raw tube past both ends so horizontal miter cuts are clean
    ext = 80.0
    raw_len = center_len + 2.0 * ext
    outer = Part.makeBox(section, section, raw_len,
                         App.Vector(-section / 2.0, -section / 2.0, -ext))
    inner = Part.makeBox(section - 2.0 * wall, section - 2.0 * wall, raw_len + 4.0,
                         App.Vector(-(section - 2.0 * wall) / 2.0,
                                    -(section - 2.0 * wall) / 2.0, -ext - 2.0))
    tube = outer.cut(inner)
    tube.Placement = App.Placement(v1, rot)

    # Trim cleanly at z_clip_bot and z_clip_top
    big = 3000.0
    cut_bot = make_box(-big / 2.0, -big / 2.0, z_clip_bot - 500.0, big, big, 500.0)
    cut_top = make_box(-big / 2.0, -big / 2.0, z_clip_top, big, big, 500.0)
    trimmed = tube.cut(cut_bot).cut(cut_top)

    if extra_cuts:
        for cs in extra_cuts:
            trimmed = trimmed.cut(cs)

    # Measure true tip-to-tip stock cut length along strut axis d
    projs = [(v.Point - v1).dot(d) for v in trimmed.Vertexes]
    stock_len = (max(projs) - min(projs)) if projs else center_len
    return trimmed, center_len, stock_len


def _make_end_cap(face_pos, axis, size, wall, face_thk=4.0, plug_depth=10.0):
    """Plastic tube end cap (BOM #56): outer flange + inner snap-fit plug.
    face_pos: center of the tube end face (x, y, z)
    axis: outward unit direction ('+x', '-x', '+y', '-y', '+z', '-z')
    """
    cx, cy, cz = face_pos
    inner_s = size - 2.0 * wall - 0.4  # 0.2 mm per side slip fit inside tube

    if axis == "+y":
        flange = make_box(cx - size / 2.0, cy, cz - size / 2.0, size, face_thk, size)
        plug = make_box(cx - inner_s / 2.0, cy - plug_depth, cz - inner_s / 2.0,
                        inner_s, plug_depth, inner_s)
    elif axis == "-y":
        flange = make_box(cx - size / 2.0, cy - face_thk, cz - size / 2.0, size, face_thk, size)
        plug = make_box(cx - inner_s / 2.0, cy, cz - inner_s / 2.0,
                        inner_s, plug_depth, inner_s)
    elif axis == "+x":
        flange = make_box(cx, cy - size / 2.0, cz - size / 2.0, face_thk, size, size)
        plug = make_box(cx - plug_depth, cy - inner_s / 2.0, cz - inner_s / 2.0,
                        plug_depth, inner_s, inner_s)
    elif axis == "-x":
        flange = make_box(cx - face_thk, cy - size / 2.0, cz - size / 2.0, face_thk, size, size)
        plug = make_box(cx, cy - inner_s / 2.0, cz - inner_s / 2.0,
                        plug_depth, inner_s, inner_s)
    elif axis == "+z":
        flange = make_box(cx - size / 2.0, cy - size / 2.0, cz, size, size, face_thk)
        plug = make_box(cx - inner_s / 2.0, cy - inner_s / 2.0, cz - plug_depth,
                        inner_s, inner_s, plug_depth)
    elif axis == "-z":
        flange = make_box(cx - size / 2.0, cy - size / 2.0, cz - face_thk, size, size, face_thk)
        plug = make_box(cx - inner_s / 2.0, cy - inner_s / 2.0, cz,
                        inner_s, inner_s, plug_depth)
    else:
        raise ValueError(f"Unsupported cap axis: {axis}")
    return flange.fuse(plug)


def _make_tri_gusset_xy(p0, p1, p2, z0, thk, hole_r=0.0):
    """Horizontal right-triangle gusset extruded along +Z with optional circular lightening hole."""
    pts = [App.Vector(p0[0], p0[1], z0),
           App.Vector(p1[0], p1[1], z0),
           App.Vector(p2[0], p2[1], z0),
           App.Vector(p0[0], p0[1], z0)]
    face = Part.Face(Part.makePolygon(pts))
    solid = face.extrude(App.Vector(0, 0, thk))
    if hole_r > 0.0:
        cx = (p0[0] + p1[0] + p2[0]) / 3.0
        cy = (p0[1] + p1[1] + p2[1]) / 3.0
        hole = make_cyl((cx, cy, z0 - 1.0), (0, 0, 1), hole_r, thk + 2.0)
        solid = solid.cut(hole)
    return solid


def _make_tri_gusset_xz(p0, p1, p2, y0, thk, hole_r=0.0):
    """Vertical right-triangle gusset in XZ plane extruded along +Y with optional lightening hole."""
    pts = [App.Vector(p0[0], y0, p0[1]),
           App.Vector(p1[0], y0, p1[1]),
           App.Vector(p2[0], y0, p2[1]),
           App.Vector(p0[0], y0, p0[1])]
    face = Part.Face(Part.makePolygon(pts))
    solid = face.extrude(App.Vector(0, thk, 0))
    if hole_r > 0.0:
        cx = (p0[0] + p1[0] + p2[0]) / 3.0
        cz = (p0[1] + p1[1] + p2[1]) / 3.0
        hole = make_cyl((cx, y0 - 1.0, cz), (0, 1, 0), hole_r, thk + 2.0)
        solid = solid.cut(hole)
    return solid


def _make_tri_gusset_yz(p0, p1, p2, x0, thk, hole_r=0.0):
    """Vertical right-triangle gusset in YZ plane extruded along +X with optional lightening hole."""
    pts = [App.Vector(x0, p0[0], p0[1]),
           App.Vector(x0, p1[0], p1[1]),
           App.Vector(x0, p2[0], p2[1]),
           App.Vector(x0, p0[0], p0[1])]
    face = Part.Face(Part.makePolygon(pts))
    solid = face.extrude(App.Vector(thk, 0, 0))
    if hole_r > 0.0:
        cy = (p0[0] + p1[0] + p2[0]) / 3.0
        cz = (p0[1] + p1[1] + p2[1]) / 3.0
        hole = make_cyl((x0 - 1.0, cy, cz), (1, 0, 0), hole_r, thk + 2.0)
        solid = solid.cut(hole)
    return solid


# ------------------------------------------------------------------------------
# Main Subsystem Builder
# ------------------------------------------------------------------------------
def build(doc):
    """Build Subsystem 01 (Under-Chassis S355 Frame & Triangulated Mast Gantry)
    and return the App::Part container. Also attaches cut-list metadata in meters.
    """
    part_grp = doc.addObject("App::Part", "Sub01_UnderChassis_Frame_S355")
    part_grp.Label = "01_UnderChassis_S355_50x50x3_Truss_40x40x2"

    cutlist_50 = []  # (name, length_mm)
    cutlist_40 = []  # (name, stock_length_mm)

    # ==========================================================================
    # 1. Rama_Podwozia_S355_50x50x3 (Elevated Under-Chassis Ladder Deck)
    # ==========================================================================
    z_deck_c = Z_DECK_BOT + PROF_LOW / 2.0  # 425.0 mm
    rail_len = Y_RAIL_FRONT - Y_RAIL_REAR   # 790.0 mm
    xbeam_len = 2.0 * X_RAIL_IN             # 600.0 mm

    frame_solids = []

    # 2 main 50x50x3 longitudinal spine rails directly over bearing drop-pods
    for side, sx in [("L", -X_RAIL_CENTER), ("R", +X_RAIL_CENTER)]:
        rail = make_hollow_tube_y(sx, Y_RAIL_REAR, rail_len, z_deck_c,
                                  PROF_LOW, PROF_LOW, PROF_LOW_WALL)
        frame_solids.append(rail)
        cutlist_50.append((f"Main_Rail_{side}", rail_len))

    # 4 transverse 50x50x3 crossbeams (central bay Y=[-95..+135] kept 100% OPEN)
    xbeams = [
        ("XBeam_Rear_Axle", Y_XBEAM_REAR_AXLE + PROF_LOW / 2.0),     # Y=[-365..-315]
        ("XBeam_Rear_Mast", Y_XBEAM_MAST + PROF_LOW / 2.0),          # Y=[-145..-95]
        ("XBeam_Front_Bay", Y_XBEAM_BAY_FRONT + PROF_LOW / 2.0),     # Y=[+135..+185]
        ("XBeam_Front_Axle", Y_XBEAM_FRONT_AXLE + PROF_LOW / 2.0),   # Y=[+315..+365]
    ]
    for name, cy in xbeams:
        xb = make_hollow_tube_x(-X_RAIL_IN, xbeam_len, cy, z_deck_c,
                                PROF_LOW, PROF_LOW, PROF_LOW_WALL)
        frame_solids.append(xb)
        cutlist_50.append((name, xbeam_len))

    frame_shape = Part.makeCompound(frame_solids)
    add_part(
        doc, part_grp,
        "Rama_Podwozia_S355_50x50x3",
        "Rama_Podwozia_S355_50x50x3",
        frame_shape,
        color=(0.16, 0.34, 0.50),
        density_kg_m3=7850.0,
    )

    # ==========================================================================
    # 2. Maszt_Kratownica_40x40x2 (Triangulated Mast Pyramid & Protective Bars)
    # ==========================================================================
    truss_solids = []

    y_spine_c = Y_BACKPLATE_BACK - PROF_UP / 2.0  # -115.0 (Y=[-135..-95])
    x_spine_in = RAIL_X_OFFSET - PROF_UP / 2.0    # 52.0 mm
    x_spine_out = RAIL_X_OFFSET + PROF_UP / 2.0   # 92.0 mm
    spine_h = Z_MAST_SPINE_TOP - Z_DECK_TOP       # 830.0 mm (Z=[450..1280])

    # Twin vertical 40x40x2 mast spine columns (aligned with TGR15R rails at X=+/-72)
    for side, sx in [("L", -RAIL_X_OFFSET), ("R", +RAIL_X_OFFSET)]:
        col = make_hollow_tube_z(sx, y_spine_c, Z_DECK_TOP, spine_h,
                                 PROF_UP, PROF_UP, PROF_UP_WALL)
        truss_solids.append(col)
        cutlist_40.append((f"Mast_Spine_{side}", spine_h))

    # 2 horizontal 40x40x2 spine tie-bars (X=[-52..+52], L=104 mm each)
    tie_len = 2.0 * x_spine_in  # 104.0 mm
    for tag, zc in [("Mid", Z_BRACE_NODE), ("Top", Z_MAST_SPINE_TOP - PROF_UP / 2.0)]:
        tie = make_hollow_tube_x(-x_spine_in, tie_len, y_spine_c, zc,
                                 PROF_UP, PROF_UP, PROF_UP_WALL)
        truss_solids.append(tie)
        cutlist_40.append((f"Mast_Tie_{tag}", tie_len))

    # 2 lateral outrigger nodes at Z=[940..980] extending outside X=+/-105 backplate
    # X = +/-[92..162] (L = 70 mm each) so front & rear diagonal struts weld cleanly
    # onto the front (Y=-95) and rear (Y=-135) faces without overlapping each other or mast plate!
    x_outrigger_end = 162.0
    outrigger_len = x_outrigger_end - x_spine_out  # 70.0 mm
    for side, sgn in [("L", -1.0), ("R", +1.0)]:
        x0 = x_spine_out if sgn > 0 else -x_outrigger_end
        node = make_hollow_tube_x(x0, outrigger_len, y_spine_c, Z_BRACE_NODE,
                                  PROF_UP, PROF_UP, PROF_UP_WALL)
        truss_solids.append(node)
        cutlist_40.append((f"Outrigger_Node_{side}", outrigger_len))

    y_outrigger_rear = y_spine_c - PROF_UP / 2.0   # -135.0 mm
    y_outrigger_front = y_spine_c + PROF_UP / 2.0  # -95.0 mm
    z_outrigger_top = Z_BRACE_NODE + PROF_UP / 2.0  # 980.0 mm
    big_cut = 3000.0
    cut_y_gt_rear = make_box(-big_cut / 2.0, y_outrigger_rear, 0.0, big_cut, 1000.0, 2000.0)
    cut_y_lt_front = make_box(-big_cut / 2.0, y_outrigger_front - 1000.0, 0.0, big_cut, 1000.0, 2000.0)

    # 2 Rear 45° diagonal struts: lower deck (+/-322, -358, 450) -> rear face of outrigger (+/-136, -135, 960)
    # Miter-trimmed cleanly at Z>=450 (rail top), Y<=-135 (outrigger rear face), Z<=980.
    # Clears Metal IP65 (X:[-150..+150]), Victron 275A (X:[+175..+245]), Battery, and Mast backplate!
    for side, sgn in [("L", -1.0), ("R", +1.0)]:
        p_bot = (sgn * 322.0, -358.0, Z_DECK_TOP)
        p_top = (sgn * 136.0, y_outrigger_rear, Z_BRACE_NODE)
        strut, c_len, s_len = _make_mitered_hollow_strut(
            p_bot, p_top, PROF_UP, PROF_UP_WALL,
            z_clip_bot=Z_DECK_TOP, z_clip_top=z_outrigger_top,
            extra_cuts=[cut_y_gt_rear],
        )
        truss_solids.append(strut)
        cutlist_40.append((f"Rear_Diag_Strut_{side}", s_len))

    # 2 Front 45° diagonal struts: lower deck (+/-322, +315, 450) -> front face of outrigger (+/-136, -95, 960)
    # Miter-trimmed cleanly at Z>=450 (rail top), Y>=-95 (outrigger front face), Z<=980.
    # Lands over front axle crossbeam, clears Solar Shield (X:[-268..-182], Y:[+268..+353]),
    # Kradex IoT Box (X:[-120..+120]), Mast/Carriage (X:[-105..+105]), and front bumper stub arms!
    for side, sgn in [("L", -1.0), ("R", +1.0)]:
        p_bot = (sgn * 322.0, +315.0, Z_DECK_TOP)
        p_top = (sgn * 136.0, y_outrigger_front, Z_BRACE_NODE)
        strut, c_len, s_len = _make_mitered_hollow_strut(
            p_bot, p_top, PROF_UP, PROF_UP_WALL,
            z_clip_bot=Z_DECK_TOP, z_clip_top=z_outrigger_top,
            extra_cuts=[cut_y_lt_front],
        )
        truss_solids.append(strut)
        cutlist_40.append((f"Front_Diag_Strut_{side}", s_len))

    # Front protective bumper / ESP32-CAM guard bar (40x40x2)
    # Horizontal bar: X=[-345..+345] (L=690 mm), Y=[+405..+445], Z=[450..490]
    x_bumper_half = 345.0
    y_bumper_back = 405.0
    y_bumper_c = y_bumper_back + PROF_UP / 2.0  # 425.0 mm
    z_bumper_c = Z_DECK_TOP + PROF_UP / 2.0     # 470.0 mm
    bumper_len = 2.0 * x_bumper_half            # 690.0 mm
    bumper_bar = make_hollow_tube_x(-x_bumper_half, bumper_len, y_bumper_c, z_bumper_c,
                                    PROF_UP, PROF_UP, PROF_UP_WALL)
    truss_solids.append(bumper_bar)
    cutlist_40.append(("Front_Bumper_Bar", bumper_len))

    # 2 short stub arms welding front bumper onto the front rail ends (Y=[+365..+405], L=40 mm each)
    y_stub_start = 365.0
    stub_len = y_bumper_back - y_stub_start  # 40.0 mm (30 mm weld on Z=450 rail + 10 mm reach)
    for side, sx in [("L", -X_RAIL_CENTER), ("R", +X_RAIL_CENTER)]:
        stub = make_hollow_tube_y(sx, y_stub_start, stub_len, z_bumper_c,
                                  PROF_UP, PROF_UP, PROF_UP_WALL)
        truss_solids.append(stub)
        cutlist_40.append((f"Front_Bumper_Stub_{side}", stub_len))

    # Rear E-STOP protective grab-bar (40x40x2) spanning between the 5 mm S355 riser stanchions
    # X=[-155..+155] (L=310 mm), Y=[-440..-400], Z=[715..755] (10 mm clear above IP65 box top Z=705!)
    x_estop_half = 155.0
    y_estop_c = -420.0
    z_estop_bot = 715.0
    z_estop_c = z_estop_bot + PROF_UP / 2.0  # 735.0 mm
    estop_bar_len = 2.0 * x_estop_half       # 310.0 mm
    estop_bar = make_hollow_tube_x(-x_estop_half, estop_bar_len, y_estop_c, z_estop_c,
                                   PROF_UP, PROF_UP, PROF_UP_WALL)
    truss_solids.append(estop_bar)
    cutlist_40.append(("Rear_ESTOP_Grab_Bar", estop_bar_len))

    truss_shape = Part.makeCompound(truss_solids)
    add_part(
        doc, part_grp,
        "Maszt_Kratownica_40x40x2",
        "Maszt_Kratownica_40x40x2",
        truss_shape,
        color=(0.20, 0.44, 0.64),
        density_kg_m3=7850.0,
    )

    # ==========================================================================
    # 3. Zaslepki_Profili_Ramy (Plastic End Caps BOM #56, sealing all open ends)
    # ==========================================================================
    cap_solids = []

    # 4x 50x50 end caps on main longitudinal spine rails (rear Y=-395, front Y=+395)
    for sx in (-X_RAIL_CENTER, +X_RAIL_CENTER):
        cap_solids.append(_make_end_cap((sx, Y_RAIL_REAR, z_deck_c), "-y",
                                        PROF_LOW, PROF_LOW_WALL, face_thk=5.0, plug_depth=12.0))
        cap_solids.append(_make_end_cap((sx, Y_RAIL_FRONT, z_deck_c), "+y",
                                        PROF_LOW, PROF_LOW_WALL, face_thk=5.0, plug_depth=12.0))

    # 2x 40x40 top end caps on twin mast spine columns (Z=1280)
    for sx in (-RAIL_X_OFFSET, +RAIL_X_OFFSET):
        cap_solids.append(_make_end_cap((sx, y_spine_c, Z_MAST_SPINE_TOP), "+z",
                                        PROF_UP, PROF_UP_WALL, face_thk=4.0, plug_depth=10.0))

    # 2x 40x40 outer end caps on lateral outrigger nodes (X=+/-154)
    cap_solids.append(_make_end_cap((-x_outrigger_end, y_spine_c, Z_BRACE_NODE), "-x",
                                    PROF_UP, PROF_UP_WALL, face_thk=4.0, plug_depth=10.0))
    cap_solids.append(_make_end_cap((+x_outrigger_end, y_spine_c, Z_BRACE_NODE), "+x",
                                    PROF_UP, PROF_UP_WALL, face_thk=4.0, plug_depth=10.0))

    # 2x 40x40 outer end caps on front protective bumper bar (X=+/-345)
    cap_solids.append(_make_end_cap((-x_bumper_half, y_bumper_c, z_bumper_c), "-x",
                                    PROF_UP, PROF_UP_WALL, face_thk=4.0, plug_depth=10.0))
    cap_solids.append(_make_end_cap((+x_bumper_half, y_bumper_c, z_bumper_c), "+x",
                                    PROF_UP, PROF_UP_WALL, face_thk=4.0, plug_depth=10.0))

    caps_shape = Part.makeCompound(cap_solids)
    add_part(
        doc, part_grp,
        "Zaslepki_Profili_Ramy",
        "Zaslepki_Profili_Ramy",
        caps_shape,
        color=(0.14, 0.14, 0.16),
        density_kg_m3=1100.0,
    )

    # ==========================================================================
    # 4. Wezlowki_i_Polki_S355 (Gussets, Recessed Battery Cradle, Trays, Guards)
    # ==========================================================================
    plate_solids = []   # Structural welded S355 gussets & stanchions
    al_tray_solids = [] # Lightweight Al 5754 non-structural trays, cradle & splash guards
    gus_t = 6.0

    # --- 4A. 8x Weight-Relieved 6 mm S355 Main Frame Corner Gussets (Z=[400..406]) ---
    # Placed OUTSIDE the open central bay Y=[-95..+135] so probe/cup bay stays 100% open!
    g_leg = 60.0
    g_hole_r = 10.0
    for sgn in (-1.0, +1.0):
        x_in = sgn * X_RAIL_IN
        x_tip = sgn * (X_RAIL_IN - g_leg)  # +/-240 (clears battery +/-136.5 by 103.5 mm!)

        # Rear axle crossbeam (+Y side: Y=[-315..-255])
        y_ra = Y_XBEAM_REAR_AXLE + PROF_LOW  # -315.0
        plate_solids.append(_make_tri_gusset_xy(
            (x_in, y_ra), (x_tip, y_ra), (x_in, y_ra + g_leg),
            Z_DECK_BOT, gus_t, hole_r=g_hole_r,
        ))
        # Rear mast crossbeam (-Y side: Y=[-205..-145])
        y_rm = Y_XBEAM_MAST  # -145.0
        plate_solids.append(_make_tri_gusset_xy(
            (x_in, y_rm), (x_tip, y_rm), (x_in, y_rm - g_leg),
            Z_DECK_BOT, gus_t, hole_r=g_hole_r,
        ))
        # Front bay crossbeam (+Y side: Y=[+185..+245])
        y_fb = Y_XBEAM_BAY_FRONT + PROF_LOW  # +185.0
        plate_solids.append(_make_tri_gusset_xy(
            (x_in, y_fb), (x_tip, y_fb), (x_in, y_fb + g_leg),
            Z_DECK_BOT, gus_t, hole_r=g_hole_r,
        ))
        # Front axle crossbeam (-Y side: Y=[+255..+315])
        y_fa = Y_XBEAM_FRONT_AXLE  # +315.0
        plate_solids.append(_make_tri_gusset_xy(
            (x_in, y_fa), (x_tip, y_fa), (x_in, y_fa - g_leg),
            Z_DECK_BOT, gus_t, hole_r=g_hole_r,
        ))

    # --- 4B. Mast Base & Outrigger Vertical Gussets (6 mm S355, centered on Y=-115) ---
    for sgn in (-1.0, +1.0):
        # Mast base lateral gussets on top of rear mast crossbeam (X=+/-[92..162], Z=[450..540])
        plate_solids.append(_make_tri_gusset_xz(
            (sgn * x_spine_out, Z_DECK_TOP),
            (sgn * (x_spine_out + 70.0), Z_DECK_TOP),
            (sgn * x_spine_out, Z_DECK_TOP + 90.0),
            y_spine_c - gus_t / 2.0, gus_t, hole_r=12.0,
        ))
        # Upper outrigger top knee gussets (X=+/-[92..142], Z=[980..1035])
        z_out_top = Z_BRACE_NODE + PROF_UP / 2.0  # 980.0 mm
        plate_solids.append(_make_tri_gusset_xz(
            (sgn * x_spine_out, z_out_top),
            (sgn * (x_spine_out + 50.0), z_out_top),
            (sgn * x_spine_out, z_out_top + 55.0),
            y_spine_c - gus_t / 2.0, gus_t, hole_r=7.0,
        ))

    # --- 4C. Recessed Low-CoG Battery Cradle (5 mm S355, weight-relieved) ---
    # Suspended cleanly between rear axle crossbeam (Y=-315) & rear mast crossbeam (Y=-145)
    # Floor at Z=[390..395] (Battery sits flush at Z=[395..537], X=[-136.5..+136.5], Y=[-313..-148])
    bat_t = 5.0
    bat_x_half = 142.0
    bat_y_rear_lip = -335.0   # 20 mm bolt overlap under front edge of rear axle crossbeam (clears Y=-343..-337 arch web!)
    bat_y_front_lip = -105.0  # 40 mm bolt overlap under rear mast crossbeam (15 mm clear of cup bay!)
    bat_z_bot = BAT_Z_BOT - bat_t  # 390.0 mm

    # Main floor pan extending under both crossbeams
    bat_floor = make_box(-bat_x_half, bat_y_rear_lip, bat_z_bot,
                         2.0 * bat_x_half, bat_y_front_lip - bat_y_rear_lip, bat_t)
    # 5 mm spacer/bolt pads contacting underside (Z=400) of both 50x50 crossbeams
    pad_rear = make_box(-bat_x_half, bat_y_rear_lip, BAT_Z_BOT,
                        2.0 * bat_x_half, (Y_XBEAM_REAR_AXLE + PROF_LOW) - bat_y_rear_lip, bat_t)
    pad_front = make_box(-bat_x_half, Y_XBEAM_MAST, BAT_Z_BOT,
                         2.0 * bat_x_half, bat_y_front_lip - Y_XBEAM_MAST, bat_t)
    cradle = bat_floor.fuse(pad_rear).fuse(pad_front)

    # Weight-relief cutouts in battery floor (6x Ø36 mm circular holes in battery bay)
    for hx in (-85.0, 0.0, +85.0):
        for hy in (-265.0, -196.0):
            cradle = cradle.cut(make_cyl((hx, hy, bat_z_bot - 1.0), (0, 0, 1), 18.0, bat_t + 2.0))

    # Left & Right 5 mm battery retention side walls + side bolt ears to crossbeams
    # X = +/-[137..142] (0.5 mm clear of battery +/-136.5), Y = [-314.5..-145.5] (0.5 mm clear of beams!)
    for sgn in (-1.0, +1.0):
        x_w = 137.0 if sgn > 0 else -142.0
        wall = make_box(x_w, -314.5, BAT_Z_BOT, bat_t, 169.0, 42.0)
        # Weight-relief slot in side wall
        slot = make_box(x_w - 1.0, -270.0, BAT_Z_BOT + 12.0, bat_t + 2.0, 80.0, 18.0)
        wall = wall.cut(slot)
        cradle = cradle.fuse(wall)

        # Side hanger bolt ears against vertical faces of rear axle & mast crossbeams
        x_ear = 142.0 if sgn > 0 else -168.0
        ear_r = make_box(x_ear, -314.5, Z_DECK_BOT + 5.0, 26.0, bat_t, 32.0)
        ear_f = make_box(x_ear, -150.5, Z_DECK_BOT + 5.0, 26.0, bat_t, 32.0)
        cradle = cradle.fuse(ear_r).fuse(ear_f)

    al_tray_solids.append(cradle)

    # --- 4D. Cantilevered Rear IP65 Drive-Box Tray (5 mm Al 5754) + Victron Ear + S355 Under-Gussets ---
    tray_t = 5.0
    # Main tray: X=[-165..+165], Y=[-522..-318], Z=[450..455] (IP65 box sits flush at Z=455!)
    rear_tray = make_box(-165.0, -522.0, Z_DECK_TOP, 330.0, 204.0, tray_t)
    # Victron 275A side ear plate: X=[+165..+252], Y=[-392..-318], Z=[450..455]
    victron_ear = make_box(+165.0, -392.0, Z_DECK_TOP, 87.0, 74.0, tray_t)
    rear_tray = rear_tray.fuse(victron_ear)

    # Weight-relief cutouts in rear IP65 tray (kept away from IP65 corner bolt bosses)
    for hx in (-80.0, 0.0, +80.0):
        for hy in (-465.0, -395.0):
            rear_tray = rear_tray.cut(make_cyl((hx, hy, Z_DECK_TOP - 1.0),
                                               (0, 0, 1), 22.0, tray_t + 2.0))
    al_tray_solids.append(rear_tray)

    # 2 Triangular under-gussets supporting the rear IP65 cantilever (Z=[400..450], Y=[-515..-365])
    for sgn in (-1.0, +1.0):
        x_ug = 145.0 if sgn > 0 else -151.0
        ug = _make_tri_gusset_yz(
            (Y_XBEAM_REAR_AXLE, Z_DECK_BOT),
            (Y_XBEAM_REAR_AXLE, Z_DECK_TOP),
            (-515.0, Z_DECK_TOP),
            x_ug, gus_t, hole_r=11.0,
        )
        plate_solids.append(ug)

    # 2 Rear E-STOP Riser Stanchions (5 mm S355) supporting the 40x40x2 E-STOP grab-bar
    # X=+/-[155..160] (5 mm clear of IP65 +/-150, 15 mm clear of Victron +175), Y=[-442..-398]
    for sgn in (-1.0, +1.0):
        x_st = x_estop_half if sgn > 0 else -(x_estop_half + tray_t)
        stanchion = make_box(x_st, -442.0, BOX_PWR_Z_BOT,
                             tray_t, 44.0, (z_estop_bot + PROF_UP) - BOX_PWR_Z_BOT)
        # Rear base stiffening triangle (Y=[-485..-442], Z=[455..530])
        st_brace = _make_tri_gusset_yz(
            (-442.0, BOX_PWR_Z_BOT),
            (-485.0, BOX_PWR_Z_BOT),
            (-442.0, BOX_PWR_Z_BOT + 75.0),
            x_st, tray_t, hole_r=7.0,
        )
        stanchion = stanchion.fuse(st_brace)
        # Circular weight-relief holes vertically along stanchion web
        for hz in (515.0, 580.0, 645.0):
            stanchion = stanchion.cut(make_cyl((x_st - 1.0, -420.0, hz),
                                               (1, 0, 0), 11.0, tray_t + 2.0))
        plate_solids.append(stanchion)

    # --- 4E. Front IoT & Sensor Deck Plate (5 mm S355, weight-relieved) ---
    # X=[-275..+160], Y=[+160..+402], Z=[450..455]
    # Spans cleanly across BOTH front bay crossbeam (Y=[+135..+185]) & front axle crossbeam (Y=[+315..+365])!
    # Supports Kradex IP67 box flush at Z=455 & Solar Radiation Shield stanchion at (-225, +310).
    front_deck = make_box(-275.0, 160.0, Z_DECK_TOP, 435.0, 242.0, tray_t)
    # Weight-relief cutouts (avoiding Kradex corners and Solar Shield mount at (-225, +310))
    for hx, hy, hr in [
        (-225.0, 215.0, 22.0),
        (-60.0, 225.0, 24.0),
        (+60.0, 225.0, 24.0),
        (-60.0, 305.0, 26.0),
        (+60.0, 305.0, 26.0),
        (0.0, 370.0, 18.0),
    ]:
        front_deck = front_deck.cut(make_cyl((hx, hy, Z_DECK_TOP - 1.0),
                                             (0, 0, 1), hr, tray_t + 2.0))
    al_tray_solids.append(front_deck)

    # --- 4F. 4x Lightweight Wheel-Arch Splash Guards / Mud Flaps (3 mm bent Al 5754) ---
    # Positioned strictly >= 37 mm above Z=360 tire top (at Z=[397..400]) & clear of drop-pods (X<=372, Z<=400)
    fg_t = 3.0
    for y_ax in (Y_REAR, Y_FRONT):
        for sgn in (-1.0, +1.0):
            # Vertical rail mounting flange on outer face of 50x50 rail (X=+/-[350..353], Z=[400..428])
            x_v = X_RAIL_OUT if sgn > 0 else -(X_RAIL_OUT + fg_t)
            flange = make_box(x_v, y_ax - 50.0, Z_DECK_BOT, fg_t, 100.0, 28.0)

            # Horizontal bridge clearing top of bearing drop-pod (X=+/-[350..378], Z=[400..403])
            x_br = X_RAIL_OUT if sgn > 0 else -378.0
            bridge = make_box(x_br, y_ax - 50.0, Z_DECK_BOT, 28.0, 100.0, fg_t)

            # 3 mm vertical step outside drop-pod (X=+/-[375..378], Z=[397..403])
            x_st = 375.0 if sgn > 0 else -378.0
            step = make_box(x_st, y_ax - 50.0, Z_DECK_BOT - fg_t, fg_t, 100.0, 2.0 * fg_t)

            # Inner-tire splash lip (X=+/-[378..448], Y=y_ax+/-100, Z=[397..400] -> 37 mm above Z=360 tire!)
            x_lip = 378.0 if sgn > 0 else -448.0
            lip = make_box(x_lip, y_ax - 100.0, Z_DECK_BOT - fg_t, 70.0, 200.0, fg_t)

            guard = flange.fuse(bridge).fuse(step).fuse(lip)
            al_tray_solids.append(guard)

    plates_shape = Part.makeCompound(plate_solids)
    add_part(
        doc, part_grp,
        "Wezlowki_i_Polki_S355",
        "Wezlowki_Konstrukcyjne_S355_6mm",
        plates_shape,
        color=(0.42, 0.48, 0.54),
        density_kg_m3=7850.0,
    )
    al_shape = Part.makeCompound(al_tray_solids)
    add_part(
        doc, part_grp,
        "Polki_i_Oslony_Al5754",
        "Polki_KoszBaterii_Oslony_Al5754",
        al_shape,
        color=(0.74, 0.77, 0.80),
        density_kg_m3=2670.0,
    )

    # Store cut-list totals on App::Part for BOM & verification scripts
    total_50_m = sum(l for _, l in cutlist_50) / 1000.0
    total_40_m = sum(l for _, l in cutlist_40) / 1000.0
    part_grp.addProperty("App::PropertyFloat", "Steel50x50x3_Meters", "BOM", "Total 50x50x3 cut length [m]")
    part_grp.Steel50x50x3_Meters = round(total_50_m, 4)
    part_grp.addProperty("App::PropertyFloat", "Steel40x40x2_Meters", "BOM", "Total 40x40x2 cut length [m]")
    part_grp.Steel40x40x2_Meters = round(total_40_m, 4)
    part_grp.addProperty("App::PropertyString", "CutListSummary", "BOM", "Detailed tube cut list")
    summary_lines = [f"50x50x3: {total_50_m:.3f} m"] + [f"  - {n}: {l:.1f} mm" for n, l in cutlist_50]
    summary_lines += [f"40x40x2: {total_40_m:.3f} m"] + [f"  - {n}: {l:.1f} mm" for n, l in cutlist_40]
    part_grp.CutListSummary = "\n".join(summary_lines)

    return part_grp


# ------------------------------------------------------------------------------
# Standalone Verification & Clearance Check
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    doc = App.newDocument("Sub01_Test")
    sub01 = build(doc)
    doc.recompute()

    print("=" * 72)
    print("SUBSYSTEM 01 STANDALONE VERIFICATION (Kret Pomiarowy V4)")
    print("=" * 72)

    all_valid = True
    total_mass = 0.0
    sub01_shapes = []

    for obj in sub01.Group:
        shp = obj.Shape
        valid = shp.isValid() and not shp.isNull()
        n_solids = len(shp.Solids)
        solids_valid = all(s.isValid() for s in shp.Solids)
        ok = valid and solids_valid and n_solids > 0
        all_valid = all_valid and ok
        total_mass += obj.MassKg
        sub01_shapes.append((obj.Name, shp))
        bb = shp.BoundBox
        print(f"  {obj.Name:32s} | Solids={n_solids:2d} | Valid={ok!s:5s} | "
              f"Mass={obj.MassKg:6.3f} kg | "
              f"X=[{bb.XMin:6.1f},{bb.XMax:6.1f}] Y=[{bb.YMin:6.1f},{bb.YMax:6.1f}] Z=[{bb.ZMin:6.1f},{bb.ZMax:6.1f}]")

    print("-" * 72)
    print(f"TOTAL SUBSYSTEM 01 MASS : {total_mass:.3f} kg")
    print(f"BOM #53 (50x50x3 S355)  : {sub01.Steel50x50x3_Meters:.4f} m  (limit <= 6.000 m) -> "
          f"{'PASS' if sub01.Steel50x50x3_Meters <= 6.0 else 'FAIL'}")
    print(f"BOM #54 (40x40x2 S355)  : {sub01.Steel40x40x2_Meters:.4f} m  (limit <= 6.000 m) -> "
          f"{'PASS' if sub01.Steel40x40x2_Meters <= 6.0 else 'FAIL'}")
    print("-" * 72)
    print(sub01.CutListSummary)
    print("-" * 72)

    # Check intra-part solid-to-solid overlaps AND inter-part overlaps (0.0 mm^3!)
    print("INTERNAL OVERLAP CHECK (Intra-Part & Inter-Part):")
    internal_ok = True
    for name, shp in sub01_shapes:
        sols = shp.Solids
        max_intra = 0.0
        for i in range(len(sols)):
            for j in range(i + 1, len(sols)):
                v = sols[i].common(sols[j]).Volume
                if v > max_intra:
                    max_intra = v
        status = "PASS" if max_intra < 1e-3 else "FAIL"
        if max_intra >= 1e-3:
            internal_ok = False
        print(f"  [Intra] {name:32s}: max={max_intra:.4f} mm^3 [{status}]")

    for i in range(len(sub01_shapes)):
        for j in range(i + 1, len(sub01_shapes)):
            n1, s1 = sub01_shapes[i]
            n2, s2 = sub01_shapes[j]
            common = s1.common(s2)
            vol = common.Volume if not common.isNull() else 0.0
            status = "PASS" if vol < 1e-3 else "FAIL"
            if vol >= 1e-3:
                internal_ok = False
            print(f"  [Inter] {n1} vs {n2}: {vol:.4f} mm^3 [{status}]")

    # External exclusion zone checks (OCCT exact boolean intersection volume + minimum distance)
    exclusions = {
        "ATV_Tire_RL": make_box(-529.0, -520.0, 0.0, 145.0, 360.0, 360.0),
        "ATV_Tire_RR": make_box(+384.0, -520.0, 0.0, 145.0, 360.0, 360.0),
        "ATV_Tire_FL": make_box(-529.0, +160.0, 0.0, 145.0, 360.0, 360.0),
        "ATV_Tire_FR": make_box(+384.0, +160.0, 0.0, 145.0, 360.0, 360.0),
        "Battery_8S_54Ah": make_box(-136.5, -313.0, 395.0, 273.0, 165.0, 142.0),
        "Metal_IP65_NEKU": make_box(-150.0, -520.0, 455.0, 300.0, 200.0, 250.0),
        "Victron_275A": make_box(+175.0, -390.0, 455.0, 70.0, 70.0, 76.0),
        "Kradex_IoT_Box": make_box(-120.0, +210.0, 455.0, 240.0, 190.0, 105.0),
        "Solar_Shield": make_box(-268.0, +268.0, 465.0, 86.0, 85.0, 110.0),
        "Mast_Rails_Carriage": make_box(-105.0, -95.0, 400.0, 210.0, 150.0, 925.0),
        "Central_Cup_Bay": make_box(-260.0, -90.0, 240.0, 520.0, 222.0, 158.0),
    }

    print("-" * 72)
    print("EXCLUSION ZONE CLEARANCE & OVERLAP CHECK (OCCT Boolean):")
    combined_sub01 = Part.makeCompound([s for _, s in sub01_shapes])
    excl_ok = True
    for ename, eshp in exclusions.items():
        common = combined_sub01.common(eshp)
        vol = common.Volume if not common.isNull() else 0.0
        dist, _, _ = combined_sub01.distToShape(eshp)
        status = "PASS" if vol < 1e-3 else "FAIL"
        if vol >= 1e-3:
            excl_ok = False
        print(f"  {ename:22s} | Overlap={vol:8.4f} mm^3 | MinDist={dist:6.2f} mm | [{status}]")

    print("=" * 72)
    overall = all_valid and internal_ok and excl_ok and (sub01.Steel50x50x3_Meters <= 6.0) and (sub01.Steel40x40x2_Meters <= 6.0)
    print(f"OVERALL VERIFICATION: {'ALL PASS' if overall else 'FAILED'}")
    print("=" * 72)
    if not overall:
        sys.exit(1)
