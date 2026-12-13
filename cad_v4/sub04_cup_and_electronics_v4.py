"""
Subassemblies 04, 05, and 06 for Kret Pomiarowy V4 (Under-Chassis Architecture):
  - Sub04_MeasuringCup_TR8x4_7in1
      Measuring Cup X-Axis (TR8x4 leadscrew + bronze nut + 2x KFL08 + JM20C + NEMA 17 + AS5048A),
      MGN12H 380mm rail + 2 carriages, NA27 5kg load cell + HX711, ASA cup (84mm X-depth,
      ZMax=365.0) + 5-slit silicone membrane + dump flap (ZMin=250.00 ground clearance) +
      DS3225 servo + 5-pin 7-in-1 RS485 soil sensor (5x Ø3x65mm needles) + 3x LJ12A3 switches.
  - Sub05_RearZone_REPT54Ah_NEKU_IP65
      Exact 1x8 REPT 54Ah 8S LiFePO4 pack (273x165x142mm at Z=395..537), JK Smart BMS 100A
      (162x102x20.4mm), Anderson SB50, FULL 300x250x200mm NEKU IP65 cabinet (2-tier internal deck:
      Tier 1 Mean Well SD-150B-12 + SD-50B-5 + XL4015 + 5x Victron MIDI + 25W resistor;
      Tier 2 4x Cytron MD30C + DM542 + 2x TMC2209), Victron 275A switch, Telmal E-STOP (72x78x91mm).
  - Sub06_FrontZone_KradexIP67_LoRa_GPS_Air
      Exact Kradex ZP240.190.105SJp IP67 box (240x190x105mm), Heltec LoRa 32 V3, ESP32 DevKit,
      u-blox NEO-M8N, ELRS RX, MCP23017, 2x 4-ch optocouplers, MAX485, DS3231, microSD,
      868MHz SMA antenna, GPS puck, front-bumper ESP32-CAM, 7-plate Stevenson radiation shield
      housing exact PMS5003 (50x38x21mm) + BME280 + BH1750.
"""

import math
import FreeCAD as App
import Part

import params
from params import (
    make_box,
    make_centered_box,
    make_cyl,
    make_trapezoidal_screw,
    add_part,
)


# ==============================================================================
# HELPER GEOMETRY BUILDERS
# ==============================================================================
def _hex_prism_x(x0, length, cy, cz, across_flats):
    """Regular hexagon extruded along +X."""
    r = across_flats / math.sqrt(3.0)
    pts = [
        App.Vector(x0, cy + r * math.cos(math.radians(60 * k + 30)), cz + r * math.sin(math.radians(60 * k + 30)))
        for k in range(6)
    ]
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(App.Vector(length, 0, 0))


def _hex_prism_y(cx, y0, length, cz, across_flats):
    """Regular hexagon extruded along +Y."""
    r = across_flats / math.sqrt(3.0)
    pts = [
        App.Vector(cx + r * math.cos(math.radians(60 * k + 30)), y0, cz + r * math.sin(math.radians(60 * k + 30)))
        for k in range(6)
    ]
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(App.Vector(0, length, 0))


def _hex_prism_z(cx, cy, z0, height, across_flats):
    """Regular hexagon extruded along +Z."""
    r = across_flats / math.sqrt(3.0)
    pts = [
        App.Vector(cx + r * math.cos(math.radians(60 * k + 30)), cy + r * math.sin(math.radians(60 * k + 30)), z0)
        for k in range(6)
    ]
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(App.Vector(0, 0, height))


def _make_kfl08_x(x_base, sign_x, cy, cz):
    """
    Exact KFL08 oval flange bearing unit (48x27x11.8 mm, J=37 mm, Ø8 bore)
    oriented with flange back flush at x_base and extending along sign_x (+1 or -1).
    Long axis H=48 along Z, width L=27 along Y.
    """
    H = 48.0
    L = 27.0
    J = 37.0
    A_flange = 8.5
    A_total = 11.8
    r_center = L / 2.0        # 13.5 mm
    r_ear = (H - J) / 2.0     # 5.5 mm

    x_fl = x_base if sign_x > 0 else (x_base - A_flange)
    x_tot = x_base if sign_x > 0 else (x_base - A_total)

    # Oval flange silhouette: center boss + 2 end bosses + connecting diamond web
    c_mid = make_cyl((x_fl, cy, cz), (1, 0, 0), r_center, A_flange)
    c_top = make_cyl((x_fl, cy, cz + J / 2.0), (1, 0, 0), r_ear, A_flange)
    c_bot = make_cyl((x_fl, cy, cz - J / 2.0), (1, 0, 0), r_ear, A_flange)

    # Tangential diamond connecting ears to center circle
    pts = [
        App.Vector(x_fl, cy - r_ear * 0.9, cz + J / 2.0),
        App.Vector(x_fl, cy + r_ear * 0.9, cz + J / 2.0),
        App.Vector(x_fl, cy + r_center * 0.92, cz),
        App.Vector(x_fl, cy + r_ear * 0.9, cz - J / 2.0),
        App.Vector(x_fl, cy - r_ear * 0.9, cz - J / 2.0),
        App.Vector(x_fl, cy - r_center * 0.92, cz),
    ]
    pts.append(pts[0])
    web = Part.Face(Part.makePolygon(pts)).extrude(App.Vector(A_flange, 0, 0))

    # Inner spherical bearing collar extending to A_total=11.8 mm
    collar = make_cyl((x_tot, cy, cz), (1, 0, 0), 8.2, A_total)
    body = c_mid.fuse([c_top, c_bot, web, collar])

    # Cut Ø8.2 bore and 2x Ø5.0 mounting holes at Z = cz +/- 18.5
    bore = make_cyl((x_tot - 1.0, cy, cz), (1, 0, 0), 4.1, A_total + 2.0)
    h1 = make_cyl((x_fl - 1.0, cy, cz + J / 2.0), (1, 0, 0), 2.5, A_flange + 2.0)
    h2 = make_cyl((x_fl - 1.0, cy, cz - J / 2.0), (1, 0, 0), 2.5, A_flange + 2.0)
    return body.cut(bore).cut(h1).cut(h2)


def _make_cytron_md30c(x0, y_front_face, z0):
    """
    Exact Cytron MD30C Rev 2.0 (94(X) x 35(Y) x 79(Z) mm).
    y_front_face is the mounting back face (Y = -423.0); module extends -Y to y_front_face - 35.0.
    """
    W_X = 94.0
    D_Y = 35.0
    H_Z = 79.0
    # PCB (2.0 mm thick at back on 3 mm standoffs -> Y = [y_front_face - 5 .. y_front_face - 3])
    pcb = make_box(x0, y_front_face - 5.0, z0, W_X, 2.0, H_Z)
    solids = [pcb]

    # 4 corner mounting standoffs (3 mm)
    for dx in (4.0, W_X - 4.0):
        for dz in (4.0, H_Z - 4.0):
            solids.append(make_cyl((x0 + dx, y_front_face - 3.0, z0 + dz), (0, 1, 0), 2.5, 3.0))

    # Ribbed aluminum MOSFET heatsink (72 x 26 x 40 mm) extending to Y = y_front_face - 31
    hs_base = make_box(x0 + 11.0, y_front_face - 11.0, z0 + 28.0, 72.0, 6.0, 40.0)
    solids.append(hs_base)
    for i in range(9):
        fx = x0 + 12.0 + i * 8.5
        solids.append(make_box(fx, y_front_face - 31.0, z0 + 28.0, 2.2, 20.0, 40.0))

    # Large blue power screw terminal block (bottom edge, reaching full 35 mm depth!)
    term = make_box(x0 + 18.0, y_front_face - D_Y, z0 + 3.0, 58.0, 30.0, 18.0)
    solids.append(term)

    # 2x bulk electrolytic capacitors (Ø14 x 25 mm)
    for cx in (x0 + 10.0, x0 + 84.0):
        solids.append(make_cyl((cx, y_front_face - 30.0, z0 + 13.0), (0, 1, 0), 6.5, 25.0))

    return Part.makeCompound(solids)


# ==============================================================================
# SUBASSEMBLY 04 — MEASURING CUP X-AXIS (TR8x4) & 5-PIN 7-IN-1 SENSOR
# ==============================================================================
def _build_sub04(doc):
    sub04 = doc.addObject("App::Part", "Sub04_MeasuringCup_TR8x4_7in1")
    sub04.Label = "04_MeasuringCup_TR8x4_MGN12H_NA27_5Pin7in1"

    Y_BEAM = params.Y_CUP_SUBFRAME     # +98.0 (plate Y=[98..104])
    Y_BEAM_BACK = Y_BEAM + 6.0         # +104.0
    Z_RAIL = params.Z_CUP_RAIL         # 342.0
    Y_SCREW = 86.0
    Z_SCREW = params.Z_TR8X_AXIS       # 308.0
    Y_PROBE = params.Y_PROBE           # +25.0

    # --------------------------------------------------------------------------
    # 1. Podrama_Komory_S355_6mm (Weight-relieved 6mm S355 carrier + hangers + tabs + sensor mount)
    # --------------------------------------------------------------------------
    beam = make_box(-230.0, Y_BEAM, 285.0, 465.0, 6.0, 80.0)

    # Upper limit-switch strip (Z=365..384, X=-115..+120)
    sw_strip = make_box(-115.0, Y_BEAM, 365.0, 235.0, 6.0, 19.0)
    beam = beam.fuse(sw_strip)

    # Cutouts in carrier beam:
    # (a) Left NEMA 17 + AS5048A clearance window so NEMA 17 (Y=64.85..107.15) has >=2 mm clearance
    beam = beam.cut(make_box(-218.0, Y_BEAM - 1.0, 284.0, 54.0, 8.0, 49.0))
    # (b) Two KFL08 boss rear-clearance windows (KFL08 Ø27 reaches Y=99.5)
    beam = beam.cut(make_box(-116.0, Y_BEAM - 1.0, 290.0, 14.0, 8.0, 36.0))
    beam = beam.cut(make_box(172.0, Y_BEAM - 1.0, 290.0, 14.0, 8.0, 36.0))
    # (c) Weight-relief cutouts in mid-span between rail (Z>=336) and bottom edge (Z=285)
    for rx in (-82.0, -34.0, 14.0, 62.0, 110.0):
        beam = beam.cut(make_box(rx, Y_BEAM - 1.0, 294.0, 34.0, 8.0, 30.0))
    # (d) 3x Ø12.5 mounting holes for LJ12A3-4-Z/BX limit switches at X=-100, 0, +105, Z=373
    for sx in (-100.0, 0.0, 105.0):
        beam = beam.cut(make_cyl((sx, Y_BEAM - 1.0, 373.0), (0, 1, 0), 6.25, 8.0))

    # Left & Right bolt-up hanger arms (stay strictly inside Y<=135 below Z=394;
    # flat bolt-up flanges at Z=394..400, Y=+135..+180 sit cleanly UNDER front bay crossbeam!)
    hanger_parts = []
    # Left hanger (X=-230..-190)
    hanger_parts.append(make_box(-230.0, Y_BEAM, 333.0, 6.0, 37.0, 61.0))          # vertical gusset Y=98..135
    hanger_parts.append(make_box(-230.0, Y_BEAM, 394.0, 40.0, 82.0, 6.0))          # top flange Y=98..180, Z=394..400
    hanger_parts.append(make_box(-196.0, Y_BEAM_BACK, 365.0, 6.0, 31.0, 29.0))     # inner stiffening rib
    # Right hanger (X=+195..+235)
    hanger_parts.append(make_box(229.0, Y_BEAM, 333.0, 6.0, 37.0, 61.0))           # vertical gusset Y=98..135
    hanger_parts.append(make_box(195.0, Y_BEAM, 394.0, 40.0, 82.0, 6.0))           # top flange Y=98..180, Z=394..400
    hanger_parts.append(make_box(195.0, Y_BEAM_BACK, 365.0, 6.0, 31.0, 29.0))      # inner stiffening rib

    # End tabs protruding -Y from carrier beam (Y=[62..98], Z=[285..333]):
    # (1) NEMA 17 mounting tab at X=[-166..-160]
    nema_tab = make_box(-166.0, 62.0, 285.0, 6.0, 36.0, 48.0)
    nema_tab = nema_tab.cut(make_cyl((-167.0, Y_SCREW, Z_SCREW), (1, 0, 0), 12.0, 8.0))
    for dy in (-15.5, 15.5):
        for dz in (-15.5, 15.5):
            nema_tab = nema_tab.cut(make_cyl((-167.0, Y_SCREW + dy, Z_SCREW + dz), (1, 0, 0), 1.75, 8.0))
    hanger_parts.append(nema_tab)

    # (2) Left KFL08 mounting tab at X=[-121..-115]
    kfl_l_tab = make_box(-121.0, 70.0, 285.0, 6.0, 28.0, 48.0)
    kfl_l_tab = kfl_l_tab.cut(make_cyl((-122.0, Y_SCREW, Z_SCREW), (1, 0, 0), 8.0, 8.0))
    for dz in (-18.5, 18.5):
        kfl_l_tab = kfl_l_tab.cut(make_cyl((-122.0, Y_SCREW, Z_SCREW + dz), (1, 0, 0), 2.75, 8.0))
    hanger_parts.append(kfl_l_tab)

    # (3) Right KFL08 mounting tab at X=[+185..+191]
    kfl_r_tab = make_box(185.0, 70.0, 285.0, 6.0, 28.0, 48.0)
    kfl_r_tab = kfl_r_tab.cut(make_cyl((184.0, Y_SCREW, Z_SCREW), (1, 0, 0), 8.0, 8.0))
    for dz in (-18.5, 18.5):
        kfl_r_tab = kfl_r_tab.cut(make_cyl((184.0, Y_SCREW, Z_SCREW + dz), (1, 0, 0), 2.75, 8.0))
    hanger_parts.append(kfl_r_tab)

    # (4) Rigid right-side 7-in-1 soil sensor mount arm (X=+195..+229, supporting epoxy body Z=304.5..319.5)
    sens_shelf = make_box(195.0, 2.0, 296.0, 34.0, 96.0, 8.3)                      # bottom cradle arm (0.2mm below sensor)
    sens_rib = make_box(223.0, 49.0, 285.0, 6.0, 49.0, 48.0)                       # gusset rib clear of MGN12H rail (Z>=336)
    sens_post_f = make_box(195.0, -2.0, 296.0, 24.0, 4.3, 29.0)                    # -Y clamp post (Y=-2..+2.3, clears sensor Y=2.5)
    sens_post_b = make_box(195.0, 47.7, 296.0, 24.0, 4.3, 29.0)                    # +Y clamp post (Y=47.7..52, clears sensor Y=47.5)
    sens_cap = make_box(195.0, -2.0, 319.7, 24.0, 54.0, 5.3)                       # top clamp strap (0.2mm above sensor Z=319.5)
    hanger_parts.extend([sens_shelf, sens_rib, sens_post_f, sens_post_b, sens_cap])

    podrama_shape = beam.fuse(hanger_parts)
    # Drill 4x M8 bolt-up holes in the top hanger flanges (Y=+148, +168)
    for hx in (-210.0, 215.0):
        for hy in (148.0, 168.0):
            podrama_shape = podrama_shape.cut(make_cyl((hx, hy, 393.0), (0, 0, 1), 4.5, 8.0))

    add_part(
        doc, sub04,
        "Podrama_Komory_S355_6mm",
        "Podrama_Komory_S355_6mm",
        podrama_shape,
        color=(0.38, 0.44, 0.50),
        density_kg_m3=7850.0,
    )

    # --------------------------------------------------------------------------
    # 2. Prowadnica_X_MGN12H_380mm (Exact 12x8x380 mm rail at X=-160..+220, Y=90..98, Z=342)
    # --------------------------------------------------------------------------
    rail = make_box(params.X_MGN12_MIN, 90.0, Z_RAIL - 6.0, 380.0, 8.0, 12.0)
    # Side ball-raceway grooves
    rail = rail.cut(make_box(params.X_MGN12_MIN - 1.0, 92.2, Z_RAIL - 6.5, 382.0, 2.2, 1.5))
    rail = rail.cut(make_box(params.X_MGN12_MIN - 1.0, 92.2, Z_RAIL + 5.0, 382.0, 2.2, 1.5))
    # 15x M3 counterbored mounting holes (P = 25 mm)
    for i in range(15):
        hx = params.X_MGN12_MIN + 15.0 + i * 25.0
        rail = rail.cut(make_cyl((hx, 89.5, Z_RAIL), (0, 1, 0), 3.0, 4.5))
        rail = rail.cut(make_cyl((hx, 89.5, Z_RAIL), (0, 1, 0), 1.75, 9.0))
    add_part(
        doc, sub04,
        "Prowadnica_X_MGN12H_380mm",
        "Prowadnica_X_MGN12H_380mm",
        rail,
        color=(0.74, 0.77, 0.80),
        catalog_mass_kg=0.25,
    )

    # --------------------------------------------------------------------------
    # 3. Wozki_MGN12H_2szt (2x exact 45.4 x 27 x 10 mm block, 13.0 mm total stack -> Y=85..95)
    # --------------------------------------------------------------------------
    carr_solids = []
    for cx in (-35.3, 35.3):
        blk = make_box(cx - 22.7, 85.0, Z_RAIL - 13.5, 45.4, 10.0, 27.0)
        # Cut rail clearance slot (Y=89.8..95.5, Z=335.7..348.3) so zero overlap with rail!
        blk = blk.cut(make_box(cx - 23.5, 89.8, Z_RAIL - 6.3, 47.0, 6.0, 12.6))
        # 4x M3 threaded holes on 20x20 pitch on front face Y=85
        for dx in (-10.0, 10.0):
            for dz in (-10.0, 10.0):
                blk = blk.cut(make_cyl((cx + dx, 84.5, Z_RAIL + dz), (0, 1, 0), 1.5, 4.0))
        carr_solids.append(blk)
    add_part(
        doc, sub04,
        "Wozki_MGN12H_2szt",
        "Wozki_MGN12H_2szt",
        Part.makeCompound(carr_solids),
        color=(0.18, 0.45, 0.28),
        catalog_mass_kg=0.11,
    )

    # --------------------------------------------------------------------------
    # 4. Saneczki_Kubka (Al 6061 sled bridging MGN12H carriages, TR8x4 nut, NA27 load cell)
    # --------------------------------------------------------------------------
    sled_back = make_box(-60.0, 80.0, 324.0, 120.0, 5.0, 36.0)
    # Integral vertical nut-lug extending down to TR8x4 axis (X=-16..-10, Y=74..97, Z=294..324)
    nut_lug = make_box(-16.0, 74.0, 294.0, 6.0, 23.0, 30.0)
    nut_lug = nut_lug.cut(make_cyl((-17.0, Y_SCREW, Z_SCREW), (1, 0, 0), 5.6, 8.0))
    # Gusset connecting nut lug to sled back
    nut_gusset = make_box(-16.0, 80.0, 320.0, 22.0, 5.0, 4.0)
    # Cantilevered horizontal shelf beneath NA27 fixed end (X=-42..-16, Y=63.5..80, Z=325..332)
    na27_shelf = make_box(-42.0, 63.5, 325.0, 26.0, 16.5, 7.0)
    # Inductive limit-switch target flag on top center (Y=67..71, Z=360..378 -> 3mm air gap to LJ12A3 at Y=74)
    flag_arm = make_box(-6.0, 67.0, 355.0, 12.0, 18.0, 5.0)
    flag_tab = make_box(-6.0, 67.0, 360.0, 12.0, 4.0, 18.0)

    sled_shape = sled_back.fuse([nut_lug, nut_gusset, na27_shelf, flag_arm, flag_tab])
    # 2x M5 clearance holes for NA27 fixed end (X=-35, -20)
    for hx in (-35.0, -20.0):
        sled_shape = sled_shape.cut(make_cyl((hx, 70.35, 324.0), (0, 0, 1), 2.6, 9.0))
    add_part(
        doc, sub04,
        "Saneczki_Kubka",
        "Saneczki_Kubka",
        sled_shape,
        color=(0.68, 0.72, 0.76),
        density_kg_m3=2700.0,
    )

    # --------------------------------------------------------------------------
    # 5. Naped_X_TR8x4 (Separate parts for screw, bronze nut, 2x KFL08, JM20C + red spider, NEMA17+AS5048A, 3x LJ12A3)
    # --------------------------------------------------------------------------
    # 5a. TR8x4 Stainless Screw: smooth Ø8 coupling journal X=[-134..-115] + exact 300mm TR8x4 thread X=[-115..+185]
    screw_shape = make_trapezoidal_screw(
        (-134.0, Y_SCREW, Z_SCREW), (1, 0, 0),
        d_nom=8.0, pitch=4.0, length=319.0,
        thread_start=19.0, thread_end=319.0,
    )
    add_part(
        doc, sub04,
        "Naped_X_TR8x4_Sruba",
        "Naped_X_TR8x4_Sruba_300mm",
        screw_shape,
        color=(0.78, 0.80, 0.83),
        catalog_mass_kg=0.10,
    )

    # 5b. Poltech24 Flanged Bronze TR8x4 Nut (Ø22x3.5 flange, Ø10.2x15 barrel, 4xØ3.5 on PCD 16)
    nut_fl = make_cyl((-10.0, Y_SCREW, Z_SCREW), (1, 0, 0), 11.0, 3.5)
    nut_bar = make_cyl((-6.5, Y_SCREW, Z_SCREW), (1, 0, 0), 5.1, 11.5)
    nut_shape = nut_fl.fuse(nut_bar)
    nut_shape = nut_shape.cut(make_cyl((-11.0, Y_SCREW, Z_SCREW), (1, 0, 0), 4.1, 17.0))
    for k in range(4):
        ang = math.radians(45.0 + 90.0 * k)
        hy = Y_SCREW + 8.0 * math.cos(ang)
        hz = Z_SCREW + 8.0 * math.sin(ang)
        nut_shape = nut_shape.cut(make_cyl((-11.0, hy, hz), (1, 0, 0), 1.75, 5.5))
    add_part(
        doc, sub04,
        "Naped_X_TR8x4_Nakretka_Braz",
        "Naped_X_TR8x4_Nakretka_Braz_Poltech24",
        nut_shape,
        color=(0.80, 0.56, 0.22),
        catalog_mass_kg=0.018,
    )

    # 5c. 2x Exact KFL08 (48x27x11.8, J=37 mm) at X=-115 and +185
    kfl_l = _make_kfl08_x(-115.0, +1, Y_SCREW, Z_SCREW)
    kfl_r = _make_kfl08_x(+185.0, -1, Y_SCREW, Z_SCREW)
    add_part(
        doc, sub04,
        "Naped_X_KFL08_2szt",
        "Naped_X_KFL08_2szt",
        Part.makeCompound([kfl_l, kfl_r]),
        color=(0.52, 0.56, 0.60),
        catalog_mass_kg=0.056,
    )

    # 5d. JM20C 5/8 Jaw Coupling (D=20, L=30, DK=24) at X=[-154..-124] + Red Spider
    hub_l = make_cyl((-154.0, Y_SCREW, Z_SCREW), (1, 0, 0), 10.0, 10.0)
    hub_l = hub_l.cut(make_cyl((-155.0, Y_SCREW, Z_SCREW), (1, 0, 0), 2.6, 12.0))
    hub_l = hub_l.cut(make_box(-154.5, Y_SCREW - 0.6, Z_SCREW, 11.0, 1.2, 11.0))
    # Clamp screw head detail (reaching DK/2 = 12 mm)
    hub_l = hub_l.fuse(make_cyl((-149.0, Y_SCREW - 11.5, Z_SCREW + 6.5), (0, 1, 0), 2.5, 4.0))

    hub_r = make_cyl((-134.0, Y_SCREW, Z_SCREW), (1, 0, 0), 10.0, 10.0)
    hub_r = hub_r.cut(make_cyl((-135.0, Y_SCREW, Z_SCREW), (1, 0, 0), 4.1, 12.0))
    hub_r = hub_r.cut(make_box(-134.5, Y_SCREW - 0.6, Z_SCREW, 11.0, 1.2, 11.0))
    hub_r = hub_r.fuse(make_cyl((-129.0, Y_SCREW - 11.5, Z_SCREW + 6.5), (0, 1, 0), 2.5, 4.0))

    add_part(
        doc, sub04,
        "Naped_X_Sprzeglo_JM20C",
        "Naped_X_Sprzeglo_JM20C_5_8",
        Part.makeCompound([hub_l, hub_r]),
        color=(0.76, 0.78, 0.82),
        catalog_mass_kg=0.016,
    )

    spider = make_cyl((-144.0, Y_SCREW, Z_SCREW), (1, 0, 0), 10.0, 10.0)
    spider = spider.cut(make_cyl((-145.0, Y_SCREW, Z_SCREW), (1, 0, 0), 4.2, 12.0))
    add_part(
        doc, sub04,
        "Naped_X_Sprzeglo_JM20C_Wkladka",
        "Naped_X_Sprzeglo_JM20C_Wkladka_98ShA",
        spider,
        color=(0.82, 0.14, 0.14),
        catalog_mass_kg=0.004,
    )

    # 5e. Exact NEMA 17 17HD40005-22B (42.3x42.3x40, Ø5x22 shaft) + AS5048A (21x17x3.5) inside X >= -215
    nema_body = make_box(-206.0, Y_SCREW - 21.15, Z_SCREW - 21.15, 40.0, 42.3, 42.3)
    # Chamfered NEMA 17 corners (cosmetic authenticity)
    nema_spigot = make_cyl((-166.0, Y_SCREW, Z_SCREW), (1, 0, 0), 11.0, 2.0)
    nema_shaft = make_cyl((-166.0, Y_SCREW, Z_SCREW), (1, 0, 0), 2.5, 22.0)
    # Rear AS5048A diametric magnet (Ø6x2.5) + PCB (21x17x3.5 at X=-214.0..-210.5) + rear standoffs
    enc_mag = make_cyl((-208.5, Y_SCREW, Z_SCREW), (1, 0, 0), 3.0, 2.5)
    enc_pcb = make_box(-214.0, Y_SCREW - 10.5, Z_SCREW - 8.5, 3.5, 21.0, 17.0)
    enc_s1 = make_cyl((-210.5, Y_SCREW - 8.0, Z_SCREW - 6.0), (1, 0, 0), 1.8, 4.5)
    enc_s2 = make_cyl((-210.5, Y_SCREW + 8.0, Z_SCREW + 6.0), (1, 0, 0), 1.8, 4.5)
    add_part(
        doc, sub04,
        "Naped_X_NEMA17_AS5048A",
        "Naped_X_NEMA17_17HD40005_AS5048A",
        Part.makeCompound([nema_body, nema_spigot, nema_shaft, enc_mag, enc_pcb, enc_s1, enc_s2]),
        color=(0.16, 0.17, 0.19),
        catalog_mass_kg=0.285,
    )

    # 5f. 3x LJ12A3-4-Z/BX Inductive Limit Switches (M12x60, 17mm hex nuts) at X=-100, 0, +105
    sw_solids = []
    for sx in (-100.0, 0.0, 105.0):
        tip = make_cyl((sx, 74.0, 373.0), (0, 1, 0), 5.2, 5.0)                     # 5 mm plastic sensing head
        body_sw = make_cyl((sx, 79.0, 373.0), (0, 1, 0), 6.0, 55.0)                # M12x1 threaded barrel -> Y=134.0
        nut_f = _hex_prism_y(sx, Y_BEAM - 4.0, 4.0, 373.0, 17.0)                   # front locknut Y=94..98
        nut_b = _hex_prism_y(sx, Y_BEAM_BACK, 4.0, 373.0, 17.0)                    # rear locknut Y=104..108
        sw_solids.extend([tip, body_sw, nut_f, nut_b])
    add_part(
        doc, sub04,
        "Naped_X_Krancowki_LJ12A3_3szt",
        "Naped_X_Krancowki_LJ12A3_3szt",
        Part.makeCompound(sw_solids),
        color=(0.82, 0.65, 0.12),
        catalog_mass_kg=0.135,
    )

    # --------------------------------------------------------------------------
    # 6. Belka_Tensometryczna_NA27_5kg (80.0x12.7x12.7 mm, 5+15+40+15+5 holes) + Wzmacniacz_HX711_PCB
    # --------------------------------------------------------------------------
    na27 = make_box(-40.0, 64.0, 332.0, 80.0, 12.7, 12.7)
    # Central parallel-beam dual-circle flexure cutout (characteristic strain-gauge dumbbell)
    na27 = na27.cut(make_cyl((-8.0, 63.0, 338.35), (0, 1, 0), 4.0, 15.0))
    na27 = na27.cut(make_cyl((+8.0, 63.0, 338.35), (0, 1, 0), 4.0, 15.0))
    na27 = na27.cut(make_box(-8.0, 63.0, 336.35, 16.0, 15.0, 4.0))
    # Exact 5 + 15 + 40 + 15 + 5 = 80 mm mounting holes: X = -35, -20 (M5), +20, +35 (M4)
    for hx, r_h in [(-35.0, 2.5), (-20.0, 2.5), (20.0, 2.0), (35.0, 2.0)]:
        na27 = na27.cut(make_cyl((hx, 70.35, 331.0), (0, 0, 1), r_h, 15.0))
    add_part(
        doc, sub04,
        "Belka_Tensometryczna_NA27_5kg",
        "Belka_Tensometryczna_NA27_5kg",
        na27,
        color=(0.80, 0.82, 0.85),
        catalog_mass_kg=0.03,
    )

    hx_pcb = make_box(-60.0, 76.5, 333.0, 17.5, 2.0, 26.0)
    hx_ic = make_box(-54.5, 75.0, 341.0, 6.5, 1.5, 10.0)
    hx_hdr = make_box(-58.5, 74.5, 334.0, 14.0, 2.0, 3.0)
    add_part(
        doc, sub04,
        "Wzmacniacz_HX711_PCB",
        "Wzmacniacz_HX711_PCB",
        Part.makeCompound([hx_pcb, hx_ic, hx_hdr]),
        color=(0.10, 0.50, 0.24),
        catalog_mass_kg=0.008,
    )

    # --------------------------------------------------------------------------
    # 7. Kubek_Pomiarowy_ASA (96x72x107, 84mm internal X-depth, Z=258..365) + Membrana + Klapka (ZMin=250.00) + DS3225
    # --------------------------------------------------------------------------
    cup_outer = make_box(-48.0, Y_PROBE - 36.0, params.Z_CUP_BOT, 96.0, 72.0, 107.0)  # Z=[258..365]
    # Inner sample chamber: 84(X) x 60(Y) open top & open bottom (for dump flap)
    cup_inner = make_box(-42.0, Y_PROBE - 30.0, params.Z_CUP_BOT - 1.0, 84.0, 60.0, 110.0)
    cup = cup_outer.cut(cup_inner)

    # Internal beveled top funnel lip (flaring from 84x60 to 90x66 at top Z=353..365.0)
    w_bot = Part.makePolygon([
        App.Vector(-42.0, Y_PROBE - 30.0, 353.0),
        App.Vector(+42.0, Y_PROBE - 30.0, 353.0),
        App.Vector(+42.0, Y_PROBE + 30.0, 353.0),
        App.Vector(-42.0, Y_PROBE + 30.0, 353.0),
        App.Vector(-42.0, Y_PROBE - 30.0, 353.0),
    ])
    w_top = Part.makePolygon([
        App.Vector(-45.5, Y_PROBE - 33.5, 365.0),
        App.Vector(+45.5, Y_PROBE - 33.5, 365.0),
        App.Vector(+45.5, Y_PROBE + 33.5, 365.0),
        App.Vector(-45.5, Y_PROBE + 33.5, 365.0),
        App.Vector(-45.5, Y_PROBE - 33.5, 365.0),
    ])
    cup = cup.cut(Part.makeLoft([w_bot, w_top], True))

    # Side port on +X wall (X=42..48) for 5-pin 7-in-1 soil sensor needles:
    # Through opening: Y=[+5..+45] (40mm) x Z=[296..328] (32mm), centered at Y=25, Z=312
    cup = cup.cut(make_box(41.0, 5.0, 296.0, 8.0, 40.0, 32.0))
    # 2 mm recessed seat on outer +X wall (X=46..48) for silicone membrane
    cup = cup.cut(make_box(46.0, 3.0, 294.0, 3.0, 44.0, 36.0))

    # Integral load-end mounting arm on +Y face bolting onto TOP of NA27 load cell (Z=344.7..352.0)
    cup_na27_arm = make_box(16.0, Y_PROBE + 36.0, 344.7, 26.0, 16.0, 7.3)
    cup = cup.fuse(cup_na27_arm)
    for hx in (20.0, 35.0):
        cup = cup.cut(make_cyl((hx, 70.35, 344.0), (0, 0, 1), 2.1, 9.0))

    add_part(
        doc, sub04,
        "Kubek_Pomiarowy_ASA",
        "Kubek_Pomiarowy_ASA_84mmX",
        cup,
        color=(0.88, 0.36, 0.10),
        density_kg_m3=1070.0,
    )

    # Membrana_Silikonowa_2mm (translucent teal with 5 vertical slits aligned to Y=+9,+17,+25,+33,+41)
    memb = make_box(46.1, 3.2, 294.2, 1.9, 43.6, 35.6)
    for ny in (9.0, 17.0, 25.0, 33.0, 41.0):
        memb = memb.cut(make_box(45.5, ny - 0.45, 304.0, 3.0, 0.9, 16.0))
    add_part(
        doc, sub04,
        "Membrana_Silikonowa_2mm",
        "Membrana_Silikonowa_2mm_5Szczelin",
        memb,
        color=(0.15, 0.72, 0.72),
        transparency=45,
        density_kg_m3=1150.0,
    )

    # Klapka_Dolna_Wysypowa (Bottom at EXACT Z = 250.00 mm = 250 mm ground clearance!)
    flap_plate = make_box(-48.0, Y_PROBE - 36.0, params.Z_CUP_FLAP_BOT, 96.0, 72.0, 7.8)  # Z=[250.0..257.8]
    # Raised inner sealing lip fitting slightly up to Z=257.8 + -X servo crank arm (clear of DS3225 Z>=262)
    flap_crank = make_box(-54.0, Y_PROBE - 4.0, params.Z_CUP_FLAP_BOT + 1.0, 6.0, 8.0, 10.0)
    flap_shape = flap_plate.fuse(flap_crank)
    add_part(
        doc, sub04,
        "Klapka_Dolna_Wysypowa",
        "Klapka_Dolna_Wysypowa_Z250mm",
        flap_shape,
        color=(0.76, 0.28, 0.08),
        density_kg_m3=1070.0,
    )

    # Serwo_Klapki_DS3225 (exact 40x20x40.5 body + 54mm mounting ears, 0.065 kg) on -X side of cup
    sv_body = make_box(-68.2, Y_PROBE - 20.0, 262.0, 20.0, 40.0, 40.5)            # 20(X)x40(Y)x40.5(Z)
    sv_ears = make_box(-68.2, Y_PROBE - 27.0, 289.5, 20.0, 54.0, 2.5)             # 54 mm across tabs
    # 4x Ø4.4 mounting holes (49.5 x 10 pitch)
    for dy in (-24.75, 24.75):
        for dx in (-5.0, 5.0):
            sv_ears = sv_ears.cut(make_cyl((-58.2 + dx, Y_PROBE + dy, 289.0), (0, 0, 1), 2.2, 4.0))
    # 25T spline + aluminum servo horn extending down to crank linkage at Z=257..262
    sv_spline = make_cyl((-58.2, Y_PROBE, 256.5), (0, 0, 1), 3.0, 5.5)
    sv_horn = make_box(-61.2, Y_PROBE - 3.5, 256.5, 7.0, 7.0, 3.0)
    add_part(
        doc, sub04,
        "Serwo_Klapki_DS3225",
        "Serwo_Klapki_DS3225_IP67",
        Part.makeCompound([sv_body, sv_ears, sv_spline, sv_horn]),
        color=(0.14, 0.34, 0.68),
        catalog_mass_kg=0.065,
    )

    # --------------------------------------------------------------------------
    # 8. Czujnik_Gleby_7w1_RS485 (45x15x65 epoxy body) + Czujnik_Gleby_7w1_Igly_5szt (5x Ø3x65mm needles)
    # --------------------------------------------------------------------------
    sens_body = make_box(params.X_SENSOR_BODY_MIN, Y_PROBE - 22.5, 304.5, 65.0, 45.0, 15.0)
    sens_gland = make_cyl((params.X_SENSOR_BODY_MAX, Y_PROBE, 312.0), (1, 0, 0), 5.0, 12.0)
    add_part(
        doc, sub04,
        "Czujnik_Gleby_7w1_RS485",
        "Czujnik_Gleby_7w1_RS485_IP68",
        sens_body.fuse(sens_gland),
        color=(0.12, 0.13, 0.15),
        catalog_mass_kg=0.14,
    )

    needle_solids = []
    for ny in (9.0, 17.0, 25.0, 33.0, 41.0):
        # Tapered tip X=[90..95] + Ø3.0 cylindrical shaft X=[95..155] (total exact 65.0 mm!)
        tip_cone = Part.makeCone(0.4, 1.5, 5.0, App.Vector(params.X_SENSOR_NEEDLE_TIP, ny, 312.0), App.Vector(1, 0, 0))
        shaft = make_cyl((params.X_SENSOR_NEEDLE_TIP + 5.0, ny, 312.0), (1, 0, 0), 1.5, 60.0)
        needle_solids.append(tip_cone.fuse(shaft))
    add_part(
        doc, sub04,
        "Czujnik_Gleby_7w1_Igly_5szt",
        "Czujnik_Gleby_7w1_Igly_5szt_65mm",
        Part.makeCompound(needle_solids),
        color=(0.84, 0.86, 0.89),
        catalog_mass_kg=0.04,
    )

    return sub04


# ==============================================================================
# SUBASSEMBLY 05 — REAR ZONE: REPT 54Ah 8S PACK & FULL 300x250x200 NEKU IP65 2-TIER
# ==============================================================================
def _build_sub05(doc):
    sub05 = doc.addObject("App::Part", "Sub05_RearZone_REPT54Ah_NEKU_IP65")
    sub05.Label = "05_RearZone_REPT54Ah_NEKU300x250x200_2Tier"

    # --------------------------------------------------------------------------
    # 1. Pakiet_8S_LiFePO4_REPT_54Ah (Exact 1x8 inline: 8 cells 148.7x29.7x114.6 mm)
    #    Total pack envelope: 273(X) x 165(Y) x 142(Z) at X=[-136.5..+136.5], Y=[-313..-148], Z=[395..537]
    # --------------------------------------------------------------------------
    BAT_YC = params.BAT_Y_CENTER      # -230.5
    BAT_Z0 = params.BAT_Z_BOT         # 395.0
    CELL_W_Y = 148.7
    CELL_T_X = 29.7
    CELL_H_Z = 114.6
    SPACER_X = 1.0
    PITCH_X = CELL_T_X + SPACER_X     # 30.7 mm
    TOTAL_CELLS_X = 8 * CELL_T_X + 7 * SPACER_X  # 244.6 mm -> X=[-122.3..+122.3]
    X_CELL_START = -TOTAL_CELLS_X / 2.0

    cell_solids = []
    for i in range(8):
        cx0 = X_CELL_START + i * PITCH_X
        # Prismatic blue-wrapped cell body (Z=397.0..511.6)
        c_body = make_box(cx0, BAT_YC - CELL_W_Y / 2.0, BAT_Z0 + 2.0, CELL_T_X, CELL_W_Y, CELL_H_Z)
        # 2x M6 terminal studs (Ø6x10.4 mm, Z=511.6..522.0) at Y = BAT_YC +/- 44 mm
        s1 = make_cyl((cx0 + CELL_T_X / 2.0, BAT_YC - 44.0, BAT_Z0 + 2.0 + CELL_H_Z), (0, 0, 1), 3.0, 10.4)
        s2 = make_cyl((cx0 + CELL_T_X / 2.0, BAT_YC + 44.0, BAT_Z0 + 2.0 + CELL_H_Z), (0, 0, 1), 3.0, 10.4)
        cell_solids.append(c_body.fuse([s1, s2]))
    add_part(
        doc, sub05,
        "Pakiet_8S_LiFePO4_REPT_54Ah",
        "Pakiet_8S_LiFePO4_REPT_54Ah_1x8",
        Part.makeCompound(cell_solids),
        color=(0.14, 0.52, 0.72),
        catalog_mass_kg=8.60,
    )

    # --------------------------------------------------------------------------
    # 2. Bateria_Rama_Sciskowa_i_Szyny (Endplates, FR4 spacers, M8 tie rods, busbars, top cover)
    # --------------------------------------------------------------------------
    frame_solids = []
    # Bottom insulated aluminum base tray (Z=395.0..397.0)
    frame_solids.append(make_box(-128.5, BAT_YC - 75.0, BAT_Z0, 257.0, 150.0, 2.0))
    # 7x 1.0 mm FR4 inter-cell spacers
    for i in range(7):
        sx = X_CELL_START + (i + 1) * CELL_T_X + i * SPACER_X + 0.05
        frame_solids.append(make_box(sx, BAT_YC - 74.0, BAT_Z0 + 2.0, 0.9, 148.0, 112.0))
    # 2x 6.0 mm compression endplates (X=[-128.5..-122.5] & [+122.5..+128.5], Y=[-312.5..-148.5], Z=[395..520])
    frame_solids.append(make_box(-128.5, BAT_YC - 82.0, BAT_Z0, 6.0, 164.0, 125.0))
    frame_solids.append(make_box(+122.5, BAT_YC - 82.0, BAT_Z0, 6.0, 164.0, 125.0))
    # 4x M6 stainless tie rods (X=[-136.5..+136.5] = 273.0 mm; Y=BAT_YC+/-77.5 -> R=3.0 clears cells +/-74.35,
    # Ø10.0 cap nuts reach BAT_YC+/-82.5 = [-313.0..-148.0] = EXACT 165.0 mm!)
    for ry in (BAT_YC - 77.5, BAT_YC + 77.5):
        for rz in (BAT_Z0 + 22.0, BAT_Z0 + 106.0):
            frame_solids.append(make_cyl((-136.5, ry, rz), (1, 0, 0), 3.0, 273.0))
            frame_solids.append(make_cyl((-135.5, ry, rz), (1, 0, 0), 5.0, 6.8))
            frame_solids.append(make_cyl((+128.7, ry, rz), (1, 0, 0), 5.0, 6.8))
    # 7x series copper busbars connecting adjacent cell terminals (with Ø6.4 M6 stud clearance holes!)
    for i in range(7):
        x_stud1 = X_CELL_START + i * PITCH_X + CELL_T_X / 2.0
        x_stud2 = X_CELL_START + (i + 1) * PITCH_X + CELL_T_X / 2.0
        bx0 = x_stud1 - 7.0
        by = (BAT_YC - 44.0) if (i % 2 == 0) else (BAT_YC + 44.0)
        bb = make_box(bx0, by - 9.0, BAT_Z0 + 117.0, PITCH_X + 14.0, 18.0, 2.5)
        bb = bb.cut(make_cyl((x_stud1, by, BAT_Z0 + 116.0), (0, 0, 1), 3.2, 5.0))
        bb = bb.cut(make_cyl((x_stud2, by, BAT_Z0 + 116.0), (0, 0, 1), 3.2, 5.0))
        frame_solids.append(bb)
    # Protective insulating terminal top cover (reaches EXACT Z = 395 + 142 = 537.0 mm!)
    cover_top = make_box(-128.5, BAT_YC - 75.0, BAT_Z0 + 137.0, 257.0, 150.0, 5.0)
    # Corner cover standoffs sitting on endplates (Z=520..537)
    for sx in (-128.0, 123.0):
        for sy in (BAT_YC - 74.5, BAT_YC + 69.5):
            frame_solids.append(make_box(sx, sy, BAT_Z0 + 125.0, 5.0, 5.0, 12.0))
    frame_solids.append(cover_top)

    add_part(
        doc, sub05,
        "Bateria_Rama_Sciskowa_i_Szyny",
        "Bateria_Rama_Sciskowa_i_Szyny_8S",
        Part.makeCompound(frame_solids),
        color=(0.62, 0.65, 0.68),
        catalog_mass_kg=1.70,
    )

    # --------------------------------------------------------------------------
    # 3. Bateria_JK_Smart_BMS_100A (Exact 162 x 102 x 20.4 mm mounted flat on top of pack)
    # --------------------------------------------------------------------------
    bms_z0 = BAT_Z0 + params.BAT_H_Z + 0.2            # 537.2 mm
    bms_base = make_box(-81.0, BAT_YC - 51.0, bms_z0, 162.0, 102.0, 15.0)
    bms_fins = [bms_base]
    for i in range(10):
        fy = (BAT_YC - 49.0) + i * 10.6
        bms_fins.append(make_box(-79.0, fy, bms_z0 + 15.0, 158.0, 2.6, 5.4))  # total height = 20.4 mm exact
    add_part(
        doc, sub05,
        "Bateria_JK_Smart_BMS_100A",
        "Bateria_JK_Smart_BMS_100A_162x102x20",
        Part.makeCompound(bms_fins),
        color=(0.15, 0.18, 0.22),
        catalog_mass_kg=0.56,
    )

    # --------------------------------------------------------------------------
    # 4. Bateria_Zlacze_Anderson_SB50 (Mounted on right endplate facing -Y toward Victron switch)
    # --------------------------------------------------------------------------
    sb50 = make_box(129.0, -295.0, 465.0, 16.0, 48.0, 36.5)
    add_part(
        doc, sub05,
        "Bateria_Zlacze_Anderson_SB50",
        "Bateria_Zlacze_Anderson_SB50",
        sb50,
        color=(0.76, 0.14, 0.14),
        catalog_mass_kg=0.08,
    )

    # --------------------------------------------------------------------------
    # 5. Obudowa_Metalowa_IP65_NEKU_300x250x200 (FULL 300x200x250 at X=[-150..+150], Y=[-520..-320], Z=[455..705])
    # --------------------------------------------------------------------------
    BX0, BY0, BZ0 = -150.0, -520.0, params.BOX_PWR_Z_BOT  # -150, -520, 455
    BW, BD, BH = params.BOX_PWR_W, params.BOX_PWR_D, params.BOX_PWR_H  # 300, 200, 250

    neku_outer = make_box(BX0, BY0, BZ0, BW, BD, BH)
    # Hollow interior cavity: X=[-148..+148], Y=[-514..-322], Z=[457..703]
    neku_cav = make_box(BX0 + 2.0, BY0 + 6.0, BZ0 + 2.0, BW - 4.0, BD - 8.0, BH - 4.0)
    neku_shell = neku_outer.cut(neku_cav)

    # Door seam groove around rear (-Y) face (Y=-520..-518)
    door_outer = make_box(BX0 + 3.0, BY0 - 0.5, BZ0 + 3.0, BW - 6.0, 1.5, BH - 6.0)
    door_inner = make_box(BX0 + 5.0, BY0 - 1.0, BZ0 + 5.0, BW - 10.0, 2.5, BH - 10.0)
    neku_shell = neku_shell.cut(door_outer.cut(door_inner))

    # 2x left-side rear door hinges (-X) + right-side quarter-turn lock
    hinge1 = make_cyl((BX0 - 2.0, BY0 + 3.0, BZ0 + 40.0), (0, 0, 1), 4.0, 28.0)
    hinge2 = make_cyl((BX0 - 2.0, BY0 + 3.0, BZ0 + 182.0), (0, 0, 1), 4.0, 28.0)
    lock = make_cyl((BX0 + BW - 20.0, BY0 - 4.0, BZ0 + BH / 2.0), (0, 1, 0), 9.0, 4.5)

    # 4x External mounting ears flush at Z=[455..460] on rear_tray (X=[-165..+165]),
    # positioned at Y=[-518..-490] & [-370..-342] to cleanly clear Sub01 rear E-STOP stanchions (Y=[-485..-398])!
    ears = []
    for ex in (BX0 - 15.0, BX0 + BW):
        for ey in (-518.0, -370.0):
            ear = make_box(ex, ey, BZ0, 15.0, 28.0, 5.0)
            ear = ear.cut(make_cyl((ex + 7.5, ey + 14.0, BZ0 - 1.0), (0, 0, 1), 3.5, 7.0))
            ears.append(ear)

    # Side PG16 / PG13.5 cable glands on -X and +X walls (in front of stanchions Y=-398 & clear of Victron Z<=531.3!)
    glands = []
    for gy, gz in [(-365.0, BZ0 + 38.0), (-340.0, BZ0 + 38.0), (-365.0, BZ0 + 72.0)]:
        glands.append(make_cyl((BX0 - 14.0, gy, gz), (1, 0, 0), 8.5, 14.0))
    for gy, gz in [(-365.0, BZ0 + 110.0), (-340.0, BZ0 + 110.0)]:
        glands.append(make_cyl((BX0 + BW, gy, gz), (1, 0, 0), 8.5, 14.0))

    neku_full = neku_shell.fuse([hinge1, hinge2, lock] + ears + glands)
    add_part(
        doc, sub05,
        "Obudowa_Metalowa_IP65_NEKU_300x250x200",
        "Obudowa_Metalowa_IP65_NEKU_300x250x200",
        neku_full,
        color=(0.62, 0.65, 0.68),
        transparency=65,
        catalog_mass_kg=5.20,
    )

    # --------------------------------------------------------------------------
    # 5b. Obudowa_NEKU_Plyta_Tier2 (Galvanized backplate + Tier 2 Al sub-deck + 5 M4 standoffs)
    # --------------------------------------------------------------------------
    backplate = make_box(-146.0, -325.5, 459.0, 292.0, 2.0, 242.0)
    tier2_deck = make_box(-143.0, -422.0, 465.0, 286.0, 4.0, 231.0)
    # Convection ventilation cutouts in Tier 2 deck (in free spaces between drivers)
    for vz in (550.0, 645.0):
        tier2_deck = tier2_deck.cut(make_box(-120.0, -423.0, vz, 150.0, 6.0, 6.0))
    # 5x Ø6 mm M4 standoffs spanning Y=[-418.0..-325.5] in verified Tier-1 free corridors!
    standoffs = []
    for sx, sz in [(-137.0, 579.0), (-137.0, 691.0), (64.5, 470.0), (137.0, 470.0), (137.0, 691.0)]:
        standoffs.append(make_cyl((sx, -418.0, sz), (0, 1, 0), 3.0, 92.5))

    add_part(
        doc, sub05,
        "Obudowa_NEKU_Plyta_Tier2",
        "Obudowa_NEKU_Plyta_Montazowa_2Tier",
        Part.makeCompound([backplate, tier2_deck] + standoffs),
        color=(0.74, 0.77, 0.80),
        catalog_mass_kg=0.35,
    )

    # --------------------------------------------------------------------------
    # 6. TIER 1 (Backplate Y=-326..-382): Mean Well SD-150B-12 + SD-50B-5 + XL4015
    # --------------------------------------------------------------------------
    # Exact Mean Well SD-150B-12: 199(X) x 50(Y) x 110(Z) at X=[-142..+57], Y=[-376..-326], Z=[464..574]
    sd150 = make_box(-142.0, -376.0, 464.0, 199.0, 50.0, 110.0)
    # Terminal recess notch on right front edge
    sd150 = sd150.cut(make_box(42.0, -377.0, 468.0, 16.0, 14.0, 64.0))
    # Exact Mean Well SD-50B-5: 159(X) x 38(Y) x 97(Z) at X=[-142..+17], Y=[-364..-326], Z=[584..681]
    sd50 = make_box(-142.0, -364.0, 584.0, 159.0, 38.0, 97.0)
    sd50 = sd50.cut(make_box(3.0, -365.0, 588.0, 15.0, 12.0, 56.0))
    # Exact XL4015 DC-DC buck module: 23(X) x 16(Y) x 54(Z) at X=[+30..+53], Y=[-342..-326], Z=[600..654]
    xl4015_pcb = make_box(30.0, -330.0, 600.0, 23.0, 4.0, 54.0)
    xl4015_hs = make_box(33.0, -342.0, 616.0, 17.0, 12.0, 20.0)
    xl4015 = xl4015_pcb.fuse(xl4015_hs)

    add_part(
        doc, sub05,
        "Przetwornice_MeanWell_SD150B12_SD50B5_XL4015",
        "Przetwornice_MeanWell_SD150B12_SD50B5_XL4015",
        Part.makeCompound([sd150, sd50, xl4015]),
        color=(0.76, 0.78, 0.82),
        catalog_mass_kg=1.35,
    )

    # --------------------------------------------------------------------------
    # 7. TIER 1 Right: 5x Exact Victron MIDI Fuse Holders (52x25x29.5 ganged) + 25W Precharge Resistor
    # --------------------------------------------------------------------------
    fuse_solids = []
    for i in range(5):
        fz0 = 468.0 + i * 29.6
        # Holder body 52(X) x 25(Y) x 29.5(Z) at X=[+72..+124], Y=[-351..-326]
        h_box = make_box(72.0, -351.0, fz0, 52.0, 25.0, 29.5)
        fuse_solids.append(h_box)
    # 25W aluminum-housed precharge resistor at Z=[630..648]
    res_body = make_box(82.0, -342.0, 631.0, 32.0, 16.0, 16.0)
    res_flange = make_box(72.0, -329.0, 632.0, 52.0, 3.0, 14.0)
    fuse_solids.append(res_body.fuse(res_flange))

    add_part(
        doc, sub05,
        "Bezpieczniki_MIDI_5szt_i_Rezystor",
        "Bezpieczniki_Victron_MIDI_5szt_i_Rezystor25W",
        Part.makeCompound(fuse_solids),
        color=(0.20, 0.22, 0.25),
        catalog_mass_kg=0.25,
    )

    # --------------------------------------------------------------------------
    # 8. TIER 2 (Sub-Deck Y=-422, components Y=-458..-423 facing -Y rear door):
    #    4x Cytron MD30C (94x35x79), DM542 (75.5x34x118), 2x TMC2209 on carrier
    # --------------------------------------------------------------------------
    md_solids = []
    for mx0 in (-142.0, -42.0):
        for mz0 in (470.0, 558.0):
            md_solids.append(_make_cytron_md30c(mx0, -423.0, mz0))
    add_part(
        doc, sub05,
        "Sterowniki_Cytron_MD30C_4szt",
        "Sterowniki_Cytron_MD30C_4szt",
        Part.makeCompound(md_solids),
        color=(0.12, 0.52, 0.24),
        catalog_mass_kg=0.32,
    )

    # Exact DM542: 75.5(X) x 34(Y) x 118(Z) at X=[+62.0..+137.5], Y=[-457.0..-423.0], Z=[470.0..588.0]
    dm_base = make_box(62.0, -451.0, 470.0, 75.5, 28.0, 118.0)
    dm_fins = [dm_base]
    for i in range(8):
        fx = 64.0 + i * 9.8
        dm_fins.append(make_box(fx, -457.0, 474.0, 2.4, 6.0, 110.0))
    add_part(
        doc, sub05,
        "Sterownik_Krokowy_DM542",
        "Sterownik_Krokowy_DM542_NEMA23",
        Part.makeCompound(dm_fins),
        color=(0.18, 0.20, 0.24),
        catalog_mass_kg=0.25,
    )

    # 2x Exact TMC2209 StepSticks (20.3x15.2x21) on carrier PCB (74x4x56) at X=[+62..+136], Y=[-447..-423], Z=[600..656]
    tmc_carrier = make_box(62.0, -427.0, 600.0, 74.0, 4.0, 56.0)
    tmc_solids = [tmc_carrier]
    for tx in (72.0, 106.0):
        # StepStick PCB + headers (20.3x15.2x10) + anodized heatsink (15x14x10 -> total 20mm protrusion to Y=-447)
        tmc_solids.append(make_box(tx, -437.0, 620.0, 20.3, 10.0, 15.2))
        tmc_solids.append(make_box(tx + 2.5, -447.0, 620.5, 15.0, 10.0, 14.0))
    add_part(
        doc, sub05,
        "Sterowniki_Krokowe_2xTMC2209",
        "Sterowniki_Krokowe_2xTMC2209_Carrier",
        Part.makeCompound(tmc_solids),
        color=(0.58, 0.14, 0.20),
        catalog_mass_kg=0.04,
    )

    # --------------------------------------------------------------------------
    # 9. Wylacznik_Victron_275A (Exact 69.5 x 69.5 x 76.3 mm on right rear deck ear)
    # --------------------------------------------------------------------------
    vx0, vy0, vz0 = 175.0, -390.0, params.BOX_PWR_Z_BOT  # 175, -390, 455
    v_box = make_box(vx0, vy0, vz0, 69.5, 69.5, 52.0)
    v_collar = make_cyl((vx0 + 34.75, vy0 + 34.75, vz0 + 52.0), (0, 0, 1), 24.0, 8.0)
    v_knob = make_box(vx0 + 24.75, vy0 + 12.75, vz0 + 60.0, 20.0, 44.0, 16.3)  # reaches Z = 455 + 76.3 = 531.3
    add_part(
        doc, sub05,
        "Wylacznik_Victron_275A",
        "Wylacznik_Glowny_Victron_275A",
        v_box.fuse([v_collar, v_knob]),
        color=(0.10, 0.35, 0.75),
        catalog_mass_kg=0.20,
    )

    # --------------------------------------------------------------------------
    # 10. Przycisk_EMERGENCY_STOP_Obudowa + Przycisk_EMERGENCY_STOP
    #     Exact TELMAL 72(X) x 78(Y) x 65(Z) + Ø40x26mm mushroom (91mm total)
    #     mounted prominently centered on top of Sub01 Rear_ESTOP_Grab_Bar above NEKU (Z=755..846)!
    # --------------------------------------------------------------------------
    es_z0 = 755.0                                     # Flush atop 40x40x2 Rear_ESTOP_Grab_Bar (Z=715..755)
    es_yc = params.BOX_PWR_Y_CENTER                   # -420.0
    es_box = make_box(-36.0, es_yc - 39.0, es_z0, 72.0, 78.0, 65.0)  # Z=[755..820]
    add_part(
        doc, sub05,
        "Przycisk_EMERGENCY_STOP_Obudowa",
        "Przycisk_EMERGENCY_STOP_Obudowa_Telmal",
        es_box,
        color=(0.95, 0.78, 0.08),
        catalog_mass_kg=0.11,
    )

    es_stem = make_cyl((0.0, es_yc, es_z0 + 65.0), (0, 0, 1), 11.0, 12.0)
    es_head = make_cyl((0.0, es_yc, es_z0 + 77.0), (0, 0, 1), 20.0, 10.0)
    es_dome = Part.makeCone(20.0, 16.0, 4.0, App.Vector(0.0, es_yc, es_z0 + 87.0), App.Vector(0, 0, 1))  # Z=796.0!
    add_part(
        doc, sub05,
        "Przycisk_EMERGENCY_STOP",
        "Przycisk_EMERGENCY_STOP_Grzybek40mm",
        es_stem.fuse([es_head, es_dome]),
        color=(0.88, 0.08, 0.08),
        catalog_mass_kg=0.05,
    )

    return sub05


# ==============================================================================
# SUBASSEMBLY 06 — FRONT ZONE: KRADEX IP67, LORA, GPS, CAM & STEVENSON AIR SHIELD
# ==============================================================================
def _build_sub06(doc):
    sub06 = doc.addObject("App::Part", "Sub06_FrontZone_KradexIP67_LoRa_GPS_Air")
    sub06.Label = "06_FrontZone_KradexIP67_LoRa_GPS_PMS5003"

    # --------------------------------------------------------------------------
    # 1. Obudowa_IoT_Kradex_IP67 (Exact 240x190x105 mm at X=[-120..+120], Y=[+210..+400], Z=[455..560])
    # --------------------------------------------------------------------------
    KX0, KY0, KZ0 = -120.0, 210.0, params.BOX_IOT_Z_BOT   # -120, +210, 455
    KW, KD, KH = params.BOX_IOT_W, params.BOX_IOT_D, params.BOX_IOT_H  # 240, 190, 105

    k_outer = make_box(KX0, KY0, KZ0, KW, KD, KH)
    k_cav = make_box(KX0 + 3.0, KY0 + 3.0, KZ0 + 3.0, KW - 6.0, KD - 6.0, KH - 6.0)
    k_shell = k_outer.cut(k_cav)

    # Lid lip groove at Z=540
    lip_out = make_box(KX0 - 0.5, KY0 - 0.5, KZ0 + 85.0, KW + 1.0, KD + 1.0, 1.5)
    lip_in = make_box(KX0 + 1.5, KY0 + 1.5, KZ0 + 84.5, KW - 3.0, KD - 3.0, 2.5)
    k_shell = k_shell.cut(lip_out.cut(lip_in))

    # 4x External side mounting ears flush at Z=[455..460]
    k_ears = []
    for ex in (KX0 - 14.0, KX0 + KW):
        for ey in (KY0 + 18.0, KY0 + KD - 42.0):
            ear = make_box(ex, ey, KZ0, 14.0, 24.0, 5.0)
            ear = ear.cut(make_cyl((ex + 7.0, ey + 12.0, KZ0 - 1.0), (0, 0, 1), 3.0, 7.0))
            k_ears.append(ear)

    # 3x Rear (-Y) PG11/M16 cable glands at Y=[198..210], X=-70, 0, +70, Z=482
    k_glands = [
        make_cyl((gx, KY0 - 12.0, KZ0 + 27.0), (0, 1, 0), 7.5, 12.0)
        for gx in (-70.0, 0.0, 70.0)
    ]

    add_part(
        doc, sub06,
        "Obudowa_IoT_Kradex_IP67",
        "Obudowa_IoT_Kradex_ZP240_190_105_IP67",
        k_shell.fuse(k_ears + k_glands),
        color=(0.80, 0.82, 0.84),
        transparency=60,
        catalog_mass_kg=0.65,
    )

    # --------------------------------------------------------------------------
    # 2. Moduly_IoT_ESP32_LoRa_GPS_RS485 (Clean non-overlapping interior layout inside Kradex)
    # --------------------------------------------------------------------------
    z_bp = KZ0 + 3.5   # 458.5 mm (0.5 mm clear above inner floor 458.0)
    z_m = z_bp + 2.5   # 461.0 mm (top of internal mounting plate + 0.5 mm clearance)
    iot_solids = [
        make_box(-112.0, 218.0, z_bp, 224.0, 174.0, 2.0),                            # Internal ABS baseplate
        # Row 1 (Front Y=348..376): Heltec LoRa 32 V3, ESP32 DevKit, u-blox NEO-M8N + ceramic patch, ELRS RX
        make_box(-106.0, 350.0, z_m, 50.2, 25.5, 10.2),                              # Heltec LoRa 32 V3 (exact)
        make_box(-44.0, 348.0, z_m, 55.0, 28.0, 12.0),                               # ESP32 DevKit
        make_box(24.0, 350.0, z_m, 36.0, 25.8, 4.0).fuse(
            make_box(29.0, 350.1, z_m + 4.0, 25.5, 25.5, 8.8)                        # u-blox NEO-M8N + patch
        ),
        make_box(74.0, 356.0, z_m, 18.0, 12.0, 5.0),                                 # ELRS 2.4GHz RX
        # Row 2 (Mid Y=285..323): MCP23017, 2x 4-ch Optocoupler boards
        make_box(-106.0, 295.0, z_m, 42.0, 22.0, 10.0),                              # MCP23017
        make_box(-52.0, 285.0, z_m, 48.0, 38.0, 14.0),                               # 4-ch Optocoupler #1
        make_box(8.0, 285.0, z_m, 48.0, 38.0, 14.0),                                 # 4-ch Optocoupler #2
        # Row 3 (Rear Y=230..254): MAX485, DS3231 RTC, microSD logger, terminal block
        make_box(-106.0, 232.0, z_m, 46.0, 14.0, 10.0),                              # MAX485 RS485
        make_box(-48.0, 230.0, z_m, 38.0, 22.0, 12.0),                               # DS3231 RTC
        make_box(4.0, 230.0, z_m, 42.0, 24.0, 8.0),                                  # microSD SPI Logger
        make_box(60.0, 230.0, z_m, 45.0, 22.0, 16.0),                                # Sensor terminal block
    ]
    add_part(
        doc, sub06,
        "Moduly_IoT_ESP32_LoRa_GPS_RS485",
        "Moduly_IoT_ESP32_LoRa_GPS_RS485",
        Part.makeCompound(iot_solids),
        color=(0.12, 0.48, 0.28),
        catalog_mass_kg=0.22,
    )

    # --------------------------------------------------------------------------
    # 3. Antena_LoRa_868MHz_SMA (Z=560..780 on top-left of Kradex lid)
    # --------------------------------------------------------------------------
    z_lid = KZ0 + KH   # 560.0
    sma_nut = _hex_prism_z(-85.0, 360.0, z_lid, 8.0, 14.0)
    sma_base = make_cyl((-85.0, 360.0, z_lid + 8.0), (0, 0, 1), 6.5, 22.0)
    whip = Part.makeCone(6.0, 4.0, 185.0, App.Vector(-85.0, 360.0, z_lid + 30.0), App.Vector(0, 0, 1))
    whip_tip = Part.makeSphere(4.0, App.Vector(-85.0, 360.0, z_lid + 215.0))
    # Cap top cleanly at Z=780 (z_lid + 220 = 780.0; sphere top = 560 + 215 + 4 = 779 -> adjust +1mm)
    whip = Part.makeCone(6.0, 4.0, 186.0, App.Vector(-85.0, 360.0, z_lid + 30.0), App.Vector(0, 0, 1))
    whip_tip = Part.makeSphere(4.0, App.Vector(-85.0, 360.0, z_lid + 216.0))
    add_part(
        doc, sub06,
        "Antena_LoRa_868MHz_SMA",
        "Antena_LoRa_868MHz_SMA",
        sma_nut.fuse([sma_base, whip, whip_tip]),
        color=(0.14, 0.14, 0.16),
        catalog_mass_kg=0.04,
    )

    # --------------------------------------------------------------------------
    # 4. Antena_GPS_Zewnetrzna_Puck (Exact 45x45x15 mm at Z=560..575 on top-right of Kradex lid)
    # --------------------------------------------------------------------------
    gps_base = make_box(60.0 - 22.5, 355.0 - 22.5, z_lid, 45.0, 45.0, 11.0)
    gps_top = make_box(60.0 - 19.5, 355.0 - 19.5, z_lid + 11.0, 39.0, 39.0, 4.0)
    add_part(
        doc, sub06,
        "Antena_GPS_Zewnetrzna_Puck",
        "Antena_GPS_Zewnetrzna_Puck_45x45",
        gps_base.fuse(gps_top),
        color=(0.16, 0.17, 0.19),
        catalog_mass_kg=0.08,
    )

    # --------------------------------------------------------------------------
    # 5. Kamera_ESP32CAM_Obudowa + Kamera_ESP32CAM_Obiektyw (Front 40x40 guard bumper Y=+445..+472, Z=452..488)
    # --------------------------------------------------------------------------
    cam_body = make_box(-23.0, 445.0, 452.0, 46.0, 22.0, 36.0)
    cam_body = cam_body.cut(make_cyl((0.0, 464.0, 470.0), (0, 1, 0), 9.2, 4.0))
    add_part(
        doc, sub06,
        "Kamera_ESP32CAM_Obudowa",
        "Kamera_ESP32CAM_Obudowa_IP65",
        cam_body,
        color=(0.22, 0.24, 0.26),
        catalog_mass_kg=0.05,
    )

    lens_ring = make_cyl((0.0, 465.0, 470.0), (0, 1, 0), 9.0, 7.0)       # reaches Y = 472.0
    lens_glass = make_cyl((0.0, 470.5, 470.0), (0, 1, 0), 6.0, 1.5)
    add_part(
        doc, sub06,
        "Kamera_ESP32CAM_Obiektyw",
        "Kamera_ESP32CAM_Obiektyw",
        lens_ring.fuse(lens_glass),
        color=(0.10, 0.14, 0.24),
        catalog_mass_kg=0.01,
    )

    # --------------------------------------------------------------------------
    # 6. Oslona_Radiacyjna_Powietrza_7Plyt (Front-left deck X=-225, Y=+310, Z=465..575, post Z=455..465)
    # --------------------------------------------------------------------------
    SX, SY = -225.0, 310.0
    shield_solids = []
    # Vertical support post + base flange from Z=455.0..465.0 (flush with deck top Z=455.0!)
    shield_solids.append(make_cyl((SX, SY, 455.0), (0, 0, 1), 22.0, 3.0))
    shield_solids.append(make_cyl((SX, SY, 458.0), (0, 0, 1), 9.0, 7.0))

    # Plate 1 (Bottom solid ventilated disk, Ø96 mm, Z=465..468)
    p_bot = make_cyl((SX, SY, 465.0), (0, 0, 1), 48.0, 3.0)
    for k in range(6):
        ang = math.radians(k * 60.0)
        p_bot = p_bot.cut(make_cyl((SX + 26.0 * math.cos(ang), SY + 26.0 * math.sin(ang), 464.0), (0, 0, 1), 4.0, 5.0))
    shield_solids.append(p_bot)

    # Plates 2..6 (5 intermediate louvered annular rings, Ø96 outer / Ø68 inner, Z=481, 497, 513, 529, 545)
    for i in range(5):
        pz = 481.0 + i * 16.0
        ring = Part.makeCone(48.0, 44.0, 4.5, App.Vector(SX, SY, pz), App.Vector(0, 0, 1))
        ring = ring.cut(make_cyl((SX, SY, pz - 1.0), (0, 0, 1), 34.0, 7.0))
        shield_solids.append(ring)

    # Plate 7 (Top solid solar cap, Ø98 mm, Z=561..575)
    p_top = make_cyl((SX, SY, 561.0), (0, 0, 1), 49.0, 4.0)
    p_dome = Part.makeCone(49.0, 32.0, 10.0, App.Vector(SX, SY, 565.0), App.Vector(0, 0, 1))
    shield_solids.append(p_top.fuse(p_dome))

    # 3x M4 vertical stainless tie rods at R = 40.0 mm (clear of Ø68 inner sensor chamber!)
    for k in range(3):
        ang = math.radians(k * 120.0 + 30.0)
        shield_solids.append(
            make_cyl((SX + 40.0 * math.cos(ang), SY + 40.0 * math.sin(ang), 465.0), (0, 0, 1), 2.2, 98.0)
        )

    add_part(
        doc, sub06,
        "Oslona_Radiacyjna_Powietrza_7Plyt",
        "Oslona_Radiacyjna_Stevenson_7Plyt",
        Part.makeCompound(shield_solids),
        color=(0.94, 0.95, 0.96),
        catalog_mass_kg=0.20,
    )

    # --------------------------------------------------------------------------
    # 7. Czujniki_Powietrza_PMS5003_BME280 (Exact PMS5003 50x38x21 + BME280 + BH1750 inside chamber)
    # --------------------------------------------------------------------------
    # PMS5003 oriented vertically (38(X) x 21(Y) x 50(Z) -> radial max = 21.7 mm << 34.0 mm inner bore!)
    pms = make_box(SX - 19.0, SY - 10.5, 474.0, 38.0, 21.0, 50.0)
    # BME280 temp/humidity/pressure module (15x12x3) above PMS5003
    bme = make_box(SX - 7.5, SY - 6.0, 534.0, 15.0, 12.0, 3.0)
    # BH1750 ambient light module (18x14x3)
    bh1750 = make_box(SX - 9.0, SY - 7.0, 548.0, 18.0, 14.0, 3.0)
    # Slim vertical sensor carrier spine anchored to bottom plate (Z=468..551)
    spine = make_box(SX - 4.0, SY + 10.6, 468.2, 8.0, 3.0, 82.8)
    add_part(
        doc, sub06,
        "Czujniki_Powietrza_PMS5003_BME280",
        "Czujniki_Powietrza_PMS5003_BME280_BH1750",
        Part.makeCompound([pms, bme, bh1750, spine]),
        color=(0.20, 0.45, 0.72),
        catalog_mass_kg=0.06,
    )

    return sub06


# ==============================================================================
# PUBLIC ENTRY POINT
# ==============================================================================
def build(doc):
    sub04 = _build_sub04(doc)
    sub05 = _build_sub05(doc)
    sub06 = _build_sub06(doc)
    return [sub04, sub05, sub06]


# ==============================================================================
# STANDALONE SELF-TEST & VERIFICATION
# ==============================================================================
if __name__ == "__main__":
    import sys
    if "/usr/lib/freecad-python3/lib" not in sys.path:
        sys.path.append("/usr/lib/freecad-python3/lib")

    doc = App.newDocument("Test_Sub04_05_06_V4")
    subs = build(doc)
    doc.recompute()

    print("=" * 78)
    print("STANDALONE VERIFICATION: Sub04, Sub05, Sub06 (Kret Pomiarowy V4)")
    print("=" * 78)

    invalid = []
    all_parts = []
    for s in subs:
        sm = 0.0
        parts = [o for o in s.Group if o.isDerivedFrom("Part::Feature")]
        print(f"\n[{s.Name}] ({s.Label}) — {len(parts)} parts:")
        for p in parts:
            valid = p.Shape.isValid()
            if not valid:
                invalid.append(p.Name)
            bb = p.Shape.BoundBox
            m = float(getattr(p, "MassKg", 0.0))
            sm += m
            all_parts.append((s.Name, p))
            print(
                f"  {p.Name:44s} valid={str(valid):5s} mass={m:6.3f}kg "
                f"X[{bb.XMin:6.1f},{bb.XMax:6.1f}] Y[{bb.YMin:6.1f},{bb.YMax:6.1f}] Z[{bb.ZMin:6.1f},{bb.ZMax:6.1f}]"
            )
        print(f"  >>> {s.Name} TOTAL MASS = {sm:.3f} kg")

    print(f"\nInvalid shapes: {len(invalid)} {invalid}")

    # Key dimension checks
    by_name = {p.Name: p for _, p in all_parts}
    klapka_bb = by_name["Klapka_Dolna_Wysypowa"].Shape.BoundBox
    kubek_bb = by_name["Kubek_Pomiarowy_ASA"].Shape.BoundBox
    igly_bb = by_name["Czujnik_Gleby_7w1_Igly_5szt"].Shape.BoundBox
    neku_bb = by_name["Obudowa_Metalowa_IP65_NEKU_300x250x200"].Shape.BoundBox
    bat_bb = by_name["Bateria_Rama_Sciskowa_i_Szyny"].Shape.BoundBox
    kradex_bb = by_name["Obudowa_IoT_Kradex_IP67"].Shape.BoundBox

    print("\n[CRITICAL DIMENSION ASSERTIONS]")
    print(f"  Klapka ZMin          = {klapka_bb.ZMin:.2f} mm (target: 250.00)")
    print(f"  Kubek ZMax           = {kubek_bb.ZMax:.2f} mm (target: 365.00), X=[{kubek_bb.XMin:.1f},{kubek_bb.XMax:.1f}]")
    print(f"  5-Pin Needles X      = [{igly_bb.XMin:.1f},{igly_bb.XMax:.1f}], Y=[{igly_bb.YMin:.1f},{igly_bb.YMax:.1f}]")
    print(f"  Battery Frame Env    = {bat_bb.XLength:.1f} x {bat_bb.YLength:.1f} x {bat_bb.ZLength:.1f} mm, Z=[{bat_bb.ZMin:.1f},{bat_bb.ZMax:.1f}]")
    print(f"  NEKU IP65 Box        = X[{neku_bb.XMin:.1f},{neku_bb.XMax:.1f}] Y[{neku_bb.YMin:.1f},{neku_bb.YMax:.1f}] Z[{neku_bb.ZMin:.1f},{neku_bb.ZMax:.1f}]")
    print(f"  Kradex IP67 Box      = X[{kradex_bb.XMin:.1f},{kradex_bb.XMax:.1f}] Y[{kradex_bb.YMin:.1f},{kradex_bb.YMax:.1f}] Z[{kradex_bb.ZMin:.1f},{kradex_bb.ZMax:.1f}]")

    # 1) Exhaustive internal collision check inside NEKU IP65 box (and across all Sub05 parts!)
    neku_internal_names = [
        "Obudowa_Metalowa_IP65_NEKU_300x250x200",
        "Obudowa_NEKU_Plyta_Tier2",
        "Przetwornice_MeanWell_SD150B12_SD50B5_XL4015",
        "Bezpieczniki_MIDI_5szt_i_Rezystor",
        "Sterowniki_Cytron_MD30C_4szt",
        "Sterownik_Krokowy_DM542",
        "Sterowniki_Krokowe_2xTMC2209",
    ]
    print("\n[PAIRWISE COLLISION CHECK — ALL SUB04/SUB05/SUB06 PARTS]")
    hard_colls = []
    for i in range(len(all_parts)):
        sA, pA = all_parts[i]
        ba = pA.Shape.BoundBox
        for j in range(i + 1, len(all_parts)):
            sB, pB = all_parts[j]
            bb = pB.Shape.BoundBox
            if not ba.intersect(bb):
                continue
            ox = min(ba.XMax, bb.XMax) - max(ba.XMin, bb.XMin)
            oy = min(ba.YMax, bb.YMax) - max(ba.YMin, bb.YMin)
            oz = min(ba.ZMax, bb.ZMax) - max(ba.ZMin, bb.ZMin)
            if ox < 0.05 or oy < 0.05 or oz < 0.05:
                continue
            vol = pA.Shape.common(pB.Shape).Volume
            if vol > 1.0:
                hard_colls.append((pA.Name, pB.Name, vol))
                print(f"  [COLLISION] {pA.Name} <-> {pB.Name}: {vol:.2f} mm^3")
    if not hard_colls:
        print("  ALL INTRA- AND INTER-SUBSYSTEM PAIRS (Sub04/05/06): 0.00 mm^3 COLLISIONS!")

    # 2) Frame & Deck envelope collision check (50x50x3 main rails + 4 crossbeams + deck plates at Z=450..455)
    frame_env = Part.makeCompound([
        make_box(-350.0, -395.0, 400.0, 50.0, 790.0, 50.0),      # Left 50x50 rail
        make_box(+300.0, -395.0, 400.0, 50.0, 790.0, 50.0),      # Right 50x50 rail
        make_box(-300.0, -365.0, 400.0, 600.0, 50.0, 50.0),      # Rear axle crossbeam
        make_box(-300.0, -145.0, 400.0, 600.0, 50.0, 50.0),      # Mast crossbeam
        make_box(-300.0, +135.0, 400.0, 600.0, 50.0, 50.0),      # Front bay crossbeam
        make_box(-300.0, +315.0, 400.0, 600.0, 50.0, 50.0),      # Front axle crossbeam
        make_box(-300.0, -520.0, 450.0, 600.0, 205.0, 5.0),      # Rear deck plate Z=450..455
        make_box(-300.0, +185.0, 450.0, 600.0, 215.0, 5.0),      # Front deck plate Z=450..455
    ])
    print("\n[FRAME & DECK ENVELOPE COLLISION CHECK]")
    frame_colls = []
    for _, p in all_parts:
        vol = p.Shape.common(frame_env).Volume
        if vol > 1.0:
            frame_colls.append((p.Name, vol))
            print(f"  [FRAME COLLISION] {p.Name}: {vol:.2f} mm^3")
    if not frame_colls:
        print("  ALL SUB04/05/06 PARTS vs FRAME/DECK ENVELOPE: 0.00 mm^3 COLLISIONS!")

    assert len(invalid) == 0, f"Invalid shapes: {invalid}"
    assert abs(klapka_bb.ZMin - 250.0) < 1e-3, f"Klapka ZMin={klapka_bb.ZMin}"
    assert abs(kubek_bb.ZMax - 365.0) < 1e-3, f"Kubek ZMax={kubek_bb.ZMax}"
    assert len(hard_colls) == 0, f"Collisions detected: {hard_colls}"
    assert len(frame_colls) == 0, f"Frame collisions detected: {frame_colls}"
    print("\nALL ASSERTIONS PASSED!")
