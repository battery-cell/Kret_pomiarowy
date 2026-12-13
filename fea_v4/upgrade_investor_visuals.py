"""
Investor-Grade Visual Overhaul for Kret Pomiarowy V4 Full FEA Showcase Suite.

Fixes every visual polish detail inside Kret_Pomiarowy_V4_Full_FEA_Suite.FCStd:
  1. Hides Shared_FemMeshes & Result_* objects permanently -> ZERO black tetrahedral wireframe clutter!
  2. Injects human-readable MPa (clamped load-path + true peak) & mm deflection VTK fields via
     Pipeline.addArrayFromFunction() so stress paths glow vibrantly instead of flat dark blue Pa!
  3. Builds realistic translucent full-robot hardware context directly from cad_v4:
     - 4x ATV 145/70-6 wheels + Magma 1016WZ motors + UCF205 bearings + GH 28/38 couplings
     - REPT 54Ah LiFePO4 battery + NEKU IP65 box + red E-STOP + Kradex IoT + 7-plate air shield + cup
     - TGR15R rails + TR20x4 leadscrew + NEMA 23 + 60x40x2 stainless probe plunged -20 cm into soil!
     - Dedicated FR portal drop-pod + UCF205 + wheel context for LC7 Drive Axle!
     - Two-layer geological translucent soil cutaway (Topsoil + Subsoil, Z = -200..0 mm)!
  4. Builds sleek 3D crimson Load Arrows & emerald Support Rings per load case (LC1..LC4, LC6, LC7)!
  5. Enables MSAA 4x anti-aliasing, depth-sorted transparency, and balanced 3-point studio lighting!
  6. Fixes FreeCAD App::DocumentObjectGroup child-visibility propagation bug (ZERO overlapping modes!).
"""

import math
import os
import sys

FEA_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(FEA_DIR)
CAD_V4_DIR = os.path.join(PROJECT_DIR, "cad_v4")
RENDERS_DIR = os.path.join(PROJECT_DIR, "renders_fea_v4")
SUITE_PATH = os.path.join(PROJECT_DIR, "Kret_Pomiarowy_V4_Full_FEA_Suite.FCStd")

for _p in (FEA_DIR, CAD_V4_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import FreeCAD as App
import FreeCADGui as Gui
import Part
from pivy import coin

import params as P
import sub01_underchassis_frame
import sub02_underchassis_drivetrain
import sub03_probe_mast_v4
import sub04_cup_and_electronics_v4


# Optimal 99.5th-percentile load-path stress clamps [MPa] so every beam/strut/arch glows vividly!
LOADPATH_CLAMP_MPA = {
    "LC1": 11.0,    # Peak 24.3 MPa, p99.9 13.7 -> 0..11 MPa illuminates entire mast pyramid & struts!
    "LC2":  7.0,    # Peak 16.6 MPa, p99.9  8.1 -> 0..7 MPa illuminates all 4 portal pods, arches & trays!
    "LC3":  9.5,    # Peak 30.9 MPa, p99.9  9.4 -> 0..9.5 MPa illuminates full diagonal torsional twist path!
    "LC4": 48.0,    # Peak 87.8 MPa, p99.9 53.7 -> 0..48 MPa illuminates front bumper, skid ramp & 4 bulkheads!
    "LC6": 32.0,    # Peak 44.8 MPa, p99.9 33.6 -> 0..32 MPa illuminates probe tube, collar & Al7075 gusset arms!
    "LC7": 195.0,   # Peak 260.4 MPa, p99.9 195.4 -> 0..195 MPa illuminates C45 shaft overhang & bearing seat!
}

CASE_GROUPS = {
    "LC1": "01_LC1_SoilPlunge",
    "LC2": "02_LC2_OffRoad3G",
    "LC3": "03_LC3_TorsionalTwist",
    "LC4": "04_LC4_ImpactStall",
    "LC5": "05_LC5_ModalModes",
    "LC6": "06_LC6_ZProbe_20cm",
    "LC7": "07_LC7_DriveAxle_C45",
}

CAMERA_PRESETS = {
    "hero_front_iso":   ((  0.0,  -25.0, 620.0), ( 1.05,  1.25, 0.56), 3400.0, 1920.0, 0.055),
    "rear_portal_iso":  ((-15.0,  -70.0, 620.0), (-1.15, -1.20, 0.50), 3400.0, 2020.0, 0.055),
    "mast_pyramid":     ((  0.0,  -60.0, 820.0), ( 1.08,  1.15, 0.32), 2300.0, 1180.0, 0.055),
    "portal_drop_pod":  ((195.0,  220.0, 295.0), ( 1.15,  1.05, 0.38), 1650.0,  690.0, 0.055),
    "zprobe_20cm":      ((  0.0,  -15.0, 310.0), ( 1.25,  0.90, 0.30), 2100.0, 1280.0, 0.055),
    "axle_keyway":      ((355.0,  340.0, 185.0), ( 0.72, -1.18, 0.50),  950.0,  390.0, 0.055),
}


def _pack_rgba(r, g, b, a=255):
    return ((int(r) & 255) << 24) | ((int(g) & 255) << 16) | ((int(b) & 255) << 8) | (int(a) & 255)


def _get_group(doc, gname):
    return doc.getObject(gname) or doc.getObject("_" + gname)


def _rm_obj_recursive(doc, name):
    obj = doc.getObject(name) or doc.getObject("_" + name)
    if obj is None:
        return
    if hasattr(obj, "Group"):
        for ch in list(obj.Group):
            _rm_obj_recursive(doc, ch.Name)
    if doc.getObject(obj.Name) is not None:
        doc.removeObject(obj.Name)


# ==============================================================================
# 1. STUDIO VIEWPORT & 3-POINT LIGHTING (MSAA 4x, DEPTH-SORTED TRANSPARENCY)
# ==============================================================================

def apply_studio_rendering_settings(show_navicube=True):
    """Enable MSAA 4x anti-aliasing, depth-sorted transparency, 3-point lighting, and dark-slate studio bg."""
    vp = App.ParamGet("User parameter:BaseApp/Preferences/View")
    vp.SetInt("AntiAliasing", 3)                  # MSAA 4x smooth edges
    vp.SetInt("TransparentObjectRenderType", 1)   # Smooth depth-sorted transparency (not stippled!)
    vp.SetBool("CornerCoordSystem", False)
    vp.SetBool("ShowAxisCross", False)
    vp.SetBool("ShowNaviCube", bool(show_navicube))
    vp.SetBool("Simple", False)
    vp.SetBool("RadialGradient", False)
    vp.SetBool("Gradient", True)
    vp.SetUnsigned("BackgroundColor2", _pack_rgba(18, 26, 40, 255))   # Deep aerospace slate navy top
    vp.SetUnsigned("BackgroundColor3", _pack_rgba(40, 52, 72, 255))   # Clean slate studio bottom
    vp.SetUnsigned("BackgroundColor", _pack_rgba(26, 36, 52, 255))

    # Balanced 3-point studio lighting so shadowed undersides are crisp & bright
    ls = App.ParamGet("User parameter:BaseApp/Preferences/View/LightSources")
    ls.SetInt("AmbientLightIntensity", 38)
    ls.SetInt("HeadlightIntensity", 95)
    ls.SetInt("BacklightIntensity", 75)
    ls.SetInt("FillLightIntensity", 60)
    ls.SetUnsigned("HeadlightColor", _pack_rgba(255, 255, 255, 255))
    ls.SetUnsigned("BacklightColor", _pack_rgba(225, 238, 255, 255))
    ls.SetUnsigned("FillLightColor", _pack_rgba(235, 240, 248, 255))
    ls.SetUnsigned("AmbientLightColor", _pack_rgba(240, 245, 255, 255))

    if App.GuiUp and Gui.ActiveDocument and Gui.ActiveDocument.ActiveView:
        try:
            Gui.ActiveDocument.ActiveView.setCameraType("Orthographic")
        except Exception:
            pass


def set_camera(view, preset_key):
    if not App.GuiUp or view is None or preset_key not in CAMERA_PRESETS:
        return
    tgt, edir, dist, height, rshift = CAMERA_PRESETS[preset_key]
    try:
        view.setCameraType("Orthographic")
    except Exception:
        pass
    target = App.Vector(*tgt)
    z_cam = App.Vector(*edir)
    z_cam.normalize()
    up = App.Vector(0, 0, 1)
    x_cam = up.cross(z_cam)
    x_cam.normalize()
    y_cam = z_cam.cross(x_cam)
    y_cam.normalize()

    t_shift = target + x_cam * (rshift * height)
    eye = t_shift + z_cam * dist
    mat = App.Matrix(
        x_cam.x, y_cam.x, z_cam.x, 0.0,
        x_cam.y, y_cam.y, z_cam.y, 0.0,
        x_cam.z, y_cam.z, z_cam.z, 0.0,
        0.0,     0.0,     0.0,     1.0,
    )
    q = App.Placement(mat).Rotation.Q
    cam = view.getCameraNode()
    if cam is not None:
        cam.position.setValue(eye.x, eye.y, eye.z)
        cam.orientation.setValue(q[0], q[1], q[2], q[3])
        if hasattr(cam, "height"):
            cam.height.setValue(float(height))
        if hasattr(cam, "focalDistance"):
            cam.focalDistance.setValue(float(dist))


# ==============================================================================
# 2. INJECT HUMAN-READABLE MPa / mm / CLAMPED LOAD-PATH FIELDS INTO VTK PIPELINES
# ==============================================================================

def _pipe_filters(pipe):
    """Return child VTK filters of a FemPostPipeline across FreeCAD 1.0–27.x (Group vs Filter)."""
    out = []
    for attr in ("Group", "Filter"):
        for ch in getattr(pipe, attr, []) or []:
            if ch not in out:
                out.append(ch)
    return out


def upgrade_all_vtk_pipelines(doc):
    """
    1) Permanently hide Shared_FemMeshes & Result_* objects (kills 100% of black wireframe z-fighting!).
    2) Reload LC1 cleanly from Result_LC1_SoilPlunge (reversing any prior in-place scale test).
    3) Inject Stress_MPa_LoadPath, Stress_MPa_Full, Disp_mm (and Mode_Shape_Norm for LC5) into every pipeline!
    """
    # 1. Hide every FemMeshObject & FemResultObject in the entire document
    mesh_grp = doc.getObject("Shared_FemMeshes")
    if mesh_grp and App.GuiUp and mesh_grp.ViewObject:
        mesh_grp.ViewObject.Visibility = False
    for o in doc.Objects:
        if o.isDerivedFrom("Fem::FemMeshObject") or o.isDerivedFrom("Fem::FemResultObject"):
            if App.GuiUp and o.ViewObject:
                o.ViewObject.Visibility = False

    # 2. Reload LC1 cleanly just in case prior transformField was called on it
    p_lc1 = doc.getObject("Pipeline_LC1_SoilPlunge")
    r_lc1 = doc.getObject("Result_LC1_SoilPlunge")
    if p_lc1 is not None and r_lc1 is not None:
        p_lc1.load(r_lc1)

    # 3. Add crisp MPa / mm / Load-Path Clamped arrays on every static & modal pipeline
    for cid, gname in CASE_GROUPS.items():
        grp = _get_group(doc, gname)
        if grp is None:
            continue
        pipes = [o for o in grp.Group if o.isDerivedFrom("Fem::FemPostPipeline")]
        for pipe in pipes:
            if cid == "LC5":
                # Find matching Result object to normalize eigenvector amplitude to 0.00..1.00
                rname = pipe.Name.replace("Pipeline_", "Result_")
                robj = doc.getObject(rname)
                max_eig = 1.0
                if robj is not None and getattr(robj, "DisplacementLengths", None):
                    max_eig = max(max(robj.DisplacementLengths), 1e-9) / 1000.0  # VTK stores meters!
                pipe.addArrayFromFunction({
                    "Mode_Amplitude_Norm": f"Displacement_Magnitude / {max_eig:.9g}",
                })
            else:
                clamp_mpa = LOADPATH_CLAMP_MPA.get(cid, 30.0)
                pipe.addArrayFromFunction({
                    "Stress_MPa_LoadPath": f"min(von_Mises_Stress * 1e-6, {clamp_mpa:.2f})",
                    "Stress_MPa_Full": "von_Mises_Stress * 1e-6",
                    "Disp_mm": "Displacement_Magnitude * 1000.0",
                })
            pipe.recomputeChildren()

            # Ensure Pipeline itself is hidden & Warp has crisp Surface shading with zero dark edges
            if App.GuiUp and pipe.ViewObject:
                pipe.ViewObject.DisplayMode = "Surface"
                pipe.ViewObject.PlainColorEdgeOnSurface = False
                pipe.ViewObject.Visibility = False
            for flt in _pipe_filters(pipe):
                if flt.isDerivedFrom("Fem::FemPostWarpVectorFilter"):
                    if App.GuiUp and flt.ViewObject:
                        flt.ViewObject.DisplayMode = "Surface"
                        flt.ViewObject.PlainColorEdgeOnSurface = False
                        flt.ViewObject.EdgeColor = (0.18, 0.22, 0.28, 1.0)
                        flt.ViewObject.LineWidth = 1.0
                        flt.ViewObject.Visibility = False

    doc.recompute()
    print("[OK] Upgraded all 9 VTK pipelines with MPa / mm / Load-Path Clamped fields & hid all raw FEM meshes!")


# ==============================================================================
# 3. FULL REALISTIC TRANSLUCENT ROBOT HARDWARE CONTEXT + 2-LAYER SOIL + 3D ARROWS
# ==============================================================================

def _add_styled_part(doc, grp, name, label, shape, rgb, trans=65, visible=False):
    obj = doc.addObject("Part::Feature", name)
    obj.Label = label
    obj.Shape = shape
    grp.addObject(obj)
    if App.GuiUp and obj.ViewObject:
        obj.ViewObject.DisplayMode = "Shaded"
        obj.ViewObject.ShapeColor = (float(rgb[0]), float(rgb[1]), float(rgb[2]))
        obj.ViewObject.Transparency = int(trans)
        obj.ViewObject.Visibility = bool(visible)
    return obj


def _make_3d_arrow(p_tail, p_tip, shaft_r=10.0, head_r=22.0, head_len=52.0):
    """Create a sleek solid 3D engineering force arrow from p_tail to p_tip."""
    v0 = App.Vector(*p_tail)
    v1 = App.Vector(*p_tip)
    diff = v1 - v0
    L = diff.Length
    if L < head_len + 5.0:
        head_len = L * 0.45
    d = diff / L
    shaft_len = max(5.0, L - head_len)
    shaft = Part.makeCylinder(shaft_r, shaft_len, v0, d)
    cone = Part.makeCone(head_r, 0.5, head_len, v0 + d * shaft_len, d)
    return shaft.fuse(cone)


def _make_support_ring(cx, cy, cz, r_out=48.0, r_in=34.0, width=16.0, axis=(1, 0, 0)):
    """Create an emerald-green 3D ground-support ring marker around a fixed wheel/bearing axis."""
    ax = App.Vector(*axis)
    ax.normalize()
    base = App.Vector(cx, cy, cz) - ax * (width / 2.0)
    return Part.makeCylinder(r_out, width, base, ax).cut(
        Part.makeCylinder(r_in, width + 2.0, base - ax, ax)
    )


def build_rich_robot_context_and_arrows(doc):
    """Replace the bare Context_Wheels_Soil with full realistic translucent robot hardware + 2-layer soil + 3D arrows."""
    for old_name in ("Context_Wheels_Soil", "Context_FullRobot", "Context_LoadArrows", "Context_SubmodelGhost"):
        _rm_obj_recursive(doc, old_name)

    # Build fresh parametric V4 hardware shapes in a hidden temp doc
    tmp_name = "_KretV4_RichCtxSrc"
    if tmp_name in App.listDocuments():
        App.closeDocument(tmp_name)
    src = App.newDocument(tmp_name, hidden=True)
    sub01_underchassis_frame.build(src)
    sub02_underchassis_drivetrain.build(src)
    sub03_probe_mast_v4.build(src)
    sub04_cup_and_electronics_v4.build(src)
    src.recompute()

    def _get(name):
        o = src.getObject(name)
        return o.Shape.copy() if o and not o.Shape.isNull() else None

    def _fr_only(shp):
        if shp is None:
            return None
        sols = [s for s in shp.Solids if s.BoundBox.Center.x > 0.0 and s.BoundBox.Center.y > 0.0]
        return Part.makeCompound(sols) if sols else None

    # --- Group A: Full Robot Translucent Context ---
    ctx_grp = doc.addObject("App::DocumentObjectGroup", "Context_FullRobot")
    ctx_grp.Label = "Context_FullRobot_Hardware"

    # 1. ATV Knobby Wheels & Rims (all 4 corners)
    tires = _get("Opony_ATV_145_70_6")
    rims = _get("Felgi_6cali_ATV")
    if tires:
        _add_styled_part(doc, ctx_grp, "Ctx_ATV_Tires_4x", "ATV 145/70-6 Knobby Tires", tires, (0.16, 0.17, 0.19), trans=64)
    if rims:
        _add_styled_part(doc, ctx_grp, "Ctx_ATV_Rims_4x", "ATV 6-inch Steel Rims", rims, (0.76, 0.79, 0.84), trans=52)

    # 2. Inline Direct-Drive Motors, Gearboxes, UCF205 Bearings, Couplings, Axles
    dt_dark = [s for s in (_get("Silniki_Magma_1016WZ_75RPM_4szt"), _get("Zespoly_Lozyskowe_UCF205_8szt"),
                           _get("Sprzegla_Klowe_GH28_38_4szt")) if s]
    dt_alu = [s for s in (_get("Przekladnie_1016WZ_Alu_4szt"), _get("Osie_C45_fi25_4szt"),
                          _get("Piasty_SM12_TaperLock1210_4szt"), _get("Adaptery_Kol_S355_fi150_4szt")) if s]
    spiders = _get("Wkladki_GH28_38_92ShA")
    if dt_dark:
        _add_styled_part(doc, ctx_grp, "Ctx_Motors_UCF205", "4x Magma Motors & 8x UCF205", Part.makeCompound(dt_dark), (0.20, 0.24, 0.30), trans=62)
    if dt_alu:
        _add_styled_part(doc, ctx_grp, "Ctx_Gearboxes_Axles", "Gearboxes, Axles & SM12 Hubs", Part.makeCompound(dt_alu), (0.74, 0.78, 0.84), trans=62)
    if spiders:
        _add_styled_part(doc, ctx_grp, "Ctx_GH28_Spiders", "GH 28/38 Yellow Elastomers", spiders, (0.95, 0.78, 0.12), trans=42)

    # 3. Battery, Power Cabinet, E-STOP, IoT Box, Air Shield, Measuring Cup
    bat = _get("Pakiet_8S_LiFePO4_REPT_54Ah")
    if bat:
        _add_styled_part(doc, ctx_grp, "Ctx_Battery_LiFePO4", "REPT 54Ah 8S LiFePO4 Pack", bat, (0.14, 0.56, 0.88), trans=66)
    elec_boxes = [s for s in (_get("Obudowa_Metalowa_IP65_NEKU_300x250x200"), _get("Wylacznik_Victron_275A"),
                              _get("Obudowa_IoT_Kradex_IP67"), _get("Kamera_ESP32CAM_Obudowa"),
                              _get("Kubek_Pomiarowy_ASA"), _get("Czujnik_Gleby_7w1_RS485")) if s]
    if elec_boxes:
        _add_styled_part(doc, ctx_grp, "Ctx_Electronics_IP65_IoT", "NEKU IP65, Kradex IP67 & Cup", Part.makeCompound(elec_boxes), (0.64, 0.69, 0.75), trans=72)
    estop = _get("Przycisk_EMERGENCY_STOP")
    if estop:
        _add_styled_part(doc, ctx_grp, "Ctx_ESTOP_Red", "Emergency Stop Mushroom", estop, (0.92, 0.16, 0.16), trans=25)
    shield = [s for s in (_get("Oslona_Radiacyjna_Powietrza_7Plyt"), _get("Antena_LoRa_868MHz_SMA"), _get("Antena_GPS_Zewnetrzna_Puck")) if s]
    if shield:
        _add_styled_part(doc, ctx_grp, "Ctx_AirShield_Antennas", "7-Plate Air Shield & LoRa/GPS", Part.makeCompound(shield), (0.92, 0.94, 0.97), trans=55)

    # 4. Z-Mast Linear Rails, TR20x4 Leadscrew, BK/BF12, NEMA 23
    zmast_hw = [s for s in (_get("Szyny_Liniowe_TGR15R_900mm_2szt"), _get("Sruba_Trapezowa_TR20x4_880mm"),
                            _get("Bloki_Lozyskujace_BK12_i_BF12"), _get("Silnik_NEMA23_3Nm_Z")) if s]
    if zmast_hw:
        _add_styled_part(doc, ctx_grp, "Ctx_ZMast_Rails_TR20", "TGR15R Rails, TR20x4 & NEMA23", Part.makeCompound(zmast_hw), (0.72, 0.76, 0.82), trans=56)

    # 5. Gleaming Soil Probe & Carriage positioned at FULL -20 cm SOIL PLUNGE DEPTH (shown in LC1..LC5, hidden in LC6!)
    probe_plunge_parts = [s for s in (_get("Plyta_Wozka_Z_i_Uchwyt_Probnika"), _get("Probnik_Nierdzewny_60x40x2_304"),
                                      _get("Grot_Tnacy_Wymienny_Hardox_304"), _get("Wozki_TGH15CA_4szt"),
                                      _get("Silnik_NEMA17_Tloczek")) if s]
    if probe_plunge_parts:
        p_comp = Part.makeCompound(probe_plunge_parts)
        p_comp.translate(App.Vector(0.0, 0.0, -600.0))  # Exact -200 mm soil plunge pose!
        _add_styled_part(doc, ctx_grp, "Ctx_Probe_Plunged_20cm", "Soil Probe Plunged -20 cm", p_comp, (0.86, 0.90, 0.95), trans=40)

    # 6. Two-Layer Geological Translucent Soil Cutaway (Topsoil Z=-75..0, Subsoil Z=-200..-75)
    topsoil = Part.makeBox(1280.0, 1280.0, 75.0, App.Vector(-640.0, -640.0, -75.0))
    subsoil = Part.makeBox(1280.0, 1280.0, 125.0, App.Vector(-640.0, -640.0, -200.0))
    _add_styled_part(doc, ctx_grp, "Ctx_Soil_TopLayer", "Soil Topsoil Layer (0 to -7.5cm)", topsoil, (0.38, 0.27, 0.17), trans=76)
    _add_styled_part(doc, ctx_grp, "Ctx_Soil_SubLayer", "Soil Subsoil Clay (-7.5 to -20cm)", subsoil, (0.56, 0.43, 0.28), trans=80)

    # --- Group B: Sub-Model Spatial Context (for LC6 Z-Probe & LC7 C45 Drive Axle!) ---
    sub_grp = doc.addObject("App::DocumentObjectGroup", "Context_SubmodelGhost")
    sub_grp.Label = "Context_Submodel_Environments"

    # LC6 context: Translucent chassis + mast backplate + rails around the glowing Z-Probe!
    lc6_env_parts = [s for s in (_get("Rama_Podwozia_S355_50x50x3"), _get("Maszt_Kratownica_40x40x2"),
                                 _get("Plyta_Tylna_Masztu_S355_6mm"), _get("Szyny_Liniowe_TGR15R_900mm_2szt"),
                                 _get("Sruba_Trapezowa_TR20x4_880mm"), _get("Silnik_NEMA23_3Nm_Z")) if s]
    if lc6_env_parts:
        _add_styled_part(doc, sub_grp, "SubCtx_LC6_MastChassis", "LC6 Context: Rover Mast & Frame", Part.makeCompound(lc6_env_parts), (0.68, 0.76, 0.86), trans=82)

    # LC7 context: Translucent FR portal drop-pod, dual UCF205 bearings, GH 28/38, Magma motor & FR ATV wheel!
    fr_pod = _fr_only(_get("Portale_Kol_S355_8mm"))
    fr_ucf = _fr_only(_get("Zespoly_Lozyskowe_UCF205_8szt"))
    fr_gh = _fr_only(_get("Sprzegla_Klowe_GH28_38_4szt"))
    fr_mot = _fr_only(_get("Silniki_Magma_1016WZ_75RPM_4szt"))
    fr_gb = _fr_only(_get("Przekladnie_1016WZ_Alu_4szt"))
    fr_tire = _fr_only(tires)
    fr_rim = _fr_only(rims)
    lc7_hw = [s for s in (fr_pod, fr_ucf, fr_gh, fr_mot, fr_gb) if s]
    if lc7_hw:
        _add_styled_part(doc, sub_grp, "SubCtx_LC7_FR_Portal_Motor", "LC7 Context: FR Portal Pod & UCF205", Part.makeCompound(lc7_hw), (0.65, 0.74, 0.85), trans=80)
    if fr_tire:
        _add_styled_part(doc, sub_grp, "SubCtx_LC7_FR_Tire", "LC7 Context: FR ATV Tire", fr_tire, (0.20, 0.22, 0.25), trans=82)
    if fr_rim:
        _add_styled_part(doc, sub_grp, "SubCtx_LC7_FR_Rim", "LC7 Context: FR 6-inch Rim", fr_rim, (0.78, 0.82, 0.88), trans=76)

    App.closeDocument(tmp_name)

    # --- Group C: Sleek 3D Engineering Load Arrows & Support Markers ---
    arr_grp = doc.addObject("App::DocumentObjectGroup", "Context_LoadArrows")
    arr_grp.Label = "Context_3D_Load_Arrows"
    red = (0.96, 0.18, 0.20)
    amber = (0.98, 0.65, 0.10)
    emerald = (0.14, 0.86, 0.48)

    # LC1 Arrows: 1500 N upward soil resistance at probe tip (-200mm) + 300 N lateral rock hit + BK12 thrust
    a_lc1_f = Part.makeCompound([
        _make_3d_arrow((0.0, 25.0, -370.0), (0.0, 25.0, -205.0), shaft_r=11, head_r=26, head_len=58),
        _make_3d_arrow((0.0, 220.0, -185.0), (0.0, 58.0, -185.0), shaft_r=8, head_r=19, head_len=44),
        _make_3d_arrow((0.0, -58.0, 1210.0), (0.0, -58.0, 1365.0), shaft_r=8, head_r=19, head_len=42),
    ])
    _add_styled_part(doc, arr_grp, "Arrows_LC1", "LC1 Loads: 1500N Soil Thrust + 300N Rock", a_lc1_f, red, trans=10)

    # LC2 Arrows: 3.0G vertical downward shock arrows over chassis + 0.5G lateral side-slope arrow
    a_lc2_f = Part.makeCompound([
        _make_3d_arrow((-240.0,  220.0, 740.0), (-240.0,  220.0, 520.0), shaft_r=10, head_r=24, head_len=54),
        _make_3d_arrow(( 240.0,  220.0, 740.0), ( 240.0,  220.0, 520.0), shaft_r=10, head_r=24, head_len=54),
        _make_3d_arrow((-240.0, -240.0, 740.0), (-240.0, -240.0, 520.0), shaft_r=10, head_r=24, head_len=54),
        _make_3d_arrow(( 240.0, -240.0, 740.0), ( 240.0, -240.0, 520.0), shaft_r=10, head_r=24, head_len=54),
        _make_3d_arrow((-520.0,    0.0, 460.0), (-365.0,    0.0, 460.0), shaft_r=9,  head_r=21, head_len=48),
    ])
    _add_styled_part(doc, arr_grp, "Arrows_LC2", "LC2 Loads: 3.0G Bump + 0.5G Side-Slope", a_lc2_f, red, trans=10)

    # LC3 Arrows: Unsupported RL wheel drop arrow (crimson) + 3 green ground-support rings (FR, FL, RR)
    a_lc3_drop = _make_3d_arrow((-325.0, -340.0, 120.0), (-325.0, -340.0, -55.0), shaft_r=11, head_r=26, head_len=55)
    a_lc3_sup = Part.makeCompound([
        _make_support_ring( 325.0,  340.0, 180.0, r_out=54, r_in=38, width=106),
        _make_support_ring(-325.0,  340.0, 180.0, r_out=54, r_in=38, width=106),
        _make_support_ring( 325.0, -340.0, 180.0, r_out=54, r_in=38, width=106),
    ])
    _add_styled_part(doc, arr_grp, "Arrows_LC3", "LC3 Load: Unsupported RL Wheel Drop", a_lc3_drop, red, trans=10)
    _add_styled_part(doc, arr_grp, "Arrows_LC3_Supports", "LC3 Supports: 3 Planted Wheels", a_lc3_sup, emerald, trans=28)

    # LC4 Arrows: 1500 N front bumper boulder hit + 1000 N oblique rock strike on 35-deg front skid ramp
    a_lc4_f = Part.makeCompound([
        _make_3d_arrow((0.0, 640.0, 470.0), (0.0, 452.0, 470.0), shaft_r=12, head_r=27, head_len=58),
        _make_3d_arrow((0.0, 610.0,  45.0), (0.0, 455.0, 155.0), shaft_r=10, head_r=24, head_len=52),
    ])
    _add_styled_part(doc, arr_grp, "Arrows_LC4", "LC4 Loads: 1500N Bumper + 1000N Skid Rock Strike", a_lc4_f, red, trans=10)

    # LC6 Arrows: 1500 N upward axial + 300 N side rock hit right on Hardox beveled tip (-200mm)
    a_lc6_f = Part.makeCompound([
        _make_3d_arrow((0.0, 25.0, -350.0), (0.0, 25.0, -203.0), shaft_r=9, head_r=22, head_len=48),
        _make_3d_arrow((0.0, 200.0, -185.0), (0.0, 52.0, -185.0), shaft_r=7, head_r=17, head_len=38),
    ])
    _add_styled_part(doc, arr_grp, "Arrows_LC6", "LC6 Loads: 1500N Plunge + 300N Rock Snag", a_lc6_f, red, trans=10)

    # LC7 Arrows: 1400 N vertical 3.0G bump (+Z) + 350 N lateral slope (+X) + peak 95 Nm torque couple on wheel adapter
    a_lc7_f = Part.makeCompound([
        _make_3d_arrow((455.0, 340.0,  45.0), (455.0, 340.0, 118.0), shaft_r=5.5, head_r=13, head_len=28),
        _make_3d_arrow((470.0, 340.0, 180.0), (545.0, 340.0, 180.0), shaft_r=4.5, head_r=11, head_len=24),
    ])
    a_lc7_t = Part.makeCompound([
        _make_3d_arrow((448.0, 385.0, 238.0), (448.0, 295.0, 238.0), shaft_r=4.0, head_r=10, head_len=22),
        _make_3d_arrow((448.0, 295.0, 122.0), (448.0, 385.0, 122.0), shaft_r=4.0, head_r=10, head_len=22),
    ])
    _add_styled_part(doc, arr_grp, "Arrows_LC7", "LC7 Loads: 1400N 3G Bump + 350N Slope", a_lc7_f, red, trans=10)
    _add_styled_part(doc, arr_grp, "Arrows_LC7_Torque", "LC7 Peak Stall Torque: 95 Nm", a_lc7_t, amber, trans=10)

    doc.recompute()
    print("[OK] Built complete translucent robot hardware context, 2-layer soil cutaway & 3D engineering load arrows!")


# ==============================================================================
# 4. BULLETPROOF SINGLE-LAYER ACTIVATION (FIXES GROUP VISIBILITY PROPAGATION!)
# ==============================================================================

def _set_vtk_field_and_style(vo, field_name, show_edges=False):
    if vo is None:
        return
    try:
        dm_enums = list(vo.getEnumerationsOfProperty("DisplayMode"))
        vo.DisplayMode = "Surface with Edges" if (show_edges and "Surface with Edges" in dm_enums) else "Surface"
    except Exception:
        pass
    try:
        f_enums = list(vo.getEnumerationsOfProperty("Field"))
        if field_name in f_enums:
            vo.Field = field_name
        else:
            # Friendly fallback mapping
            low = field_name.lower()
            for cand in f_enums:
                if low in cand.lower():
                    vo.Field = cand
                    break
    except Exception:
        pass


def activate_investor_case(doc, case_id, mode_idx=1, field="Stress_MPa_LoadPath",
                           warp_factor=None, show_robot=True, show_soil=True,
                           show_arrows=True, show_ghost=False, show_edges=False,
                           camera_preset=None):
    """Bulletproof single-layer FEA case activation — zero overlapping meshes or modal ghosts!"""
    # 1. Strictly hide EVERY FEM mesh, result, pipeline, warp, and load-case group first
    for o in doc.Objects:
        if any(o.isDerivedFrom(t) for t in (
            "Fem::FemMeshObject", "Fem::FemResultObject",
            "Fem::FemPostPipeline", "Fem::FemPostWarpVectorFilter"
        )):
            if App.GuiUp and o.ViewObject:
                o.ViewObject.Visibility = False
    for gname in list(CASE_GROUPS.values()) + ["Shared_FemMeshes", "Reference_Ghosts", "Context_FullRobot", "Context_SubmodelGhost", "Context_LoadArrows"]:
        g = _get_group(doc, gname)
        if g and App.GuiUp and g.ViewObject:
            g.ViewObject.Visibility = False

    # 2. Locate exact target Pipeline & Warp
    grp = _get_group(doc, CASE_GROUPS[case_id])
    if grp is None:
        return None, None
    pipes = [o for o in grp.Group if o.isDerivedFrom("Fem::FemPostPipeline")]
    if not pipes:
        return None, None
    if case_id == "LC5":
        want = f"Mode{int(mode_idx)}"
        pipe = next((p for p in pipes if want in p.Name or want in p.Label), pipes[0])
    else:
        pipe = pipes[0]
    warp = next((f for f in _pipe_filters(pipe) if f.isDerivedFrom("Fem::FemPostWarpVectorFilter")), None)

    if warp is not None:
        if warp_factor is not None:
            warp.Factor = float(warp_factor)
        elif hasattr(pipe, "SmartWarpDefault"):
            warp.Factor = float(pipe.SmartWarpDefault)

    # 3. CRITICAL: Turn group ON first, then immediately hide every child EXCEPT the single active Warp!
    if App.GuiUp:
        if grp.ViewObject:
            grp.ViewObject.Visibility = True
        for ch in grp.Group:
            if ch.ViewObject:
                ch.ViewObject.Visibility = False
            for flt in _pipe_filters(ch):
                if flt.ViewObject:
                    flt.ViewObject.Visibility = False

        active_vtk = warp if warp is not None else pipe
        if case_id == "LC5" and field in ("Stress_MPa_LoadPath", "Stress_MPa_Full", "von Mises Stress"):
            field = "Mode_Amplitude_Norm"
        _set_vtk_field_and_style(pipe.ViewObject, field, show_edges=show_edges)
        _set_vtk_field_and_style(active_vtk.ViewObject, field, show_edges=show_edges)
        if pipe.ViewObject:
            pipe.ViewObject.Visibility = (warp is None)
        active_vtk.ViewObject.Visibility = True
        try:
            pipe.ViewObject.updateColorBars()
        except Exception:
            pass

        # 4. Context Robot Hardware & 2-Layer Soil
        ctx_grp = _get_group(doc, "Context_FullRobot")
        sub_grp = _get_group(doc, "Context_SubmodelGhost")

        if case_id in ("LC1", "LC2", "LC3", "LC4", "LC5"):
            if ctx_grp and ctx_grp.ViewObject:
                ctx_grp.ViewObject.Visibility = True
                for ch in ctx_grp.Group:
                    if not ch.ViewObject:
                        continue
                    if "Soil" in ch.Name:
                        ch.ViewObject.Visibility = bool(show_soil)
                    elif ch.Name == "Ctx_Probe_Plunged_20cm":
                        # Show plunged soil probe prominently in LC1, subtly in other chassis cases if robot ON
                        ch.ViewObject.Visibility = bool(show_robot and case_id == "LC1")
                    else:
                        ch.ViewObject.Visibility = bool(show_robot)
        elif case_id == "LC6":
            # Show translucent mast & rover chassis + 2-layer soil around the glowing Z-Probe!
            if ctx_grp and ctx_grp.ViewObject:
                ctx_grp.ViewObject.Visibility = True
                for ch in ctx_grp.Group:
                    if ch.ViewObject:
                        ch.ViewObject.Visibility = bool(show_soil) if "Soil" in ch.Name else False
            if sub_grp and sub_grp.ViewObject:
                sub_grp.ViewObject.Visibility = bool(show_robot)
                for ch in sub_grp.Group:
                    if ch.ViewObject:
                        ch.ViewObject.Visibility = bool(show_robot and "LC6" in ch.Name)
        elif case_id == "LC7":
            # Show translucent FR portal pod, UCF205 bearings, motor & ATV wheel around glowing C45 axle!
            if sub_grp and sub_grp.ViewObject:
                sub_grp.ViewObject.Visibility = bool(show_robot)
                for ch in sub_grp.Group:
                    if ch.ViewObject:
                        ch.ViewObject.Visibility = bool(show_robot and "LC7" in ch.Name)

        # 5. 3D Crimson Force & Emerald Support Arrows
        arr_grp = _get_group(doc, "Context_LoadArrows")
        if arr_grp and arr_grp.ViewObject:
            arr_grp.ViewObject.Visibility = bool(show_arrows and case_id != "LC5")
            for ch in arr_grp.Group:
                if ch.ViewObject:
                    ch.ViewObject.Visibility = bool(show_arrows and ch.Name.startswith(f"Arrows_{case_id}"))

        # 6. Undeformed Reference Wireframe Ghost (optional)
        gh_grp = _get_group(doc, "Reference_Ghosts")
        if gh_grp and gh_grp.ViewObject:
            gh_grp.ViewObject.Visibility = bool(show_ghost)
            domain_key = "ZProbe" if case_id == "LC6" else ("DriveAxle" if case_id == "LC7" else "Chassis")
            for ch in gh_grp.Group:
                if ch.ViewObject:
                    ch.ViewObject.Visibility = bool(show_ghost and domain_key in ch.Name)

        doc.recompute()
        if camera_preset and Gui.ActiveDocument and Gui.ActiveDocument.ActiveView:
            set_camera(Gui.ActiveDocument.ActiveView, camera_preset)
        Gui.updateGui()
    return pipe, warp


# ==============================================================================
# 5. POLISHED 1920x1080 INVESTOR STUDIO RENDER SUITE (16 VIEWS)
# ==============================================================================

POLISHED_SHOTS = [
    # (filename, case_id, mode_idx, field, camera_preset, show_robot, show_soil, show_arrows, show_ghost, show_edges)
    ("01_LC1_SoilPlunge_HeroFront_vM.png",      "LC1", 1, "Stress_MPa_LoadPath", "hero_front_iso",  True,  True,  True,  False, False),
    ("02_LC1_SoilPlunge_MastCloseUp_vM.png",    "LC1", 1, "Stress_MPa_LoadPath", "mast_pyramid",    True,  False, True,  False, False),
    ("03_LC1_SoilPlunge_Displacement.png",      "LC1", 1, "Disp_mm",             "hero_front_iso",  True,  True,  True,  False, False),
    ("04_LC2_OffRoad3G_HeroFront_vM.png",       "LC2", 1, "Stress_MPa_LoadPath", "hero_front_iso",  True,  True,  True,  False, False),
    ("05_LC2_OffRoad3G_PortalCloseUp_vM.png",   "LC2", 1, "Stress_MPa_LoadPath", "portal_drop_pod", True,  False, False, False, False),
    ("06_LC3_TorsionalTwist_RearPortal_vM.png", "LC3", 1, "Stress_MPa_LoadPath", "rear_portal_iso", True,  True,  True,  False, False),
    ("07_LC3_TorsionalTwist_Displacement.png",  "LC3", 1, "Disp_mm",             "rear_portal_iso", True,  True,  True,  False, False),
    ("08_LC4_ImpactStall_HeroFront_vM.png",     "LC4", 1, "Stress_MPa_LoadPath", "hero_front_iso",  True,  True,  True,  False, False),
    ("09_LC4_ImpactStall_PortalSkid_vM.png",    "LC4", 1, "Stress_MPa_LoadPath", "portal_drop_pod", True,  False, True,  False, False),
    ("10_LC5_Modal_Mode1_Disp.png",             "LC5", 1, "Mode_Amplitude_Norm", "hero_front_iso",  True,  False, False, False, False),
    ("11_LC5_Modal_Mode2_Disp.png",             "LC5", 2, "Mode_Amplitude_Norm", "rear_portal_iso", True,  False, False, False, False),
    ("12_LC5_Modal_Mode3_Disp.png",             "LC5", 3, "Mode_Amplitude_Norm", "hero_front_iso",  True,  False, False, False, False),
    ("13_LC6_ZProbe_20cmPlunge_vM.png",         "LC6", 1, "Stress_MPa_LoadPath", "zprobe_20cm",     True,  True,  True,  False, False),
    ("14_LC6_ZProbe_20cmPlunge_Disp.png",       "LC6", 1, "Disp_mm",             "zprobe_20cm",     True,  True,  True,  False, False),
    ("15_LC7_DriveAxle_C45_Keyway_vM.png",      "LC7", 1, "Stress_MPa_LoadPath", "axle_keyway",     True,  False, True,  False, False),
    ("16_LC7_DriveAxle_C45_Keyway_Disp.png",    "LC7", 1, "Disp_mm",             "axle_keyway",     True,  False, True,  False, False),
]


def upgrade_save_and_render():
    doc = App.getDocument("Kret_Pomiarowy_V4_Full_FEA_Suite")
    if doc is None:
        doc = App.openDocument(SUITE_PATH)
    App.setActiveDocument(doc.Name)
    Gui.ActiveDocument = Gui.getDocument(doc.Name)

    upgrade_all_vtk_pipelines(doc)
    build_rich_robot_context_and_arrows(doc)
    apply_studio_rendering_settings(show_navicube=False)

    os.makedirs(RENDERS_DIR, exist_ok=True)
    view = Gui.ActiveDocument.ActiveView
    rendered = []
    for fname, cid, midx, fld, cam, s_rob, s_soil, s_arr, s_gh, s_ed in POLISHED_SHOTS:
        activate_investor_case(
            doc, cid, mode_idx=midx, field=fld,
            show_robot=s_rob, show_soil=s_soil, show_arrows=s_arr,
            show_ghost=s_gh, show_edges=s_ed, camera_preset=cam,
        )
        Gui.updateGui()
        out_path = os.path.join(RENDERS_DIR, fname)
        view.saveImage(out_path, 1920, 1080, "Current")
        rendered.append(out_path)
        print(f"  [POLISHED RENDER] {fname}")

    # Restore NaviCube for live interactive presentation & leave LC1 looking jaw-dropping!
    apply_studio_rendering_settings(show_navicube=True)
    activate_investor_case(
        doc, "LC1", mode_idx=1, field="Stress_MPa_LoadPath",
        show_robot=True, show_soil=True, show_arrows=True,
        show_ghost=False, show_edges=False, camera_preset="hero_front_iso",
    )
    doc.saveAs(SUITE_PATH)
    print(f"[SAVED UPGRADED SUITE] {SUITE_PATH}")
    return rendered
