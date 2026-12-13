"""
Master parametric layout & BOM dimensions for Kret Pomiarowy V3 Redesign.

Coordinate System (Canonical Engineering / FreeCAD Standard):
  - X: Left (-X) to Right (+X), symmetric about X = 0.0
  - Y: Rear (-Y) to Front (+Y), probe bay centered near Y = 0
  - Z: Ground plane Z = 0.0, UP is +Z

Key Redesign Pillars (Spreadsheet BOM + User Requirements):
  1. "Grubsze kola": 4x ATV 145/70-6 complete wheels (OD=355mm, Width=145mm, 6" rim, 3-bolt PCD 76, bore 53)
     + Direct drive 4x Magma 1016WZ/1016LZ 24V 250W 75RPM + 4x GH 28/38 jaw couplings + 8x UCF205 + 4x SM12 Taper-Lock.
  2. "Trapezowe sruby i nakretki":
     - Z-axis mast: NEMA 23 3.0Nm + JM20C 8/10 + BK12/BF12 + TR20x4 (L=800mm) + bronze flanged nut + 2x TGR15R (850mm) + bellows.
     - Plunger axis: NEMA 17 + JM20C 5/8 + 2x KFL08 + TR8x2 (L=400mm) + brass flanged nut + POM-C plate + nylon brush.
     - Cup X-axis: NEMA 17 + JM20C 5/8 + 2x KFL08 + TR8x4 (L=300mm) + bronze nut + MGN12H (380mm) + NA27 5kg + 7in1 RS485.
  3. "Wyzsze nadwozie":
     - Elevated lower 50x50x3 S355 frame bottom at Z=230mm (52.5mm ABOVE wheel axles -> 230mm belly clearance).
     - Raised measuring cup clearance (closed dump flap bottom at Z=165mm above ground).
     - Tall 40x40x2 S355 upper body/chassis cage rising to Z=565mm (335mm tall superstructure) with bumpers & 45-deg mast braces.
"""

import FreeCAD as App
import Part

# ==============================================================================
# 1. WHEELS & DRIVETRAIN (BOM #1, #2, #16-#20, #57-#59)
# ==============================================================================
WHEEL_OD = 355.0          # ATV 145/70-6 outer diameter [mm]
WHEEL_R = WHEEL_OD / 2.0  # 177.5 mm
WHEEL_W = 145.0           # "Grubsze kola" - 145mm wide ATV knobby tire [mm]
RIM_OD = 152.4            # 6 inch steel rim [mm]
RIM_PCD = 76.0            # 3-bolt pattern [mm]
RIM_BORE = 53.0           # centering spigot [mm]

Z_GROUND = 0.0
Z_AXLE = WHEEL_R          # 177.5 mm

WHEELBASE = 680.0
Y_FRONT = +340.0          # Front axle Y [mm]
Y_REAR = -340.0           # Rear axle Y [mm]

# Right side (+X) axle stackup (Left side is mirror -X):
# Total width = 2 * 470 = 940 mm (fits doorways / transport van)
X_WHEEL_OUTER = 470.0
X_WHEEL_INNER = X_WHEEL_OUTER - WHEEL_W    # 325.0 mm
X_WHEEL_CENTER = (X_WHEEL_INNER + X_WHEEL_OUTER) / 2.0  # 397.5 mm
TRACK_WIDTH = 2.0 * X_WHEEL_CENTER         # 795.0 mm

# Rim bolt face recessed slightly inside 6" wheel barrel
X_RIM_MOUNT_FACE = 362.0
ADAPTER_OD = 150.0
ADAPTER_THK = 10.0
X_ADAPTER_IN = X_RIM_MOUNT_FACE - ADAPTER_THK  # 352.0 mm

# Taper-Lock 1210-25 + SM12 hub (flange OD 120, barrel OD 80, total L 44)
SM12_FLANGE_OD = 120.0
SM12_BARREL_OD = 80.0
SM12_LEN = 44.0
X_SM12_IN = X_ADAPTER_IN - SM12_LEN        # 308.0 mm

# Heavy S355 10mm drop wheel module (nested dual UCF205 bearings, C-to-C 75mm)
PLATE_THK = 10.0
X_MOD_OUT_FACE = 300.0                     # Outer face of outer drop plate
X_MOD_OUT_IN = X_MOD_OUT_FACE - PLATE_THK  # 290.0 mm
UCF205_FLANGE = 95.0                       # 95x95 square flange
UCF205_THK = 35.8                          # Total housing+bearing thickness
# Outer UCF205 mounted inward on inner face of outer plate: [254.2 .. 290.0]
X_UCF_OUT_INNER = X_MOD_OUT_IN - UCF205_THK  # 254.2 mm
# Inner UCF205 mounted outward on outer face of inner plate: [204.0 .. 239.8]
X_MOD_IN_OUT = 204.0                       # Outer face of inner drop plate
X_MOD_IN_FACE = X_MOD_IN_OUT - PLATE_THK   # 194.0 mm
X_UCF_IN_OUTER = X_MOD_IN_OUT + UCF205_THK # 239.8 mm

# C45 Ø25 mm axle spanning from GH 28/38 coupling to adapter/hub
AXLE_DIA = 25.0
X_AXLE_INNER = 148.0                       # Meets motor shaft inside GH 28/38
X_AXLE_OUTER = 360.0                       # Flush inside adapter

# GH 28/38 cast-iron jaw coupling (OD 65, L 90, 92 ShA yellow spider)
GH_OD = 65.0
GH_LEN = 90.0
X_GH_OUTER = 192.0                         # 2mm clearance to inner drop plate
X_GH_INNER = X_GH_OUTER - GH_LEN           # 102.0 mm

# Magma 1016WZ / 1016LZ 24V 250W 75RPM right-angle wheelchair gearmotor
# Gearbox along X: [30 .. 100] (70mm wide), Ø17x45 shaft extends to X=145 inside GH 28/38
# Motor cylindrical can (Ø82 x 135mm) runs longitudinally inward along Y (toward Y=0, protected inside wheelbase)
MOTOR_GB_X_OUT = 100.0
MOTOR_GB_X_IN = 30.0                       # 60mm center gap between L & R motors!
MOTOR_CAN_DIA = 82.0
MOTOR_CAN_LEN = 135.0

# ==============================================================================
# 2. CHASSIS / FRAME ("Wyzsze nadwozie" — BOM #53, #54, #55)
# ==============================================================================
# Lower frame: 50x50x3 mm S355 square hollow section
PROF_LOW = 50.0
PROF_LOW_WALL = 3.0
Z_FRAME_BOT = 230.0                        # 230 mm belly ground clearance! (52.5 mm above axle!)
Z_FRAME_TOP = Z_FRAME_BOT + PROF_LOW       # 280.0 mm

# Lower frame footprint
X_FRAME_OUT = 300.0                        # Flush with outer wheel-module drop plate (width = 600mm)
X_FRAME_IN = X_FRAME_OUT - PROF_LOW        # 250.0 mm (clear inner width = 500mm)
Y_FRAME_REAR = -495.0
Y_FRAME_FRONT = +495.0                     # Total frame length = 990 mm (cleanly inside +-517.5mm tire edges)

# Crossmembers (50x50x3) creating central open probe bay + rear/front deck support
# Central probe/cup bay clear Y: [-100 .. +140] (240mm clear longitudinal span!)
Y_XBEAM_MAST_REAR = -150.0                 # [-150 .. -100] directly under mast backplate!
Y_XBEAM_BAY_FRONT = +140.0                 # [+140 .. +190] front edge of central probe bay
Y_XBEAM_REAR_AXLE = Y_REAR - 25.0          # [-365 .. -315] directly over rear axle!
Y_XBEAM_FRONT_AXLE = Y_FRONT - 25.0        # [+315 .. +365] directly over front axle!

# Upper body/chassis cage ("Wyzsze nadwozie"): 40x40x2 mm S355
PROF_UP = 40.0
PROF_UP_WALL = 2.0
Z_CAGE_TOP = 565.0                         # Top of upper cage rail (335mm tall body from Z=230..565!)
Z_CAGE_RAIL_BOT = Z_CAGE_TOP - PROF_UP     # 525.0 mm
X_CAGE_OUT = 290.0                         # Slightly inset 10mm from lower frame for clean welded step
Y_CAGE_REAR = -495.0                       # Rear protective bumper
Y_CAGE_FRONT = +495.0                      # Front protective bumper

# Mast diagonal 45-deg braces attach point on mast backbone
Z_BRACE_MAST_TOP = 940.0

# ==============================================================================
# 3. Z-AXIS PROBE MAST & TR20x4 LEADSCREW + PLUNGER TR8x2 (BOM #29-#44, #51, #52)
# ==============================================================================
# Probe centerline: X = 0, Y = +20 mm (centered inside central bay Y=[-100..+140])
X_PROBE = 0.0
Y_PROBE = +20.0

# Mast 6mm S355 backplate sits just behind rails/screw, anchored to rear mast crossbeam
Y_BACKPLATE_BACK = -106.0
Y_BACKPLATE_FRONT = -100.0                 # 6mm thick S355 plate
Z_BACKPLATE_BOT = Z_FRAME_BOT              # 230.0 mm (bolted/welded across 50x50 crossbeam)
Z_BACKPLATE_TOP = 1165.0                   # Tall enough for 850mm rails + BK12 + NEMA23 pedestal
BACKPLATE_W = 190.0                        # X: [-95 .. +95]

# Dual TGR15R linear rails (L=850mm, 15x15mm profile) mounted on +Y face of backplate
RAIL_X_OFFSET = 68.0                       # Rails at X = -68 and X = +68 (136mm center spacing)
RAIL_LEN = 850.0
Z_RAIL_BOT = 280.0                         # Rests cleanly above lower frame top
Z_RAIL_TOP = Z_RAIL_BOT + RAIL_LEN         # 1130.0 mm
# TGH15CA-Z0 carriage height from backplate face = 28mm (Y = -100 .. -72)
Y_CARRIAGE_FACE = -72.0

# TR20x4 Trapezoidal Leadscrew (centered X=0, Y = -100 + 25 = -75mm — matches BK12/BF12 h=25mm!)
Y_TR20_AXIS = Y_BACKPLATE_FRONT + 25.0     # -75.0 mm (EXACT BK12/BF12 center height h=25mm!)
TR20_DIA = 20.0
TR20_PITCH = 4.0
Z_BF12_BOT = 280.0                         # BF12: Z=[280..300], L=20mm
Z_BK12_BOT = 1095.0                        # BK12: Z=[1095..1120], L=25mm
Z_TR20_BOT = 280.0
Z_TR20_TOP = 1140.0                        # Extended Ø10 journal into JM20C coupling
# JM20C 8/10 coupling: Z=[1130..1160] (L=30mm, OD=20mm)
# NEMA 23 3.0Nm (57x57x112mm): Z=[1165..1277] + AS5048A encoder [1277..1295]

# Carriage position (shown in RETRACTED / READY state; full stroke = 560mm down to Z_tip = -200mm!)
# At Z_NUT = 980: carriages at 925 & 1035; probe tip at Z = 360mm (65mm clear above cup rim Z=295!)
# At Z_NUT = 420 (full 560mm stroke): carriages at 365 & 475 (above BF12!); probe tip at Z = -200mm (20cm soil depth!)
Z_NUT_RETRACTED = 980.0
Z_STROKE_MAX = 560.0

# Probe tube: 60x40x2 mm stainless 304 (60mm along X, 40mm along Y), L=400mm + 40mm cutting tip
PROBE_W_X = 60.0
PROBE_D_Y = 40.0
PROBE_WALL = 2.0
PROBE_TUBE_LEN = 400.0
PROBE_TIP_LEN = 40.0
Z_PROBE_TIP_RETRACTED = 360.0              # 65 mm above cup top rim (Z=295)
Z_PROBE_TUBE_BOT = Z_PROBE_TIP_RETRACTED + PROBE_TIP_LEN   # 400.0 mm
Z_PROBE_TUBE_TOP = Z_PROBE_TUBE_BOT + PROBE_TUBE_LEN       # 800.0 mm

# Plunger TR8x2 drive (coaxial above probe at X=0, Y=+20)
TR8_PLUNGER_LEN = 400.0
Z_PLUNGER_SCREW_BOT = Z_PROBE_TUBE_TOP + 10.0              # 810.0 mm (lower KFL08)
Z_PLUNGER_SCREW_TOP = Z_PLUNGER_SCREW_BOT + TR8_PLUNGER_LEN # 1210.0 mm (upper KFL08)
# JM20C 5/8 coupling: [1215..1245], NEMA 17: [1248..1288] + AS5048A [1288..1302]

# ==============================================================================
# 4. MEASURING CUP X-AXIS (TR8x4) & 7-IN-1 SENSOR (BOM #35, #37-#39, #45-#50, #63, #67)
# ==============================================================================
# Subframe hangs cleanly inside central bay (Y=[-35..+115]), clear of ground (Z_min=165mm!)
Z_CUP_FLAP_BOT = 165.0                     # Closed dump flap bottom = 165mm ground clearance!
Z_CUP_BOT = 173.0
Z_CUP_TOP = 295.0                          # Cup rim (65mm below retracted probe tip Z=360!)
CUP_OUT_X = 88.0                           # Accommodates 60mm probe core + walls
CUP_OUT_Y = 72.0                           # Accommodates 40mm probe core + walls
# MGN12H rail (L=380mm) & TR8x4 leadscrew (L=300mm) mounted along X on the +Y back of the cup subframe
Y_CUP_RAIL = +92.0                         # Front side of cup subframe (clear of probe Y=[0..40] & cup Y=[-16..+56])
Z_CUP_RAIL = 265.0
Z_TR8X_AXIS = 232.0                        # Parallel below MGN12H rail
X_MGN12_MIN = -150.0
X_MGN12_MAX = +230.0                       # 380 mm rail
X_TR8X_MIN = -115.0                        # KFL08 left
X_TR8X_MAX = +185.0                        # KFL08 right (300 mm TR8x4 screw!)
# NEMA 17 + JM20C 5/8 on -X side: [-205 .. -118], completely inside X_FRAME_IN (-250)!
# 7-in-1 RS485 Soil Sensor mounted on +X side of subframe: body X=[+165..+225], 3 stainless needles X=[+95..+165]
# Cup at X=0 (sampling pos); shifts +X by ~105mm so needles stab cleanly through 2mm silicone membrane!
X_SENSOR_NEEDLE_TIP = 95.0
X_SENSOR_BODY_MIN = 165.0
X_SENSOR_BODY_MAX = 225.0

# ==============================================================================
# 5. REAR POWER/DRIVE ZONE & FRONT IOT/ENV ZONE (BOM #3-#15, #21-#28, #60-#85)
# ==============================================================================
# Battery 8S REPT LiFePO4 54Ah + compression frame + JK BMS 100A:
# Placed directly behind mast spine on lower S355 tray (low CoG!)
# X: [-98 .. +98] (196mm), Y: [-285 .. -150] (135mm), Z: [280 .. 455] (175mm)
BAT_X_W = 196.0
BAT_Y_D = 135.0
BAT_Z_H = 175.0
BAT_Y_CENTER = -217.5
BAT_Z_BOT = Z_FRAME_TOP                    # 280.0 mm

# Metal IP65 Drive & Power Enclosure: 300(W) x 195(D) x 250(H) mm (BOM #27)
# Mounted behind battery on rear deck inside tall upper cage (Z_CAGE_TOP = 565mm!)
BOX_PWR_W = 300.0                          # X: [-150 .. +150]
BOX_PWR_D = 195.0                          # Y: [-490 .. -295] (10mm clear behind battery -285!)
BOX_PWR_H = 250.0                          # Z: [290 .. 540] (fits cleanly under Z=565 top rail!)
BOX_PWR_Y_CENTER = -392.5
BOX_PWR_Z_BOT = 290.0

# Plastic IP67 IoT & Telemetry Enclosure: 240(W) x 190(D) x 120(H) mm (BOM #76)
# Mounted high on front raised deck inside tall upper cage (leaves full clearance underneath!)
BOX_IOT_W = 240.0                          # X: [-120 .. +120]
BOX_IOT_D = 190.0                          # Y: [+240 .. +430]
BOX_IOT_H = 120.0                          # Z: [395 .. 515] (fits cleanly under Z=565 top rail!)
BOX_IOT_Y_CENTER = +335.0
BOX_IOT_Z_BOT = 395.0

# ==============================================================================
# 6. SHARED GEOMETRY HELPERS
# ==============================================================================
def make_box(x0, y0, z0, dx, dy, dz):
    """Create a Part.Shape box from corner (x0,y0,z0) with sizes (dx,dy,dz)."""
    return Part.makeBox(dx, dy, dz, App.Vector(x0, y0, z0))

def make_centered_box(cx, cy, cz, dx, dy, dz):
    """Create a Part.Shape box centered at (cx,cy,cz)."""
    return Part.makeBox(dx, dy, dz, App.Vector(cx - dx/2.0, cy - dy/2.0, cz - dz/2.0))

def make_hollow_tube_x(x0, length, cy, cz, w_y, h_z, wall):
    outer = Part.makeBox(length, w_y, h_z, App.Vector(x0, cy - w_y/2.0, cz - h_z/2.0))
    inner = Part.makeBox(length + 2.0, w_y - 2*wall, h_z - 2*wall,
                         App.Vector(x0 - 1.0, cy - (w_y - 2*wall)/2.0, cz - (h_z - 2*wall)/2.0))
    return outer.cut(inner)

def make_hollow_tube_y(cx, y0, length, cz, w_x, h_z, wall):
    outer = Part.makeBox(w_x, length, h_z, App.Vector(cx - w_x/2.0, y0, cz - h_z/2.0))
    inner = Part.makeBox(w_x - 2*wall, length + 2.0, h_z - 2*wall,
                         App.Vector(cx - (w_x - 2*wall)/2.0, y0 - 1.0, cz - (h_z - 2*wall)/2.0))
    return outer.cut(inner)

def make_hollow_tube_z(cx, cy, z0, length, w_x, w_y, wall):
    outer = Part.makeBox(w_x, w_y, length, App.Vector(cx - w_x/2.0, cy - w_y/2.0, z0))
    inner = Part.makeBox(w_x - 2*wall, w_y - 2*wall, length + 2.0,
                         App.Vector(cx - (w_x - 2*wall)/2.0, cy - (w_y - 2*wall)/2.0, z0 - 1.0))
    return outer.cut(inner)

def make_strut_between(p1, p2, section, wall=None):
    """Create a square structural tube (hollow if wall given) between 3D points p1 and p2."""
    v1 = App.Vector(*p1)
    v2 = App.Vector(*p2)
    diff = v2 - v1
    length = diff.Length
    if length < 1e-3:
        return None
    d = diff / length
    # Build box along +Z then rotate to d
    box = Part.makeBox(section, section, length, App.Vector(-section/2.0, -section/2.0, 0.0))
    if wall and wall > 0 and section > 2*wall:
        inner = Part.makeBox(section - 2*wall, section - 2*wall, length + 2.0,
                             App.Vector(-(section - 2*wall)/2.0, -(section - 2*wall)/2.0, -1.0))
        box = box.cut(inner)
    rot = App.Rotation(App.Vector(0, 0, 1), d)
    box.Placement = App.Placement(v1, rot)
    return box

def make_cyl(p_base, axis, radius, height):
    return Part.makeCylinder(radius, height, App.Vector(*p_base), App.Vector(*axis))

def make_trapezoidal_screw(p_base, axis, d_nom, pitch, length, thread_start=0.0, thread_end=None):
    """
    Create a fast, clean, visually unmistakable trapezoidal leadscrew solid:
    solid core cylinder + evenly spaced trapezoidal thread rings along the threaded zone
    (much lighter/faster and more reliable in OCCT than a 200-turn helical sweep!).
    """
    if thread_end is None:
        thread_end = length
    v_base = App.Vector(*p_base)
    v_axis = App.Vector(*axis)
    v_axis.normalize()
    # Core diameter for trapezoidal DIN 103: ~d_nom - 1.1*pitch
    r_maj = d_nom / 2.0
    r_min = max(1.5, (d_nom - 1.1 * pitch) / 2.0)
    # Build along +Z then transform
    solids = [Part.makeCylinder(r_min, length)]
    # Add trapezoidal rings (if very long, keep visual pitch readable while accurate)
    z = thread_start + pitch * 0.25
    # Cap ring count to ~160 for crisp look + fast STEP/FCStd save
    step = pitch
    n_turns = int((thread_end - thread_start) / step)
    if n_turns > 160:
        step = (thread_end - thread_start) / 160.0
    crest_h = step * 0.42
    flank_h = step * 0.16
    while z + step * 0.8 <= thread_end:
        # Lower flank cone + crest cylinder + upper flank cone (true trapezoidal profile!)
        c1 = Part.makeCone(r_min, r_maj, flank_h, App.Vector(0, 0, z))
        c2 = Part.makeCylinder(r_maj, crest_h, App.Vector(0, 0, z + flank_h))
        c3 = Part.makeCone(r_maj, r_min, flank_h, App.Vector(0, 0, z + flank_h + crest_h))
        solids.extend([c1, c2, c3])
        z += step
    comp = Part.makeCompound(solids)
    rot = App.Rotation(App.Vector(0, 0, 1), v_axis)
    comp.Placement = App.Placement(v_base, rot)
    return comp

def add_part(doc, group, name, label, shape, color=(0.5, 0.5, 0.5), transparency=0):
    """Add a Part::Feature to a FreeCAD document and App::Part group."""
    obj = doc.addObject("Part::Feature", name)
    obj.Label = label
    obj.Shape = shape
    if group is not None:
        group.addObject(obj)
    # Store visual metadata in custom properties so both headless & GUI scripts apply colors cleanly
    obj.addProperty("App::PropertyFloatList", "VisualColor", "Display", "RGB color tuple")
    obj.VisualColor = [float(color[0]), float(color[1]), float(color[2])]
    obj.addProperty("App::PropertyInteger", "VisualTransparency", "Display", "Transparency 0-100")
    obj.VisualTransparency = int(transparency)
    return obj
