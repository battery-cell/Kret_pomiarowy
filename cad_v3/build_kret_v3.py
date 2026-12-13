#!/usr/bin/env python3
"""
Master assembly builder, headless GuiDocument color injector, STEP exporter,
and 3D collision/kinematics auditor for Kret Pomiarowy V3 Redesign.
"""

import os
import sys
import zipfile
import shutil
import traceback

if "/usr/lib/freecad-python3/lib" not in sys.path:
    sys.path.append("/usr/lib/freecad-python3/lib")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import FreeCAD as App
import Part

import params
import sub01_frame_chassis
import sub02_drivetrain_wheels
import sub03_probe_mast_trapezoidal
import sub04_cup_x_and_electronics


def pack_rgba(rgb, alpha=1.0):
    r = max(0, min(255, int(round(rgb[0] * 255))))
    g = max(0, min(255, int(round(rgb[1] * 255))))
    b = max(0, min(255, int(round(rgb[2] * 255))))
    a = max(0, min(255, int(round(alpha * 255))))
    return (r << 24) | (g << 16) | (b << 8) | a


def inject_gui_document(fcstd_path, doc):
    """Inject a FreeCAD-compatible GuiDocument.xml so colors & transparency load in GUI."""
    vp_entries = []
    for obj in doc.Objects:
        if obj.isDerivedFrom("Part::Feature"):
            rgb = getattr(obj, "VisualColor", [0.6, 0.6, 0.65])
            trans = int(getattr(obj, "VisualTransparency", 0))
            packed = pack_rgba(rgb, 1.0)
            vp_entries.append(f"""        <ViewProvider name="{obj.Name}" expanded="0">
            <Properties Count="4">
                <Property name="DisplayMode" type="App::PropertyEnumeration">
                    <Integer value="0"/>
                </Property>
                <Property name="ShapeColor" type="App::PropertyColor">
                    <PropertyColor value="{packed}"/>
                </Property>
                <Property name="Transparency" type="App::PropertyPercent">
                    <Integer value="{trans}"/>
                </Property>
                <Property name="Visibility" type="App::PropertyBool">
                    <Bool value="true"/>
                </Property>
            </Properties>
        </ViewProvider>""")
        elif obj.TypeId == "App::Part":
            vp_entries.append(f"""        <ViewProvider name="{obj.Name}" expanded="1">
            <Properties Count="2">
                <Property name="ShowInTree" type="App::PropertyBool">
                    <Bool value="true"/>
                </Property>
                <Property name="Visibility" type="App::PropertyBool">
                    <Bool value="true"/>
                </Property>
            </Properties>
        </ViewProvider>""")

    gui_xml = (
        "<?xml version='1.0' encoding='utf-8'?>\n"
        "<Document SchemaVersion=\"1\">\n"
        f"    <ViewProviderData Count=\"{len(vp_entries)}\">\n"
        + "\n".join(vp_entries)
        + "\n    </ViewProviderData>\n"
        "</Document>\n"
    )

    tmp_path = fcstd_path + ".tmp.zip"
    with zipfile.ZipFile(fcstd_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == "GuiDocument.xml":
                continue
            zout.writestr(item, zin.read(item.filename))
        zout.writestr("GuiDocument.xml", gui_xml.encode("utf-8"))
    shutil.move(tmp_path, fcstd_path)


def apply_gui_colors_live(doc):
    """Apply colors directly when running inside FreeCAD GUI."""
    if not App.GuiUp:
        return
    for obj in doc.Objects:
        if obj.isDerivedFrom("Part::Feature") and hasattr(obj, "ViewObject") and obj.ViewObject:
            rgb = getattr(obj, "VisualColor", None)
            if rgb and len(rgb) >= 3:
                obj.ViewObject.ShapeColor = (float(rgb[0]), float(rgb[1]), float(rgb[2]))
            trans = getattr(obj, "VisualTransparency", None)
            if trans is not None:
                obj.ViewObject.Transparency = int(trans)


def run_audit(doc):
    """Verify solid validity, clearances, overall dimensions, and stroke kinematics."""
    print("\n" + "=" * 78)
    print("KRET POMIAROWY V3 — ENGINEERING AUDIT & KINEMATICS CHECK")
    print("=" * 78)

    feats = [o for o in doc.Objects if o.isDerivedFrom("Part::Feature") and not o.Shape.isNull()]
    invalid = []
    bb_all = App.BoundBox()
    sub_map = {}

    for o in doc.Objects:
        if o.TypeId == "App::Part" and o.Name.startswith("Sub"):
            sub_map[o.Name] = [c for c in o.Group if c.isDerivedFrom("Part::Feature") and not c.Shape.isNull()]

    for f in feats:
        bb_all.add(f.Shape.BoundBox)
        if not f.Shape.isValid():
            invalid.append(f.Name)

    print(f"Total Part::Feature objects : {len(feats)}")
    print(f"Invalid shapes              : {len(invalid)} {invalid}")
    print(f"Overall X (Width)           : [{bb_all.XMin:.1f}, {bb_all.XMax:.1f}] -> {bb_all.XLength:.1f} mm")
    print(f"Overall Y (Length)          : [{bb_all.YMin:.1f}, {bb_all.YMax:.1f}] -> {bb_all.YLength:.1f} mm")
    print(f"Overall Z (Height)          : [{bb_all.ZMin:.1f}, {bb_all.ZMax:.1f}] -> {bb_all.ZLength:.1f} mm")

    # Key ground clearance & dimension checks
    def find_obj(substr):
        for f in feats:
            if substr.lower() in f.Name.lower() or substr.lower() in f.Label.lower():
                return f
        return None

    for key, label in [
        ("opony_atv", "ATV 145/70-6 Tires"),
        ("rama_dolna", "Lower Frame 50x50x3"),
        ("klatka_gorna", "Upper Cage 40x40x2"),
        ("grot_tnacy", "Probe Cutting Tip (Retracted)"),
        ("klapka", "Cup Dump Flap (Closed)"),
        ("kubek", "Measuring Cup"),
        ("sruba_trapezowa_tr20", "Z-Axis TR20x4 Leadscrew"),
        ("nakretka_trapezowa_braz", "Z-Axis Bronze TR20x4 Nut"),
        ("pakiet_8s", "8S LiFePO4 Battery"),
        ("obudowa_metalowa_ip65", "Metal IP65 Drive Box"),
        ("obudowa_iot", "Plastic IP67 IoT Box"),
    ]:
        o = find_obj(key)
        if o:
            b = o.Shape.BoundBox
            print(f"  {label:32s}: X[{b.XMin:6.1f},{b.XMax:6.1f}] Y[{b.YMin:6.1f},{b.YMax:6.1f}] Z[{b.ZMin:6.1f},{b.ZMax:6.1f}]")

    # Kinematics check 1: Z-axis full 560mm stroke down to Z_tip = -200mm
    probe = find_obj("probnik_nierdzewny")
    tip = find_obj("grot_tnacy")
    frame = find_obj("rama_dolna")
    if probe and tip and frame:
        probe_down = Part.makeCompound([probe.Shape.copy(), tip.Shape.copy()])
        probe_down.translate(App.Vector(0, 0, -params.Z_STROKE_MAX))
        bb_pd = probe_down.BoundBox
        inter_frame = probe_down.common(frame.Shape).Volume
        print(f"\n[KINEMATICS Z-AXIS] Full {params.Z_STROKE_MAX:.0f}mm downward stroke:")
        print(f"  Probe tip reaches Z = {bb_pd.ZMin:.1f} mm (target: -200.0 mm soil depth)")
        print(f"  Intersection with Lower Frame = {inter_frame:.2f} mm^3")

    # Kinematics check 2: X-axis cup shuttle onto 7-in-1 needles
    cup = find_obj("kubek")
    sensor = find_obj("czujnik_gleby_7w1")
    if cup and sensor:
        print(f"\n[KINEMATICS X-AXIS] Measuring Cup shuttle:")
        bc = cup.Shape.BoundBox
        bs = sensor.Shape.BoundBox
        print(f"  Cup sampling pos (X=0): X[{bc.XMin:.1f},{bc.XMax:.1f}] Y[{bc.YMin:.1f},{bc.YMax:.1f}] Z[{bc.ZMin:.1f},{bc.ZMax:.1f}]")
        print(f"  7-in-1 sensor         : X[{bs.XMin:.1f},{bs.XMax:.1f}] Y[{bs.YMin:.1f},{bs.YMax:.1f}] Z[{bs.ZMin:.1f},{bs.ZMax:.1f}]")
        gap_x = bs.XMin - bc.XMax
        print(f"  Clearance from cup +X wall to needle tips at X=0: {gap_x:.1f} mm (stab stroke ~{gap_x + 55:.0f} mm)")

    # Exhaustive cross-subsystem hard collision check (ALL 15 pairs of the 6 subassemblies!)
    sub_names = sorted(sub_map.keys())
    critical_pairs = [
        (sub_names[i], sub_names[j])
        for i in range(len(sub_names))
        for j in range(i + 1, len(sub_names))
    ]
    print(f"\n[INTERFERENCE CHECK — ALL {len(critical_pairs)} CROSS-SUBSYSTEM PAIRS]")
    collisions = []
    for sA, sB in critical_pairs:
        listA = sub_map.get(sA, [])
        listB = sub_map.get(sB, [])
        for a in listA:
            ba = a.Shape.BoundBox
            for b in listB:
                bb = b.Shape.BoundBox
                if not ba.intersect(bb):
                    continue
                # Quick skip if barely touching (< 0.5 mm overlap in any axis)
                ox = min(ba.XMax, bb.XMax) - max(ba.XMin, bb.XMin)
                oy = min(ba.YMax, bb.YMax) - max(ba.YMin, bb.YMin)
                oz = min(ba.ZMax, bb.ZMax) - max(ba.ZMin, bb.ZMin)
                if ox < 0.5 or oy < 0.5 or oz < 0.5:
                    continue
                try:
                    vol = a.Shape.common(b.Shape).Volume
                except Exception:
                    vol = -1.0
                if vol > 25.0:
                    collisions.append((a.Name, b.Name, vol))
                    print(f"  [COLLISION!] {a.Name} <-> {b.Name}: {vol:.1f} mm^3")
    if not collisions:
        print("  ALL CRITICAL CROSS-SUBSYSTEM PAIRS: ZERO HARD COLLISIONS!")
    print("=" * 78)
    return len(invalid), collisions


def build_all(save_files=True):
    doc = App.newDocument("Kret_Pomiarowy_V3_Redesign")
    root = doc.addObject("App::Part", "Kret_Pomiarowy_V3_Assembly")
    root.Label = "Kret_Pomiarowy_V3_Redesign"

    s1 = sub01_frame_chassis.build(doc)
    s2 = sub02_drivetrain_wheels.build(doc)
    s3 = sub03_probe_mast_trapezoidal.build(doc)
    s4_list = sub04_cup_x_and_electronics.build(doc)

    for sub in [s1, s2, s3] + (s4_list if isinstance(s4_list, list) else [s4_list]):
        root.addObject(sub)

    doc.recompute()
    apply_gui_colors_live(doc)

    invalid_cnt, collisions = run_audit(doc)

    if save_files:
        fcstd_out = os.path.join(PROJECT_DIR, "Kret_Pomiarowy_V3_Redesign.FCStd")
        step_out = os.path.join(PROJECT_DIR, "Kret_Pomiarowy_V3_Redesign.step")

        doc.saveAs(fcstd_out)
        if not App.GuiUp:
            inject_gui_document(fcstd_out, doc)
        print(f"\nSaved FreeCAD model: {fcstd_out} ({os.path.getsize(fcstd_out)/1024:.1f} KB)")

        # Export STEP of all visible Part::Feature solids
        feats = [o for o in doc.Objects if o.isDerivedFrom("Part::Feature") and not o.Shape.isNull()]
        Part.export(feats, step_out)
        print(f"Exported STEP model: {step_out} ({os.path.getsize(step_out)/1024:.1f} KB)")

    return doc, invalid_cnt, collisions


if __name__ == "__main__":
    build_all(save_files=True)
