"""
Subsystem 03: Z-Axis Probe Mast (TR20x4 Trapezoidal Leadscrew + Dual TGR15R Rails + Bellows)
+ Stainless 60x40x2 Soil Probe & Hardox/304 Cutting Tip
+ Coaxial Plunger Drive (TR8x2 Trapezoidal Leadscrew + Brass Nut + Dual KFL08 + NEMA 17 + POM-C & Nylon Brush)

Kret Pomiarowy V3 Redesign.
All coordinates adhere strictly to cad_v3/params.py master layout contract.
"""

import math
import sys

if "/usr/lib/freecad-python3/lib" not in sys.path:
    sys.path.append("/usr/lib/freecad-python3/lib")

import FreeCAD as App
import Part

try:
    from cad_v3 import params as P
except ImportError:
    import params as P


# ==============================================================================
# HELPER GEOMETRY BUILDERS (OCCT-CLEAN & FAST)
# ==============================================================================

def _make_bellows_section(cx, y_back, z_bot, z_top, w_x=36.0, d_y=24.0, wall=2.2, pleat_pitch=18.0):
    """
    Create a realistic pleated accordion bellows cover shrouding a TGR15R rail.
    Wraps around X=[cx-w_x/2 .. cx+w_x/2], Y=[y_back .. y_back+d_y], Z=[z_bot .. z_top],
    with a U-channel rear recess so it sits cleanly over the rail on the backplate.
    """
    total_h = z_top - z_bot
    if total_h <= 6.0:
        return P.make_box(cx - w_x / 2.0, y_back, z_bot, w_x, d_y, total_h)

    end_h = 3.0
    solids = []

    # Bottom and top mounting end-frames
    for z_f in (z_bot, z_top - end_h):
        outer = P.make_box(cx - w_x / 2.0, y_back, z_f, w_x, d_y, end_h)
        cut = P.make_box(cx - 10.0, y_back - 1.0, z_f - 0.5, 20.0, 17.0, end_h + 1.0)
        solids.append(outer.cut(cut))

    # Pleated accordion body
    z_start = z_bot + end_h
    body_h = total_h - 2.0 * end_h
    n_pleats = max(3, int(round(body_h / pleat_pitch)))
    p_h = body_h / float(n_pleats)
    w_in = w_x - 6.0
    d_in = d_y - 4.5

    for i in range(n_pleats):
        z0 = z_start + i * p_h
        z_mid = z0 + p_h * 0.5
        z1 = z0 + p_h

        # Lower wedge (valley -> crest) via loft of 2 rectangular wires
        w_bot = Part.makePolygon([
            App.Vector(cx - w_in / 2.0, y_back, z0),
            App.Vector(cx + w_in / 2.0, y_back, z0),
            App.Vector(cx + w_in / 2.0, y_back + d_in, z0),
            App.Vector(cx - w_in / 2.0, y_back + d_in, z0),
            App.Vector(cx - w_in / 2.0, y_back, z0),
        ])
        w_mid = Part.makePolygon([
            App.Vector(cx - w_x / 2.0, y_back, z_mid),
            App.Vector(cx + w_x / 2.0, y_back, z_mid),
            App.Vector(cx + w_x / 2.0, y_back + d_y, z_mid),
            App.Vector(cx - w_x / 2.0, y_back + d_y, z_mid),
            App.Vector(cx - w_x / 2.0, y_back, z_mid),
        ])
        w_top = Part.makePolygon([
            App.Vector(cx - w_in / 2.0, y_back, z1),
            App.Vector(cx + w_in / 2.0, y_back, z1),
            App.Vector(cx + w_in / 2.0, y_back + d_in, z1),
            App.Vector(cx - w_in / 2.0, y_back + d_in, z1),
            App.Vector(cx - w_in / 2.0, y_back, z1),
        ])
        s_lo = Part.makeLoft([w_bot, w_mid], True, True)
        s_hi = Part.makeLoft([w_mid, w_top], True, True)
        solids.append(s_lo)
        solids.append(s_hi)

    # Subtract a single clean rail channel across the pleated body for authenticity
    rail_cut = P.make_box(cx - 9.0, y_back - 1.0, z_bot + 1.0, 18.0, 16.5, total_h - 2.0)
    comp = Part.makeCompound([s.cut(rail_cut) for s in solids])
    return comp


def _make_tgr15r_rail(cx, y_back, z_bot, length):
    """TGR15R 15x15mm linear rail with Gothic-arch side raceway grooves & M4 mounting counterbores."""
    rail = P.make_box(cx - 7.5, y_back, z_bot, 15.0, 15.0, length)
    # Raceway grooves on both +/-X sides (typical HIWIN HGR15/TGR15 profile)
    g_left = P.make_box(cx - 8.5, y_back + 6.0, z_bot - 1.0, 3.0, 4.5, length + 2.0)
    g_right = P.make_box(cx + 5.5, y_back + 6.0, z_bot - 1.0, 3.0, 4.5, length + 2.0)
    rail = rail.cut(g_left).cut(g_right)

    # Periodic M4 counterbored mounting holes every 60mm along Z
    holes = []
    z = z_bot + 25.0
    while z <= z_bot + length - 20.0:
        holes.append(P.make_cyl((cx, y_back + 10.5, z), (0, 1, 0), 3.75, 6.0))
        holes.append(P.make_cyl((cx, y_back - 1.0, z), (0, 1, 0), 2.25, 13.0))
        z += 60.0
    if holes:
        rail = rail.cut(Part.makeCompound(holes))
    return rail


def _make_tgh15ca_carriage(cx, y_face, z_center):
    """
    TGH15CA-Z0 carriage block: 34mm(X) x 23.7mm(Y) x 61.4mm(Z), front face at y_face (-72mm).
    Wraps cleanly over the 15x15 TGR15R rail with end-seal caps and 4x M4 mounting bosses.
    """
    w_x = 34.0
    h_y = 23.7
    l_z = 61.4
    y0 = y_face - h_y
    z0 = z_center - l_z / 2.0

    # Main steel block (central 49.4mm) + slightly narrower wiper end-caps (6mm each end)
    body = P.make_box(cx - w_x / 2.0, y0, z_center - 24.7, w_x, h_y, 49.4)
    cap_lo = P.make_box(cx - 16.0, y0 + 1.0, z0, 32.0, h_y - 2.0, 6.0)
    cap_hi = P.make_box(cx - 16.0, y0 + 1.0, z0 + l_z - 6.0, 32.0, h_y - 2.0, 6.0)
    car = body.fuse(cap_lo).fuse(cap_hi)

    # Rear rail-clearance channel (wraps over 15x15 rail at Y=-100..-85)
    channel = P.make_box(cx - 8.2, y0 - 1.0, z0 - 1.0, 16.4, 12.2, l_z + 2.0)
    car = car.cut(channel)

    # 4x M4 tapped holes on front mounting face (26 x 26mm pattern)
    holes = []
    for sx in (-13.0, 13.0):
        for sz in (-13.0, 13.0):
            holes.append(P.make_cyl((cx + sx, y_face - 6.0, z_center + sz), (0, 1, 0), 2.0, 7.0))
    car = car.cut(Part.makeCompound(holes))
    return car


def _make_bk_bf_block(cx, y_base, z_bot, thickness, bore_d, is_bk=True):
    """
    Authentic BK12 / BF12 ballscrew/leadscrew support block:
    Width 60mm (X), Height 43mm (Y), Bore center at h=25mm from y_base, Thickness 25mm (BK12) / 20mm (BF12).
    """
    base = P.make_box(cx - 30.0, y_base, z_bot, 60.0, 13.0, thickness)
    boss = P.make_box(cx - 18.0, y_base + 13.0, z_bot, 36.0, 30.0, thickness)
    blk = base.fuse(boss)

    # Central bearing bore + recessed seal bore
    y_axis = y_base + 25.0
    bore = P.make_cyl((cx, y_axis, z_bot - 1.0), (0, 0, 1), bore_d / 2.0, thickness + 2.0)
    blk = blk.cut(bore)

    # Mounting bolt holes through the side ears (X = +/-23mm, along Y)
    bolts = []
    for sx in (-23.0, 23.0):
        bolts.append(P.make_cyl((cx + sx, y_base - 1.0, z_bot + thickness / 2.0), (0, 1, 0), 2.75, 16.0))
        bolts.append(P.make_cyl((cx + sx, y_base + 8.0, z_bot + thickness / 2.0), (0, 1, 0), 4.75, 7.0))
    blk = blk.cut(Part.makeCompound(bolts))

    parts = [blk]
    if is_bk:
        # Top retaining seal cover + M12x1 slotted locknut (OD=20, H=8mm)
        z_top = z_bot + thickness
        collar = P.make_cyl((cx, y_axis, z_top), (0, 0, 1), 13.5, 3.0).cut(
            P.make_cyl((cx, y_axis, z_top - 0.5), (0, 0, 1), bore_d / 2.0, 4.0)
        )
        locknut = P.make_cyl((cx, y_axis, z_top + 3.0), (0, 0, 1), 10.0, 7.0).cut(
            P.make_cyl((cx, y_axis, z_top + 2.5), (0, 0, 1), bore_d / 2.0, 8.0)
        )
        # 4 radial spanner slots on locknut
        for ang_deg in (0, 90):
            rad = math.radians(ang_deg)
            slot = P.make_centered_box(cx, y_axis, z_top + 6.5, 22.0, 2.5, 8.0)
            if ang_deg != 0:
                slot.rotate(App.Vector(cx, y_axis, z_top + 6.5), App.Vector(0, 0, 1), ang_deg)
            # Only cut outer rim (keep inner core)
            outer_ring = P.make_cyl((cx, y_axis, z_top + 2.5), (0, 0, 1), 11.5, 8.0).cut(
                P.make_cyl((cx, y_axis, z_top + 2.0), (0, 0, 1), 8.2, 9.0)
            )
            locknut = locknut.cut(slot.common(outer_ring))
        parts.extend([collar, locknut])
    else:
        # BF12 bearing face ring
        ring = P.make_cyl((cx, y_axis, z_bot + thickness), (0, 0, 1), 12.0, 1.5).cut(
            P.make_cyl((cx, y_axis, z_bot + thickness - 0.5), (0, 0, 1), bore_d / 2.0, 2.5)
        )
        parts.append(ring)

    return Part.makeCompound(parts)


def _make_jaw_coupling(cx, cy, z_bot, od=20.0, length=30.0, bore_bot=10.0, bore_top=8.0):
    """
    Create JM20C jaw coupling as two shapes: (aluminum_hubs_shape, red_spider_shape).
    """
    r = od / 2.0
    hub_h = length * 0.38
    spider_h = length - 2.0 * hub_h
    z_mid0 = z_bot + hub_h
    z_mid1 = z_bot + length - hub_h

    # Bottom hub with bore and clamp slit
    h_bot = P.make_cyl((cx, cy, z_bot), (0, 0, 1), r, hub_h).cut(
        P.make_cyl((cx, cy, z_bot - 0.5), (0, 0, 1), bore_bot / 2.0, hub_h + 1.0)
    )
    slit_b = P.make_box(cx - 0.8, cy, z_bot - 0.5, 1.6, r + 1.0, hub_h + 1.0)
    h_bot = h_bot.cut(slit_b)

    # Top hub with bore and clamp slit
    h_top = P.make_cyl((cx, cy, z_mid1), (0, 0, 1), r, hub_h).cut(
        P.make_cyl((cx, cy, z_mid1 - 0.5), (0, 0, 1), bore_top / 2.0, hub_h + 1.0)
    )
    slit_t = P.make_box(cx - 0.8, cy - r - 1.0, z_mid1 - 0.5, 1.6, r + 1.0, hub_h + 1.0)
    h_top = h_top.cut(slit_t)

    # Interlocking jaw teeth (3 per hub)
    teeth = []
    for k in range(3):
        ang = math.radians(k * 120.0)
        tx = cx + (r * 0.72) * math.cos(ang)
        ty = cy + (r * 0.72) * math.sin(ang)
        teeth.append(P.make_cyl((tx, ty, z_mid0), (0, 0, 1), r * 0.24, spider_h * 0.85))
        ang2 = math.radians(k * 120.0 + 60.0)
        tx2 = cx + (r * 0.72) * math.cos(ang2)
        ty2 = cy + (r * 0.72) * math.sin(ang2)
        teeth.append(P.make_cyl((tx2, ty2, z_mid0 + spider_h * 0.15), (0, 0, 1), r * 0.24, spider_h * 0.85))

    hubs = Part.makeCompound([h_bot, h_top] + teeth)

    # Red elastomer spider ring
    spider = P.make_cyl((cx, cy, z_mid0 + 0.3), (0, 0, 1), r - 0.3, spider_h - 0.6).cut(
        P.make_cyl((cx, cy, z_mid0), (0, 0, 1), min(bore_bot, bore_top) * 0.45, spider_h)
    )
    return hubs, spider


def _make_stepper_motor(cx, cy, z_mount, size_xy, body_len, pilot_d, shaft_d, shaft_len, bolt_pcd):
    """
    Create a detailed NEMA stepper motor sitting on z_mount (body extends +Z, shaft extends -Z).
    """
    parts = []
    # Main body
    body = P.make_box(cx - size_xy / 2.0, cy - size_xy / 2.0, z_mount, size_xy, size_xy, body_len)
    # Corner mounting ears relief (chamfered middle lamination section)
    flange_h = 6.0 if size_xy >= 50.0 else 5.0
    endcap_h = 10.0 if size_xy >= 50.0 else 8.0
    # Add 4 subtle corner cutouts in the central lamination stack to give real NEMA silhouette
    r_cut = 4.5 if size_xy >= 50.0 else 3.2
    stack_h = body_len - flange_h - endcap_h
    if stack_h > 4.0:
        cuts = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                px = cx + sx * (size_xy / 2.0)
                py = cy + sy * (size_xy / 2.0)
                cuts.append(P.make_cyl((px, py, z_mount + flange_h), (0, 0, 1), r_cut, stack_h))
        body = body.cut(Part.makeCompound(cuts))
    parts.append(body)

    # Front pilot spigot (extending -Z)
    spigot = P.make_cyl((cx, cy, z_mount - 2.0), (0, 0, 1), pilot_d / 2.0, 2.0)
    parts.append(spigot)

    # Output shaft (extending -Z into coupling)
    shaft = P.make_cyl((cx, cy, z_mount - shaft_len), (0, 0, 1), shaft_d / 2.0, shaft_len)
    parts.append(shaft)

    # 4 mounting bolt heads on top of flange
    half_b = bolt_pcd / 2.0
    bolt_r = 3.5 if size_xy >= 50.0 else 2.5
    for sx in (-half_b, half_b):
        for sy in (-half_b, half_b):
            parts.append(P.make_cyl((cx + sx, cy + sy, z_mount + flange_h), (0, 0, 1), bolt_r, 3.0))

    return Part.makeCompound(parts)


def _make_kfl08_bearing(cx, cy, z_bot, align_y=True):
    """
    Authentic KFL08 oval/rhombic flanged pillow-block bearing:
    48mm long x 27mm wide x 13mm thick, Ø8 bore, 37mm mounting bolt center-to-center.
    """
    thick = 13.0
    flange_h = 6.0
    # Build centered along Y (length 48 in Y, width 27 in X)
    center_boss = P.make_cyl((cx, cy, z_bot), (0, 0, 1), 13.5, thick)
    ear_1 = P.make_cyl((cx, cy - 18.5, z_bot), (0, 0, 1), 5.5, flange_h)
    ear_2 = P.make_cyl((cx, cy + 18.5, z_bot), (0, 0, 1), 5.5, flange_h)
    # Tapered web connecting center boss to both bolt ears (clean diamond polygon)
    poly = Part.makePolygon([
        App.Vector(cx - 11.5, cy, z_bot),
        App.Vector(cx - 5.2, cy + 18.5, z_bot),
        App.Vector(cx + 5.2, cy + 18.5, z_bot),
        App.Vector(cx + 11.5, cy, z_bot),
        App.Vector(cx + 5.2, cy - 18.5, z_bot),
        App.Vector(cx - 5.2, cy - 18.5, z_bot),
        App.Vector(cx - 11.5, cy, z_bot),
    ])
    web = Part.Face(poly).extrude(App.Vector(0, 0, flange_h))
    housing = center_boss.fuse(ear_1).fuse(ear_2).fuse(web)

    # Inner spherical bearing collar (protrudes slightly at top)
    collar = P.make_cyl((cx, cy, z_bot), (0, 0, 1), 7.5, thick + 2.0)
    housing = housing.fuse(collar)

    # Cut Ø8 central bore + 2x M5 mounting bolt holes
    bore = P.make_cyl((cx, cy, z_bot - 1.0), (0, 0, 1), 4.0, thick + 4.0)
    h1 = P.make_cyl((cx, cy - 18.5, z_bot - 1.0), (0, 0, 1), 2.6, flange_h + 2.0)
    h2 = P.make_cyl((cx, cy + 18.5, z_bot - 1.0), (0, 0, 1), 2.6, flange_h + 2.0)
    housing = housing.cut(bore).cut(h1).cut(h2)

    if not align_y:
        housing.rotate(App.Vector(cx, cy, z_bot), App.Vector(0, 0, 1), 90.0)
    return housing


def _make_lj12a3_sensor(x_tip, cy, cz, length=55.0):
    """
    LJ12A3-4-Z/BX M12 inductive proximity switch pointing in -X, sensing face at x_tip.
    Body extends along +X from x_tip to x_tip + length.
    """
    parts = []
    # Sensing tip (5mm plastic face)
    parts.append(P.make_cyl((x_tip, cy, cz), (1, 0, 0), 5.6, 5.0))
    # Threaded M12 barrel
    parts.append(P.make_cyl((x_tip + 5.0, cy, cz), (1, 0, 0), 6.0, length - 12.0))
    # Dual M12 hex locknuts (approximated cleanly as 17mm AF hexagonal prisms)
    for x_nut in (x_tip + 14.0, x_tip + 22.0):
        pts = []
        for k in range(7):
            a = math.radians(k * 60.0)
            pts.append(App.Vector(x_nut, cy + 9.8 * math.cos(a), cz + 9.8 * math.sin(a)))
        nut = Part.Face(Part.makePolygon(pts)).extrude(App.Vector(4.0, 0, 0))
        parts.append(nut)
    # Rear cable strain relief
    parts.append(P.make_cyl((x_tip + length - 7.0, cy, cz), (1, 0, 0), 4.2, 7.0))
    return Part.makeCompound(parts)


# ==============================================================================
# MAIN BUILDER
# ==============================================================================

def build(doc):
    """Build Subsystem 03 and attach all Part::Feature solids to the App::Part."""
    grp = doc.addObject("App::Part", "Sub03_ProbeMast_TR20x4_Plunger_TR8x2")
    grp.Label = "03_ProbeMast_TR20x4_TGR15R_60x40_Plunger_TR8x2"

    # ==========================================================================
    # PART A: Z-AXIS MAST STRUCTURE, LINEAR RAILS & BELLOWS
    # ==========================================================================

    # 1. Plyta_Tylna_Masztu_S355_6mm
    # Main 6mm plate: X=[-95..+95], Y=[-106..-100], Z=[280..1165] (sits cleanly ON TOP of 50x50x3 crossbeam Z=230..280!)
    backplate = P.make_box(
        -P.BACKPLATE_W / 2.0,
        P.Y_BACKPLATE_BACK,
        P.Z_FRAME_TOP,
        P.BACKPLATE_W,
        P.Y_BACKPLATE_FRONT - P.Y_BACKPLATE_BACK,
        P.Z_BACKPLATE_TOP - P.Z_FRAME_TOP,
    )
    # Lower 6mm front lap-plate bolting cleanly onto +Y face of the 50x50x3 crossbeam (Y=[-100..-94], Z=[230..280])
    bot_lap = P.make_box(
        -P.BACKPLATE_W / 2.0,
        P.Y_BACKPLATE_FRONT,
        P.Z_BACKPLATE_BOT,
        P.BACKPLATE_W,
        6.0,
        P.Z_FRAME_TOP - P.Z_BACKPLATE_BOT,
    )
    backplate = backplate.fuse(bot_lap)

    # Upper NEMA 23 motor pedestal bracket: Y=[-100..-35], Z=[1155..1165], X=[-46..+46]
    # (Fits inside bellows X=+/-50 while giving full support for 57x57 NEMA 23 at Y=-103.5..-46.5)
    pedestal_top = P.make_box(-46.0, P.Y_BACKPLATE_FRONT, 1155.0, 92.0, 65.0, 10.0)
    # Pilot bore cutout for NEMA 23 Ø38.1 spigot & JM20C coupling access
    pedestal_top = pedestal_top.cut(
        P.make_cyl((0.0, P.Y_TR20_AXIS, 1154.0), (0, 0, 1), 19.2, 12.0)
    )
    # 2 side triangular/trapezoidal gussets under pedestal (X=-46..-40 and X=+40..+46, Z=1105..1155)
    gussets = []
    for gx in (-46.0, 40.0):
        g_poly = Part.makePolygon([
            App.Vector(gx, P.Y_BACKPLATE_FRONT, 1155.0),
            App.Vector(gx, -38.0, 1155.0),
            App.Vector(gx, -38.0, 1143.0),
            App.Vector(gx, P.Y_BACKPLATE_FRONT, 1105.0),
            App.Vector(gx, P.Y_BACKPLATE_FRONT, 1155.0),
        ])
        gussets.append(Part.Face(g_poly).extrude(App.Vector(6.0, 0, 0)))

    # Bottom reinforcement flange at Z=[230..280] supporting TGR15R rails & BF12 block
    # Top shelf Z=[272..280], Y=[-100..-55], X=[-95..+95]
    bot_shelf = P.make_box(-P.BACKPLATE_W / 2.0, P.Y_BACKPLATE_FRONT, 272.0, P.BACKPLATE_W, 45.0, 8.0)
    # Bottom flange lip Z=[230..238], Y=[-100..-68], X=[-95..+95]
    bot_lip = P.make_box(-P.BACKPLATE_W / 2.0, P.Y_BACKPLATE_FRONT, P.Z_BACKPLATE_BOT, P.BACKPLATE_W, 32.0, 8.0)
    # 4 vertical stiffening webs between Z=238..272
    bot_ribs = []
    for rx in (-95.0, -38.0, 32.0, 89.0):
        r_poly = Part.makePolygon([
            App.Vector(rx, P.Y_BACKPLATE_FRONT, 272.0),
            App.Vector(rx, -57.0, 272.0),
            App.Vector(rx, -68.0, 238.0),
            App.Vector(rx, P.Y_BACKPLATE_FRONT, 238.0),
            App.Vector(rx, P.Y_BACKPLATE_FRONT, 272.0),
        ])
        bot_ribs.append(Part.Face(r_poly).extrude(App.Vector(6.0, 0, 0)))

    # Small mounting brackets for the 2x Z-axis LJ12A3 limit switches on +X edge of backplate
    # Start at X=88.0 (2mm clear of right bellows outer edge X=86.0)
    z_lim_brackets = []
    for z_sw in (340.0, 1065.0):
        br = P.make_box(88.0, P.Y_BACKPLATE_FRONT, z_sw - 12.0, 22.0, 36.0, 24.0)
        br_cut = P.make_box(87.0, P.Y_BACKPLATE_FRONT + 5.0, z_sw - 13.0, 17.0, 33.0, 26.0)
        br = br.cut(br_cut)
        br = br.cut(P.make_cyl((100.0, -69.0, z_sw), (1, 0, 0), 6.2, 15.0))
        z_lim_brackets.append(br)

    mast_plate_shape = backplate.fuse(pedestal_top).fuse(bot_shelf).fuse(bot_lip)
    for extra in gussets + bot_ribs + z_lim_brackets:
        mast_plate_shape = mast_plate_shape.fuse(extra)

    P.add_part(
        doc, grp,
        "Plyta_Tylna_Masztu_S355_6mm",
        "Plyta tylna masztu S355 6mm z konsola NEMA23",
        mast_plate_shape,
        color=(0.42, 0.46, 0.50),
    )

    # 2. Szyny_Liniowe_TGR15R_850mm_2szt
    rail_l = _make_tgr15r_rail(-P.RAIL_X_OFFSET, P.Y_BACKPLATE_FRONT, P.Z_RAIL_BOT, P.RAIL_LEN)
    rail_r = _make_tgr15r_rail(+P.RAIL_X_OFFSET, P.Y_BACKPLATE_FRONT, P.Z_RAIL_BOT, P.RAIL_LEN)
    P.add_part(
        doc, grp,
        "Szyny_Liniowe_TGR15R_850mm_2szt",
        "Szyny liniowe TGR15R L=850mm (2 szt.)",
        Part.makeCompound([rail_l, rail_r]),
        color=(0.74, 0.76, 0.80),
    )

    # 3. Wozki_TGH15CA_4szt
    z_car_up = P.Z_NUT_RETRACTED + 55.0   # 1035.0
    z_car_lo = P.Z_NUT_RETRACTED - 55.0   # 925.0
    carriages = [
        _make_tgh15ca_carriage(-P.RAIL_X_OFFSET, P.Y_CARRIAGE_FACE, z_car_up),
        _make_tgh15ca_carriage(+P.RAIL_X_OFFSET, P.Y_CARRIAGE_FACE, z_car_up),
        _make_tgh15ca_carriage(-P.RAIL_X_OFFSET, P.Y_CARRIAGE_FACE, z_car_lo),
        _make_tgh15ca_carriage(+P.RAIL_X_OFFSET, P.Y_CARRIAGE_FACE, z_car_lo),
    ]
    P.add_part(
        doc, grp,
        "Wozki_TGH15CA_4szt",
        "Wozki liniowe TGH15CA-Z0 (4 szt.)",
        Part.makeCompound(carriages),
        color=(0.15, 0.48, 0.25),
    )

    # 4. Oslony_Harmonijkowe_HGR15_2szt (BOM #52)
    bellows_parts = []
    for sx in (-P.RAIL_X_OFFSET, +P.RAIL_X_OFFSET):
        # Lower extended bellows: Z = 282..892
        bellows_parts.append(
            _make_bellows_section(sx, P.Y_BACKPLATE_FRONT, 282.0, 892.0, w_x=36.0, d_y=24.0, pleat_pitch=20.0)
        )
        # Upper compressed bellows: Z = 1068..1128
        bellows_parts.append(
            _make_bellows_section(sx, P.Y_BACKPLATE_FRONT, 1068.0, 1128.0, w_x=36.0, d_y=24.0, pleat_pitch=7.5)
        )
    P.add_part(
        doc, grp,
        "Oslony_Harmonijkowe_HGR15_2szt",
        "Oslony harmonijkowe HGR15/TGR15R (2 kpl.)",
        Part.makeCompound(bellows_parts),
        color=(0.14, 0.14, 0.16),
    )

    # ==========================================================================
    # PART B: Z-AXIS TRAPEZOIDAL LEADSCREW DRIVE (TR20x4 — BOM #29-#34, #50, #85)
    # ==========================================================================

    # 5. Sruba_Trapezowa_TR20x4_800mm
    # Threaded TR20x4 zone Z=[305..1090] via params.make_trapezoidal_screw + turned Ø10/Ø12 journals
    tr20_threaded = P.make_trapezoidal_screw(
        p_base=(0.0, P.Y_TR20_AXIS, 305.0),
        axis=(0, 0, 1),
        d_nom=P.TR20_DIA,
        pitch=P.TR20_PITCH,
        length=785.0,
        thread_start=0.0,
        thread_end=785.0,
    )
    # Bottom turned Ø10 journal (BF12 Z=280..300) + Ø15 shoulder (300..305)
    j_bot = P.make_cyl((0.0, P.Y_TR20_AXIS, 280.0), (0, 0, 1), 5.0, 21.0)
    j_bot_sh = P.make_cyl((0.0, P.Y_TR20_AXIS, 300.0), (0, 0, 1), 7.5, 5.5)
    # Top turned Ø12 journal (BK12 Z=1090..1128) + Ø10 coupling shaft (1128..1144 into JM20C)
    j_top_bk = P.make_cyl((0.0, P.Y_TR20_AXIS, 1089.5), (0, 0, 1), 6.0, 38.5)
    j_top_jm = P.make_cyl((0.0, P.Y_TR20_AXIS, 1128.0), (0, 0, 1), 5.0, 16.0)
    tr20_shape = Part.makeCompound([tr20_threaded, j_bot, j_bot_sh, j_top_bk, j_top_jm])

    P.add_part(
        doc, grp,
        "Sruba_Trapezowa_TR20x4_800mm",
        "Sruba trapezowa TR20x4 L=800mm z czopami BK12/BF12",
        tr20_shape,
        color=(0.78, 0.80, 0.84),
    )

    # 6. Nakretka_Trapezowa_Braz_TR20x4 (BOM #31 — EBMiA bronze flanged nut)
    # Sleeve Ø32 x L=44 (Z=958..1002), Flange Ø55 x 12mm (Z=990..1002) with backplate D-flat at Y=-98
    z_nut_bot = P.Z_NUT_RETRACTED - 22.0   # 958.0
    z_nut_top = P.Z_NUT_RETRACTED + 22.0   # 1002.0
    sleeve = P.make_cyl((0.0, P.Y_TR20_AXIS, z_nut_bot), (0, 0, 1), 16.0, 44.0)
    flange = P.make_cyl((0.0, P.Y_TR20_AXIS, z_nut_top - 12.0), (0, 0, 1), 27.5, 12.0)
    # Standard backplate-clearance D-flat on -Y side of Ø55 flange (at Y=-98.0, 2mm clear of backplate -100)
    d_flat_cut = P.make_box(-35.0, -110.0, z_nut_top - 13.0, 70.0, 12.0, 14.0)
    flange = flange.cut(d_flat_cut)
    bronze_nut = sleeve.fuse(flange).cut(
        P.make_cyl((0.0, P.Y_TR20_AXIS, z_nut_bot - 1.0), (0, 0, 1), 8.2, 46.0)
    )
    # 4x M6 socket-head bolts on PCD 45mm (r=22.5, +/-45 deg & +/-135 deg)
    nut_bolts = []
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(ang_deg)
        bx = 22.5 * math.cos(a)
        by = P.Y_TR20_AXIS + 22.5 * math.sin(a)
        nut_bolts.append(P.make_cyl((bx, by, z_nut_top), (0, 0, 1), 5.0, 5.5))

    P.add_part(
        doc, grp,
        "Nakretka_Trapezowa_Braz_TR20x4",
        "Nakretka trapezowa kolnierzowa z brazu TR20x4 (EBMiA)",
        Part.makeCompound([bronze_nut] + nut_bolts),
        color=(0.80, 0.56, 0.22),
    )

    # Machined aluminum nut housing block clamping bronze nut rigidly to Z-carriage side webs
    # Sits below the bronze flange (Z=958..990), spanning X=[-32..+32], Y=[-96..-44]
    nut_blk = P.make_box(-32.0, -96.0, z_nut_bot, 64.0, 52.0, 32.0)
    # Bore for Ø32 bronze sleeve
    nut_blk = nut_blk.cut(P.make_cyl((0.0, P.Y_TR20_AXIS, z_nut_bot - 1.0), (0, 0, 1), 16.2, 34.0))
    # Front viewing window cutout so the golden bronze sleeve is visible from front ISO angle!
    nut_blk = nut_blk.cut(P.make_box(-13.0, -68.0, z_nut_bot + 4.0, 26.0, 26.0, 24.0))
    P.add_part(
        doc, grp,
        "Blok_Mocujacy_Nakretki_TR20x4",
        "Blok mocujacy nakretki TR20x4 (Alu 7075)",
        nut_blk,
        color=(0.72, 0.75, 0.79),
    )

    # 7. Bloki_Lozyskujace_BK12_i_BF12
    bk12 = _make_bk_bf_block(0.0, P.Y_BACKPLATE_FRONT, P.Z_BK12_BOT, 25.0, 12.0, is_bk=True)
    bf12 = _make_bk_bf_block(0.0, P.Y_BACKPLATE_FRONT, P.Z_BF12_BOT, 20.0, 10.0, is_bk=False)
    P.add_part(
        doc, grp,
        "Bloki_Lozyskujace_BK12_i_BF12",
        "Bloki lozyskujace BK12 (gora) i BF12 (dol)",
        Part.makeCompound([bk12, bf12]),
        color=(0.18, 0.20, 0.23),
    )

    # 8. Sprzeglo_JM20C_8_10_i_NEMA23_AS5048A + 2x LJ12A3 Z-limit switches
    jm_z_hubs, jm_z_spider = _make_jaw_coupling(0.0, P.Y_TR20_AXIS, 1130.0, od=20.0, length=30.0, bore_bot=10.0, bore_top=8.0)
    P.add_part(
        doc, grp,
        "Sprzeglo_JM20C_8_10_Z",
        "Sprzeglo klowe JM20C 8/10 (os Z)",
        jm_z_hubs,
        color=(0.76, 0.78, 0.82),
    )
    P.add_part(
        doc, grp,
        "Wkladka_JM20C_98ShA_Z",
        "Wkladka elastomerowa 98ShA JM20C (os Z)",
        jm_z_spider,
        color=(0.85, 0.15, 0.15),
    )

    nema23 = _make_stepper_motor(
        cx=0.0, cy=P.Y_TR20_AXIS, z_mount=1165.0,
        size_xy=57.0, body_len=112.0, pilot_d=38.1, shaft_d=8.0, shaft_len=19.0, bolt_pcd=47.14
    )
    P.add_part(
        doc, grp,
        "Silnik_NEMA23_3Nm_Z",
        "Silnik krokowy NEMA 23 3.0Nm (os Z)",
        nema23,
        color=(0.16, 0.17, 0.19),
    )

    # AS5048A magnetic encoder housing/PCB on rear of NEMA 23: Z=[1277..1291]
    enc_z_parts = [
        P.make_box(-14.0, P.Y_TR20_AXIS - 14.0, 1283.0, 28.0, 28.0, 8.0),
        P.make_cyl((0.0, P.Y_TR20_AXIS, 1277.0), (0, 0, 1), 3.2, 6.0),  # rear shaft + magnet
    ]
    for sx in (-10.0, 10.0):
        for sy in (-10.0, 10.0):
            enc_z_parts.append(P.make_cyl((sx, P.Y_TR20_AXIS + sy, 1277.0), (0, 0, 1), 1.8, 6.0))
    P.add_part(
        doc, grp,
        "Enkoder_AS5048A_Z",
        "Enkoder magnetyczny AS5048A (os Z)",
        Part.makeCompound(enc_z_parts),
        color=(0.10, 0.45, 0.22),
    )

    # 2x LJ12A3-4-Z/BX inductive Z-limit switches at upper (Z=1065) and lower (Z=340) travel limits
    z_lim_up = _make_lj12a3_sensor(92.0, -69.0, 1065.0, length=55.0)
    z_lim_lo = _make_lj12a3_sensor(92.0, -69.0, 340.0, length=55.0)
    P.add_part(
        doc, grp,
        "Krankowki_Indukcyjne_LJ12A3_Z_2szt",
        "Czujniki indukcyjne krancowe LJ12A3-4-Z/BX os Z (2 szt.)",
        Part.makeCompound([z_lim_up, z_lim_lo]),
        color=(0.86, 0.48, 0.10),
    )

    # ==========================================================================
    # PART C: Z-CARRIAGE, 60x40x2 STAINLESS PROBE & INTERCHANGEABLE CUTTING TIP
    # ==========================================================================

    # 9. Plyta_Wozka_Z_i_Uchwyt_Probnika
    # Main 6mm Z-carriage plate bolted across all 4 TGH15CA carriages: X=[-90..+90], Y=[-72..-66], Z=[890..1070]
    # with clean central cutout X=[-32..+32] for TR20x4 leadscrew & bronze nut clearance!
    z_plate = P.make_box(-90.0, -72.0, 890.0, 180.0, 6.0, 180.0).cut(
        P.make_box(-32.0, -73.0, 889.0, 64.0, 8.0, 182.0)
    )
    # Upper & lower front structural bridge plates tying L & R carriage halves in front of bronze nut (Y=-44..-38)
    bridge_up = P.make_box(-90.0, -44.0, 1020.0, 180.0, 6.0, 50.0)
    bridge_lo = P.make_box(-90.0, -44.0, 890.0, 180.0, 6.0, 50.0)

    # Inner vertical box-web stiffeners connecting Y=-66 to Y=-38 along X=[-38..-32] and [+32..+38]
    web_l = P.make_box(-38.0, -66.0, 890.0, 6.0, 28.0, 180.0)
    web_r = P.make_box(+32.0, -66.0, 890.0, 6.0, 28.0, 180.0)

    # Outer carriage side return flanges for stiffness (X=-90..-84 and +84..+90, Y=-66..-44)
    fl_l_up = P.make_box(-90.0, -66.0, 1020.0, 6.0, 22.0, 50.0)
    fl_r_up = P.make_box(+84.0, -66.0, 1020.0, 6.0, 22.0, 50.0)
    fl_l_lo = P.make_box(-90.0, -66.0, 890.0, 6.0, 22.0, 50.0)
    fl_r_lo = P.make_box(+84.0, -66.0, 890.0, 6.0, 22.0, 50.0)

    # Rigid side gusset arms projecting forward in +Y (X=-44..-38 and X=+38..+44)
    # from Z-carriage (Y=-44, Z=890..1070) down & forward to clamp 60x40x2 probe at Y=+20, Z=755..805
    # and support the plunger tower frame up to Z=1070!
    side_arms = []
    for gx in (-44.0, 38.0):
        arm_poly = Part.makePolygon([
            App.Vector(gx, -44.0, 1070.0),
            App.Vector(gx, +46.0, 1070.0),
            App.Vector(gx, +46.0, 755.0),
            App.Vector(gx, -8.0, 755.0),
            App.Vector(gx, -44.0, 890.0),
            App.Vector(gx, -44.0, 1070.0),
        ])
        arm = Part.Face(arm_poly).extrude(App.Vector(6.0, 0, 0))
        # Weight-reduction lightening window in upper web for sleek industrial aesthetics
        win = P.make_box(gx - 1.0, -24.0, 920.0, 8.0, 42.0, 110.0)
        arm = arm.cut(win)
        # Clearance through-hole on +X arm for lower plunger LJ12A3 sensor (Z=835, Y=+20)
        if gx > 0:
            arm = arm.cut(P.make_cyl((gx - 1.0, P.Y_PROBE, 835.0), (1, 0, 0), 6.5, 8.0))
        side_arms.append(arm)

    # Heavy rectangular probe clamp collar around top of 60x40x2 probe (Z=755..800, Y=-8..+48, X=-38..+38)
    probe_collar = P.make_box(-38.0, -8.0, 755.0, 76.0, 56.0, 45.0).cut(
        P.make_box(-30.2, -0.2, 754.0, 60.4, 40.4, 47.0)
    )
    # 4x M8 clamping bolt bosses on front/rear of probe collar
    clamp_bolts = []
    for bx in (-22.0, +22.0):
        for bz in (768.0, 788.0):
            clamp_bolts.append(P.make_cyl((bx, 48.0, bz), (0, 1, 0), 4.5, 5.0))
            clamp_bolts.append(P.make_cyl((bx, -13.0, bz), (0, 1, 0), 4.5, 5.0))

    carriage_shape = z_plate
    for piece in [bridge_up, bridge_lo, web_l, web_r, fl_l_up, fl_r_up, fl_l_lo, fl_r_lo, probe_collar] + side_arms + clamp_bolts:
        carriage_shape = carriage_shape.fuse(piece)

    P.add_part(
        doc, grp,
        "Plyta_Wozka_Z_i_Uchwyt_Probnika",
        "Plyta wozka osi Z z uchwytem probnika 60x40 (S355 6mm)",
        carriage_shape,
        color=(0.36, 0.44, 0.52),
    )

    # 10. Probnik_Nierdzewny_60x40x2_304 (BOM #41)
    # Hollow rectangular stainless 304 tube: 60(X) x 40(Y) x 2mm wall, centered (0, +20), Z=[400..800]
    probe_tube = P.make_hollow_tube_z(
        P.X_PROBE, P.Y_PROBE, P.Z_PROBE_TUBE_BOT, P.PROBE_TUBE_LEN,
        P.PROBE_W_X, P.PROBE_D_Y, P.PROBE_WALL
    )
    # Neat front inspection/cleaning slot at Z=[710..770] (above 20cm soil zone) showing POM-C plunger & brush!
    slot = P.make_box(-7.0, P.Y_PROBE + 15.0, 715.0, 14.0, 8.0, 50.0)
    slot_c1 = P.make_cyl((0.0, P.Y_PROBE + 15.0, 715.0), (0, 1, 0), 7.0, 8.0)
    slot_c2 = P.make_cyl((0.0, P.Y_PROBE + 15.0, 765.0), (0, 1, 0), 7.0, 8.0)
    probe_tube = probe_tube.cut(slot.fuse(slot_c1).fuse(slot_c2))

    # 4x M5 fastening holes at Z=409 for interchangeable cutting tip
    tip_holes = []
    for sx in (-18.0, +18.0):
        tip_holes.append(P.make_cyl((sx, P.Y_PROBE - 22.0, 409.0), (0, 1, 0), 2.7, 44.0))
    probe_tube = probe_tube.cut(Part.makeCompound(tip_holes))

    P.add_part(
        doc, grp,
        "Probnik_Nierdzewny_60x40x2_304",
        "Probnik glebowy nierdzewny 60x40x2 AISI 304 L=400mm",
        probe_tube,
        color=(0.82, 0.84, 0.87),
    )

    # 11. Grot_Tnacy_Wymienny_Hardox_304 (BOM #42 — Z=[360..400] + internal spigot Z=[400..418])
    # External relief step ("ze stopniem zmniejszajacym tarcie"):
    # Z=360: sharp knife edge 58.0 x 38.0
    # Z=368: full cutting crown 62.0 x 42.0 (+1mm kerf relief per side)
    # Z=376: end of crown 62.0 x 42.0
    # Z=382: step down to 60.0 x 40.0
    # Z=400: flush with probe tube 60.0 x 40.0
    def _rect_wire(cx, cy, z, wx, wy):
        hx, hy = wx / 2.0, wy / 2.0
        return Part.makePolygon([
            App.Vector(cx - hx, cy - hy, z),
            App.Vector(cx + hx, cy - hy, z),
            App.Vector(cx + hx, cy + hy, z),
            App.Vector(cx - hx, cy + hy, z),
            App.Vector(cx - hx, cy - hy, z),
        ])

    z_tip0 = P.Z_PROBE_TIP_RETRACTED  # 360.0
    tip_outer_1 = Part.makeLoft([
        _rect_wire(0.0, P.Y_PROBE, z_tip0, 58.0, 38.0),
        _rect_wire(0.0, P.Y_PROBE, z_tip0 + 8.0, 62.0, 42.0),
    ], True, True)
    tip_outer_2 = P.make_box(-31.0, P.Y_PROBE - 21.0, z_tip0 + 8.0, 62.0, 42.0, 8.0)
    tip_outer_3 = Part.makeLoft([
        _rect_wire(0.0, P.Y_PROBE, z_tip0 + 16.0, 62.0, 42.0),
        _rect_wire(0.0, P.Y_PROBE, z_tip0 + 22.0, 60.0, 40.0),
    ], True, True)
    tip_outer_4 = P.make_box(-30.0, P.Y_PROBE - 20.0, z_tip0 + 22.0, 60.0, 40.0, 18.0)
    # Internal mounting spigot fitting inside 56x36 bore (Z=400..418)
    tip_spigot = P.make_box(-27.8, P.Y_PROBE - 17.8, z_tip0 + 40.0, 55.6, 35.6, 18.0)

    tip_solid = tip_outer_1.fuse(tip_outer_2).fuse(tip_outer_3).fuse(tip_outer_4).fuse(tip_spigot)

    # Inner bore cutout: beveled knife edge at bottom (56.8x36.8 at Z=360 -> 53.6x33.6 at Z=368),
    # then straight 53.6x33.6 (Z=368..419) so 53x33 POM-C plunger can sweep all the way to the tip!
    bore_in_1 = Part.makeLoft([
        _rect_wire(0.0, P.Y_PROBE, z_tip0, 56.8, 36.8),
        _rect_wire(0.0, P.Y_PROBE, z_tip0 + 8.0, 53.6, 33.6),
    ], True, True)
    bore_ext = P.make_box(-28.4, P.Y_PROBE - 18.4, z_tip0 - 2.0, 56.8, 36.8, 2.0)
    bore_in_2 = P.make_box(-26.8, P.Y_PROBE - 16.8, z_tip0 + 8.0, 53.6, 33.6, 52.0)
    tip_solid = tip_solid.cut(bore_in_1.fuse(bore_ext).fuse(bore_in_2))

    # 4x countersunk A2 M5 screw heads flush on probe outer walls at Z=409
    csk_screws = []
    for sx in (-18.0, +18.0):
        # Front (+Y) countersunk head
        csk_screws.append(Part.makeCone(2.6, 4.6, 2.2, App.Vector(sx, P.Y_PROBE + 18.0, 409.0), App.Vector(0, 1, 0)))
        # Rear (-Y) countersunk head
        csk_screws.append(Part.makeCone(2.6, 4.6, 2.2, App.Vector(sx, P.Y_PROBE - 18.0, 409.0), App.Vector(0, -1, 0)))

    P.add_part(
        doc, grp,
        "Grot_Tnacy_Wymienny_Hardox_304",
        "Grot tnacy wymienny ze stopniem odciazajacym (Hardox/304)",
        Part.makeCompound([tip_solid] + csk_screws),
        color=(0.62, 0.65, 0.70),
    )

    # ==========================================================================
    # PART D: COAXIAL PLUNGER DRIVE WITH TR8x2 TRAPEZOIDAL LEADSCREW
    # (BOM #35, #36, #38, #39, #44, #51, #85)
    # ==========================================================================

    # 12. Tloczek_POM_C_i_Szczotka_Nylon (3 cleanly colored parts: POM-C, nylon brush, twin pushrods)
    # POM-C rectangular plunger plate: 53x33x18mm inside probe at Z=[730..748]
    pom_plate = P.make_box(-26.5, P.Y_PROBE - 16.5, 730.0, 53.0, 33.0, 18.0)
    # Subtle bevel at bottom scraping face (Z=730..732)
    P.add_part(
        doc, grp,
        "Tloczek_POM_C",
        "Tloczek wypychajacy POM-C 53x33x18mm",
        pom_plate,
        color=(0.92, 0.92, 0.90),
    )

    # Dense perimeter nylon strip brush (55x35x15mm) directly behind POM-C at Z=[748..763]
    brush_core = P.make_box(-25.0, P.Y_PROBE - 15.0, 748.0, 50.0, 30.0, 15.0)
    # Perimeter bristle tufts around all 4 sides giving textured brush look (55x35mm outer envelope)
    bristles = [brush_core]
    for bx in range(-26, 27, 4):
        bristles.append(P.make_box(bx - 1.0, P.Y_PROBE - 17.5, 748.5, 2.0, 35.0, 14.0))
    for by in range(-16, 17, 4):
        bristles.append(P.make_box(-27.5, P.Y_PROBE + by - 1.0, 748.5, 55.0, 2.0, 14.0))
    P.add_part(
        doc, grp,
        "Szczotka_Czyszczaca_Nylon",
        "Szczotka nylonowa czyszczaca wnetrze probnika 55x35x15mm",
        Part.makeCompound(bristles),
        color=(0.20, 0.55, 0.85),
    )

    # Twin Ø6mm stainless pushrods (balanced diagonal pair (+18,+30) & (-18,+10))
    # Clear of KFL08 (X=+/-13.5), clear of guide rods (X=+/-24, Y=+20), inside 56x36 probe bore!
    pushrod_coords = [(+18.0, P.Y_PROBE + 10.0), (-18.0, P.Y_PROBE - 10.0)]
    push_parts = [
        P.make_box(-25.0, P.Y_PROBE - 15.0, 763.0, 50.0, 30.0, 4.0),  # stainless brush backing plate
    ]
    for px, py in pushrod_coords:
        push_parts.append(P.make_cyl((px, py, 744.0), (0, 0, 1), 3.0, 381.0))  # Z=744..1125 into crosshead
    P.add_part(
        doc, grp,
        "Popychacze_Tloczka_304_2szt",
        "Popychacze nierdzewne tloczka fi6mm z plytka dociskowa",
        Part.makeCompound(push_parts),
        color=(0.80, 0.82, 0.85),
    )

    # 13. Naped_Tloczka_TR8x2_KFL08_NEMA17 (cleanly colored mechanical parts)

    # 13a. Plunger Drive Tower Frame, Twin Ø6mm Anti-Rotation Guide Rods & Crosshead
    # Lower bridge plate on top of probe collar: Z=[800..808], X=[-38..+38], Y=[-8..+48]
    # (fits snugly between Z-carriage side gusset arms at X=[-44..-38] and [+38..+44]!)
    pl_bot_plate = P.make_box(-38.0, -8.0, 800.0, 76.0, 56.0, 8.0)
    # Central TR8x2 bore + pushrod passage bores
    pl_bot_plate = pl_bot_plate.cut(P.make_cyl((0.0, P.Y_PROBE, 799.0), (0, 0, 1), 6.0, 10.0))
    for px, py in pushrod_coords:
        pl_bot_plate = pl_bot_plate.cut(P.make_cyl((px, py, 799.0), (0, 0, 1), 3.4, 10.0))

    # Upper KFL08 bearing bridge plate: Z=[1192..1200], X=[-38..+38], Y=[-6..+46]
    pl_up_plate = P.make_box(-38.0, -6.0, 1192.0, 76.0, 52.0, 8.0).cut(
        P.make_cyl((0.0, P.Y_PROBE, 1191.0), (0, 0, 1), 6.5, 10.0)
    )

    # Top NEMA 17 motor mount plate: Z=[1240..1245], X=[-38..+38], Y=[-3..+43]
    pl_mot_plate = P.make_box(-38.0, -3.0, 1240.0, 76.0, 46.0, 5.0).cut(
        P.make_cyl((0.0, P.Y_PROBE, 1239.0), (0, 0, 1), 11.2, 7.0)
    )

    # Twin vertical side columns connecting Z=808..1245 at X=[-38..-32] and [+32..+38], Y=[+12..+28]
    col_l = P.make_box(-38.0, P.Y_PROBE - 8.0, 808.0, 6.0, 16.0, 437.0)
    col_r = P.make_box(+32.0, P.Y_PROBE - 8.0, 808.0, 6.0, 16.0, 437.0)
    for z_sw in (835.0, 1130.0):
        col_r = col_r.cut(P.make_cyl((31.0, P.Y_PROBE, z_sw), (1, 0, 0), 6.5, 8.0))

    # Twin Ø6mm hardened anti-rotation guide rods at X=+/-24, Y=+20, Z=[808..1192]
    grod_l = P.make_cyl((-24.0, P.Y_PROBE, 808.0), (0, 0, 1), 3.0, 384.0)
    grod_r = P.make_cyl((+24.0, P.Y_PROBE, 808.0), (0, 0, 1), 3.0, 384.0)

    # Moving plunger crosshead block at Z=[1108..1120] (retracted position, holds brass TR8x2 nut at Z=1120!)
    crosshead = P.make_box(-30.0, P.Y_PROBE - 15.0, 1108.0, 60.0, 30.0, 12.0)
    crosshead = crosshead.cut(P.make_cyl((0.0, P.Y_PROBE, 1107.0), (0, 0, 1), 5.3, 14.0))
    # Linear guide bushings on crosshead at X=+/-24, Y=+20
    for gx in (-24.0, +24.0):
        bush = P.make_cyl((gx, P.Y_PROBE, 1104.0), (0, 0, 1), 5.5, 20.0).cut(
            P.make_cyl((gx, P.Y_PROBE, 1103.0), (0, 0, 1), 3.1, 22.0)
        )
        crosshead = crosshead.fuse(bush)
    # Pushrod clamping collars on crosshead
    for px, py in pushrod_coords:
        crosshead = crosshead.fuse(P.make_cyl((px, py, 1118.0), (0, 0, 1), 5.0, 7.0))

    # Small mounting tabs on +X column for the 2x plunger LJ12A3 limit switches (Z=835, Z=1130)
    # Lower sensor (Z=835) passes cleanly through the +X carriage side arm (X=38..44), so tab sits at X=44..56!
    # Upper sensor (Z=1130) sits above carriage arm (Z=1070), so tab sits on +X column at X=38..54!
    pl_sw_tabs = []
    for z_sw, x_tab0, tab_w in ((835.0, 44.0, 12.0), (1130.0, 38.0, 16.0)):
        tab = P.make_box(x_tab0, P.Y_PROBE - 10.0, z_sw - 10.0, tab_w, 20.0, 20.0).cut(
            P.make_cyl((x_tab0 - 1.0, P.Y_PROBE, z_sw), (1, 0, 0), 6.2, tab_w + 2.0)
        )
        pl_sw_tabs.append(tab)

    pl_frame = pl_bot_plate.fuse(pl_up_plate).fuse(pl_mot_plate).fuse(col_l).fuse(col_r)
    for t in pl_sw_tabs:
        pl_frame = pl_frame.fuse(t)

    P.add_part(
        doc, grp,
        "Rama_Napedu_Tloczka_i_Prowadnice",
        "Rama napedu tloczka, prowadnice fi6mm i poprzeczka",
        Part.makeCompound([pl_frame, grod_l, grod_r, crosshead]),
        color=(0.48, 0.52, 0.56),
    )

    # 13b. TR8x2 Trapezoidal Leadscrew (L=400mm, Z=[810..1210] + Ø8 journals through KFL08 into JM20C)
    tr8_threaded = P.make_trapezoidal_screw(
        p_base=(0.0, P.Y_PROBE, 822.0),
        axis=(0, 0, 1),
        d_nom=8.0,
        pitch=2.0,
        length=370.0,
        thread_start=0.0,
        thread_end=370.0,
    )
    tr8_j_bot = P.make_cyl((0.0, P.Y_PROBE, 808.0), (0, 0, 1), 4.0, 15.0)
    tr8_j_top = P.make_cyl((0.0, P.Y_PROBE, 1191.5), (0, 0, 1), 4.0, 35.0)  # Z=1191.5..1226.5 into JM20C
    P.add_part(
        doc, grp,
        "Sruba_Trapezowa_TR8x2_400mm",
        "Sruba trapezowa tloczka TR8x2 L=400mm",
        Part.makeCompound([tr8_threaded, tr8_j_bot, tr8_j_top]),
        color=(0.78, 0.80, 0.84),
    )

    # 13c. Brass Flanged TR8x2 Nut (Ø22 flange x 3.5mm, Ø10.2 sleeve x 15mm, centered at Z=1120 retracted!)
    tr8_sleeve = P.make_cyl((0.0, P.Y_PROBE, 1108.5), (0, 0, 1), 5.1, 15.0)
    tr8_flange = P.make_cyl((0.0, P.Y_PROBE, 1120.0), (0, 0, 1), 11.0, 3.5)
    tr8_nut = tr8_sleeve.fuse(tr8_flange).cut(
        P.make_cyl((0.0, P.Y_PROBE, 1107.5), (0, 0, 1), 3.3, 17.0)
    )
    tr8_bolts = []
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(ang_deg)
        tr8_bolts.append(
            P.make_cyl((8.0 * math.cos(a), P.Y_PROBE + 8.0 * math.sin(a), 1123.5), (0, 0, 1), 1.8, 2.5)
        )
    P.add_part(
        doc, grp,
        "Nakretka_Trapezowa_Mosiadz_TR8x2",
        "Nakretka trapezowa kolnierzowa mosiezna TR8x2",
        Part.makeCompound([tr8_nut] + tr8_bolts),
        color=(0.86, 0.68, 0.22),
    )

    # 13d. Lower & Upper KFL08 oval flange bearings (Z=808..821 and Z=1200..1213)
    kfl_lo = _make_kfl08_bearing(0.0, P.Y_PROBE, 808.0, align_y=True)
    kfl_hi = _make_kfl08_bearing(0.0, P.Y_PROBE, 1200.0, align_y=True)
    P.add_part(
        doc, grp,
        "Lozyska_KFL08_2szt",
        "Lozyska kolnierzowe KFL08 fi8mm (2 szt.)",
        Part.makeCompound([kfl_lo, kfl_hi]),
        color=(0.58, 0.60, 0.64),
    )

    # 13e. JM20C 5/8 Jaw Coupling (Z=1212..1242)
    jm_p_hubs, jm_p_spider = _make_jaw_coupling(0.0, P.Y_PROBE, 1212.0, od=20.0, length=30.0, bore_bot=8.0, bore_top=5.0)
    P.add_part(
        doc, grp,
        "Sprzeglo_JM20C_5_8_Tloczek",
        "Sprzeglo klowe JM20C 5/8 (tloczek)",
        jm_p_hubs,
        color=(0.76, 0.78, 0.82),
    )
    P.add_part(
        doc, grp,
        "Wkladka_JM20C_98ShA_Tloczek",
        "Wkladka elastomerowa 98ShA JM20C (tloczek)",
        jm_p_spider,
        color=(0.85, 0.15, 0.15),
    )

    # 13f. NEMA 17 Stepper Motor (42x42x40mm, Z=1245..1285)
    nema17 = _make_stepper_motor(
        cx=0.0, cy=P.Y_PROBE, z_mount=1245.0,
        size_xy=42.0, body_len=40.0, pilot_d=22.0, shaft_d=5.0, shaft_len=17.0, bolt_pcd=31.0
    )
    P.add_part(
        doc, grp,
        "Silnik_NEMA17_Tloczek",
        "Silnik krokowy NEMA 17 (naped tloczka)",
        nema17,
        color=(0.16, 0.17, 0.19),
    )

    # 13g. AS5048A Magnetic Encoder on rear of NEMA 17 (Z=1285..1298)
    enc_p_parts = [
        P.make_box(-12.0, P.Y_PROBE - 12.0, 1291.0, 24.0, 24.0, 7.0),
        P.make_cyl((0.0, P.Y_PROBE, 1285.0), (0, 0, 1), 2.5, 6.0),
    ]
    for sx in (-8.5, 8.5):
        for sy in (-8.5, 8.5):
            enc_p_parts.append(P.make_cyl((sx, P.Y_PROBE + sy, 1285.0), (0, 0, 1), 1.5, 6.0))
    P.add_part(
        doc, grp,
        "Enkoder_AS5048A_Tloczek",
        "Enkoder magnetyczny AS5048A (tloczek)",
        Part.makeCompound(enc_p_parts),
        color=(0.10, 0.45, 0.22),
    )

    # 13h. 2x LJ12A3 Inductive Limit Switches for Plunger Axis (Z=835 lower, Z=1130 upper)
    pl_lim_lo = _make_lj12a3_sensor(32.0, P.Y_PROBE, 835.0, length=50.0)
    pl_lim_up = _make_lj12a3_sensor(32.0, P.Y_PROBE, 1130.0, length=50.0)
    P.add_part(
        doc, grp,
        "Krankowki_Indukcyjne_LJ12A3_Tloczek_2szt",
        "Czujniki indukcyjne krancowe LJ12A3-4-Z/BX tloczek (2 szt.)",
        Part.makeCompound([pl_lim_lo, pl_lim_up]),
        color=(0.86, 0.48, 0.10),
    )

    return grp


# ==============================================================================
# STANDALONE VERIFICATION TEST
# ==============================================================================

if __name__ == "__main__":
    doc = App.newDocument("Test_Sub03")
    grp = build(doc)
    doc.recompute()

    print(f"=== Built {grp.Name} ({grp.Label}) with {len(grp.Group)} parts ===")
    all_valid = True
    g_xmin = g_ymin = g_zmin = 1e9
    g_xmax = g_ymax = g_zmax = -1e9

    for obj in grp.Group:
        sh = obj.Shape
        valid = sh.isValid() and not sh.isNull()
        bb = sh.BoundBox
        g_xmin = min(g_xmin, bb.XMin)
        g_xmax = max(g_xmax, bb.XMax)
        g_ymin = min(g_ymin, bb.YMin)
        g_ymax = max(g_ymax, bb.YMax)
        g_zmin = min(g_zmin, bb.ZMin)
        g_zmax = max(g_zmax, bb.ZMax)
        status = "OK" if valid else "INVALID"
        if not valid:
            all_valid = False
        print(
            f"  [{status}] {obj.Name:40s} | "
            f"X=[{bb.XMin:6.1f}, {bb.XMax:6.1f}] "
            f"Y=[{bb.YMin:6.1f}, {bb.YMax:6.1f}] "
            f"Z=[{bb.ZMin:6.1f}, {bb.ZMax:6.1f}]"
        )

    print(f"\nGlobal BoundBox: X=[{g_xmin:.1f}, {g_xmax:.1f}], Y=[{g_ymin:.1f}, {g_ymax:.1f}], Z=[{g_zmin:.1f}, {g_zmax:.1f}]")

    # Key mechanical assertions
    tip_obj = doc.getObject("Grot_Tnacy_Wymienny_Hardox_304")
    assert all_valid, "One or more solids failed OCCT isValid()!"
    assert abs(tip_obj.Shape.BoundBox.ZMin - 360.0) < 0.05, f"Probe tip ZMin={tip_obj.Shape.BoundBox.ZMin}, expected 360.0!"
    assert g_zmin >= 229.99, f"Subsystem dips below Z=230mm (ZMin={g_zmin})!"
    assert g_ymin >= -106.01, f"Subsystem protrudes behind Y=-106mm (YMin={g_ymin})!"
    print("\nALL GEOMETRY & CLEARANCE CHECKS PASSED!")
