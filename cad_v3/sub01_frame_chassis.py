"""
Subsystem 01: Elevated Lower Chassis Frame (50x50x3 S355), Tall Upper Body Cage
("Wyzsze nadwozie", 40x40x2 S355), Twin Mast Spine + 45-deg Braces,
6mm S355 Corner Gussets & Mounting Shelves, and Plastic End Caps.

BOM Coverage: #53 (50x50x3 S355), #54 (40x40x2 S355), #55 (5/6mm S355 plates/gussets),
#56 (plastic profile end caps).
"""

import sys
if "/usr/lib/freecad-python3/lib" not in sys.path:
    sys.path.append("/usr/lib/freecad-python3/lib")

import FreeCAD as App
import Part

import params as P


def _make_tri_prism_z(p0, p1, p2, z0, dz):
    """Create a 3D triangular gusset extruded along +Z from z0 to z0+dz."""
    v0 = App.Vector(p0[0], p0[1], z0)
    v1 = App.Vector(p1[0], p1[1], z0)
    v2 = App.Vector(p2[0], p2[1], z0)
    wire = Part.makePolygon([v0, v1, v2, v0])
    face = Part.Face(wire)
    return face.extrude(App.Vector(0, 0, dz))


def _make_tri_prism_y(p0_xz, p1_xz, p2_xz, y0, dy):
    """Create a 3D triangular gusset in the XZ plane extruded along +Y from y0 to y0+dy."""
    v0 = App.Vector(p0_xz[0], y0, p0_xz[1])
    v1 = App.Vector(p1_xz[0], y0, p1_xz[1])
    v2 = App.Vector(p2_xz[0], y0, p2_xz[1])
    wire = Part.makePolygon([v0, v1, v2, v0])
    face = Part.Face(wire)
    return face.extrude(App.Vector(0, dy, 0))


def _make_tri_prism_x(p0_yz, p1_yz, p2_yz, x0, dx):
    """Create a 3D triangular gusset in the YZ plane extruded along +X from x0 to x0+dx."""
    v0 = App.Vector(x0, p0_yz[0], p0_yz[1])
    v1 = App.Vector(x0, p1_yz[0], p1_yz[1])
    v2 = App.Vector(x0, p2_yz[0], p2_yz[1])
    wire = Part.makePolygon([v0, v1, v2, v0])
    face = Part.Face(wire)
    return face.extrude(App.Vector(dx, 0, 0))


def _make_mitered_strut(p1, p2, section, wall, clip_box):
    """
    Create a hollow square structural strut along line p1->p2, extended slightly
    at both ends and cleanly miter-trimmed against clip_box so it sits flush
    against mating faces without protrusion or overlap.
    """
    v1 = App.Vector(*p1)
    v2 = App.Vector(*p2)
    diff = v2 - v1
    d = diff / diff.Length
    ext = section * 1.5
    p1_ext = v1 - d * ext
    p2_ext = v2 + d * ext
    raw = P.make_strut_between(
        (p1_ext.x, p1_ext.y, p1_ext.z),
        (p2_ext.x, p2_ext.y, p2_ext.z),
        section,
        wall=wall,
    )
    return raw.common(clip_box)


def _make_end_cap_y(cx, y_face, cz, outer_w, outer_h, wall, direction):
    """
    Create a plastic profile end cap (flange + recessed inner plug) on an open
    Y-facing tube end. direction = +1 for +Y end, -1 for -Y end.
    """
    flange_t = 4.5 if outer_w >= 48.0 else 4.0
    plug_l = 12.0 if outer_w >= 48.0 else 10.0
    plug_w = outer_w - 2.0 * wall - 0.4
    plug_h = outer_h - 2.0 * wall - 0.4

    if direction > 0:
        flange = P.make_box(cx - outer_w / 2.0, y_face, cz - outer_h / 2.0,
                            outer_w, flange_t, outer_h)
        plug = P.make_box(cx - plug_w / 2.0, y_face - plug_l, cz - plug_h / 2.0,
                          plug_w, plug_l, plug_h)
    else:
        flange = P.make_box(cx - outer_w / 2.0, y_face - flange_t, cz - outer_h / 2.0,
                            outer_w, flange_t, outer_h)
        plug = P.make_box(cx - plug_w / 2.0, y_face, cz - plug_h / 2.0,
                          plug_w, plug_l, plug_h)
    return [flange, plug]


def _make_end_cap_z(cx, cy, z_face, outer_w, outer_d, wall, direction=+1):
    """Create a plastic profile end cap on a Z-facing open tube end."""
    flange_t = 4.0
    plug_l = 10.0
    plug_w = outer_w - 2.0 * wall - 0.4
    plug_d = outer_d - 2.0 * wall - 0.4
    if direction > 0:
        flange = P.make_box(cx - outer_w / 2.0, cy - outer_d / 2.0, z_face,
                            outer_w, outer_d, flange_t)
        plug = P.make_box(cx - plug_w / 2.0, cy - plug_d / 2.0, z_face - plug_l,
                          plug_w, plug_d, plug_l)
    else:
        flange = P.make_box(cx - outer_w / 2.0, cy - outer_d / 2.0, z_face - flange_t,
                            outer_w, outer_d, flange_t)
        plug = P.make_box(cx - plug_w / 2.0, cy - plug_d / 2.0, z_face,
                          plug_w, plug_d, plug_l)
    return [flange, plug]


def _make_end_cap_x(x_face, cy, cz, outer_d, outer_h, wall, direction):
    """Create a plastic profile end cap on an X-facing open tube end."""
    flange_t = 4.0
    plug_l = 10.0
    plug_d = outer_d - 2.0 * wall - 0.4
    plug_h = outer_h - 2.0 * wall - 0.4
    if direction > 0:
        flange = P.make_box(x_face, cy - outer_d / 2.0, cz - outer_h / 2.0,
                            flange_t, outer_d, outer_h)
        plug = P.make_box(x_face - plug_l, cy - plug_d / 2.0, cz - plug_h / 2.0,
                          plug_l, plug_d, plug_h)
    else:
        flange = P.make_box(x_face - flange_t, cy - outer_d / 2.0, cz - outer_h / 2.0,
                            flange_t, outer_d, outer_h)
        plug = P.make_box(x_face, cy - plug_d / 2.0, cz - plug_h / 2.0,
                          plug_l, plug_d, plug_h)
    return [flange, plug]


def _build_lower_frame():
    """
    1. Rama_Dolna_S355_50x50x3:
    Elevated 50x50x3 mm S355 lower chassis frame (Z = 230..280 mm, 230mm belly clearance).
    """
    solids = []
    p = P.PROF_LOW           # 50.0
    w = P.PROF_LOW_WALL      # 3.0
    z_mid = P.Z_FRAME_BOT + p / 2.0  # 255.0
    frame_len = P.Y_FRAME_FRONT - P.Y_FRAME_REAR  # 990.0
    x_rail_c = P.X_FRAME_OUT - p / 2.0            # 275.0
    x_span = 2.0 * P.X_FRAME_IN                   # 500.0 (-250..+250)

    # 2 Main longitudinal side rails along Y: X = [-300..-250] and [+250..+300]
    for sgn in (-1.0, +1.0):
        solids.append(
            P.make_hollow_tube_y(sgn * x_rail_c, P.Y_FRAME_REAR, frame_len, z_mid, p, p, w)
        )

    # 6 Transverse crossbeams spanning cleanly between inner side-rail faces (X = -250..+250)
    crossbeam_y_centers = [
        P.Y_FRAME_REAR + p / 2.0,       # Rear end crossbeam:   Y = -495..-445
        P.Y_XBEAM_REAR_AXLE + p / 2.0,  # Rear axle crossbeam:  Y = -365..-315
        P.Y_XBEAM_MAST_REAR + p / 2.0,  # Mast crossbeam:       Y = -150..-100
        P.Y_XBEAM_BAY_FRONT + p / 2.0,  # Front bay crossbeam:  Y = +140..+190
        P.Y_XBEAM_FRONT_AXLE + p / 2.0, # Front axle crossbeam: Y = +315..+365
        P.Y_FRAME_FRONT - p / 2.0,      # Front end crossbeam:  Y = +445..+495
    ]
    for cy in crossbeam_y_centers:
        solids.append(
            P.make_hollow_tube_x(-P.X_FRAME_IN, x_span, cy, z_mid, p, p, w)
        )

    return Part.makeCompound(solids)


def _build_upper_cage():
    """
    2. Klatka_Gorna_WyzszeNadwozie_40x40x2:
    Tall 40x40x2 mm S355 upper body/chassis cage rising from Z=280 to Z=565 mm.
    """
    solids = []
    u = P.PROF_UP            # 40.0
    w = P.PROF_UP_WALL       # 2.0
    x_post = P.X_CAGE_OUT - u / 2.0    # 270.0 (X = ±[250..290])
    x_in = P.X_CAGE_OUT - u            # 250.0
    x_span = 2.0 * x_in                # 500.0
    cage_len = P.Y_CAGE_FRONT - P.Y_CAGE_REAR  # 990.0
    z_post_bot = P.Z_FRAME_TOP         # 280.0
    z_post_h = P.Z_CAGE_RAIL_BOT - z_post_bot  # 245.0 (Z = 280..525)
    z_top_mid = P.Z_CAGE_RAIL_BOT + u / 2.0    # 545.0 (Z = 525..565)

    # 4 corner posts + 4 mid-chassis bay posts (Z = 280..525)
    post_y_positions = [
        P.Y_CAGE_REAR + u / 2.0,        # -475.0 (rear corner)
        P.Y_XBEAM_MAST_REAR + 25.0,     # -125.0 (mid-rear over mast crossbeam)
        P.Y_XBEAM_BAY_FRONT + 25.0,     # +165.0 (mid-front over front-bay crossbeam)
        P.Y_CAGE_FRONT - u / 2.0,       # +475.0 (front corner)
    ]
    for cy in post_y_positions:
        for sgn in (-1.0, +1.0):
            solids.append(
                P.make_hollow_tube_z(sgn * x_post, cy, z_post_bot, z_post_h, u, u, w)
            )

    # 4 Short side vertical support posts for front IoT shelf rails (Z = 280..390)
    iot_rail_ys = (+260.0, +410.0)
    z_rub_bot = 390.0
    for cy in iot_rail_ys:
        for sgn in (-1.0, +1.0):
            solids.append(
                P.make_hollow_tube_z(sgn * x_post, cy, z_post_bot, z_rub_bot - z_post_bot, u, u, w)
            )

    # Full top perimeter longitudinal rails (Z = 525..565, Y = -495..+495)
    for sgn in (-1.0, +1.0):
        solids.append(
            P.make_hollow_tube_y(sgn * x_post, P.Y_CAGE_REAR, cage_len, z_top_mid, u, u, w)
        )

    # Front top bumper (40x40x2, Z = 525..565, Y = +455..+495, X = -250..+250)
    solids.append(
        P.make_hollow_tube_x(-x_in, x_span, P.Y_CAGE_FRONT - u / 2.0, z_top_mid, u, u, w)
    )

    # Rear top bumper / clearance tie-bar (40x20x2, Z = 545..565, Y = -495..-455, X = -250..+250)
    # Kept 20mm tall flush at Z_CAGE_TOP=565 so it clears the Metal IP65 Box (Z_max=540) by 5mm!
    rear_bar_h = 20.0
    solids.append(
        P.make_hollow_tube_x(
            -x_in, x_span, P.Y_CAGE_REAR + u / 2.0,
            P.Z_CAGE_TOP - rear_bar_h / 2.0, u, rear_bar_h, w
        )
    )

    # Mid-height side protective rub rails (40x40x2, Z = 390..430) along rear & front bays
    # Central bay (Y = -105..+145) stays open for measuring cup & sensor access.
    z_rub_mid = z_rub_bot + u / 2.0  # 410.0
    y_rear_rub_start = P.Y_CAGE_REAR + u          # -455.0
    y_rear_rub_end = (P.Y_XBEAM_MAST_REAR + 25.0) - u / 2.0  # -145.0
    y_front_rub_start = (P.Y_XBEAM_BAY_FRONT + 25.0) + u / 2.0  # +185.0
    y_front_rub_end = P.Y_CAGE_FRONT - u          # +455.0
    for sgn in (-1.0, +1.0):
        solids.append(
            P.make_hollow_tube_y(
                sgn * x_post, y_rear_rub_start, y_rear_rub_end - y_rear_rub_start,
                z_rub_mid, u, u, w
            )
        )
        solids.append(
            P.make_hollow_tube_y(
                sgn * x_post, y_front_rub_start, y_front_rub_end - y_front_rub_start,
                z_rub_mid, u, u, w
            )
        )

    # Rear top cross-brace over battery zone (Y = -270..-230, Z = 525..565)
    # 25mm clear ahead of Metal IP65 Box (Y=-295) and 70mm clear above Battery (Z=455).
    solids.append(
        P.make_hollow_tube_x(-x_in, x_span, -250.0, z_top_mid, u, u, w)
    )

    # Lateral upper tie-braces tying top cage rails directly into twin mast spine columns
    # at Y = -146..-106 (flush behind backplate Y=-106), Z = 525..565:
    # Left: X = [-250 .. -95], Right: X = [+95 .. +250]
    y_mast_c = P.Y_BACKPLATE_BACK - u / 2.0  # -126.0
    x_spine_out = 95.0
    lat_span = x_in - x_spine_out            # 155.0
    solids.append(P.make_hollow_tube_x(-x_in, lat_span, y_mast_c, z_top_mid, u, u, w))
    solids.append(P.make_hollow_tube_x(+x_spine_out, lat_span, y_mast_c, z_top_mid, u, u, w))

    # Front raised IoT shelf support cross-rails (40x40x2, Z = 350..390) at Y=+260 and Y=+410
    # Directly support the 5mm IoT shelf plate (Z=390..395) which holds the IoT box at Z=395.
    z_iot_rail_mid = 370.0  # Z = 350..390
    for cy in iot_rail_ys:
        solids.append(
            P.make_hollow_tube_x(-x_in, x_span, cy, z_iot_rail_mid, u, u, w)
        )

    return Part.makeCompound(solids)


def _build_mast_and_braces():
    """
    3. Maszt_Kolumny_i_Zastrzaly_45deg:
    Twin vertical 40x40x2 mast spine columns (X=±75, Y=-146..-106, Z=280..1130),
    horizontal tie bars (Z=545, Z=940 with side outriggers, Z=1110),
    and 4x 45-deg diagonal mast struts (2 rear + 2 front), miter-trimmed cleanly
    for zero overlap with the mast backplate, linear rails, Z-carriage, or boxes.
    """
    solids = []
    u = P.PROF_UP          # 40.0
    w = P.PROF_UP_WALL     # 2.0
    y_mast_c = P.Y_BACKPLATE_BACK - u / 2.0  # -126.0 (Y = -146..-106)
    y_mast_rear = P.Y_BACKPLATE_BACK - u     # -146.0
    y_mast_front = P.Y_BACKPLATE_BACK        # -106.0
    x_col = 75.0           # Columns occupy X = ±[55..95]
    x_col_in = x_col - u / 2.0               # 55.0
    x_col_out = x_col + u / 2.0              # 95.0
    z_col_bot = P.Z_FRAME_TOP                # 280.0
    z_col_top = P.Z_RAIL_TOP                 # 1130.0

    # Twin vertical mast spine columns
    for sgn in (-1.0, +1.0):
        solids.append(
            P.make_hollow_tube_z(sgn * x_col, y_mast_c, z_col_bot, z_col_top - z_col_bot, u, u, w)
        )

    # Horizontal tie bars between twin spine columns (X = -55..+55, L = 110 mm)
    tie_span = 2.0 * x_col_in  # 110.0
    for z_tie in (545.0, P.Z_BRACE_MAST_TOP, 1110.0):
        solids.append(
            P.make_hollow_tube_x(-x_col_in, tie_span, y_mast_c, z_tie, u, u, w)
        )

    # Lateral brace-node outrigger stubs at Z = 940 (Z=920..960, Y=-146..-106, X=±[95..150])
    # Allows front & rear diagonal struts to meet at a common A-frame node at X=±122,
    # keeping front struts well clear of the moving Z-carriage & TGR15R linear rails (|X|<=95).
    x_outrigger_out = 150.0
    outrigger_len = x_outrigger_out - x_col_out  # 55.0
    solids.append(
        P.make_hollow_tube_x(-x_outrigger_out, outrigger_len, y_mast_c, P.Z_BRACE_MAST_TOP, u, u, w)
    )
    solids.append(
        P.make_hollow_tube_x(+x_col_out, outrigger_len, y_mast_c, P.Z_BRACE_MAST_TOP, u, u, w)
    )

    # 2 Rear 45-deg diagonal mast struts (40x40x2)
    # Miter-trimmed flush on top of upper cage top rail (Z=565), flush with top of outrigger (Z=960),
    # and onto rear face of outrigger (Y=-146).
    z_out_top = P.Z_BRACE_MAST_TOP + u / 2.0  # 960.0
    rear_clip = P.make_box(-P.X_CAGE_OUT, P.Y_CAGE_REAR, P.Z_CAGE_TOP,
                           2.0 * P.X_CAGE_OUT, y_mast_rear - P.Y_CAGE_REAR,
                           z_out_top - P.Z_CAGE_TOP)
    for sgn in (-1.0, +1.0):
        p1 = (sgn * 270.0, -455.0, P.Z_CAGE_TOP)
        p2 = (sgn * 122.0, y_mast_c, P.Z_BRACE_MAST_TOP + 15.0)
        solids.append(_make_mitered_strut(p1, p2, u, w, rear_clip))

    # 2 Front 45-deg diagonal mast struts (40x40x2)
    # Miter-trimmed flush on top of upper cage top rail (Z=565), flush with top of outrigger (Z=960),
    # and onto front face of outrigger (Y=-106).
    # Keeps X_inner > 100 mm at Y=-106 (completely clear of backplate X=±95 & Z-carriage!).
    front_clip = P.make_box(-P.X_CAGE_OUT, y_mast_front, P.Z_CAGE_TOP,
                            2.0 * P.X_CAGE_OUT, P.Y_CAGE_FRONT - y_mast_front,
                            z_out_top - P.Z_CAGE_TOP)
    for sgn in (-1.0, +1.0):
        p1 = (sgn * 270.0, +290.0, P.Z_CAGE_TOP)
        p2 = (sgn * 122.0, y_mast_c, P.Z_BRACE_MAST_TOP + 15.0)
        solids.append(_make_mitered_strut(p1, p2, u, w, front_clip))

    return Part.makeCompound(solids)


def _build_gussets_and_shelves():
    """
    4. Wezlowki_i_Polki_S355_6mm:
    - 6mm S355 triangular corner gussets (lower frame, mast base, upper cage corners) — BOM #55
    - 6mm S355 lower battery floor plate + longitudinal support stringers
    - 5mm S355 rear drive-box mounting tray + 5mm standoff rails (box sits at Z=290)
    - 5mm S355 front IoT mounting shelf (sits on Z=350..390 rails, box sits at Z=395)
    """
    solids = []
    t_gus = 6.0

    # --- A. Lower Frame Horizontal Corner Gussets (Z = 230..236, flush with bottom) ---
    # 4 outer corners (80x80x6 mm)
    g_out = 80.0
    x_in = P.X_FRAME_IN  # 250.0
    y_rear_in = P.Y_FRAME_REAR + P.PROF_LOW    # -445.0
    y_front_in = P.Y_FRAME_FRONT - P.PROF_LOW  # +445.0
    for sx in (-1.0, +1.0):
        # Rear outer corners
        solids.append(_make_tri_prism_z(
            (sx * x_in, y_rear_in),
            (sx * (x_in - g_out), y_rear_in),
            (sx * x_in, y_rear_in + g_out),
            P.Z_FRAME_BOT, t_gus
        ))
        # Front outer corners
        solids.append(_make_tri_prism_z(
            (sx * x_in, y_front_in),
            (sx * (x_in - g_out), y_front_in),
            (sx * x_in, y_front_in - g_out),
            P.Z_FRAME_BOT, t_gus
        ))

    # 4 central-bay crossbeam gussets (70x70x6 mm, strictly OUTSIDE the open central bay!)
    g_bay = 70.0
    y_mast_rear = P.Y_XBEAM_MAST_REAR               # -150.0 (pointing -Y)
    y_bay_front_out = P.Y_XBEAM_BAY_FRONT + P.PROF_LOW  # +190.0 (pointing +Y)
    for sx in (-1.0, +1.0):
        solids.append(_make_tri_prism_z(
            (sx * x_in, y_mast_rear),
            (sx * (x_in - g_bay), y_mast_rear),
            (sx * x_in, y_mast_rear - g_bay),
            P.Z_FRAME_BOT, t_gus
        ))
        solids.append(_make_tri_prism_z(
            (sx * x_in, y_bay_front_out),
            (sx * (x_in - g_bay), y_bay_front_out),
            (sx * x_in, y_bay_front_out + g_bay),
            P.Z_FRAME_BOT, t_gus
        ))

    # --- B. Mast Base & Outrigger Vertical Gussets (6mm S355, XZ plane at Y=-129..-123) ---
    g_mast = 80.0
    x_spine_out = 95.0
    y_mast_c = P.Y_BACKPLATE_BACK - P.PROF_UP / 2.0  # -126.0
    for sx in (-1.0, +1.0):
        # Mast base corner gussets (80x80x6 mm, Z=280..360)
        solids.append(_make_tri_prism_y(
            (sx * x_spine_out, P.Z_FRAME_TOP),
            (sx * (x_spine_out + g_mast), P.Z_FRAME_TOP),
            (sx * x_spine_out, P.Z_FRAME_TOP + g_mast),
            y_mast_c - t_gus / 2.0, t_gus
        ))
        # Upper brace-node outrigger support gussets (55x55x6 mm, Z=865..920 under outriggers)
        z_out_bot = P.Z_BRACE_MAST_TOP - P.PROF_UP / 2.0  # 920.0
        solids.append(_make_tri_prism_y(
            (sx * x_spine_out, z_out_bot),
            (sx * 150.0, z_out_bot),
            (sx * x_spine_out, z_out_bot - 55.0),
            y_mast_c - t_gus / 2.0, t_gus
        ))

    # --- C. Upper Cage Top Corner Gussets (60x60x6 mm, YZ plane at X=±270) ---
    g_up = 60.0
    x_post = P.X_CAGE_OUT - P.PROF_UP / 2.0  # 270.0
    y_rear_post_in = P.Y_CAGE_REAR + P.PROF_UP    # -455.0
    y_front_post_in = P.Y_CAGE_FRONT - P.PROF_UP  # +455.0
    for sx in (-1.0, +1.0):
        # Rear upper corners
        solids.append(_make_tri_prism_x(
            (y_rear_post_in, P.Z_CAGE_RAIL_BOT),
            (y_rear_post_in + g_up, P.Z_CAGE_RAIL_BOT),
            (y_rear_post_in, P.Z_CAGE_RAIL_BOT - g_up),
            sx * x_post - t_gus / 2.0, t_gus
        ))
        # Front upper corners
        solids.append(_make_tri_prism_x(
            (y_front_post_in, P.Z_CAGE_RAIL_BOT),
            (y_front_post_in - g_up, P.Z_CAGE_RAIL_BOT),
            (y_front_post_in, P.Z_CAGE_RAIL_BOT - g_up),
            sx * x_post - t_gus / 2.0, t_gus
        ))

    # --- D. 6mm S355 Lower Battery Floor Plate + Longitudinal Support Stringers ---
    # Plate: X = -110..+110, Y = -290..-150, Z = 274..280 (flush at Z=280 for Battery)
    solids.append(P.make_box(-110.0, -290.0, 274.0, 220.0, 140.0, 6.0))
    # 2 longitudinal support stringers (20x24 mm) connecting rear axle crossbeam (Y=-315)
    # to mast crossbeam (Y=-150) directly under the battery plate edges (Z=250..274)
    y_raxle_front = P.Y_XBEAM_REAR_AXLE + P.PROF_LOW  # -315.0
    stringer_len = P.Y_XBEAM_MAST_REAR - y_raxle_front  # 165.0
    for x0 in (-110.0, +90.0):
        solids.append(P.make_box(x0, y_raxle_front, 250.0, 20.0, stringer_len, 24.0))

    # --- E. 5mm S355 Rear Drive-Box Mounting Tray + 5mm Standoff Rails ---
    # Top tray plate: X = -160..+160, Y = -492..-292, Z = 285..290 (IP65 box sits at Z=290)
    solids.append(P.make_box(-160.0, -492.0, 285.0, 320.0, 200.0, 5.0))
    # 3 standoff spacer rails (Z = 280..285) transferring load to rear crossbeams
    for x0, w_rail in ((-155.0, 25.0), (-12.5, 25.0), (+130.0, 25.0)):
        solids.append(P.make_box(x0, -492.0, 280.0, w_rail, 200.0, 5.0))

    # --- F. 5mm S355 Front IoT Mounting Shelf ---
    # Shelf plate: X = -145..+145, Y = +235..+435, Z = 390..395 (rests on Z=350..390 rails,
    # supports Plastic IP67 IoT Box cleanly at Z=395)
    solids.append(P.make_box(-145.0, +235.0, 390.0, 290.0, 200.0, 5.0))

    return Part.makeCompound(solids)


def _build_end_caps():
    """
    BOM #56: Dark charcoal plastic end caps on all exposed open profile ends.
    """
    solids = []

    # 4 ends on lower 50x50x3 longitudinal side rails
    p = P.PROF_LOW
    wp = P.PROF_LOW_WALL
    x_low = P.X_FRAME_OUT - p / 2.0  # 275.0
    z_low = P.Z_FRAME_BOT + p / 2.0  # 255.0
    for sx in (-1.0, +1.0):
        solids.extend(_make_end_cap_y(sx * x_low, P.Y_FRAME_REAR, z_low, p, p, wp, -1))
        solids.extend(_make_end_cap_y(sx * x_low, P.Y_FRAME_FRONT, z_low, p, p, wp, +1))

    # 4 ends on upper cage 40x40x2 longitudinal top rails
    u = P.PROF_UP
    wu = P.PROF_UP_WALL
    x_up = P.X_CAGE_OUT - u / 2.0          # 270.0
    z_up = P.Z_CAGE_RAIL_BOT + u / 2.0     # 545.0
    for sx in (-1.0, +1.0):
        solids.extend(_make_end_cap_y(sx * x_up, P.Y_CAGE_REAR, z_up, u, u, wu, -1))
        solids.extend(_make_end_cap_y(sx * x_up, P.Y_CAGE_FRONT, z_up, u, u, wu, +1))

    # 2 top ends on twin vertical mast spine columns (Z = 1130)
    y_mast_c = P.Y_BACKPLATE_BACK - u / 2.0  # -126.0
    for sx in (-1.0, +1.0):
        solids.extend(_make_end_cap_z(sx * 75.0, y_mast_c, P.Z_RAIL_TOP, u, u, wu, +1))

    # 2 outer ends on upper mast brace-node outriggers (X = ±150, Z = 940)
    for sx in (-1.0, +1.0):
        solids.extend(_make_end_cap_x(sx * 150.0, y_mast_c, P.Z_BRACE_MAST_TOP, u, u, wu, int(sx)))

    return Part.makeCompound(solids)


def build(doc):
    """Build Subsystem 01 (Frame, Tall Upper Cage, Mast Spine & Braces, Gussets & Shelves, End Caps)."""
    grp = doc.addObject("App::Part", "Sub01_Frame_TallChassis_S355")
    grp.Label = "01_Frame_S355_50x50x3_TallCage_40x40x2"

    P.add_part(
        doc, grp,
        "Rama_Dolna_S355_50x50x3",
        "Rama_Dolna_S355_50x50x3",
        _build_lower_frame(),
        color=(0.18, 0.38, 0.56),
    )

    P.add_part(
        doc, grp,
        "Zaslepki_Profili_Ramy",
        "Zaslepki_Profili_Ramy",
        _build_end_caps(),
        color=(0.15, 0.15, 0.17),
    )

    P.add_part(
        doc, grp,
        "Klatka_Gorna_WyzszeNadwozie_40x40x2",
        "Klatka_Gorna_WyzszeNadwozie_40x40x2",
        _build_upper_cage(),
        color=(0.22, 0.46, 0.66),
    )

    P.add_part(
        doc, grp,
        "Maszt_Kolumny_i_Zastrzaly_45deg",
        "Maszt_Kolumny_i_Zastrzaly_45deg",
        _build_mast_and_braces(),
        color=(0.15, 0.34, 0.52),
    )

    P.add_part(
        doc, grp,
        "Wezlowki_i_Polki_S355_6mm",
        "Wezlowki_i_Polki_S355_6mm",
        _build_gussets_and_shelves(),
        color=(0.42, 0.48, 0.54),
    )

    return grp


if __name__ == "__main__":
    import sys
    if "/usr/lib/freecad-python3/lib" not in sys.path:
        sys.path.append("/usr/lib/freecad-python3/lib")
    doc = App.newDocument("Test_Sub01")
    part = build(doc)
    doc.recompute()
    for obj in part.Group:
        bb = obj.Shape.BoundBox
        print(
            f"{obj.Name:38s} valid={obj.Shape.isValid()} "
            f"solids={len(obj.Shape.Solids):2d} "
            f"X=[{bb.XMin:6.1f},{bb.XMax:6.1f}] "
            f"Y=[{bb.YMin:6.1f},{bb.YMax:6.1f}] "
            f"Z=[{bb.ZMin:6.1f},{bb.ZMax:6.1f}]"
        )
