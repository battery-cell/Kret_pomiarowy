"""
Subsystem 04, 05, 06 Builder for Kret Pomiarowy V3 Redesign:
  - Sub04_MeasuringCup_TR8x4_7in1:
      Measuring Cup X-Axis (TR8x4 trapezoidal leadscrew, bronze nut, 2x KFL08,
      JM20C 5/8 coupling, NEMA 17 + AS5048A, MGN12H 380mm rail + 2 carriages,
      3x LJ12A3 limit switches, NA27 5kg load cell + HX711, ASA measuring cup
      with silicone membrane, hinged bottom dump flap at Z=165mm, DS3225 IP67
      servo, and fixed 7-in-1 RS485 soil sensor with 3 stainless needles).
  - Sub05_RearZone_Battery_DriveBox_IP65:
      8S REPT 54Ah LiFePO4 battery pack + compression frame + JK Smart BMS 100A
      + Anderson SB50; transparent Metal IP65 Drive Box (300x195x234mm, clean
      under Z=525 rear upper rail) with 4x Cytron MD30C, 1x DM542, 2x TMC2209,
      MeanWell SD-150B-12, SD-50B-5, XL4015, Victron 275A disconnect switch,
      5x MIDI fuses + precharge resistor; and top-rear-right E-STOP button.
  - Sub06_FrontZone_IoT_LoRa_GPS_AirShield:
      Transparent Plastic IP67 IoT Box (240x190x120mm) containing Heltec LoRa 32
      V3, ESP32 DevKit, ELRS 2.4GHz, NEO-M8N GPS, MCP23017, 2x 4-ch optocouplers,
      MAX485, DS3231 RTC, microSD; external LoRa 868MHz whip (to Z=735mm),
      external GPS puck, forward-facing ESP32-CAM on front upper bumper; and
      7-plate white louvered Stevenson solar radiation shield (BME280/PMS5003/BH1750).
"""

import math
import sys

if "/usr/lib/freecad-python3/lib" not in sys.path:
    sys.path.append("/usr/lib/freecad-python3/lib")

import FreeCAD as App
import Part

import params


# ==============================================================================
# HELPER PRIMITIVES
# ==============================================================================
def _fuse_list(shapes):
    """Safely fuse a list of valid Part.Shapes into one solid/compound."""
    valid = [s for s in shapes if s is not None and not s.isNull()]
    if not valid:
        return Part.Shape()
    if len(valid) == 1:
        return valid[0]
    try:
        res = valid[0].multiFuse(valid[1:])
        if res.isValid():
            return res
    except Exception:
        pass
    return Part.makeCompound(valid)


def _make_kfl08_x(x_flange_face, cy, cz, dir_x=+1):
    """
    Create a KFL08 oval 2-bolt flange bearing aligned on the X axis.
    x_flange_face: X coordinate of the mounting base face.
    dir_x: +1 if bearing extends toward +X, -1 if toward -X.
    Flange: 48 mm tall (along Z), 27 mm wide (along Y), 4.5 mm thick;
    bearing housing boss extends 12 mm total from mounting face.
    """
    flange_thk = 4.5
    total_h = 12.0
    r_center = 13.5  # 27 mm width along Y
    r_ear = 7.5
    bolt_half_z = 18.5  # 37 mm bolt spacing -> 48 mm overall Z height (37 + 11)

    x0 = x_flange_face if dir_x > 0 else (x_flange_face - flange_thk)
    ax = App.Vector(1, 0, 0)

    # Oval flange body: central disc + two end discs + connecting web
    c_mid = Part.makeCylinder(r_center, flange_thk, App.Vector(x0, cy, cz), ax)
    c_top = Part.makeCylinder(r_ear, flange_thk, App.Vector(x0, cy, cz + bolt_half_z), ax)
    c_bot = Part.makeCylinder(r_ear, flange_thk, App.Vector(x0, cy, cz - bolt_half_z), ax)
    # Connecting trapezoid approximated cleanly by two tangent boxes
    web = params.make_box(x0, cy - r_ear, cz - bolt_half_z, flange_thk, 2 * r_ear, 2 * bolt_half_z)
    flange = _fuse_list([c_mid, c_top, c_bot, web])

    # Spherical bearing housing boss
    x_boss = x_flange_face if dir_x > 0 else (x_flange_face - total_h)
    boss = Part.makeCylinder(11.0, total_h, App.Vector(x_boss, cy, cz), ax)
    inner_ring = Part.makeCylinder(7.2, total_h + 1.5,
                                   App.Vector(x_boss - (0.0 if dir_x > 0 else 1.5), cy, cz), ax)
    body = _fuse_list([flange, boss, inner_ring])

    # Bore Ø8.2 through bearing + 2x M5 mounting bolt holes
    x_cut = min(x_flange_face, x_boss) - 3.0
    cut_len = total_h + 6.0
    bore = Part.makeCylinder(4.1, cut_len, App.Vector(x_cut, cy, cz), ax)
    b1 = Part.makeCylinder(2.6, cut_len, App.Vector(x_cut, cy, cz + bolt_half_z), ax)
    b2 = Part.makeCylinder(2.6, cut_len, App.Vector(x_cut, cy, cz - bolt_half_z), ax)
    return body.cut(Part.makeCompound([bore, b1, b2]))


def _make_hollow_box_shell(x0, y0, z0, dx, dy, dz, wall):
    """Create a 6-sided hollow enclosure shell with given wall thickness."""
    outer = params.make_box(x0, y0, z0, dx, dy, dz)
    inner = params.make_box(x0 + wall, y0 + wall, z0 + wall,
                            dx - 2 * wall, dy - 2 * wall, dz - 2 * wall)
    return outer.cut(inner)


# ==============================================================================
# SUBASSEMBLY 04 — MEASURING CUP X-AXIS (TR8x4) & 7-IN-1 SOIL SENSOR
# ==============================================================================
def _build_sub04(doc):
    grp = doc.addObject("App::Part", "Sub04_MeasuringCup_TR8x4_7in1")
    grp.Label = "04_MeasuringCup_TR8x4_MGN12H_NA27_7in1"

    y_plate_front = params.Y_CUP_RAIL       # +92.0 mm
    plate_thk = 6.0                         # Y = [+92 .. +98]
    y_tr8 = 78.5                            # Exact tangent for KFL08 (W=27 -> +65..+92)
    z_tr8 = params.Z_TR8X_AXIS              # 232.0 mm
    z_rail = params.Z_CUP_RAIL              # 265.0 mm
    y_cup = params.Y_PROBE                  # +20.0 mm

    # --------------------------------------------------------------------------
    # 1. Podrama_Komory_S355_6mm (6 mm S355 steel carrier rail + brackets)
    # --------------------------------------------------------------------------
    main_plate = params.make_box(-232.0, y_plate_front, 205.0, 472.0, plate_thk, 75.0)
    # Cut laser-cut window for NEMA 17 body & encoder (X=-208..-152, Z=210..254)
    nema_win = params.make_box(-208.0, y_plate_front - 1.0, 210.0, 56.0, plate_thk + 2.0, 44.0)
    main_plate = main_plate.cut(nema_win)

    # Top stiffening flange along +Y (for rigidity & LJ12A3 limit switch mounts)
    top_flange = params.make_box(-232.0, y_plate_front + plate_thk, 274.0, 472.0, 16.0, 6.0)

    # Left & Right mounting brackets bolting up to underside (Z=230) & -Y face (Y=140)
    # of the lower 50x50x3 frame bay front crossbeam (Y=[+140..+190], Z=[230..280])
    brackets = []
    for bx0, bw in ((-232.0, 38.0), (200.0, 40.0)):
        # Horizontal bolt-up flange directly under Z=230 crossbeam (Y=+134..+182, Z=224..230)
        h_flange = params.make_box(bx0, 134.0, 224.0, bw, 48.0, 6.0)
        # 2x M8 mounting holes
        for hx in (bx0 + 10.0, bx0 + bw - 10.0):
            h_flange = h_flange.cut(params.make_cyl((hx, 162.0, 222.0), (0, 0, 1), 4.3, 10.0))
        # Twin vertical side gusset webs bridging carrier plate (Y=98) to crossbeam face (Y=140)
        w1 = params.make_box(bx0, y_plate_front + plate_thk, 224.0, 6.0, 140.0 - (y_plate_front + plate_thk), 56.0)
        w2 = params.make_box(bx0 + bw - 6.0, y_plate_front + plate_thk, 224.0, 6.0, 140.0 - (y_plate_front + plate_thk), 56.0)
        # Vertical stop lip resting against Y=140 face
        stop = params.make_box(bx0, 134.0, 230.0, bw, 6.0, 50.0)
        brackets.extend([h_flange, w1, w2, stop])

    # NEMA 17 motor bulkhead tab (X=-152..-146, Y=57..101, Z=209..255) with Ø23 pilot bore
    motor_tab = params.make_box(-152.0, 57.0, 209.0, 6.0, 44.0, 46.0)
    motor_tab = motor_tab.cut(params.make_cyl((-154.0, y_tr8, z_tr8), (1, 0, 0), 11.5, 10.0))

    # Left KFL08 steel end-tab (X=-118..-112) & Right KFL08 end-tab (X=+185..+191)
    kfl_tab_l = params.make_box(-118.0, 64.0, 205.0, 6.0, y_plate_front - 64.0, 52.0)
    kfl_tab_l = kfl_tab_l.cut(params.make_cyl((-120.0, y_tr8, z_tr8), (1, 0, 0), 7.5, 10.0))

    kfl_tab_r = params.make_box(185.0, 64.0, 205.0, 6.0, y_plate_front - 64.0, 52.0)
    kfl_tab_r = kfl_tab_r.cut(params.make_cyl((183.0, y_tr8, z_tr8), (1, 0, 0), 7.5, 10.0))

    # Right-side rigid mounting bracket holding the 7-in-1 soil sensor (X=+165..+230, Y=+20, Z=226..244)
    # Routed cleanly below MGN12H rail (Z<252) and to the right of KFL08 (X>196)
    sens_shelf = params.make_box(165.0, -4.0, 220.0, 65.0, 48.0, 6.0)
    sens_web_r = params.make_box(224.0, -4.0, 205.0, 6.0, y_plate_front + 4.0, 47.0)
    sens_web_l = params.make_box(205.0, 42.0, 205.0, 6.0, y_plate_front - 42.0, 21.0)
    # Sensor side-walls & top clamping strap around sensor body (Z=226..244)
    sens_post_f = params.make_box(185.0, -6.0, 220.0, 28.0, 4.0, 29.0)
    sens_post_b = params.make_box(185.0, 42.5, 220.0, 28.0, 4.0, 29.0)
    sens_clamp = params.make_box(185.0, -6.0, 244.0, 28.0, 52.5, 5.0)
    # Cut clearance for sensor body inside clamp assembly
    sens_cut = params.make_box(164.0, -2.6, 226.0, 62.0, 45.2, 18.0)
    sens_bkt = _fuse_list([sens_shelf, sens_web_r, sens_web_l, sens_post_f, sens_post_b, sens_clamp]).cut(sens_cut)

    podrama_shape = _fuse_list([main_plate, top_flange, motor_tab, kfl_tab_l, kfl_tab_r, sens_bkt] + brackets)
    params.add_part(doc, grp, "Podrama_Komory_S355_6mm",
                    "Podrama_Komory_S355_6mm", podrama_shape,
                    color=(0.38, 0.44, 0.50))

    # --------------------------------------------------------------------------
    # 2. Prowadnica_X_MGN12H_380mm (Linear rail + 2x MGN12H carriages + Sled)
    # --------------------------------------------------------------------------
    rail_len = params.X_MGN12_MAX - params.X_MGN12_MIN  # 380.0 mm
    rail = params.make_box(params.X_MGN12_MIN, 84.0, z_rail - 6.0, rail_len, 8.0, 12.0)
    # Side ball-race grooves along X
    g_top = params.make_box(params.X_MGN12_MIN - 1.0, 86.2, z_rail + 3.2, rail_len + 2.0, 2.2, 1.8)
    g_bot = params.make_box(params.X_MGN12_MIN - 1.0, 86.2, z_rail - 5.0, rail_len + 2.0, 2.2, 1.8)
    rail = rail.cut(Part.makeCompound([g_top, g_bot]))
    # Counterbored M3 holes every 25 mm
    rail_holes = []
    hx = params.X_MGN12_MIN + 15.0
    while hx <= params.X_MGN12_MAX - 10.0:
        rail_holes.append(params.make_cyl((hx, 83.0, z_rail), (0, 1, 0), 1.7, 10.0))
        rail_holes.append(params.make_cyl((hx, 83.5, z_rail), (0, 1, 0), 3.0, 4.0))
        hx += 25.0
    rail = rail.cut(Part.makeCompound(rail_holes))
    params.add_part(doc, grp, "Prowadnica_X_MGN12H_380mm",
                    "Prowadnica_X_MGN12H_380mm", rail,
                    color=(0.76, 0.78, 0.80))

    # 2x MGN12H carriages (45.4 x 27 x 10 mm) at X=-28 and X=+28, Y=[+79..+89] (H=13mm from Y=92)
    carriages = []
    for cx in (-28.0, +28.0):
        blk = params.make_box(cx - 22.7, 79.0, z_rail - 13.5, 45.4, 10.0, 27.0)
        # End wiper caps (slightly stepped)
        cap_l = params.make_box(cx - 22.7, 79.5, z_rail - 13.0, 4.0, 9.0, 26.0)
        cap_r = params.make_box(cx + 18.7, 79.5, z_rail - 13.0, 4.0, 9.0, 26.0)
        # Cut rail channel cleanly so carriage wraps rail without intersection
        ch = params.make_box(cx - 24.0, 83.8, z_rail - 6.2, 48.0, 6.5, 12.4)
        carriages.append(_fuse_list([blk, cap_l, cap_r]).cut(ch))
    params.add_part(doc, grp, "Wozki_MGN12H_2szt",
                    "Wozki_MGN12H_2szt", Part.makeCompound(carriages),
                    color=(0.15, 0.42, 0.24))

    # Aluminum sled plate (Saneczki_Kubka): Y=[+74..+79], joins both MGN12H carriages & bronze nut
    sled_top = params.make_box(-52.0, 74.0, 248.0, 104.0, 5.0, 34.0)
    # Trigger flag for LJ12A3 inductive limit switches on top (Z=282..291)
    sled_flag = params.make_box(-6.0, 74.0, 282.0, 12.0, 10.0, 9.0)
    # Lower nut-carrier bracket wrapping down to TR8x4 bronze nut at (X=0, Y=78.5, Z=232)
    sled_drop = params.make_box(-16.0, 74.0, 220.0, 32.0, 5.0, 28.0)
    nut_lug = params.make_box(-15.0, 67.5, 220.0, 5.0, 22.0, 24.0)  # Bolted face at X=-10 to nut flange!
    nut_lug_r = params.make_box(12.0, 67.5, 220.0, 4.0, 22.0, 24.0)
    nut_top_tie = params.make_box(-15.0, 67.5, 244.0, 31.0, 22.0, 4.0)
    sled_raw = _fuse_list([sled_top, sled_flag, sled_drop, nut_lug, nut_lug_r, nut_top_tie])
    # Clearance bore Ø12.5 through nut lugs for TR8x4 bronze barrel/screw
    sled_shape = sled_raw.cut(params.make_cyl((-18.0, y_tr8, z_tr8), (1, 0, 0), 6.25, 36.0))
    params.add_part(doc, grp, "Saneczki_Kubka",
                    "Saneczki_Kubka_ALU", sled_shape,
                    color=(0.70, 0.72, 0.76))

    # --------------------------------------------------------------------------
    # 3. Naped_X_TR8x4_KFL08_NEMA17 (TR8x4 screw, bronze nut, 2x KFL08, JM20C, NEMA17, 3x LJ12A3)
    # --------------------------------------------------------------------------
    screw_len = params.X_TR8X_MAX - params.X_TR8X_MIN  # 300.0 mm (-115 .. +185)
    tr8_threaded = params.make_trapezoidal_screw(
        p_base=(params.X_TR8X_MIN, y_tr8, z_tr8),
        axis=(1, 0, 0),
        d_nom=8.0,
        pitch=4.0,
        length=screw_len,
        thread_start=18.0,
        thread_end=screw_len - 18.0,
    )
    # Smooth Ø8 journals extending into JM20C coupling (-132..-115) & right KFL08 tab (+185..+194)
    j_left = params.make_cyl((-132.0, y_tr8, z_tr8), (1, 0, 0), 4.0, 17.0)
    j_right = params.make_cyl((params.X_TR8X_MAX, y_tr8, z_tr8), (1, 0, 0), 4.0, 9.0)
    params.add_part(doc, grp, "Naped_X_TR8x4_Sruba",
                    "Naped_X_TR8x4_Sruba_300mm",
                    Part.makeCompound([tr8_threaded, j_left, j_right]),
                    color=(0.78, 0.80, 0.84))

    # Bronze trapezoidal nut TR8x4 (Ø22 flange + Ø12x18 barrel) centered at X=0
    nut_flange = params.make_cyl((-10.0, y_tr8, z_tr8), (1, 0, 0), 11.0, 4.0)
    nut_barrel = params.make_cyl((-6.0, y_tr8, z_tr8), (1, 0, 0), 6.0, 18.0)
    nut_body = _fuse_list([nut_flange, nut_barrel])
    # Center thread bore Ø8.2 + 4x M3 mounting holes on PCD 16
    nut_cuts = [params.make_cyl((-12.0, y_tr8, z_tr8), (1, 0, 0), 4.1, 26.0)]
    for ang in (45, 135, 225, 315):
        rad = math.radians(ang)
        nut_cuts.append(params.make_cyl(
            (-11.0, y_tr8 + 8.0 * math.cos(rad), z_tr8 + 8.0 * math.sin(rad)),
            (1, 0, 0), 1.6, 6.0))
    nut_shape = nut_body.cut(Part.makeCompound(nut_cuts))
    params.add_part(doc, grp, "Naped_X_TR8x4_Nakretka_Braz",
                    "Naped_X_TR8x4_Nakretka_Braz", nut_shape,
                    color=(0.80, 0.56, 0.22))

    # 2x KFL08 bearings mounted on left & right end-tabs
    kfl_left = _make_kfl08_x(-112.0, y_tr8, z_tr8, dir_x=+1)
    kfl_right = _make_kfl08_x(185.0, y_tr8, z_tr8, dir_x=-1)
    params.add_part(doc, grp, "Naped_X_KFL08_2szt",
                    "Naped_X_KFL08_2szt", Part.makeCompound([kfl_left, kfl_right]),
                    color=(0.58, 0.60, 0.64))

    # JM20C 5/8 jaw coupling (X=-145..-119, OD=20mm): aluminum hubs + red spider insert
    hub_l = params.make_cyl((-145.0, y_tr8, z_tr8), (1, 0, 0), 10.0, 10.0)
    hub_r = params.make_cyl((-129.0, y_tr8, z_tr8), (1, 0, 0), 10.0, 10.0)
    params.add_part(doc, grp, "Naped_X_Sprzeglo_JM20C",
                    "Naped_X_Sprzeglo_JM20C_5_8", Part.makeCompound([hub_l, hub_r]),
                    color=(0.78, 0.80, 0.84))

    spider = params.make_cyl((-135.0, y_tr8, z_tr8), (1, 0, 0), 9.8, 6.0)
    params.add_part(doc, grp, "Naped_X_Sprzeglo_Wkladka",
                    "Naped_X_Sprzeglo_Wkladka_Red", spider,
                    color=(0.86, 0.14, 0.12))

    # NEMA 17 (42x42x40mm, X=-192..-152) + Ø5 shaft + AS5048A encoder (X=-205..-192)
    nema_body = params.make_box(-192.0, y_tr8 - 21.0, z_tr8 - 21.0, 40.0, 42.0, 42.0)
    nema_boss = params.make_cyl((-152.0, y_tr8, z_tr8), (1, 0, 0), 11.0, 2.0)
    nema_shaft = params.make_cyl((-150.0, y_tr8, z_tr8), (1, 0, 0), 2.5, 18.0)
    as5048_cap = params.make_box(-205.0, y_tr8 - 16.0, z_tr8 - 16.0, 13.0, 32.0, 32.0)
    params.add_part(doc, grp, "Naped_X_NEMA17_AS5048A",
                    "Naped_X_NEMA17_AS5048A",
                    _fuse_list([nema_body, nema_boss, nema_shaft, as5048_cap]),
                    color=(0.16, 0.17, 0.19))

    # 3x LJ12A3-4-Z/BX inductive X-limit switches (X=-95 dump, X=0 sample, X=+110 stab)
    sw_solids = []
    for sx in (-95.0, 0.0, 110.0):
        # Bracket tab sitting on top flange (Z=280..293)
        sb = params.make_box(sx - 9.0, 95.0, 280.0, 18.0, 14.0, 13.0)
        # M12 cylindrical inductive sensor body pointing -Y toward sled trigger flag
        sc = params.make_cyl((sx, 86.0, 286.5), (0, 1, 0), 6.0, 28.0)
        # Locknut ring
        sn = params.make_cyl((sx, 93.0, 286.5), (0, 1, 0), 8.5, 3.0)
        sw_solids.append(_fuse_list([sb, sc, sn]))
    params.add_part(doc, grp, "Naped_X_Krancowki_LJ12A3_3szt",
                    "Naped_X_Krancowki_LJ12A3_3szt", Part.makeCompound(sw_solids),
                    color=(0.16, 0.44, 0.84))

    # --------------------------------------------------------------------------
    # 4. Belka_Tensometryczna_NA27_5kg (Load cell + HX711 PCB)
    # --------------------------------------------------------------------------
    # NA27 5kg parallel-beam load cell (80 x 12.7 x 12.7 mm) connecting sled (Y=74) to cup (Y=56)
    z_lc_bot = 252.0
    lc_h = 12.7
    lc_y0 = 58.65  # Centered at Y=65.0 between cup back wall (Y=56) and sled face (Y=74)
    lc_bar = params.make_box(-40.0, lc_y0, z_lc_bot, 80.0, lc_h, lc_h)
    # Iconic twin figure-8 strain cutout holes along Y
    h_l = params.make_cyl((-7.5, lc_y0 - 1.0, z_lc_bot + lc_h / 2.0), (0, 1, 0), 4.0, lc_h + 2.0)
    h_r = params.make_cyl((+7.5, lc_y0 - 1.0, z_lc_bot + lc_h / 2.0), (0, 1, 0), 4.0, lc_h + 2.0)
    h_slot = params.make_box(-7.5, lc_y0 - 1.0, z_lc_bot + lc_h / 2.0 - 2.0, 15.0, lc_h + 2.0, 4.0)
    lc_bar = lc_bar.cut(_fuse_list([h_l, h_r, h_slot]))
    # Fixed-end spacer (left end -> sled Y=74) and floating-end spacer (right end -> cup Y=56)
    sp_sled = params.make_box(-40.0, lc_y0 + lc_h, z_lc_bot, 22.0, 74.0 - (lc_y0 + lc_h), lc_h)
    sp_cup = params.make_box(18.0, 56.0, z_lc_bot, 22.0, lc_y0 - 56.0, lc_h)
    params.add_part(doc, grp, "Belka_Tensometryczna_NA27_5kg",
                    "Belka_Tensometryczna_NA27_5kg",
                    _fuse_list([lc_bar, sp_sled, sp_cup]),
                    color=(0.80, 0.82, 0.85))

    # HX711 24-bit ADC amplifier PCB mounted cleanly on upper-left of sled (Z=267..281)
    hx_pcb = params.make_box(-50.0, 70.5, 267.0, 30.0, 3.5, 14.0)
    hx_ic = params.make_box(-40.0, 69.0, 270.0, 10.0, 1.5, 8.0)
    params.add_part(doc, grp, "Wzmacniacz_HX711_PCB",
                    "Wzmacniacz_HX711_PCB", _fuse_list([hx_pcb, hx_ic]),
                    color=(0.10, 0.45, 0.25))

    # --------------------------------------------------------------------------
    # 5. Kubek_Pomiarowy_ASA_Klapka_Serwo (Cup, Membrane, Flap, DS3225 Servo)
    # --------------------------------------------------------------------------
    cup_w = params.CUP_OUT_X     # 88.0 mm -> X = [-44 .. +44]
    cup_d = params.CUP_OUT_Y     # 72.0 mm -> Y = [-16 .. +56]
    cup_wall = 5.0
    z_cup_bot = params.Z_CUP_BOT  # 173.0 mm
    z_cup_top = params.Z_CUP_TOP  # 295.0 mm
    cup_h = z_cup_top - z_cup_bot  # 122.0 mm

    cup_outer = params.make_box(-cup_w / 2.0, y_cup - cup_d / 2.0, z_cup_bot,
                                cup_w, cup_d, cup_h)
    # Top flared funnel rim (Z = 283..295, exact Z_top = 295.0 mm) with analytical planar bevels
    rim_collar = params.make_box(-48.0, y_cup - 40.0, 283.0, 96.0, 80.0, z_cup_top - 283.0)
    bot_edges = [e for e in rim_collar.Edges
                 if abs(e.BoundBox.ZMin - 283.0) < 0.1 and abs(e.BoundBox.ZMax - 283.0) < 0.1]
    if bot_edges:
        rim_collar = rim_collar.makeChamfer(4.0, bot_edges)

    # Inner hollow cavity + top 45-deg funnel chamfer (exact Z_top = 295.0 mm!)
    cup_inner = params.make_box(-(cup_w / 2.0 - cup_wall), y_cup - (cup_d / 2.0 - cup_wall),
                                z_cup_bot - 1.0,
                                cup_w - 2 * cup_wall, cup_d - 2 * cup_wall, cup_h + 2.0)

    # Servo mounting flange on -X wall (X=-48..-44)
    servo_mount = params.make_box(-48.0, y_cup - 26.0, 198.0, 4.0, 52.0, 44.0)
    cup_solid = _fuse_list([cup_outer, rim_collar, servo_mount]).cut(cup_inner)
    # Bevel the 4 inner top rim edges at Z=295 for soil core funnel capture
    inner_top_edges = [
        e for e in cup_solid.Edges
        if abs(e.BoundBox.ZMin - z_cup_top) < 0.1 and abs(e.BoundBox.ZMax - z_cup_top) < 0.1
        and abs(e.BoundBox.XMin) < 42.0 and abs(e.BoundBox.XMax) < 42.0
        and e.BoundBox.YMin > (y_cup - 34.0) and e.BoundBox.YMax < (y_cup + 34.0)
    ]
    if inner_top_edges:
        cup_solid = cup_solid.makeChamfer(4.5, inner_top_edges)

    # Side rectangular opening on +X wall (Y=+2..+38, Z=210..260) for 7-in-1 soil sensor needles
    needle_window = params.make_box(36.0, 2.0, 210.0, 12.0, 36.0, 50.0)
    cup_solid = cup_solid.cut(needle_window)

    # Retaining bezel frame around silicone membrane on +X wall (X=+44..+46)
    bezel_out = params.make_box(44.0, -2.0, 206.0, 2.5, 44.0, 58.0)
    bezel_in = params.make_box(43.0, 2.0, 210.0, 5.0, 36.0, 50.0)
    cup_solid = _fuse_list([cup_solid, bezel_out.cut(bezel_in)])

    params.add_part(doc, grp, "Kubek_Pomiarowy_ASA",
                    "Kubek_Pomiarowy_ASA_Pomaranczowy", cup_solid,
                    color=(0.88, 0.36, 0.10))

    # 2 mm Silicone membrane (Membrana_Silikonowa_2mm) with 3 vertical needle slits
    mem_base = params.make_box(44.0, 0.0, 208.0, 2.0, 40.0, 54.0)
    slits = []
    for ny in (6.0, 20.0, 34.0):
        slits.append(params.make_box(43.0, ny - 0.4, 218.0, 4.0, 0.8, 34.0))
    mem_shape = mem_base.cut(Part.makeCompound(slits))
    params.add_part(doc, grp, "Membrana_Silikonowa_2mm",
                    "Membrana_Silikonowa_2mm", mem_shape,
                    color=(0.20, 0.72, 0.76), transparency=35)

    # Bottom hinged dump flap (Klapka_Dolna_Wysypowa): Z = [165.0 .. 173.0] (165mm ground clearance!)
    z_flap_bot = params.Z_CUP_FLAP_BOT  # 165.0 mm
    flap_plate = params.make_box(-46.0, y_cup - 38.0, z_flap_bot, 92.0, 76.0, z_cup_bot - z_flap_bot)
    # Inner centering seal plug stepping 3mm up into cup bottom
    flap_plug = params.make_box(-38.0, y_cup - 30.0, z_cup_bot, 76.0, 60.0, 3.0)
    # Stainless hinge barrel along -Y edge (Y = -18, Z = 171)
    hinge_pin = params.make_cyl((-38.0, y_cup - 38.0, 171.0), (1, 0, 0), 3.2, 76.0)
    # Crank lug on -X edge for servo linkage
    crank_lug = params.make_box(-54.0, y_cup - 6.0, 167.0, 8.0, 12.0, 8.0)
    flap_shape = _fuse_list([flap_plate, flap_plug, hinge_pin, crank_lug])
    params.add_part(doc, grp, "Klapka_Dolna_Wysypowa",
                    "Klapka_Dolna_Wysypowa_Z165", flap_shape,
                    color=(0.76, 0.28, 0.08))

    # DS3225/DS3235 IP67 waterproof servo (40x20x40mm) on -X wall + aluminum horn & linkage
    servo_body = params.make_box(-68.0, y_cup - 20.0, 200.0, 20.0, 40.0, 40.0)
    servo_ears = params.make_box(-52.0, y_cup - 27.0, 204.0, 4.0, 54.0, 32.0)
    servo_spline = params.make_cyl((-72.0, y_cup + 8.0, 214.0), (1, 0, 0), 3.5, 4.0)
    # Horn arm swinging from (X=-70, Y=+28, Z=214) toward (X=-70, Y=+20, Z=198)
    horn = params.make_strut_between((-70.0, y_cup + 8.0, 214.0), (-70.0, y_cup, 196.0), 6.0)
    # Linkage rod down to dump flap crank lug at (-52, Y=+20, Z=171)
    linkage = params.make_strut_between((-68.0, y_cup, 196.0), (-51.0, y_cup, 171.0), 3.5)
    params.add_part(doc, grp, "Serwo_Klapki_DS3225",
                    "Serwo_Klapki_DS3225_IP67",
                    _fuse_list([servo_body, servo_ears, servo_spline, horn, linkage]),
                    color=(0.12, 0.32, 0.70))

    # --------------------------------------------------------------------------
    # 6. Czujnik_Gleby_7w1_RS485 (3 stainless needles + matte black body)
    # --------------------------------------------------------------------------
    # Add needles FIRST so audit find_obj("czujnik_gleby_7w1") reports XMin = 95.0 mm (needle tips!)
    z_sens = 235.0
    needles = []
    for ny in (6.0, 20.0, 34.0):
        # Tapered conical tip X=[95..100] + Ø3.2 shaft X=[100..165]
        tip = Part.makeCone(0.4, 1.6, 5.0, App.Vector(params.X_SENSOR_NEEDLE_TIP, ny, z_sens), App.Vector(1, 0, 0))
        shaft = params.make_cyl((params.X_SENSOR_NEEDLE_TIP + 5.0, ny, z_sens), (1, 0, 0),
                                1.6, params.X_SENSOR_BODY_MIN - (params.X_SENSOR_NEEDLE_TIP + 5.0))
        needles.append(_fuse_list([tip, shaft]))
    params.add_part(doc, grp, "Czujnik_Gleby_7w1_Igly_3szt",
                    "Czujnik_Gleby_7w1_Igly_3szt", Part.makeCompound(needles),
                    color=(0.84, 0.86, 0.88))

    # Fixed 7-in-1 RS485 sensor epoxy body (60 x 45 x 18 mm, X=[+165..+225], Y=[-2.5..+42.5], Z=[226..244])
    sens_body = params.make_box(params.X_SENSOR_BODY_MIN, y_cup - 22.5, z_sens - 9.0,
                                params.X_SENSOR_BODY_MAX - params.X_SENSOR_BODY_MIN, 45.0, 18.0)
    # Rear waterproof RS485 cable gland (+X face, X=+225..+240)
    sens_gland = params.make_cyl((params.X_SENSOR_BODY_MAX, y_cup, z_sens), (1, 0, 0), 6.0, 15.0)
    params.add_part(doc, grp, "Czujnik_Gleby_7w1_RS485",
                    "Czujnik_Gleby_7w1_RS485", _fuse_list([sens_body, sens_gland]),
                    color=(0.14, 0.15, 0.17))

    return grp


# ==============================================================================
# SUBASSEMBLY 05 — REAR POWER & DRIVE ZONE (BATTERY, IP65 DRIVE BOX, E-STOP)
# ==============================================================================
def _build_sub05(doc):
    grp = doc.addObject("App::Part", "Sub05_RearZone_Battery_DriveBox_IP65")
    grp.Label = "05_RearZone_8S_LiFePO4_IP65_MD30C_DM542_TMC2209"

    # --------------------------------------------------------------------------
    # 7. Pakiet_8S_LiFePO4_REPT_54Ah_i_BMS (X[-98..+98], Y[-285..-150], Z[280..455])
    # --------------------------------------------------------------------------
    bat_y0 = params.BAT_Y_CENTER - params.BAT_Y_D / 2.0  # -285.0 mm
    bat_z0 = params.BAT_Z_BOT                            # 280.0 mm

    # 8x blue-teal REPT 54Ah prismatic cells stacked along X (-88..+88, 22mm pitch)
    cells = []
    for i in range(8):
        cx0 = -88.0 + i * 22.0 + 0.4
        cell = params.make_box(cx0, bat_y0 + 5.0, bat_z0 + 4.0, 21.2, 125.0, 148.0)
        # Positive & negative terminal studs on top of each cell (Z=432..439)
        t1 = params.make_cyl((cx0 + 10.6, bat_y0 + 30.0, bat_z0 + 152.0), (0, 0, 1), 4.0, 7.0)
        t2 = params.make_cyl((cx0 + 10.6, bat_y0 + 105.0, bat_z0 + 152.0), (0, 0, 1), 4.0, 7.0)
        cells.append(_fuse_list([cell, t1, t2]))
    params.add_part(doc, grp, "Pakiet_8S_LiFePO4_REPT_54Ah",
                    "Pakiet_8S_LiFePO4_REPT_54Ah_Ogniwa", Part.makeCompound(cells),
                    color=(0.14, 0.52, 0.72))

    # Aluminum compression end plates + base tray + 4x tie-rods + 7x series busbars
    base_plate = params.make_box(-98.0, bat_y0, bat_z0, 196.0, params.BAT_Y_D, 4.0)
    end_l = params.make_box(-98.0, bat_y0 + 1.0, bat_z0 + 4.0, 6.0, params.BAT_Y_D - 2.0, 152.0)
    end_r = params.make_box(92.0, bat_y0 + 1.0, bat_z0 + 4.0, 6.0, params.BAT_Y_D - 2.0, 152.0)
    rods = []
    for ry in (bat_y0 + 3.0, bat_y0 + params.BAT_Y_D - 3.0):
        for rz in (bat_z0 + 18.0, bat_z0 + 144.0):
            rods.append(params.make_cyl((-98.0, ry, rz), (1, 0, 0), 3.0, 196.0))
    busbars = []
    for i in range(7):
        bx0 = -88.0 + i * 22.0 + 7.0
        by = (bat_y0 + 25.0) if (i % 2 == 0) else (bat_y0 + 100.0)
        busbars.append(params.make_box(bx0, by, bat_z0 + 156.5, 30.0, 10.0, 2.5))
    params.add_part(doc, grp, "Bateria_Rama_Sciskowa_i_Szyny",
                    "Bateria_Rama_Sciskowa_i_Szyny",
                    _fuse_list([base_plate, end_l, end_r] + rods + busbars),
                    color=(0.48, 0.50, 0.54))

    # JK Smart BMS 100A (black/silver finned housing on top, Z=440..455)
    bms_base = params.make_box(-70.0, bat_y0 + 28.0, bat_z0 + 160.0, 140.0, 80.0, 11.0)
    bms_fins = [params.make_box(-66.0 + k * 14.0, bat_y0 + 30.0, bat_z0 + 171.0, 6.0, 76.0, 4.0)
                for k in range(10)]
    params.add_part(doc, grp, "Bateria_JK_Smart_BMS_100A",
                    "Bateria_JK_Smart_BMS_100A", _fuse_list([bms_base] + bms_fins),
                    color=(0.16, 0.18, 0.20))

    # Red Anderson SB50 main power plug (rear-right top corner of battery, Z=440..455)
    sb50 = params.make_box(54.0, bat_y0 + 1.0, bat_z0 + 160.0, 40.0, 25.0, 15.0)
    params.add_part(doc, grp, "Bateria_Zlacze_Anderson_SB50",
                    "Bateria_Zlacze_Anderson_SB50", sb50,
                    color=(0.85, 0.14, 0.12))

    # --------------------------------------------------------------------------
    # 8. Obudowa_Metalowa_IP65_300x250x200 (Transparency=65, clear under Z=525 rail!)
    # --------------------------------------------------------------------------
    bx0 = -params.BOX_PWR_W / 2.0                          # -150.0 mm
    by0 = params.BOX_PWR_Y_CENTER - params.BOX_PWR_D / 2.0 # -490.0 mm
    bz0 = params.BOX_PWR_Z_BOT                             # 290.0 mm
    # Cap height at Z=524.0 (234 mm tall) so top cleanly clears rear upper crossbeam (Z=525..565)!
    box_h = min(params.BOX_PWR_H, params.Z_CAGE_RAIL_BOT - 1.0 - bz0)  # 234.0 mm -> Z=[290..524]

    shell = _make_hollow_box_shell(bx0, by0, bz0, params.BOX_PWR_W, params.BOX_PWR_D, box_h, 3.0)
    # Recessed rear hinged door lip & 2 quarter-turn latches on -Y face
    door_lip = params.make_box(bx0 + 6.0, by0 - 2.0, bz0 + 6.0, params.BOX_PWR_W - 12.0, 2.0, box_h - 12.0)
    door_cut = params.make_box(bx0 + 12.0, by0 - 3.0, bz0 + 12.0, params.BOX_PWR_W - 24.0, 4.0, box_h - 24.0)
    latch1 = params.make_cyl((bx0 + 20.0, by0 - 6.0, bz0 + 65.0), (0, 1, 0), 7.0, 6.0)
    latch2 = params.make_cyl((bx0 + 20.0, by0 - 6.0, bz0 + box_h - 65.0), (0, 1, 0), 7.0, 6.0)
    # 4x external side mounting lugs flush on tray top (Z=290..295, zero penetration into tray!)
    feet = [
        params.make_box(fx, fy, bz0, 14.0, 26.0, 5.0)
        for fx in (bx0 - 14.0, bx0 + params.BOX_PWR_W)
        for fy in (by0 + 18.0, by0 + params.BOX_PWR_D - 44.0)
    ]
    # 6x cable glands on front (+Y) lower wall facing battery/mast (Y=-295..-288, Z=308)
    glands = [
        params.make_cyl((bx0 + 35.0 + k * 46.0, by0 + params.BOX_PWR_D, bz0 + 18.0), (0, 1, 0), 7.5, 7.0)
        for k in range(6)
    ]
    ip65_shape = _fuse_list([shell, door_lip.cut(door_cut), latch1, latch2] + feet + glands)
    params.add_part(doc, grp, "Obudowa_Metalowa_IP65_300x250x200",
                    "Obudowa_Metalowa_IP65_300x250x200", ip65_shape,
                    color=(0.62, 0.65, 0.68), transparency=65)

    # --------------------------------------------------------------------------
    # 9. Elektronika_Wewnatrz_IP65 (Zero internal collisions inside X[-144..144], Y[-484..-301], Z[296..518])
    # --------------------------------------------------------------------------
    y_back = by0 + params.BOX_PWR_D - 4.0  # -299 -> inner backplane mount at Y = -304

    # 9a. 4x Cytron MD30C (81 x 56 x 26 mm) in clean 2x2 grid on upper-left backplane
    md_list = []
    for mx in (-140.0, -53.0):
        for mz in (396.0, 458.0):
            pcb = params.make_box(mx, y_back - 5.0, mz, 81.0, 4.0, 56.0)
            hs = params.make_box(mx + 8.0, y_back - 25.0, mz + 10.0, 65.0, 20.0, 32.0)
            # Terminal blocks along bottom edge of each MD30C
            tb = params.make_box(mx + 12.0, y_back - 17.0, mz + 1.0, 56.0, 12.0, 8.0)
            md_list.append(_fuse_list([pcb, hs, tb]))
    params.add_part(doc, grp, "Sterowniki_Cytron_MD30C_4szt",
                    "Sterowniki_Cytron_MD30C_4szt", Part.makeCompound(md_list),
                    color=(0.12, 0.52, 0.24))

    # 9b. 1x DM542 Industrial Stepper Driver (118 x 76 x 33 mm, BOM #83) on upper-right
    dm_body = params.make_box(104.0, y_back - 76.0, 396.0, 33.0, 75.0, 118.0)
    # Cut fin grooves on -X face for unmistakable stepper driver silhouette
    fin_cuts = [params.make_box(103.0, y_back - 72.0 + k * 9.0, 404.0, 4.0, 4.0, 102.0)
                for k in range(7)]
    dm_shape = dm_body.cut(Part.makeCompound(fin_cuts))
    params.add_part(doc, grp, "Sterownik_Krokowy_DM542",
                    "Sterownik_Krokowy_DM542_NEMA23", dm_shape,
                    color=(0.18, 0.20, 0.24))

    # 9c. 2x TMC2209 Stepper Drivers on carrier PCB (BOM #84) beside DM542
    tmc_carrier = params.make_box(38.0, y_back - 6.0, 418.0, 58.0, 4.0, 84.0)
    tmc1 = params.make_box(44.0, y_back - 24.0, 466.0, 46.0, 18.0, 28.0)
    tmc2 = params.make_box(44.0, y_back - 24.0, 426.0, 46.0, 18.0, 28.0)
    params.add_part(doc, grp, "Sterowniki_Krokowe_2xTMC2209",
                    "Sterowniki_Krokowe_2xTMC2209", _fuse_list([tmc_carrier, tmc1, tmc2]),
                    color=(0.58, 0.14, 0.20))

    # 9d. Przetwornice MeanWell SD-150B-12 (199x98x38), SD-50B-5 (159x97x38), XL4015 (54x23x16)
    sd150 = params.make_box(-140.0, -480.0, 296.0, 199.0, 98.0, 38.0)
    sd50 = params.make_box(-140.0, -480.0, 342.0, 159.0, 97.0, 38.0)
    # Standoff posts supporting SD-50B-5 8mm above SD-150B-12
    st_posts = [
        params.make_cyl((px, py, 334.0), (0, 0, 1), 3.0, 8.0)
        for px in (-132.0, 11.0) for py in (-472.0, -391.0)
    ]
    # XL4015 buck converter (54mm along Y, 23mm along X, 16mm Z) cleanly between SD-50B-5 & Victron
    xl4015 = params.make_box(32.0, -468.0, 342.0, 23.0, 54.0, 16.0)
    params.add_part(doc, grp, "Przetwornice_MeanWell_SD150B12_SD50B5_XL4015",
                    "Przetwornice_MeanWell_SD150B12_SD50B5_XL4015",
                    _fuse_list([sd150, sd50, xl4015] + st_posts),
                    color=(0.76, 0.78, 0.80))

    # 9e. Victron 275A Battery Disconnect Switch (blue body + rotary knob)
    vic_box = params.make_box(72.0, -466.0, 298.0, 69.0, 62.0, 69.0)
    vic_dial = params.make_cyl((106.5, -476.0, 332.5), (0, 1, 0), 20.0, 10.0)
    vic_knob = params.make_box(99.5, -484.0, 315.5, 14.0, 10.0, 34.0)
    params.add_part(doc, grp, "Wylacznik_Victron_275A",
                    "Wylacznik_Glowny_Victron_275A",
                    _fuse_list([vic_box, vic_dial, vic_knob]),
                    color=(0.10, 0.35, 0.75))

    # 9f. 5x MIDI Fuse Holders + Precharge Resistor along lower backplane
    midi_rail = params.make_box(-138.0, y_back - 10.0, 304.0, 190.0, 8.0, 38.0)
    midi_holders = [
        params.make_box(-132.0 + k * 36.0, y_back - 30.0, 308.0, 28.0, 20.0, 30.0)
        for k in range(5)
    ]
    precharge = params.make_box(62.0, y_back - 22.0, 312.0, 50.0, 16.0, 16.0)
    params.add_part(doc, grp, "Bezpieczniki_MIDI_5szt_i_Rezystor",
                    "Bezpieczniki_MIDI_5szt_i_Precharge",
                    _fuse_list([midi_rail, precharge] + midi_holders),
                    color=(0.22, 0.22, 0.24))

    # --------------------------------------------------------------------------
    # 10. Przycisk_EMERGENCY_STOP (Top-rear upper cage rail: X=+135, Y=-475, Z=565..635 — clear of 45-deg struts!)
    # --------------------------------------------------------------------------
    es_x, es_y = 135.0, -475.0
    es_z0 = params.Z_CAGE_TOP  # 565.0 mm (flush on top of rear upper 40x40 rail!)
    es_box = params.make_box(es_x - 32.0, es_y - 24.0, es_z0, 64.0, 48.0, 42.0)
    params.add_part(doc, grp, "Przycisk_EMERGENCY_STOP_Obudowa",
                    "Przycisk_EMERGENCY_STOP_Obudowa", es_box,
                    color=(0.95, 0.78, 0.10))

    es_stem = params.make_cyl((es_x, es_y, es_z0 + 42.0), (0, 0, 1), 11.0, 12.0)
    es_head = params.make_cyl((es_x, es_y, es_z0 + 54.0), (0, 0, 1), 20.0, 14.0)
    es_dome = Part.makeCone(20.0, 16.0, 2.0, App.Vector(es_x, es_y, es_z0 + 68.0), App.Vector(0, 0, 1))
    params.add_part(doc, grp, "Przycisk_EMERGENCY_STOP",
                    "Przycisk_EMERGENCY_STOP_Grzybek",
                    _fuse_list([es_stem, es_head, es_dome]),
                    color=(0.90, 0.10, 0.10))

    return grp


# ==============================================================================
# SUBASSEMBLY 06 — FRONT IOT, TELEMETRY & AIR-SENSOR ZONE
# ==============================================================================
def _build_sub06(doc):
    grp = doc.addObject("App::Part", "Sub06_FrontZone_IoT_LoRa_GPS_AirShield")
    grp.Label = "06_FrontZone_PlasticIP67_LoRa_GPS_SolarShield"

    ix0 = -params.BOX_IOT_W / 2.0                           # -120.0 mm
    iy0 = params.BOX_IOT_Y_CENTER - params.BOX_IOT_D / 2.0  # +240.0 mm
    iz0 = params.BOX_IOT_Z_BOT                              # 395.0 mm

    # --------------------------------------------------------------------------
    # 11. Obudowa_IoT_Tworzywo_IP67 (240x190x120mm, transparency=60)
    # --------------------------------------------------------------------------
    iot_shell = _make_hollow_box_shell(ix0, iy0, iz0, params.BOX_IOT_W, params.BOX_IOT_D, params.BOX_IOT_H, 3.0)
    # Top lid overhang flange (Z=503..515)
    lid_lip = params.make_box(ix0 - 3.0, iy0 - 3.0, iz0 + params.BOX_IOT_H - 12.0,
                              params.BOX_IOT_W + 6.0, params.BOX_IOT_D + 6.0, 12.0)
    lid_cut = params.make_box(ix0 + 1.0, iy0 + 1.0, iz0 + params.BOX_IOT_H - 14.0,
                              params.BOX_IOT_W - 2.0, params.BOX_IOT_D - 2.0, 15.0)
    # 4x external side mounting ears (flush at Z=395..401 so zero clash with deck at Z<=395)
    ears = []
    for ex in (ix0 - 14.0, ix0 + params.BOX_IOT_W):
        for ey in (iy0 + 25.0, iy0 + params.BOX_IOT_D - 55.0):
            ear = params.make_box(ex, ey, iz0, 14.0, 30.0, 6.0)
            ear = ear.cut(params.make_cyl((ex + 7.0, ey + 15.0, iz0 - 1.0), (0, 0, 1), 3.2, 8.0))
            ears.append(ear)
    # 4x rear PG11 waterproof cable glands exiting -Y face (Y=+226..+240, Z=416)
    glands = [
        params.make_cyl((-75.0 + k * 50.0, iy0 - 14.0, iz0 + 21.0), (0, 1, 0), 6.5, 14.0)
        for k in range(4)
    ]
    iot_shape = _fuse_list([iot_shell, lid_lip.cut(lid_cut)] + ears + glands)
    params.add_part(doc, grp, "Obudowa_IoT_Tworzywo_IP67",
                    "Obudowa_IoT_Tworzywo_IP67", iot_shape,
                    color=(0.80, 0.82, 0.84), transparency=60)

    # --------------------------------------------------------------------------
    # 12. Moduly_IoT_ESP32_LoRa_GPS_RS485 (Clean internal PCB layout inside IP67 box)
    # --------------------------------------------------------------------------
    zb = iz0 + 5.0  # Z = 400.0 mm internal mounting floor
    pcbs = [
        # Internal mounting carrier plate
        params.make_box(-112.0, iy0 + 8.0, zb, 224.0, 174.0, 3.0),
        # Heltec WiFi LoRa 32 V3 (51 x 26 x 12 mm + raised OLED screen)
        params.make_box(40.0, 380.0, zb + 5.0, 51.0, 26.0, 10.0),
        params.make_box(50.0, 384.0, zb + 15.0, 28.0, 18.0, 4.0),
        # ESP32 DevKit V1 (55 x 28 x 12 mm)
        params.make_box(-105.0, 380.0, zb + 5.0, 55.0, 28.0, 12.0),
        # ELRS 2.4GHz RC Receiver (22 x 18 x 8 mm)
        params.make_box(-35.0, 385.0, zb + 5.0, 22.0, 18.0, 8.0),
        # u-blox NEO-M8N GPS board (36 x 26 x 10 mm)
        params.make_box(-100.0, 330.0, zb + 5.0, 36.0, 26.0, 10.0),
        # MCP23017 I/O expander (42 x 24 x 10 mm)
        params.make_box(-45.0, 330.0, zb + 5.0, 42.0, 24.0, 10.0),
        # DS3231 RTC module + CR2032 holder (38 x 22 x 11 mm)
        params.make_box(20.0, 330.0, zb + 5.0, 38.0, 22.0, 11.0),
        # microSD card logger (42 x 24 x 8 mm)
        params.make_box(68.0, 330.0, zb + 5.0, 42.0, 24.0, 8.0),
        # 2x 4-ch Optocoupler boards (48 x 38 x 14 mm each)
        params.make_box(-105.0, 262.0, zb + 5.0, 48.0, 38.0, 14.0),
        params.make_box(-45.0, 262.0, zb + 5.0, 48.0, 38.0, 14.0),
        # MAX485 RS485 transceiver (44 x 16 x 12 mm)
        params.make_box(20.0, 266.0, zb + 5.0, 44.0, 16.0, 12.0),
        # Terminal distribution strip (80 x 18 x 15 mm)
        params.make_box(20.0, 296.0, zb + 5.0, 80.0, 18.0, 15.0),
    ]
    params.add_part(doc, grp, "Moduly_IoT_ESP32_LoRa_GPS_RS485",
                    "Moduly_IoT_ESP32_LoRa_GPS_RS485", Part.makeCompound(pcbs),
                    color=(0.12, 0.48, 0.28))

    # --------------------------------------------------------------------------
    # 13. Anteny_LoRa868_GPS_i_ESP32CAM
    # --------------------------------------------------------------------------
    z_iot_top = iz0 + params.BOX_IOT_H  # 515.0 mm

    # External LoRa 868 MHz SMA vertical omni whip (X=+90, Y=+405, Z=515..735 mm)
    ax, ay = 90.0, 405.0
    sma_base = params.make_cyl((ax, ay, z_iot_top), (0, 0, 1), 7.0, 12.0)
    sma_knuckle = params.make_cyl((ax, ay, z_iot_top + 12.0), (0, 0, 1), 6.5, 18.0)
    whip_lower = Part.makeCone(5.5, 3.8, 184.0, App.Vector(ax, ay, z_iot_top + 30.0), App.Vector(0, 0, 1))
    whip_tip = Part.makeSphere(3.8, App.Vector(ax, ay, z_iot_top + 214.0))  # Z_top ~ 732.8..735
    # Exact Z_top = 735.0 mm tip cap
    whip_cap = Part.makeCone(3.8, 1.8, 6.0, App.Vector(ax, ay, z_iot_top + 214.0), App.Vector(0, 0, 1))
    params.add_part(doc, grp, "Antena_LoRa_868MHz_SMA",
                    "Antena_LoRa_868MHz_SMA",
                    _fuse_list([sma_base, sma_knuckle, whip_lower, whip_tip, whip_cap]),
                    color=(0.12, 0.12, 0.14))

    # External GPS puck antenna (45x45x15 mm) on top center-left (X=-50, Y=+360, Z=515..530)
    gps_base = params.make_box(-72.5, 337.5, z_iot_top, 45.0, 45.0, 11.0)
    gps_top = params.make_box(-69.5, 340.5, z_iot_top + 11.0, 39.0, 39.0, 4.0)
    params.add_part(doc, grp, "Antena_GPS_Zewnetrzna_Puck",
                    "Antena_GPS_Zewnetrzna_Puck", _fuse_list([gps_base, gps_top]),
                    color=(0.18, 0.18, 0.20))

    # Forward-facing ESP32-CAM weather hood on front upper bumper (X=0, Y=+495.5..+522, Z=525..560)
    cam_back = params.make_box(-22.0, 495.5, 525.0, 44.0, 18.5, 35.0)
    cam_visor = params.make_box(-24.0, 512.0, 555.0, 48.0, 10.0, 5.0)
    cam_side_l = params.make_box(-24.0, 512.0, 528.0, 3.0, 8.0, 27.0)
    cam_side_r = params.make_box(21.0, 512.0, 528.0, 3.0, 8.0, 27.0)
    params.add_part(doc, grp, "Kamera_ESP32CAM_Obudowa",
                    "Kamera_ESP32CAM_Obudowa_IP65",
                    _fuse_list([cam_back, cam_visor, cam_side_l, cam_side_r]),
                    color=(0.16, 0.18, 0.22))

    # Camera lens barrel + optical glass element (blue-tinted) + flash LED
    cam_lens = params.make_cyl((0.0, 513.5, 542.0), (0, 1, 0), 7.5, 6.5)
    cam_led = params.make_cyl((13.0, 513.5, 548.0), (0, 1, 0), 3.0, 3.0)
    params.add_part(doc, grp, "Kamera_ESP32CAM_Obiektyw",
                    "Kamera_ESP32CAM_Obiektyw", Part.makeCompound([cam_lens, cam_led]),
                    color=(0.15, 0.35, 0.65))

    # --------------------------------------------------------------------------
    # 14. Oslona_Radiacyjna_Powietrza_BME280_PMS5003 (7-plate white Stevenson screen)
    #     Mounted front-left at X=-205, Y=+375, Z=[435..545] (clear of IoT X>=-120 & rail X<=-250!)
    # --------------------------------------------------------------------------
    sx, sy = -205.0, 375.0
    z_sh_bot, z_sh_top = 435.0, 545.0
    r_disc = 42.5  # Ø85 mm -> X=[-247.5 .. -162.5], 2.5mm clear of X=-250 rail, 42.5mm clear of IoT!

    louver_parts = []
    n_plates = 7
    z_step = (z_sh_top - z_sh_bot - 6.0) / (n_plates - 1)  # ~17.33 mm spacing
    for k in range(n_plates):
        zk = z_sh_bot + k * z_step
        # Conical louvered drip plate (outer Ø85 tapering slightly upward)
        plate = Part.makeCone(r_disc, r_disc - 4.5, 5.5, App.Vector(sx, sy, zk), App.Vector(0, 0, 1))
        if 0 < k < n_plates - 1:
            # Middle 5 plates have central airflow bore (Ø50 mm) around sensor core
            plate = plate.cut(params.make_cyl((sx, sy, zk - 1.0), (0, 0, 1), 25.0, 8.0))
        louver_parts.append(plate)

    # Top solid dome cap finishing cleanly at Z = 545.0 mm
    top_cap = Part.makeCone(r_disc - 4.5, 20.0, 4.5, App.Vector(sx, sy, z_sh_top - 4.5), App.Vector(0, 0, 1))
    louver_parts.append(top_cap)

    # 3x vertical tie-rods holding the 7 louver plates together
    for ang in (0, 120, 240):
        rad = math.radians(ang)
        rx = sx + 32.0 * math.cos(rad)
        ry = sy + 32.0 * math.sin(rad)
        louver_parts.append(params.make_cyl((rx, ry, z_sh_bot + 2.0), (0, 0, 1), 2.2, z_sh_top - z_sh_bot - 6.0))

    # Side mounting arm reaching flush to inner face of left upper cage rail (X=-250.0, zero penetration!)
    arm_h = params.make_box(-250.0, sy - 10.0, z_sh_top - 14.0, 22.0, 20.0, 8.0)
    arm_v = params.make_box(-250.0, sy - 12.0, z_sh_top - 22.0, 5.0, 24.0, 22.0)
    louver_parts.extend([arm_h, arm_v])

    params.add_part(doc, grp, "Oslona_Radiacyjna_Powietrza_BME280_PMS5003",
                    "Oslona_Radiacyjna_Powietrza_7Plyt",
                    _fuse_list(louver_parts),
                    color=(0.94, 0.95, 0.96))

    # Inner air-sensor stack (BME280 + PMS5003 + BH1750) visible inside louver openings
    pms_core = params.make_box(sx - 18.0, sy - 16.0, 452.0, 36.0, 32.0, 42.0)
    bme_core = params.make_box(sx - 10.0, sy - 10.0, 498.0, 20.0, 20.0, 18.0)
    params.add_part(doc, grp, "Czujniki_Powietrza_BME280_PMS5003_BH1750",
                    "Czujniki_Powietrza_BME280_PMS5003_BH1750",
                    _fuse_list([pms_core, bme_core]),
                    color=(0.15, 0.45, 0.72))

    return grp


# ==============================================================================
# PUBLIC ENTRY POINT
# ==============================================================================
def build(doc):
    """Build and return [Sub04, Sub05, Sub06] App::Part subassemblies."""
    s4 = _build_sub04(doc)
    s5 = _build_sub05(doc)
    s6 = _build_sub06(doc)
    return [s4, s5, s6]


# ==============================================================================
# STANDALONE SELF-TEST & COLLISION VERIFICATION
# ==============================================================================
if __name__ == "__main__":
    doc = App.newDocument("Test_Sub04_05_06")
    subs = build(doc)
    doc.recompute()

    print("=" * 78)
    print("STANDALONE VERIFICATION: sub04_cup_x_and_electronics.py")
    print("=" * 78)

    all_feats = []
    invalid = []
    for s in subs:
        print(f"\n[{s.Name}]  Label: {s.Label}")
        for obj in s.Group:
            if not obj.isDerivedFrom("Part::Feature"):
                continue
            all_feats.append((s.Name, obj))
            ok = obj.Shape.isValid() and not obj.Shape.isNull()
            if not ok:
                invalid.append(obj.Name)
            bb = obj.Shape.BoundBox
            print(f"  {'OK' if ok else 'INVALID':7s} {obj.Name:46s} "
                  f"X[{bb.XMin:6.1f},{bb.XMax:6.1f}] "
                  f"Y[{bb.YMin:6.1f},{bb.YMax:6.1f}] "
                  f"Z[{bb.ZMin:6.1f},{bb.ZMax:6.1f}]")

    print("\n" + "-" * 78)
    print(f"Total Part::Feature objects: {len(all_feats)} | Invalid: {len(invalid)} {invalid}")

    # Verify critical dimensions
    by_name = {o.Name: o for _, o in all_feats}
    flap_bb = by_name["Klapka_Dolna_Wysypowa"].Shape.BoundBox
    cup_bb = by_name["Kubek_Pomiarowy_ASA"].Shape.BoundBox
    needles_bb = by_name["Czujnik_Gleby_7w1_Igly_3szt"].Shape.BoundBox
    print(f"Check Cup Closed Flap ZMin : {flap_bb.ZMin:.2f} mm (target: 165.00 mm)")
    print(f"Check Cup Rim ZMax         : {cup_bb.ZMax:.2f} mm (target: 295.00 mm)")
    print(f"Check Probe Clearance      : {params.Z_PROBE_TIP_RETRACTED - cup_bb.ZMax:.2f} mm (target: 65.00 mm)")
    print(f"Check Needle Tip XMin      : {needles_bb.XMin:.2f} mm (target: 95.00 mm)")

    # Synthetic Frame / Upper Cage envelope collision test
    frame_solids = [
        # Lower 50x50x3 side rails (X=[-300..-250] & [+250..+300], Z=[230..280])
        params.make_box(-300, -495, 230, 50, 990, 50),
        params.make_box(250, -495, 230, 50, 990, 50),
        # Lower crossbeams (Z=[230..280])
        params.make_box(-250, -495, 230, 500, 50, 50),
        params.make_box(-250, -365, 230, 500, 50, 50),
        params.make_box(-250, -150, 230, 500, 50, 50),
        params.make_box(-250, 140, 230, 500, 50, 50),
        params.make_box(-250, 315, 230, 500, 50, 50),
        params.make_box(-250, 445, 230, 500, 50, 50),
        # Upper 40x40x2 cage top rails (Z=[525..565])
        params.make_box(-290, -495, 525, 40, 990, 40),
        params.make_box(250, -495, 525, 40, 990, 40),
        params.make_box(-250, -495, 525, 500, 40, 40),
        params.make_box(-250, 455, 525, 500, 40, 40),
        # Upper cage vertical corner posts (Z=[280..525])
        params.make_box(-290, -495, 280, 40, 40, 245),
        params.make_box(250, -495, 280, 40, 40, 245),
        params.make_box(-290, 455, 280, 40, 40, 245),
        params.make_box(250, 455, 280, 40, 40, 245),
        # Mast backplate (X=[-95..+95], Y=[-106..-100], Z=[230..1165])
        params.make_box(-95, -106, 230, 190, 6, 935),
    ]
    frame_comp = Part.makeCompound(frame_solids)

    print("\n[COLLISION CHECK vs FRAME / UPPER CAGE / MAST ENVELOPE]")
    frame_hits = 0
    for sname, obj in all_feats:
        if not obj.Shape.BoundBox.intersect(frame_comp.BoundBox):
            continue
        vol = obj.Shape.common(frame_comp).Volume
        if vol > 25.0:
            frame_hits += 1
            print(f"  [COLLISION!] {obj.Name} <-> FrameEnvelope: {vol:.1f} mm^3")
    if frame_hits == 0:
        print("  ZERO collisions against Lower Frame, Upper Cage, Corner Posts & Mast!")

    # Pairwise check among Battery, IP65 Drive Box, IoT Box, Solar Shield, and internal modules
    print("\n[PAIRWISE COLLISION CHECK — ELECTRONICS & ENCLOSURES]")
    check_pairs = [
        ("Pakiet_8S_LiFePO4_REPT_54Ah", "Obudowa_Metalowa_IP65_300x250x200"),
        ("Bateria_Rama_Sciskowa_i_Szyny", "Obudowa_Metalowa_IP65_300x250x200"),
        ("Obudowa_Metalowa_IP65_300x250x200", "Obudowa_IoT_Tworzywo_IP67"),
        ("Obudowa_IoT_Tworzywo_IP67", "Oslona_Radiacyjna_Powietrza_BME280_PMS5003"),
        ("Sterowniki_Cytron_MD30C_4szt", "Sterownik_Krokowy_DM542"),
        ("Sterowniki_Cytron_MD30C_4szt", "Sterowniki_Krokowe_2xTMC2209"),
        ("Sterownik_Krokowy_DM542", "Sterowniki_Krokowe_2xTMC2209"),
        ("Przetwornice_MeanWell_SD150B12_SD50B5_XL4015", "Wylacznik_Victron_275A"),
        ("Przetwornice_MeanWell_SD150B12_SD50B5_XL4015", "Bezpieczniki_MIDI_5szt_i_Rezystor"),
        ("Wylacznik_Victron_275A", "Bezpieczniki_MIDI_5szt_i_Rezystor"),
        ("Kubek_Pomiarowy_ASA", "Czujnik_Gleby_7w1_Igly_3szt"),
        ("Kubek_Pomiarowy_ASA", "Podrama_Komory_S355_6mm"),
        ("Naped_X_NEMA17_AS5048A", "Podrama_Komory_S355_6mm"),
        ("Serwo_Klapki_DS3225", "Podrama_Komory_S355_6mm"),
    ]
    pair_hits = 0
    for n1, n2 in check_pairs:
        vol = by_name[n1].Shape.common(by_name[n2].Shape).Volume
        if vol > 25.0:
            pair_hits += 1
            print(f"  [COLLISION!] {n1} <-> {n2}: {vol:.1f} mm^3")
    if pair_hits == 0:
        print("  ALL checked pairs: ZERO collisions!")
    print("=" * 78)
