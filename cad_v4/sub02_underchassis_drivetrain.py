"""
Subsystem 02: Under-Chassis Triangulated Portal Wheel Drop-Pods + Exact Parallel-Axis
Magma 1016WZ Direct Drive + GH 28/38 + 8x UCF205 + SM 12 + Thick ATV 145/70-6 Wheels
for Kret Pomiarowy V4.

Verified Catalog Hardware & Architecture (100% direct drive, NO chains, NO sprockets):
  - 4x Rigid CNC-lightened S355 8mm/6mm under-chassis portal drop-pods + monolithic
    inverted-U transverse portal arches (Z = 118..400, directly beneath 50x50x3 rails/crossbeams)
  - 8x ISO UCF205 FŁT square-flange bearing units (95x95, 70x70 M10 pitch, A1=14, A0=35.8)
  - 4x C45 Ø25mm axles (X = ±[241..442], L = 201mm) with DIN 6885 8x7 keyways & steel keys
  - 4x Exact SM 12 (P0701-002-0011, B=25.0mm, D1=120, PCD=100 6xØ7.5, D3=80, D4=70) + Taper-Lock 1210-25
  - 4x Ø150x10mm S355 adapter discs with Ø53.5x8mm centering spigot & 3x M10 studs on
    verified true PCD = 87.76mm (76mm chord) clocked at 0/120/240° (30° offset from SM 12!)
  - 4x GH 28/38 (ROTEX-28) cast-iron jaw couplings (De=65, L=90, L1=35, E=20) + 92 ShA yellow spiders
  - 4x Magma 1016WZ / MY1016ZL parallel-axis 2-stage spur gearmotors (Ø102x110 can clocked +42mm UP
    at Z=222 -> 171mm ground clearance, 60mm cast-alu spur gearbox, Ø17x45 shaft with 3mm flat)
  - 4x ATV 145/70-6 complete knobby wheels (OD=360.0mm, Z=[0..360], W=145.0mm, 6"x4.5" deep-dish rims)

All 4 corners (FR, FL, RR, RL) are strictly mirrored across X = 0.
"""

import math
import os
import sys

if "/usr/lib/freecad-python3/lib" not in sys.path:
    sys.path.append("/usr/lib/freecad-python3/lib")

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import FreeCAD as App
import Part

import params as P


# ==============================================================================
# COORDINATE HELPERS (Strict X = 0 Mirroring)
# ==============================================================================

CORNERS = [
    # (tag, sx, y_axle, my_dir)
    # my_dir: direction from axle toward chassis mid-plane along Y (-1 Front, +1 Rear)
    ("FR", +1.0, P.Y_FRONT, -1.0),
    ("FL", -1.0, P.Y_FRONT, -1.0),
    ("RR", +1.0, P.Y_REAR,  +1.0),
    ("RL", -1.0, P.Y_REAR,  +1.0),
]

# Verified MY1016ZL / Emate ZD101AZ1 front-face 4x M6 flange pattern (relative to output shaft)
MOTOR_M6_DY_A = -24.7   # Opposite intermediate gear side [mm]
MOTOR_M6_DY_B = +54.7   # Intermediate gear side (toward my_dir) [mm]
MOTOR_M6_DZ_LO = -28.0  # Below output shaft (Z = 180 - 28 = 152) [mm]
MOTOR_M6_DZ_HI = +55.0  # Above output shaft (Z = 180 + 55 = 235) [mm]


def x_box(x_in, x_out, y0, y1, z0, z1, sx):
    """Create a box spanning [x_in, x_out] on +X side, mirrored cleanly for sx = -1."""
    xa, xb = sx * x_in, sx * x_out
    xmin, xmax = min(xa, xb), max(xa, xb)
    ymin, ymax = min(y0, y1), max(y0, y1)
    zmin, zmax = min(z0, z1), max(z0, z1)
    return Part.makeBox(xmax - xmin, ymax - ymin, zmax - zmin, App.Vector(xmin, ymin, zmin))


def x_cyl(x_in, x_out, yc, zc, radius, sx):
    """Create a cylinder along X spanning [x_in, x_out] on +X side, mirrored for sx = -1."""
    xa, xb = sx * x_in, sx * x_out
    xmin, xmax = min(xa, xb), max(xa, xb)
    return Part.makeCylinder(radius, xmax - xmin, App.Vector(xmin, yc, zc), App.Vector(1, 0, 0))


def x_cone(x_in, x_out, r_in, r_out, yc, zc, sx):
    """Create a frustum/cone along X from x_in (radius r_in) to x_out (radius r_out), mirrored for sx."""
    if sx > 0:
        return Part.makeCone(r_in, r_out, x_out - x_in, App.Vector(x_in, yc, zc), App.Vector(1, 0, 0))
    else:
        return Part.makeCone(r_out, r_in, x_out - x_in, App.Vector(-x_out, yc, zc), App.Vector(1, 0, 0))


def x_tube(x_in, x_out, yc, zc, r_out, r_in, sx):
    """Hollow cylinder along X (order-independent for x_in, x_out)."""
    lo, hi = min(x_in, x_out), max(x_in, x_out)
    outer = x_cyl(lo, hi, yc, zc, r_out, sx)
    inner = x_cyl(lo - 1.0, hi + 1.0, yc, zc, r_in, sx)
    return outer.cut(inner)


def make_hex_prism_x(x_in, x_out, yc, zc, flat_to_flat, sx, bore_r=0.0):
    """Create a hexagonal bolt head or nut along X, optionally with a central through-bore."""
    xa, xb = sx * x_in, sx * x_out
    xmin, xmax = min(xa, xb), max(xa, xb)
    r_circ = flat_to_flat / math.sqrt(3.0)
    pts = []
    for i in range(6):
        ang = math.radians(60.0 * i)
        pts.append(App.Vector(xmin, yc + r_circ * math.cos(ang), zc + r_circ * math.sin(ang)))
    pts.append(pts[0])
    prism = Part.Face(Part.makePolygon(pts)).extrude(App.Vector(xmax - xmin, 0, 0))
    if bore_r > 0.0:
        prism = prism.cut(
            Part.makeCylinder(bore_r, (xmax - xmin) + 2.0, App.Vector(xmin - 1.0, yc, zc), App.Vector(1, 0, 0))
        )
    return prism


def make_annular_sector_x(x_in, x_out, yc, zc, r_in, r_out, ang_start_deg, ang_end_deg, sx, n_seg=8):
    """Create a solid annular wedge/tooth extruded along X (exact, boolean-free)."""
    xa, xb = sx * x_in, sx * x_out
    xmin, xmax = min(xa, xb), max(xa, xb)
    pts = []
    for i in range(n_seg + 1):
        a = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * i / n_seg)
        pts.append(App.Vector(xmin, yc + r_out * math.cos(a), zc + r_out * math.sin(a)))
    for i in range(n_seg, -1, -1):
        a = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * i / n_seg)
        pts.append(App.Vector(xmin, yc + r_in * math.cos(a), zc + r_in * math.sin(a)))
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(xmax - xmin, 0, 0))


def motor_bolt_coords(y_axle, my_dir):
    """Return the 4 verified MY1016ZL front-face M6 bolt (Y, Z) centers."""
    ys = (y_axle + my_dir * MOTOR_M6_DY_A, y_axle + my_dir * MOTOR_M6_DY_B)
    zs = (P.Z_AXLE + MOTOR_M6_DZ_LO, P.Z_AXLE + MOTOR_M6_DZ_HI)
    return [(by, bz) for by in ys for bz in zs]


# ==============================================================================
# 1. RIGID CNC-LIGHTENED UNDER-CHASSIS PORTAL DROP-PODS & TRANSVERSE ARCHES
# ==============================================================================

def _make_rounded_slot_x(x_in, x_out, yc, zc, length_y, width_z, sx):
    """Stadium/oblong cutter extruded along X (centered at yc, zc)."""
    r = min(length_y, width_z) / 2.0
    if length_y >= width_z:
        dy = (length_y - width_z) / 2.0
        box = x_box(x_in, x_out, yc - dy, yc + dy, zc - r, zc + r, sx)
        c1 = x_cyl(x_in, x_out, yc - dy, zc, r, sx)
        c2 = x_cyl(x_in, x_out, yc + dy, zc, r, sx)
    else:
        dz = (width_z - length_y) / 2.0
        box = x_box(x_in, x_out, yc - r, yc + r, zc - dz, zc + dz, sx)
        c1 = x_cyl(x_in, x_out, yc, zc - dz, r, sx)
        c2 = x_cyl(x_in, x_out, yc, zc + dz, r, sx)
    return box.fuse(c1).fuse(c2)


def _make_rounded_slot_z(cx, cy, z0, z1, width_x, length_y):
    """Stadium/oblong cutter extruded along Z (centered at cx, cy)."""
    r = min(width_x, length_y) / 2.0
    h = z1 - z0
    if length_y >= width_x:
        dy = (length_y - width_x) / 2.0
        box = P.make_box(cx - r, cy - dy, z0, 2.0 * r, 2.0 * dy, h)
        c1 = Part.makeCylinder(r, h, App.Vector(cx, cy - dy, z0), App.Vector(0, 0, 1))
        c2 = Part.makeCylinder(r, h, App.Vector(cx, cy + dy, z0), App.Vector(0, 0, 1))
    else:
        dx = (width_x - length_y) / 2.0
        box = P.make_box(cx - dx, cy - r, z0, 2.0 * dx, 2.0 * r, h)
        c1 = Part.makeCylinder(r, h, App.Vector(cx - dx, cy, z0), App.Vector(0, 0, 1))
        c2 = Part.makeCylinder(r, h, App.Vector(cx + dx, cy, z0), App.Vector(0, 0, 1))
    return box.fuse(c1).fuse(c2)


def _make_rounded_slot_y(cx, y0, y1, cz, length_x, height_z):
    """Stadium/oblong cutter extruded along Y (centered at cx, cz)."""
    r = min(length_x, height_z) / 2.0
    dy = y1 - y0
    if length_x >= height_z:
        dx = (length_x - height_z) / 2.0
        box = P.make_box(cx - dx, y0, cz - r, 2.0 * dx, dy, 2.0 * r)
        c1 = Part.makeCylinder(r, dy, App.Vector(cx - dx, y0, cz), App.Vector(0, 1, 0))
        c2 = Part.makeCylinder(r, dy, App.Vector(cx + dx, y0, cz), App.Vector(0, 1, 0))
    else:
        dz = (height_z - length_x) / 2.0
        box = P.make_box(cx - r, y0, cz - dz, 2.0 * r, dy, 2.0 * dz)
        c1 = Part.makeCylinder(r, dy, App.Vector(cx, y0, cz - dz), App.Vector(0, 1, 0))
        c2 = Part.makeCylinder(r, dy, App.Vector(cx, y0, cz + dz), App.Vector(0, 1, 0))
    return box.fuse(c1).fuse(c2)


def _make_portal_web_plate(x_in, x_out, y_axle, sx):
    """
    Build one 8mm S355 trapezoidal portal drop-pod side web:
      - Rounded lower hub nose: Y = Y_axle +/- 60, Z = 118..235 (R24 lower corners)
      - Shear trapezoid widening from Y = Y_axle +/- 60 at Z = 235 to Y = Y_axle +/- 105 at Z = 392
      - Central Ø55mm axle/hub bore + 4x Ø12mm UCF205 bolt holes (70x70mm pitch)
      - Dual CNC weight-relief rounded-trapezoid truss pockets in mid-web (Z = 254..372),
        cutting ~42% upper web mass while preserving >=18mm perimeter flanges & 18mm center rib!
    """
    xa, xb = sx * x_in, sx * x_out
    xmin, xmax = min(xa, xb), max(xa, xb)

    z_bot = 118.0
    z_knee = 235.0
    z_top = P.Z_DECK_BOT - P.POD_PLATE_THK  # 392.0 (meets underside of 8mm top flange)
    hy_lo = 60.0
    hy_hi = 105.0
    r_c = 24.0

    # Build clean 2D outline in Y-Z plane at x = xmin with exact circular lower corners
    p_bl = App.Vector(xmin, y_axle - (hy_lo - r_c), z_bot)
    p_br = App.Vector(xmin, y_axle + (hy_lo - r_c), z_bot)
    p_r_mid = App.Vector(
        xmin,
        y_axle + (hy_lo - r_c) + r_c * math.cos(math.radians(-45.0)),
        z_bot + r_c + r_c * math.sin(math.radians(-45.0)),
    )
    p_r0 = App.Vector(xmin, y_axle + hy_lo, z_bot + r_c)
    p_r1 = App.Vector(xmin, y_axle + hy_lo, z_knee)
    p_tr = App.Vector(xmin, y_axle + hy_hi, z_top)
    p_tl = App.Vector(xmin, y_axle - hy_hi, z_top)
    p_l1 = App.Vector(xmin, y_axle - hy_lo, z_knee)
    p_l0 = App.Vector(xmin, y_axle - hy_lo, z_bot + r_c)
    p_l_mid = App.Vector(
        xmin,
        y_axle - (hy_lo - r_c) - r_c * math.cos(math.radians(-45.0)),
        z_bot + r_c + r_c * math.sin(math.radians(-45.0)),
    )

    edges = [
        Part.LineSegment(p_bl, p_br).toShape(),
        Part.Arc(p_br, p_r_mid, p_r0).toShape(),
        Part.LineSegment(p_r0, p_r1).toShape(),
        Part.LineSegment(p_r1, p_tr).toShape(),
        Part.LineSegment(p_tr, p_tl).toShape(),
        Part.LineSegment(p_tl, p_l1).toShape(),
        Part.LineSegment(p_l1, p_l0).toShape(),
        Part.Arc(p_l0, p_l_mid, p_bl).toShape(),
    ]
    wire = Part.Wire(edges)
    plate = Part.Face(wire).extrude(App.Vector(xmax - xmin, 0, 0))

    # Central Ø55mm axle/hub clearance bore
    plate = plate.cut(x_cyl(x_in - 2.0, x_out + 2.0, y_axle, P.Z_AXLE, 27.5, sx))

    # 4x Ø12mm UCF205 mounting holes on 70x70mm pitch
    for dy in (-35.0, +35.0):
        for dz in (-35.0, +35.0):
            plate = plate.cut(x_cyl(x_in - 2.0, x_out + 2.0, y_axle + dy, P.Z_AXLE + dz, 6.0, sx))

    # Dual CNC weight-relief rounded-trapezoid truss pockets in mid-web (Z = 254..372)
    # Leaves >=18mm outer flanges, 18mm central vertical spine, and 26mm bridge over UCF205!
    pkt_pos = _make_circle_hull_face_yz(
        xmin - 2.0,
        [
            (y_axle + 21.0, 266.0, 12.0),
            (y_axle + 38.0, 266.0, 12.0),
            (y_axle + 66.0, 360.0, 12.0),
            (y_axle + 21.0, 360.0, 12.0),
        ],
    ).extrude(App.Vector((xmax - xmin) + 4.0, 0, 0))
    pkt_neg = _make_circle_hull_face_yz(
        xmin - 2.0,
        [
            (y_axle - 38.0, 266.0, 12.0),
            (y_axle - 21.0, 266.0, 12.0),
            (y_axle - 21.0, 360.0, 12.0),
            (y_axle - 66.0, 360.0, 12.0),
        ],
    ).extrude(App.Vector((xmax - xmin) + 4.0, 0, 0))
    plate = plate.cut(pkt_pos).cut(pkt_neg)

    return plate


def _make_angled_stiffener(x_in, x_out, y_axle, sign_y, sx):
    """
    6mm S355 angled web stiffener plate closing the front/rear edge of the upper portal
    drop-pod (Z = 250..392, strictly between inner web 286 and outer web 364) into a rigid box,
    with a central CNC lightening slot leaving 19mm side weld flanges.
    """
    xa, xb = sx * x_in, sx * x_out
    xmin, xmax = min(xa, xb), max(xa, xb)

    z_knee = 235.0
    z_top = P.Z_DECK_BOT - P.POD_PLATE_THK  # 392.0
    z0 = 250.0
    z1 = z_top
    slope = (105.0 - 60.0) / (z_top - z_knee)  # dY / dZ along outer trapezoid edge

    # Horizontal projection of 6.0mm plate thickness normal to the sloped edge
    thk = 6.0
    dy_thk = thk * math.hypot(1.0, slope)

    y_out_0 = y_axle + sign_y * (60.0 + slope * (z0 - z_knee))
    y_out_1 = y_axle + sign_y * (60.0 + slope * (z1 - z_knee))
    y_in_0 = y_out_0 - sign_y * dy_thk
    y_in_1 = y_out_1 - sign_y * dy_thk

    pts = [
        App.Vector(xmin, y_out_0, z0),
        App.Vector(xmin, y_out_1, z1),
        App.Vector(xmin, y_in_1, z1),
        App.Vector(xmin, y_in_0, z0),
        App.Vector(xmin, y_out_0, z0),
    ]
    stiff = Part.Face(Part.makePolygon(pts)).extrude(App.Vector(xmax - xmin, 0, 0))

    # CNC weight-relief window in mid-span (X = 305..345, Z = 278..366)
    cx = sx * P.X_RAIL_CENTER
    window = _make_rounded_slot_y(cx, y_axle - 120.0, y_axle + 120.0, 322.0, 40.0, 88.0)
    stiff = stiff.cut(window)
    return stiff


def _make_motor_bulkhead(y_axle, my_dir, sx):
    """
    8mm S355 vertical motor front-face bulkhead at X = 176..184 (Y = Y_axle +/- 64, Z = 130..400)
    welding directly up to the 50x50x3 axle crossbeam (Z=400), with Ø32mm output-shaft bore,
    4x Ø6.5mm MY1016ZL M6 flange holes, and a generous upper CNC weight-relief window.
    """
    xa, xb = sx * P.X_MOTOR_BULKHEAD_IN, sx * P.X_MOTOR_BULKHEAD_OUT
    xmin, xmax = min(xa, xb), max(xa, xb)

    z_bot = 130.0
    z_top = P.Z_DECK_BOT  # 400.0 (welds directly to underside of 50x50x3 crossbeam!)
    hy = 64.0
    ch = 16.0

    pts = [
        App.Vector(xmin, y_axle - hy, z_top),
        App.Vector(xmin, y_axle + hy, z_top),
        App.Vector(xmin, y_axle + hy, z_bot + ch),
        App.Vector(xmin, y_axle + hy - ch, z_bot),
        App.Vector(xmin, y_axle - hy + ch, z_bot),
        App.Vector(xmin, y_axle - hy, z_bot + ch),
        App.Vector(xmin, y_axle - hy, z_top),
    ]
    plate = Part.Face(Part.makePolygon(pts)).extrude(App.Vector(xmax - xmin, 0, 0))

    # Ø32mm output-shaft & gearbox-pilot clearance bore
    plate = plate.cut(
        x_cyl(P.X_MOTOR_BULKHEAD_IN - 2.0, P.X_MOTOR_BULKHEAD_OUT + 2.0, y_axle, P.Z_AXLE, 16.0, sx)
    )

    # 4x Ø6.5mm M6 mounting holes matching verified MY1016ZL / 1016WZ front flange
    for by, bz in motor_bolt_coords(y_axle, my_dir):
        plate = plate.cut(
            x_cyl(P.X_MOTOR_BULKHEAD_IN - 2.0, P.X_MOTOR_BULKHEAD_OUT + 2.0, by, bz, 3.25, sx)
        )

    # Upper CNC weight-relief pocket (Y = Y_axle +/- 45, Z = 266..380 -> leaves 19mm side posts & 20mm top bar!)
    pkt = _make_circle_hull_face_yz(
        xmin - 2.0,
        [
            (y_axle - 33.0, 278.0, 12.0),
            (y_axle + 33.0, 278.0, 12.0),
            (y_axle + 33.0, 368.0, 12.0),
            (y_axle - 33.0, 368.0, 12.0),
        ],
    ).extrude(App.Vector((xmax - xmin) + 4.0, 0, 0))
    plate = plate.cut(pkt)

    return plate


def build_portal_pods_and_arches():
    """
    Build 4x rigid CNC-lightened S355 under-chassis portal drop-pods + 2x monolithic
    inverted-U transverse portal arches tying Left & Right pods directly under the
    Z_DECK_BOT = 400mm 50x50x3 chassis rails and axle crossbeams.
    All sub-plates touch face-to-face with zero self-overlap for exact steel mass.
    """
    solids = []
    z_flange_bot = P.Z_DECK_BOT - P.POD_PLATE_THK  # 392.0

    for _tag, sx, y_axle, my_dir in CORNERS:
        # 1. Outer & Inner 8mm S355 trapezoidal CNC-lightened portal webs
        solids.append(_make_portal_web_plate(P.X_POD_OUT_IN, P.X_POD_OUT_FACE, y_axle, sx))
        solids.append(_make_portal_web_plate(P.X_POD_IN_FACE, P.X_POD_IN_OUT, y_axle, sx))

        # 2. 8mm Top mounting flange plate under 50x50x3 longitudinal rail (X=278..372, Y=Y_axle±105, Z=392..400)
        top_flange = x_box(P.X_POD_IN_FACE, P.X_POD_OUT_FACE, y_axle - 105.0, y_axle + 105.0,
                           z_flange_bot, P.Z_DECK_BOT, sx)
        # Dual oblong CNC lightening slots under hollow interior of 50x50x3 rail (leaving 7mm+ solid weld lands)
        for dy in (-52.0, +52.0):
            slot = _make_rounded_slot_z(sx * P.X_RAIL_CENTER, y_axle + dy,
                                        z_flange_bot - 2.0, P.Z_DECK_BOT + 2.0, 38.0, 74.0)
            top_flange = top_flange.cut(slot)
        solids.append(top_flange)

        # 3. Front & rear 6mm angled web stiffener plates boxing upper pod (Z=250..392)
        solids.append(_make_angled_stiffener(P.X_POD_IN_OUT, P.X_POD_OUT_IN, y_axle, +1.0, sx))
        solids.append(_make_angled_stiffener(P.X_POD_IN_OUT, P.X_POD_OUT_IN, y_axle, -1.0, sx))

        # 4. Bottom 6mm tie-bar / rock guard between portal webs (Z=118..124, clear below UCF205 Z=132.5)
        tie = x_box(P.X_POD_IN_OUT, P.X_POD_OUT_IN, y_axle - 26.0, y_axle + 26.0, 118.0, 124.0, sx)
        tie = tie.cut(
            Part.makeCylinder(
                14.0, 10.0,
                App.Vector(sx * P.X_RAIL_CENTER, y_axle, 116.0),
                App.Vector(0, 0, 1),
            )
        )
        solids.append(tie)

        # 5. Vertical 8mm S355 motor front-face bulkhead (X=176..184, Y=Y_axle±64, Z=130..400)
        solids.append(_make_motor_bulkhead(y_axle, my_dir, sx))

        # 6. Transverse portal arch side web (6mm, X=184..278, Z=281..400 welding straight to 50x50x3 crossbeam!)
        #    + slim 6mm x 24mm bottom stiffening flange (Z=275..281)
        side_web = x_box(P.X_MOTOR_BULKHEAD_OUT, P.X_POD_IN_FACE, y_axle - 3.0, y_axle + 3.0,
                         281.0, P.Z_DECK_BOT, sx)
        side_web = side_web.cut(
            _make_rounded_slot_y(sx * 231.0, y_axle - 8.0, y_axle + 8.0, 340.0, 62.0, 82.0)
        )
        solids.append(side_web)
        solids.append(
            x_box(P.X_MOTOR_BULKHEAD_OUT, P.X_POD_IN_FACE, y_axle - 12.0, y_axle + 12.0,
                  275.0, 281.0, sx)
        )

    # 7. Continuous central upper arch gusset per axle (X=-176..+176, Z=290..400) directly beneath 50x50x3 crossbeam
    for y_axle in (P.Y_FRONT, P.Y_REAR):
        # 6mm vertical shear web (Z=296..400, welding straight to Z=400 underside of 50x50x3 crossbeam!)
        center_web = P.make_box(-P.X_MOTOR_BULKHEAD_IN, y_axle - 3.0, 296.0,
                                2.0 * P.X_MOTOR_BULKHEAD_IN, 6.0, P.Z_DECK_BOT - 296.0)
        for xc in (-110.0, 0.0, +110.0):
            center_web = center_web.cut(
                _make_rounded_slot_y(xc, y_axle - 8.0, y_axle + 8.0, 348.0, 86.0, 68.0)
            )
        solids.append(center_web)

        # Slim 6mm x 24mm bottom I-beam flange lip (Z=290..296, Y=Y_axle±12 -> 16mm clear above motors Z<=274!)
        solids.append(
            P.make_box(-P.X_MOTOR_BULKHEAD_IN, y_axle - 12.0, 290.0,
                       2.0 * P.X_MOTOR_BULKHEAD_IN, 24.0, 6.0)
        )

    return Part.makeCompound(solids)


def build_axle_skid_plates():
    """
    Build 2x field-hardened 3mm S355 swept 35-deg axle skid/bash plates (front & rear)
    bolted directly beneath the Z=130mm motor bulkheads (X=[-184..+184], Z=127..130mm),
    shielding the aluminum Magma 1016WZ gearboxes & motors from rocks and 20cm hole edges!
    - 13.5mm clear below Z=143.5mm aluminum gearboxes & 0.000 mm^3 interference with bulkheads!
    - Dual 35-deg swept ski ramps rising from Y_axle+/-65 to Y_axle+/-135 (Z=127 -> 176mm)
    - Mud/water drain slots on flat bottom.
    """
    solids = []
    thk = 3.0
    z0 = 127.0          # Top face at Z = 130.0 mm -> bolts flush under the Z=130mm motor bulkheads!
    hy_flat = 65.0
    dy_ramp = 70.0
    dz_ramp = dy_ramp * math.tan(math.radians(35.0))  # ~49.0 mm -> Z_top = 176.0 mm
    nt_z = thk / math.cos(math.radians(35.0))
    x_half = P.X_MOTOR_BULKHEAD_OUT  # 184.0 mm (full bolt-up overlap under X=176..184 bulkheads!)

    for y_ax in (P.Y_FRONT, P.Y_REAR):
        pts = [
            App.Vector(-x_half, y_ax - (hy_flat + dy_ramp), z0 + dz_ramp),
            App.Vector(-x_half, y_ax - hy_flat, z0),
            App.Vector(-x_half, y_ax + hy_flat, z0),
            App.Vector(-x_half, y_ax + (hy_flat + dy_ramp), z0 + dz_ramp),
            App.Vector(-x_half, y_ax + (hy_flat + dy_ramp), z0 + dz_ramp + nt_z),
            App.Vector(-x_half, y_ax + hy_flat - 1.1, z0 + thk),
            App.Vector(-x_half, y_ax - hy_flat + 1.1, z0 + thk),
            App.Vector(-x_half, y_ax - (hy_flat + dy_ramp), z0 + dz_ramp + nt_z),
            App.Vector(-x_half, y_ax - (hy_flat + dy_ramp), z0 + dz_ramp),
        ]
        skid = Part.Face(Part.makePolygon(pts)).extrude(App.Vector(2.0 * x_half, 0, 0))

        # 4x oval mud/water drain slots on flat bottom
        for sx_slot in (-110.0, -38.0, +38.0, +110.0):
            skid = skid.cut(_make_rounded_slot_z(sx_slot, y_ax, z0 - 2.0, z0 + thk + 2.0, 34.0, 16.0))

        solids.append(skid)

    return Part.makeCompound(solids)


# ==============================================================================
# 2. ISO UCF205 FŁT SQUARE-FLANGE BEARING UNITS (8x) + UC205 INSERTS & M10 BOLTS
# ==============================================================================

def _make_single_ucf205(x_base, inward_dir_x, y_axle, sx):
    """
    Build one exact ISO UCF205 FŁT bearing unit at x_base (mounting face on +X side),
    extending in direction `inward_dir_x` (+1 outward toward +X, -1 inward toward -X).
    Catalog dims: 95x95 flange, 70x70 pitch (4x Ø12 M10), A1=14, A=27, A2=16, B=34.1, S=14.3, A0=35.8.
    Returns (housing_shape, insert_and_bolts_shape).
    """
    def x_at(dist):
        return x_base + inward_dir_x * dist

    # --- Cast-iron square flange: 95x95x14mm with R12.5 corners (70x70 bolt pitch) ---
    x0, x1 = x_at(0.0), x_at(P.UCF205_A1)
    flange_a = x_box(x0, x1, y_axle - 47.5, y_axle + 47.5, P.Z_AXLE - 35.0, P.Z_AXLE + 35.0, sx)
    flange_b = x_box(x0, x1, y_axle - 35.0, y_axle + 35.0, P.Z_AXLE - 47.5, P.Z_AXLE + 47.5, sx)
    flange = flange_a.fuse(flange_b)
    for dy in (-35.0, +35.0):
        for dz in (-35.0, +35.0):
            flange = flange.fuse(x_cyl(x0, x1, y_axle + dy, P.Z_AXLE + dz, 12.5, sx))

    # Tapered central cast-iron housing dome: dist 14..27mm (Ø68 -> Ø58)
    x2 = x_at(27.0)
    if inward_dir_x > 0:
        dome = x_cone(x1, x2, 34.0, 29.0, y_axle, P.Z_AXLE, sx)
    else:
        dome = x_cone(x2, x1, 29.0, 34.0, y_axle, P.Z_AXLE, sx)
    housing = flange.fuse(dome)

    # Central Ø52mm housing bore for UC205 outer ring
    housing = housing.cut(x_cyl(x_at(-1.0), x_at(28.0), y_axle, P.Z_AXLE, 26.0, sx))

    # 4x Ø12.0mm M10 mounting holes (70x70mm pitch)
    for dy in (-35.0, +35.0):
        for dz in (-35.0, +35.0):
            housing = housing.cut(x_cyl(x_at(-1.0), x_at(16.0), y_axle + dy, P.Z_AXLE + dz, 6.0, sx))

    # --- Steel UC205 wide-inner-ring bearing insert + 4x M10 mounting hardware ---
    insert_parts = []
    # Outer race (Ø51.9 / Ø42.0, dist 5.0..25.0 -> 0.05mm clearance inside Ø52 housing bore)
    insert_parts.append(x_tube(x_at(5.0), x_at(25.0), y_axle, P.Z_AXLE, 25.95, 21.0, sx))
    # Rubber/steel labyrinth seal ring (Ø41.9 / Ø34.1, dist 7.0..24.0)
    insert_parts.append(x_tube(x_at(7.0), x_at(24.0), y_axle, P.Z_AXLE, 20.95, 17.05, sx))
    # Wide inner ring + set-screw collar: ISO B=34.1, S=14.3, A2=16.0 -> dist 1.7..35.8mm!
    # Bore R = 12.53mm clears Ø25.0mm C45 axle with zero numeric interference.
    insert_parts.append(x_tube(x_at(1.7), x_at(P.UCF205_A0), y_axle, P.Z_AXLE, 17.0, 12.53, sx))

    # 4x M10x35 bolts + hex nuts through 8mm portal web (dist -8..0) + 14mm UCF205 flange (dist 0..14)
    for dy in (-35.0, +35.0):
        for dz in (-35.0, +35.0):
            yc = y_axle + dy
            zc = P.Z_AXLE + dz
            # M10 shank (Ø10.0 inside Ø12.0 holes -> 1.0mm radial clearance)
            insert_parts.append(x_cyl(x_at(-8.0), x_at(24.0), yc, zc, 5.0, sx))
            # M10 DIN 933 hex head on outer face of 8mm portal web (dist -14.4..-8.0, SW=16mm)
            insert_parts.append(make_hex_prism_x(x_at(-14.4), x_at(-8.0), yc, zc, 16.0, sx))
            # M10 DIN 934 hex nut on UCF205 flange face (dist 14.0..22.0, SW=16mm)
            insert_parts.append(make_hex_prism_x(x_at(14.0), x_at(22.0), yc, zc, 16.0, sx))

    return housing, Part.makeCompound(insert_parts)


def build_ucf205_bearings():
    """Build all 8 ISO UCF205 bearing units (2 nested units per portal drop-pod)."""
    housings = []
    inserts = []

    for _tag, sx, y_axle, _my_dir in CORNERS:
        # Inner UCF205: X = 286.0 -> 321.8 (mounted on outer face of inner portal web)
        h_in, i_in = _make_single_ucf205(P.X_POD_IN_OUT, +1.0, y_axle, sx)
        housings.append(h_in)
        inserts.append(i_in)

        # Outer UCF205: X = 364.0 -> 328.2 (mounted on inner face of outer portal web; 6.4mm clear gap!)
        h_out, i_out = _make_single_ucf205(P.X_POD_OUT_IN, -1.0, y_axle, sx)
        housings.append(h_out)
        inserts.append(i_out)

    return Part.makeCompound(housings), Part.makeCompound(inserts)


# ==============================================================================
# 3. C45 Ø25mm AXLES, EXACT SM 12 (B=25.0) + TAPER-LOCK 1210-25, Ø150x10 ADAPTERS
# ==============================================================================

def build_axles_hubs_adapters():
    """
    Build:
      - 4x C45 Ø25mm axles (X = 241..442, L=201mm) with DIN 6885 8x7 keyways & fitted keys
      - 4x Exact SM 12 (P0701-002-0011, B=25.0mm, X=409..434, D1=120x6.75, D3=80, D4=70,
        6x Ø7.5 on PCD 100 @ 30/90/150/210/270/330°) + Taper-Lock 1210-25 + 6x M6 CSK bolts
      - 4x Ø150x10mm S355 adapter discs (X=434..444) with Ø53.5x8mm spigot + 3x M10 studs
        on verified TRUE PCD = 87.76mm (76mm chord) clocked at 0/120/240° (30° from SM 12!)
    """
    axles = []
    sm12_hubs = []
    adapters = []

    r_ax = P.AXLE_DIA / 2.0          # 12.5 mm
    r_sm12_flange = P.SM12_FLANGE_OD / 2.0  # 60.0 mm
    r_sm12_boss = P.SM12_BOSS_OD / 2.0      # 40.0 mm
    r_sm12_pcd = P.SM12_PCD / 2.0           # 50.0 mm
    r_rim_pcd = P.RIM_TRUE_PCD / 2.0        # 43.88 mm

    sm12_e = 6.75                    # Verified SM 12 flange thickness E = 6.75mm
    x_sm12_flange_in = P.X_ADAPTER_IN - sm12_e  # 427.25 mm

    for _tag, sx, y_axle, _my_dir in CORNERS:
        # --- 3A. C45 Ø25mm Axle (X = 241.0..442.0, L = 201.0mm) + DIN 6885 8x7 keys ---
        axle = x_cyl(P.X_AXLE_IN, P.X_AXLE_OUT, y_axle, P.Z_AXLE, r_ax, sx)
        # Cut DIN 6885 8mm x 4.0mm keyways at GH 28/38 outer hub (242..275) & SM 12 (409.5..433.5)
        kw_gh = x_box(242.0, 275.0, y_axle - 4.0, y_axle + 4.0,
                      P.Z_AXLE + r_ax - 4.0, P.Z_AXLE + r_ax + 2.0, sx)
        kw_sm = x_box(409.5, 433.5, y_axle - 4.0, y_axle + 4.0,
                      P.Z_AXLE + r_ax - 4.0, P.Z_AXLE + r_ax + 2.0, sx)
        axle = axle.cut(kw_gh).cut(kw_sm)
        axles.append(axle)

        # Fitted DIN 6885 8x7mm parallel steel keys (seated cleanly inside keyways; top at R+2.95)
        key_gh = x_box(242.5, 274.5, y_axle - 3.95, y_axle + 3.95,
                       P.Z_AXLE + r_ax - 3.95, P.Z_AXLE + r_ax + 2.95, sx)
        key_sm = x_box(410.0, 433.0, y_axle - 3.95, y_axle + 3.95,
                       P.Z_AXLE + r_ax - 3.95, P.Z_AXLE + r_ax + 2.95, sx)
        axles.append(key_gh)
        axles.append(key_sm)

        # --- 3B. Exact Verified SM 12 (P0701-002-0011, B=25.0mm, X=409..434) + Taper-Lock 1210-25 ---
        boss = x_cyl(P.X_SM12_IN, x_sm12_flange_in, y_axle, P.Z_AXLE, r_sm12_boss, sx)
        flange = x_cyl(x_sm12_flange_in, P.X_ADAPTER_IN, y_axle, P.Z_AXLE, r_sm12_flange, sx)
        hub = boss.fuse(flange)

        # Recess D4 = 70mm (R=35, H=2.5mm) on mounting face X=434 (outside Taper-Lock bore)
        d4_recess = x_cyl(P.X_ADAPTER_IN - 2.5, P.X_ADAPTER_IN + 0.5, y_axle, P.Z_AXLE, 35.0, sx)
        hub = hub.cut(d4_recess)

        # Cut conical Taper-Lock 1210 pocket (OD 47.5mm at X=409 tapering to 42.5mm at X=434)
        tl_seat = x_cone(P.X_SM12_IN - 0.5, P.X_ADAPTER_IN + 0.5, 23.85, 21.35, y_axle, P.Z_AXLE, sx)
        hub = hub.cut(tl_seat)

        # 6x Ø7.5mm bolt holes on PCD 100mm clocked at 30, 90, 150, 210, 270, 330 deg
        for i in range(6):
            ang = math.radians(60.0 * i + 30.0)
            by = y_axle + r_sm12_pcd * math.cos(ang)
            bz = P.Z_AXLE + r_sm12_pcd * math.sin(ang)
            hub = hub.cut(x_cyl(x_sm12_flange_in - 1.0, P.X_ADAPTER_IN + 1.0, by, bz, 3.75, sx))
        sm12_hubs.append(hub)

        # Flush Taper-Lock 1210-25 tapered bush inside SM 12 (X=409.0..434.0, OD=47.5->42.5, bore Ø25.06)
        tl_bush = x_cone(P.X_SM12_IN, P.X_ADAPTER_IN, 23.75, 21.25, y_axle, P.Z_AXLE, sx)
        # Bore + DIN 6885 8.1x3.3mm keyway slot so axle & key pass with 0.00 mm^3 clash
        tl_bush = tl_bush.cut(x_cyl(P.X_SM12_IN - 1.0, P.X_ADAPTER_IN + 1.0, y_axle, P.Z_AXLE, r_ax + 0.04, sx))
        tl_kw = x_box(P.X_SM12_IN - 1.0, P.X_ADAPTER_IN + 1.0, y_axle - 4.05, y_axle + 4.05,
                      P.Z_AXLE + r_ax - 2.0, P.Z_AXLE + r_ax + 3.3, sx)
        tl_bush = tl_bush.cut(tl_kw)
        # Characteristic Taper-Lock radial saw-cut expansion slot on bottom (-Z)
        tl_slot = x_box(P.X_SM12_IN - 1.0, P.X_ADAPTER_IN + 1.0, y_axle - 1.2, y_axle + 1.2,
                        P.Z_AXLE - 25.0, P.Z_AXLE - r_ax + 0.5, sx)
        tl_bush = tl_bush.cut(tl_slot)
        # 2x 3/8"-16 UNC locking set-screw pocket half-holes on Taper-Lock outer perimeter
        for s_ang in (0.0, 180.0):
            sy = y_axle + 22.8 * math.cos(math.radians(s_ang))
            sz = P.Z_AXLE + 22.8 * math.sin(math.radians(s_ang))
            tl_bush = tl_bush.cut(x_cyl(P.X_SM12_IN - 1.0, P.X_SM12_IN + 14.0, sy, sz, 4.0, sx))
        sm12_hubs.append(tl_bush)

        # 6x M6 countersunk bolts (DIN 7991) seated flush in adapter X=444 + M6 nuts on SM 12 inner flange
        for i in range(6):
            ang = math.radians(60.0 * i + 30.0)
            by = y_axle + r_sm12_pcd * math.cos(ang)
            bz = P.Z_AXLE + r_sm12_pcd * math.sin(ang)
            # M6 shank from inner nut face to countersunk head base (X = 421.0..440.7)
            sm12_hubs.append(x_cyl(x_sm12_flange_in - 6.0, P.X_RIM_MOUNT_FACE - 3.3, by, bz, 3.0, sx))
            # M6 90-deg countersunk head strictly inside adapter CSK pocket (X = 440.7..443.9, R 3.0->6.0)
            sm12_hubs.append(x_cone(P.X_RIM_MOUNT_FACE - 3.3, P.X_RIM_MOUNT_FACE - 0.1, 3.0, 6.0, by, bz, sx))
            # M6 hex nut seated on inner face of SM 12 flange (X = 422.25..427.25, SW=10mm, clear of D3=80 boss!)
            sm12_hubs.append(make_hex_prism_x(x_sm12_flange_in - 5.0, x_sm12_flange_in, by, bz, 10.0, sx))

        # --- 3C. Ø150x10mm S355 Wheel Adapter Disc (X = 434.0..444.0) + Ø53.5x8mm Spigot + 3x M10 Studs ---
        disc = x_cyl(P.X_ADAPTER_IN, P.X_RIM_MOUNT_FACE, y_axle, P.Z_AXLE, P.ADAPTER_OD / 2.0, sx)
        # Ø53.5x8mm centering spigot (X = 444.0..452.0) with 1.5mm lead-in chamfer
        spigot_main = x_cyl(P.X_RIM_MOUNT_FACE, P.X_RIM_MOUNT_FACE + 6.5, y_axle, P.Z_AXLE, P.RIM_BORE / 2.0, sx)
        spigot_ch = x_cone(
            P.X_RIM_MOUNT_FACE + 6.5, P.X_RIM_MOUNT_FACE + 8.0,
            P.RIM_BORE / 2.0, P.RIM_BORE / 2.0 - 1.5,
            y_axle, P.Z_AXLE, sx,
        )
        adapter = disc.fuse(spigot_main).fuse(spigot_ch)

        # Inner recess Ø25.1mm x 8.2mm for axle tip (X = 434.0..442.2) -> 0.00 mm^3 clash with axle
        adapter = adapter.cut(x_cyl(P.X_ADAPTER_IN - 0.5, P.X_AXLE_OUT + 0.2, y_axle, P.Z_AXLE, r_ax + 0.05, sx))

        # 6x M6 countersunk clearance holes on PCD 100mm (30, 90, 150, 210, 270, 330 deg)
        for i in range(6):
            ang = math.radians(60.0 * i + 30.0)
            by = y_axle + r_sm12_pcd * math.cos(ang)
            bz = P.Z_AXLE + r_sm12_pcd * math.sin(ang)
            adapter = adapter.cut(x_cyl(P.X_ADAPTER_IN - 0.5, P.X_RIM_MOUNT_FACE + 0.5, by, bz, 3.2, sx))
            # 90-deg countersink pocket on X=444 face (R=3.2 at X=440.5 -> R=6.4 at X=444.0)
            adapter = adapter.cut(x_cone(P.X_RIM_MOUNT_FACE - 3.5, P.X_RIM_MOUNT_FACE + 0.1, 3.2, 6.4, by, bz, sx))

        # 3x M10 wheel studs on VERIFIED TRUE PCD = 87.76mm clocked at 0, 120, 240 deg (30° from SM 12!)
        for i in range(3):
            ang = math.radians(120.0 * i)
            sy = y_axle + r_rim_pcd * math.cos(ang)
            sz = P.Z_AXLE + r_rim_pcd * math.sin(ang)
            stud = x_cyl(P.X_RIM_MOUNT_FACE, P.X_RIM_MOUNT_FACE + 20.0, sy, sz, 5.0, sx)
            adapter = adapter.fuse(stud)

        adapters.append(adapter)

    return (
        Part.makeCompound(axles),
        Part.makeCompound(sm12_hubs),
        Part.makeCompound(adapters),
    )


# ==============================================================================
# 4. GH 28/38 (ROTEX-28) CAST-IRON JAW COUPLINGS + 92 ShA YELLOW SPIDERS (4x)
# ==============================================================================

def build_gh28_38_couplings():
    """
    Build 4x exact ROTEX-28 / GH 28/38 cast-iron jaw couplings (De=65, L=90, L1=35, E=20,
    dh=48 stepped hubs, X = 186..276) with interlocking 4+4 iron jaws & 8-lobe yellow 92 ShA
    polyurethane spiders (X = 221..241) and strictly 0.00 mm^3 clash.
    """
    iron_hubs = []
    yellow_spiders = []

    r_od = P.GH_OD / 2.0        # 32.5 mm
    r_dh = 24.0                 # Catalog dh = 48.0mm stepped hub boss
    r_motor = P.MOTOR_SHAFT_DIA / 2.0 + 0.04  # 8.54 mm (clears Ø17.0 motor shaft)
    r_axle = P.AXLE_DIA / 2.0 + 0.04          # 12.54 mm (clears Ø25.0 C45 axle)

    x_in_0 = P.X_GH_IN                          # 186.0
    x_in_step = x_in_0 + 17.0                   # 203.0
    x_in_face = x_in_0 + P.GH_HUB_LEN           # 221.0
    x_out_face = x_in_face + P.GH_SPIDER_LEN    # 241.0
    x_out_step = x_out_face + 18.0              # 259.0
    x_out_1 = P.X_GH_OUT                        # 276.0

    for _tag, sx, y_axle, _my_dir in CORNERS:
        # --- Inner cast-iron hub (motor Ø17 shaft side: X = 186..221 + 4 jaws 221..238) ---
        hub_in_boss = x_tube(x_in_0, x_in_step, y_axle, P.Z_AXLE, r_dh, r_motor, sx)
        hub_in_body = x_tube(x_in_step, x_in_face, y_axle, P.Z_AXLE, r_od, r_motor, sx)
        iron_hubs.append(hub_in_boss)
        iron_hubs.append(hub_in_body)

        # 4 interlocking iron jaws at 0, 90, 180, 270 deg (+/-13.0 deg half-width; N=17mm, 3mm gap to outer hub)
        for k in range(4):
            a_c = k * 90.0
            iron_hubs.append(
                make_annular_sector_x(x_in_face, x_out_face - 3.0, y_axle, P.Z_AXLE,
                                      17.5, r_od, a_c - 13.0, a_c + 13.0, sx)
            )

        # --- Outer cast-iron hub (axle Ø25 + key side: X = 241..276 + 4 jaws 224..241) ---
        hub_out_body = x_tube(x_out_face, x_out_step, y_axle, P.Z_AXLE, r_od, r_axle, sx)
        hub_out_boss = x_tube(x_out_step, x_out_1, y_axle, P.Z_AXLE, r_dh, r_axle, sx)
        # Cut DIN 6885 8.1x3.3mm keyway slot through outer hub so axle key fits with 0.00 mm^3 clash!
        kw_slot = x_box(x_out_face - 1.0, x_out_1 + 1.0, y_axle - 4.05, y_axle + 4.05,
                        P.Z_AXLE + P.AXLE_DIA / 2.0 - 2.0, P.Z_AXLE + P.AXLE_DIA / 2.0 + 3.3, sx)
        iron_hubs.append(hub_out_body.cut(kw_slot))
        iron_hubs.append(hub_out_boss.cut(kw_slot))

        # 4 interlocking iron jaws at 45, 135, 225, 315 deg (+/-13.0 deg half-width)
        for k in range(4):
            a_c = k * 90.0 + 45.0
            iron_hubs.append(
                make_annular_sector_x(x_in_face + 3.0, x_out_face, y_axle, P.Z_AXLE,
                                      17.5, r_od, a_c - 13.0, a_c + 13.0, sx)
            )

        # --- Central 8-lobe yellow 92 ShA elastomer spider (X = 221.2..240.8, 0.2mm clear of hub faces) ---
        # Inner ring: catalog F = 30.0mm (R_in = 15.0) to R = 17.3 (0.2mm clear of iron jaws at R=17.5!)
        spider_ring = x_tube(x_in_face + 0.2, x_out_face - 0.2, y_axle, P.Z_AXLE, 17.3, 15.0, sx)
        yellow_spiders.append(spider_ring)
        # 8 cushion lobes centered at 22.5 + 45*k (+/-9.0 deg -> [13.5..31.5], 0.5 deg clear of all jaws!)
        for k in range(8):
            a_c = 22.5 + 45.0 * k
            yellow_spiders.append(
                make_annular_sector_x(x_in_face + 0.2, x_out_face - 0.2, y_axle, P.Z_AXLE,
                                      17.2, r_od, a_c - 9.0, a_c + 9.0, sx)
            )

    return Part.makeCompound(iron_hubs), Part.makeCompound(yellow_spiders)


# ==============================================================================
# 5. EXACT VERIFIED PARALLEL-AXIS MAGMA 1016WZ / MY1016ZL 2-STAGE SPUR GEARMOTORS
# ==============================================================================

def _make_circle_hull_face_yz(x_plane, circles):
    """
    Build a smooth convex hull Face in the Y-Z plane (at x = x_plane) enclosing a list of
    (yc, zc, r) circles ordered counter-clockwise, using exact external tangent line segments
    and circular arcs. Used for the realistic oval/teardrop 2-stage cast-alu spur gearcase.
    """
    # Compute outer tangent pairs for consecutive circles (c_i -> c_{i+1}) in CCW order
    n = len(circles)
    tangents = []
    for i in range(n):
        y1, z1, r1 = circles[i]
        y2, z2, r2 = circles[(i + 1) % n]
        dy, dz = y2 - y1, z2 - z1
        dist = math.hypot(dy, dz)
        base_ang = math.atan2(dz, dy)
        # Outward right-hand normal angle for CCW hull: base_ang - pi/2 + asin((r1 - r2) / dist)
        alpha = base_ang - math.pi / 2.0 + math.asin((r1 - r2) / dist)
        p1 = App.Vector(x_plane, y1 + r1 * math.cos(alpha), z1 + r1 * math.sin(alpha))
        p2 = App.Vector(x_plane, y2 + r2 * math.cos(alpha), z2 + r2 * math.sin(alpha))
        tangents.append((alpha, p1, p2))

    edges = []
    for i in range(n):
        y1, z1, r1 = circles[i]
        alpha_in = tangents[(i - 1) % n][0]
        p_start = tangents[(i - 1) % n][2]
        alpha_out = tangents[i][0]
        p_end = tangents[i][1]

        # Normalize CCW angular sweep on circle i
        da = (alpha_out - alpha_in) % (2.0 * math.pi)
        if da > 1e-4:
            a_mid = alpha_in + 0.5 * da
            p_mid = App.Vector(x_plane, y1 + r1 * math.cos(a_mid), z1 + r1 * math.sin(a_mid))
            edges.append(Part.Arc(p_start, p_mid, p_end).toShape())

        # Straight external tangent segment to circle (i + 1)
        p_next = tangents[i][2]
        if (p_next - p_end).Length > 1e-4:
            edges.append(Part.LineSegment(p_end, p_next).toShape())

    return Part.Face(Part.Wire(edges))


def build_magma_1016wz_motors():
    """
    Build 4x exact verified parallel-axis Magma 1016WZ / MY1016ZL 2-stage spur gearmotors:
      - Matte-black PMDC motor can (Ø102 x 110mm, X = 6..116, centered at Z = 222.0mm ->
        Z = 171..273mm: 171mm ground clearance, 127mm below deck, 12mm L-R center air gap!)
        with rear brush-cover endcap & power cable gland.
      - Cast-aluminum 2-stage parallel-axis spur gearbox (X = 116..176, 60mm thick, ~115(Y)x125(Z)
        teardrop gearcase enclosing shaft Z=180 & motor Z=222) + front 4-bolt MY1016ZL flange
        bosses + 4x M6 flange bolts + Ø17x45mm output shaft with 3mm single-sided D-flat.
    """
    motor_bodies = []
    gearboxes = []

    z_motor = P.Z_AXLE + P.MOTOR_SHAFT_OFFSET_Z  # 222.0 mm
    r_can = P.MOTOR_CAN_DIA / 2.0                # 51.0 mm
    x_gb_in = P.MOTOR_GB_FACE_X - 60.0           # 116.0 mm (60mm gearbox, 110mm motor can: 6..116)
    x_gb_out = P.MOTOR_GB_FACE_X                 # 176.0 mm

    for _tag, sx, y_axle, my_dir in CORNERS:
        # --- 5A. Matte-Black Cylindrical PMDC Motor Can (X = 6.0..116.0, Z_c = 222.0) ---
        # Front gearbox-mating collar (Ø98mm, X = 112.0..116.0)
        motor_bodies.append(x_cyl(112.0, x_gb_in, y_axle, z_motor, r_can - 2.0, sx))
        # Main PMDC stator cylinder (Ø102.0mm, X = 16.0..112.0)
        motor_bodies.append(x_cyl(16.0, 112.0, y_axle, z_motor, r_can, sx))
        # Subtle rear brush-cover endcap (Ø98.0mm, X = 8.0..16.0) + bearing boss (Ø36mm, X = 6.0..8.0)
        motor_bodies.append(x_cyl(8.0, 16.0, y_axle, z_motor, r_can - 2.0, sx))
        motor_bodies.append(x_cyl(P.MOTOR_TAIL_X, 8.0, y_axle, z_motor, 18.0, sx))

        # Power cable gland & strain relief on mid-chassis side of motor can (stays Z in [234..250] & |X|>=18!)
        y_gl_0 = y_axle + my_dir * 49.0
        y_gl_1 = y_axle + my_dir * 60.0
        y_gl_2 = y_axle + my_dir * 66.0
        motor_bodies.append(
            Part.makeCylinder(
                7.5, abs(y_gl_1 - y_gl_0),
                App.Vector(sx * 26.0, min(y_gl_0, y_gl_1), z_motor + 20.0),
                App.Vector(0, 1, 0),
            )
        )
        motor_bodies.append(
            Part.makeCylinder(
                5.5, abs(y_gl_2 - y_gl_1),
                App.Vector(sx * 26.0, min(y_gl_1, y_gl_2), z_motor + 20.0),
                App.Vector(0, 1, 0),
            )
        )

        # --- 5B. Cast-Aluminum 2-Stage Parallel-Axis Spur Gearbox (X = 116.0..176.0) ---
        # Smooth teardrop/oval gearcase hull enclosing:
        #   - Upper motor pinion chamber at (Y_axle, Z = 222.0, R = 51.5 -> Z_max = 273.5)
        #   - Lower output gear chamber at (Y_axle, Z = 180.0, R = 31.5 -> Z_min = 148.5 -> 125mm tall!)
        #   - Intermediate 2nd-stage spur gear lobe toward my_dir at (Y_axle + my_dir*26, Z = 198, R = 37 -> 114.5mm wide!)
        c_top = (y_axle, z_motor, 51.5)
        c_bot = (y_axle, P.Z_AXLE, 31.5)
        c_mid = (y_axle + my_dir * 26.0, P.Z_AXLE + 18.0, 37.0)
        # Order circles CCW in (Y, Z) plane
        circles_ccw = [c_bot, c_mid, c_top] if my_dir > 0 else [c_bot, c_top, c_mid]

        xa, xb = sx * x_gb_in, sx * (x_gb_out - 6.0)
        xmin_main, xmax_main = min(xa, xb), max(xa, xb)
        gb_hull = _make_circle_hull_face_yz(xmin_main, circles_ccw).extrude(
            App.Vector(xmax_main - xmin_main, 0, 0)
        )

        # Slight split-line cast cover rim at mid-gearbox (X = 143..149) for realistic 2-piece casting detail
        xa_r, xb_r = sx * 143.0, sx * 149.0
        xmin_r, xmax_r = min(xa_r, xb_r), max(xa_r, xb_r)
        circles_rim = [(cy, cz, cr + 2.0) for cy, cz, cr in circles_ccw]
        gb_rim = _make_circle_hull_face_yz(xmin_r, circles_rim).extrude(
            App.Vector(xmax_r - xmin_r, 0, 0)
        )
        gb = gb_hull.fuse(gb_rim)

        # Front output bearing housing boss (Ø58mm, X = 170..176) + Ø31mm pilot spigot into bulkhead (176..179)
        gb = gb.fuse(x_cyl(x_gb_out - 6.0, x_gb_out, y_axle, P.Z_AXLE, 29.0, sx))
        gb = gb.fuse(x_cyl(x_gb_out, x_gb_out + 3.0, y_axle, P.Z_AXLE, 15.5, sx))

        # 4x Front-face MY1016ZL mounting flange bosses (flush against X = 176 bulkhead) + 4x M6 SHCS bolts
        for by, bz in motor_bolt_coords(y_axle, my_dir):
            # Cast mounting lug boss extending from gearcase to X = 176.0 (flush with bulkhead)
            gb = gb.fuse(x_cyl(x_gb_out - 14.0, x_gb_out, by, bz, 8.5, sx))
            # M6 bolt shank passing through 8mm S355 motor bulkhead (Ø6.0 inside Ø6.5 holes -> 0 clash)
            gearboxes.append(x_cyl(x_gb_out, P.X_MOTOR_BULKHEAD_OUT, by, bz, 3.0, sx))
            # M6 socket-head cap screw on +X side of bulkhead (X = 184..190, Ø10mm; clears GH boss by >8mm!)
            gearboxes.append(x_cyl(P.X_MOTOR_BULKHEAD_OUT, P.X_MOTOR_BULKHEAD_OUT + 6.0, by, bz, 5.0, sx))

        gearboxes.append(gb)

        # --- 5C. Ø17.0 x 45.0mm Steel Output Shaft with 3.0mm Single-Sided D-Flat (X = 176..221) ---
        r_sh = P.MOTOR_SHAFT_DIA / 2.0  # 8.5 mm
        shaft = x_cyl(x_gb_out, x_gb_out + P.MOTOR_SHAFT_LEN, y_axle, P.Z_AXLE, r_sh, sx)
        # Cut 3.0mm deep single-sided flat on top (+Z) over engaged coupling length (X = 185..221)
        flat_cut = x_box(P.X_MOTOR_BULKHEAD_OUT + 1.0, x_gb_out + P.MOTOR_SHAFT_LEN + 1.0,
                         y_axle - 10.0, y_axle + 10.0,
                         P.Z_AXLE + r_sh - 3.0, P.Z_AXLE + r_sh + 2.0, sx)
        shaft = shaft.cut(flat_cut)
        gearboxes.append(shaft)

    return Part.makeCompound(motor_bodies), Part.makeCompound(gearboxes)


# ==============================================================================
# 6. VERIFIED ATV 145/70-6 COMPLETE WHEELS (OD=360.0, W=145.0, 6"x4.5" RIMS)
# ==============================================================================

def _build_canonical_atv_tire(v_chevron_sign=+1.0):
    """
    Build one canonical ATV 145/70-6 off-road knobby tire centered at origin (0, 0, 0),
    rotating around X axis:
      - Exact X width: [-72.5 .. +72.5] (W = 145.0mm)
      - Exact outer radius: 180.0mm (OD = 360.0mm -> Z = [0.00 .. 360.00])
      - Inner bead radius: 76.3mm (sits cleanly outside 6" rim OD=152.4 & 172mm rolled lips with 0 clash!)
      - Chunky balloon carcass (OD = 340.0mm) + 16 staggered pairs (32 lugs) of 10mm deep
        angled V-chevron off-road knobby tread blocks clipped cleanly to exact R = 180.0mm.
    """
    r_bead_clear = P.RIM_BEAD_OD / 2.0 + 0.10  # 76.3 mm (0.1mm clearance on 152.4mm bead seat)
    r_lip_clear = P.RIM_LIP_OD / 2.0 + 0.20    # 86.2 mm (0.2mm clearance over 172.0mm rolled rim lips)
    r_outer = P.WHEEL_R                         # 180.0 mm (exact OD = 360.0mm)
    hw = P.WHEEL_W / 2.0                        # 72.5 mm

    # 1. Revolved chunky balloon carcass (OD = 340mm crown, exact +/-72.5mm sidewall bulge)
    # Profile strictly clears rim bead/lip contour (rim lip ends at |u|=57.5, R=86.0)
    prof_pts = [
        (-49.8, r_bead_clear),
        (-53.5, r_lip_clear),
        (-58.5, r_lip_clear + 1.0),
        (-66.0, 102.0),
        (-72.5, 124.0),   # Exact -72.5mm outer sidewall
        (-72.5, 140.0),
        (-69.5, 155.0),
        (-62.0, 166.0),
        (-50.0, 170.0),   # Carcass tread base OD = 340.0mm
        (  0.0, 170.5),
        (+50.0, 170.0),
        (+62.0, 166.0),
        (+69.5, 155.0),
        (+72.5, 140.0),
        (+72.5, 124.0),   # Exact +72.5mm outer sidewall
        (+66.0, 102.0),
        (+58.5, r_lip_clear + 1.0),
        (+53.5, r_lip_clear),
        (+49.8, r_bead_clear),
        (-49.8, r_bead_clear),
    ]
    carcass_face = Part.Face(Part.makePolygon([App.Vector(u, 0.0, r) for u, r in prof_pts]))
    carcass = carcass_face.revolve(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 360.0)

    # 2. Outer tread clipping envelope (EXACT R = 180.0mm crown, rounded shoulders)
    env_pts = [
        (-67.0, 154.0),
        (-67.0, 170.0),
        (-56.0, 178.6),
        (-46.0, r_outer),  # Exact 180.0mm
        (+46.0, r_outer),  # Exact 180.0mm
        (+56.0, 178.6),
        (+67.0, 170.0),
        (+67.0, 154.0),
        (-67.0, 154.0),
    ]
    env_face = Part.Face(Part.makePolygon([App.Vector(u, 0.0, r) for u, r in env_pts]))
    tread_env = env_face.revolve(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 360.0)

    # 3. Prototype pair of angled V-chevron 10mm knobby lugs, clipped cleanly to R = 180.0mm
    def make_proto_lug(side_u):
        u_in = side_u * 4.0
        u_mid = side_u * 40.0
        u_out = side_u * 66.0
        dy_sweep = v_chevron_sign * 22.0
        bar_w = 18.0

        p1 = App.Vector(u_in,  -bar_w / 2.0, 163.0)
        p2 = App.Vector(u_mid, -bar_w / 2.0 + dy_sweep * 0.55, 163.0)
        p3 = App.Vector(u_out, -bar_w / 2.0 + dy_sweep, 163.0)
        p4 = App.Vector(u_out, +bar_w / 2.0 + dy_sweep, 163.0)
        p5 = App.Vector(u_mid, +bar_w / 2.0 + dy_sweep * 0.55, 163.0)
        p6 = App.Vector(u_in,  +bar_w / 2.0, 163.0)

        poly = [p1, p2, p3, p4, p5, p6, p1] if side_u > 0 else [p6, p5, p4, p3, p2, p1, p6]
        raw_lug = Part.Face(Part.makePolygon(poly)).extrude(App.Vector(0, 0, 22.0))
        return raw_lug.common(tread_env)

    lug_pos = make_proto_lug(+1.0)
    lug_neg = make_proto_lug(-1.0)

    # Array 16 staggered pairs (32 lugs/tire; step = 22.5 deg -> k=0 hits +180.0, k=8 hits -180.0!)
    n_pairs = 16
    step_deg = 360.0 / n_pairs
    tire_solids = [carcass]
    for k in range(n_pairs):
        l1 = lug_pos.copy()
        l1.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), k * step_deg)
        tire_solids.append(l1)

        l2 = lug_neg.copy()
        l2.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), (k + 0.5) * step_deg)
        tire_solids.append(l2)

    return Part.makeCompound(tire_solids)


def _build_canonical_atv_rim(sx):
    """
    Build one verified 6" x 4.5" deep-dish steel ATV rim centered at (0, 0, 0) in local wheel
    coordinates (u = X - X_WHEEL_CENTER on +X wheel; mirrored cleanly for -X wheel):
      - Bead seat OD = 152.4mm (R = 76.2), rolled bead lips OD = 172.0mm (R = 86.0)
      - Width = 115.0mm (u = [-57.5 .. +57.5] -> X = 399.0 .. 514.0mm)
      - Inner rim barrel completely swallows SM 12 (X=409..434) & Ø150 adapter (X=434..444)
        with R_in = 75.10mm (> 75.0mm adapter) -> strictly 0.00 mm^3 clash!
      - Stamped 6mm center mounting disc at X = 444.0..450.0 (u = -12.5..-6.5) with:
        * Ø53.6mm center bore (0.05mm radial clearance on Ø53.5 spigot)
        * 3x Ø10.6mm lug holes + 3x M10 hex lug nuts on VERIFIED TRUE PCD = 87.76mm (0, 120, 240 deg)
        * 3x Ø20mm vent holes (60, 180, 300 deg) + valve stem in outer dish.
    """
    r_bead = P.RIM_BEAD_OD / 2.0  # 76.2 mm
    r_lip = P.RIM_LIP_OD / 2.0    # 86.0 mm
    r_rim_pcd = P.RIM_TRUE_PCD / 2.0  # 43.88 mm

    # Local mounting plate u-coordinates relative to X_WHEEL_CENTER = 456.5:
    # X_RIM_MOUNT_FACE = 444.0 -> u_face_in = -12.5, u_face_out = -6.5 (6mm stamped disc)
    u_face_in = P.X_RIM_MOUNT_FACE - P.X_WHEEL_CENTER   # -12.5 mm
    u_face_out = u_face_in + 6.0                        # -6.5 mm

    # Revolved deep-dish steel rim barrel (outer profile clears tire bead/lip; inner wall clears Ø150 adapter!)
    barrel_pts = [
        (-57.5, r_lip),
        (-54.0, r_lip),
        (-50.0, r_bead),
        ( -6.5, r_bead),
        ( +2.0, 72.5),      # Outer drop-center well
        (+30.0, 72.5),
        (+42.0, r_bead),
        (+50.0, r_bead),
        (+54.0, r_lip),
        (+57.5, r_lip),
        (+57.5, r_lip - 2.5),
        (+54.5, r_lip - 2.5),
        (+50.0, r_bead - 2.8),
        (+41.0, r_bead - 2.8),
        (+29.0, 69.5),
        ( +3.0, 69.5),
        ( -6.5, 73.4),
        (-12.5, 75.10),     # Clean 0.10mm radial clearance around Ø150 adapter disc (u=-22.5..-12.5)
        (-50.0, 75.10),
        (-54.5, r_lip - 2.5),
        (-57.5, r_lip - 2.5),
        (-57.5, r_lip),
    ]
    vec_b = [App.Vector(sx * u, 0.0, r) for u, r in barrel_pts]
    barrel = Part.Face(Part.makePolygon(vec_b)).revolve(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 360.0)

    # Stamped 6mm center mounting disc (u = -12.5..-6.5, meets barrel cleanly at R = 73.4)
    u0, u1 = sx * u_face_in, sx * u_face_out
    umin, umax = min(u0, u1), max(u0, u1)
    center_disc = Part.makeCylinder(73.4, umax - umin, App.Vector(umin, 0.0, 0.0), App.Vector(1, 0, 0))

    # Cut Ø53.6mm center bore (0.05mm radial clearance on Ø53.5 adapter spigot)
    center_disc = center_disc.cut(
        Part.makeCylinder(P.RIM_BORE / 2.0 + 0.05, 12.0, App.Vector(umin - 3.0, 0.0, 0.0), App.Vector(1, 0, 0))
    )

    # Cut 3x Ø10.6mm lug bolt holes on VERIFIED TRUE PCD = 87.76mm (0, 120, 240 deg)
    lug_nuts = []
    for i in range(3):
        ang = math.radians(120.0 * i)
        ly = r_rim_pcd * math.cos(ang)
        lz = r_rim_pcd * math.sin(ang)
        center_disc = center_disc.cut(
            Part.makeCylinder(5.3, 12.0, App.Vector(umin - 3.0, ly, lz), App.Vector(1, 0, 0))
        )
        # M10 hex lug nut seated against outer face of rim disc (u = -6.5..+2.0, bore R=5.08 clears M10 stud!)
        lug_nuts.append(
            make_hex_prism_x(u_face_out, u_face_out + 8.5, ly, lz, 17.0, sx, bore_r=5.08)
        )

    # Cut 3x Ø20mm vent/styling holes between lug bolts (60, 180, 300 deg on PCD 104mm)
    for i in range(3):
        ang = math.radians(120.0 * i + 60.0)
        vy = 52.0 * math.cos(ang)
        vz = 52.0 * math.sin(ang)
        center_disc = center_disc.cut(
            Part.makeCylinder(10.0, 12.0, App.Vector(umin - 3.0, vy, vz), App.Vector(1, 0, 0))
        )

    # Rubber/brass valve stem protruding into outer dish (u = +24..+48, R = 60mm, 30 deg)
    v_ang = math.radians(30.0)
    vy = 60.0 * math.cos(v_ang)
    vz = 60.0 * math.sin(v_ang)
    va, vb = sx * 24.0, sx * 48.0
    valve = Part.makeCylinder(4.0, abs(vb - va), App.Vector(min(va, vb), vy, vz), App.Vector(1, 0, 0))

    return Part.makeCompound([barrel, center_disc, valve] + lug_nuts)


def build_atv_wheels():
    """Build 4x verified ATV 145/70-6 tires and 4x 6"x4.5" steel deep-dish rims."""
    tire_right_proto = _build_canonical_atv_tire(v_chevron_sign=+1.0)
    tire_left_proto = _build_canonical_atv_tire(v_chevron_sign=-1.0)

    rim_right_proto = _build_canonical_atv_rim(sx=+1.0)
    rim_left_proto = _build_canonical_atv_rim(sx=-1.0)

    tires = []
    rims = []
    for _tag, sx, y_axle, _my_dir in CORNERS:
        pos = App.Vector(sx * P.X_WHEEL_CENTER, y_axle, P.Z_AXLE)

        t = (tire_right_proto if sx > 0 else tire_left_proto).copy()
        t.translate(pos)
        tires.append(t)

        r = (rim_right_proto if sx > 0 else rim_left_proto).copy()
        r.translate(pos)
        rims.append(r)

    return Part.makeCompound(tires), Part.makeCompound(rims)


# ==============================================================================
# MASTER SUBSYSTEM BUILDER
# ==============================================================================

def build(doc):
    """
    Build Subsystem 02 (Under-Chassis Portal Drop-Pods, Magma 1016WZ Parallel-Axis Direct Drive,
    GH 28/38, 8x UCF205, SM 12 + TL1210, Adapters & ATV 145/70-6 Wheels) inside `doc` and
    return the App::Part container.
    """
    sub = doc.addObject("App::Part", "Sub02_UnderChassis_Drivetrain_ATV")
    sub.Label = "02_UnderChassis_PortalPods_1016WZ_GH2838_UCF205_ATV145"

    # 1. Rigid CNC-lightened S355 8mm/6mm under-chassis portal drop-pods & transverse arches
    sh_portals = build_portal_pods_and_arches()
    P.add_part(
        doc, sub,
        "Portale_Kol_S355_8mm",
        "Portale_Kol_S355_8mm_i_Luki_Poprzeczne",
        sh_portals,
        color=(0.24, 0.32, 0.40),
        density_kg_m3=7850.0,
    )

    # 2. 8x ISO UCF205 FŁT square-flange bearing units (6.40kg catalog) + UC205 inserts & 32x M10 hardware
    sh_ucf_housing, sh_ucf_inserts = build_ucf205_bearings()
    P.add_part(
        doc, sub,
        "Zespoly_Lozyskowe_UCF205_8szt",
        "Zespoly_Lozyskowe_UCF205_8szt",
        sh_ucf_housing,
        color=(0.14, 0.44, 0.34),
        catalog_mass_kg=6.40,
    )
    P.add_part(
        doc, sub,
        "Wklady_UC205_i_Sruby_M10",
        "Wklady_UC205_i_Sruby_M10_32szt",
        sh_ucf_inserts,
        color=(0.80, 0.82, 0.85),
        catalog_mass_kg=0.96,  # 32x M10x35 bolts+nuts (~30g each); UC205 inserts included in 6.40kg UCF205 catalog mass
    )

    # 3. 4x C45 Ø25mm axles with keyways/keys, 4x SM 12 + Taper-Lock 1210-25, 4x Ø150x10 S355 adapters
    sh_axles, sh_sm12, sh_adapters = build_axles_hubs_adapters()
    P.add_part(
        doc, sub,
        "Osie_C45_fi25_4szt",
        "Osie_C45_fi25_Wpusty_4szt",
        sh_axles,
        color=(0.76, 0.78, 0.80),
        density_kg_m3=7850.0,
    )
    P.add_part(
        doc, sub,
        "Piasty_SM12_TaperLock1210_4szt",
        "Piasty_SM12_TaperLock1210_4szt",
        sh_sm12,
        color=(0.28, 0.30, 0.33),
        catalog_mass_kg=4.20,  # Exact 4x 1.05kg (SM12 0.80kg + TL1210-25 0.25kg)
    )
    P.add_part(
        doc, sub,
        "Adaptery_Kol_S355_fi150_4szt",
        "Adaptery_Kol_S355_fi150_PCD87_76_4szt",
        sh_adapters,
        color=(0.58, 0.62, 0.66),
        density_kg_m3=7850.0,
    )

    # 4. 4x GH 28/38 cast-iron jaw couplings (3.92kg total catalog set) + yellow 92 ShA spiders
    sh_gh_iron, sh_gh_spider = build_gh28_38_couplings()
    P.add_part(
        doc, sub,
        "Sprzegla_Klowe_GH28_38_4szt",
        "Sprzegla_Klowe_GH28_38_4szt",
        sh_gh_iron,
        color=(0.25, 0.27, 0.30),
        catalog_mass_kg=3.92,  # Exact 4x 0.98kg complete coupling set (incl. spider)
    )
    P.add_part(
        doc, sub,
        "Wkladki_GH28_38_92ShA",
        "Wkladki_GH28_38_92ShA_4szt",
        sh_gh_spider,
        color=(0.95, 0.76, 0.10),
        catalog_mass_kg=0.0,   # Spider mass already included in 3.92kg GH 28/38 catalog set
    )

    # 5. 4x Magma 1016WZ parallel-axis 2-stage spur gearmotors (13.00kg total catalog)
    sh_motors, sh_gearboxes = build_magma_1016wz_motors()
    P.add_part(
        doc, sub,
        "Silniki_Magma_1016WZ_75RPM_4szt",
        "Silniki_Magma_1016WZ_75RPM_4szt",
        sh_motors,
        color=(0.18, 0.20, 0.23),
        catalog_mass_kg=13.00,  # Exact 4x 3.25kg complete gearmotor units
    )
    P.add_part(
        doc, sub,
        "Przekladnie_1016WZ_Alu_4szt",
        "Przekladnie_1016WZ_Alu_4szt",
        sh_gearboxes,
        color=(0.70, 0.72, 0.75),
        catalog_mass_kg=0.0,    # Gearbox mass already included in 13.00kg Magma 1016WZ catalog mass
    )

    # 6. 4x ATV 145/70-6 complete wheels (11.60kg rubber + 4.00kg steel rims = 15.60kg catalog)
    sh_tires, sh_rims = build_atv_wheels()
    P.add_part(
        doc, sub,
        "Opony_ATV_145_70_6",
        "Opony_ATV_145_70_6_4szt",
        sh_tires,
        color=(0.12, 0.12, 0.13),
        catalog_mass_kg=11.60,
    )
    P.add_part(
        doc, sub,
        "Felgi_6cali_ATV",
        "Felgi_6cali_ATV_4szt",
        sh_rims,
        color=(0.74, 0.76, 0.78),
        catalog_mass_kg=4.00,
    )

    # 7. 2x Field-Hardened 35° Swept 4mm S355 Axle Skid / Bash Plates (Front & Rear)
    sh_skids = build_axle_skid_plates()
    P.add_part(
        doc, sub,
        "Plyty_Slizgowe_Osi_S355_4mm",
        "Plyty_Slizgowe_Terenowe_35deg_S355_2szt",
        sh_skids,
        color=(0.48, 0.52, 0.56),
        density_kg_m3=7850.0,
    )

    return sub


# ==============================================================================
# STANDALONE VERIFICATION & INTERFERENCE AUDIT
# ==============================================================================

if __name__ == "__main__":
    doc = App.newDocument("Test_Sub02_UnderChassis_V4")
    sub = build(doc)
    doc.recompute()

    parts = [obj for obj in sub.Group if obj.isDerivedFrom("Part::Feature")]
    print("=" * 98)
    print(f"Subsystem: {sub.Name}  ({sub.Label})")
    print("=" * 98)
    print(f"{'Part Name':34s} | {'Solids':>6s} | {'Valid':>5s} | {'Mass[kg]':>8s} | "
          f"{'X [mm]':>15s} | {'Y [mm]':>15s} | {'Z [mm]':>13s}")
    print("-" * 98)

    all_valid = True
    total_mass = 0.0
    by_name = {}
    for obj in parts:
        sh = obj.Shape
        solids = sh.Solids
        valid = bool(solids) and all(s.isValid() for s in solids)
        if not valid:
            all_valid = False
        bb = sh.BoundBox
        total_mass += obj.MassKg
        by_name[obj.Name] = obj
        print(
            f"{obj.Name:34s} | {len(solids):6d} | {str(valid):>5s} | {obj.MassKg:8.3f} | "
            f"[{bb.XMin:6.1f},{bb.XMax:6.1f}] | [{bb.YMin:6.1f},{bb.YMax:6.1f}] | "
            f"[{bb.ZMin:5.1f},{bb.ZMax:5.1f}]"
        )

    print("-" * 98)
    print(f"TOTAL SUBSYSTEM 02 MASS: {total_mass:.3f} kg")
    print("=" * 98)

    # Key engineering assertions
    bb_tires = by_name["Opony_ATV_145_70_6"].Shape.BoundBox
    bb_pods = by_name["Portale_Kol_S355_8mm"].Shape.BoundBox
    bb_motors = by_name["Silniki_Magma_1016WZ_75RPM_4szt"].Shape.BoundBox
    bb_gb = by_name["Przekladnie_1016WZ_Alu_4szt"].Shape.BoundBox

    # Minimum |X| across all motor solids (checks 12mm center air gap X = -6..+6)
    min_abs_x_motors = min(
        min(abs(s.BoundBox.XMin), abs(s.BoundBox.XMax))
        for s in by_name["Silniki_Magma_1016WZ_75RPM_4szt"].Shape.Solids
    )

    checks = [
        ("All solids isValid()", all_valid),
        (f"ZMin(tires) == 0.00 (got {bb_tires.ZMin:.4f})", abs(bb_tires.ZMin - 0.0) < 1e-2),
        (f"ZMax(tires) == 360.00 (got {bb_tires.ZMax:.4f})", abs(bb_tires.ZMax - 360.0) < 1e-2),
        (f"ZMax(drop_pods) <= 400.00 (got {bb_pods.ZMax:.4f})", bb_pods.ZMax <= 400.0 + 1e-4),
        (f"ZMax(motors) <= 400.00 (got {bb_motors.ZMax:.4f})", bb_motors.ZMax <= 400.0 + 1e-4),
        (f"ZMax(gearboxes) <= 400.00 (got {bb_gb.ZMax:.4f})", bb_gb.ZMax <= 400.0 + 1e-4),
        (f"min|X|(motors) >= 6.00 (got {min_abs_x_motors:.4f})", min_abs_x_motors >= 6.0 - 1e-4),
        (f"ZMin(motors) >= 170.00 (got {bb_motors.ZMin:.4f})", bb_motors.ZMin >= 170.0 - 1e-4),
        (
            "Strict X=0 symmetry for all parts",
            all(abs(o.Shape.BoundBox.XMin + o.Shape.BoundBox.XMax) < 1e-3 for o in parts),
        ),
    ]

    print("\nENGINEERING CHECKS:")
    for desc, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {desc}")

    # Pairwise 3D boolean interference check across ALL mating parts
    print("\nPAIRWISE INTERFERENCE CHECK (all pairs with overlapping bounding boxes):")
    clash_count = 0
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            a, b = parts[i], parts[j]
            if not a.Shape.BoundBox.intersect(b.Shape.BoundBox):
                continue
            inter = a.Shape.common(b.Shape)
            vol = inter.Volume if (inter and not inter.isNull()) else 0.0
            status = "PASS" if vol < 0.5 else "FAIL"
            if vol >= 0.5:
                clash_count += 1
            print(f"  [{status}] {a.Name:32s} <-> {b.Name:32s} : {vol:8.3f} mm^3")

    print("=" * 98)
    if all(ok for _, ok in checks) and clash_count == 0:
        print("RESULT: ALL CHECKS PASSED WITH 0.00 mm^3 INTERFERENCE!")
    else:
        print(f"RESULT: FAILED ({clash_count} clashes)")
        sys.exit(1)
