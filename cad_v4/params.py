"""
Master parametric layout & VERIFIED CATALOG DIMENSIONS for Kret Pomiarowy V4
(Rigid, Weight-Effective UNDER-CHASSIS Architecture).

Coordinate System (Canonical ISO / FreeCAD Standard):
  - X: Left (-X) to Right (+X), symmetric about X = 0.0
  - Y: Rear (-Y) to Front (+Y), central probe bay around Y = 0
  - Z: Ground plane Z = 0.0, UP is +Z

Verified Engineering Pillars:
  1. UNDER-CHASSIS DESIGN (Maximum Ground Clearance):
     - All 4 chunky ATV 145/70-6 wheels (OD=360mm, W=145mm) sit BELOW the elevated
       50x50x3 S355 main chassis deck (Z_DECK_BOT = 400.0mm -> 40mm mud clearance over tires!).
     - Main 50x50x3 longitudinal rails (X = +/-[300..350]) sit DIRECTLY ABOVE the
       dual-UCF205 bearing pods (X = +/-[278..372]) -> straight vertical load path!
     - Triangulated CNC-lightened S355 portal drop-legs + transverse arch bulkheads
       connect axles (Z=180) to chassis (Z=400) with high torsional/lateral stiffness.
     - 400mm central belly clearance; 250mm clearance under closed measuring cup flap!
     - Magma 1016WZ parallel-axis spur motors clocked UPWARD (+42mm Z) -> 171mm ground clearance!
  2. EXACT CATALOG PARTS (Verified from EBMiA, Magma, OnVOLT, Botland, Poltech24, TIM, Mean Well):
     - Magma 1016WZ/1016LZ: parallel-axis 2-stage spur gearmotor (Ø102x170mm body, front 4-bolt
       flange, ~42mm radial shaft offset, Ø17x45 shaft with 3mm flat, 3.25kg).
     - GH 28/38: De=65, L=90, L1=35, E=20, 92 ShA yellow spider, 0.98kg.
     - UCF205 FŁT: 95x95 flange, 70x70 M10 pitch, A1=14, A0=35.8, 0.80kg.
     - Taper-Lock 1210-25 + SM 12 (P0701-002-0011): B=25.0mm, D1=120, D2=100 (6xØ7.5), D3=80, 1.05kg.
     - ATV 145/70-6: OD=360, W=145, 6"x4.5" rim, 3-bolt chord 76mm -> true PCD=87.8mm clocked 30° from SM12!
     - TR20x4 Bronze Nut (NTRBZK20X4P): d1=32, d2=55, PCD=45 (6xM6), L=44, s=12, 0.35kg.
     - BK12 (L=25, 4 top-down holes 46x13) & BF12 (L=20, 2 top-down holes 46), b=30, h=25 + 6mm shim -> h_eff=31mm!
     - HGR15 Bellows (IW-OH-HGR15-1000): W=56mm, H=35mm, compressed dead length=97mm -> 8mm carriage risers!
     - REPT 54Ah 8S (1x8 inline): 273x165x142mm (recessed low Z=395..537), JK BMS 162x102x20.4mm.
     - NEKU 20.0071 Metal IP65: FULL 300x250x200mm with 2-tier internal deck (SD-150B-12 199x110x50,
       SD-50B-5 159x97x38, 4x Cytron MD30C 94x79x35, DM542 118x75.5x34, 2x TMC2209, 5x MIDI 52x29.5x25).
     - Victron 275A Switch: 69.5x69.5x76.3mm; Telmal E-STOP: 72x78x91mm; Kradex IP67: 240x190x105mm.
     - 7-in-1 RS485 5-pin Soil Sensor: 45x15mm body + 5x Ø3x65mm stainless needles.
  3. WEIGHT-EFFECTIVE STEEL BUDGET:
     - 50x50x3 S355 <= 6.0 m (1 bar, BOM #53)
     - 40x40x2 S355 <= 6.0 m (1 bar, BOM #54)
"""

import FreeCAD as App
import Part

# ==============================================================================
# 1. VERIFIED WHEELS & INLINE DIRECT-DRIVE STACKUP (BOM #1, #2, #16-#20, #57-#59)
# ==============================================================================
WHEEL_OD = 360.0            # ATV 145/70-6 verified inflated OD [mm]
WHEEL_R = WHEEL_OD / 2.0    # 180.0 mm
WHEEL_W = 145.0             # "Grubsze kola" section width [mm]
RIM_BEAD_OD = 152.4         # 6" nominal rim [mm]
RIM_LIP_OD = 172.0          # Rolled rim lip OD [mm]
RIM_W = 115.0               # 4.5" steel rim width [mm]
RIM_CHORD_3B = 76.0         # Verified adjacent stud chord distance [mm]
RIM_TRUE_PCD = 87.76        # 76.0 * 1.1547 true 3-bolt PCD [mm] (clocked 30° from SM12!)
RIM_BORE = 53.5             # Center bore [mm]

Z_GROUND = 0.0
Z_AXLE = WHEEL_R            # 180.0 mm

WHEELBASE = 680.0
Y_FRONT = +340.0
Y_REAR = -340.0

# Exact inline X stackup (+X right side; -X left side is mirror)
# Motor cylinder (Ø102 x 170) is parallel-axis to Ø17x45 output shaft and clocked UP (+Z by +42mm)!
MOTOR_TAIL_X = 6.0          # 12 mm center air gap between L & R motor endcaps!
MOTOR_BODY_LEN = 170.0      # Verified MY1016ZL/1016WZ body length (excl. shaft)
MOTOR_CAN_DIA = 102.0       # Verified Ø102 mm PMDC motor cylinder
MOTOR_SHAFT_OFFSET_Z = 42.0 # Motor cylinder center clocked UP at Z = 180 + 42 = 222 mm (171mm ground clearance!)
MOTOR_GB_FACE_X = MOTOR_TAIL_X + MOTOR_BODY_LEN    # 176.0 mm (front 4-bolt flange face)
MOTOR_SHAFT_DIA = 17.0
MOTOR_SHAFT_LEN = 45.0      # Extends X = [176.0 .. 221.0] (3mm flat)

MOTOR_PLATE_THK = 8.0
X_MOTOR_BULKHEAD_IN = MOTOR_GB_FACE_X              # 176.0 mm
X_MOTOR_BULKHEAD_OUT = X_MOTOR_BULKHEAD_IN + MOTOR_PLATE_THK  # 184.0 mm

# GH 28/38 cast-iron jaw coupling (ROTEX-28 / GE-T 28 verified)
GH_OD = 65.0
GH_LEN = 90.0               # L1=35 + E=20 + L1=35
GH_HUB_LEN = 35.0
GH_SPIDER_LEN = 20.0
X_GH_IN = 186.0             # 2mm clear of motor bulkhead
X_GH_OUT = X_GH_IN + GH_LEN # 276.0 mm

# Portal Drop-Pod Bearing Housing (6mm S355 CNC-lightened webs + 8mm UCF205 bearing faces!)
POD_PLATE_THK = 8.0         # Nominal mounting plane span (X=278..286 & 364..372 unchanged!)
X_POD_IN_FACE = 278.0       # 2mm clear of GH 28/38
X_POD_IN_OUT = X_POD_IN_FACE + POD_PLATE_THK       # 286.0 mm
UCF205_FLANGE = 95.0        # 95x95 mm square flange
UCF205_PITCH = 70.0         # 70x70 mm 4xØ12
UCF205_A1 = 14.0            # FŁT flange thickness
UCF205_A0 = 35.8            # Total bearing unit width
X_UCF_IN_END = X_POD_IN_OUT + UCF205_A0            # 321.8 mm
X_UCF_OUT_START = 328.2     # 6.4 mm clear gap between bearings (C-to-C span ~64 mm!)
X_POD_OUT_IN = X_UCF_OUT_START + UCF205_A0         # 364.0 mm
X_POD_OUT_FACE = X_POD_OUT_IN + POD_PLATE_THK      # 372.0 mm
SKID_Z_MIN = 132.0          # Swept 35° S355 field skid/bash plates under front & rear axle bridges!

# Wheel + Recessed SM 12 (B=25.0mm!) + Adapter (10mm) inside 6" ATV rim
X_WHEEL_INNER = 384.0       # 12 mm mud clearance outside outer drop-pod wall (372)!
X_WHEEL_OUTER = X_WHEEL_INNER + WHEEL_W            # 529.0 mm (Total width = 1058 mm)
X_WHEEL_CENTER = (X_WHEEL_INNER + X_WHEEL_OUTER) / 2.0  # 456.5 mm (Track = 913 mm)

X_RIM_MOUNT_FACE = 444.0    # 6" rim 3-bolt plate (recessed cleanly inside wheel!)
ADAPTER_OD = 150.0
ADAPTER_THK = 8.0
X_ADAPTER_IN = X_RIM_MOUNT_FACE - ADAPTER_THK      # 436.0 mm
SM12_FLANGE_OD = 120.0
SM12_PCD = 100.0            # 6 x Ø7.5 countersunk M6
SM12_BOSS_OD = 80.0
SM12_LEN = 25.0             # Verified exact SM 12 B=25.0mm!
X_SM12_IN = X_ADAPTER_IN - SM12_LEN                # 411.0 mm (100% tucked inside 6" rim barrel!)

AXLE_DIA = 25.0
X_AXLE_IN = 241.0           # Engages 35mm inside GH 28/38 outer hub [241..276]
X_AXLE_OUT = 442.0          # Flush inside adapter

# ==============================================================================
# 2. UNDER-CHASSIS RIGID WEIGHT-EFFECTIVE FRAME (BOM #53, #54, #55)
# ==============================================================================
PROF_LOW = 50.0
PROF_LOW_WALL = 3.0
# Deck sits 40mm ABOVE the 360mm ATV tires -> MAXIMUM GROUND CLEARANCE!
Z_DECK_BOT = 400.0          # 400 mm belly clearance (40mm over Ø360 tires!)
Z_DECK_TOP = Z_DECK_BOT + PROF_LOW                 # 450.0 mm

# Main 50x50x3 longitudinal spine rails sit DIRECTLY OVER the bearing drop-pods (X=278..372 -> center 325)!
X_RAIL_CENTER = 325.0
X_RAIL_IN = X_RAIL_CENTER - PROF_LOW / 2.0         # 300.0 mm (600mm clear inner deck width!)
X_RAIL_OUT = X_RAIL_CENTER + PROF_LOW / 2.0        # 350.0 mm (700mm outer rail span)
Y_RAIL_REAR = -395.0        # Covers rear axle pod cleanly
Y_RAIL_FRONT = +395.0       # Covers front axle pod cleanly (L = 790 mm each!)

# 4 main 50x50x3 transverse crossbeams (X = -300 .. +300, L = 600mm each)
# Total 50x50x3 = 2*0.79 + 4*0.60 = 3.98 m (<= 6.0 m single bar in BOM #53, ~17.6 kg!)
Y_XBEAM_REAR_AXLE = Y_REAR - 25.0                  # [-365 .. -315] directly over rear pods
Y_XBEAM_MAST = -145.0                              # [-145 .. -95] directly behind mast backplate
Y_XBEAM_BAY_FRONT = +135.0                         # [+135 .. +185] front edge of central probe/cup bay
Y_XBEAM_FRONT_AXLE = Y_FRONT - 25.0                # [+315 .. +365] directly over front pods

# Upper triangulated mast gantry & protective bars: 40x40x2 S355 (<= 6.0 m single bar BOM #54!)
PROF_UP = 40.0
PROF_UP_WALL = 2.0
Z_MAST_SPINE_TOP = 1360.0
Z_BRACE_NODE = 960.0

# ==============================================================================
# 3. Z-AXIS PROBE MAST (TR20x4) & COAXIAL PLUNGER (TR8x2) — VERIFIED REAL PARTS
# ==============================================================================
X_PROBE = 0.0
Y_PROBE = +25.0             # Centered inside open central bay Y=[-95..+135]

# Mast 6mm S355 backplate bolted to +Y front face of rear mast crossbeam (Y=-95) & twin 40x40 spine (Y=-135..-95)
Y_BACKPLATE_BACK = -95.0
Y_BACKPLATE_FRONT = -89.0   # 6 mm S355 plate (sits cleanly in front of crossbeam & spine!)
BACKPLATE_W = 210.0         # X: [-105 .. +105] to cleanly support 56mm-wide HGR15 bellows!
Z_BACKPLATE_BOT = Z_DECK_BOT                       # 400.0 mm
Z_BACKPLATE_TOP = 1415.0

# 2x TGR15R rails (FULL 1000mm stock BOM #40 — zero rail cutting waste!) spaced at X = +/-72mm (144mm spacing!)
# Real HGR15 bellows IW-OH-HGR15-1000 is W=56mm, H=35mm -> inner edges at +/-44mm -> 88mm clear center channel!
RAIL_X_OFFSET = 72.0
RAIL_LEN = 1000.0
Z_RAIL_BOT = 400.0
Z_RAIL_TOP = Z_RAIL_BOT + RAIL_LEN                 # 1400.0 mm
# TGR15R + TGH15CA stack = 28.0mm (Y = -89 .. -61). Add 8mm steel riser pads so carriage clears 35mm tall bellows!
Y_TGH_FACE = Y_BACKPLATE_FRONT + 28.0              # -61.0 mm
Y_BELLOWS_FRONT = Y_BACKPLATE_FRONT + 35.0         # -54.0 mm (real 35mm bellows height!)
Y_CARRIAGE_BACK = Y_TGH_FACE + 8.0                 # -53.0 mm (1mm clear of 35mm bellows!)

# BK12 (L=25, 4 top-down holes 46x13) & BF12 (L=20, 2 top-down holes 46) mounted on 6mm S355 shims!
# Effective screw axis = Y_BACKPLATE_FRONT + 6 (shim) + 25 (h) = -58.0 mm!
# Real TR20x4 bronze nut Ø55 (R=27.5) reaches Y = -58 - 27.5 = -85.5mm -> 3.5mm clear of Y=-89 backplate (NO nut milling!)
BK_BF_SHIM = 6.0
Y_TR20_AXIS = Y_BACKPLATE_FRONT + BK_BF_SHIM + 25.0  # -58.0 mm
TR20_DIA = 20.0
TR20_PITCH = 4.0
Z_BF12_BOT = 400.0          # BF12: Z=[400..420]
Z_BK12_BOT = 1355.0         # BK12: Z=[1355..1380] (uses ~995mm of 1000mm TR20x4 stock BOM #30!)
# JM20C 8/10 (D=20, L=30, DK=24): Z=[1386..1416]
# NEMA 23 57BYGH7506-N-21DH (57.2x57.2x112, shaft Ø8x21): Z=[1420..1532] + AS5048A [1532..1542]

# WIDE CARRIAGE SPAN (200 mm C-to-C = +/-100mm, 261.4mm outer-to-outer) -> -45% ground leverage, +231% pitch stiffness!
# EXACT 600 mm working stroke (BOM #30) with symmetric 69.3mm top & bottom bellows dead lengths!
# Retracted Z_nut = 1200 -> carriages 1100 & 1300 (1069.3..1330.7) -> 69.3mm top bellows space (1330.7..1400)!
# Full stroke (-600) Z_nut = 600 -> carriages 500 & 700 (469.3..730.7) -> 69.3mm bottom bellows space (400..469.3)!
# Retracted probe tip = +400.0mm (35mm clear above cup rim Z=365) -> -600mm stroke = -200.0mm (exact 20cm depth!)
Z_CARRIAGE_HALF_SPAN = 100.0
Z_NUT_RETRACTED = 1200.0
Z_STROKE_MAX = 600.0

PROBE_W_X = 60.0            # 60x40x2 mm AISI 304 tube (BOM #41)
PROBE_D_Y = 40.0
PROBE_WALL = 2.0
PROBE_TUBE_LEN = 400.0
PROBE_TIP_LEN = 40.0
Z_PROBE_TIP_RETRACTED = 400.0
Z_PROBE_TUBE_BOT = Z_PROBE_TIP_RETRACTED + PROBE_TIP_LEN   # 440.0 mm
Z_PROBE_TUBE_TOP = Z_PROBE_TUBE_BOT + PROBE_TUBE_LEN       # 840.0 mm

# Coaxial Plunger Drive: TR8x2 (400mm) + Botland brass flanged nut + 2x KFL08 (48x27x11.8) + JM20C 5/8 + NEMA 17 (42.3x40)
TR8_PLUNGER_LEN = 400.0
Z_PLUNGER_SCREW_BOT = Z_PROBE_TUBE_TOP + 10.0              # 850.0 mm
Z_PLUNGER_SCREW_TOP = Z_PLUNGER_SCREW_BOT + TR8_PLUNGER_LEN # 1250.0 mm

# ==============================================================================
# 4. MEASURING CUP X-AXIS (TR8x4) & 5-PIN 7-IN-1 SENSOR (250mm GROUND CLEARANCE!)
# ==============================================================================
Z_CUP_FLAP_BOT = 250.0      # MASSIVE 250 mm ground clearance under closed dump flap!
Z_CUP_BOT = 258.0
Z_CUP_TOP = 365.0           # Cup top rim (35mm below retracted probe tip Z=400, 35mm below Z=400 deck!)
CUP_OUT_X = 96.0            # 84mm internal X-depth accommodates 65mm 5-pin 7-in-1 needles!
CUP_OUT_Y = 72.0            # Accommodates 40mm probe core + walls

Y_CUP_SUBFRAME = +98.0      # Carrier plate Y=[98..104] (clear of probe Y=[5..45] & cup Y=[-11..+61])
Z_CUP_RAIL = 342.0          # MGN12H rail (L=380mm, 12x8, carriage 27x45.4x10, stack 13mm)
Z_TR8X_AXIS = 308.0         # TR8x4 leadscrew (L=300mm) + Poltech24 bronze flanged nut + 2x KFL08
X_MGN12_MIN = -160.0
X_MGN12_MAX = +220.0        # 380 mm rail
X_TR8X_MIN = -115.0
X_TR8X_MAX = +185.0         # 300 mm TR8x4 screw
# 5-pin 7-in-1 Soil Sensor (45x15mm body, 5x Ø3x65mm needles, total ~130mm):
X_SENSOR_NEEDLE_TIP = 90.0  # 42mm clear of cup +X wall (+48) at X=0 -> ~100mm stab stroke!
X_SENSOR_BODY_MIN = 155.0
X_SENSOR_BODY_MAX = 220.0

# ==============================================================================
# 5. VERIFIED POWER, BATTERY & ELECTRONICS PACKAGING
# ==============================================================================
# 8S REPT LiFePO4 54Ah (1x8 inline pack): verified 273(X) x 165(Y) x 142(Z) mm (10.9 kg incl. frame & BMS!)
# Recessed 50mm down into rear deck bay between mast crossbeam (-145) & rear axle crossbeam (-315)!
BAT_W_X = 273.0             # X: [-136.5 .. +136.5]
BAT_D_Y = 165.0             # Y: [-313.0 .. -148.0] (clears crossbeams at -315 & -145!)
BAT_H_Z = 142.0             # Z: [395.0 .. 537.0] (low CoG, 395mm belly clearance!)
BAT_Y_CENTER = -230.5
BAT_Z_BOT = 395.0

# NEKU 20.0071 Metal IP65 Cabinet: VERIFIED FULL 300(X) x 200(Y) x 250(Z) mm (2-tier internal deck!)
BOX_PWR_W = 300.0           # X: [-150 .. +150]
BOX_PWR_D = 200.0           # Y: [-520 .. -320] (flush with rear tire line -520, hinged rear door!)
BOX_PWR_H = 250.0           # Z: [455 .. 705] (full 250mm height — NO chopping!)
BOX_PWR_Y_CENTER = -420.0
BOX_PWR_Z_BOT = 455.0

# Kradex ZP240.190.105SJp Plastic IP67 IoT Box: VERIFIED 240(X) x 190(Y) x 105(Z) mm (BOM #76)
BOX_IOT_W = 240.0           # X: [-120 .. +120]
BOX_IOT_D = 190.0           # Y: [+210 .. +400] (supported on front deck Z=455!)
BOX_IOT_H = 105.0           # Z: [455 .. 560]
BOX_IOT_Y_CENTER = +305.0
BOX_IOT_Z_BOT = 455.0

# ==============================================================================
# 6. SHARED GEOMETRY & MASS HELPERS
# ==============================================================================
def make_box(x0, y0, z0, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, App.Vector(x0, y0, z0))

def make_centered_box(cx, cy, cz, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, App.Vector(cx - dx / 2.0, cy - dy / 2.0, cz - dz / 2.0))

def make_hollow_tube_x(x0, length, cy, cz, w_y, h_z, wall):
    outer = Part.makeBox(length, w_y, h_z, App.Vector(x0, cy - w_y / 2.0, cz - h_z / 2.0))
    inner = Part.makeBox(length + 2.0, w_y - 2 * wall, h_z - 2 * wall,
                         App.Vector(x0 - 1.0, cy - (w_y - 2 * wall) / 2.0, cz - (h_z - 2 * wall) / 2.0))
    return outer.cut(inner)

def make_hollow_tube_y(cx, y0, length, cz, w_x, h_z, wall):
    outer = Part.makeBox(w_x, length, h_z, App.Vector(cx - w_x / 2.0, y0, cz - h_z / 2.0))
    inner = Part.makeBox(w_x - 2 * wall, length + 2.0, h_z - 2 * wall,
                         App.Vector(cx - (w_x - 2 * wall) / 2.0, y0 - 1.0, cz - (h_z - 2 * wall) / 2.0))
    return outer.cut(inner)

def make_hollow_tube_z(cx, cy, z0, length, w_x, w_y, wall):
    outer = Part.makeBox(w_x, w_y, length, App.Vector(cx - w_x / 2.0, cy - w_y / 2.0, z0))
    inner = Part.makeBox(w_x - 2 * wall, w_y - 2 * wall, length + 2.0,
                         App.Vector(cx - (w_x - 2 * wall) / 2.0, cy - (w_y - 2 * wall) / 2.0, z0 - 1.0))
    return outer.cut(inner)

def make_strut_between(p1, p2, section, wall=None):
    v1 = App.Vector(*p1)
    v2 = App.Vector(*p2)
    diff = v2 - v1
    length = diff.Length
    if length < 1e-3:
        return None
    d = diff / length
    box = Part.makeBox(section, section, length, App.Vector(-section / 2.0, -section / 2.0, 0.0))
    if wall and wall > 0 and section > 2 * wall:
        inner = Part.makeBox(section - 2 * wall, section - 2 * wall, length + 2.0,
                             App.Vector(-(section - 2 * wall) / 2.0, -(section - 2 * wall) / 2.0, -1.0))
        box = box.cut(inner)
    rot = App.Rotation(App.Vector(0, 0, 1), d)
    box.Placement = App.Placement(v1, rot)
    return box

def make_cyl(p_base, axis, radius, height):
    return Part.makeCylinder(radius, height, App.Vector(*p_base), App.Vector(*axis))

def make_trapezoidal_screw(p_base, axis, d_nom, pitch, length, thread_start=0.0, thread_end=None):
    if thread_end is None:
        thread_end = length
    v_base = App.Vector(*p_base)
    v_axis = App.Vector(*axis)
    v_axis.normalize()
    r_maj = d_nom / 2.0
    r_min = max(1.5, (d_nom - 1.1 * pitch) / 2.0)
    solids = [Part.makeCylinder(r_min, length)]
    step = pitch
    n_turns = int((thread_end - thread_start) / step)
    if n_turns > 160:
        step = (thread_end - thread_start) / 160.0
    crest_h = step * 0.42
    flank_h = step * 0.16
    z = thread_start + pitch * 0.25
    while z + step * 0.8 <= thread_end:
        solids.append(Part.makeCone(r_min, r_maj, flank_h, App.Vector(0, 0, z)))
        solids.append(Part.makeCylinder(r_maj, crest_h, App.Vector(0, 0, z + flank_h)))
        solids.append(Part.makeCone(r_maj, r_min, flank_h, App.Vector(0, 0, z + flank_h + crest_h)))
        z += step
    comp = Part.makeCompound(solids)
    rot = App.Rotation(App.Vector(0, 0, 1), v_axis)
    comp.Placement = App.Placement(v_base, rot)
    return comp

def add_part(doc, group, name, label, shape, color=(0.5, 0.5, 0.5), transparency=0,
             density_kg_m3=7850.0, catalog_mass_kg=None):
    """Add a Part::Feature with visual metadata AND real mass calculation property."""
    obj = doc.addObject("Part::Feature", name)
    obj.Label = label
    obj.Shape = shape
    if group is not None:
        group.addObject(obj)
    obj.addProperty("App::PropertyFloatList", "VisualColor", "Display", "RGB color tuple")
    obj.VisualColor = [float(color[0]), float(color[1]), float(color[2])]
    obj.addProperty("App::PropertyInteger", "VisualTransparency", "Display", "Transparency 0-100")
    obj.VisualTransparency = int(transparency)
    # Mass in kg (catalog override for off-the-shelf assemblies, or Volume [mm^3] * 1e-9 * density)
    if catalog_mass_kg is not None:
        mass = float(catalog_mass_kg)
    else:
        vol_mm3 = shape.Volume if (shape and not shape.isNull()) else 0.0
        mass = max(0.0, vol_mm3 * 1e-9 * float(density_kg_m3))
    obj.addProperty("App::PropertyFloat", "MassKg", "Engineering", "Part mass in kg")
    obj.MassKg = round(mass, 3)
    return obj
