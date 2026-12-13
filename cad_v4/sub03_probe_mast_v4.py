"""
Subsystem 03: Z-Axis Probe Mast (Exact Verified TR20x4 Leadscrew, Unmodified Ø55 Bronze Nut,
Shimmed BK12/BF12, Full-Width 56x35 HGR15 Bellows, 600 mm Stroke)
+ Stainless 60x40x2 Soil Probe & Hardox/304 Cutting Tip
+ Coaxial Plunger Drive (Exact Verified Botland TR8x2 400 mm + Brass Flanged Nut
  + Dual KFL08 48x27x11.8 + JM20C 5/8 + NEMA 17 17HD40005-22B + AS5048A + POM-C & Nylon Brush)

Kret Pomiarowy V4 — Zero-Compromise Catalog Geometry & 0.00 mm^3 Interference.
All coordinates adhere strictly to cad_v4/params.py and verified EBMiA/Kamami/Botland datasheets.
"""

import math
import sys

if "/usr/lib/freecad-python3/lib" not in sys.path:
    sys.path.append("/usr/lib/freecad-python3/lib")

import FreeCAD as App
import Part

try:
    from cad_v4 import params as P
except ImportError:
    import params as P


# ==============================================================================
# HELPER GEOMETRY BUILDERS (VERIFIED CATALOG DIMENSIONS, OCCT-CLEAN)
# ==============================================================================

def _rect_wire(cx, cy, z, wx, wy):
    hx, hy = wx / 2.0, wy / 2.0
    return Part.makePolygon([
        App.Vector(cx - hx, cy - hy, z),
        App.Vector(cx + hx, cy - hy, z),
        App.Vector(cx + hx, cy + hy, z),
        App.Vector(cx - hx, cy + hy, z),
        App.Vector(cx - hx, cy - hy, z),
    ])


def _make_obround_slot_y(cx, y0, z_bot, z_top, width_x, depth_y):
    """Create a vertical obround (stadium) slot along Z extruded in +Y for weight-relief cutouts."""
    r = width_x / 2.0
    straight_h = max(1.0, (z_top - z_bot) - 2.0 * r)
    z_c1 = z_bot + r
    z_c2 = z_c1 + straight_h
    box = P.make_box(cx - r, y0, z_c1, width_x, depth_y, straight_h)
    c1 = P.make_cyl((cx, y0, z_c1), (0, 1, 0), r, depth_y)
    c2 = P.make_cyl((cx, y0, z_c2), (0, 1, 0), r, depth_y)
    return box.fuse(c1).fuse(c2)


def _make_tgr15r_rail(cx, y_back, z_bot, length):
    """
    Verified Wagney TGR15R linear rail: WR=15, HR=15, P=60 mm M4 counterbores
    (through d=4.5, cbore D=7.5 x h=5.3 mm) + side Gothic-arch raceway grooves.
    """
    rail = P.make_box(cx - 7.5, y_back, z_bot, 15.0, 15.0, length)
    # Side raceway grooves on +/-X faces
    g_left = P.make_box(cx - 8.5, y_back + 6.0, z_bot - 1.0, 2.8, 4.5, length + 2.0)
    g_right = P.make_box(cx + 5.7, y_back + 6.0, z_bot - 1.0, 2.8, 4.5, length + 2.0)
    rail = rail.cut(g_left).cut(g_right)

    # Periodic M4 counterbored mounting holes every P = 60 mm (symmetric 30 mm margins on 900 mm)
    holes = []
    z = z_bot + 30.0
    while z <= z_bot + length - 20.0:
        # Counterbore D=7.5 (R=3.75), depth h=5.3 mm from front face (y_back + 15.0)
        holes.append(P.make_cyl((cx, y_back + 15.0 - 5.3, z), (0, 1, 0), 3.75, 6.3))
        # Through hole d=4.5 (R=2.25)
        holes.append(P.make_cyl((cx, y_back - 1.0, z), (0, 1, 0), 2.25, 17.0))
        z += 60.0
    if holes:
        rail = rail.cut(Part.makeCompound(holes))
    return rail


def _make_tgh15ca_carriage(cx, y_face, z_center):
    """
    Verified Wagney TGH15CA-Z0 carriage:
    W=34.0 mm (X), block height=23.7 mm (Y, H1=4.3 mm clearance, total H=28.0 mm),
    L=61.4 mm (Z), 4x M4 tapped holes on exact 26x26 mm pitch, front face at y_face.
    """
    w_x = 34.0
    h_y = 23.7
    l_z = 61.4
    y0 = y_face - h_y
    z0 = z_center - l_z / 2.0

    # Central steel block (49.4 mm) + end wiper caps (6.0 mm each end)
    body = P.make_box(cx - w_x / 2.0, y0, z_center - 24.7, w_x, h_y, 49.4)
    cap_lo = P.make_box(cx - 16.0, y0 + 1.0, z0, 32.0, h_y - 2.0, 6.0)
    cap_hi = P.make_box(cx - 16.0, y0 + 1.0, z0 + l_z - 6.0, 32.0, h_y - 2.0, 6.0)
    car = body.fuse(cap_lo).fuse(cap_hi)

    # Rear rail-clearance channel (clears 15x15 rail at y_back..y_back+15 with 0.3 mm side & 0.4 mm top clearance)
    # y_back = y_face - 28.0, rail top = y_face - 13.0, y0 = y_face - 23.7 -> channel depth from y0 = 11.1 mm
    channel = P.make_box(cx - 7.8, y0 - 1.0, z0 - 1.0, 15.6, 12.1, l_z + 2.0)
    car = car.cut(channel)

    # 4x M4 tapped holes on exact 26 x 26 mm pattern (depth 5.0 mm)
    holes = []
    for sx in (-13.0, 13.0):
        for sz in (-13.0, 13.0):
            holes.append(P.make_cyl((cx + sx, y_face - 5.0, z_center + sz), (0, 1, 0), 2.0, 6.0))
    car = car.cut(Part.makeCompound(holes))
    return car


def _make_hgr15_bellows_section(cx, y_back, z_bot, z_top, pleat_pitch=20.0):
    """
    Exact verified EBMiA IW-OH-HGR15-1000 pleated accordion bellows:
    - Outer width w1 = 56.0 mm (X = cx +/- 28.0)
    - Outer height h = 35.0 mm (Y = y_back .. y_back + 35.0)
    - Inner rail channel cleanly clears 15x15 TGR15R rail (15.6 x 15.4 mm slot -> 0.00 mm^3 interference).
    """
    w_x = 56.0
    d_y = 35.0
    total_h = z_top - z_bot
    if total_h <= 8.0:
        blk = P.make_box(cx - w_x / 2.0, y_back, z_bot, w_x, d_y, total_h)
        cut = P.make_box(cx - 7.8, y_back - 0.5, z_bot - 0.5, 15.6, 15.9, total_h + 1.0)
        return blk.cut(cut)

    end_h = 3.0
    solids = []

    # Bottom & top rigid mounting end-frames
    for z_f in (z_bot, z_top - end_h):
        outer = P.make_box(cx - w_x / 2.0, y_back, z_f, w_x, d_y, end_h)
        cut = P.make_box(cx - 7.8, y_back - 0.5, z_f - 0.5, 15.6, 15.9, end_h + 1.0)
        solids.append(outer.cut(cut))

    # Pleated accordion body
    z_start = z_bot + end_h
    body_h = total_h - 2.0 * end_h
    n_pleats = max(4, int(round(body_h / pleat_pitch)))
    p_h = body_h / float(n_pleats)
    w_in = w_x - 8.0   # 48.0 mm valley width
    d_in = d_y - 6.0   # 29.0 mm valley height

    rail_cut = P.make_box(cx - 7.8, y_back - 0.5, z_bot - 0.5, 15.6, 15.9, total_h + 1.0)

    for i in range(n_pleats):
        z0 = z_start + i * p_h
        z_mid = z0 + p_h * 0.5
        z1 = z0 + p_h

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
        s_lo = Part.makeLoft([w_bot, w_mid], True, True).cut(rail_cut)
        s_hi = Part.makeLoft([w_mid, w_top], True, True).cut(rail_cut)
        solids.append(s_lo)
        solids.append(s_hi)

    return Part.makeCompound(solids)


def _make_bk_bf_block(cx, y_base, z_bot, is_bk=True):
    """
    Exact verified EBMiA Wagney BK12 / BF12 bearing support block:
    - Width B = 60.0 mm (b = 30.0 half-width), Total height H = 43.0 mm, Center height h = 25.0 mm
    - BK12: L = 25.0 mm, bore Ø12.2 (clears Ø12.0), 4 vertical top-down base holes (P=46 x C1=13, C2=6 mm)
            + rear/front dust collars + top M12x1 slotted locknut (within Z_top + 5.5 mm).
    - BF12: L = 20.0 mm, bore Ø10.2 (clears Ø10.0), 2 vertical top-down base holes (P=46 centered at L/2=10 mm)
            + 6000ZZ bearing face ring + circlip detail.
    """
    thickness = 25.0 if is_bk else 20.0
    bore_clear_r = 6.1 if is_bk else 5.1

    # Stepped base ears (Y = y_base .. y_base + 13.0) + central bearing boss (34 mm wide, H = 43.0 mm)
    base = P.make_box(cx - 30.0, y_base, z_bot, 60.0, 13.0, thickness)
    boss = P.make_box(cx - 17.0, y_base + 13.0, z_bot, 34.0, 30.0, thickness)
    blk = base.fuse(boss)

    y_axis = y_base + 25.0
    # Central bearing bore
    blk = blk.cut(P.make_cyl((cx, y_axis, z_bot - 1.0), (0, 0, 1), bore_clear_r, thickness + 2.0))

    # Top-down base mounting holes along Y (perpendicular to screw axis, into shim/backplate)
    # Wagney EBMiA: Ø5.5 through (R=2.75) + Ø10.8 x 1.5 mm spotface (R=5.4) on ear front face
    z_hole_list = [z_bot + 6.0, z_bot + 19.0] if is_bk else [z_bot + 10.0]
    bolts = []
    for sx in (-23.0, +23.0):
        for zh in z_hole_list:
            bolts.append(P.make_cyl((cx + sx, y_base - 1.0, zh), (0, 1, 0), 2.75, 16.0))
            bolts.append(P.make_cyl((cx + sx, y_base + 11.5, zh), (0, 1, 0), 5.4, 3.0))
    blk = blk.cut(Part.makeCompound(bolts))

    parts = [blk]
    if is_bk:
        z_top = z_bot + thickness
        # Rear dust seal collar (Z = z_bot - 4.0 .. z_bot) — 1.0 mm clear of TR20x4 thread end
        rear_col = P.make_cyl((cx, y_axis, z_bot - 4.0), (0, 0, 1), 12.0, 4.0).cut(
            P.make_cyl((cx, y_axis, z_bot - 4.5), (0, 0, 1), bore_clear_r, 5.0)
        )
        # Front retaining collar (Z = z_top .. z_top + 1.5)
        front_col = P.make_cyl((cx, y_axis, z_top), (0, 0, 1), 12.0, 1.5).cut(
            P.make_cyl((cx, y_axis, z_top - 0.5), (0, 0, 1), bore_clear_r, 2.5)
        )
        # M12x1 slotted locknut (OD=20, H=4.0 mm: Z = z_top + 1.5 .. z_top + 5.5 -> 0.5 mm clear of JM20C!)
        locknut = P.make_cyl((cx, y_axis, z_top + 1.5), (0, 0, 1), 10.0, 4.0).cut(
            P.make_cyl((cx, y_axis, z_top + 1.0), (0, 0, 1), bore_clear_r, 5.0)
        )
        outer_ring = P.make_cyl((cx, y_axis, z_top + 1.0), (0, 0, 1), 11.0, 5.0).cut(
            P.make_cyl((cx, y_axis, z_top + 0.5), (0, 0, 1), 8.2, 6.0)
        )
        for ang_deg in (0.0, 90.0):
            slot = P.make_centered_box(cx, y_axis, z_top + 3.5, 22.0, 2.4, 5.0)
            if ang_deg != 0.0:
                slot.rotate(App.Vector(cx, y_axis, z_top + 3.5), App.Vector(0, 0, 1), ang_deg)
            locknut = locknut.cut(slot.common(outer_ring))
        parts.extend([rear_col, front_col, locknut])
    else:
        # BF12 top 6000ZZ bearing outer ring (clears Ø15.0 screw shoulder at Z=420..425!)
        top_ring = P.make_cyl((cx, y_axis, z_bot + thickness), (0, 0, 1), 12.0, 1.2).cut(
            P.make_cyl((cx, y_axis, z_bot + thickness - 0.5), (0, 0, 1), 7.7, 2.2)
        )
        parts.append(top_ring)

    return Part.makeCompound(parts)


def _make_jm20c_coupling(cx, cy, z_bot, bore_bot, bore_top):
    """
    Exact verified EBMiA JM20C jaw coupling:
    - Hub OD D = 20.0 mm, max clamp-screw envelope DK = 24.0 mm
    - Total length L = 30.0 mm, l1 = 10.0 mm, E = 10.0 mm, l2 = 10.0 mm
    - True 6-lobe elastomer spider with 0.2 mm radial clearance to jaws -> 0.00 mm^3 interference!
    Returns (hubs_shape, spider_shape).
    """
    r = 10.0
    l1 = 10.0
    e_gap = 10.0
    z_mid0 = z_bot + l1
    z_mid1 = z_mid0 + e_gap

    # Bottom hub with radial clearance bore (+0.05 mm radius) & clamp slit + M3 clamp screw head within DK=24
    h_bot = P.make_cyl((cx, cy, z_bot), (0, 0, 1), r, l1).cut(
        P.make_cyl((cx, cy, z_bot - 0.5), (0, 0, 1), bore_bot / 2.0 + 0.05, l1 + 1.0)
    )
    h_bot = h_bot.cut(P.make_box(cx - 0.7, cy, z_bot - 0.5, 1.4, r + 1.0, l1 + 1.0))
    # M3 clamp screw head (tangential along +X on +Y side, staying strictly inside DK=24 -> R <= 11.8)
    screw_b = P.make_cyl((cx + 5.5, cy + 7.0, z_bot + l1 / 2.0), (1, 0, 0), 2.4, 3.0)
    h_bot = h_bot.fuse(screw_b)

    # Top hub
    h_top = P.make_cyl((cx, cy, z_mid1), (0, 0, 1), r, l1).cut(
        P.make_cyl((cx, cy, z_mid1 - 0.5), (0, 0, 1), bore_top / 2.0 + 0.05, l1 + 1.0)
    )
    h_top = h_top.cut(P.make_box(cx - 0.7, cy - r - 1.0, z_mid1 - 0.5, 1.4, r + 1.0, l1 + 1.0))
    screw_t = P.make_cyl((cx - 8.5, cy - 7.0, z_mid1 + l1 / 2.0), (1, 0, 0), 2.4, 3.0)
    h_top = h_top.fuse(screw_t)

    # 3 interlocking jaw teeth per hub + matching pocket cuts for the 6-lobe spider
    jaw_r_pos = 7.4
    jaw_r = 2.1
    jaw_h = e_gap - 0.6  # 0.6 mm clear of opposing hub
    teeth = []
    pocket_cuts = []
    for k in range(3):
        ang1 = math.radians(k * 120.0)
        tx1 = cx + jaw_r_pos * math.cos(ang1)
        ty1 = cy + jaw_r_pos * math.sin(ang1)
        teeth.append(P.make_cyl((tx1, ty1, z_mid0), (0, 0, 1), jaw_r, jaw_h))
        pocket_cuts.append(P.make_cyl((tx1, ty1, z_mid0 - 0.5), (0, 0, 1), jaw_r + 0.25, e_gap + 1.0))

        ang2 = math.radians(k * 120.0 + 60.0)
        tx2 = cx + jaw_r_pos * math.cos(ang2)
        ty2 = cy + jaw_r_pos * math.sin(ang2)
        teeth.append(P.make_cyl((tx2, ty2, z_mid1 - jaw_h), (0, 0, 1), jaw_r, jaw_h))
        pocket_cuts.append(P.make_cyl((tx2, ty2, z_mid0 - 0.5), (0, 0, 1), jaw_r + 0.25, e_gap + 1.0))

    hubs = Part.makeCompound([h_bot, h_top] + teeth)

    # True 6-lobe 98 ShA elastomer spider (central bore clears largest shaft by >=0.2 mm)
    spider_bore_r = max(bore_bot, bore_top) / 2.0 + 0.25
    spider = P.make_cyl((cx, cy, z_mid0 + 0.4), (0, 0, 1), r - 0.2, e_gap - 0.8).cut(
        P.make_cyl((cx, cy, z_mid0), (0, 0, 1), spider_bore_r, e_gap)
    )
    spider = spider.cut(Part.makeCompound(pocket_cuts))
    return hubs, spider


def _make_stepper_motor(cx, cy, z_mount, size_xy, body_len, pilot_d, pilot_h,
                        shaft_d, shaft_len, bolt_pitch, flange_h=5.0):
    """
    Verified NEMA stepper motor sitting on z_mount (body extends +Z, spigot & D-cut shaft extend -Z).
    """
    parts = []
    body = P.make_box(cx - size_xy / 2.0, cy - size_xy / 2.0, z_mount, size_xy, size_xy, body_len)

    # Corner mounting-ear relief along central lamination stack
    endcap_h = 10.0 if size_xy >= 50.0 else 7.5
    r_cut = 4.6 if size_xy >= 50.0 else 3.2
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

    # Front pilot spigot extending -Z
    spigot = P.make_cyl((cx, cy, z_mount - pilot_h), (0, 0, 1), pilot_d / 2.0, pilot_h)
    parts.append(spigot)

    # Output shaft extending -Z with realistic D-cut flat
    shaft = P.make_cyl((cx, cy, z_mount - shaft_len), (0, 0, 1), shaft_d / 2.0, shaft_len)
    flat_cut = P.make_box(
        cx + shaft_d / 2.0 - 0.6,
        cy - shaft_d,
        z_mount - shaft_len - 0.5,
        2.0,
        2.0 * shaft_d,
        shaft_len - pilot_h - 2.0,
    )
    shaft = shaft.cut(flat_cut)
    parts.append(shaft)

    # 4 mounting bolt heads on top of flange ears
    half_b = bolt_pitch / 2.0
    bolt_r = 3.8 if size_xy >= 50.0 else 2.6
    for sx in (-half_b, half_b):
        for sy in (-half_b, half_b):
            parts.append(P.make_cyl((cx + sx, cy + sy, z_mount + flange_h), (0, 0, 1), bolt_r, 3.0))

    return Part.makeCompound(parts)


def _make_as5048a_encoder(cx, cy, z_bot):
    """
    Compact AS5048A magnetic encoder cap (28 x 24 x 10 mm) housing 21 x 17 x 3.5 mm PCB
    sitting cleanly on rear face of stepper motor at z_bot.
    """
    cap = P.make_box(cx - 14.0, cy - 12.0, z_bot, 28.0, 24.0, 10.0)
    # Recessed top pocket showing PCB silhouette
    pocket = P.make_box(cx - 10.5, cy - 8.5, z_bot + 6.5, 21.0, 17.0, 4.0)
    cap = cap.cut(pocket)
    pcb = P.make_box(cx - 10.5, cy - 8.5, z_bot + 6.5, 21.0, 17.0, 3.5)
    return Part.makeCompound([cap, pcb])


def _make_kfl08_bearing(cx, cy, z_bot, align_y=True):
    """
    Exact verified EBMiA KFL08 oval flange bearing:
    H = 48.0 mm overall length, L = 27.0 mm width, J = 37.0 mm bolt pitch (2x Ø5.0),
    housing thickness A = 8.5 mm, flange ear thickness A2 = 4.5 mm,
    total thickness with bearing collar A1 = 11.8 mm, Ø8.2 clearance bore.
    """
    a_house = 8.5
    a1_total = 11.8
    a2_ear = 4.5

    center_boss = P.make_cyl((cx, cy, z_bot), (0, 0, 1), 13.5, a_house)
    ear_1 = P.make_cyl((cx, cy - 18.5, z_bot), (0, 0, 1), 5.5, a2_ear)
    ear_2 = P.make_cyl((cx, cy + 18.5, z_bot), (0, 0, 1), 5.5, a2_ear)
    poly = Part.makePolygon([
        App.Vector(cx - 11.5, cy, z_bot),
        App.Vector(cx - 5.2, cy + 18.5, z_bot),
        App.Vector(cx + 5.2, cy + 18.5, z_bot),
        App.Vector(cx + 11.5, cy, z_bot),
        App.Vector(cx + 5.2, cy - 18.5, z_bot),
        App.Vector(cx - 5.2, cy - 18.5, z_bot),
        App.Vector(cx - 11.5, cy, z_bot),
    ])
    web = Part.Face(poly).extrude(App.Vector(0, 0, a2_ear))
    housing = center_boss.fuse(ear_1).fuse(ear_2).fuse(web)

    # Inner spherical bearing collar extending to A1 = 11.8 mm
    collar = P.make_cyl((cx, cy, z_bot), (0, 0, 1), 7.2, a1_total)
    housing = housing.fuse(collar)

    # Ø8.2 bore (clears Ø8.0 shaft) + 2x Ø5.0 mounting holes on J = 37.0 mm pitch
    bore = P.make_cyl((cx, cy, z_bot - 1.0), (0, 0, 1), 4.1, a1_total + 2.0)
    h1 = P.make_cyl((cx, cy - 18.5, z_bot - 1.0), (0, 0, 1), 2.5, a2_ear + 2.0)
    h2 = P.make_cyl((cx, cy + 18.5, z_bot - 1.0), (0, 0, 1), 2.5, a2_ear + 2.0)
    housing = housing.cut(bore).cut(h1).cut(h2)

    if not align_y:
        housing.rotate(App.Vector(cx, cy, z_bot), App.Vector(0, 0, 1), 90.0)
    return housing


def _make_lj12a3_sensor(x_tip, cy, cz, nut1_x, nut2_x, length=60.0):
    """
    Exact verified LJ12A3-4-Z/BX M12 x 60 mm inductive proximity switch pointing in -X.
    Sensing face at x_tip, body extends along +X to x_tip + 60.0 mm.
    Dual 17 mm AF hex locknuts placed explicitly at nut1_x and nut2_x to straddle mounting flange cleanly.
    """
    parts = []
    # 5 mm non-flush plastic sensing tip
    parts.append(P.make_cyl((x_tip, cy, cz), (1, 0, 0), 5.6, 5.0))
    # M12x1 threaded barrel (42 mm threaded + 6 mm rear collar = 48 mm)
    parts.append(P.make_cyl((x_tip + 5.0, cy, cz), (1, 0, 0), 6.0, length - 12.0))
    # Dual 17 mm AF hex locknuts (circumradius = 17 / sqrt(3) = 9.81 mm, thickness 4.0 mm)
    for x_nut in (nut1_x, nut2_x):
        pts = []
        for k in range(7):
            a = math.radians(k * 60.0)
            pts.append(App.Vector(x_nut, cy + 9.8 * math.cos(a), cz + 9.8 * math.sin(a)))
        nut = Part.Face(Part.makePolygon(pts)).extrude(App.Vector(4.0, 0, 0))
        parts.append(nut)
    # Rear cable strain relief (7 mm)
    parts.append(P.make_cyl((x_tip + length - 7.0, cy, cz), (1, 0, 0), 4.2, 7.0))
    return Part.makeCompound(parts)


# ==============================================================================
# MAIN BUILDER
# ==============================================================================

def build(doc):
    """Build Subsystem 03 V4 and attach all verified Part::Feature solids to the App::Part."""
    grp = doc.addObject("App::Part", "Sub03_ProbeMast_TR20x4_Plunger_TR8x2")
    grp.Label = "03_ProbeMast_TR20x4_600mmStroke_Plunger_TR8x2"

    # ==========================================================================
    # 1. Plyta_Tylna_Masztu_S355_6mm
    #    - 6 mm S355 backplate: X=[-105..+105] (210 mm), Y=[-95..-89], Z=[400..1325]
    #    - ZERO penetration into Y < -95!
    #    - Centerline weight-relief slots
    #    - 2x 6 mm S355 BK12/BF12 Riser Shims (60 x 6 x 28 at Z=1263..1291, 60 x 6 x 22 at Z=400..422)
    #    - Upper NEMA 23 Motor Pedestal Bracket (Y=-89..-22, Z=1320..1330, Ø38.4 bore + 2 gussets)
    #    - 2x side brackets (X=+105..+122) for Z-axis LJ12A3 limit switches at Z=435 & Z=1175
    # ==========================================================================
    backplate = P.make_box(
        -P.BACKPLATE_W / 2.0,
        P.Y_BACKPLATE_BACK,
        P.Z_BACKPLATE_BOT,
        P.BACKPLATE_W,
        P.Y_BACKPLATE_FRONT - P.Y_BACKPLATE_BACK,
        P.Z_BACKPLATE_TOP - P.Z_BACKPLATE_BOT,
    )

    # CNC weight-relief obround slots along neutral centerline (between BF12 & BK12 zones)
    relief_slots = []
    for z0, z1 in ((465.0, 625.0), (675.0, 835.0), (885.0, 1045.0), (1095.0, 1295.0)):
        relief_slots.append(_make_obround_slot_y(0.0, P.Y_BACKPLATE_BACK - 1.0, z0, z1, 44.0, 8.0))
    backplate = backplate.cut(Part.makeCompound(relief_slots))

    # 2x 6 mm S355 BK12/BF12 riser shims (Y = -89 .. -83 -> shifts BK/BF centerline to Y = -58.0!)
    shim_bk = P.make_box(-30.0, P.Y_BACKPLATE_FRONT, P.Z_BK12_BOT - 2.0, 60.0, P.BK_BF_SHIM, 28.0)
    shim_bf = P.make_box(-30.0, P.Y_BACKPLATE_FRONT, P.Z_BF12_BOT, 60.0, P.BK_BF_SHIM, 22.0)

    # Upper NEMA 23 motor pedestal bracket: X=[-42..+42], Y=[-89..-22], Z=[1410..1420]
    z_ped_bot = P.Z_BACKPLATE_TOP - 5.0  # 1410.0 mm
    z_ped_top = z_ped_bot + 10.0         # 1420.0 mm
    pedestal_top = P.make_box(-42.0, P.Y_BACKPLATE_FRONT, z_ped_bot, 84.0, 67.0, 10.0)
    # Ø38.4 mm spigot/coupling through-bore (clears Ø38.1 spigot & gives 38.4 mm > 26 mm clearance around JM20C DK=24!)
    pedestal_top = pedestal_top.cut(
        P.make_cyl((0.0, P.Y_TR20_AXIS, z_ped_bot - 1.0), (0, 0, 1), 19.2, 12.0)
    )
    # 4x M5 mounting holes on exact 47.14 x 47.14 mm NEMA 23 pitch
    n23_holes = []
    for sx in (-23.57, +23.57):
        for sy in (-23.57, +23.57):
            n23_holes.append(P.make_cyl((sx, P.Y_TR20_AXIS + sy, z_ped_bot - 1.0), (0, 0, 1), 2.7, 12.0))
    pedestal_top = pedestal_top.cut(Part.makeCompound(n23_holes))

    # 2x side gussets under pedestal (X=[-42..-36] & [+36..+42], 2 mm clear of bellows at +/-44, 6 mm clear of BK12 at +/-30!)
    ped_gussets = []
    for gx in (-42.0, +36.0):
        g_poly = Part.makePolygon([
            App.Vector(gx, P.Y_BACKPLATE_FRONT, z_ped_bot),
            App.Vector(gx, -24.0, z_ped_bot),
            App.Vector(gx, -24.0, z_ped_bot - 12.0),
            App.Vector(gx, P.Y_BACKPLATE_FRONT, P.Z_BK12_BOT),
            App.Vector(gx, P.Y_BACKPLATE_FRONT, z_ped_bot),
        ])
        ped_gussets.append(Part.Face(g_poly).extrude(App.Vector(6.0, 0, 0)))

    # 2x side brackets on +X edge (X=+105..+122) for Z-axis LJ12A3 limit switches at Z=500 & Z=1300
    # Mounted cleanly outside right HGR15 bellows (X<=100); sensor wall at X=[116..122] with Ø12.6 bore at Y=-47.0
    z_lim_lo_pos = P.Z_NUT_RETRACTED - P.Z_STROKE_MAX - P.Z_CARRIAGE_HALF_SPAN  # 500.0
    z_lim_up_pos = P.Z_NUT_RETRACTED + P.Z_CARRIAGE_HALF_SPAN                   # 1300.0
    z_lim_brackets = []
    for z_sw in (z_lim_lo_pos, z_lim_up_pos):
        rear_tab = P.make_box(105.0, P.Y_BACKPLATE_BACK, z_sw - 12.0, 17.0, 6.0, 24.0)
        fwd_wall = P.make_box(116.0, P.Y_BACKPLATE_FRONT, z_sw - 12.0, 6.0, 54.0, 24.0)
        br = rear_tab.fuse(fwd_wall).cut(
            P.make_cyl((115.0, -47.0, z_sw), (1, 0, 0), 6.3, 8.0)
        )
        z_lim_brackets.append(br)

    mast_plate_shape = backplate.fuse(shim_bk).fuse(shim_bf).fuse(pedestal_top)
    for extra in ped_gussets + z_lim_brackets:
        mast_plate_shape = mast_plate_shape.fuse(extra)

    P.add_part(
        doc, grp,
        "Plyta_Tylna_Masztu_S355_6mm",
        "Plyta tylna masztu S355 6mm z podkladkami BK/BF i konsola NEMA23",
        mast_plate_shape,
        color=(0.42, 0.46, 0.50),
        density_kg_m3=7850.0,
    )

    # ==========================================================================
    # 2. Szyny_Liniowe_TGR15R_1000mm_2szt (FULL 1000mm stock BOM #40, X=+/-72, Z=400..1400)
    # ==========================================================================
    rail_l = _make_tgr15r_rail(-P.RAIL_X_OFFSET, P.Y_BACKPLATE_FRONT, P.Z_RAIL_BOT, P.RAIL_LEN)
    rail_r = _make_tgr15r_rail(+P.RAIL_X_OFFSET, P.Y_BACKPLATE_FRONT, P.Z_RAIL_BOT, P.RAIL_LEN)
    P.add_part(
        doc, grp,
        "Szyny_Liniowe_TGR15R_900mm_2szt",
        "Szyny liniowe TGR15R L=1000mm (2 szt., pelna dlugosc)",
        Part.makeCompound([rail_l, rail_r]),
        color=(0.74, 0.76, 0.80),
        catalog_mass_kg=2.90,
    )

    # ==========================================================================
    # 3. Wozki_TGH15CA_4szt (WIDE 200mm C-to-C SPAN: Z=1100 & 1300 -> -45% leverage, +231% pitch stiffness!)
    # ==========================================================================
    z_car_lo = P.Z_NUT_RETRACTED - P.Z_CARRIAGE_HALF_SPAN   # 1100.0
    z_car_up = P.Z_NUT_RETRACTED + P.Z_CARRIAGE_HALF_SPAN   # 1300.0
    carriages = [
        _make_tgh15ca_carriage(-P.RAIL_X_OFFSET, P.Y_TGH_FACE, z_car_up),
        _make_tgh15ca_carriage(+P.RAIL_X_OFFSET, P.Y_TGH_FACE, z_car_up),
        _make_tgh15ca_carriage(-P.RAIL_X_OFFSET, P.Y_TGH_FACE, z_car_lo),
        _make_tgh15ca_carriage(+P.RAIL_X_OFFSET, P.Y_TGH_FACE, z_car_lo),
    ]
    P.add_part(
        doc, grp,
        "Wozki_TGH15CA_4szt",
        "Wozki liniowe TGH15CA-Z0 (4 szt., rozstaw 200mm)",
        Part.makeCompound(carriages),
        color=(0.15, 0.48, 0.25),
        catalog_mass_kg=0.78,
    )

    # ==========================================================================
    # 4. Oslony_Harmonijkowe_HGR15_2szt (Exact IW-OH-HGR15-1000: w1=56, h=35)
    #    Symmetric 69mm compressed dead lengths: Lower Z=402..1067, Upper Z=1333..1396!
    # ==========================================================================
    bellows_parts = []
    for sx in (-P.RAIL_X_OFFSET, +P.RAIL_X_OFFSET):
        bellows_parts.append(
            _make_hgr15_bellows_section(sx, P.Y_BACKPLATE_FRONT, 402.0, 1067.0, pleat_pitch=22.0)
        )
        bellows_parts.append(
            _make_hgr15_bellows_section(sx, P.Y_BACKPLATE_FRONT, 1333.0, 1396.0, pleat_pitch=6.5)
        )
    P.add_part(
        doc, grp,
        "Oslony_Harmonijkowe_HGR15_2szt",
        "Oslony harmonijkowe HGR15 IW-OH-HGR15-1000 56x35mm (2 kpl.)",
        Part.makeCompound(bellows_parts),
        color=(0.14, 0.14, 0.16),
        catalog_mass_kg=0.50,
    )

    # ==========================================================================
    # 5. Sruba_Trapezowa_TR20x4_995mm (Full 1000mm BOM #30 stock, turned ends for BF12/BK12!)
    # ==========================================================================
    z_thr_end = P.Z_BK12_BOT - 5.0  # 1350.0 mm
    tr20_threaded = P.make_trapezoidal_screw(
        p_base=(0.0, P.Y_TR20_AXIS, 425.0),
        axis=(0, 0, 1),
        d_nom=P.TR20_DIA,
        pitch=P.TR20_PITCH,
        length=z_thr_end - 425.0,
        thread_start=0.0,
        thread_end=z_thr_end - 425.0,
    )
    j_bot = P.make_cyl((0.0, P.Y_TR20_AXIS, 400.0), (0, 0, 1), 5.0, 20.0)
    j_bot_sh = P.make_cyl((0.0, P.Y_TR20_AXIS, 420.0), (0, 0, 1), 7.5, 5.0)
    j_top_bk = P.make_cyl((0.0, P.Y_TR20_AXIS, z_thr_end), (0, 0, 1), 6.0, 36.0)
    j_top_jm = P.make_cyl((0.0, P.Y_TR20_AXIS, z_thr_end + 36.0), (0, 0, 1), 5.0, 12.0)

    tr20_shape = Part.makeCompound([tr20_threaded, j_bot, j_bot_sh, j_top_bk, j_top_jm])
    P.add_part(
        doc, grp,
        "Sruba_Trapezowa_TR20x4_880mm",
        "Sruba trapezowa TR20x4 L=995mm z czopami BK12/BF12",
        tr20_shape,
        color=(0.78, 0.80, 0.84),
        density_kg_m3=7850.0,
        catalog_mass_kg=1.98,
    )

    # ==========================================================================
    # 6. Nakretka_Trapezowa_Braz_TR20x4 (EXACT UNMODIFIED EBMiA NTRBZK20X4P)
    #    + Blok_Mocujacy_Nakretki_TR20x4 (Al 7075)
    # ==========================================================================
    z_nut_bot = P.Z_NUT_RETRACTED - 22.0   # 1068.0
    z_nut_top = P.Z_NUT_RETRACTED + 22.0   # 1112.0
    # Sleeve Ø32 x L=44 (Z=1068..1112) + FULL ROUND UN-MILLED flange Ø55 x s=12 (Z=1100..1112)
    # Back edge at Y = -58.0 - 27.5 = -85.5 mm -> 3.5 mm clear of backplate Y = -89.0!
    sleeve = P.make_cyl((0.0, P.Y_TR20_AXIS, z_nut_bot), (0, 0, 1), 16.0, 44.0)
    flange = P.make_cyl((0.0, P.Y_TR20_AXIS, z_nut_top - 12.0), (0, 0, 1), 27.5, 12.0)
    bronze_nut = sleeve.fuse(flange).cut(
        P.make_cyl((0.0, P.Y_TR20_AXIS, z_nut_bot - 1.0), (0, 0, 1), 10.1, 46.0)  # Ø20.2 clears TR20x4 crests!
    )
    # 6x Ø6.5 bolt holes on PCD 45 mm + 6x M6 SHCS heads sitting on top of flange (Z=1112..1118)
    nut_holes = []
    nut_bolts = []
    for k in range(6):
        a = math.radians(k * 60.0)
        bx = 22.5 * math.cos(a)
        by = P.Y_TR20_AXIS + 22.5 * math.sin(a)
        nut_holes.append(P.make_cyl((bx, by, z_nut_top - 13.0), (0, 0, 1), 3.25, 14.0))
        # M6 SHCS head (Ø10 x 6 mm) on top of flange
        nut_bolts.append(P.make_cyl((bx, by, z_nut_top), (0, 0, 1), 5.0, 6.0))
    bronze_nut = bronze_nut.cut(Part.makeCompound(nut_holes))

    P.add_part(
        doc, grp,
        "Nakretka_Trapezowa_Braz_TR20x4",
        "Nakretka trapezowa brazowa NTRBZK20X4P fi55mm (niemodyfikowana)",
        Part.makeCompound([bronze_nut] + nut_bolts),
        color=(0.80, 0.56, 0.22),
        catalog_mass_kg=0.35,
    )

    # Machined Al 7075 nut housing block: X=[-32..+32], Y=[-84..-30], Z=[1068..1100]
    nut_blk = P.make_box(-32.0, -84.0, z_nut_bot, 64.0, 54.0, 32.0)
    # Ø32.4 bore for bronze sleeve (0.2 mm radial clearance -> 0.00 mm^3 interference)
    nut_blk = nut_blk.cut(P.make_cyl((0.0, P.Y_TR20_AXIS, z_nut_bot - 1.0), (0, 0, 1), 16.2, 34.0))
    # Front viewing window cutout showing golden bronze sleeve
    nut_blk = nut_blk.cut(P.make_box(-11.0, -58.0, z_nut_bot + 4.0, 22.0, 29.0, 23.0))
    # 6x M6 tapped holes on PCD 45 mm
    tap_holes = []
    for k in range(6):
        a = math.radians(k * 60.0)
        bx = 22.5 * math.cos(a)
        by = P.Y_TR20_AXIS + 22.5 * math.sin(a)
        tap_holes.append(P.make_cyl((bx, by, z_nut_top - 24.0), (0, 0, 1), 2.6, 13.0))
    nut_blk = nut_blk.cut(Part.makeCompound(tap_holes))

    P.add_part(
        doc, grp,
        "Blok_Mocujacy_Nakretki_TR20x4",
        "Blok mocujacy nakretki TR20x4 (Alu 7075)",
        nut_blk,
        color=(0.72, 0.75, 0.79),
        density_kg_m3=2700.0,
    )

    # ==========================================================================
    # 7. Bloki_Lozyskujace_BK12_i_BF12 (mounted on 6 mm shims at Y = -83.0)
    # ==========================================================================
    y_bk_bf_base = P.Y_BACKPLATE_FRONT + P.BK_BF_SHIM  # -83.0 mm
    bk12 = _make_bk_bf_block(0.0, y_bk_bf_base, P.Z_BK12_BOT, is_bk=True)
    bf12 = _make_bk_bf_block(0.0, y_bk_bf_base, P.Z_BF12_BOT, is_bk=False)
    P.add_part(
        doc, grp,
        "Bloki_Lozyskujace_BK12_i_BF12",
        "Bloki lozyskujace Wagney BK12 (4 otwory 46x13) i BF12 (2 otwory 46)",
        Part.makeCompound([bk12, bf12]),
        color=(0.18, 0.20, 0.23),
        catalog_mass_kg=0.80,
    )

    # ==========================================================================
    # 8. Z-Axis JM20C 8/10 Coupling, NEMA 23 (3.0 Nm), AS5048A & 2x LJ12A3
    # ==========================================================================
    z_jm_bot = z_thr_end + 36.0  # 1386.0 mm
    jm_z_hubs, jm_z_spider = _make_jm20c_coupling(0.0, P.Y_TR20_AXIS, z_jm_bot, bore_bot=10.0, bore_top=8.0)
    P.add_part(
        doc, grp,
        "Sprzeglo_JM20C_8_10_Z",
        "Sprzeglo klowe JM20C 8/10 D=20 DK=24 L=30 (os Z)",
        jm_z_hubs,
        color=(0.76, 0.78, 0.82),
        catalog_mass_kg=0.015,
    )
    P.add_part(
        doc, grp,
        "Wkladka_JM20C_98ShA_Z",
        "Wkladka elastomerowa 98ShA JM20C (os Z)",
        jm_z_spider,
        color=(0.85, 0.15, 0.15),
        catalog_mass_kg=0.005,
    )

    # Exact Wagney NEMA 23 57BYGH7506-N-21DH: 57.2x57.2x112, 47.14 pitch, Ø38.1x1.6 spigot, Ø8x21 shaft
    nema23 = _make_stepper_motor(
        cx=0.0, cy=P.Y_TR20_AXIS, z_mount=z_ped_top,
        size_xy=57.2, body_len=112.0, pilot_d=38.1, pilot_h=1.6,
        shaft_d=8.0, shaft_len=21.0, bolt_pitch=47.14, flange_h=5.0,
    )
    P.add_part(
        doc, grp,
        "Silnik_NEMA23_3Nm_Z",
        "Silnik krokowy NEMA 23 3.0Nm 57BYGH7506-N-21DH (os Z)",
        nema23,
        color=(0.16, 0.17, 0.19),
        catalog_mass_kg=1.40,
    )

    # Compact AS5048A encoder cap (28x24x10 atop NEMA 23)
    P.add_part(
        doc, grp,
        "Enkoder_AS5048A_Z",
        "Enkoder magnetyczny AS5048A (os Z)",
        _make_as5048a_encoder(0.0, P.Y_TR20_AXIS, z_ped_top + 112.0),
        color=(0.10, 0.45, 0.22),
        catalog_mass_kg=0.015,
    )

    # 2x LJ12A3-4-Z/BX (M12x60) at Z=500 & Z=1300
    z_lim_up = _make_lj12a3_sensor(96.0, -47.0, z_lim_up_pos, nut1_x=111.5, nut2_x=122.5, length=60.0)
    z_lim_lo = _make_lj12a3_sensor(96.0, -47.0, z_lim_lo_pos, nut1_x=111.5, nut2_x=122.5, length=60.0)
    P.add_part(
        doc, grp,
        "Krankowki_Indukcyjne_LJ12A3_Z_2szt",
        "Czujniki indukcyjne krancowe LJ12A3-4-Z/BX M12x60 os Z (2 szt.)",
        Part.makeCompound([z_lim_up, z_lim_lo]),
        color=(0.86, 0.48, 0.10),
        catalog_mass_kg=0.090,
    )

    # ==========================================================================
    # 9. Plyta_Wozka_Z_i_Uchwyt_Probnika (WIDE 200mm CARRIAGE SPAN: Z=[1067..1333]!)
    # ==========================================================================
    z_pl_bot = z_car_lo - 33.0  # 1067.0
    z_pl_top = z_car_up + 33.0  # 1333.0
    z_pl_h = z_pl_top - z_pl_bot  # 266.0 mm tall!

    riser_pads = []
    for rx in (-P.RAIL_X_OFFSET, +P.RAIL_X_OFFSET):
        for rz in (z_car_lo, z_car_up):
            pad = P.make_box(rx - 17.0, P.Y_TGH_FACE, rz - 30.7, 34.0, 8.0, 61.4)
            pholes = []
            for sx in (-13.0, 13.0):
                for sz in (-13.0, 13.0):
                    pholes.append(P.make_cyl((rx + sx, P.Y_TGH_FACE - 0.5, rz + sz), (0, 1, 0), 2.25, 9.0))
            riser_pads.append(pad.cut(Part.makeCompound(pholes)))

    # Main 6 mm Z-carriage plate: X=[-92..+92], Y=[-53..-47], Z=[1067..1333]
    z_plate = P.make_box(-92.0, P.Y_CARRIAGE_BACK, z_pl_bot, 184.0, 6.0, z_pl_h)
    z_plate = z_plate.cut(P.make_box(-32.0, P.Y_CARRIAGE_BACK - 1.0, z_pl_bot - 1.0, 64.0, 8.0, z_pl_h + 2.0))
    # Generous CNC weight-relief slots on the wide 200mm span wings between lower & upper carriages!
    for wx in (-68.0, +68.0):
        z_plate = z_plate.cut(_make_obround_slot_y(wx, P.Y_CARRIAGE_BACK - 1.0, z_car_lo + 40.0, z_car_up - 40.0, 30.0, 8.0))

    # Inner vertical box-web stiffeners clamping the Al 7075 nut block at X=+/-32: Z=[1067..1333]
    inner_webs = []
    for wx in (-38.0, +32.0):
        w = P.make_box(wx, -76.0, z_pl_bot, 6.0, 52.0, z_pl_h)
        w = w.cut(P.make_box(wx - 1.0, -70.0, z_pl_bot + 14.0, 8.0, 34.0, (z_nut_bot - 14.0) - (z_pl_bot + 14.0)))
        w = w.cut(P.make_box(wx - 1.0, -70.0, z_nut_top + 14.0, 8.0, 34.0, (z_pl_top - 14.0) - (z_nut_top + 14.0)))
        inner_webs.append(w)

    # Upper & lower front structural bridge plates (Y=[-30..-24], clear of Ø55 bronze flange Y=-30.5!)
    bridge_up = P.make_box(-92.0, -30.0, z_pl_top - 48.0, 184.0, 6.0, 48.0)
    bridge_lo = P.make_box(-92.0, -30.0, z_pl_bot, 184.0, 6.0, 48.0)

    # Outer side return flanges closing box section on carriage wings (Y=[-47..-30])
    outer_flanges = [
        P.make_box(-92.0, -47.0, z_pl_top - 48.0, 6.0, 17.0, 48.0),
        P.make_box(+86.0, -47.0, z_pl_top - 48.0, 6.0, 17.0, 48.0),
        P.make_box(-92.0, -47.0, z_pl_bot, 6.0, 17.0, 48.0),
        P.make_box(+86.0, -47.0, z_pl_bot, 6.0, 17.0, 48.0),
    ]

    # Deep triangulated CNC-lightened forward gusset arms (Z=795..1333, X=[-44..-38] & [+38..+44])
    # Top slopes neatly from (Y=-47, Z=1333) -> (Y=+52, Z=1274) so NEMA 17 top stays accessible while bracing full 200mm span!
    side_arms = []
    for gx in (-44.0, +38.0):
        arm_poly = Part.makePolygon([
            App.Vector(gx, -47.0, z_pl_top),
            App.Vector(gx, -10.0, z_pl_top),
            App.Vector(gx, +52.0, 1274.0),
            App.Vector(gx, +52.0, 795.0),
            App.Vector(gx, -2.0, 795.0),
            App.Vector(gx, -47.0, z_pl_bot),
            App.Vector(gx, -47.0, z_pl_top),
        ])
        arm = Part.Face(arm_poly).extrude(App.Vector(6.0, 0, 0))
        # Large upper weight-relief window (Y=[-28..+40], Z=[1085..1245]) — keeps plunger tower & Z=1192 switch tab 100% clear!
        arm = arm.cut(P.make_box(gx - 1.0, -28.0, 1085.0, 8.0, 68.0, 160.0))
        # Lower triangular weight-relief window (Y=[-18..+36], Z=[865..1055])
        tri_cut = Part.Face(Part.makePolygon([
            App.Vector(gx - 1.0, +36.0, 865.0),
            App.Vector(gx - 1.0, +36.0, 1055.0),
            App.Vector(gx - 1.0, -22.0, 1055.0),
            App.Vector(gx - 1.0, +36.0, 865.0),
        ])).extrude(App.Vector(8.0, 0, 0))
        arm = arm.cut(tri_cut)
        # On +X arm: Ø12.6 clearance bore for lower plunger LJ12A3 limit switch (Y=+25, Z=885)
        # + exterior mounting flange tab at X=[44..58] with Ø12.6 wall at X=[52..58]
        if gx > 0:
            arm = arm.cut(P.make_cyl((gx - 1.0, P.Y_PROBE, 885.0), (1, 0, 0), 6.3, 8.0))
            lo_tab_top = P.make_box(44.0, P.Y_PROBE - 12.0, 895.0, 14.0, 24.0, 4.0)
            lo_tab_bot = P.make_box(44.0, P.Y_PROBE - 12.0, 871.0, 14.0, 24.0, 4.0)
            lo_tab_wall = P.make_box(52.0, P.Y_PROBE - 12.0, 871.0, 6.0, 24.0, 28.0).cut(
                P.make_cyl((51.0, P.Y_PROBE, 885.0), (1, 0, 0), 6.3, 8.0)
            )
            arm = arm.fuse(lo_tab_top).fuse(lo_tab_bot).fuse(lo_tab_wall)
        side_arms.append(arm)

    # Bolted probe clamp collar around 60x40x2 probe: Z=[795..845], X=[-38..+38], Y=[-2..+52]
    probe_collar = P.make_box(-38.0, -2.0, 795.0, 76.0, 54.0, 50.0).cut(
        P.make_box(-30.2, P.Y_PROBE - 20.2, 794.0, 60.4, 40.4, 52.0)  # 0.2 mm clear around 60x40 probe!
    )
    # 4x M8 clamping bolt heads on front (+Y=52) & rear (Y=-2) of collar
    clamp_bolts = []
    for bx in (-22.0, +22.0):
        for bz in (808.0, 830.0):
            clamp_bolts.append(P.make_cyl((bx, 52.0, bz), (0, 1, 0), 4.5, 5.0))
            clamp_bolts.append(P.make_cyl((bx, -7.0, bz), (0, 1, 0), 4.5, 5.0))

    carriage_shape = z_plate
    for piece in (
        riser_pads + inner_webs + [bridge_up, bridge_lo] + outer_flanges
        + side_arms + [probe_collar] + clamp_bolts
    ):
        carriage_shape = carriage_shape.fuse(piece)

    P.add_part(
        doc, grp,
        "Plyta_Wozka_Z_i_Uchwyt_Probnika",
        "Plyta wozka osi Z z podkladkami 8mm i uchwytem probnika (Al 7075-T6)",
        carriage_shape,
        color=(0.64, 0.70, 0.76),
        density_kg_m3=2810.0,
    )

    # ==========================================================================
    # 10. Probnik_Nierdzewny_60x40x2_304 (Z=440..840, L=400 mm, centered (0, +25))
    # ==========================================================================
    probe_tube = P.make_hollow_tube_z(
        P.X_PROBE, P.Y_PROBE, P.Z_PROBE_TUBE_BOT, P.PROBE_TUBE_LEN,
        P.PROBE_W_X, P.PROBE_D_Y, P.PROBE_WALL,
    )
    # Upper front inspection/cleaning window (Z=745..790, just below collar Z=795, showing POM-C plunger!)
    win_slot = _make_obround_slot_y(0.0, P.Y_PROBE + 15.0, 745.0, 790.0, 14.0, 8.0)
    probe_tube = probe_tube.cut(win_slot)

    # 4x countersunk M5 holes at Z=449.0 (X=+/-18) for cutting tip screws (cut sequentially so OCCT never skips overlapping tools!)
    for sx in (-18.0, +18.0):
        # Through hole Ø5.4
        probe_tube = probe_tube.cut(P.make_cyl((sx, P.Y_PROBE - 22.0, 449.0), (0, 1, 0), 2.7, 44.0))
        # Front (+Y) 90 deg countersink across 2 mm wall (Y = +43 .. +45)
        probe_tube = probe_tube.cut(
            Part.makeCone(2.7, 4.9, 2.2, App.Vector(sx, P.Y_PROBE + 18.0, 449.0), App.Vector(0, 1, 0))
        )
        # Rear (-Y) 90 deg countersink across 2 mm wall (Y = +7 .. +5)
        probe_tube = probe_tube.cut(
            Part.makeCone(2.7, 4.9, 2.2, App.Vector(sx, P.Y_PROBE - 18.0, 449.0), App.Vector(0, -1, 0))
        )

    P.add_part(
        doc, grp,
        "Probnik_Nierdzewny_60x40x2_304",
        "Probnik glebowy nierdzewny 60x40x2 AISI 304 L=400mm",
        probe_tube,
        color=(0.82, 0.84, 0.87),
        density_kg_m3=7900.0,
    )

    # ==========================================================================
    # 11. Grot_Tnacy_Wymienny_Hardox_304 (Z=400.0..458.0, bottom knife edge at EXACT Z=400.0!)
    # ==========================================================================
    z_tip0 = P.Z_PROBE_TIP_RETRACTED  # 400.0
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
    # Internal spigot (55.4 x 35.4 inside 56 x 36 probe bore -> 0.3 mm clearance, 0.00 mm^3 interference!)
    tip_spigot = P.make_box(-27.7, P.Y_PROBE - 17.7, z_tip0 + 40.0, 55.4, 35.4, 18.0)

    tip_solid = tip_outer_1.fuse(tip_outer_2).fuse(tip_outer_3).fuse(tip_outer_4).fuse(tip_spigot)

    # Inner bore cutout: beveled knife edge (56.8x36.8 at Z=400 -> 53.6x33.6 at Z=408) + straight 53.6x33.6
    bore_in_1 = Part.makeLoft([
        _rect_wire(0.0, P.Y_PROBE, z_tip0, 56.8, 36.8),
        _rect_wire(0.0, P.Y_PROBE, z_tip0 + 8.0, 53.6, 33.6),
    ], True, True)
    bore_ext = P.make_box(-28.4, P.Y_PROBE - 18.4, z_tip0 - 2.0, 56.8, 36.8, 2.0)
    bore_in_2 = P.make_box(-26.8, P.Y_PROBE - 16.8, z_tip0 + 8.0, 53.6, 33.6, 52.0)
    tip_solid = tip_solid.cut(bore_in_1.fuse(bore_ext).fuse(bore_in_2))

    # 4x countersunk A2 M5 screws seated cleanly inside tube countersinks (0.2 mm clear -> 0.00 mm^3 interference!)
    csk_screws = []
    for sx in (-18.0, +18.0):
        # Front (+Y) screw: shank through spigot + countersunk head flush at Y = +45.0
        csk_screws.append(
            Part.makeCone(2.4, 4.4, 2.0, App.Vector(sx, P.Y_PROBE + 18.0, 449.0), App.Vector(0, 1, 0))
        )
        # Rear (-Y) screw
        csk_screws.append(
            Part.makeCone(2.4, 4.4, 2.0, App.Vector(sx, P.Y_PROBE - 18.0, 449.0), App.Vector(0, -1, 0))
        )

    P.add_part(
        doc, grp,
        "Grot_Tnacy_Wymienny_Hardox_304",
        "Grot tnacy wymienny ze stopniem odciazajacym (Hardox/304)",
        Part.makeCompound([tip_solid] + csk_screws),
        color=(0.62, 0.65, 0.70),
        density_kg_m3=7850.0,
    )

    # ==========================================================================
    # 12. Plunger Assembly: Tloczek_POM_C, Szczotka_Czyszczaca_Nylon, Popychacze_Tloczka_304_2szt
    # ==========================================================================
    # 12a. POM-C Plunger Plate: 53 x 33 x 18 mm at Z=[770..788]
    pom_plate = P.make_box(-26.5, P.Y_PROBE - 16.5, 770.0, 53.0, 33.0, 18.0)
    P.add_part(
        doc, grp,
        "Tloczek_POM_C",
        "Tloczek wypychajacy POM-C 53x33x18mm",
        pom_plate,
        color=(0.92, 0.92, 0.90),
        density_kg_m3=1410.0,
    )

    # 12b. Nylon Cleaning Brush: 55 x 35 x 15 mm at Z=[788..803] (fused cleanly -> accurate volume & 0 self-overlap)
    brush_shape = P.make_box(-25.0, P.Y_PROBE - 15.0, 788.0, 50.0, 30.0, 15.0)
    tufts = []
    for bx in range(-24, 25, 6):
        # Front & rear perimeter bristle tufts extending to Y = Y_PROBE +/- 17.5 (35 mm total)
        tufts.append(P.make_box(bx - 1.5, P.Y_PROBE + 15.0, 788.5, 3.0, 2.5, 14.0))
        tufts.append(P.make_box(bx - 1.5, P.Y_PROBE - 17.5, 788.5, 3.0, 2.5, 14.0))
    for by in range(-12, 13, 6):
        # Left & right perimeter bristle tufts extending to X = +/- 27.5 (55 mm total)
        tufts.append(P.make_box(+25.0, P.Y_PROBE + by - 1.5, 788.5, 2.5, 3.0, 14.0))
        tufts.append(P.make_box(-27.5, P.Y_PROBE + by - 1.5, 788.5, 2.5, 3.0, 14.0))
    for t in tufts:
        brush_shape = brush_shape.fuse(t)
    P.add_part(
        doc, grp,
        "Szczotka_Czyszczaca_Nylon",
        "Szczotka nylonowa czyszczaca wnetrze probnika 55x35x15mm",
        brush_shape,
        color=(0.20, 0.55, 0.85),
        density_kg_m3=1140.0,
    )

    # 12c. Twin diagonal Ø6 mm stainless pushrods + backing plate (Z=803..807 backing, rods Z=807..1192 into crosshead)
    pushrod_coords = [(+18.0, P.Y_PROBE + 10.0), (-18.0, P.Y_PROBE - 10.0)]
    z_crosshead_bot = 1180.0
    z_crosshead_top = 1192.0
    back_plate_304 = P.make_box(-25.0, P.Y_PROBE - 15.0, 803.0, 50.0, 30.0, 4.0)
    push_shape = back_plate_304
    for px, py in pushrod_coords:
        rod = P.make_cyl((px, py, 807.0), (0, 0, 1), 3.0, z_crosshead_top - 807.0)  # Z=807..1192
        push_shape = push_shape.fuse(rod)
    P.add_part(
        doc, grp,
        "Popychacze_Tloczka_304_2szt",
        "Popychacze nierdzewne tloczka fi6mm z plytka dociskowa",
        push_shape,
        color=(0.80, 0.82, 0.85),
        density_kg_m3=7900.0,
    )

    # ==========================================================================
    # 13. Coaxial Plunger Drive Tower (Z = 845..1330):
    #     - Frame + Twin Ø6 Guide Rods + Crosshead
    #     - Exact Botland TR8x2 400 mm (Z=850..1250) + Brass Flanged Nut (Ø22x3.5, 4xØ3.5 PCD16, Ø10.2x15)
    #     - 2x Exact KFL08 (48x27x11.8, J=37) at Z=853..864.8 & Z=1226..1237.8
    #     - JM20C 5/8 (Z=1239..1269) + Exact NEMA 17 17HD40005-22B (42.3x42.3x40, Ø5x22, Z=1280..1320)
    #     - AS5048A (Z=1320..1330) + 2x LJ12A3 M12x60 (Z=885 & Z=1190)
    # ==========================================================================

    # 13a. Plunger Drive Tower Frame (Al 6061), Twin Ø6 Guide Rods & Moving Crosshead
    # Lower bridge plate on top of probe collar: Z=[845..853], X=[-38..+38], Y=[-2..+52]
    pl_bot_plate = P.make_box(-38.0, -2.0, 845.0, 76.0, 54.0, 8.0)
    pl_bot_plate = pl_bot_plate.cut(P.make_cyl((0.0, P.Y_PROBE, 844.0), (0, 0, 1), 6.0, 10.0))
    for px, py in pushrod_coords:
        pl_bot_plate = pl_bot_plate.cut(P.make_cyl((px, py, 844.0), (0, 0, 1), 3.4, 10.0))

    # Upper KFL08 bearing bridge plate: Z=[1218..1226], X=[-38..+38], Y=[-2..+52]
    pl_up_plate = P.make_box(-38.0, -2.0, 1218.0, 76.0, 54.0, 8.0).cut(
        P.make_cyl((0.0, P.Y_PROBE, 1217.0), (0, 0, 1), 6.0, 10.0)
    )

    # Top NEMA 17 motor mount plate: Z=[1274..1280], X=[-38..+38], Y=[+1..+49]
    pl_mot_plate = P.make_box(-38.0, 1.0, 1274.0, 76.0, 48.0, 6.0).cut(
        P.make_cyl((0.0, P.Y_PROBE, 1273.0), (0, 0, 1), 11.2, 8.0)  # Ø22.4 clears Ø22.0 NEMA 17 spigot
    )
    n17_holes = []
    for sx in (-15.5, +15.5):
        for sy in (-15.5, +15.5):
            n17_holes.append(P.make_cyl((sx, P.Y_PROBE + sy, 1273.0), (0, 0, 1), 1.7, 8.0))
    pl_mot_plate = pl_mot_plate.cut(Part.makeCompound(n17_holes))

    # Twin vertical side columns: X=[-38..-32] and [+32..+38], Y=[+17..+33], Z=[853..1274]
    col_l = P.make_box(-38.0, P.Y_PROBE - 8.0, 853.0, 6.0, 16.0, 421.0)
    col_r = P.make_box(+32.0, P.Y_PROBE - 8.0, 853.0, 6.0, 16.0, 421.0)
    for z_sw in (885.0, 1192.0):
        col_r = col_r.cut(P.make_cyl((31.0, P.Y_PROBE, z_sw), (1, 0, 0), 6.3, 8.0))

    # Upper plunger LJ12A3 switch mounting tab on +X column at Z=1192 (clears 17 mm AF hex nut Z=1182.2..1201.8 & gusset arm Z<=1178!)
    up_tab_top = P.make_box(38.0, P.Y_PROBE - 12.0, 1202.5, 20.0, 24.0, 3.5)
    up_tab_bot = P.make_box(38.0, P.Y_PROBE - 12.0, 1178.5, 20.0, 24.0, 3.0)
    up_tab_wall = P.make_box(52.0, P.Y_PROBE - 12.0, 1178.5, 6.0, 24.0, 27.5).cut(
        P.make_cyl((51.0, P.Y_PROBE, 1192.0), (1, 0, 0), 6.3, 8.0)
    )
    pl_frame = pl_bot_plate.fuse(pl_up_plate).fuse(pl_mot_plate).fuse(col_l).fuse(col_r)
    pl_frame = pl_frame.fuse(up_tab_top).fuse(up_tab_bot).fuse(up_tab_wall)

    # Twin Ø6 mm hardened anti-rotation guide rods at X=+/-24, Y=+25, Z=[853..1218]
    grod_l = P.make_cyl((-24.0, P.Y_PROBE, 853.0), (0, 0, 1), 3.0, 365.0)
    grod_r = P.make_cyl((+24.0, P.Y_PROBE, 853.0), (0, 0, 1), 3.0, 365.0)

    # Moving plunger crosshead block: Z=[1180..1192], X=[-30..+30], Y=[+11..+39]
    crosshead = P.make_box(-30.0, P.Y_PROBE - 14.0, z_crosshead_bot, 60.0, 28.0, 12.0)
    # Central Ø10.6 bore for brass nut sleeve (Ø10.2 -> 0.2 mm radial clearance)
    crosshead = crosshead.cut(P.make_cyl((0.0, P.Y_PROBE, z_crosshead_bot - 1.0), (0, 0, 1), 5.3, 14.0))
    # Linear guide bushings at X=+/-24, Y=+25 (OD=11, ID=6.3 clearing Ø6.0 guide rods!)
    for gx in (-24.0, +24.0):
        bush = P.make_cyl((gx, P.Y_PROBE, z_crosshead_bot - 4.0), (0, 0, 1), 5.5, 20.0).cut(
            P.make_cyl((gx, P.Y_PROBE, z_crosshead_bot - 5.0), (0, 0, 1), 3.15, 22.0)
        )
        crosshead = crosshead.fuse(bush)
    # Cut Ø6.3 pushrod sockets through crosshead so Ø6.0 pushrods seat cleanly with 0.00 mm^3 interference
    for px, py in pushrod_coords:
        collar_p = P.make_cyl((px, py, z_crosshead_bot - 4.0), (0, 0, 1), 5.0, 4.0)
        crosshead = crosshead.fuse(collar_p)
        crosshead = crosshead.cut(P.make_cyl((px, py, z_crosshead_bot - 5.0), (0, 0, 1), 3.15, 18.0))

    P.add_part(
        doc, grp,
        "Rama_Napedu_Tloczka_i_Prowadnice",
        "Rama napedu tloczka (Al 6061), prowadnice fi6mm i poprzeczka",
        Part.makeCompound([pl_frame, grod_l, grod_r, crosshead]),
        color=(0.48, 0.52, 0.56),
        density_kg_m3=2700.0,
    )

    # 13b. Exact Botland TR8x2 400 mm Stainless Leadscrew (Z = 850.0 .. 1250.0)
    tr8_threaded = P.make_trapezoidal_screw(
        p_base=(0.0, P.Y_PROBE, 866.0),
        axis=(0, 0, 1),
        d_nom=8.0,
        pitch=2.0,
        length=358.0,
        thread_start=0.0,
        thread_end=358.0,
    )
    tr8_j_bot = P.make_cyl((0.0, P.Y_PROBE, P.Z_PLUNGER_SCREW_BOT), (0, 0, 1), 4.0, 16.0)  # Z=850..866
    tr8_j_top = P.make_cyl((0.0, P.Y_PROBE, 1224.0), (0, 0, 1), 4.0, 26.0)                 # Z=1224..1250
    P.add_part(
        doc, grp,
        "Sruba_Trapezowa_TR8x2_400mm",
        "Sruba trapezowa nierdzewna TR8x2 L=400mm (Botland)",
        Part.makeCompound([tr8_threaded, tr8_j_bot, tr8_j_top]),
        color=(0.78, 0.80, 0.84),
        catalog_mass_kg=0.130,
    )

    # 13c. Exact Botland Brass Flanged TR8x2 Nut (Ø22x3.5 flange, 4xØ3.5 PCD 16, Ø10.2x15 total)
    tr8_sleeve = P.make_cyl((0.0, P.Y_PROBE, z_crosshead_top - 11.5), (0, 0, 1), 5.1, 15.0)  # Z=1180.5..1195.5
    tr8_flange = P.make_cyl((0.0, P.Y_PROBE, z_crosshead_top), (0, 0, 1), 11.0, 3.5)         # Z=1192.0..1195.5
    tr8_nut = tr8_sleeve.fuse(tr8_flange).cut(
        P.make_cyl((0.0, P.Y_PROBE, z_crosshead_top - 12.5), (0, 0, 1), 4.1, 17.0)  # Ø8.2 clears TR8x2 crests!
    )
    tr8_holes = []
    tr8_bolts = []
    for ang_deg in (45.0, 135.0, 225.0, 315.0):
        a = math.radians(ang_deg)
        bx = 8.0 * math.cos(a)
        by = P.Y_PROBE + 8.0 * math.sin(a)
        tr8_holes.append(P.make_cyl((bx, by, z_crosshead_top - 0.5), (0, 0, 1), 1.75, 4.5))
        tr8_bolts.append(P.make_cyl((bx, by, z_crosshead_top + 3.5), (0, 0, 1), 2.5, 2.5))
    tr8_nut = tr8_nut.cut(Part.makeCompound(tr8_holes))

    P.add_part(
        doc, grp,
        "Nakretka_Trapezowa_Mosiadz_TR8x2",
        "Nakretka trapezowa kolnierzowa mosiezna TR8x2 (fi22x3.5, PCD16)",
        Part.makeCompound([tr8_nut] + tr8_bolts),
        color=(0.86, 0.68, 0.22),
        catalog_mass_kg=0.015,
    )

    # 13d. 2x Exact EBMiA KFL08 Bearings (48x27x11.8, J=37) at Z=853..864.8 & Z=1226..1237.8
    kfl_lo = _make_kfl08_bearing(0.0, P.Y_PROBE, 853.0, align_y=True)
    kfl_hi = _make_kfl08_bearing(0.0, P.Y_PROBE, 1226.0, align_y=True)
    P.add_part(
        doc, grp,
        "Lozyska_KFL08_2szt",
        "Lozyska kolnierzowe KFL08 fi8mm 48x27x11.8 (2 szt.)",
        Part.makeCompound([kfl_lo, kfl_hi]),
        color=(0.58, 0.60, 0.64),
        catalog_mass_kg=0.056,
    )

    # 13e. JM20C 5/8 Jaw Coupling (Z = 1239.0 .. 1269.0)
    jm_p_hubs, jm_p_spider = _make_jm20c_coupling(0.0, P.Y_PROBE, 1239.0, bore_bot=8.0, bore_top=5.0)
    P.add_part(
        doc, grp,
        "Sprzeglo_JM20C_5_8_Tloczek",
        "Sprzeglo klowe JM20C 5/8 D=20 DK=24 L=30 (tloczek)",
        jm_p_hubs,
        color=(0.76, 0.78, 0.82),
        catalog_mass_kg=0.015,
    )
    P.add_part(
        doc, grp,
        "Wkladka_JM20C_98ShA_Tloczek",
        "Wkladka elastomerowa 98ShA JM20C (tloczek)",
        jm_p_spider,
        color=(0.85, 0.15, 0.15),
        catalog_mass_kg=0.005,
    )

    # 13f. Exact Kamami NEMA 17 17HD40005-22B (42.3x42.3x40, Ø22x2 spigot, Ø5x22 D-cut shaft, 0.28 kg)
    nema17 = _make_stepper_motor(
        cx=0.0, cy=P.Y_PROBE, z_mount=1280.0,
        size_xy=42.3, body_len=40.0, pilot_d=22.0, pilot_h=2.0,
        shaft_d=5.0, shaft_len=22.0, bolt_pitch=31.0, flange_h=5.0,
    )
    P.add_part(
        doc, grp,
        "Silnik_NEMA17_Tloczek",
        "Silnik krokowy NEMA 17 17HD40005-22B 0.42Nm (tloczek)",
        nema17,
        color=(0.16, 0.17, 0.19),
        catalog_mass_kg=0.280,
    )

    # 13g. AS5048A Magnetic Encoder on rear of NEMA 17 (Z = 1320.0 .. 1330.0)
    P.add_part(
        doc, grp,
        "Enkoder_AS5048A_Tloczek",
        "Enkoder magnetyczny AS5048A (tloczek)",
        _make_as5048a_encoder(0.0, P.Y_PROBE, 1320.0),
        color=(0.10, 0.45, 0.22),
        catalog_mass_kg=0.015,
    )

    # 13h. 2x LJ12A3-4-Z/BX (M12x60) for Plunger Axis at Z=885 & Z=1192
    # Sensing face at X=34.0 (4.0 mm from crosshead edge X=30.0), locknuts straddle X=52..58 flange walls!
    pl_lim_lo = _make_lj12a3_sensor(34.0, P.Y_PROBE, 885.0, nut1_x=47.5, nut2_x=58.5, length=60.0)
    pl_lim_up = _make_lj12a3_sensor(34.0, P.Y_PROBE, 1192.0, nut1_x=47.5, nut2_x=58.5, length=60.0)
    P.add_part(
        doc, grp,
        "Krankowki_Indukcyjne_LJ12A3_Tloczek_2szt",
        "Czujniki indukcyjne krancowe LJ12A3-4-Z/BX M12x60 tloczek (2 szt.)",
        Part.makeCompound([pl_lim_lo, pl_lim_up]),
        color=(0.86, 0.48, 0.10),
        catalog_mass_kg=0.090,
    )

    return grp


# ==============================================================================
# STANDALONE VERIFICATION & PAIRWISE INTERFERENCE CHECK
# ==============================================================================

if __name__ == "__main__":
    doc = App.newDocument("Test_Sub03_V4")
    grp = build(doc)
    doc.recompute()

    print(f"=== Built {grp.Name} ({grp.Label}) with {len(grp.Group)} parts ===")
    all_valid = True
    total_mass_kg = 0.0
    g_xmin = g_ymin = g_zmin = 1e9
    g_xmax = g_ymax = g_zmax = -1e9

    objs = list(grp.Group)
    for obj in objs:
        sh = obj.Shape
        valid = sh.isValid() and not sh.isNull()
        bb = sh.BoundBox
        g_xmin = min(g_xmin, bb.XMin)
        g_xmax = max(g_xmax, bb.XMax)
        g_ymin = min(g_ymin, bb.YMin)
        g_ymax = max(g_ymax, bb.YMax)
        g_zmin = min(g_zmin, bb.ZMin)
        g_zmax = max(g_zmax, bb.ZMax)
        mass = getattr(obj, "MassKg", 0.0)
        total_mass_kg += mass
        status = "OK" if valid else "INVALID"
        if not valid:
            all_valid = False
        print(
            f"  [{status}] {obj.Name:40s} | {mass:6.3f} kg | "
            f"X=[{bb.XMin:6.1f}, {bb.XMax:6.1f}] "
            f"Y=[{bb.YMin:6.1f}, {bb.YMax:6.1f}] "
            f"Z=[{bb.ZMin:6.1f}, {bb.ZMax:6.1f}]"
        )

    print(f"\nGlobal BoundBox: X=[{g_xmin:.2f}, {g_xmax:.2f}], Y=[{g_ymin:.2f}, {g_ymax:.2f}], Z=[{g_zmin:.2f}, {g_zmax:.2f}]")
    print(f"Total Subsystem 03 Mass: {total_mass_kg:.3f} kg")

    # Exhaustive pairwise interference check across ALL pairs!
    print("\n=== Running Exhaustive Pairwise Interference Check ===")
    interferences = []
    n = len(objs)
    for i in range(n):
        bb_i = objs[i].Shape.BoundBox
        for j in range(i + 1, n):
            bb_j = objs[j].Shape.BoundBox
            # Quick AABB reject (with tiny epsilon)
            if (
                bb_i.XMax <= bb_j.XMin + 1e-4 or bb_j.XMax <= bb_i.XMin + 1e-4 or
                bb_i.YMax <= bb_j.YMin + 1e-4 or bb_j.YMax <= bb_i.YMin + 1e-4 or
                bb_i.ZMax <= bb_j.ZMin + 1e-4 or bb_j.ZMax <= bb_i.ZMin + 1e-4
            ):
                continue
            common = objs[i].Shape.common(objs[j].Shape)
            vol = common.Volume if (common and not common.isNull()) else 0.0
            if vol > 1e-3:
                interferences.append((objs[i].Name, objs[j].Name, vol))
                print(f"  [INTERFERENCE] {objs[i].Name} <-> {objs[j].Name}: {vol:.3f} mm^3")

    if not interferences:
        print("  [PASS] 0.00 mm^3 pairwise interference across ALL pairs!")

    # Key engineering assertions
    tip_obj = doc.getObject("Grot_Tnacy_Wymienny_Hardox_304")
    bf_obj = doc.getObject("Bloki_Lozyskujace_BK12_i_BF12")
    rail_obj = doc.getObject("Szyny_Liniowe_TGR15R_900mm_2szt")
    assert all_valid, "One or more solids failed OCCT isValid()!"
    assert g_ymin >= -95.001, f"Penetration into Y < -95.0 mm (YMin={g_ymin:.3f})!"
    assert abs(g_zmin - 400.0) < 0.01, f"Global ZMin={g_zmin:.3f}, expected 400.0!"
    assert abs(tip_obj.Shape.BoundBox.ZMin - 400.0) < 0.01, f"Tip ZMin={tip_obj.Shape.BoundBox.ZMin:.3f}, expected 400.0!"
    assert abs(bf_obj.Shape.BoundBox.ZMin - 400.0) < 0.01, f"BF12 ZMin={bf_obj.Shape.BoundBox.ZMin:.3f}, expected 400.0!"
    assert abs(rail_obj.Shape.BoundBox.ZMin - 400.0) < 0.01, f"Rail ZMin={rail_obj.Shape.BoundBox.ZMin:.3f}, expected 400.0!"
    assert len(interferences) == 0, f"Found {len(interferences)} pairwise interference(s)!"

    print("\nALL V4 SUBSYSTEM 03 VALIDATION, CLEARANCE & INTERFERENCE CHECKS PASSED!")
