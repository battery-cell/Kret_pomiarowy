"""
Watertight Conformal Multi-Material FEM Geometry Builders & Deterministic Face Classifiers
for Kret Pomiarowy V4 Full Stress Simulation Suite.

Builds 3 high-fidelity conformal CompSolid models directly from the verified parametric CAD (cad_v4/):
  1. Chassis_CompSolid (S355J2H + Al 5754-H22):
     Main 50x50x3 chassis + 40x40x2 triangulated mast pyramid + 6mm gussets + 8mm/6mm portal drop-pods
     + transverse inverted-U arches + 6mm mast backplate + 3mm swept skid plates + 6mm cup subframe
     + Al 5754 battery cradle, cantilevered rear IP65 tray, front IoT deck.
  2. ZProbe_CompSolid (Al 7075-T6 + AISI 304 + Hardox 450):
     Wide-span (200mm) Z-axis probe carriage & clamp collar + TR20x4 nut housing + 60x40x2 stainless probe
     + Hardox 450 beveled cutting tip, positioned at exact full 20 cm soil plunge depth (Z_tip = -200 mm).
  3. DriveAxle_CompSolid (C45 Steel + S355/Hub Steel):
     Single-corner (FR) Ø25x201mm C45 axle with DIN 6885 8x7 keyways + Taper-Lock 1210-25 + SM 12 hub
     + Ø150x8mm S355 wheel adapter disc with centering spigot & 3x M10 wheel stud bores (true PCD 87.76mm).
"""

import math
import os
import sys

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAD_V4_DIR = os.path.join(PROJECT_DIR, "cad_v4")
if CAD_V4_DIR not in sys.path:
    sys.path.insert(0, CAD_V4_DIR)

import FreeCAD as App
import Part
import BOPTools.SplitFeatures

import params as P
import sub01_underchassis_frame
import sub02_underchassis_drivetrain
import sub03_probe_mast_v4
import sub04_cup_and_electronics_v4


def _make_dir_axes(doc):
    """Create tiny hidden unit-direction helper edges so ConstraintForce retains exact vector on recompute."""
    axes = {}
    specs = {
        "Dir_X": (App.Vector(0, 0, 0), App.Vector(100, 0, 0)),
        "Dir_Y": (App.Vector(0, 0, 0), App.Vector(0, 100, 0)),
        "Dir_Z": (App.Vector(0, 0, 0), App.Vector(0, 0, 100)),
        # Oblique rock strike on 35-deg front skid ramp: rearward (-Y) & upward (+Z)
        "Dir_SkidImpact": (App.Vector(0, 0, 0), App.Vector(0, -81.915, 57.358)),
        # Combined axial (+1500Z) + rock side-deflection (-300Y) vector for Z-probe tip
        "Dir_PlungeRockY": (App.Vector(0, 0, 0), App.Vector(0, -19.612, 98.058)),
    }
    for name, (p0, p1) in specs.items():
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = Part.makeLine(p0, p1)
        if App.GuiUp and obj.ViewObject:
            obj.ViewObject.Visibility = False
        axes[name] = obj
    return axes


def _face_normal_at_center(face):
    try:
        u0, u1, v0, v1 = face.ParameterRange
        n = face.normalAt(0.5 * (u0 + u1), 0.5 * (v0 + v1))
        if n.Length > 1e-9:
            n.normalize()
            return n
    except Exception:
        pass
    return App.Vector(0, 0, 0)


# ==============================================================================
# MODEL 1: FULL MULTI-MATERIAL STRUCTURAL CHASSIS + PORTALS + MAST + AL TRAYS
# ==============================================================================

def build_chassis_compsolid(doc):
    """Build watertight conformal CompSolid of the entire Kret V4 primary structure + Al 5754 trays."""
    src_name = "_KretV4_FEA_SrcChassis"
    if src_name in App.listDocuments():
        App.closeDocument(src_name)
    src = App.newDocument(src_name, hidden=True)
    sub01_underchassis_frame.build(src)
    sub02_underchassis_drivetrain.build(src)
    sub03_probe_mast_v4.build(src)
    sub04_cup_and_electronics_v4.build(src)
    src.recompute()

    # 1. Gather all welded/bolted S355 steel structural parts
    s355_part_names = [
        "Rama_Podwozia_S355_50x50x3",
        "Maszt_Kratownica_40x40x2",
        "Wezlowki_i_Polki_S355",
        "Portale_Kol_S355_8mm",
        "Plyta_Tylna_Masztu_S355_6mm",
        "Plyty_Slizgowe_Osi_S355_4mm",
        "Podrama_Komory_S355_6mm",
    ]
    s355_solids = []
    for pname in s355_part_names:
        o = src.getObject(pname)
        if o is None:
            raise RuntimeError(f"Missing expected S355 part: {pname}")
        s355_solids.extend(o.Shape.Solids)

    # 2. Add 4 localized TGR15R linear-rail load-transfer contact pads on the mast backplate front face
    #    at full-plunge carriage Z positions (Z_lo = 500, Z_hi = 700, X = +/-72, Y = -89..-84, 15x62mm)
    #    and 1 central boulder impact boss patch (X = [-80..+80], Y = 445..447, Z = 450..490) on front bumper
    #    so LC1 carriage moment couples & LC4 bumper impact apply to exact physical load footprints!
    for rx in (-P.RAIL_X_OFFSET, +P.RAIL_X_OFFSET):
        for rz in (500.0, 700.0):
            pad = P.make_box(rx - 7.5, P.Y_BACKPLATE_FRONT, rz - 31.0, 15.0, 5.0, 62.0)
            s355_solids.append(pad)

    bumper_pad = P.make_box(-80.0, 445.0, P.Z_DECK_TOP, 160.0, 2.0, P.PROF_UP)
    s355_solids.append(bumper_pad)

    # 8x planar gearbox mounting flange pads on inner faces (X=+/-176 -> +/-174) of the 4x motor bulkheads
    # centered at exact MY1016ZL upper (Z=235) & lower (Z=152) M6 bolt lines (exact 83.0 mm vertical couple arm!)
    for _tag, sx, y_ax, my_dir in sub02_underchassis_drivetrain.CORNERS:
        x0 = 174.0 if sx > 0 else -176.0
        yc_m = y_ax + my_dir * 15.0  # centered between -24.7 and +54.7 M6 bolt Y positions!
        for zm in (P.Z_AXLE + 55.0, P.Z_AXLE - 28.0):  # Z=235 & Z=152
            mpad = P.make_box(x0, yc_m - 42.0, zm - 12.0, 2.0, 84.0, 24.0)
            s355_solids.append(mpad)

    # Fuse all S355 steel solids cleanly with 0.05 mm fuzzy tolerance
    s355_fused = s355_solids[0].fuse(s355_solids[1:], 0.05).removeSplitter()

    # 3. Extract the 3 structural Al 5754 load-bearing trays (exclude the 4 non-structural wheel splash flaps)
    al_obj = src.getObject("Polki_i_Oslony_Al5754")
    al_trays = [
        s.copy() for s in al_obj.Shape.Solids
        if not (abs(s.BoundBox.XMin) > 340.0 or abs(s.BoundBox.XMax) > 340.0)
    ]

    App.closeDocument(src_name)

    # 4. Create clean Part::Feature inputs and BooleanFragments CompSolid for conformal multi-material mesh
    input_feats = []
    s355_feat_names = []
    al_feat_names = []

    for i, sol in enumerate(s355_fused.Solids):
        o = doc.addObject("Part::Feature", f"S355_Body_{i}")
        o.Shape = sol
        if App.GuiUp and o.ViewObject:
            o.ViewObject.Visibility = False
        input_feats.append(o)
        s355_feat_names.append(o.Name)

    for i, sol in enumerate(al_trays):
        o = doc.addObject("Part::Feature", f"Al5754_Tray_{i}")
        o.Shape = sol
        if App.GuiUp and o.ViewObject:
            o.ViewObject.Visibility = False
        input_feats.append(o)
        al_feat_names.append(o.Name)

    App.setActiveDocument(doc.Name)
    bf = BOPTools.SplitFeatures.makeBooleanFragments(name="Chassis_CompSolid")
    bf.Objects = input_feats
    bf.Mode = "CompSolid"
    bf.Tolerance = 0.05
    doc.recompute()

    if not bf.Shape.isValid():
        raise RuntimeError("Chassis_CompSolid is not valid!")

    # Identify Solid indices belonging to S355 vs Al 5754 by matching solid bounding boxes / centers
    s355_solid_refs = []
    al_solid_refs = []
    for idx, sol in enumerate(bf.Shape.Solids, 1):
        bb = sol.BoundBox
        # Al 5754 trays are specifically:
        #   - Battery cradle: Z=[390..437], X=[-168..168], Y=[-335..-105]
        #   - Rear IP65 tray: Z=[450..455], X=[-165..252], Y=[-522..-318]
        #   - Front IoT deck: Z=[450..455], X=[-275..160], Y=[160..402]
        is_al = (
            (bb.ZLength < 55.0 and bb.ZMin > 388.0 and bb.ZMax < 457.0 and bb.XMax < 260.0 and bb.XMin > -280.0
             and not (bb.YMin < -480.0 and bb.ZMax > 460.0))
        )
        if is_al:
            al_solid_refs.append(f"Solid{idx}")
        else:
            s355_solid_refs.append(f"Solid{idx}")

    axes = _make_dir_axes(doc)
    face_map = classify_chassis_faces(bf.Shape)

    return {
        "shape_obj": bf,
        "s355_solids": s355_solid_refs,
        "al_solids": al_solid_refs,
        "faces": face_map,
        "axes": axes,
    }


def classify_chassis_faces(shape):
    """Deterministically classify every boundary-condition and load-application face on Chassis_CompSolid."""
    fmap = {
        "ucf_bolts_FR": [],
        "ucf_bolts_FL": [],
        "ucf_bolts_RR": [],
        "ucf_bolts_RL": [],
        "ucf_bolts_all": [],
        "bk12_shim_front": [],
        "bk12_shim_top": [],
        "nema23_pedestal_top": [],
        "rail_pad_upper_front": [],
        "rail_pad_lower_front": [],
        "mast_backplate_front": [],
        "battery_floor": [],
        "rear_ip65_tray_top": [],
        "front_iot_deck_top": [],
        "cup_subframe_mount": [],
        "motor_bolts_FR_hi": [], "motor_bolts_FR_lo": [],
        "motor_bolts_FL_hi": [], "motor_bolts_FL_lo": [],
        "motor_bolts_RR_hi": [], "motor_bolts_RR_lo": [],
        "motor_bolts_RL_hi": [], "motor_bolts_RL_lo": [],
        "motor_bolts_all": [],
        "front_bumper_impact": [],
        "front_skid_ramp": [],
        "rl_pod_bottom_hang": [],
    }

    for idx, face in enumerate(shape.Faces, 1):
        fname = f"Face{idx}"
        bb = face.BoundBox
        c = face.CenterOfMass
        n = _face_normal_at_center(face)
        area = face.Area

        # 1. UCF205 M10 bolt holes (R = 6.0 mm, X in portal webs |x| in [277..373], Y=+/-340+/-35, Z=180+/-35)
        if hasattr(face.Surface, "Radius") and abs(face.Surface.Radius - 6.0) < 0.2:
            sc = face.Surface.Center
            if (275.0 < abs(c.x) < 375.0 and
                (abs(abs(sc.y) - 305.0) < 1.5 or abs(abs(sc.y) - 375.0) < 1.5) and
                (abs(sc.z - 145.0) < 1.5 or abs(sc.z - 215.0) < 1.5)):
                tag = ("F" if sc.y > 0 else "R") + ("R" if c.x > 0 else "L")
                fmap[f"ucf_bolts_{tag}"].append(fname)
                fmap["ucf_bolts_all"].append(fname)
                continue

        # 2. Motor bulkhead planar gearbox flange pads (X = +/-174.0, centered at Z=235 hi & Z=152 lo)
        if abs(abs(c.x) - 174.0) < 0.3 and bb.XLength < 0.5 and (abs(c.z - 235.0) < 3.0 or abs(c.z - 152.0) < 3.0) and area > 500.0:
            tag = ("F" if c.y > 0 else "R") + ("R" if c.x > 0 else "L")
            hl = "hi" if c.z > 190.0 else "lo"
            fmap[f"motor_bolts_{tag}_{hl}"].append(fname)
            fmap["motor_bolts_all"].append(fname)
            continue

        # 3. BK12 shim front face (Y = -83.0, Z = [1353..1381], X = [-30..+30]) & top face (Z = 1381)
        if abs(c.y - (-83.0)) < 0.3 and bb.YLength < 0.5 and 1350.0 < c.z < 1385.0 and abs(c.x) < 35.0:
            fmap["bk12_shim_front"].append(fname)
        if abs(c.z - 1381.0) < 0.5 and bb.ZLength < 0.5 and -89.5 < c.y < -82.5 and abs(c.x) < 32.0:
            fmap["bk12_shim_top"].append(fname)

        # 4. NEMA 23 top pedestal top face (Z = 1420.0, Y = [-89..-22])
        if abs(c.z - 1420.0) < 0.5 and bb.ZLength < 0.5 and c.y > -90.0 and area > 500.0:
            fmap["nema23_pedestal_top"].append(fname)

        # 5. Localized TGR15R carriage load-transfer pad front faces (Y = -84.0, X = +/-72, Z = 500 or 700)
        if abs(c.y - (-84.0)) < 0.3 and bb.YLength < 0.5 and abs(abs(c.x) - 72.0) < 3.0:
            if abs(c.z - 700.0) < 5.0:
                fmap["rail_pad_upper_front"].append(fname)
            elif abs(c.z - 500.0) < 5.0:
                fmap["rail_pad_lower_front"].append(fname)

        # 6. Mast backplate front face (Y = -89.0, large vertical face for distributed Z-mast static mass)
        if abs(c.y - (-89.0)) < 0.3 and bb.YLength < 0.5 and area > 5000.0:
            fmap["mast_backplate_front"].append(fname)

        # 7. Battery cradle inner floor (Z = 395.0, Y in [-315..-145], X in [-140..140])
        if abs(c.z - 395.0) < 0.5 and bb.ZLength < 0.5 and -316.0 < c.y < -144.0 and abs(c.x) < 142.0 and area > 2000.0:
            fmap["battery_floor"].append(fname)

        # 8. Rear IP65 Al5754 tray top face (Z = 455.0, Y in [-522..-318])
        if abs(c.z - 455.0) < 0.5 and bb.ZLength < 0.5 and bb.YMax <= -316.0 and area > 2000.0:
            fmap["rear_ip65_tray_top"].append(fname)

        # 9. Front IoT Al5754 deck top face (Z = 455.0, Y in [160..405])
        if abs(c.z - 455.0) < 0.5 and bb.ZLength < 0.5 and bb.YMin >= 158.0 and area > 2000.0:
            fmap["front_iot_deck_top"].append(fname)

        # 10. Cup subframe carrier plate (Podrama_Komory_S355_6mm around Y = 98..104, Z = 285..385)
        if 96.0 < c.y < 106.0 and 285.0 < c.z < 390.0 and bb.YLength < 1.0 and area > 2000.0:
            fmap["cup_subframe_mount"].append(fname)

        # 11. Front bumper boulder impact pad front face (Y = 447.0, X in [-80..80], Z in [450..490])
        if abs(c.y - 447.0) < 0.3 and bb.YLength < 0.5 and abs(c.x) < 82.0 and 448.0 < c.z < 492.0:
            fmap["front_bumper_impact"].append(fname)

        # 12. Front swept 35-deg skid plate front ramp (bottom-facing sloped face at Y > 405, Z in [127..177])
        if c.y > 405.0 and 126.0 < c.z < 178.0 and abs(c.x) < 186.0 and n.y > 0.4 and n.z < -0.5 and area > 2000.0:
            fmap["front_skid_ramp"].append(fname)

        # 13. RL portal drop-pod bottom tie-bar underside (for hanging wheel weight in LC3 3-wheel twist)
        if abs(c.z - 118.0) < 0.5 and bb.ZLength < 0.5 and c.x < -270.0 and c.y < -300.0 and area > 1000.0:
            fmap["rl_pod_bottom_hang"].append(fname)

    return fmap


# ==============================================================================
# MODEL 2: HIGH-RES Z-PROBE CARRIAGE + 60x40x2 STAINLESS PROBE + HARDOX TIP
# ==============================================================================

def build_zprobe_compsolid(doc, z_stroke=-600.0):
    """
    Build exact 3-material conformal CompSolid of the Z-axis probe carriage (Al 7075-T6),
    60x40x2 stainless probe tube (AISI 304), and replaceable beveled cutting tip (Hardox 450),
    positioned at exact full 20 cm soil plunge depth (z_stroke = -600 mm -> tip at Z = -200 mm).
    """
    src_name = "_KretV4_FEA_SrcZProbe"
    if src_name in App.listDocuments():
        App.closeDocument(src_name)
    src = App.newDocument(src_name, hidden=True)
    sub03_probe_mast_v4.build(src)
    src.recompute()

    car_shape = src.getObject("Plyta_Wozka_Z_i_Uchwyt_Probnika").Shape.copy()
    nutblk_shape = src.getObject("Blok_Mocujacy_Nakretki_TR20x4").Shape.copy()
    probe_shape = src.getObject("Probnik_Nierdzewny_60x40x2_304").Shape.copy()
    tip_all = src.getObject("Grot_Tnacy_Wymienny_Hardox_304").Shape.copy()
    tip_main = max(tip_all.Solids, key=lambda s: s.Volume).copy()
    App.closeDocument(src_name)

    # Close the 0.2 mm assembly slip gap inside the probe clamp collar (Z=[795..845]) so Al 7075 collar
    # clamps conformally onto the outer wall of the 60x40x2 AISI 304 probe tube (exact bolted clamp behavior!)
    collar_fill = P.make_box(-30.5, P.Y_PROBE - 20.5, 795.0, 61.0, 41.0, 45.0).cut(
        P.make_box(-30.0, P.Y_PROBE - 20.0, 794.0, 60.0, 40.0, 47.0)
    )
    al7075_body = car_shape.fuse(nutblk_shape, 0.05).fuse(collar_fill, 0.05).removeSplitter()

    # Close the 0.3 mm radial spigot gap between Hardox cutting tip spigot (Z=[440..458]) & probe inner wall
    # so the 4x M5 bolted lap joint transfers full shear & bending conformally
    spigot_sleeve = P.make_box(-28.0, P.Y_PROBE - 18.0, 440.0, 56.0, 36.0, 18.0).cut(
        P.make_box(-26.8, P.Y_PROBE - 16.8, 439.0, 53.6, 33.6, 20.0)
    )
    tip_body = tip_main.fuse(spigot_sleeve, 0.05).removeSplitter()

    # Translate all 3 bodies to exact full 20 cm soil plunge depth (z_stroke = -600 mm -> tip at Z = -200 mm!)
    shift = App.Placement(App.Vector(0.0, 0.0, z_stroke), App.Rotation())
    for s in (al7075_body, probe_shape, tip_body):
        s.Placement = shift

    o_al = doc.addObject("Part::Feature", "ZProbe_Al7075_Carriage")
    o_al.Shape = al7075_body
    o_304 = doc.addObject("Part::Feature", "ZProbe_AISI304_Tube")
    o_304.Shape = probe_shape
    o_hd = doc.addObject("Part::Feature", "ZProbe_Hardox450_Tip")
    o_hd.Shape = tip_body
    for o in (o_al, o_304, o_hd):
        if App.GuiUp and o.ViewObject:
            o.ViewObject.Visibility = False

    App.setActiveDocument(doc.Name)
    bf = BOPTools.SplitFeatures.makeBooleanFragments(name="ZProbe_CompSolid")
    bf.Objects = [o_al, o_304, o_hd]
    bf.Mode = "CompSolid"
    bf.Tolerance = 0.05
    doc.recompute()

    if not bf.Shape.isValid():
        raise RuntimeError("ZProbe_CompSolid is not valid!")

    # Identify exact Solid indices by Z bounding box (at z_stroke = -600: tip Z=-200..-142, tube Z=-160..240, carriage Z=195..733)
    al_sols, ss_sols, hd_sols = [], [], []
    for idx, sol in enumerate(bf.Shape.Solids, 1):
        zc = sol.BoundBox.Center.z
        if zc > z_stroke + 850.0:
            al_sols.append(f"Solid{idx}")
        elif zc < z_stroke + 440.0:
            hd_sols.append(f"Solid{idx}")
        else:
            ss_sols.append(f"Solid{idx}")

    # Classify exact BC & load faces
    fmap = {
        "tgh_riser_pads": [],
        "tr20_nut_seat_top": [],
        "cutting_edge_faces": [],
    }
    z_nut_seat = P.Z_NUT_RETRACTED + 22.0 - 12.0 + z_stroke  # Top of Al 7075 nut block where Ø55 bronze flange seats!
    z_tip = P.Z_PROBE_TIP_RETRACTED + z_stroke               # -200.0 mm

    for idx, face in enumerate(bf.Shape.Faces, 1):
        fname = f"Face{idx}"
        bb = face.BoundBox
        c = face.CenterOfMass
        n = _face_normal_at_center(face)

        # 4x TGH15CA riser pad rear mounting faces at Y = Y_TGH_FACE (-61.0 mm)
        if abs(c.y - P.Y_TGH_FACE) < 0.3 and bb.YLength < 0.5 and abs(abs(c.x) - P.RAIL_X_OFFSET) < 18.0 and face.Area > 500.0:
            fmap["tgh_riser_pads"].append(fname)

        # Top flange seat face of Al 7075 TR20x4 nut housing block (Z = z_nut_seat = 610 mm)
        if abs(c.z - z_nut_seat) < 0.5 and bb.ZLength < 0.5 and abs(c.x) < 33.0 and -85.0 < c.y < -29.0 and face.Area > 300.0:
            fmap["tr20_nut_seat_top"].append(fname)

        # Beveled lower knife-edge faces of Hardox cutting tip (Z in [z_tip .. z_tip + 8.5])
        if bb.ZMin < z_tip + 1.0 and bb.ZMax < z_tip + 9.0 and n.z < -0.1:
            fmap["cutting_edge_faces"].append(fname)

    axes = _make_dir_axes(doc)
    return {
        "shape_obj": bf,
        "al7075_solids": al_sols,
        "aisi304_solids": ss_sols,
        "hardox_solids": hd_sols,
        "faces": fmap,
        "axes": axes,
    }


# ==============================================================================
# MODEL 3: HIGH-RES DRIVE AXLE (C45 Ø25mm) + SM12/TAPER-LOCK + S355 WHEEL ADAPTER
# ==============================================================================

def build_axle_compsolid(doc):
    """
    Build exact high-resolution single-corner (FR, +X, +Y_FRONT) 2-material conformal CompSolid:
      - C45 Steel Ø25 x 201 mm axle (X = 241..442) with exact DIN 6885 8x7 keyways & partitioned
        UCF205 inner (X=287.7..321.8) and outer (X=328.2..362.3) bearing journal cylindrical faces
      - S355/Hub Steel Taper-Lock 1210-25 + SM 12 flanged hub + Ø150x8mm wheel adapter disc
        with centering spigot & 3x M10 wheel stud bores on true PCD = 87.76 mm (0/120/240 deg).
    """
    yc = P.Y_FRONT   # +340.0
    zc = P.Z_AXLE    # +180.0
    r_ax = P.AXLE_DIA / 2.0  # 12.5 mm

    # 1. C45 Ø25 axle partitioned cleanly into cylindrical bands along X:
    #      [241.0..276.0] : GH 28/38 jaw-coupling hub seat (pure torque reaction U_theta=0, bending FREE!)
    #      [276.0..297.7] : inboard transition
    #      [297.7..311.8] : inner UCF205 self-aligning ball-bearing raceway band (14.1 mm centered on bearing)
    #      [311.8..338.2] : inter-bearing span
    #      [338.2..352.3] : outer UCF205 self-aligning ball-bearing raceway band (14.1 mm centered on bearing)
    #      [352.3..442.0] : cantilevered wheel-hub overhang into Taper-Lock 1210-25 / SM 12
    #    Includes real DIN 6885 8x4mm keyway (X=242..275) with rounded end-mill runouts (R=4mm)!
    kw_gh = P.make_box(246.0, yc - 4.0, zc + r_ax - 4.0, 25.0, 8.0, 6.0).fuse(
        Part.makeCylinder(4.0, 6.0, App.Vector(246.0, yc, zc + r_ax - 4.0), App.Vector(0, 0, 1))
    ).fuse(
        Part.makeCylinder(4.0, 6.0, App.Vector(271.0, yc, zc + r_ax - 4.0), App.Vector(0, 0, 1))
    )

    x_splits = [P.X_AXLE_IN, 276.0, 297.7, 311.8, 338.2, 352.3, P.X_AXLE_OUT]
    seg_sols = []
    for xa, xb in zip(x_splits[:-1], x_splits[1:]):
        seg = Part.makeCylinder(r_ax, xb - xa, App.Vector(xa, yc, zc), App.Vector(1, 0, 0))
        if xa < 275.5:
            seg = seg.cut(kw_gh)
        seg_sols.append(seg)
    axle_partitioned = seg_sols[0].fuse(seg_sols[1:], 0.01)

    # 2. Combined SM 12 + Taper-Lock 1210-25 + Ø150x8mm S355 Wheel Adapter Disc (exact locked taper assembly!)
    r_sm_boss = P.SM12_BOSS_OD / 2.0      # 40.0
    r_sm_flange = P.SM12_FLANGE_OD / 2.0  # 60.0
    sm12_e = 6.75
    x_sm_fl_in = P.X_ADAPTER_IN - sm12_e  # 429.25

    hub_boss = Part.makeCylinder(r_sm_boss, x_sm_fl_in - P.X_SM12_IN, App.Vector(P.X_SM12_IN, yc, zc), App.Vector(1, 0, 0))
    hub_flange = Part.makeCylinder(r_sm_flange, sm12_e, App.Vector(x_sm_fl_in, yc, zc), App.Vector(1, 0, 0))
    adapter_disc = Part.makeCylinder(P.ADAPTER_OD / 2.0, P.ADAPTER_THK, App.Vector(P.X_ADAPTER_IN, yc, zc), App.Vector(1, 0, 0))
    spigot = Part.makeCylinder(P.RIM_BORE / 2.0 - 0.1, 8.0, App.Vector(P.X_RIM_MOUNT_FACE, yc, zc), App.Vector(1, 0, 0))

    hub_adapter = hub_boss.fuse(hub_flange).fuse(adapter_disc).fuse(spigot)
    # Exact Ø25.00 mm bore matching C45 axle (zero gap -> conformal Taper-Lock clamped interface!)
    hub_adapter = hub_adapter.cut(
        Part.makeCylinder(r_ax, 50.0, App.Vector(P.X_SM12_IN - 2.0, yc, zc), App.Vector(1, 0, 0))
    )
    # 3x Ø10.5 mm M10 wheel stud bolt holes on verified TRUE PCD = 87.76 mm (0/120/240 deg)
    r_pcd = P.RIM_TRUE_PCD / 2.0
    for i in range(3):
        ang = math.radians(120.0 * i)
        by = yc + r_pcd * math.cos(ang)
        bz = zc + r_pcd * math.sin(ang)
        hub_adapter = hub_adapter.cut(
            Part.makeCylinder(5.25, P.ADAPTER_THK + 4.0, App.Vector(P.X_ADAPTER_IN - 2.0, by, bz), App.Vector(1, 0, 0))
        )
    # Add 2 semicircular upper/lower load pads (0.5mm flush rings on X=444..444.5) at Z > zc and Z < zc
    # so the wheel overturning camber moment (80.5 Nm) applies cleanly as an opposing +X / -X rim-face force couple!
    ring_out = Part.makeCylinder(68.0, 0.5, App.Vector(P.X_RIM_MOUNT_FACE, yc, zc), App.Vector(1, 0, 0)).cut(
        Part.makeCylinder(32.0, 2.0, App.Vector(P.X_RIM_MOUNT_FACE - 0.5, yc, zc), App.Vector(1, 0, 0))
    )
    pad_top = ring_out.common(P.make_box(P.X_RIM_MOUNT_FACE - 1.0, yc - 80.0, zc + 10.0, 3.0, 160.0, 80.0))
    pad_bot = ring_out.common(P.make_box(P.X_RIM_MOUNT_FACE - 1.0, yc - 80.0, zc - 90.0, 3.0, 160.0, 80.0))
    # Cut stud holes through pads too
    for i in range(3):
        ang = math.radians(120.0 * i)
        by = yc + r_pcd * math.cos(ang)
        bz = zc + r_pcd * math.sin(ang)
        hole = Part.makeCylinder(5.25, 4.0, App.Vector(P.X_RIM_MOUNT_FACE - 1.0, by, bz), App.Vector(1, 0, 0))
        pad_top = pad_top.cut(hole)
        pad_bot = pad_bot.cut(hole)

    hub_adapter = hub_adapter.fuse(pad_top).fuse(pad_bot).removeSplitter()

    o_ax = doc.addObject("Part::Feature", "Axle_C45_fi25")
    o_ax.Shape = axle_partitioned
    o_hub = doc.addObject("Part::Feature", "Hub_SM12_Adapter_S355")
    o_hub.Shape = hub_adapter
    for o in (o_ax, o_hub):
        if App.GuiUp and o.ViewObject:
            o.ViewObject.Visibility = False

    App.setActiveDocument(doc.Name)
    bf = BOPTools.SplitFeatures.makeBooleanFragments(name="DriveAxle_CompSolid")
    bf.Objects = [o_ax, o_hub]
    bf.Mode = "CompSolid"
    bf.Tolerance = 0.01
    doc.recompute()

    if not bf.Shape.isValid():
        raise RuntimeError("DriveAxle_CompSolid is not valid!")

    c45_sols, s355_sols = [], []
    for idx, sol in enumerate(bf.Shape.Solids, 1):
        if sol.BoundBox.XMin < 390.0:
            c45_sols.append(f"Solid{idx}")
        else:
            s355_sols.append(f"Solid{idx}")

    # Classify exact faces
    fmap = {
        "ucf_in_journal": [],
        "ucf_out_journal": [],
        "gh_coupling_cyl": [],
        "gh_keyway_walls": [],
        "gh_end_face": [],
        "rim_pad_top": [],
        "rim_pad_bot": [],
        "stud_holes": [],   # list of (fname, y, z)
        "rim_face_all": [],
    }

    for idx, face in enumerate(bf.Shape.Faces, 1):
        fname = f"Face{idx}"
        bb = face.BoundBox
        c = face.CenterOfMass

        # Cylindrical seats on Ø25 axle (R = 12.5 mm)
        if hasattr(face.Surface, "Radius") and abs(face.Surface.Radius - r_ax) < 0.15:
            if 240.5 < bb.XMin and bb.XMax < 276.5:
                fmap["gh_coupling_cyl"].append(fname)
                continue
            if 297.0 < bb.XMin and bb.XMax < 312.5:
                fmap["ucf_in_journal"].append(fname)
                continue
            if 337.5 < bb.XMin and bb.XMax < 353.0:
                fmap["ucf_out_journal"].append(fname)
                continue

        # GH 28/38 keyway side walls (X in [242..275], Y = yc +/- 4.0)
        if 241.5 < bb.XMin and bb.XMax < 275.5 and abs(abs(c.y - yc) - 4.0) < 0.3 and bb.YLength < 0.3:
            fmap["gh_keyway_walls"].append(fname)
            continue

        # GH 28/38 shaft end face (X = 241.0)
        if abs(c.x - P.X_AXLE_IN) < 0.2 and bb.XLength < 0.2:
            fmap["gh_end_face"].append(fname)
            continue

        # Upper & lower rim-face overturning moment load pads (X = 444.5)
        if abs(c.x - (P.X_RIM_MOUNT_FACE + 0.5)) < 0.2 and bb.XLength < 0.2 and face.Area > 200.0:
            if c.z > zc:
                fmap["rim_pad_top"].append(fname)
            else:
                fmap["rim_pad_bot"].append(fname)
            fmap["rim_face_all"].append(fname)
            continue

        # 3x M10 wheel stud bores (R = 5.25 mm at X in [435..445])
        if hasattr(face.Surface, "Radius") and abs(face.Surface.Radius - 5.25) < 0.2 and c.x > 434.0:
            sc = face.Surface.Center
            fmap["stud_holes"].append((fname, sc.y, sc.z))
            continue

    axes = _make_dir_axes(doc)
    # Add 3 exact tangential direction helper edges for the 3 M10 wheel studs (pure drive torque!)
    for i, (fname, sy, sz) in enumerate(fmap["stud_holes"]):
        dy = sy - yc
        dz = sz - zc
        r = math.hypot(dy, dz)
        # Unit tangent vector in YZ plane for +X right-hand torque: t = (0, -dz/r, +dy/r)
        ty, tz = -dz / r, +dy / r
        o = doc.addObject("Part::Feature", f"Dir_StudTan_{i}")
        o.Shape = Part.makeLine(App.Vector(0, 0, 0), App.Vector(0, 100.0 * ty, 100.0 * tz))
        if App.GuiUp and o.ViewObject:
            o.ViewObject.Visibility = False
        axes[f"Dir_StudTan_{i}"] = o

    return {
        "shape_obj": bf,
        "c45_solids": c45_sols,
        "s355_solids": s355_sols,
        "faces": fmap,
        "axes": axes,
    }
