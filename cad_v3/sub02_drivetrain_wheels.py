"""
Subsystem 02: Direct-Drive Drivetrain, Heavy S355 Wheel Modules & Thick ATV 145/70-6 Wheels
for Kret Pomiarowy V3 Redesign.

BOM Coverage: #1, #2, #16, #17, #18, #19, #20, #57, #58, #59
  - 4x Magma 1016WZ / 1016LZ 24V 250W 75RPM right-angle gearmotors (direct drive, NO chains/sprockets)
  - 4x GH 28/38 cast-iron jaw couplings with 92 ShA yellow elastomer spiders
  - 8x UCF205 square-flange bearing units (2 per wheel in heavy 10mm S355 drop modules)
  - 4x C45 Ø25mm axles with 8mm keyways + 4x Taper-Lock 1210-25 / SM12 hubs + 4x Ø150x10mm S355 adapters
  - 4x ATV 145/70-6 thick off-road knobby wheels (OD=355mm, Width=145mm, 6" 3-bolt PCD 76 steel rims)

All 4 corners (FR, FL, RR, RL) are strictly mirrored across X = 0.
"""

import math
import sys

if "/usr/lib/freecad-python3/lib" not in sys.path:
    sys.path.append("/usr/lib/freecad-python3/lib")

import FreeCAD as App
import Part

import params as P


# ==============================================================================
# COORDINATE HELPERS (Strict X = 0 Mirroring)
# ==============================================================================

CORNERS = [
    # (tag, sx, y_axle, my_dir)
    # my_dir: direction from axle toward mid-chassis along Y (-1 for Front, +1 for Rear)
    ("FR", +1.0, P.Y_FRONT, -1.0),
    ("FL", -1.0, P.Y_FRONT, -1.0),
    ("RR", +1.0, P.Y_REAR,  +1.0),
    ("RL", -1.0, P.Y_REAR,  +1.0),
]


def x_box(x_in, x_out, y0, y1, z0, z1, sx):
    """Create a box spanning [x_in, x_out] on the +X side, mirrored cleanly for sx = -1."""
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
    """Hollow cylinder along X."""
    outer = x_cyl(x_in, x_out, yc, zc, r_out, sx)
    inner = x_cyl(x_in - 1.0, x_out + 1.0, yc, zc, r_in, sx)
    return outer.cut(inner)


def make_hex_prism_x(x_in, x_out, yc, zc, flat_to_flat, sx):
    """Create a hexagonal nut/bolt-head prism along X."""
    xa, xb = sx * x_in, sx * x_out
    xmin, xmax = min(xa, xb), max(xa, xb)
    r_circ = flat_to_flat / math.sqrt(3.0)
    pts = []
    for i in range(6):
        ang = math.radians(60.0 * i)
        pts.append(App.Vector(xmin, yc + r_circ * math.cos(ang), zc + r_circ * math.sin(ang)))
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(App.Vector(xmax - xmin, 0, 0))


def make_chamfered_drop_plate(x_in, x_out, y_axle, sx):
    """
    10mm S355 drop plate (Y = Y_axle +/- 65, Z = 115..230) with 15mm bottom corner chamfers,
    Ø55mm central bearing-hub clearance bore, and 4x Ø13mm M12 UCF205 bolt holes.
    """
    xa, xb = sx * x_in, sx * x_out
    xmin, xmax = min(xa, xb), max(xa, xb)
    z_bot = 115.0
    z_top = P.Z_FRAME_BOT  # 230.0
    hy = 65.0
    ch = 15.0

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

    # Central Ø55mm clearance bore
    bore = x_cyl(x_in - 2.0, x_out + 2.0, y_axle, P.Z_AXLE, 27.5, sx)
    plate = plate.cut(bore)

    # 4x Ø13mm M12 mounting holes on 70x70mm UCF205 pitch
    for dy in (-35.0, +35.0):
        for dz in (-35.0, +35.0):
            hole = x_cyl(x_in - 2.0, x_out + 2.0, y_axle + dy, P.Z_AXLE + dz, 6.5, sx)
            plate = plate.cut(hole)

    return plate


# ==============================================================================
# 1. HEAVY 10mm S355 DROP WHEEL MODULES & MOTOR CRADLES
# ==============================================================================

def build_wheel_modules():
    """Build 4x heavy S355 drop wheel-module housings + welded top rail flanges + 8mm motor cradles."""
    solids = []

    for _tag, sx, y_axle, my_dir in CORNERS:
        # Outer 10mm S355 drop plate: X = 290..300
        solids.append(make_chamfered_drop_plate(P.X_MOD_OUT_IN, P.X_MOD_OUT_FACE, y_axle, sx))

        # Inner 10mm S355 drop plate: X = 194..204
        solids.append(make_chamfered_drop_plate(P.X_MOD_IN_FACE, P.X_MOD_IN_OUT, y_axle, sx))

        # Front & rear 8mm vertical stiffening gusset ribs between drop plates above bearing clearance
        # Z = 215..230, Y = Y_axle +/- 58 (spanning +/- [54..62], clear of 95x95 UCF205 at +/-47.5)
        for sign_y in (-1.0, +1.0):
            yc = y_axle + sign_y * 58.0
            solids.append(x_box(P.X_MOD_IN_OUT, P.X_MOD_OUT_IN, yc - 4.0, yc + 4.0, 215.0, P.Z_FRAME_BOT, sx))

        # Welded top mounting flange under the 50x50x3 longitudinal side rail (X = 250..300, Z_FRAME_BOT = 230)
        # 8mm thick bolted ears fore & aft of the UCF205 flange (Y = Y_axle +/- [50..85], Z = 222..230)
        for sign_y in (-1.0, +1.0):
            y_a = y_axle + sign_y * 50.0
            y_b = y_axle + sign_y * 85.0
            ear = x_box(P.X_FRAME_IN, P.X_MOD_OUT_FACE, y_a, y_b, 222.0, P.Z_FRAME_BOT, sx)
            # 2x M10 bolt holes per ear
            for x_b in (263.0, 282.0):
                bh = Part.makeCylinder(
                    5.5, 12.0,
                    App.Vector(sx * x_b, y_axle + sign_y * 68.0, 220.0),
                    App.Vector(0, 0, 1),
                )
                ear = ear.cut(bh)
            solids.append(ear)

        # Continuous 4mm top bridge plate under side rail (Z = 226..230, 1mm clear above UCF205 Z=225)
        solids.append(x_box(P.X_FRAME_IN, P.X_MOD_OUT_IN, y_axle - 50.0, y_axle + 50.0, 226.0, P.Z_FRAME_BOT, sx))

        # Bottom 8mm tie-bar / rock guard between drop plates (Z = 115..123, clear below UCF205 Z=130)
        tie = x_box(P.X_MOD_IN_OUT, P.X_MOD_OUT_IN, y_axle - 40.0, y_axle + 40.0, 115.0, 123.0, sx)
        drain = Part.makeCylinder(
            12.0, 12.0,
            App.Vector(sx * 247.0, y_axle, 113.0),
            App.Vector(0, 0, 1),
        )
        solids.append(tie.cut(drain))

        # Horizontal 8mm S355 motor mounting cradle plate suspending 1016WZ under 50x50x3 frame (Z = 222..230)
        # Spans X = 30..194 (bolts under axle crossbeam Y = Y_axle +/- 25 and welds to inner drop plate X=194)
        cradle = x_box(P.MOTOR_GB_X_IN, P.X_MOD_IN_FACE, y_axle - 45.0, y_axle + 45.0, 222.0, P.Z_FRAME_BOT, sx)
        # Weight-reduction & coupling-inspection slot over GH 28/38 (X = 115..178, Y = Y_axle +/- 22)
        slot = x_box(115.0, 178.0, y_axle - 22.0, y_axle + 22.0, 220.0, 232.0, sx)
        cradle = cradle.cut(slot)
        solids.append(cradle)

        # Two 6mm side-gusset ribs stiffening cradle-to-inner-plate weld (X = 158..194, Y = Y_axle +/- 41, Z = 200..222)
        for sign_y in (-1.0, +1.0):
            yc = y_axle + sign_y * 41.0
            solids.append(x_box(164.0, P.X_MOD_IN_FACE, yc - 3.0, yc + 3.0, 206.0, 222.0, sx))

        # Rear-of-gearbox 6mm anti-torque vertical flange tab on outer-Y face (opposite motor can)
        y_tab_in = y_axle - my_dir * 40.0
        y_tab_out = y_axle - my_dir * 46.0
        solids.append(x_box(36.0, 94.0, y_tab_in, y_tab_out, 178.0, 222.0, sx))

    return Part.makeCompound(solids)


# ==============================================================================
# 2. UCF205 SQUARE-FLANGE BEARING UNITS (8x)
# ==============================================================================

def make_single_ucf205(x_base, inward_dir_x, y_axle, sx):
    """
    Build one UCF205 bearing unit at x_base (mounting face on +X side),
    extending in direction `inward_dir_x` (+1 toward +X, -1 toward -X on the +X wheel).
    Returns (housing_shape, insert_and_bolts_shape).
    Total axial depth = 35.8 mm (14mm flange + 13mm tapered dome + 8.8mm UC205 collar extension).
    """
    def x_at(dist):
        return x_base + inward_dir_x * dist

    # --- Cast-iron square flange: 95x95x14mm with R12.5 rounded corners (70x70 bolt pitch) ---
    x0, x1 = x_at(0.0), x_at(14.0)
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

    # Central bore Ø52mm through dome & flange for UC205 outer ring
    housing = housing.cut(x_cyl(x_at(-1.0), x_at(28.0), y_axle, P.Z_AXLE, 26.0, sx))

    # 4x M12 mounting bolt holes (Ø13mm) in flange corners
    for dy in (-35.0, +35.0):
        for dz in (-35.0, +35.0):
            housing = housing.cut(x_cyl(x_at(-1.0), x_at(16.0), y_axle + dy, P.Z_AXLE + dz, 6.5, sx))

    # --- Steel UC205 bearing insert + 4x M12 mounting hardware ---
    insert_parts = []
    # Outer race (Ø52 / Ø42, dist 6..25mm)
    insert_parts.append(x_tube(x_at(6.0), x_at(25.0), y_axle, P.Z_AXLE, 26.0, 21.0, sx))
    # Bearing shield / seal ring (Ø42 / Ø34, dist 8..24mm)
    insert_parts.append(x_tube(x_at(8.0), x_at(24.0), y_axle, P.Z_AXLE, 21.0, 17.0, sx))
    # Inner race + extended set-screw collar reaching full 35.8mm depth (Ø34 / Ø25, dist 5..35.8mm)
    insert_parts.append(x_tube(x_at(5.0), x_at(P.UCF205_THK), y_axle, P.Z_AXLE, 17.0, 12.5, sx))

    # 4x M12 mounting bolts passing through 10mm drop plate + 14mm UCF205 flange
    for dy in (-35.0, +35.0):
        for dz in (-35.0, +35.0):
            yc = y_axle + dy
            zc = P.Z_AXLE + dz
            # Bolt shank through plate + flange + nut
            insert_parts.append(x_cyl(x_at(-12.0), x_at(21.0), yc, zc, 6.0, sx))
            # Hex head on far side of 10mm drop plate (dist -17.5..-10.0)
            insert_parts.append(make_hex_prism_x(x_at(-17.5), x_at(-10.0), yc, zc, 19.0, sx))
            # Hex nut on flange face (dist 14.0..20.5)
            insert_parts.append(make_hex_prism_x(x_at(14.0), x_at(20.5), yc, zc, 19.0, sx))

    return housing, Part.makeCompound(insert_parts)


def build_ucf205_bearings():
    """Build all 8 UCF205 bearing units (2 nested units per wheel)."""
    housings = []
    inserts = []

    for _tag, sx, y_axle, _my_dir in CORNERS:
        # Outer UCF205 mounted inward on inner face of outer plate (X = 290 -> 254.2)
        h_out, i_out = make_single_ucf205(P.X_MOD_OUT_IN, -1.0, y_axle, sx)
        housings.append(h_out)
        inserts.append(i_out)

        # Inner UCF205 mounted outward on outer face of inner plate (X = 204 -> 239.8)
        h_in, i_in = make_single_ucf205(P.X_MOD_IN_OUT, +1.0, y_axle, sx)
        housings.append(h_in)
        inserts.append(i_in)

    return Part.makeCompound(housings), Part.makeCompound(inserts)


# ==============================================================================
# 3. C45 Ø25mm AXLES, SM12 TAPER-LOCK 1210-25 HUBS & Ø150x10mm ADAPTER DISCS
# ==============================================================================

def build_axles_hubs_adapters():
    """Build C45 axles (with keyways), SM12 Taper-Lock hubs, and S355 wheel adapter discs."""
    axles = []
    sm12_hubs = []
    adapters = []

    for _tag, sx, y_axle, _my_dir in CORNERS:
        # --- C45 Ø25mm axle: X = 148..360 ---
        r_ax = P.AXLE_DIA / 2.0  # 12.5 mm
        axle = x_cyl(P.X_AXLE_INNER, P.X_AXLE_OUTER, y_axle, P.Z_AXLE, r_ax, sx)
        # Cut visible 8mm x 4mm DIN 6885 keyways at GH coupling zone & SM12 hub zone
        kw_gh = x_box(152.0, 190.0, y_axle - 4.0, y_axle + 4.0, P.Z_AXLE + r_ax - 4.0, P.Z_AXLE + r_ax + 2.0, sx)
        kw_sm = x_box(310.0, 350.0, y_axle - 4.0, y_axle + 4.0, P.Z_AXLE + r_ax - 4.0, P.Z_AXLE + r_ax + 2.0, sx)
        axle = axle.cut(kw_gh).cut(kw_sm)
        axles.append(axle)

        # Fitted 8x7mm steel keys seated in both keyways (visible driving key detail)
        key_gh = x_box(153.0, 189.0, y_axle - 3.9, y_axle + 3.9, P.Z_AXLE + r_ax - 3.9, P.Z_AXLE + r_ax + 2.9, sx)
        key_sm = x_box(311.0, 349.0, y_axle - 3.9, y_axle + 3.9, P.Z_AXLE + r_ax - 3.9, P.Z_AXLE + r_ax + 2.9, sx)
        axles.append(key_gh)
        axles.append(key_sm)

        # --- Taper-Lock 1210-25 + SM12 Hub: X = 308..352 ---
        # Barrel Ø80 (X = 308..338) + Flange Ø120x14 (X = 338..352)
        barrel = x_cyl(P.X_SM12_IN, 338.0, y_axle, P.Z_AXLE, P.SM12_BARREL_OD / 2.0, sx)
        flange = x_cyl(338.0, P.X_ADAPTER_IN, y_axle, P.Z_AXLE, P.SM12_FLANGE_OD / 2.0, sx)
        hub = barrel.fuse(flange)
        # Ø25 bore through hub
        hub = hub.cut(x_cyl(P.X_SM12_IN - 1.0, P.X_ADAPTER_IN + 1.0, y_axle, P.Z_AXLE, r_ax, sx))
        # Recessed Taper-Lock 1210 bushing groove detail on inner face (X = 308..311)
        tl_groove = x_tube(P.X_SM12_IN - 0.5, P.X_SM12_IN + 2.5, y_axle, P.Z_AXLE, 24.5, 22.5, sx)
        hub = hub.cut(tl_groove)
        # 6x M6 countersunk bolt details on PCD 100mm (R = 50mm)
        for i in range(6):
            ang = math.radians(60.0 * i + 30.0)
            by = y_axle + 50.0 * math.cos(ang)
            bz = P.Z_AXLE + 50.0 * math.sin(ang)
            # Counterbore pocket on inner face of flange (X = 338..343) + shank to adapter
            hub = hub.cut(x_cyl(337.5, 343.0, by, bz, 5.5, sx))
            axles.append(x_cyl(338.5, 355.0, by, bz, 3.0, sx))
            axles.append(x_cyl(338.5, 342.5, by, bz, 4.8, sx))
        sm12_hubs.append(hub)

        # --- Ø150x10mm S355 Wheel Adapter Disc: X = 352..362 + Ø53x8mm centering spigot ---
        disc = x_cyl(P.X_ADAPTER_IN, P.X_RIM_MOUNT_FACE, y_axle, P.Z_AXLE, P.ADAPTER_OD / 2.0, sx)
        # Ø53x8mm centering spigot protruding into rim bore (X = 362..370) with 1.5mm lead-in chamfer
        spigot_main = x_cyl(P.X_RIM_MOUNT_FACE, P.X_RIM_MOUNT_FACE + 6.5, y_axle, P.Z_AXLE, P.RIM_BORE / 2.0, sx)
        spigot_ch = x_cone(
            P.X_RIM_MOUNT_FACE + 6.5, P.X_RIM_MOUNT_FACE + 8.0,
            P.RIM_BORE / 2.0, P.RIM_BORE / 2.0 - 1.5,
            y_axle, P.Z_AXLE, sx,
        )
        adapter = disc.fuse(spigot_main).fuse(spigot_ch)
        # Inner counterbore Ø25 for axle end
        adapter = adapter.cut(x_cyl(P.X_ADAPTER_IN - 1.0, P.X_AXLE_OUTER, y_axle, P.Z_AXLE, r_ax, sx))
        adapters.append(adapter)

        # 3x M10 wheel studs + M10 hex lug nuts on PCD 76mm (R = 38mm)
        for i in range(3):
            ang = math.radians(120.0 * i)
            sy = y_axle + (P.RIM_PCD / 2.0) * math.cos(ang)
            sz = P.Z_AXLE + (P.RIM_PCD / 2.0) * math.sin(ang)
            # M10 stud protruding through rim plate (X = 352..380)
            adapters.append(x_cyl(P.X_ADAPTER_IN, P.X_RIM_MOUNT_FACE + 18.0, sy, sz, 5.0, sx))
            # M10 hex lug nut seated against outer face of 6mm rim center plate (X = 368..376)
            axles.append(make_hex_prism_x(P.X_RIM_MOUNT_FACE + 6.0, P.X_RIM_MOUNT_FACE + 14.5, sy, sz, 17.0, sx))

    return (
        Part.makeCompound(axles),
        Part.makeCompound(sm12_hubs),
        Part.makeCompound(adapters),
    )


# ==============================================================================
# 4. GH 28/38 CAST-IRON JAW COUPLINGS + YELLOW 92 ShA ELASTOMER SPIDERS (4x)
# ==============================================================================

def make_annular_sector_x(x_in, x_out, yc, zc, r_in, r_out, ang_start_deg, ang_end_deg, sx, n_seg=6):
    """Create a solid annular wedge/tooth extruded along X (exact, boolean-free!)."""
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
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(App.Vector(xmax - xmin, 0, 0))


def build_gh28_38_couplings():
    """Build 4x GH 28/38 cast-iron jaw couplings (OD 65, L 90, X=102..192) & yellow 92 ShA spiders."""
    iron_hubs = []
    yellow_spiders = []

    r_od = P.GH_OD / 2.0  # 32.5 mm

    for _tag, sx, y_axle, _my_dir in CORNERS:
        # --- Inner cast-iron hub (motor Ø17 shaft side, X = 102..135 + jaws 135..157) ---
        collar_in = x_tube(P.X_GH_INNER, 116.0, y_axle, P.Z_AXLE, 24.0, 8.5, sx)
        body_in = x_tube(116.0, 135.0, y_axle, P.Z_AXLE, r_od, 8.5, sx)
        iron_hubs.append(collar_in)
        iron_hubs.append(body_in)
        # 4 interlocking jaws at 0, 90, 180, 270 deg (+/-13.5 deg width)
        for k in range(4):
            a0 = k * 90.0 - 13.5
            a1 = k * 90.0 + 13.5
            iron_hubs.append(make_annular_sector_x(135.0, 157.0, y_axle, P.Z_AXLE, 17.5, r_od, a0, a1, sx))

        # --- Outer cast-iron hub (axle Ø25 side, X = 159..192 + jaws 137..159) ---
        body_out = x_tube(159.0, 178.0, y_axle, P.Z_AXLE, r_od, 12.5, sx)
        collar_out = x_tube(178.0, P.X_GH_OUTER, y_axle, P.Z_AXLE, 25.0, 12.5, sx)
        iron_hubs.append(body_out)
        iron_hubs.append(collar_out)
        # 4 interlocking jaws at 45, 135, 225, 315 deg (+/-13.5 deg width)
        for k in range(4):
            a0 = k * 90.0 + 45.0 - 13.5
            a1 = k * 90.0 + 45.0 + 13.5
            iron_hubs.append(make_annular_sector_x(137.0, 159.0, y_axle, P.Z_AXLE, 17.5, r_od, a0, a1, sx))

        # --- Central toothed yellow 92 ShA elastomer spider: X = 135.5..158.5 ---
        spider_ring = x_tube(135.5, 158.5, y_axle, P.Z_AXLE, 17.4, 13.0, sx)
        yellow_spiders.append(spider_ring)
        # 8 cushion lobes filling exact spaces between alternating iron jaws (22.5 + 45*k, +/-8.5 deg)
        for k in range(8):
            ang_c = 22.5 + 45.0 * k
            yellow_spiders.append(
                make_annular_sector_x(135.5, 158.5, y_axle, P.Z_AXLE, 17.0, r_od, ang_c - 8.5, ang_c + 8.5, sx)
            )

    return Part.makeCompound(iron_hubs), Part.makeCompound(yellow_spiders)


# ==============================================================================
# 5. MAGMA 1016WZ / 1016LZ 24V 250W 75RPM RIGHT-ANGLE GEARMOTORS (4x)
# ==============================================================================

def build_magma_1016wz_motors():
    """
    Build 4x Magma 1016WZ right-angle wheelchair gearmotors:
      - Aluminum right-angle gearbox: X = 30..100, Y = Y_axle +/- 40, Z = 137.5..217.5
        + 4 top mounting bosses to Z=222.0 + Ø17x45 output shaft (X = 100..145)
      - Cylindrical matte-black PMDC motor body (Ø82, L=135mm) extending INWARD along Y:
        Front: Y = +305 -> +170; Rear: Y = -305 -> -170.
        Offset slightly outward in X (X_center = 71.5 -> X = [30.5..112.5]) so |X| >= 30.0mm
        is strictly preserved (60mm L-R center gap!).
    """
    motor_bodies = []
    gearboxes = []

    r_can = P.MOTOR_CAN_DIA / 2.0  # 41.0 mm
    x_motor_c = 71.5  # [30.5 .. 112.5] -> strictly >= 30.0mm from X=0!

    for _tag, sx, y_axle, my_dir in CORNERS:
        # --- Cast-aluminum right-angle gearbox ---
        # Main rectangular gear housing (X = 32..96, Y = Y_axle +/- 38, Z = 139.5..215.5)
        gb_main = x_box(32.0, 96.0, y_axle - 38.0, y_axle + 38.0, P.Z_AXLE - 38.0, P.Z_AXLE + 38.0, sx)
        gearboxes.append(gb_main)

        # Output side bearing boss & seal housing (Ø64, X = 94..100)
        gearboxes.append(x_cyl(94.0, P.MOTOR_GB_X_OUT, y_axle, P.Z_AXLE, 32.0, sx))
        # Opposite side gearcase cover plate (Ø60, X = 30..34)
        gearboxes.append(x_cyl(P.MOTOR_GB_X_IN, 34.0, y_axle, P.Z_AXLE, 30.0, sx))

        # Cast-aluminum worm-input bell housing meeting motor flange on inward-Y side
        y_bell_0 = y_axle + my_dir * 32.0
        y_bell_1 = y_axle + my_dir * 38.0
        bell_ymin, bell_ymax = min(y_bell_0, y_bell_1), max(y_bell_0, y_bell_1)
        bell = Part.makeCylinder(
            39.0, bell_ymax - bell_ymin,
            App.Vector(sx * x_motor_c, bell_ymin, P.Z_AXLE),
            App.Vector(0, 1, 0),
        )
        gearboxes.append(bell)

        # 4x top mounting bosses rising to underside of 8mm S355 motor cradle (Z = 215.5..222.0)
        for x_b in (42.0, 88.0):
            for dy in (-28.0, +28.0):
                boss = Part.makeCylinder(
                    8.5, 6.5,
                    App.Vector(sx * x_b, y_axle + dy, 215.5),
                    App.Vector(0, 0, 1),
                )
                gearboxes.append(boss)

        # Ø17x45mm steel output shaft entering GH 28/38 jaw coupling (X = 100..145)
        gearboxes.append(x_cyl(P.MOTOR_GB_X_OUT, 145.0, y_axle, P.Z_AXLE, 8.5, sx))

        # --- Cylindrical matte-black PMDC motor body (Ø82 x 135mm along Y) ---
        # Front: Y = +305 -> +170; Rear: Y = -305 -> -170
        y_flange = y_axle + my_dir * 35.0
        y_end = y_flange + my_dir * P.MOTOR_CAN_LEN  # +/- 170.0 mm
        y_cap_split = y_end - my_dir * 10.0          # +/- 180.0 mm

        # Mounting collar transition (Y = 305..302, Ø78)
        y_col_end = y_flange + my_dir * 3.0
        c0, c1 = min(y_flange, y_col_end), max(y_flange, y_col_end)
        motor_bodies.append(
            Part.makeCylinder(39.0, c1 - c0, App.Vector(sx * x_motor_c, c0, P.Z_AXLE), App.Vector(0, 1, 0))
        )

        # Main cylindrical stator barrel (Ø82mm, L=122mm)
        b0, b1 = min(y_col_end, y_cap_split), max(y_col_end, y_cap_split)
        motor_bodies.append(
            Part.makeCylinder(r_can, b1 - b0, App.Vector(sx * x_motor_c, b0, P.Z_AXLE), App.Vector(0, 1, 0))
        )

        # Rear motor end-bell cap (Ø80mm, L=10mm to Y = +/-170.0)
        e0, e1 = min(y_cap_split, y_end), max(y_cap_split, y_end)
        motor_bodies.append(
            Part.makeCylinder(r_can - 1.0, e1 - e0, App.Vector(sx * x_motor_c, e0, P.Z_AXLE), App.Vector(0, 1, 0))
        )

        # End-cap bearing boss (Ø30mm, L=4mm to Y = +/-166.0 -> strictly |Y| >= 165.0!)
        y_boss = y_end + my_dir * 4.0
        bs0, bs1 = min(y_end, y_boss), max(y_end, y_boss)
        motor_bodies.append(
            Part.makeCylinder(15.0, bs1 - bs0, App.Vector(sx * x_motor_c, bs0, P.Z_AXLE), App.Vector(0, 1, 0))
        )

        # Brush-access & power-lead terminal box on outer-X side of motor can (X = 110..118, stays Z <= 194)
        y_tb0 = y_end - my_dir * 30.0
        y_tb1 = y_end - my_dir * 12.0
        motor_bodies.append(x_box(108.0, 117.0, y_tb0, y_tb1, P.Z_AXLE - 11.0, P.Z_AXLE + 11.0, sx))

    return Part.makeCompound(motor_bodies), Part.makeCompound(gearboxes)


# ==============================================================================
# 6. THICK ATV 145/70-6 WHEELS ("GRUBSZE KOLA"): TIRES + 6" STEEL RIMS (4x)
# ==============================================================================

def _build_canonical_atv_tire(v_chevron_sign=+1.0):
    """
    Build one canonical ATV 145/70-6 tire centered at origin (0, 0, 0), rotating around X axis:
      - Exact X width: [-72.5 .. +72.5] (145.0 mm)
      - Exact outer radius: 177.5 mm (OD = 355.0 mm)
      - Inner bead radius: 76.2 mm (ID = 152.4 mm, 6" rim)
      - Chunky balloon ATV carcass (OD ~335 mm) + 16 staggered pairs (32 lugs) of 10mm-deep
        aggressive angled chevron off-road tread blocks clipped cleanly to exact R = 177.5 mm!
    """
    r_rim = P.RIM_OD / 2.0      # 76.2 mm
    r_outer = P.WHEEL_R         # 177.5 mm
    hw = P.WHEEL_W / 2.0        # 72.5 mm

    # --- 1. Revolved chunky balloon carcass (profile in X-Z plane, revolved around X) ---
    # Carcass reaches R = 167.5mm at crown (OD=335mm) and X = +/-72.5mm at sidewall bulge!
    prof_pts = [
        (-54.0, r_rim),
        (-61.0, 86.0),
        (-68.5, 104.0),
        (-72.5, 124.0),   # Exact -72.5mm outer sidewall bulge
        (-72.5, 138.0),
        (-69.5, 152.0),
        (-62.0, 163.0),
        (-50.0, 167.5),   # Carcass tread base OD = 335mm
        (  0.0, 168.5),
        (+50.0, 167.5),
        (+62.0, 163.0),
        (+69.5, 152.0),
        (+72.5, 138.0),
        (+72.5, 124.0),   # Exact +72.5mm outer sidewall bulge
        (+68.5, 104.0),
        (+61.0, 86.0),
        (+54.0, r_rim),
        (-54.0, r_rim),
    ]
    vec_pts = [App.Vector(u, 0.0, r) for u, r in prof_pts]
    carcass_face = Part.Face(Part.makePolygon(vec_pts))
    carcass = carcass_face.revolve(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 360.0)

    # --- 2. Outer tread clipping envelope (EXACT R = 177.5mm crown, rounded shoulders) ---
    env_pts = [
        (-67.0, 150.0),
        (-67.0, 168.0),
        (-56.0, 176.2),
        (-46.0, r_outer),  # Exact 177.5mm!
        (+46.0, r_outer),  # Exact 177.5mm!
        (+56.0, 176.2),
        (+67.0, 168.0),
        (+67.0, 150.0),
        (-67.0, 150.0),
    ]
    env_face = Part.Face(Part.makePolygon([App.Vector(u, 0.0, r) for u, r in env_pts]))
    tread_env = env_face.revolve(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 360.0)

    # --- 3. Build ONE pair of angled chevron off-road tread blocks at top (+Z, 90 deg) ---
    # Each block spans half the tire width with a crisp 24-deg chevron V-angle + side shoulder bite
    # We clip ONLY 2 prototype lugs against tread_env, then array-rotate 16 times around X!
    def make_proto_lug(side_u):
        """
        side_u = +1 for +X half of tire, -1 for -X half.
        Construct an angled chevron block in (X, Y) plane at Z = [161..181] and intersect with tread_env.
        """
        # Polygon in X-Y plane (tread footprint): angled V-chevron pointing along v_chevron_sign * Y
        u_in = side_u * 4.0
        u_mid = side_u * 40.0
        u_out = side_u * 66.0
        dy_sweep = v_chevron_sign * 22.0   # Chevron sweep angle along circumference
        bar_w = 18.0                       # Lug chord width along circumference (chunky!)

        p1 = App.Vector(u_in,  -bar_w / 2.0, 160.0)
        p2 = App.Vector(u_mid, -bar_w / 2.0 + dy_sweep * 0.55, 160.0)
        p3 = App.Vector(u_out, -bar_w / 2.0 + dy_sweep, 160.0)
        p4 = App.Vector(u_out, +bar_w / 2.0 + dy_sweep, 160.0)
        p5 = App.Vector(u_mid, +bar_w / 2.0 + dy_sweep * 0.55, 160.0)
        p6 = App.Vector(u_in,  +bar_w / 2.0, 160.0)

        # Ensure consistent winding order
        poly = [p1, p2, p3, p4, p5, p6, p1] if side_u > 0 else [p6, p5, p4, p3, p2, p1, p6]
        raw_lug = Part.Face(Part.makePolygon(poly)).extrude(App.Vector(0, 0, 22.0))
        return raw_lug.common(tread_env)

    lug_pos = make_proto_lug(+1.0)
    lug_neg = make_proto_lug(-1.0)

    # Array 16 staggered pairs around 360 deg (step = 22.5 deg -> exact hits at 0, 90, 180, 270 deg!)
    n_pairs = 16
    step_deg = 360.0 / n_pairs
    tire_solids = [carcass]

    for k in range(n_pairs):
        # Right-half lug at k * 22.5 deg (k=0 hits +Z exact Z=+177.5, k=8 hits -Z exact Z=-177.5!)
        l1 = lug_pos.copy()
        l1.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), k * step_deg)
        tire_solids.append(l1)

        # Left-half lug staggered by half pitch (k + 0.5) * 22.5 deg
        l2 = lug_neg.copy()
        l2.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), (k + 0.5) * step_deg)
        tire_solids.append(l2)

    return Part.makeCompound(tire_solids)


def _build_canonical_atv_rim(sx):
    """
    Build one 6" steel ATV dish rim centered at (0, 0, 0) in local wheel coordinates
    (u = X - X_WHEEL_CENTER for +X wheel; mirrored cleanly for -X wheel).
      - Bead seat OD = 152.4 mm (R = 76.2 mm), rolled bead lips OD = 166 mm (R = 83 mm)
      - Barrel spans u = [-56 .. +56] (112mm wide inside the 145mm tire)
      - Recessed 6mm center mounting disc at u_mount = sx * (-35.5) -> world X = +/-362.0mm!
      - Ø53mm center bore + 3x M10 lug bolt holes on PCD 76mm + 3x vent holes + valve stem!
    """
    r_bead = P.RIM_OD / 2.0  # 76.2 mm
    r_lip = 83.0             # Rolled steel bead flange OD = 166mm

    # Local mounting plate u-coordinates:
    # On +X wheel: X_WHEEL_CENTER = 397.5, X_RIM_MOUNT_FACE = 362.0 -> u_in = -35.5, u_out = -29.5
    u_face_in = -35.5
    u_face_out = -29.5

    # Revolved deep-dish steel rim barrel (profile on +X wheel, then mapped via sx)
    # Inner barrel wall keeps R_in = 75.05mm near the Ø150 adapter (u=-56..-35) so zero clash!
    barrel_pts = [
        (-56.0, r_lip),
        (-53.0, r_lip),
        (-51.5, r_bead),
        (-35.5, r_bead),
        (-28.0, 73.0),     # Drop-center well
        (+28.0, 73.0),
        (+48.0, r_bead),
        (+51.5, r_bead),
        (+53.0, r_lip),
        (+56.0, r_lip),
        (+56.0, r_lip - 2.5),
        (+53.5, r_lip - 2.5),
        (+51.0, r_bead - 2.8),
        (+27.0, 70.0),
        (-27.0, 70.0),
        (-35.5, 75.05),    # Clean 0.05mm radial clearance around Ø150 adapter disc
        (-51.0, 75.05),
        (-53.5, r_lip - 2.5),
        (-56.0, r_lip - 2.5),
        (-56.0, r_lip),
    ]
    vec_b = [App.Vector(sx * u, 0.0, r) for u, r in barrel_pts]
    barrel = Part.Face(Part.makePolygon(vec_b)).revolve(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 360.0)

    # Stamped 6mm recessed center mounting plate + dished reinforcement ring
    u0, u1 = sx * u_face_in, sx * u_face_out
    umin, umax = min(u0, u1), max(u0, u1)
    center_disc = Part.makeCylinder(74.8, umax - umin, App.Vector(umin, 0.0, 0.0), App.Vector(1, 0, 0))

    # Cut Ø53mm center bore
    center_disc = center_disc.cut(
        Part.makeCylinder(P.RIM_BORE / 2.0, 12.0, App.Vector(umin - 3.0, 0.0, 0.0), App.Vector(1, 0, 0))
    )

    # Cut 3x M10.5 lug bolt holes on PCD 76mm (0, 120, 240 deg)
    for i in range(3):
        ang = math.radians(120.0 * i)
        ly = (P.RIM_PCD / 2.0) * math.cos(ang)
        lz = (P.RIM_PCD / 2.0) * math.sin(ang)
        center_disc = center_disc.cut(
            Part.makeCylinder(5.25, 12.0, App.Vector(umin - 3.0, ly, lz), App.Vector(1, 0, 0))
        )

    # Cut 3x Ø22mm circular lightening/styling slots between lug bolts (60, 180, 300 deg on PCD 108mm)
    for i in range(3):
        ang = math.radians(120.0 * i + 60.0)
        vy = 54.0 * math.cos(ang)
        vz = 54.0 * math.sin(ang)
        center_disc = center_disc.cut(
            Part.makeCylinder(11.0, 12.0, App.Vector(umin - 3.0, vy, vz), App.Vector(1, 0, 0))
        )

    # Valve stem detail protruding into outer dish (at R = 64mm, angle = 30 deg)
    v_ang = math.radians(30.0)
    vy = 64.0 * math.cos(v_ang)
    vz = 64.0 * math.sin(v_ang)
    va, vb = sx * 36.0, sx * 53.0
    valve = Part.makeCylinder(4.0, abs(vb - va), App.Vector(min(va, vb), vy, vz), App.Vector(1, 0, 0))

    return Part.makeCompound([barrel, center_disc, valve])


def build_atv_wheels():
    """Build 4x ATV 145/70-6 tires and 4x 6-inch steel dish rims."""
    # Build two handed canonical tires once (so V-chevron points forward on both L & R sides)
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
    Build Subsystem 02 (Direct-Drive 1016WZ Drivetrain, Wheel Modules & ATV 145/70-6 Wheels)
    inside `doc` and return the App::Part container.
    """
    sub = doc.addObject("App::Part", "Sub02_Drivetrain_Direct1016WZ_ATVWheels")
    sub.Label = "02_DirectDrive_1016WZ_GH2838_UCF205_ATV145_70_6"

    # 1. Heavy 10mm S355 drop wheel-module housings & motor cradles
    sh_modules = build_wheel_modules()
    P.add_part(
        doc, sub,
        "Moduly_Kol_S355_10mm",
        "Moduly_Kol_S355_10mm_4szt",
        sh_modules,
        color=(0.26, 0.34, 0.42),
    )

    # 2. 8x UCF205 square-flange bearing units (green-teal cast iron + silver inserts/bolts)
    sh_ucf_housing, sh_ucf_inserts = build_ucf205_bearings()
    P.add_part(
        doc, sub,
        "Zespoly_Lozyskowe_UCF205_8szt",
        "Zespoly_Lozyskowe_UCF205_8szt",
        sh_ucf_housing,
        color=(0.14, 0.44, 0.34),
    )
    P.add_part(
        doc, sub,
        "Wklady_Lozyskowe_UC205_Sruby_8szt",
        "Wklady_Lozyskowe_UC205_Sruby_8szt",
        sh_ucf_inserts,
        color=(0.80, 0.82, 0.85),
    )

    # 3. C45 Ø25mm axles, SM12 Taper-Lock 1210-25 hubs, and Ø150x10mm S355 wheel adapters
    sh_axles, sh_sm12, sh_adapters = build_axles_hubs_adapters()
    P.add_part(
        doc, sub,
        "Osie_C45_fi25_4szt",
        "Osie_C45_fi25_Wpusty_4szt",
        sh_axles,
        color=(0.76, 0.78, 0.80),
    )
    P.add_part(
        doc, sub,
        "Piasty_SM12_TaperLock1210_4szt",
        "Piasty_SM12_TaperLock1210_4szt",
        sh_sm12,
        color=(0.28, 0.30, 0.33),
    )
    P.add_part(
        doc, sub,
        "Adaptery_Kol_S355_fi150_4szt",
        "Adaptery_Kol_S355_fi150_4szt",
        sh_adapters,
        color=(0.58, 0.62, 0.66),
    )

    # 4. 4x GH 28/38 jaw couplings (cast iron hubs + yellow 92 ShA elastomer spiders)
    sh_gh_iron, sh_gh_spider = build_gh28_38_couplings()
    P.add_part(
        doc, sub,
        "Sprzegla_Klowe_GH28_38_4szt",
        "Sprzegla_Klowe_GH28_38_4szt",
        sh_gh_iron,
        color=(0.25, 0.27, 0.30),
    )
    P.add_part(
        doc, sub,
        "Wkladki_GH28_38_92ShA",
        "Wkladki_GH28_38_92ShA_4szt",
        sh_gh_spider,
        color=(0.95, 0.76, 0.10),
    )

    # 5. 4x Magma 1016WZ 24V 250W 75RPM right-angle gearmotors
    sh_motors, sh_gearboxes = build_magma_1016wz_motors()
    P.add_part(
        doc, sub,
        "Silniki_Magma_1016WZ_250W_4szt",
        "Silniki_Magma_1016WZ_250W_4szt",
        sh_motors,
        color=(0.20, 0.22, 0.25),
    )
    P.add_part(
        doc, sub,
        "Przekladnie_1016WZ_Alu_4szt",
        "Przekladnie_1016WZ_Alu_4szt",
        sh_gearboxes,
        color=(0.68, 0.70, 0.73),
    )

    # 6. 4x ATV 145/70-6 thick off-road wheels (dark rubber tires + 6" steel dish rims)
    sh_tires, sh_rims = build_atv_wheels()
    P.add_part(
        doc, sub,
        "Opony_ATV_145_70_6",
        "Opony_ATV_145_70_6_4szt",
        sh_tires,
        color=(0.12, 0.12, 0.13),
    )
    P.add_part(
        doc, sub,
        "Felgi_6cali_ATV",
        "Felgi_6cali_ATV_4szt",
        sh_rims,
        color=(0.74, 0.76, 0.78),
    )

    return sub


# ==============================================================================
# STANDALONE VERIFICATION
# ==============================================================================

if __name__ == "__main__":
    doc = App.newDocument("Test_Sub02_Drivetrain")
    sub = build(doc)
    doc.recompute()

    print("=" * 78)
    print(f"Subsystem: {sub.Name}  (Label: {sub.Label})")
    print("=" * 78)

    objs = {}
    for obj in sub.Group:
        bb = obj.Shape.BoundBox
        objs[obj.Name] = bb
        valid = obj.Shape.isValid()
        print(
            f"{obj.Name:36s} | X=[{bb.XMin:7.2f}, {bb.XMax:7.2f}] "
            f"Y=[{bb.YMin:7.2f}, {bb.YMax:7.2f}] "
            f"Z=[{bb.ZMin:6.2f}, {bb.ZMax:6.2f}] | valid={valid}"
        )

    # Strict engineering assertions
    bb_tire = objs["Opony_ATV_145_70_6"]
    assert abs(bb_tire.ZMin - 0.0) < 0.05, f"Tire ZMin={bb_tire.ZMin} != 0.0"
    assert abs(bb_tire.ZMax - 355.0) < 0.05, f"Tire ZMax={bb_tire.ZMax} != 355.0"
    assert abs(bb_tire.XMin + 470.0) < 0.05, f"Tire XMin={bb_tire.XMin} != -470.0"
    assert abs(bb_tire.XMax - 470.0) < 0.05, f"Tire XMax={bb_tire.XMax} != +470.0"

    # Check per-solid clearances on motors, gearboxes & couplings
    for name in ("Silniki_Magma_1016WZ_250W_4szt", "Przekladnie_1016WZ_Alu_4szt",
                 "Sprzegla_Klowe_GH28_38_4szt", "Wkladki_GH28_38_92ShA"):
        feat = doc.getObject(name)
        min_abs_x = min(min(abs(s.BoundBox.XMin), abs(s.BoundBox.XMax)) for s in feat.Shape.Solids)
        min_abs_y = min(min(abs(s.BoundBox.YMin), abs(s.BoundBox.YMax)) for s in feat.Shape.Solids)
        max_z = feat.Shape.BoundBox.ZMax
        print(f"CHECK {name:32s}: min|X|={min_abs_x:6.2f} (>=30), min|Y|={min_abs_y:6.2f} (>=165), ZMax={max_z:6.2f} (<=225)")
        assert max_z <= 225.0 + 1e-3, f"{name} ZMax={max_z} > 225"
        assert min_abs_x >= 30.0 - 1e-3, f"{name} min|X|={min_abs_x} < 30"
        assert min_abs_y >= 165.0 - 1e-3, f"{name} min|Y|={min_abs_y} < 165"

    # Verify exact X-mirroring across all parts
    for name, bb in objs.items():
        assert abs(bb.XMin + bb.XMax) < 0.05, f"Asymmetric X on {name}: [{bb.XMin}, {bb.XMax}]"

    print("=" * 78)
    print("ALL SUB02 VERIFICATION CHECKS PASSED!")
    print("=" * 78)
