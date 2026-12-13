#!/usr/bin/env python3
"""
Kret Pomiarowy V4 — Investor-Grade Full Stress Simulation Suite Builder & Studio Renderer
=========================================================================================

Run inside FreeCAD GUI to:
  1. Assemble a single, clean, fast-opening master FEA showcase document:
       /home/lemon/freecadprojects/Kret_pomiarowy/Kret_Pomiarowy_V4_Full_FEA_Suite.FCStd
     - Imports all solved CalculiX Fem::FemResultObject cases from:
         * fea_v4/Kret_V4_Chassis_LC1.FCStd .. LC5.FCStd (fallback: Kret_V4_Chassis_FEA.FCStd)
         * fea_v4/Kret_V4_ZProbe_FEA.FCStd  (LC6: -20 cm Soil Plunge)
         * fea_v4/Kret_V4_DriveAxle_FEA.FCStd (LC7: C45 Ø25 Axle & Keyway)
     - Shares ONE Chassis_ResultMesh across matching chassis cases + ONE Chassis_Reference_Ghost
       (plus ZProbe_Reference_Ghost & DriveAxle_Reference_Ghost) — zero unnecessary duplication!
     - Builds lightweight translucent visual context geometry (`Context_Wheels_Soil`):
       the 4 exact ATV 145/70-6 knobby tires + 6" rims from cad_v4 and the 20 cm soil cutaway
       slab (Z = -200..0 mm) so the stress-colored chassis sits on real translucent tires above soil!
     - Creates clean VTK Fem::FemPostPipeline + Fem::FemPostWarpVectorFilter objects organized in:
         01_LC1_SoilPlunge
         02_LC2_OffRoad3G
         03_LC3_TorsionalTwist
         04_LC4_ImpactStall
         05_LC5_ModalModes
         06_LC6_ZProbe_20cm
         07_LC7_DriveAxle_C45
  2. Render crisp 1920x1080 orthographic engineering studio PNGs into:
       /home/lemon/freecadprojects/Kret_pomiarowy/renders_fea_v4/

Usage inside FreeCAD GUI:
    import sys
    sys.path.insert(0, "/home/lemon/freecadprojects/Kret_pomiarowy/fea_v4")
    import build_investor_suite
    doc, summary = build_investor_suite.build_all_and_render()
"""

import os
import sys

FEA_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(FEA_DIR)
CAD_V4_DIR = os.path.join(PROJECT_DIR, "cad_v4")

for _p in (FEA_DIR, CAD_V4_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import FreeCAD as App
import Part
import ObjectsFem

if App.GuiUp:
    import FreeCADGui as Gui
    from PySide import QtGui
else:
    Gui = None
    QtGui = None

MASTER_SUITE_DOC_NAME = "Kret_Pomiarowy_V4_Full_FEA_Suite"
MASTER_SUITE_PATH = os.path.join(PROJECT_DIR, "Kret_Pomiarowy_V4_Full_FEA_Suite.FCStd")
RENDERS_DIR = os.path.join(PROJECT_DIR, "renders_fea_v4")

CHASSIS_FALLBACK_PATH = os.path.join(FEA_DIR, "Kret_V4_Chassis_FEA.FCStd")
ZPROBE_PATH = os.path.join(FEA_DIR, "Kret_V4_ZProbe_FEA.FCStd")
AXLE_PATH = os.path.join(FEA_DIR, "Kret_V4_DriveAxle_FEA.FCStd")
CHASSIS_JSON_PATH = os.path.join(FEA_DIR, "results_chassis.json")
SUBMODELS_JSON_PATH = os.path.join(FEA_DIR, "results_submodels.json")


# ==============================================================================
# 1. LOAD CASE REGISTRY & INVESTOR CAMERA PRESETS
# ==============================================================================

CASE_SPECS = [
    {
        "id": "LC1",
        "group_name": "01_LC1_SoilPlunge",
        "group_label": "01_LC1_SoilPlunge",
        "tag": "LC1_SoilPlunge",
        "domain": "chassis",
        "analysis_prefix": "LC1_",
        "primary_file": os.path.join(FEA_DIR, "Kret_V4_Chassis_LC1.FCStd"),
        "fallback_file": CHASSIS_FALLBACK_PATH,
        "default_field": "von Mises Stress",
        "target_visual_disp_mm": 36.0,
        "default_camera": "hero_front_iso",
        "show_wheels_default": True,
        "show_soil_default": True,
        "is_modal": False,
    },
    {
        "id": "LC2",
        "group_name": "02_LC2_OffRoad3G",
        "group_label": "02_LC2_OffRoad3G",
        "tag": "LC2_OffRoad3G",
        "domain": "chassis",
        "analysis_prefix": "LC2_",
        "primary_file": os.path.join(FEA_DIR, "Kret_V4_Chassis_LC2.FCStd"),
        "fallback_file": CHASSIS_FALLBACK_PATH,
        "default_field": "von Mises Stress",
        "target_visual_disp_mm": 36.0,
        "default_camera": "hero_front_iso",
        "show_wheels_default": True,
        "show_soil_default": True,
        "is_modal": False,
    },
    {
        "id": "LC3",
        "group_name": "03_LC3_TorsionalTwist",
        "group_label": "03_LC3_TorsionalTwist",
        "tag": "LC3_TorsionalTwist",
        "domain": "chassis",
        "analysis_prefix": "LC3_",
        "primary_file": os.path.join(FEA_DIR, "Kret_V4_Chassis_LC3.FCStd"),
        "fallback_file": CHASSIS_FALLBACK_PATH,
        "default_field": "von Mises Stress",
        "target_visual_disp_mm": 42.0,
        "default_camera": "rear_portal_iso",
        "show_wheels_default": True,
        "show_soil_default": True,
        "is_modal": False,
    },
    {
        "id": "LC4",
        "group_name": "04_LC4_ImpactStall",
        "group_label": "04_LC4_ImpactStall",
        "tag": "LC4_ImpactStall",
        "domain": "chassis",
        "analysis_prefix": "LC4_",
        "primary_file": os.path.join(FEA_DIR, "Kret_V4_Chassis_LC4.FCStd"),
        "fallback_file": CHASSIS_FALLBACK_PATH,
        "default_field": "von Mises Stress",
        "target_visual_disp_mm": 36.0,
        "default_camera": "hero_front_iso",
        "show_wheels_default": True,
        "show_soil_default": True,
        "is_modal": False,
    },
    {
        "id": "LC5",
        "group_name": "05_LC5_ModalModes",
        "group_label": "05_LC5_ModalModes",
        "tag": "LC5_Modal",
        "domain": "chassis",
        "analysis_prefix": "LC5_",
        "primary_file": os.path.join(FEA_DIR, "Kret_V4_Chassis_LC5.FCStd"),
        "fallback_file": CHASSIS_FALLBACK_PATH,
        "default_field": "Displacement Magnitude",
        "target_visual_disp_mm": 55.0,
        "default_camera": "hero_front_iso",
        "show_wheels_default": True,
        "show_soil_default": False,
        "is_modal": True,
        "max_modes": 3,
    },
    {
        "id": "LC6",
        "group_name": "06_LC6_ZProbe_20cm",
        "group_label": "06_LC6_ZProbe_20cm",
        "tag": "LC6_ZProbe_20cm",
        "domain": "zprobe",
        "analysis_prefix": "LC6_",
        "primary_file": ZPROBE_PATH,
        "fallback_file": None,
        "default_field": "von Mises Stress",
        "target_visual_disp_mm": 22.0,
        "default_camera": "zprobe_20cm",
        "show_wheels_default": False,
        "show_soil_default": True,
        "is_modal": False,
    },
    {
        "id": "LC7",
        "group_name": "07_LC7_DriveAxle_C45",
        "group_label": "07_LC7_DriveAxle_C45",
        "tag": "LC7_DriveAxle_C45",
        "domain": "axle",
        "analysis_prefix": "LC7_",
        "primary_file": AXLE_PATH,
        "fallback_file": None,
        "default_field": "von Mises Stress",
        "target_visual_disp_mm": 8.0,
        "default_camera": "axle_keyway",
        "show_wheels_default": False,
        "show_soil_default": False,
        "is_modal": False,
    },
]

CASE_BY_ID = {spec["id"]: spec for spec in CASE_SPECS}

# Exact orthographic camera presets (right-shift leaves clean whitespace for VTK colorbar)
CAMERA_PRESETS = {
    "hero_front_iso": {
        "label": "Hero Front ISO",
        "target": (0.0, -25.0, 620.0),
        "eye_dir": (1.05, 1.25, 0.58),
        "distance": 3400.0,
        "height": 1950.0,
        "right_shift_frac": 0.06,
    },
    "rear_portal_iso": {
        "label": "Rear Portal ISO",
        "target": (-15.0, -70.0, 630.0),
        "eye_dir": (-1.15, -1.20, 0.52),
        "distance": 3400.0,
        "height": 2080.0,
        "right_shift_frac": 0.06,
    },
    "mast_pyramid": {
        "label": "Mast Pyramid Close-Up",
        "target": (0.0, -85.0, 880.0),
        "eye_dir": (1.05, 1.15, 0.35),
        "distance": 2200.0,
        "height": 1120.0,
        "right_shift_frac": 0.06,
    },
    "portal_drop_pod": {
        "label": "Portal Drop-Pod",
        "target": (220.0, 240.0, 290.0),
        "eye_dir": (1.15, 1.05, 0.42),
        "distance": 1600.0,
        "height": 660.0,
        "right_shift_frac": 0.06,
    },
    "zprobe_20cm": {
        "label": "Z-Probe -20cm",
        "target": (0.0, -15.0, 265.0),
        "eye_dir": (1.25, 0.85, 0.28),
        "distance": 1800.0,
        "height": 1080.0,
        "right_shift_frac": 0.06,
    },
    "axle_keyway": {
        "label": "C45 Axle & Keyway",
        "target": (348.0, 340.0, 180.0),
        "eye_dir": (0.68, -1.15, 0.58),
        "distance": 750.0,
        "height": 265.0,
        "right_shift_frac": 0.06,
    },
}


# ==============================================================================
# 2. VTK POST-PROCESSING & VIEWPORT HELPERS
# ==============================================================================

def _pack_rgba_pref(r, g, b, a=255):
    """Pack 0..255 RGBA into unsigned 32-bit int used by FreeCAD View preferences."""
    return ((int(r) & 255) << 24) | ((int(g) & 255) << 16) | ((int(b) & 255) << 8) | (int(a) & 255)


def compute_smart_warp_factor(max_disp_mm, target_visual_mm=36.0, min_factor=0.5, max_factor=500.0):
    """Compute a readable exaggerated deformation factor for tiny elastic deflections."""
    if max_disp_mm is None or max_disp_mm <= 1e-9:
        return 50.0
    raw = float(target_visual_mm) / float(max_disp_mm)
    clamped = max(float(min_factor), min(float(max_factor), raw))
    return round(clamped, 2 if clamped < 10.0 else 1)


def _get_result_max_disp(res_obj):
    """Return max nodal displacement magnitude from a Fem::FemResultObject."""
    try:
        dl = res_obj.DisplacementLengths
        if dl:
            return float(max(dl))
    except Exception:
        pass
    try:
        dv = res_obj.DisplacementVectors
        if dv:
            return float(max(v.Length for v in dv))
    except Exception:
        pass
    return 0.0


def set_vtk_display_mode(vp, show_edges=False):
    """Set VTK DisplayMode to 'Surface' or 'Surface with Edges' safely across FreeCAD builds."""
    if vp is None:
        return
    try:
        enums = list(vp.getEnumerationsOfProperty("DisplayMode"))
    except Exception:
        enums = ["Surface", "Surface with Edges"]

    if show_edges:
        for cand in ("Surface with Edges", "Surface With Edges"):
            if cand in enums:
                vp.DisplayMode = cand
                return
        for e in enums:
            low = e.lower()
            if "surface" in low and "edge" in low:
                vp.DisplayMode = e
                return
    if "Surface" in enums:
        vp.DisplayMode = "Surface"
    elif enums:
        vp.DisplayMode = enums[0]


def set_vtk_field(vp, requested_field):
    """
    Map human-friendly field names ('von Mises Stress', 'Displacement Magnitude',
    'Major Principal Stress', 'Tresca Stress') to the exact VTK PointData array name
    present on the pipeline/warp ViewObject. Returns the applied field label.
    """
    if vp is None:
        return requested_field
    try:
        enums = list(vp.getEnumerationsOfProperty("Field"))
    except Exception:
        enums = []

    if not enums:
        try:
            vp.Field = requested_field
        except Exception:
            pass
        return requested_field

    enums_low = {e.lower(): e for e in enums}

    alias_map = {
        "von mises stress": [
            "von mises stress", "von mises", "vonmises", "mises",
        ],
        "displacement magnitude": [
            "displacement magnitude", "displacement length", "displacement", "displacementvectors",
        ],
        "major principal stress": [
            "major principal stress", "max principal stress", "major principal",
            "max principal", "principalmax", "principal max",
        ],
        "tresca stress": [
            "tresca stress", "max shear stress (tresca)", "tresca",
            "max shear stress", "max shear", "maxshear",
        ],
    }

    req_low = (requested_field or "von Mises Stress").strip().lower()
    candidates = alias_map.get(req_low, [req_low])

    # Fallback chain if a stress field is requested on a modal eigenvector result
    fallback_candidates = [
        "displacement magnitude", "displacement", "von mises stress", "von mises",
    ]

    def _pick(cands):
        for c in cands:
            if c in enums_low:
                return enums_low[c]
        for c in cands:
            for elow, orig in enums_low.items():
                if c in elow:
                    return orig
        return None

    chosen = _pick(candidates) or _pick(fallback_candidates)
    if chosen:
        try:
            vp.Field = chosen
        except Exception:
            pass
        # If vector Displacement was chosen, make sure VectorMode is Magnitude
        if "displacement" in chosen.lower() and hasattr(vp, "VectorMode"):
            try:
                v_enums = list(vp.getEnumerationsOfProperty("VectorMode"))
                if "Magnitude" in v_enums:
                    vp.VectorMode = "Magnitude"
            except Exception:
                pass
        return chosen
    return requested_field


def configure_studio_viewport(view, light_gradient=True):
    """Apply crisp engineering studio background + orthographic camera + corner triad."""
    if not App.GuiUp or view is None:
        return
    p = App.ParamGet("User parameter:BaseApp/Preferences/View")
    p.SetBool("CornerCoordSystem", True)
    p.SetBool("RadialGradient", False)
    if light_gradient:
        p.SetBool("Simple", False)
        p.SetBool("Gradient", True)
        # Dark-slate industrial FEA studio gradient so crisp white VTK colorbar labels pop cleanly!
        p.SetUnsigned("BackgroundColor2", _pack_rgba_pref(22, 30, 44, 255))
        p.SetUnsigned("BackgroundColor3", _pack_rgba_pref(46, 58, 76, 255))
        p.SetUnsigned("BackgroundColor", _pack_rgba_pref(30, 40, 56, 255))
    else:
        p.SetBool("Gradient", False)
        p.SetBool("Simple", True)
        p.SetUnsigned("BackgroundColor", _pack_rgba_pref(255, 255, 255, 255))

    try:
        view.setCameraType("Orthographic")
    except Exception:
        pass


def set_camera_preset(view, preset_key):
    """Set exact deterministic orthographic studio camera (Coin3D) matching CAMERA_PRESETS."""
    if not App.GuiUp or view is None or preset_key not in CAMERA_PRESETS:
        return
    spec = CAMERA_PRESETS[preset_key]
    try:
        view.setCameraType("Orthographic")
    except Exception:
        pass

    target = App.Vector(*spec["target"])
    z_cam = App.Vector(*spec["eye_dir"])
    z_cam.normalize()

    world_up = App.Vector(0.0, 0.0, 1.0)
    if abs(z_cam.dot(world_up)) > 0.995:
        world_up = App.Vector(0.0, 1.0, 0.0)

    x_cam = world_up.cross(z_cam)
    x_cam.normalize()
    y_cam = z_cam.cross(x_cam)
    y_cam.normalize()

    height = float(spec["height"])
    dist = float(spec["distance"])
    shift_r = float(spec.get("right_shift_frac", 0.0)) * height
    target_shifted = target + x_cam * shift_r
    eye = target_shifted + z_cam * dist

    rot_mat = App.Matrix(
        x_cam.x, y_cam.x, z_cam.x, 0.0,
        x_cam.y, y_cam.y, z_cam.y, 0.0,
        x_cam.z, y_cam.z, z_cam.z, 0.0,
        0.0,     0.0,     0.0,     1.0,
    )
    q = App.Placement(rot_mat).Rotation.Q

    cam = view.getCameraNode()
    cam.position.setValue(eye.x, eye.y, eye.z)
    cam.orientation.setValue(q[0], q[1], q[2], q[3])
    cam.focalDistance.setValue(dist)
    if hasattr(cam, "height"):
        cam.height.setValue(height)
    if hasattr(cam, "nearDistance"):
        cam.nearDistance.setValue(max(1.0, dist * 0.01))
    if hasattr(cam, "farDistance"):
        cam.farDistance.setValue(dist * 10.0)


def _flush_gui(doc, recompute_objs=None):
    """Recompute minimally and flush Qt/Coin3D events before capture or display."""
    if recompute_objs:
        try:
            doc.recompute(list(recompute_objs))
        except Exception:
            doc.recompute()
    else:
        doc.recompute()
    if App.GuiUp:
        Gui.updateGui()
        if QtGui is not None:
            QtGui.QApplication.processEvents()


# ==============================================================================
# 3. DOCUMENT IMPORT, MESH DEDUPLICATION & CONTEXT GEOMETRY BUILDERS
# ==============================================================================

def _open_doc_safe(path):
    """Open an FCStd document without disturbing already-open user documents."""
    abs_target = os.path.abspath(path)
    for d in App.listDocuments().values():
        if d.FileName and os.path.abspath(d.FileName) == abs_target:
            return d, False  # already open; do not close later
    try:
        d = App.openDocument(path, hidden=True)
    except TypeError:
        d = App.openDocument(path)
    return d, True


def _mesh_signature(fem_mesh):
    """Fast topological fingerprint to safely deduplicate identical chassis result meshes."""
    if fem_mesh is None:
        return None
    nc = int(fem_mesh.NodeCount)
    vc = int(fem_mesh.VolumeCount)
    fc = int(fem_mesh.FaceCount)
    if nc == 0:
        return (0, 0, 0, None, None)
    nodes = fem_mesh.Nodes
    keys = sorted(nodes.keys())
    p_first = nodes[keys[0]]
    p_last = nodes[keys[-1]]
    return (
        nc, vc, fc,
        (keys[0], round(p_first.x, 2), round(p_first.y, 2), round(p_first.z, 2)),
        (keys[-1], round(p_last.x, 2), round(p_last.y, 2), round(p_last.z, 2)),
    )


def _get_or_create_shared_mesh(master_doc, mesh_group, mesh_cache, src_fem_mesh, base_name):
    """Reuse an existing FemMeshObject in master_doc whenever the mesh topology matches."""
    sig = _mesh_signature(src_fem_mesh)
    if sig in mesh_cache:
        return mesh_cache[sig]

    mobj = ObjectsFem.makeMeshResult(master_doc, base_name)
    mobj.Label = base_name
    mobj.FemMesh = src_fem_mesh
    if App.GuiUp and mobj.ViewObject:
        mobj.ViewObject.Visibility = False
    mesh_group.addObject(mobj)
    mesh_cache[sig] = mobj
    return mobj


def _clone_result_object(master_doc, src_res, target_mesh_obj, name, label):
    """Clone a CalculiX FemResultObject into master_doc pointing at target_mesh_obj."""
    dst = ObjectsFem.makeResultMechanical(master_doc, name)
    dst.Label = label
    dst.Mesh = target_mesh_obj

    copy_props = [
        "NodeNumbers",
        "DisplacementVectors",
        "DisplacementLengths",
        "vonMises",
        "PrincipalMax",
        "PrincipalMed",
        "PrincipalMin",
        "MaxShear",
        "NodeStressXX", "NodeStressYY", "NodeStressZZ",
        "NodeStressXY", "NodeStressXZ", "NodeStressYZ",
        "NodeStrainXX", "NodeStrainYY", "NodeStrainZZ",
        "NodeStrainXY", "NodeStrainXZ", "NodeStrainYZ",
        "PS1Vector", "PS2Vector", "PS3Vector",
        "Eigenmode", "EigenmodeFrequency",
        "Stats", "Time",
    ]
    for prop in copy_props:
        if hasattr(src_res, prop) and hasattr(dst, prop):
            try:
                val = getattr(src_res, prop)
                if val is not None:
                    setattr(dst, prop, val)
            except Exception:
                pass

    if App.GuiUp and dst.ViewObject:
        dst.ViewObject.Visibility = False
    return dst


def _create_vtk_pipeline_and_warp(doc, res_obj, tag, default_field, warp_factor, visible=False):
    """
    Create Fem::FemPostPipeline + Fem::FemPostWarpVectorFilter in FreeCAD 27.1 / 1.x.
    Passes [res_obj] as required by FreeCAD 27.1 makePostVtkResult, with safe fallback.
    """
    try:
        pipe = ObjectsFem.makePostVtkResult(doc, [res_obj], tag)
    except TypeError:
        pipe = ObjectsFem.makePostVtkResult(doc, res_obj, tag)

    pipe.Label = f"Pipeline_{tag}"

    warp = ObjectsFem.makePostVtkFilterWarp(doc, pipe, f"Warp_{tag}")
    warp.Label = f"Warp_{tag}"
    if hasattr(warp, "Vector"):
        try:
            v_enums = list(warp.getEnumerationsOfProperty("Vector"))
            for cand in ("Displacement", "DisplacementVectors"):
                if cand in v_enums:
                    warp.Vector = cand
                    break
        except Exception:
            pass
    warp.Factor = float(warp_factor)

    doc.recompute()

    if App.GuiUp:
        if pipe.ViewObject:
            set_vtk_display_mode(pipe.ViewObject, show_edges=False)
            set_vtk_field(pipe.ViewObject, default_field)
            # Keep raw undeformed pipeline hidden so Warp filter renders cleanly without z-fighting
            pipe.ViewObject.Visibility = False
        if warp.ViewObject:
            set_vtk_display_mode(warp.ViewObject, show_edges=False)
            set_vtk_field(warp.ViewObject, default_field)
            warp.ViewObject.Visibility = bool(visible)

    return pipe, warp


def _find_case_results_in_doc(src_doc, analysis_prefix, is_modal=False, max_modes=3):
    """Locate the solved Fem::FemResultObject(s) for a load case inside a source FCStd."""
    analyses = [o for o in src_doc.Objects if o.isDerivedFrom("Fem::FemAnalysis")]
    target_ana = None

    # Prefer exact prefix match (and exclude FineMesh convergence run when fetching LC1)
    for ana in analyses:
        if ana.Name.startswith(analysis_prefix) and "FineMesh" not in ana.Name and "Coarse" not in ana.Name:
            target_ana = ana
            break

    # Fallback: single-analysis file
    if target_ana is None and len(analyses) == 1:
        target_ana = analyses[0]

    if target_ana is not None:
        res_objs = [o for o in target_ana.Group if o.isDerivedFrom("Fem::FemResultObject")]
    else:
        res_objs = [o for o in src_doc.Objects if o.isDerivedFrom("Fem::FemResultObject")]

    if not res_objs:
        return []

    if is_modal:
        res_objs = sorted(res_objs, key=lambda o: int(getattr(o, "Eigenmode", 0)))
        non_zero = [r for r in res_objs if int(getattr(r, "Eigenmode", 0)) > 0]
        if non_zero:
            res_objs = non_zero
        return res_objs[:max_modes]

    return [res_objs[0]]


def _extract_ghost_shape(src_doc, preferred_names):
    """Extract a clean undeformed BRep copy from a source FEA document for wireframe overlay."""
    for pname in preferred_names:
        obj = src_doc.getObject(pname)
        if obj is not None and hasattr(obj, "Shape") and not obj.Shape.isNull():
            return obj.Shape.copy()
    return None


def _add_ghost_object(doc, group, name, label, shape):
    """Add a sleek undeformed wireframe/ghost reference Part::Feature."""
    obj = doc.addObject("Part::Feature", name)
    obj.Label = label
    obj.Shape = shape
    group.addObject(obj)
    if App.GuiUp and obj.ViewObject:
        obj.ViewObject.DisplayMode = "Wireframe"
        obj.ViewObject.LineColor = (0.32, 0.38, 0.46)
        obj.ViewObject.LineWidth = 1.0
        obj.ViewObject.ShapeColor = (0.72, 0.76, 0.82)
        obj.ViewObject.Transparency = 82
        obj.ViewObject.Visibility = False
    return obj


def _build_context_wheels_and_soil(doc):
    """
    Build lightweight translucent visual context geometry directly from cad_v4:
      - 4x ATV 145/70-6 knobby tires (OD=360, W=145, Z=[0..360])
      - 4x 6" deep-dish steel ATV rims
      - 20 cm translucent soil cutaway slab (1500x1500x200 mm, Z=[-200..0])
    """
    ctx_grp = doc.addObject("App::DocumentObjectGroup", "Context_Wheels_Soil")
    ctx_grp.Label = "Context_Wheels_Soil"

    try:
        import sub02_underchassis_drivetrain
        sh_tires, sh_rims = sub02_underchassis_drivetrain.build_atv_wheels()

        tires_obj = doc.addObject("Part::Feature", "Context_ATV_Tires_4x")
        tires_obj.Label = "Context_ATV_Tires_145_70_6_4x"
        tires_obj.Shape = sh_tires
        ctx_grp.addObject(tires_obj)
        if App.GuiUp and tires_obj.ViewObject:
            tires_obj.ViewObject.DisplayMode = "Shaded"
            tires_obj.ViewObject.ShapeColor = (0.14, 0.16, 0.19)
            tires_obj.ViewObject.Transparency = 72
            tires_obj.ViewObject.Visibility = True

        rims_obj = doc.addObject("Part::Feature", "Context_ATV_Rims_4x")
        rims_obj.Label = "Context_ATV_Rims_6in_4x"
        rims_obj.Shape = sh_rims
        ctx_grp.addObject(rims_obj)
        if App.GuiUp and rims_obj.ViewObject:
            rims_obj.ViewObject.DisplayMode = "Shaded"
            rims_obj.ViewObject.ShapeColor = (0.70, 0.74, 0.78)
            rims_obj.ViewObject.Transparency = 76
            rims_obj.ViewObject.Visibility = True
    except Exception as exc:
        print(f"[WARN] Could not build ATV context wheels from cad_v4: {exc}")

    # 20 cm translucent soil cutaway block (Z = -200..0 mm) matching exact probe plunge depth!
    soil_box = Part.makeBox(1500.0, 1500.0, 200.0, App.Vector(-750.0, -750.0, -200.0))
    soil_obj = doc.addObject("Part::Feature", "Context_Soil_Cutaway_20cm")
    soil_obj.Label = "Context_Soil_Cutaway_0_to_20cm"
    soil_obj.Shape = soil_box
    ctx_grp.addObject(soil_obj)
    if App.GuiUp and soil_obj.ViewObject:
        soil_obj.ViewObject.DisplayMode = "Shaded"
        soil_obj.ViewObject.ShapeColor = (0.50, 0.37, 0.24)
        soil_obj.ViewObject.Transparency = 82
        soil_obj.ViewObject.Visibility = True

    return ctx_grp


# ==============================================================================
# 4. MASTER SUITE BUILDER & CASE ACTIVATION
# ==============================================================================

def _get_group(doc, gname):
    """Find an App::DocumentObjectGroup even when FreeCAD prepends '_' to leading-digit names."""
    return doc.getObject(gname) or doc.getObject("_" + gname)


def _find_case_pipeline_and_warp(doc, case_id, mode_idx=1):
    """Locate (group, pipeline, warp) for a given case_id (and mode_idx for LC5)."""
    spec = CASE_BY_ID.get(case_id)
    if spec is None:
        return None, None, None
    grp = _get_group(doc, spec["group_name"])
    if grp is None:
        return None, None, None

    pipelines = [o for o in grp.Group if o.isDerivedFrom("Fem::FemPostPipeline")]
    if not pipelines:
        return grp, None, None

    target_pipe = None
    if spec["is_modal"]:
        want_sub = f"Mode{int(mode_idx)}"
        for p in pipelines:
            if want_sub in p.Label or want_sub in p.Name:
                target_pipe = p
                break
        if target_pipe is None:
            idx = max(0, min(len(pipelines) - 1, int(mode_idx) - 1))
            target_pipe = pipelines[idx]
    else:
        target_pipe = pipelines[0]

    target_warp = None
    for flt in getattr(target_pipe, "Filter", []):
        if flt.isDerivedFrom("Fem::FemPostWarpVectorFilter"):
            target_warp = flt
            break

    return grp, target_pipe, target_warp


def activate_case(doc, case_id, mode_idx=1, field=None, warp_factor=None,
                  show_wheels=None, show_soil=None, show_ghost=False, show_edges=False,
                  camera_preset=None):
    """
    Cleanly switch the active FEA load case inside Kret_Pomiarowy_V4_Full_FEA_Suite:
      - Hides all other pipelines/warps so only ONE VTK scalar colorbar is displayed
      - Configures scalar field, warp factor, mesh edge mode, wheels/soil, ghost & camera
    """
    spec = CASE_BY_ID.get(case_id)
    if spec is None:
        raise ValueError(f"Unknown case_id: {case_id}")

    # 1. Hide every load-case group, pipeline, and warp filter first
    for sp in CASE_SPECS:
        g = _get_group(doc, sp["group_name"])
        if g is None:
            continue
        for o in g.Group:
            if o.isDerivedFrom("Fem::FemPostPipeline"):
                if App.GuiUp and o.ViewObject:
                    o.ViewObject.Visibility = False
                for flt in getattr(o, "Filter", []):
                    if App.GuiUp and flt.ViewObject:
                        flt.ViewObject.Visibility = False
            elif App.GuiUp and o.ViewObject:
                o.ViewObject.Visibility = False
        if App.GuiUp and g.ViewObject:
            g.ViewObject.Visibility = False

    # 2. Show selected load case
    grp, pipe, warp = _find_case_pipeline_and_warp(doc, case_id, mode_idx=mode_idx)
    if grp is None or pipe is None:
        return None, None

    target_field = field or spec["default_field"]
    active_vtk = warp if warp is not None else pipe

    if warp is not None and warp_factor is not None:
        warp.Factor = float(warp_factor)

    if App.GuiUp:
        if grp.ViewObject:
            grp.ViewObject.Visibility = True
        if pipe.ViewObject:
            pipe.ViewObject.Visibility = (warp is None)
        if active_vtk.ViewObject:
            set_vtk_display_mode(active_vtk.ViewObject, show_edges=show_edges)
            set_vtk_field(active_vtk.ViewObject, target_field)
            active_vtk.ViewObject.Visibility = True

    # 3. Context ATV wheels & 20 cm soil cutaway
    sw = spec["show_wheels_default"] if show_wheels is None else bool(show_wheels)
    ss = spec["show_soil_default"] if show_soil is None else bool(show_soil)
    ctx_grp = doc.getObject("Context_Wheels_Soil")
    if ctx_grp is not None and App.GuiUp:
        if ctx_grp.ViewObject:
            ctx_grp.ViewObject.Visibility = bool(sw or ss)
        for o in ctx_grp.Group:
            if not o.ViewObject:
                continue
            if "Soil" in o.Name:
                o.ViewObject.Visibility = ss
            else:
                o.ViewObject.Visibility = sw

    # 4. Undeformed wireframe ghost matched to active domain
    ghost_map = {
        "chassis": "Chassis_Reference_Ghost",
        "zprobe": "ZProbe_Reference_Ghost",
        "axle": "DriveAxle_Reference_Ghost",
    }
    active_ghost_name = ghost_map.get(spec["domain"])
    ghost_grp = doc.getObject("Reference_Ghosts")
    if ghost_grp is not None and App.GuiUp:
        if ghost_grp.ViewObject:
            ghost_grp.ViewObject.Visibility = bool(show_ghost)
        for o in ghost_grp.Group:
            if o.ViewObject:
                o.ViewObject.Visibility = bool(show_ghost and o.Name == active_ghost_name)

    _flush_gui(doc, recompute_objs=[active_vtk])

    # 5. Camera preset
    if App.GuiUp and Gui.ActiveDocument and Gui.ActiveDocument.ActiveView:
        cam_key = camera_preset if camera_preset is not None else spec["default_camera"]
        if cam_key:
            set_camera_preset(Gui.ActiveDocument.ActiveView, cam_key)
            _flush_gui(doc, recompute_objs=None)

    return pipe, warp


def add_pipelines_to_individual_doc(fcstd_path, case_id):
    """Optional helper: also embed VTK Pipeline + Warp directly inside an individual FEA FCStd."""
    if not os.path.exists(fcstd_path):
        return False
    spec = CASE_BY_ID[case_id]
    doc, opened = _open_doc_safe(fcstd_path)
    App.setActiveDocument(doc.Name)
    res_objs = _find_case_results_in_doc(
        doc, spec["analysis_prefix"], is_modal=spec["is_modal"], max_modes=spec.get("max_modes", 3)
    )
    if not res_objs:
        if opened:
            App.closeDocument(doc.Name)
        return False

    # Remove old pipelines if re-running
    for o in list(doc.Objects):
        if o.isDerivedFrom("Fem::FemPostWarpVectorFilter") or o.isDerivedFrom("Fem::FemPostPipeline"):
            doc.removeObject(o.Name)

    for idx, res in enumerate(res_objs, 1):
        tag = f"{spec['tag']}_Mode{idx}" if spec["is_modal"] else spec["tag"]
        max_d = _get_result_max_disp(res)
        wf = compute_smart_warp_factor(max_d, spec["target_visual_disp_mm"])
        _create_vtk_pipeline_and_warp(
            doc, res, tag, spec["default_field"], wf, visible=(idx == 1)
        )

    doc.save()
    if opened:
        App.closeDocument(doc.Name)
    return True


def build_investor_suite(save_path=MASTER_SUITE_PATH, also_add_to_individual_docs=False):
    """
    Build the unified master FreeCAD FEA showcase document:
      Kret_Pomiarowy_V4_Full_FEA_Suite.FCStd
    """
    print("=" * 84)
    print("BUILDING KRET POMIAROWY V4 — FULL INVESTOR FEA SHOWCASE SUITE")
    print("=" * 84)

    # Close existing master suite doc if open
    for dn in list(App.listDocuments().keys()):
        if dn == MASTER_SUITE_DOC_NAME or "Full_FEA_Suite" in dn:
            App.closeDocument(dn)

    master_doc = App.newDocument(MASTER_SUITE_DOC_NAME)
    App.setActiveDocument(master_doc.Name)
    if App.GuiUp:
        Gui.ActiveDocument = Gui.getDocument(master_doc.Name)

    # Top-level visual context & shared reference folders
    _build_context_wheels_and_soil(master_doc)

    ghost_grp = master_doc.addObject("App::DocumentObjectGroup", "Reference_Ghosts")
    ghost_grp.Label = "Reference_Ghosts"
    if App.GuiUp and ghost_grp.ViewObject:
        ghost_grp.ViewObject.Visibility = False

    mesh_grp = master_doc.addObject("App::DocumentObjectGroup", "Shared_FemMeshes")
    mesh_grp.Label = "Shared_FemMeshes"
    if App.GuiUp and mesh_grp.ViewObject:
        mesh_grp.ViewObject.Visibility = False

    mesh_cache = {}
    ghosts_added = set()
    summary = {"loaded_cases": [], "skipped_cases": [], "default_warps": {}}

    # Open fallback chassis doc lazily only if needed
    fallback_doc = None
    fallback_opened = False

    try:
        for spec in CASE_SPECS:
            cid = spec["id"]
            src_doc = None
            src_opened = False
            src_label = None

            if os.path.exists(spec["primary_file"]):
                src_doc, src_opened = _open_doc_safe(spec["primary_file"])
                src_label = os.path.basename(spec["primary_file"])
            elif spec["fallback_file"] and os.path.exists(spec["fallback_file"]):
                if fallback_doc is None:
                    fallback_doc, fallback_opened = _open_doc_safe(spec["fallback_file"])
                src_doc = fallback_doc
                src_opened = False
                src_label = os.path.basename(spec["fallback_file"]) + " (fallback)"

            if src_doc is None:
                print(f"  [SKIP] {cid}: source file not found ({os.path.basename(spec['primary_file'])})")
                summary["skipped_cases"].append(cid)
                continue

            res_list = _find_case_results_in_doc(
                src_doc, spec["analysis_prefix"],
                is_modal=spec["is_modal"],
                max_modes=spec.get("max_modes", 3),
            )
            if not res_list:
                print(f"  [SKIP] {cid}: no FemResultObject found in {src_label}")
                summary["skipped_cases"].append(cid)
                if src_opened:
                    App.closeDocument(src_doc.Name)
                continue

            # Capture ONE clean undeformed ghost shape per structural domain
            domain = spec["domain"]
            if domain not in ghosts_added:
                if domain == "chassis":
                    sh = _extract_ghost_shape(src_doc, ["Chassis_CompSolid"])
                    if sh:
                        _add_ghost_object(master_doc, ghost_grp, "Chassis_Reference_Ghost",
                                          "Chassis_Reference_Ghost", sh)
                        ghosts_added.add(domain)
                elif domain == "zprobe":
                    sh = _extract_ghost_shape(src_doc, ["ZProbe_CompSolid"])
                    if sh:
                        _add_ghost_object(master_doc, ghost_grp, "ZProbe_Reference_Ghost",
                                          "ZProbe_Reference_Ghost", sh)
                        ghosts_added.add(domain)
                elif domain == "axle":
                    sh = _extract_ghost_shape(src_doc, ["DriveAxle_CompSolid"])
                    if sh:
                        _add_ghost_object(master_doc, ghost_grp, "DriveAxle_Reference_Ghost",
                                          "DriveAxle_Reference_Ghost", sh)
                        ghosts_added.add(domain)

            # Switch active document back to master_doc before adding FEM objects
            App.setActiveDocument(master_doc.Name)
            if App.GuiUp:
                Gui.ActiveDocument = Gui.getDocument(master_doc.Name)

            case_grp = master_doc.addObject("App::DocumentObjectGroup", spec["group_name"])
            case_grp.Label = spec["group_label"]

            mesh_name_map = {
                "chassis": "Chassis_ResultMesh",
                "zprobe": "ZProbe_ResultMesh",
                "axle": "DriveAxle_ResultMesh",
            }

            for m_idx, src_res in enumerate(res_list, 1):
                src_mesh_obj = getattr(src_res, "Mesh", None)
                if src_mesh_obj is None or src_mesh_obj.FemMesh is None:
                    print(f"  [WARN] {cid}: result {src_res.Name} has no FemMesh; skipping.")
                    continue

                shared_mesh = _get_or_create_shared_mesh(
                    master_doc, mesh_grp, mesh_cache,
                    src_mesh_obj.FemMesh,
                    mesh_name_map.get(domain, f"Mesh_{cid}"),
                )

                if spec["is_modal"]:
                    eig_num = int(getattr(src_res, "Eigenmode", m_idx)) or m_idx
                    eig_hz = float(getattr(src_res, "EigenmodeFrequency", 0.0))
                    tag = f"{spec['tag']}_Mode{eig_num}"
                    res_label = f"Result_LC5_Mode{eig_num}_{eig_hz:.1f}Hz"
                else:
                    tag = spec["tag"]
                    res_label = f"Result_{tag}"

                res_copy = _clone_result_object(
                    master_doc, src_res, shared_mesh, f"Result_{tag}", res_label
                )
                case_grp.addObject(res_copy)

                max_disp = _get_result_max_disp(res_copy)
                wf = compute_smart_warp_factor(max_disp, spec["target_visual_disp_mm"])
                summary["default_warps"][tag] = {"warp_factor": wf, "max_disp_mm": round(max_disp, 4)}

                pipe, _warp = _create_vtk_pipeline_and_warp(
                    master_doc, res_copy, tag,
                    default_field=spec["default_field"],
                    warp_factor=wf,
                    visible=False,
                )
                try:
                    pipe.addProperty("App::PropertyFloat", "SmartWarpDefault", "Showcase",
                                     "Recommended exaggerated deformation scale factor")
                    pipe.SmartWarpDefault = float(wf)
                    pipe.addProperty("App::PropertyFloat", "MaxDispMm", "Showcase",
                                     "Peak nodal displacement magnitude [mm]")
                    pipe.MaxDispMm = float(max_disp)
                except Exception:
                    pass
                # Note: Warp filter is already claimed by pipe.Filter in FreeCAD's tree
                case_grp.addObject(pipe)

            print(f"  [ OK ] {cid} ({spec['group_name']}) <- {src_label} "
                  f"[{len(res_list)} result(s), shared meshes={len(mesh_cache)}]")
            summary["loaded_cases"].append(cid)

            if src_opened:
                App.closeDocument(src_doc.Name)
                App.setActiveDocument(master_doc.Name)
                if App.GuiUp:
                    Gui.ActiveDocument = Gui.getDocument(master_doc.Name)

            if also_add_to_individual_docs and os.path.exists(spec["primary_file"]):
                add_pipelines_to_individual_doc(spec["primary_file"], cid)

    finally:
        if fallback_opened and fallback_doc is not None:
            try:
                App.closeDocument(fallback_doc.Name)
            except Exception:
                pass

    App.setActiveDocument(master_doc.Name)
    if App.GuiUp:
        Gui.ActiveDocument = Gui.getDocument(master_doc.Name)
        if Gui.ActiveDocument and Gui.ActiveDocument.ActiveView:
            configure_studio_viewport(Gui.ActiveDocument.ActiveView, light_gradient=True)

    # Activate LC1 (or first loaded case) in Hero Front ISO so opening the FCStd looks stellar
    initial_case = "LC1" if "LC1" in summary["loaded_cases"] else (
        summary["loaded_cases"][0] if summary["loaded_cases"] else None
    )
    if initial_case:
        activate_case(master_doc, initial_case, show_ghost=False, show_edges=False)

    master_doc.recompute()
    if save_path:
        master_doc.saveAs(save_path)
        size_mb = os.path.getsize(save_path) / (1024.0 * 1024.0)
        summary["saved_path"] = save_path
        summary["file_size_mb"] = round(size_mb, 2)
        print(f"\nSaved Master FEA Showcase Suite: {save_path} ({size_mb:.2f} MB)")

    print(f"Loaded cases ({len(summary['loaded_cases'])}/7): {summary['loaded_cases']}")
    if summary["skipped_cases"]:
        print(f"Skipped cases (not yet solved): {summary['skipped_cases']}")
    print("=" * 84)
    return master_doc, summary


# ==============================================================================
# 5. AUTOMATED 1920x1080 STUDIO RENDER PORTFOLIO
# ==============================================================================

RENDER_SHOTS = [
    # (filename, case_id, mode_idx, field, camera_preset, show_wheels, show_soil, show_ghost, show_edges)
    ("01_LC1_SoilPlunge_HeroFront_vM.png",      "LC1", 1, "von Mises Stress",       "hero_front_iso",  True,  True,  False, False),
    ("02_LC1_SoilPlunge_MastCloseUp_vM.png",    "LC1", 1, "von Mises Stress",       "mast_pyramid",    True,  False, False, False),
    ("03_LC1_SoilPlunge_Displacement.png",      "LC1", 1, "Displacement Magnitude", "hero_front_iso",  True,  True,  True,  False),
    ("04_LC2_OffRoad3G_HeroFront_vM.png",       "LC2", 1, "von Mises Stress",       "hero_front_iso",  True,  True,  False, False),
    ("05_LC2_OffRoad3G_PortalCloseUp_vM.png",   "LC2", 1, "von Mises Stress",       "portal_drop_pod", True,  False, False, False),
    ("06_LC3_TorsionalTwist_RearPortal_vM.png", "LC3", 1, "von Mises Stress",       "rear_portal_iso", True,  True,  True,  False),
    ("07_LC3_TorsionalTwist_Displacement.png",  "LC3", 1, "Displacement Magnitude", "rear_portal_iso", True,  True,  True,  False),
    ("08_LC4_ImpactStall_HeroFront_vM.png",     "LC4", 1, "von Mises Stress",       "hero_front_iso",  True,  True,  False, False),
    ("09_LC4_ImpactStall_PortalSkid_vM.png",    "LC4", 1, "von Mises Stress",       "portal_drop_pod", True,  False, False, False),
    ("10_LC5_Modal_Mode1_Disp.png",             "LC5", 1, "Displacement Magnitude", "hero_front_iso",  True,  False, True,  False),
    ("11_LC5_Modal_Mode2_Disp.png",             "LC5", 2, "Displacement Magnitude", "rear_portal_iso", True,  False, True,  False),
    ("12_LC5_Modal_Mode3_Disp.png",             "LC5", 3, "Displacement Magnitude", "hero_front_iso",  True,  False, True,  False),
    ("13_LC6_ZProbe_20cmPlunge_vM.png",         "LC6", 1, "von Mises Stress",       "zprobe_20cm",     False, True,  False, False),
    ("14_LC6_ZProbe_20cmPlunge_Disp.png",       "LC6", 1, "Displacement Magnitude", "zprobe_20cm",     False, True,  True,  False),
    ("15_LC7_DriveAxle_C45_Keyway_vM.png",      "LC7", 1, "von Mises Stress",       "axle_keyway",     False, False, False, False),
    ("16_LC7_DriveAxle_C45_Keyway_Disp.png",    "LC7", 1, "Displacement Magnitude", "axle_keyway",     False, False, True,  False),
]


def render_all_fea_views(doc, out_dir=RENDERS_DIR, width=1920, height=1080, background="Current"):
    """
    Render crisp 1920x1080 studio images for every solved load case in `doc`.
    Configures clean engineering studio lighting/background and orthographic cameras.
    """
    if not App.GuiUp:
        raise RuntimeError("render_all_fea_views requires FreeCAD GUI (App.GuiUp is False).")

    os.makedirs(out_dir, exist_ok=True)
    App.setActiveDocument(doc.Name)
    Gui.ActiveDocument = Gui.getDocument(doc.Name)
    view = Gui.ActiveDocument.ActiveView
    configure_studio_viewport(view, light_gradient=(background != "White"))

    saved_files = []
    print("\n" + "=" * 84)
    print(f"RENDERING INVESTOR FEA VIEWS ({width}x{height}, bg={background}) -> {out_dir}")
    print("=" * 84)

    for fname, cid, mode_idx, field, cam_key, s_wheels, s_soil, s_ghost, s_edges in RENDER_SHOTS:
        grp, pipe, _warp = _find_case_pipeline_and_warp(doc, cid, mode_idx=mode_idx)
        if grp is None or pipe is None:
            print(f"  [SKIP] {fname} ({cid} mode {mode_idx} not present)")
            continue

        activate_case(
            doc, cid, mode_idx=mode_idx, field=field,
            show_wheels=s_wheels, show_soil=s_soil,
            show_ghost=s_ghost, show_edges=s_edges,
            camera_preset=cam_key,
        )
        _flush_gui(doc)

        out_path = os.path.join(out_dir, fname)
        try:
            view.saveImage(out_path, int(width), int(height), str(background))
        except Exception:
            view.saveImage(out_path, int(width), int(height), "Current")

        if os.path.exists(out_path):
            kb = os.path.getsize(out_path) / 1024.0
            print(f"  [RENDERED] {fname:44s} ({kb:6.1f} KB)")
            saved_files.append(out_path)

    # Restore hero LC1 live presentation view
    if _get_group(doc, "01_LC1_SoilPlunge") is not None:
        configure_studio_viewport(view, light_gradient=True)
        activate_case(doc, "LC1", show_wheels=True, show_soil=True, show_ghost=False, show_edges=False)

    print(f"Completed {len(saved_files)} studio FEA renders in {out_dir}")
    print("=" * 84)
    return saved_files


def build_all_and_render(render_background="White"):
    """One-call entrypoint: build master showcase FCStd + render all 1920x1080 views."""
    doc, summary = build_investor_suite(save_path=MASTER_SUITE_PATH)
    if App.GuiUp:
        renders = render_all_fea_views(doc, out_dir=RENDERS_DIR, background=render_background)
        summary["renders"] = renders
    return doc, summary


if __name__ == "__main__":
    build_all_and_render()
