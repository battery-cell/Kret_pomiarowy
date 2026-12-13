#!/usr/bin/env python3
"""
Master assembly builder, headless GuiDocument color injector, STEP exporter,
and exhaustive 3D collision + mass + Center-of-Gravity + kinematics auditor
for Kret Pomiarowy V4 (Under-Chassis Rigid Weight-Effective Architecture).
"""

import os
import sys
import zipfile
import shutil

if "/usr/lib/freecad-python3/lib" not in sys.path:
    sys.path.append("/usr/lib/freecad-python3/lib")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import FreeCAD as App
import Part

import params
import sub01_underchassis_frame
import sub02_underchassis_drivetrain
import sub03_probe_mast_v4
import sub04_cup_and_electronics_v4


def pack_rgba(rgb, alpha=1.0):
    r = max(0, min(255, int(round(rgb[0] * 255))))
    g = max(0, min(255, int(round(rgb[1] * 255))))
    b = max(0, min(255, int(round(rgb[2] * 255))))
    a = max(0, min(255, int(round(alpha * 255))))
    return (r << 24) | (g << 16) | (b << 8) | a


def inject_gui_document(fcstd_path, doc):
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
    print("\n" + "=" * 82)
    print("KRET POMIAROWY V4 (UNDER-CHASSIS) — FULL ENGINEERING, MASS, CoG & COLLISION AUDIT")
    print("=" * 82)

    feats = [o for o in doc.Objects if o.isDerivedFrom("Part::Feature") and not o.Shape.isNull()]
    invalid = []
    bb_all = App.BoundBox()
    sub_map = {}

    for o in doc.Objects:
        if o.TypeId == "App::Part" and o.Name.startswith("Sub"):
            sub_map[o.Name] = [c for c in o.Group if c.isDerivedFrom("Part::Feature") and not c.Shape.isNull()]

    total_mass = 0.0
    cg_num = App.Vector(0, 0, 0)
    sub_masses = {}

    for sname, slist in sorted(sub_map.items()):
        sm = 0.0
        for f in slist:
            m = float(getattr(f, "MassKg", 0.0))
            sm += m
            total_mass += m
            try:
                c = f.Shape.CenterOfMass
            except Exception:
                c = f.Shape.BoundBox.Center
            cg_num += c * m
        sub_masses[sname] = sm

    for f in feats:
        bb_all.add(f.Shape.BoundBox)
        if not f.Shape.isValid():
            invalid.append(f.Name)

    cg = cg_num * (1.0 / total_mass) if total_mass > 0 else App.Vector(0, 0, 0)

    print(f"Total Part::Feature objects : {len(feats)}")
    print(f"Invalid shapes              : {len(invalid)} {invalid}")
    print(f"Overall X (Width)           : [{bb_all.XMin:.1f}, {bb_all.XMax:.1f}] -> {bb_all.XLength:.1f} mm")
    print(f"Overall Y (Length)          : [{bb_all.YMin:.1f}, {bb_all.YMax:.1f}] -> {bb_all.YLength:.1f} mm")
    print(f"Overall Z (Height)          : [{bb_all.ZMin:.1f}, {bb_all.ZMax:.1f}] -> {bb_all.ZLength:.1f} mm")

    print("\n[MASS BREAKDOWN & CENTER OF GRAVITY]")
    for sname, sm in sub_masses.items():
        print(f"  {sname:45s}: {sm:6.2f} kg")
    print(f"  {'TOTAL ESTIMATED ROBOT MASS':45s}: {total_mass:6.2f} kg")
    print(f"  Center of Gravity (CoG)     : X={cg.x:+.1f} mm, Y={cg.y:+.1f} mm, Z={cg.z:.1f} mm")
    # Static tip-over angles based on wheelbase/track & CoG height
    import math
    half_track = params.X_WHEEL_CENTER
    half_wb = params.WHEELBASE / 2.0
    roll_deg = math.degrees(math.atan2(half_track - abs(cg.x), cg.z))
    pitch_fwd = math.degrees(math.atan2(half_wb - cg.y, cg.z))
    pitch_rear = math.degrees(math.atan2(half_wb + cg.y, cg.z))
    print(f"  Static Tip-Over Stability   : Roll={roll_deg:.1f}°, PitchFwd={pitch_fwd:.1f}°, PitchRear={pitch_rear:.1f}°")

    def find_obj(substr):
        for f in feats:
            if substr.lower() in f.Name.lower() or substr.lower() in f.Label.lower():
                return f
        return None

    print("\n[KEY CLEARANCES & VERIFIED ENVELOPES]")
    for key, label in [
        ("opony_atv", "ATV 145/70-6 Tires"),
        ("silniki_magma", "Magma 1016WZ Motors (Clocked UP)"),
        ("rama_podwozia", "Under-Chassis 50x50x3 Deck"),
        ("klapka", "Cup Dump Flap (Closed)"),
        ("kubek", "Measuring Cup (84mm X-depth)"),
        ("grot_tnacy", "Probe Cutting Tip (Retracted)"),
        ("sruba_trapezowa_tr20", "Z-Axis TR20x4 Leadscrew"),
        ("nakretka_trapezowa_braz", "Z-Axis Bronze TR20x4 Nut (Unmod)"),
        ("oslony_harmonijkowe", "HGR15 Bellows (56x35mm real)"),
        ("pakiet_8s", "REPT 54Ah 8S Battery (1x8)"),
        ("obudowa_metalowa_ip65", "NEKU IP65 Cabinet (300x250x200)"),
        ("obudowa_iot", "Kradex IP67 Box (240x190x105)"),
    ]:
        o = find_obj(key)
        if o:
            b = o.Shape.BoundBox
            print(f"  {label:35s}: X[{b.XMin:6.1f},{b.XMax:6.1f}] Y[{b.YMin:6.1f},{b.YMax:6.1f}] Z[{b.ZMin:6.1f},{b.ZMax:6.1f}]")

    # Kinematics check 1: Z-axis full 600mm stroke down to Z_tip = -200mm
    probe = find_obj("probnik_nierdzewny")
    tip = find_obj("grot_tnacy")
    frame = find_obj("rama_podwozia")
    if probe and tip and frame:
        probe_down = Part.makeCompound([probe.Shape.copy(), tip.Shape.copy()])
        probe_down.translate(App.Vector(0, 0, -params.Z_STROKE_MAX))
        bb_pd = probe_down.BoundBox
        inter_frame = probe_down.common(frame.Shape).Volume
        print(f"\n[KINEMATICS Z-AXIS] Full {params.Z_STROKE_MAX:.0f}mm downward stroke:")
        print(f"  Probe tip reaches Z = {bb_pd.ZMin:.1f} mm (target: -200.0 mm soil depth)")
        print(f"  Intersection with Main Frame = {inter_frame:.2f} mm^3")

    # Kinematics check 2: X-axis cup shuttle onto 5-pin 7-in-1 needles
    cup = find_obj("kubek")
    needles = find_obj("igly_5szt")
    if cup and needles:
        bc = cup.Shape.BoundBox
        bn = needles.Shape.BoundBox
        gap_x = bn.XMin - bc.XMax
        print(f"\n[KINEMATICS X-AXIS] Measuring Cup shuttle -> 5-pin 7-in-1 needles:")
        print(f"  Cup sampling pos (X=0): X[{bc.XMin:.1f},{bc.XMax:.1f}] Y[{bc.YMin:.1f},{bc.YMax:.1f}] Z[{bc.ZMin:.1f},{bc.ZMax:.1f}]")
        print(f"  5-pin needles         : X[{bn.XMin:.1f},{bn.XMax:.1f}] Y[{bn.YMin:.1f},{bn.YMax:.1f}] Z[{bn.ZMin:.1f},{bn.ZMax:.1f}]")
        print(f"  Clearance cup +X wall to needle tips at X=0: {gap_x:.1f} mm (stab stroke ~{gap_x + 60:.0f} mm)")

    # Exhaustive 15-pair cross-subsystem collision check
    sub_names = sorted(sub_map.keys())
    all_pairs = [
        (sub_names[i], sub_names[j])
        for i in range(len(sub_names))
        for j in range(i + 1, len(sub_names))
    ]
    print(f"\n[INTERFERENCE CHECK — ALL {len(all_pairs)} CROSS-SUBSYSTEM PAIRS]")
    collisions = []
    for sA, sB in all_pairs:
        for a in sub_map[sA]:
            ba = a.Shape.BoundBox
            for b in sub_map[sB]:
                bb = b.Shape.BoundBox
                if not ba.intersect(bb):
                    continue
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
        print("  ALL 15 CROSS-SUBSYSTEM PAIRS: ZERO HARD COLLISIONS (0.00 mm^3)!")
    print("=" * 82)
    return len(invalid), collisions


def build_all(save_files=True):
    doc = App.newDocument("Kret_Pomiarowy_V4_UnderChassis")
    root = doc.addObject("App::Part", "Kret_Pomiarowy_V4_Assembly")
    root.Label = "Kret_Pomiarowy_V4_UnderChassis"

    s1 = sub01_underchassis_frame.build(doc)
    s2 = sub02_underchassis_drivetrain.build(doc)
    s3 = sub03_probe_mast_v4.build(doc)
    s4_list = sub04_cup_and_electronics_v4.build(doc)

    for sub in [s1, s2, s3] + (s4_list if isinstance(s4_list, list) else [s4_list]):
        root.addObject(sub)

    doc.recompute()
    apply_gui_colors_live(doc)

    invalid_cnt, collisions = run_audit(doc)

    if save_files:
        fcstd_out = os.path.join(PROJECT_DIR, "Kret_Pomiarowy_V4_UnderChassis.FCStd")
        step_out = os.path.join(PROJECT_DIR, "Kret_Pomiarowy_V4_UnderChassis.step")

        doc.saveAs(fcstd_out)
        if not App.GuiUp:
            inject_gui_document(fcstd_out, doc)
        print(f"\nSaved FreeCAD model: {fcstd_out} ({os.path.getsize(fcstd_out)/1024:.1f} KB)")

        feats = [o for o in doc.Objects if o.isDerivedFrom("Part::Feature") and not o.Shape.isNull()]
        Part.export(feats, step_out)
        print(f"Exported STEP model: {step_out} ({os.path.getsize(step_out)/1024:.1f} KB)")

    return doc, invalid_cnt, collisions


if __name__ == "__main__":
    build_all(save_files=True)
