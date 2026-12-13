#!/usr/bin/env python3
"""
Builds the native FreeCAD Assembly Workbench working assembly for
Kret Pomiarowy V4 (Under-Chassis):
  - 12 kinematic App::Part bodies directly inside Assembly::AssemblyObject
  - 1 GroundedJoint + 11 real OndselSolver kinematic joints (Revolute & Slider)
    with physical travel limits (Z: -600..0 mm, Plunger: -355..0 mm, Cup X: -95..+102 mm, Flap: -88..0 deg)
  - Dynamic lower/upper HGR15 accordion bellows + toggleable translucent Soil Ground Plane (Z=0)
  - Saves /home/lemon/freecadprojects/Kret_pomiarowy/Kret_Pomiarowy_V4_WorkingAssembly.FCStd

Run inside FreeCAD GUI (via MCP execute_python_file or Macro).
"""

import os
import sys
import math
import importlib

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import FreeCAD as App
import FreeCADGui as Gui
import Part
import JointObject

import params
import sub01_underchassis_frame
import sub02_underchassis_drivetrain
import sub03_probe_mast_v4
import sub04_cup_and_electronics_v4

for _m in (params, sub01_underchassis_frame, sub02_underchassis_drivetrain,
           sub03_probe_mast_v4, sub04_cup_and_electronics_v4):
    importlib.reload(_m)


def _apply_style(obj, rgb, trans=0):
    if not hasattr(obj, "VisualColor"):
        obj.addProperty("App::PropertyFloatList", "VisualColor", "Display", "RGB color")
    obj.VisualColor = [float(rgb[0]), float(rgb[1]), float(rgb[2])]
    if not hasattr(obj, "VisualTransparency"):
        obj.addProperty("App::PropertyInteger", "VisualTransparency", "Display", "Transparency")
    obj.VisualTransparency = int(trans)
    if App.GuiUp and hasattr(obj, "ViewObject") and obj.ViewObject:
        obj.ViewObject.ShapeColor = (float(rgb[0]), float(rgb[1]), float(rgb[2]))
        obj.ViewObject.Transparency = int(trans)


def _add_feat(part_grp, name, label, shape, rgb, trans=0):
    obj = part_grp.newObject("Part::Feature", name)
    obj.Label = label
    obj.Shape = shape
    _apply_style(obj, rgb, trans)
    return obj


def _split_quadrants(shape):
    """Split a 4-corner compound into FR (+,+), FL (-,+), RR (+,-), RL (-,-) by solid center."""
    buckets = {"FR": [], "FL": [], "RR": [], "RL": []}
    for sol in shape.Solids:
        c = sol.BoundBox.Center
        key = ("F" if c.y >= 0.0 else "R") + ("R" if c.x >= 0.0 else "L")
        buckets[key].append(sol)
    return {k: Part.makeCompound(v) for k, v in buckets.items() if v}


def _add_joint(jg, name, label, jtype_idx, part1, part2, origin, axis_vec,
               len_limits=None, ang_limits=None, hide_jcs=True):
    """Create a native FreeCAD Assembly Joint with detached explicit world-aligned JCS."""
    j = jg.newObject("App::FeaturePython", name)
    j.Label = label
    JointObject.Joint(j, jtype_idx)
    if App.GuiUp and j.ViewObject:
        JointObject.ViewProviderJoint(j.ViewObject)
        if hide_jcs:
            j.ViewObject.Visibility = False

    rot = App.Rotation(App.Vector(0, 0, 1), App.Vector(*axis_vec))
    plc = App.Placement(App.Vector(*origin), rot)

    j.Reference1 = (part1, [""])
    j.Reference2 = (part2, [""])
    j.Detach1 = True
    j.Detach2 = True
    j.Placement1 = plc
    j.Placement2 = plc

    if len_limits is not None:
        j.EnableLengthMin = True
        j.EnableLengthMax = True
        j.LengthMin = float(len_limits[0])
        j.LengthMax = float(len_limits[1])
    if ang_limits is not None:
        j.EnableAngleMin = True
        j.EnableAngleMax = True
        j.AngleMin = float(ang_limits[0])
        j.AngleMax = float(ang_limits[1])
    return j


def build_working_assembly(save_path=None):
    # 1. Build source geometry in a temporary hidden document
    src_name = "_KretV4_SrcTemp"
    if src_name in App.listDocuments():
        App.closeDocument(src_name)
    src = App.newDocument(src_name, hidden=True)
    sub01_underchassis_frame.build(src)
    sub02_underchassis_drivetrain.build(src)
    sub03_probe_mast_v4.build(src)
    sub04_cup_and_electronics_v4.build(src)
    src.recompute()

    src_map = {}
    for o in src.Objects:
        if o.isDerivedFrom("Part::Feature") and not o.Shape.isNull():
            rgb = list(getattr(o, "VisualColor", [0.6, 0.6, 0.65]))
            tr = int(getattr(o, "VisualTransparency", 0))
            src_map[o.Name] = (o.Label, o.Shape.copy(), rgb, tr)

    App.closeDocument(src_name)

    # 2. Create clean Working Assembly document
    doc_name = "Kret_Pomiarowy_V4_WorkingAssembly"
    for dn in list(App.listDocuments().keys()):
        if "Kret_Pomiarowy" in dn:
            App.closeDocument(dn)

    doc = App.newDocument(doc_name)
    asm = doc.addObject("Assembly::AssemblyObject", "Kret_Pomiarowy_V4_Assembly")
    asm.Label = "Kret_Pomiarowy_V4_WorkingAssembly"
    jg = asm.newObject("Assembly::JointGroup", "Joints")

    # Create the 12 kinematic App::Part bodies directly inside Assembly
    p_chassis = asm.newObject("App::Part", "Chassis_Grounded")
    p_chassis.Label = "00_Chassis_Static_Grounded"

    p_wheels = {}
    for idx, tag in enumerate(["FR", "FL", "RR", "RL"], 1):
        pw = asm.newObject("App::Part", f"Wheel_{tag}")
        pw.Label = f"0{idx}_Wheel_{tag}_Revolute"
        p_wheels[tag] = pw

    p_z_screw = asm.newObject("App::Part", "Z_Leadscrew_TR20x4")
    p_z_screw.Label = "05_Z_Leadscrew_TR20x4_Revolute"

    p_z_car = asm.newObject("App::Part", "Z_Carriage_Probe")
    p_z_car.Label = "06_Z_Carriage_Probe_Slider"

    p_pl_screw = asm.newObject("App::Part", "Plunger_Leadscrew_TR8x2")
    p_pl_screw.Label = "07_Plunger_TR8x2_Revolute"

    p_pl_rod = asm.newObject("App::Part", "Plunger_Rod_Brush")
    p_pl_rod.Label = "08_Plunger_Rod_Brush_Slider"

    p_cup_screw = asm.newObject("App::Part", "Cup_Leadscrew_TR8x4")
    p_cup_screw.Label = "09_Cup_X_Leadscrew_TR8x4_Revolute"

    p_cup_shuttle = asm.newObject("App::Part", "Cup_Shuttle_X")
    p_cup_shuttle.Label = "10_Cup_Shuttle_Slider"

    p_cup_flap = asm.newObject("App::Part", "Cup_Dump_Flap")
    p_cup_flap.Label = "11_Cup_DumpFlap_Revolute"

    # 3. Route every part cleanly into its kinematic body
    rotating_wheel_parts = {
        "Opony_ATV_145_70_6",
        "Felgi_6cali_ATV",
        "Adaptery_Kol_S355_fi150_4szt",
        "Piasty_SM12_TaperLock1210_4szt",
        "Osie_C45_fi25_4szt",
        "Sprzegla_Klowe_GH28_38_4szt",
        "Wkladki_GH28_38_92ShA",
    }
    z_screw_parts = {
        "Sruba_Trapezowa_TR20x4_880mm",
        "Sprzeglo_JM20C_8_10_Z",
        "Wkladka_JM20C_98ShA_Z",
    }
    z_carriage_parts = {
        "Wozki_TGH15CA_4szt",
        "Nakretka_Trapezowa_Braz_TR20x4",
        "Blok_Mocujacy_Nakretki_TR20x4",
        "Plyta_Wozka_Z_i_Uchwyt_Probnika",
        "Probnik_Nierdzewny_60x40x2_304",
        "Grot_Tnacy_Wymienny_Hardox_304",
        "Lozyska_KFL08_2szt",
        "Silnik_NEMA17_Tloczek",
        "Enkoder_AS5048A_Tloczek",
        "Krankowki_Indukcyjne_LJ12A3_Tloczek_2szt",
    }
    plunger_screw_parts = {
        "Sruba_Trapezowa_TR8x2_400mm",
        "Sprzeglo_JM20C_5_8_Tloczek",
        "Wkladka_JM20C_98ShA_Tloczek",
    }
    plunger_rod_parts = {
        "Tloczek_POM_C",
        "Szczotka_Czyszczaca_Nylon",
        "Popychacze_Tloczka_304_2szt",
        "Nakretka_Trapezowa_Mosiadz_TR8x2",
    }
    cup_screw_parts = {
        "Naped_X_TR8x4_Sruba",
        "Naped_X_Sprzeglo_JM20C",
        "Naped_X_Sprzeglo_JM20C_Wkladka",
    }
    cup_shuttle_parts = {
        "Wozki_MGN12H_2szt",
        "Saneczki_Kubka",
        "Naped_X_TR8x4_Nakretka_Braz",
        "Belka_Tensometryczna_NA27_5kg",
        "Wzmacniacz_HX711_PCB",
        "Kubek_Pomiarowy_ASA",
        "Membrana_Silikonowa_2mm",
        "Serwo_Klapki_DS3225",
    }
    cup_flap_parts = {"Klapka_Dolna_Wysypowa"}

    for name, (label, shp, rgb, tr) in src_map.items():
        if name in rotating_wheel_parts:
            quads = _split_quadrants(shp)
            for tag, qshp in quads.items():
                _add_feat(p_wheels[tag], f"{name}_{tag}", f"{label}_{tag}", qshp, rgb, tr)
        elif name == "Rama_Napedu_Tloczka_i_Prowadnice":
            # Split static tower + twin guide rods vs moving crosshead block (Z=[1176..1196])
            tower_sols, xhead_sols = [], []
            for sol in shp.Solids:
                bb = sol.BoundBox
                if bb.ZLength < 40.0 and bb.ZMin > 1100.0:
                    xhead_sols.append(sol)
                else:
                    tower_sols.append(sol)
            if tower_sols:
                _add_feat(p_z_car, "Rama_Napedu_Tloczka", "Rama i prowadnice tloczka",
                          Part.makeCompound(tower_sols), rgb, tr)
            if xhead_sols:
                _add_feat(p_pl_rod, "Wozek_Poprzeczka_Tloczka", "Poprzeczka tloczka (TR8x2)",
                          Part.makeCompound(xhead_sols), rgb, tr)
        elif name == "Oslony_Harmonijkowe_HGR15_2szt":
            # Split into Lower & Upper dynamic bellows around Z_NUT_RETRACTED!
            lo_sols = [s for s in shp.Solids if s.BoundBox.Center.z < params.Z_NUT_RETRACTED]
            hi_sols = [s for s in shp.Solids if s.BoundBox.Center.z >= params.Z_NUT_RETRACTED]
            if lo_sols:
                _add_feat(p_chassis, "Oslony_Harmonijkowe_Dolne", "Oslony HGR15 Dolne (Dynamic)",
                          Part.makeCompound(lo_sols), rgb, tr)
            if hi_sols:
                _add_feat(p_chassis, "Oslony_Harmonijkowe_Gorne", "Oslony HGR15 Gorne (Dynamic)",
                          Part.makeCompound(hi_sols), rgb, tr)
        elif name in z_screw_parts:
            _add_feat(p_z_screw, name, label, shp, rgb, tr)
        elif name in z_carriage_parts:
            _add_feat(p_z_car, name, label, shp, rgb, tr)
        elif name in plunger_screw_parts:
            _add_feat(p_pl_screw, name, label, shp, rgb, tr)
        elif name in plunger_rod_parts:
            _add_feat(p_pl_rod, name, label, shp, rgb, tr)
        elif name in cup_screw_parts:
            _add_feat(p_cup_screw, name, label, shp, rgb, tr)
        elif name in cup_shuttle_parts:
            _add_feat(p_cup_shuttle, name, label, shp, rgb, tr)
        elif name in cup_flap_parts:
            _add_feat(p_cup_flap, name, label, shp, rgb, tr)
        else:
            _add_feat(p_chassis, name, label, shp, rgb, tr)

    # Add a sleek toggleable translucent Soil Ground Plane at Z = -205..0 mm (visual cutaway for 20 cm plunge!)
    soil_outer = Part.makeBox(1500.0, 1500.0, 220.0, App.Vector(-750.0, -750.0, -220.0))
    # Leave a neat 200mm deep visible soil cutaway box right below ground level
    soil_obj = doc.addObject("Part::Feature", "Soil_Ground_Plane_20cm")
    soil_obj.Label = "Soil_Ground_Cutaway_0_to_20cm"
    soil_obj.Shape = soil_outer
    _apply_style(soil_obj, (0.45, 0.34, 0.22), trans=78)
    if App.GuiUp and soil_obj.ViewObject:
        soil_obj.ViewObject.Visibility = False  # Off by default; toggled in Show-Off Panel!

    # 4. Create 1 GroundedJoint + 11 Native Kinematic Joints (Revolute & Slider)
    gj = jg.newObject("App::FeaturePython", "Grounded_Chassis")
    gj.Label = "00_Grounded_Chassis"
    JointObject.GroundedJoint(gj, p_chassis)
    if App.GuiUp and gj.ViewObject:
        JointObject.ViewProviderGroundedJoint(gj.ViewObject)
        gj.ViewObject.Visibility = False

    # 4x Wheel Revolute joints (axis = +X, center = (0, Y_FRONT/Y_REAR, Z_AXLE=180))
    wheel_specs = [
        ("FR", (+384.0, params.Y_FRONT, params.Z_AXLE)),
        ("FL", (-384.0, params.Y_FRONT, params.Z_AXLE)),
        ("RR", (+384.0, params.Y_REAR, params.Z_AXLE)),
        ("RL", (-384.0, params.Y_REAR, params.Z_AXLE)),
    ]
    for tag, origin in wheel_specs:
        _add_joint(jg, f"Joint_Wheel_{tag}", f"Revolute_Wheel_{tag}", 1,
                   p_chassis, p_wheels[tag], origin, (1, 0, 0))

    # Z-Axis TR20x4 Leadscrew Revolute (axis = +Z at (0, -58, 400))
    _add_joint(jg, "Joint_Z_TR20x4_Spin", "Revolute_Z_TR20x4_Leadscrew", 1,
               p_chassis, p_z_screw, (0.0, params.Y_TR20_AXIS, 400.0), (0, 0, 1))

    # Z-Axis Probe Carriage Slider (axis = +Z, stroke -600 .. 0 mm!)
    _add_joint(jg, "Joint_Z_Mast_Stroke", "Slider_Z_Mast_600mm_Stroke", 3,
               p_chassis, p_z_car, (0.0, params.Y_TR20_AXIS, params.Z_NUT_RETRACTED), (0, 0, 1),
               len_limits=(-600.0, 0.0))

    # Plunger TR8x2 Leadscrew Revolute (relative to moving Z-Carriage, axis = +Z at (0, +25, 850))
    _add_joint(jg, "Joint_Plunger_TR8x2_Spin", "Revolute_Plunger_TR8x2", 1,
               p_z_car, p_pl_screw, (0.0, params.Y_PROBE, params.Z_PLUNGER_SCREW_BOT), (0, 0, 1))

    # Plunger Rod & Brush Slider (relative to moving Z-Carriage, axis = +Z, stroke -355 .. 0 mm!)
    _add_joint(jg, "Joint_Plunger_Stroke", "Slider_Plunger_355mm_Stroke", 3,
               p_z_car, p_pl_rod, (0.0, params.Y_PROBE, 1186.0), (0, 0, 1),
               len_limits=(-355.0, 0.0))

    # Measuring Cup TR8x4 Leadscrew Revolute (axis = +X at (-115, +86, 308))
    _add_joint(jg, "Joint_Cup_TR8x4_Spin", "Revolute_Cup_TR8x4_Leadscrew", 1,
               p_chassis, p_cup_screw, (params.X_TR8X_MIN, 86.0, params.Z_TR8X_AXIS), (1, 0, 0))

    # Measuring Cup X-Shuttle Slider (axis = +X, stroke -95 .. +102 mm!)
    _add_joint(jg, "Joint_Cup_X_Shuttle", "Slider_Cup_X_Shuttle", 3,
               p_chassis, p_cup_shuttle, (0.0, 86.0, params.Z_TR8X_AXIS), (1, 0, 0),
               len_limits=(-95.0, 102.0))

    # Measuring Cup Bottom Dump Flap Revolute Hinge (relative to moving Cup Shuttle, axis = +X at (0, -11, 256.5), -88..0 deg!)
    _add_joint(jg, "Joint_Cup_Flap_Hinge", "Revolute_Cup_DumpFlap_Hinge", 1,
               p_cup_shuttle, p_cup_flap, (0.0, -11.0, 256.5), (1, 0, 0),
               ang_limits=(-88.0, 0.0))

    # 5. Recompute & Solve with native OndselSolver!
    doc.recompute()
    solve_status = asm.solve(False)
    print(f"Native FreeCAD Assembly built! OndselSolver status = {solve_status} (0 = OK)")
    print(f"Kinematic bodies: {len([o for o in asm.Group if o.TypeId == 'App::Part'])}, Joints: {len(jg.Group)}")

    if save_path is None:
        save_path = os.path.join(PROJECT_DIR, "Kret_Pomiarowy_V4_WorkingAssembly.FCStd")
    doc.saveAs(save_path)
    print(f"Saved working assembly: {save_path} ({os.path.getsize(save_path)/1024:.1f} KB)")

    if App.GuiUp:
        Gui.ActiveDocument = Gui.getDocument(doc.Name)
        view = Gui.ActiveDocument.ActiveView
        view.setCameraType("Orthographic")
        view.viewIsometric()
        view.fitAll()
        Gui.updateGui()

    return doc, asm, solve_status


if __name__ == "__main__":
    build_working_assembly()
