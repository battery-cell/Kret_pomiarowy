#!/usr/bin/env python3
"""
Kret Pomiarowy V4 — Full & Modular Sub-Model FEM Preparation Builder.

Generates:
  1. 12 certified engineering Material cards (.FCMat) in FreeCAD User Library
     (User/Kret_V4_FEM/) & mirrored to fem_ready/materials/
  2. 12 FEM-ready models (1 Full Assembled Structural + 11 Modular Smaller Sub-Models):
     - fem_ready/step/<id>.step   : Clean multi-body AP214 STEP (named, color-coded, watertight solids)
     - fem_ready/fcstd/<id>.FCStd : Native FreeCAD FEM document with:
         * Clean individual single-solid Part::Feature bodies (with persistent ShapeMaterial)
         * Conformal multi-material BooleanFragments CompSolid (0.00 mm gap across interfaces)
         * Pre-configured Fem::FemAnalysis (SolverCalculiX, exact Fem::MaterialSolid assignments,
           ConstraintSelfWeight, and Gmsh-verified C3D10 FEMMeshGmsh ready for force loads & BCs)
  3. fem_ready/fem_models_manifest.json with exact solid counts, masses, material splits,
     connectivity audits, and Gmsh node/element verification statistics.

Run inside FreeCAD GUI (via MCP execute_python_file or Macro).
Does NOT modify Kret_Pomiarowy_V4_WorkingAssembly.FCStd.
"""

import importlib
import json
import math
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
CAD_V4_DIR = os.path.join(PROJECT_DIR, "cad_v4")

for _d in (SCRIPT_DIR, CAD_V4_DIR):
    if _d not in sys.path:
        sys.path.insert(0, _d)

import FreeCAD as App
import FreeCADGui as Gui
import Part
import Import
import ObjectsFem
import BOPTools.SplitFeatures
from femmesh import gmshtools

import params as P
import sub01_underchassis_frame
import sub02_underchassis_drivetrain
import sub03_probe_mast_v4
import sub04_cup_and_electronics_v4
import materials_catalog

for _m in (P, sub01_underchassis_frame, sub02_underchassis_drivetrain,
           sub03_probe_mast_v4, sub04_cup_and_electronics_v4, materials_catalog):
    importlib.reload(_m)

from materials_catalog import (
    MATERIALS_CATALOG,
    make_fem_material_dict,
    register_user_materials,
)

STEP_DIR = os.path.join(SCRIPT_DIR, "step")
FCSTD_DIR = os.path.join(SCRIPT_DIR, "fcstd")
MAT_DIR = os.path.join(SCRIPT_DIR, "materials")
MANIFEST_PATH = os.path.join(SCRIPT_DIR, "fem_models_manifest.json")


# ==============================================================================
# UTILITY HELPERS
# ==============================================================================

def _configure_fem_threads():
    num_cpus = max(1, min(12, os.cpu_count() or 4))
    os.environ["OMP_NUM_THREADS"] = str(num_cpus)
    os.environ["OPENBLAS_NUM_THREADS"] = str(num_cpus)
    App.ParamGet("User parameter:BaseApp/Preferences/Mod/Fem/Ccx").SetInt("AnalysisNumCPUs", num_cpus)
    App.ParamGet("User parameter:BaseApp/Preferences/Mod/Fem/Gmsh").SetInt("NumOfThreads", num_cpus)
    return num_cpus


def _fuse_solids(solids, tol=0.05):
    """Fuse a list of solids cleanly and remove redundant planar split edges."""
    if not solids:
        raise ValueError("Empty solids list passed to _fuse_solids")
    if len(solids) == 1:
        shp = solids[0].copy()
    else:
        shp = solids[0].fuse(solids[1:], tol)
    try:
        shp = shp.removeSplitter()
    except Exception:
        pass
    return shp


def _set_body_metadata(obj, mat_key, mat_objs, color_override=None):
    """Assign persistent FreeCAD ShapeMaterial, FEM metadata properties, and visual color."""
    spec = MATERIALS_CATALOG[mat_key]
    obj.ShapeMaterial = mat_objs[mat_key]

    vol_m3 = obj.Shape.Volume * 1e-9
    mass_kg = vol_m3 * spec["Density_kg_m3"]

    if not hasattr(obj, "MaterialKey"):
        obj.addProperty("App::PropertyString", "MaterialKey", "FEM_Material", "Certified material key")
    obj.MaterialKey = mat_key

    if not hasattr(obj, "MaterialStandard"):
        obj.addProperty("App::PropertyString", "MaterialStandard", "FEM_Material", "Engineering standard")
    obj.MaterialStandard = spec["StandardCode"]

    if not hasattr(obj, "YoungsModulus_MPa"):
        obj.addProperty("App::PropertyFloat", "YoungsModulus_MPa", "FEM_Material", "Young's Modulus [MPa]")
    obj.YoungsModulus_MPa = float(spec["YoungsModulus_MPa"])

    if not hasattr(obj, "YieldStrength_MPa"):
        obj.addProperty("App::PropertyFloat", "YieldStrength_MPa", "FEM_Material", "Yield Strength [MPa]")
    obj.YieldStrength_MPa = float(spec["YieldStrength_MPa"])

    if not hasattr(obj, "Mass_kg"):
        obj.addProperty("App::PropertyFloat", "Mass_kg", "FEM_Material", "Computed mass from volume * density [kg]")
    obj.Mass_kg = round(mass_kg, 4)

    rgb = color_override if color_override is not None else spec["Color"]
    if App.GuiUp and hasattr(obj, "ViewObject") and obj.ViewObject:
        obj.ViewObject.ShapeColor = (float(rgb[0]), float(rgb[1]), float(rgb[2]))
        obj.ViewObject.Transparency = 0
    return mass_kg


def _check_connected_components(shapes, tol=0.25):
    """Return number of connected components among a list of shapes using exact minimum distance."""
    n = len(shapes)
    if n <= 1:
        return n
    adj = {i: set() for i in range(n)}
    bbs = [s.BoundBox for s in shapes]
    for i in range(n):
        for j in range(i + 1, n):
            bi, bj = bbs[i], bbs[j]
            if (bi.XMax + tol < bj.XMin or bj.XMax + tol < bi.XMin or
                bi.YMax + tol < bj.YMin or bj.YMax + tol < bi.YMin or
                bi.ZMax + tol < bj.ZMin or bj.ZMax + tol < bi.ZMin):
                continue
            d = shapes[i].distToShape(shapes[j])[0]
            if d <= tol:
                adj[i].add(j)
                adj[j].add(i)

    visited = set()
    comps = 0
    for i in range(n):
        if i not in visited:
            comps += 1
            stack = [i]
            while stack:
                cur = stack.pop()
                if cur in visited:
                    continue
                visited.add(cur)
                stack.extend(adj[cur] - visited)
    return comps


def _map_compsolid_materials(compsolid_shape, source_entries):
    """
    Deterministically map every Solid{idx} (1-based) in compsolid_shape back to its material key
    using exact 3D volume overlap sol.common(src_shape).Volume.
    source_entries: list of (name, mat_key, shape)
    Returns: dict[mat_key -> list["SolidN"]], and solid_audit list
    """
    mat_to_solids = {}
    audit = []
    src_bbs = [e[2].BoundBox for e in source_entries]

    for idx, sol in enumerate(compsolid_shape.Solids, 1):
        sbb = sol.BoundBox
        svol = sol.Volume
        best_key = None
        best_name = None
        best_ov = -1.0

        for (ename, emat, eshp), ebb in zip(source_entries, src_bbs):
            if (sbb.XMax + 0.1 < ebb.XMin or ebb.XMax + 0.1 < sbb.XMin or
                sbb.YMax + 0.1 < ebb.YMin or ebb.YMax + 0.1 < sbb.YMin or
                sbb.ZMax + 0.1 < ebb.ZMin or ebb.ZMax + 0.1 < sbb.ZMin):
                continue
            try:
                ov = sol.common(eshp).Volume
            except Exception:
                ov = 0.0
            if ov > best_ov:
                best_ov = ov
                best_key = emat
                best_name = ename
                if svol > 0 and ov / svol > 0.98:
                    break

        ratio = (best_ov / svol) if svol > 1e-6 else 0.0
        if best_key is None or ratio < 0.45:
            raise RuntimeError(
                f"Solid{idx} (vol={svol:.1f}, center={sbb.Center}) failed material matching! "
                f"Best={best_name} ({best_key}) ratio={ratio:.3f}"
            )
        mat_to_solids.setdefault(best_key, []).append(f"Solid{idx}")
        audit.append({
            "solid": f"Solid{idx}",
            "material": best_key,
            "source": best_name,
            "volume_mm3": round(svol, 1),
            "match_ratio": round(ratio, 4),
        })

    return mat_to_solids, audit


# ==============================================================================
# CANONICAL FEM-CLEAN GEOMETRY EXTRACTOR (FROM VERIFIED cad_v4/)
# ==============================================================================

def _make_clean_drive_axle_and_hub(sx, y_ax):
    """
    Build watertight FEM-clean corner drivetrain at (sx = +/-1, y_ax = Y_FRONT/Y_REAR):
      - C45 Ø25x201mm axle with DIN 6885 8x4mm keyway (rounded end-mill runouts) &
        partitioned cylindrical bearing journal bands (GH28, inner UCF205, outer UCF205)
      - Single-solid S355/Hub SM12 + Taper-Lock 1210-25 + Ø150x8mm wheel adapter with
        centering spigot & 3x M10 wheel stud bores (true PCD = 87.76 mm), exact Ø25.00 mm bore!
      - 2x 100Cr6 UC205 annular bearing bushings (R=12.5..26.0) bridging axle to UCF205 housings.
    """
    zc = P.Z_AXLE
    r_ax = P.AXLE_DIA / 2.0  # 12.5 mm

    # Build in +X canonical frame first, then mirror across YZ plane if sx < 0
    kw_gh = P.make_box(246.0, y_ax - 4.0, zc + r_ax - 4.0, 25.0, 8.0, 6.0).fuse(
        Part.makeCylinder(4.0, 6.0, App.Vector(246.0, y_ax, zc + r_ax - 4.0), App.Vector(0, 0, 1))
    ).fuse(
        Part.makeCylinder(4.0, 6.0, App.Vector(271.0, y_ax, zc + r_ax - 4.0), App.Vector(0, 0, 1))
    )

    # Partition cylindrical face bands along X so users can click exact bearing seats in FEM!
    x_splits = [P.X_AXLE_IN, 276.0, 297.7, 311.8, 338.2, 352.3, P.X_AXLE_OUT]
    segs = []
    for xa, xb in zip(x_splits[:-1], x_splits[1:]):
        seg = Part.makeCylinder(r_ax, xb - xa, App.Vector(xa, y_ax, zc), App.Vector(1, 0, 0))
        if xa < 275.5:
            seg = seg.cut(kw_gh)
        segs.append(seg)
    axle = segs[0].fuse(segs[1:], 0.01)

    # Watertight SM12 + Taper-Lock 1210-25 + Ø150x8mm Wheel Adapter Disc
    sm12_e = 6.75
    x_sm_fl_in = P.X_ADAPTER_IN - sm12_e  # 429.25
    hub_boss = Part.makeCylinder(P.SM12_BOSS_OD / 2.0, x_sm_fl_in - P.X_SM12_IN,
                                 App.Vector(P.X_SM12_IN, y_ax, zc), App.Vector(1, 0, 0))
    hub_flange = Part.makeCylinder(P.SM12_FLANGE_OD / 2.0, sm12_e,
                                   App.Vector(x_sm_fl_in, y_ax, zc), App.Vector(1, 0, 0))
    adapter_disc = Part.makeCylinder(P.ADAPTER_OD / 2.0, P.ADAPTER_THK,
                                     App.Vector(P.X_ADAPTER_IN, y_ax, zc), App.Vector(1, 0, 0))
    spigot = Part.makeCylinder(P.RIM_BORE / 2.0 - 0.1, 8.0,
                               App.Vector(P.X_RIM_MOUNT_FACE, y_ax, zc), App.Vector(1, 0, 0))
    hub_adapter = hub_boss.fuse([hub_flange, adapter_disc, spigot])
    hub_adapter = hub_adapter.cut(
        Part.makeCylinder(r_ax, 50.0, App.Vector(P.X_SM12_IN - 2.0, y_ax, zc), App.Vector(1, 0, 0))
    )
    r_pcd = P.RIM_TRUE_PCD / 2.0
    for i in range(3):
        ang = math.radians(120.0 * i)
        by = y_ax + r_pcd * math.cos(ang)
        bz = zc + r_pcd * math.sin(ang)
        hub_adapter = hub_adapter.cut(
            Part.makeCylinder(5.25, P.ADAPTER_THK + 4.0,
                              App.Vector(P.X_ADAPTER_IN - 2.0, by, bz), App.Vector(1, 0, 0))
        )
    hub_adapter = hub_adapter.removeSplitter()

    # 2x solid UC205 bearing bushings (100Cr6) spanning UCF205 bore (exact R=26.00) to axle (exact R=12.50)
    # UCF205 housings occupy X=[286..313] (in) and X=[337..364] (out); exact housing bore is R=26.0000 mm
    def _make_bushing(x0, x1):
        outer = Part.makeCylinder(26.0, x1 - x0, App.Vector(x0, y_ax, zc), App.Vector(1, 0, 0))
        inner = Part.makeCylinder(r_ax, x1 - x0 + 2.0, App.Vector(x0 - 1.0, y_ax, zc), App.Vector(1, 0, 0))
        return outer.cut(inner)

    bush_in = _make_bushing(291.0, 311.0)
    bush_out = _make_bushing(339.0, 359.0)

    if sx < 0:
        # Mirror cleanly across YZ plane (X -> -X)
        axle = axle.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))
        hub_adapter = hub_adapter.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))
        bush_in = bush_in.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))
        bush_out = bush_out.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))

    return axle, hub_adapter, bush_in, bush_out


def extract_canonical_parts():
    """
    Build cad_v4 source geometry once in a hidden document and return a dictionary
    of clean, watertight, FEM-ready single-solid Part.Shape objects keyed by canonical name.
    """
    src_name = "_KretV4_FEMPrep_Src"
    if src_name in App.listDocuments():
        App.closeDocument(src_name)
    src = App.newDocument(src_name, hidden=True)
    sub01_underchassis_frame.build(src)
    sub02_underchassis_drivetrain.build(src)
    sub03_probe_mast_v4.build(src)
    sub04_cup_and_electronics_v4.build(src)
    src.recompute()

    parts = {}

    # ------------------------------------------------------------------
    # 1. CHASSIS LADDER FRAME, GUSSETS, FRONT BUMPER, MAST TRUSS, E-STOP
    # ------------------------------------------------------------------
    frame_sols = list(src.getObject("Rama_Podwozia_S355_50x50x3").Shape.Solids)
    mast_all = list(src.getObject("Maszt_Kratownica_40x40x2").Shape.Solids)
    wez_all = list(src.getObject("Wezlowki_i_Polki_S355").Shape.Solids)

    # Classify Wezlowki_i_Polki_S355 deterministically by geometry:
    #   - corner gussets (8x, Z=[400..406])
    #   - mast gussets (4x, Y=[-118..-112], Z=[450..540] & [980..1035])
    #   - rear tray under-gussets (2x, Y=[-515..-365], Z=[400..450])
    #   - rear E-stop stanchions (2x, Y=[-485..-398], Z=[455..755])
    corner_gussets = []
    mast_gussets = []
    rear_tray_gussets = []
    estop_stanchions = []
    for s in wez_all:
        bb = s.BoundBox
        if bb.ZMax < 410.0:
            corner_gussets.append(s)
        elif bb.YMin < -350.0 and bb.ZMax <= 452.0:
            rear_tray_gussets.append(s)
        elif bb.YMin < -350.0 and bb.ZMax > 500.0:
            estop_stanchions.append(s)
        else:
            mast_gussets.append(s)

    # Classify Maszt_Kratownica_40x40x2 deterministically:
    #   - front bumper (3x: YMin >= 360, ZMax <= 495) -> welded onto Chassis Ladder Frame
    #   - rear E-stop grab bar (1x: YMax <= -395, ZMin >= 700) -> welded onto E-stop stanchions
    #   - mast truss pyramid (10x: everything else)
    front_bumper = []
    estop_grab_bar = []
    mast_truss_sols = []
    for s in mast_all:
        bb = s.BoundBox
        if bb.YMin >= 360.0 and bb.ZMax <= 495.0:
            front_bumper.append(s)
        elif bb.YMax <= -395.0 and bb.ZMin >= 700.0:
            estop_grab_bar.append(s)
        else:
            mast_truss_sols.append(s)

    parts["Chassis_Ladder_Frame_S355"] = _fuse_solids(
        frame_sols + corner_gussets + rear_tray_gussets + front_bumper, tol=0.05
    )
    parts["Mast_Truss_40x40x2_S355"] = _fuse_solids(mast_truss_sols + mast_gussets, tol=0.05)
    parts["Mast_Backplate_6mm_S355"] = src.getObject("Plyta_Tylna_Masztu_S355_6mm").Shape.Solids[0].copy()
    parts["EStop_Arch_and_Stanchions_S355"] = _fuse_solids(estop_stanchions + estop_grab_bar, tol=0.05)
    parts["Rear_Tray_UnderGussets_S355"] = [s.copy() for s in rear_tray_gussets]  # 2 separate gussets for sub-model 05

    # ------------------------------------------------------------------
    # 2. AL 5754-H22 EQUIPMENT TRAYS (3 structural trays; omit 4 mud flaps)
    # ------------------------------------------------------------------
    al_sols = list(src.getObject("Polki_i_Oslony_Al5754").Shape.Solids)
    for s in al_sols:
        bb = s.BoundBox
        if abs(bb.XMin) > 340.0 or abs(bb.XMax) > 340.0:
            continue  # non-structural wheel splash guard
        if bb.ZMin < 400.0:
            parts["Battery_Cradle_Al5754"] = s.copy()
        elif bb.YMax < 0.0:
            parts["Rear_IP65_Tray_Al5754"] = s.copy()
        else:
            parts["Front_IoT_Deck_Al5754"] = s.copy()

    # ------------------------------------------------------------------
    # 3. PORTAL WHEEL DROP-PODS (FR/FL/RR/RL), TRANSVERSE ARCHES, SKIDS
    # ------------------------------------------------------------------
    port_sols = list(src.getObject("Portale_Kol_S355_8mm").Shape.Solids)
    pod_buckets = {"FR": [], "FL": [], "RR": [], "RL": []}
    arch_front, arch_rear = [], []
    for s in port_sols:
        bb = s.BoundBox
        if bb.XMin < -100.0 and bb.XMax > 100.0:
            if bb.Center.y > 0.0:
                arch_front.append(s)
            else:
                arch_rear.append(s)
        else:
            tag = ("F" if bb.Center.y >= 0.0 else "R") + ("R" if bb.Center.x >= 0.0 else "L")
            pod_buckets[tag].append(s)

    for tag in ("FR", "FL", "RR", "RL"):
        parts[f"Portal_Pod_{tag}_S355"] = _fuse_solids(pod_buckets[tag], tol=0.05)
    parts["Transverse_Arch_Front_S355"] = _fuse_solids(arch_front, tol=0.05)
    parts["Transverse_Arch_Rear_S355"] = _fuse_solids(arch_rear, tol=0.05)

    skid_sols = list(src.getObject("Plyty_Slizgowe_Osi_S355_4mm").Shape.Solids)
    for s in skid_sols:
        if s.BoundBox.Center.y > 0.0:
            parts["Skid_Plate_Front_S355"] = s.copy()
        else:
            parts["Skid_Plate_Rear_S355"] = s.copy()

    # ------------------------------------------------------------------
    # 4. DRIVETRAIN: 8x UCF205 HOUSINGS + 8x UC205 BUSHINGS + 4x AXLES + 4x HUBS
    # ------------------------------------------------------------------
    ucf_sols = list(src.getObject("Zespoly_Lozyskowe_UCF205_8szt").Shape.Solids)
    for s in ucf_sols:
        c = s.BoundBox.Center
        tag = ("F" if c.y >= 0.0 else "R") + ("R" if c.x >= 0.0 else "L")
        side = "In" if abs(c.x) < 325.0 else "Out"
        parts[f"UCF205_Housing_{tag}_{side}_GJL200"] = s.copy()

    for tag, sx, y_ax in (("FR", +1, P.Y_FRONT), ("FL", -1, P.Y_FRONT),
                          ("RR", +1, P.Y_REAR), ("RL", -1, P.Y_REAR)):
        axle, hub, b_in, b_out = _make_clean_drive_axle_and_hub(sx, y_ax)
        parts[f"Drive_Axle_{tag}_C45"] = axle
        parts[f"Hub_SM12_Adapter_{tag}_S355"] = hub
        parts[f"UC205_Bearing_{tag}_In_100Cr6"] = b_in
        parts[f"UC205_Bearing_{tag}_Out_100Cr6"] = b_out

    # ------------------------------------------------------------------
    # 5. Z-AXIS LINEAR RAILS, BK12/BF12, SIMPLIFIED TR20x4 LEADSCREW
    # ------------------------------------------------------------------
    rail_sols = list(src.getObject("Szyny_Liniowe_TGR15R_900mm_2szt").Shape.Solids)
    for s in rail_sols:
        if s.BoundBox.Center.x < 0.0:
            parts["Linear_Rail_TGR15R_Left_100Cr6"] = s.copy()
        else:
            parts["Linear_Rail_TGR15R_Right_100Cr6"] = s.copy()

    bk_all = list(src.getObject("Bloki_Lozyskujace_BK12_i_BF12").Shape.Solids)
    bk12_main = max([s for s in bk_all if s.BoundBox.Center.z > 1000.0], key=lambda s: s.Volume).copy()
    bf12_main = max([s for s in bk_all if s.BoundBox.Center.z < 600.0], key=lambda s: s.Volume).copy()
    parts["Bearing_Block_BK12_C45"] = bk12_main
    parts["Bearing_Block_BF12_C45"] = bf12_main

    # Simplified single-solid pitch-diameter TR20x4 leadscrew (replaces 485 cosmetic thread rings!)
    # Pitch radius = 9.0 mm (Ø18 mm), BK12 journal R=6.1 mm (flush with BK12 Ø12.2 bore),
    # BF12 journal R=5.1 mm (flush with BF12 Ø10.2 bore)
    y_tr = P.Y_TR20_AXIS
    s_bf = Part.makeCylinder(5.1, 20.0, App.Vector(0.0, y_tr, 400.0), App.Vector(0, 0, 1))
    s_mid = Part.makeCylinder(9.0, 935.0, App.Vector(0.0, y_tr, 420.0), App.Vector(0, 0, 1))
    s_bk = Part.makeCylinder(6.1, 31.0, App.Vector(0.0, y_tr, 1355.0), App.Vector(0, 0, 1))
    parts["Leadscrew_TR20x4_Simplified_C45"] = _fuse_solids([s_bf, s_mid, s_bk], tol=0.01)

    # ------------------------------------------------------------------
    # 6. Z-CARRIAGE, TGH15CA BLOCKS, TR20x4 BRONZE NUT, SOIL PROBE, HARDOX TIP
    # ------------------------------------------------------------------
    # Close the 0.30 mm rolling-ball groove gap on the 4 TGH15CA blocks so they wrap flush onto TGR15R rails!
    tgh_sols = list(src.getObject("Wozki_TGH15CA_4szt").Shape.Solids)
    both_rails = Part.makeCompound([parts["Linear_Rail_TGR15R_Left_100Cr6"],
                                    parts["Linear_Rail_TGR15R_Right_100Cr6"]])
    for s in tgh_sols:
        bb = s.BoundBox
        # Fill groove bridge flush against the rail cross-section, then subtract the rail cleanly
        rx = -P.RAIL_X_OFFSET if bb.Center.x < 0.0 else +P.RAIL_X_OFFSET
        groove_fill = P.make_box(rx - 9.0, -84.7, bb.ZMin, 18.0, 13.0, bb.ZLength)
        block_clean = s.fuse(groove_fill, 0.02).cut(both_rails).removeSplitter()
        # Keep the main solid if tiny sliver arose
        if len(block_clean.Solids) > 1:
            block_clean = max(block_clean.Solids, key=lambda x: x.Volume)
        side_x = "L" if bb.Center.x < 0.0 else "R"
        side_z = "Upper" if bb.Center.z > 1200.0 else "Lower"
        parts[f"Linear_Block_TGH15CA_{side_z}_{side_x}_100Cr6"] = block_clean

    # Al 7075-T6 Z-Carriage + Clamp Collar (close 0.20 mm collar slip gap) + TR20x4 Nut Housing Block
    car_raw = src.getObject("Plyta_Wozka_Z_i_Uchwyt_Probnika").Shape.Solids[0].copy()
    nutblk_raw = src.getObject("Blok_Mocujacy_Nakretki_TR20x4").Shape.Solids[0].copy()
    collar_fill = P.make_box(-30.5, P.Y_PROBE - 20.5, 795.0, 61.0, 41.0, 45.0).cut(
        P.make_box(-30.0, P.Y_PROBE - 20.0, 794.0, 60.0, 40.0, 47.0)
    )
    parts["Z_Carriage_and_NutBlock_Al7075"] = _fuse_solids([car_raw, nutblk_raw, collar_fill], tol=0.05)

    # TR20x4 Bronze Nut (main flanged body only, omit 6 tiny M6 bolt heads;
    # exact R=9.0 bore for Ø18 pitch shaft & exact R=16.20 barrel matching Al7075 nut block bore!)
    nut_raw = max(src.getObject("Nakretka_Trapezowa_Braz_TR20x4").Shape.Solids, key=lambda s: s.Volume).copy()
    nut_bore_sleeve = Part.makeCylinder(10.5, 44.0, App.Vector(0.0, y_tr, 1178.0), App.Vector(0, 0, 1)).cut(
        Part.makeCylinder(9.0, 46.0, App.Vector(0.0, y_tr, 1177.0), App.Vector(0, 0, 1))
    )
    nut_outer_fit = Part.makeCylinder(16.2, 32.0, App.Vector(0.0, y_tr, 1178.0), App.Vector(0, 0, 1)).cut(
        Part.makeCylinder(9.0, 34.0, App.Vector(0.0, y_tr, 1177.0), App.Vector(0, 0, 1))
    )
    parts["Leadscrew_Nut_TR20x4_Bronze"] = nut_raw.fuse([nut_bore_sleeve, nut_outer_fit], 0.02).removeSplitter()

    # AISI 304 60x40x2 Soil Core Probe Tube
    parts["Soil_Probe_Tube_60x40x2_AISI304"] = src.getObject("Probnik_Nierdzewny_60x40x2_304").Shape.Solids[0].copy()

    # Hardox 450 Beveled Cutting Tip (main tip solid + close 0.30 mm spigot gap -> conformal lap joint)
    tip_raw = max(src.getObject("Grot_Tnacy_Wymienny_Hardox_304").Shape.Solids, key=lambda s: s.Volume).copy()
    spigot_sleeve = P.make_box(-28.0, P.Y_PROBE - 18.0, 440.0, 56.0, 36.0, 18.0).cut(
        P.make_box(-26.8, P.Y_PROBE - 16.8, 439.0, 53.6, 33.6, 20.0)
    )
    parts["Cutting_Tip_Beveled_Hardox450"] = tip_raw.fuse(spigot_sleeve, 0.05).removeSplitter()

    # ------------------------------------------------------------------
    # 7. COAXIAL PLUNGER DRIVE MECHANISM
    # ------------------------------------------------------------------
    pl_sols = list(src.getObject("Rama_Napedu_Tloczka_i_Prowadnice").Shape.Solids)
    # [0]=tower, [1]=left rod, [2]=right rod, [3]=crosshead
    parts["Plunger_Drive_Tower_Al6061"] = pl_sols[0].copy()
    parts["Plunger_Guide_Rod_Left_AISI304"] = pl_sols[1].copy()
    parts["Plunger_Guide_Rod_Right_AISI304"] = pl_sols[2].copy()

    # Build FEM-clean crosshead block (-30..+30, 10..40, 1176..1196) cut by exact mating rods/shaft
    # so all 5 interfaces (2x guide rods, 2x push rods, 1x TR8x2 shaft) have 0.00 mm conformal fit
    # with zero 0.15 mm concentric-cylinder slivers!
    push_raw = src.getObject("Popychacze_Tloczka_304_2szt").Shape.Solids[0].copy()
    tr8_shaft = Part.makeCylinder(3.5, 384.8, App.Vector(0.0, P.Y_PROBE, 853.0), App.Vector(0, 0, 1))
    xh_clean = P.make_box(-30.0, 10.0, 1176.0, 60.0, 30.0, 20.0).cut(push_raw).cut(tr8_shaft).cut(
        Part.makeCompound([pl_sols[1], pl_sols[2]])
    ).removeSplitter()
    if len(xh_clean.Solids) > 1:
        xh_clean = max(xh_clean.Solids, key=lambda s: s.Volume)
    parts["Plunger_Crosshead_Al6061"] = xh_clean

    # KFL08 flange bearings (fill 0.6mm bore gap flush to Ø7mm TR8x2 pitch shaft)
    kfl_sols = list(src.getObject("Lozyska_KFL08_2szt").Shape.Solids)
    for s in kfl_sols:
        bb = s.BoundBox
        tag = "Lower" if bb.Center.z < 1000.0 else "Upper"
        bush = Part.makeCylinder(4.5, bb.ZLength, App.Vector(0.0, P.Y_PROBE, bb.ZMin), App.Vector(0, 0, 1)).cut(
            Part.makeCylinder(3.5, bb.ZLength + 2.0, App.Vector(0.0, P.Y_PROBE, bb.ZMin - 1.0), App.Vector(0, 0, 1))
        )
        parts[f"Plunger_KFL08_{tag}_GJL200"] = s.fuse(bush, 0.02).removeSplitter()

    parts["Leadscrew_TR8x2_Simplified_AISI304"] = tr8_shaft
    parts["Plunger_Push_Rods_AISI304"] = push_raw

    # POM-C Plunger Head + 15 mm Wiper/Brush Carrier Block (bridges Z=788..803 to push rods!)
    pom_raw = src.getObject("Tloczek_POM_C").Shape.Solids[0].copy()
    brush_blk = P.make_box(-26.5, P.Y_PROBE - 16.5, 788.0, 53.0, 33.0, 15.0)
    parts["Plunger_Head_and_Wiper_POM_C"] = _fuse_solids([pom_raw, brush_blk], tol=0.02)

    # ------------------------------------------------------------------
    # 8. MEASURING CUP SUBFRAME, MGN12H SHUTTLE, NA27 LOAD CELL, ASA CUP
    # ------------------------------------------------------------------
    parts["Cup_Chamber_Subframe_S355"] = src.getObject("Podrama_Komory_S355_6mm").Shape.Solids[0].copy()
    mgn_rail = src.getObject("Prowadnica_X_MGN12H_380mm").Shape.Solids[0].copy()
    parts["Linear_Rail_MGN12H_100Cr6"] = mgn_rail

    # Close 0.20 mm rolling-ball groove gap on the 2 MGN12H carriages flush to the rail
    mgn_blks = list(src.getObject("Wozki_MGN12H_2szt").Shape.Solids)
    for s in mgn_blks:
        bb = s.BoundBox
        tag = "Left" if bb.Center.x < 0.0 else "Right"
        fill = P.make_box(bb.XMin, 89.0, 335.0, bb.XLength, 6.0, 14.0)
        blk_clean = s.fuse(fill, 0.02).cut(mgn_rail).removeSplitter()
        if len(blk_clean.Solids) > 1:
            blk_clean = max(blk_clean.Solids, key=lambda x: x.Volume)
        parts[f"Linear_Block_MGN12H_{tag}_100Cr6"] = blk_clean

    parts["Cup_Sled_Al6061"] = src.getObject("Saneczki_Kubka").Shape.Solids[0].copy()
    parts["Load_Cell_NA27_5kg_Al7075"] = src.getObject("Belka_Tensometryczna_NA27_5kg").Shape.Solids[0].copy()
    parts["Measuring_Cup_ASA"] = src.getObject("Kubek_Pomiarowy_ASA").Shape.Solids[0].copy()
    parts["Cup_Dump_Flap_ASA"] = src.getObject("Klapka_Dolna_Wysypowa").Shape.Solids[0].copy()

    App.closeDocument(src_name)

    # Strict validation on every extracted canonical part
    for name, shp in parts.items():
        if isinstance(shp, list):
            for idx, sub_s in enumerate(shp):
                if not sub_s.isValid() or len(sub_s.Solids) != 1:
                    raise RuntimeError(f"Canonical part {name}[{idx}] invalid! valid={sub_s.isValid()} sols={len(sub_s.Solids)}")
        else:
            if not shp.isValid() or len(shp.Solids) != 1:
                raise RuntimeError(f"Canonical part {name} invalid! valid={shp.isValid()} sols={len(shp.Solids)}")

    return parts


# ==============================================================================
# FEM-READY MODEL BUILDER ENGINE (.FCStd + .STEP + GMSH VERIFICATION)
# ==============================================================================

def build_single_fem_model(spec, parts, mat_objs):
    """
    Build one complete FEM-ready model (.FCStd + .step) from a model specification dict:
      spec = {
        "id": "08_Z_Carriage_and_Soil_Probe",
        "title": "Z-Axis Carriage, Linear Blocks & Soil Core Probe",
        "description": "...",
        "lc_max": 12.0,
        "lc_min": 2.5,
        "curvature": 6,
        "comp_tol": 0.05,
        "fuse_same_mat_for_compsolid": False,  # True for full assembly to accelerate CompSolid & Gmsh
        "groups": [
            ("GroupName", "GroupLabel", [
                ("BodyName", "BodyLabel", "MatKey", shape_obj_or_key),
                ...
            ]),
        ],
      }
    """
    t0 = time.time()
    mid = spec["id"]
    doc_name = f"KretV4_FEM_{mid}"
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)

    # 1. Create clean organized App::Part tree with every single-solid body + ShapeMaterial
    root_part = doc.addObject("App::Part", f"Model_{mid}")
    root_part.Label = f"{mid}_Bodies"

    all_body_entries = []  # (name, mat_key, shape, mass_kg, feat_obj)
    total_mass_kg = 0.0
    mat_mass_kg = {}

    multi_group = len(spec["groups"]) > 1
    for grp_name, grp_label, items in spec["groups"]:
        if multi_group:
            parent = root_part.newObject("App::Part", grp_name)
            parent.Label = grp_label
        else:
            parent = root_part

        for bname, blabel, mat_key, shape_ref in items:
            shp = parts[shape_ref].copy() if isinstance(shape_ref, str) else shape_ref.copy()
            feat = parent.newObject("Part::Feature", bname)
            feat.Label = blabel
            feat.Shape = shp
            mass = _set_body_metadata(feat, mat_key, mat_objs)
            total_mass_kg += mass
            mat_mass_kg[mat_key] = mat_mass_kg.get(mat_key, 0.0) + mass
            all_body_entries.append((bname, mat_key, shp, mass, feat))

    doc.recompute()

    # Verify structural connectivity across all bodies in this model!
    conn_comps = _check_connected_components([e[2] for e in all_body_entries], tol=0.25)
    if conn_comps != 1:
        raise RuntimeError(
            f"Model {mid} has {conn_comps} disconnected structural components (expected 1)!"
        )

    # 2. Export clean AP214 multi-body STEP file with exact body names & colors
    os.makedirs(STEP_DIR, exist_ok=True)
    step_path = os.path.join(STEP_DIR, f"{mid}.step")
    Import.export([root_part], step_path)
    step_kb = os.path.getsize(step_path) / 1024.0

    # 3. Build FEM Analysis Target Shape (Single Solid OR Conformal Multi-Material CompSolid)
    fem_group = doc.addObject("App::DocumentObjectGroup", "FEM_Geometry")
    fem_group.Label = "FEM_Conformal_Geometry"

    if len(all_body_entries) == 1:
        # Single-body model: use the clean solid directly!
        bname, mat_key, shp, _mass, feat = all_body_entries[0]
        fem_shape_obj = doc.addObject("Part::Feature", f"{mid}_FEM_Solid")
        fem_shape_obj.Label = f"{mid}_FEM_Solid"
        fem_shape_obj.Shape = shp.copy()
        _set_body_metadata(fem_shape_obj, mat_key, mat_objs)
        fem_group.addObject(fem_shape_obj)
        mat_to_solids = {mat_key: ["Solid1"]}
        solid_audit = [{
            "solid": "Solid1", "material": mat_key, "source": bname,
            "volume_mm3": round(shp.Volume, 1), "match_ratio": 1.0,
        }]
        doc.recompute()
    else:
        # Multi-body model: build conformal BooleanFragments CompSolid!
        # Optionally fuse touching same-material S355 bodies first for clean fast CompSolid
        comp_inputs = []  # (name, mat_key, shape)
        if spec.get("fuse_same_mat_for_compsolid", False):
            # Fuse contiguous welded S355 frame/mast/portals/skids/subframe into one welded core,
            # keeping every non-welded body (wheel adapters, bearings, axles, trays, probe, cup) distinct!
            welded_s355_names = {
                "Chassis_Ladder_Frame_S355", "Mast_Truss_40x40x2_S355", "Mast_Backplate_6mm_S355",
                "EStop_Arch_and_Stanchions_S355", "Portal_Pod_FR_S355", "Portal_Pod_FL_S355",
                "Portal_Pod_RR_S355", "Portal_Pod_RL_S355", "Transverse_Arch_Front_S355",
                "Transverse_Arch_Rear_S355", "Skid_Plate_Front_S355", "Skid_Plate_Rear_S355",
                "Cup_Chamber_Subframe_S355",
            }
            welded_sols = []
            for bname, mat_key, shp, _m, _f in all_body_entries:
                if bname in welded_s355_names:
                    welded_sols.append(shp)
                else:
                    comp_inputs.append((bname, mat_key, shp))
            if welded_sols:
                fused_s355 = _fuse_solids(welded_sols, tol=0.05)
                for idx_s, s_sub in enumerate(fused_s355.Solids):
                    cname = "S355_Welded_Core" if idx_s == 0 else f"S355_Welded_Core_{idx_s}"
                    comp_inputs.insert(0, (cname, "S355J2H", s_sub))
        else:
            for bname, mat_key, shp, _m, _f in all_body_entries:
                comp_inputs.append((bname, mat_key, shp))

        bf_input_feats = []
        for idx_i, (cname, cmat, cshp) in enumerate(comp_inputs):
            fi = doc.addObject("Part::Feature", f"FEM_In_{idx_i:02d}_{cname}")
            fi.Label = f"In_{cname}"
            fi.Shape = cshp.copy()
            _set_body_metadata(fi, cmat, mat_objs)
            if App.GuiUp and fi.ViewObject:
                fi.ViewObject.Visibility = False
            fem_group.addObject(fi)
            bf_input_feats.append(fi)

        App.setActiveDocument(doc.Name)
        bf = BOPTools.SplitFeatures.makeBooleanFragments(name=f"{mid}_CompSolid")
        bf.Label = f"{mid}_CompSolid"
        bf.Objects = bf_input_feats
        bf.Mode = "CompSolid"
        bf.Tolerance = float(spec.get("comp_tol", 0.05))
        doc.recompute()

        if not bf.Shape or bf.Shape.isNull() or not bf.Shape.isValid():
            raise RuntimeError(f"CompSolid for {mid} is NOT valid!")

        fem_group.addObject(bf)
        fem_shape_obj = bf
        mat_to_solids, solid_audit = _map_compsolid_materials(bf.Shape, comp_inputs)

    # Hide individual bodies inside FCStd when CompSolid is present?
    # Better: keep Model_Bodies VISIBLE (so user sees color-coded multi-material parts cleanly!)
    # and keep CompSolid hidden OR visible-wireframe; Wait — to apply force loads in FreeCAD FEM,
    # users click faces on the CompSolid (which is what FEMMeshGmsh meshes!).
    # So make the CompSolid VISIBLE (for direct face picking!) and hide Model_Bodies by default
    # (easily toggled with Spacebar in the tree to inspect/export individual bodies!).
    if len(all_body_entries) > 1:
        if App.GuiUp:
            if root_part.ViewObject:
                root_part.ViewObject.Visibility = False
            if fem_shape_obj.ViewObject:
                fem_shape_obj.ViewObject.Visibility = True
                fem_shape_obj.ViewObject.ShapeColor = (0.55, 0.65, 0.75)
    else:
        if App.GuiUp:
            if root_part.ViewObject:
                root_part.ViewObject.Visibility = False
            if fem_shape_obj.ViewObject:
                fem_shape_obj.ViewObject.Visibility = True

    # 4. Create Pre-Configured FreeCAD FEM Analysis Container (Ready for Force Loads & BCs!)
    ana = ObjectsFem.makeAnalysis(doc, "FEM_Analysis")
    ana.Label = f"FEM_Analysis_{mid}"

    ccx = ObjectsFem.makeSolverCalculiXCcxTools(doc, "SolverCcxTools")
    ccx.AnalysisType = "static"
    if hasattr(ccx, "GeometricalNonlinearity"):
        try:
            ccx.GeometricalNonlinearity = False
        except TypeError:
            ccx.GeometricalNonlinearity = "linear"
    ccx.WorkingDir = ""
    ana.addObject(ccx)

    # Determine dominant (highest total face count) material -> assign as DEFAULT (References = [])
    # so FemInputWriterCcx skips slow raycasting on complex solids!
    mat_face_counts = {}
    for mk, srefs in mat_to_solids.items():
        fcount = 0
        for sref in srefs:
            sidx = int(sref.replace("Solid", "")) - 1
            fcount += len(fem_shape_obj.Shape.Solids[sidx].Faces)
        mat_face_counts[mk] = fcount

    default_mat_key = max(mat_face_counts, key=lambda k: mat_face_counts[k])

    # Add explicit solid-referenced materials first, then default remaining-elements material
    ordered_mats = [k for k in mat_to_solids.keys() if k != default_mat_key] + [default_mat_key]
    for mk in ordered_mats:
        mobj = ObjectsFem.makeMaterialSolid(doc, f"Mat_{mk}")
        mobj.Label = f"Mat_{mk}_Default" if (mk == default_mat_key and len(ordered_mats) > 1) else f"Mat_{mk}"
        mobj.Material = make_fem_material_dict(mk)
        if len(ordered_mats) == 1 or mk == default_mat_key:
            mobj.References = []  # Default catches all remaining elements (instant .inp writing!)
        else:
            mobj.References = [(fem_shape_obj, tuple(mat_to_solids[mk]))]
        ana.addObject(mobj)

    # Add 1g Self-Weight gravity in -Z (standard ready-to-run baseline load)
    sw = ObjectsFem.makeConstraintSelfWeight(doc, "Gravity_1g_NegZ")
    sw.GravityDirection = App.Vector(0.0, 0.0, -1.0)
    sw.GravityAcceleration = App.Units.Quantity("9806.65 mm/s^2")
    ana.addObject(sw)

    # 5. Create & Run Gmsh C3D10 Mesh to 100% VERIFY meshability!
    msh = ObjectsFem.makeMeshGmsh(doc, "FEMMeshGmsh")
    msh.Shape = fem_shape_obj
    msh.CharacteristicLengthMax = float(spec["lc_max"])
    msh.CharacteristicLengthMin = float(spec["lc_min"])
    msh.ElementOrder = "2nd"
    msh.SecondOrderLinear = True
    msh.MeshSizeFromCurvature = int(spec.get("curvature", 6))
    msh.OptimizeStd = True
    msh.ParallelProcessing = True
    msh.CoherenceMesh = True
    ana.addObject(msh)
    doc.recompute()

    tm0 = time.time()
    gt = gmshtools.GmshTools(msh)
    err = gt.create_mesh()
    mesh_dt = time.time() - tm0
    if err:
        raise RuntimeError(f"Gmsh meshing FAILED on {mid}: {err}")

    fm = msh.FemMesh
    if fm.VolumeCount == 0 or fm.NodeCount == 0:
        raise RuntimeError(f"Gmsh produced empty mesh on {mid}! nodes={fm.NodeCount}, vols={fm.VolumeCount}")

    # Hide mesh visual by default so user immediately sees crisp geometry faces ready for clicking loads!
    if App.GuiUp and msh.ViewObject:
        msh.ViewObject.Visibility = False

    doc.recompute()

    # 6. Save .FCStd
    os.makedirs(FCSTD_DIR, exist_ok=True)
    fcstd_path = os.path.join(FCSTD_DIR, f"{mid}.FCStd")
    doc.saveAs(fcstd_path)
    fcstd_mb = os.path.getsize(fcstd_path) / (1024.0 * 1024.0)

    total_dt = time.time() - t0
    summary = {
        "id": mid,
        "title": spec["title"],
        "description": spec["description"],
        "step_file": os.path.relpath(step_path, PROJECT_DIR),
        "step_size_kb": round(step_kb, 1),
        "fcstd_file": os.path.relpath(fcstd_path, PROJECT_DIR),
        "fcstd_size_mb": round(fcstd_mb, 2),
        "body_count": len(all_body_entries),
        "compsolid_solids": len(fem_shape_obj.Shape.Solids),
        "compsolid_faces": len(fem_shape_obj.Shape.Faces),
        "connected_components": conn_comps,
        "valid_brep": bool(fem_shape_obj.Shape.isValid()),
        "total_mass_kg": round(total_mass_kg, 3),
        "materials_kg": {k: round(v, 3) for k, v in sorted(mat_mass_kg.items())},
        "default_fem_material": default_mat_key,
        "fem_material_solids": mat_to_solids,
        "gmsh": {
            "lc_max_mm": spec["lc_max"],
            "lc_min_mm": spec["lc_min"],
            "order": "2nd (C3D10)",
            "nodes": fm.NodeCount,
            "volumes": fm.VolumeCount,
            "mesh_time_s": round(mesh_dt, 2),
        },
        "bodies": [
            {
                "name": e[0],
                "material": e[1],
                "mass_kg": round(e[3], 4),
                "volume_mm3": round(e[2].Volume, 1),
            }
            for e in all_body_entries
        ],
        "build_time_s": round(total_dt, 2),
    }

    print(
        f"[OK] {mid:36s} | bodies={len(all_body_entries):2d} | CompSolids={len(fem_shape_obj.Shape.Solids):2d} "
        f"| mass={total_mass_kg:6.2f} kg | Gmsh={fm.NodeCount:7d} nodes / {fm.VolumeCount:6d} tets ({mesh_dt:.1f}s) "
        f"| STEP={step_kb:6.0f} KB | FCStd={fcstd_mb:5.2f} MB"
    )

    if not spec.get("keep_open", False):
        App.closeDocument(doc.Name)

    return summary


# ==============================================================================
# MODEL DEFINITIONS: 1 FULL ASSEMBLED + 11 MODULAR SMALLER SUB-MODELS
# ==============================================================================

def get_model_specs(parts):
    """Return ordered list of all 12 FEM-ready model specifications."""

    # Helper to build the 2-gusset pair for model 05
    rear_gussets = parts["Rear_Tray_UnderGussets_S355"]
    rear_gusset_L = min(rear_gussets, key=lambda s: s.BoundBox.Center.x)
    rear_gusset_R = max(rear_gussets, key=lambda s: s.BoundBox.Center.x)

    specs = [
        # --- SMALLER MODULAR SUB-MODELS (01 .. 11) ---
        {
            "id": "01_Chassis_Ladder_Frame_S355",
            "title": "Main Chassis Ladder Frame & Front Bumper (S355J2H)",
            "description": "Welded 50x50x3 S355 ladder frame + 8x 6mm corner gussets + 2x rear tray under-gussets + 40x40x2 front bumper.",
            "lc_max": 18.0, "lc_min": 4.0, "curvature": 6, "comp_tol": 0.05,
            "groups": [
                ("Chassis_Frame", "01_Chassis_Ladder_Frame", [
                    ("Chassis_Ladder_Frame_S355", "Chassis_Ladder_Frame_50x50x3_S355", "S355J2H", "Chassis_Ladder_Frame_S355"),
                ]),
            ],
        },
        {
            "id": "02_Mast_Gantry_Truss_S355",
            "title": "Triangulated Mast Gantry, Backplate, Linear Rails & BK/BF Blocks",
            "description": "40x40x2 S355 mast pyramid + 6mm backplate & shims & NEMA23 pedestal + twin 100Cr6 TGR15R rails + C45 BK12/BF12 blocks.",
            "lc_max": 20.0, "lc_min": 4.0, "curvature": 6, "comp_tol": 0.05,
            "groups": [
                ("Mast_Gantry", "02_Mast_Gantry_Truss", [
                    ("Mast_Truss_40x40x2_S355", "Mast_Truss_40x40x2_S355", "S355J2H", "Mast_Truss_40x40x2_S355"),
                    ("Mast_Backplate_6mm_S355", "Mast_Backplate_6mm_S355", "S355J2H", "Mast_Backplate_6mm_S355"),
                    ("Linear_Rail_TGR15R_Left_100Cr6", "Linear_Rail_TGR15R_Left_100Cr6", "Bearing_100Cr6", "Linear_Rail_TGR15R_Left_100Cr6"),
                    ("Linear_Rail_TGR15R_Right_100Cr6", "Linear_Rail_TGR15R_Right_100Cr6", "Bearing_100Cr6", "Linear_Rail_TGR15R_Right_100Cr6"),
                    ("Bearing_Block_BK12_C45", "Bearing_Block_BK12_C45", "C45_Steel", "Bearing_Block_BK12_C45"),
                    ("Bearing_Block_BF12_C45", "Bearing_Block_BF12_C45", "C45_Steel", "Bearing_Block_BF12_C45"),
                ]),
            ],
        },
        {
            "id": "03_Portal_Axle_Unit_Front_S355",
            "title": "Front Portal Drop-Pods, Transverse Arch, Skid Plate & UCF205 Housings",
            "description": "Symmetric front axle portal unit: FR & FL 8mm/6mm S355 portal drop-pods + inverted-U transverse arch + 4mm swept front skid plate + 4x EN-GJL-200 UCF205 housings.",
            "lc_max": 18.0, "lc_min": 4.0, "curvature": 6, "comp_tol": 0.05,
            "groups": [
                ("Front_Portal_Unit", "03_Front_Portal_Axle_Unit", [
                    ("Portal_Pod_FR_S355", "Portal_Pod_FR_8mm_S355", "S355J2H", "Portal_Pod_FR_S355"),
                    ("Portal_Pod_FL_S355", "Portal_Pod_FL_8mm_S355", "S355J2H", "Portal_Pod_FL_S355"),
                    ("Transverse_Arch_Front_S355", "Transverse_Arch_Front_S355", "S355J2H", "Transverse_Arch_Front_S355"),
                    ("Skid_Plate_Front_S355", "Skid_Plate_Front_4mm_S355", "S355J2H", "Skid_Plate_Front_S355"),
                    ("UCF205_Housing_FR_In_GJL200", "UCF205_Housing_FR_In_GJL200", "EN_GJL200", "UCF205_Housing_FR_In_GJL200"),
                    ("UCF205_Housing_FR_Out_GJL200", "UCF205_Housing_FR_Out_GJL200", "EN_GJL200", "UCF205_Housing_FR_Out_GJL200"),
                    ("UCF205_Housing_FL_In_GJL200", "UCF205_Housing_FL_In_GJL200", "EN_GJL200", "UCF205_Housing_FL_In_GJL200"),
                    ("UCF205_Housing_FL_Out_GJL200", "UCF205_Housing_FL_Out_GJL200", "EN_GJL200", "UCF205_Housing_FL_Out_GJL200"),
                ]),
            ],
        },
        {
            "id": "04_Battery_Cradle_Al5754",
            "title": "Recessed Low-CoG Battery Cradle (EN AW-5754-H22)",
            "description": "Weight-relieved 5mm EN AW-5754-H22 aluminum battery cradle supporting the 8S 54Ah LiFePO4 battery pack.",
            "lc_max": 10.0, "lc_min": 2.5, "curvature": 6, "comp_tol": 0.05,
            "groups": [
                ("Battery_Cradle", "04_Battery_Cradle_Al5754", [
                    ("Battery_Cradle_Al5754", "Battery_Cradle_5mm_Al5754", "Al5754_H22", "Battery_Cradle_Al5754"),
                ]),
            ],
        },
        {
            "id": "05_Rear_IP65_Tray_and_EStop_Arch",
            "title": "Cantilevered Rear IP65 Tray & E-STOP Protective Arch",
            "description": "5mm EN AW-5754-H22 cantilevered rear IP65 drive-box tray + 2x S355 under-gussets + S355 E-STOP stanchions & 40x40x2 grab bar.",
            "lc_max": 14.0, "lc_min": 3.0, "curvature": 6, "comp_tol": 0.05,
            "groups": [
                ("Rear_Tray_EStop", "05_Rear_IP65_Tray_and_EStop", [
                    ("Rear_IP65_Tray_Al5754", "Rear_IP65_Tray_5mm_Al5754", "Al5754_H22", "Rear_IP65_Tray_Al5754"),
                    ("Rear_Tray_Gusset_L_S355", "Rear_Tray_UnderGusset_L_S355", "S355J2H", rear_gusset_L),
                    ("Rear_Tray_Gusset_R_S355", "Rear_Tray_UnderGusset_R_S355", "S355J2H", rear_gusset_R),
                    ("EStop_Arch_and_Stanchions_S355", "EStop_Stanchions_and_GrabBar_S355", "S355J2H", "EStop_Arch_and_Stanchions_S355"),
                ]),
            ],
        },
        {
            "id": "06_Front_IoT_Deck_Al5754",
            "title": "Front IoT & Sensor Deck Plate (EN AW-5754-H22)",
            "description": "Weight-relieved 5mm EN AW-5754-H22 front electronics/IoT sensor mounting deck.",
            "lc_max": 10.0, "lc_min": 2.5, "curvature": 6, "comp_tol": 0.05,
            "groups": [
                ("Front_IoT_Deck", "06_Front_IoT_Deck_Al5754", [
                    ("Front_IoT_Deck_Al5754", "Front_IoT_Deck_5mm_Al5754", "Al5754_H22", "Front_IoT_Deck_Al5754"),
                ]),
            ],
        },
        {
            "id": "07_Chassis_Full_Welded_Structure",
            "title": "Complete Primary Welded Chassis Structure (S355J2H + Al 5754-H22)",
            "description": "Full load-bearing structural chassis: ladder frame, mast pyramid & backplate, 4 portal pods, 2 transverse arches, 2 skid plates, cup subframe, E-stop arch, and all 3 Al 5754 trays.",
            "lc_max": 28.0, "lc_min": 5.5, "curvature": 6, "comp_tol": 0.05,
            "fuse_same_mat_for_compsolid": True,
            "groups": [
                ("Primary_Frame_S355", "01_Primary_Frame_S355", [
                    ("Chassis_Ladder_Frame_S355", "Chassis_Ladder_Frame_S355", "S355J2H", "Chassis_Ladder_Frame_S355"),
                    ("Mast_Truss_40x40x2_S355", "Mast_Truss_40x40x2_S355", "S355J2H", "Mast_Truss_40x40x2_S355"),
                    ("Mast_Backplate_6mm_S355", "Mast_Backplate_6mm_S355", "S355J2H", "Mast_Backplate_6mm_S355"),
                    ("EStop_Arch_and_Stanchions_S355", "EStop_Arch_and_Stanchions_S355", "S355J2H", "EStop_Arch_and_Stanchions_S355"),
                    ("Cup_Chamber_Subframe_S355", "Cup_Chamber_Subframe_S355", "S355J2H", "Cup_Chamber_Subframe_S355"),
                ]),
                ("Portals_and_Skids_S355", "02_Portals_and_Skids_S355", [
                    ("Portal_Pod_FR_S355", "Portal_Pod_FR_S355", "S355J2H", "Portal_Pod_FR_S355"),
                    ("Portal_Pod_FL_S355", "Portal_Pod_FL_S355", "S355J2H", "Portal_Pod_FL_S355"),
                    ("Portal_Pod_RR_S355", "Portal_Pod_RR_S355", "S355J2H", "Portal_Pod_RR_S355"),
                    ("Portal_Pod_RL_S355", "Portal_Pod_RL_S355", "S355J2H", "Portal_Pod_RL_S355"),
                    ("Transverse_Arch_Front_S355", "Transverse_Arch_Front_S355", "S355J2H", "Transverse_Arch_Front_S355"),
                    ("Transverse_Arch_Rear_S355", "Transverse_Arch_Rear_S355", "S355J2H", "Transverse_Arch_Rear_S355"),
                    ("Skid_Plate_Front_S355", "Skid_Plate_Front_S355", "S355J2H", "Skid_Plate_Front_S355"),
                    ("Skid_Plate_Rear_S355", "Skid_Plate_Rear_S355", "S355J2H", "Skid_Plate_Rear_S355"),
                ]),
                ("Equipment_Trays_Al5754", "03_Equipment_Trays_Al5754", [
                    ("Battery_Cradle_Al5754", "Battery_Cradle_Al5754", "Al5754_H22", "Battery_Cradle_Al5754"),
                    ("Rear_IP65_Tray_Al5754", "Rear_IP65_Tray_Al5754", "Al5754_H22", "Rear_IP65_Tray_Al5754"),
                    ("Front_IoT_Deck_Al5754", "Front_IoT_Deck_Al5754", "Al5754_H22", "Front_IoT_Deck_Al5754"),
                ]),
            ],
        },
        {
            "id": "08_Z_Carriage_and_Soil_Probe",
            "title": "Z-Axis Carriage, Linear Blocks, Bronze Nut & Soil Core Probe",
            "description": "5-material conformal probe assembly: Al 7075-T6 carriage & nut housing + 4x 100Cr6 TGH15CA blocks + CuSn7 bronze TR20x4 nut + AISI 304 60x40x2 probe tube + Hardox 450 beveled cutting tip.",
            "lc_max": 12.0, "lc_min": 2.5, "curvature": 6, "comp_tol": 0.05,
            "groups": [
                ("Z_Carriage_Probe", "08_Z_Carriage_and_Soil_Probe", [
                    ("Z_Carriage_and_NutBlock_Al7075", "Z_Carriage_and_NutBlock_Al7075", "Al7075_T6", "Z_Carriage_and_NutBlock_Al7075"),
                    ("Linear_Block_TGH15CA_Upper_L_100Cr6", "Linear_Block_TGH15CA_Upper_L_100Cr6", "Bearing_100Cr6", "Linear_Block_TGH15CA_Upper_L_100Cr6"),
                    ("Linear_Block_TGH15CA_Upper_R_100Cr6", "Linear_Block_TGH15CA_Upper_R_100Cr6", "Bearing_100Cr6", "Linear_Block_TGH15CA_Upper_R_100Cr6"),
                    ("Linear_Block_TGH15CA_Lower_L_100Cr6", "Linear_Block_TGH15CA_Lower_L_100Cr6", "Bearing_100Cr6", "Linear_Block_TGH15CA_Lower_L_100Cr6"),
                    ("Linear_Block_TGH15CA_Lower_R_100Cr6", "Linear_Block_TGH15CA_Lower_R_100Cr6", "Bearing_100Cr6", "Linear_Block_TGH15CA_Lower_R_100Cr6"),
                    ("Leadscrew_Nut_TR20x4_Bronze", "Leadscrew_Nut_TR20x4_Bronze", "Bronze_RG7", "Leadscrew_Nut_TR20x4_Bronze"),
                    ("Soil_Probe_Tube_60x40x2_AISI304", "Soil_Probe_Tube_60x40x2_AISI304", "AISI304", "Soil_Probe_Tube_60x40x2_AISI304"),
                    ("Cutting_Tip_Beveled_Hardox450", "Cutting_Tip_Beveled_Hardox450", "Hardox450", "Cutting_Tip_Beveled_Hardox450"),
                ]),
            ],
        },
        {
            "id": "09_Drive_Axle_Hub_Adapter_FR",
            "title": "Single-Corner FR Drive Axle (C45) & SM12 Wheel Adapter Hub (S355)",
            "description": "High-res single-corner drivetrain: C45 Ø25x201mm shaft with DIN 6885 8x7 keyway & partitioned UCF205 bearing bands + conformal S355 SM12/Taper-Lock & Ø150x8mm wheel adapter (true PCD 87.76mm).",
            "lc_max": 8.0, "lc_min": 2.0, "curvature": 8, "comp_tol": 0.01,
            "groups": [
                ("Drive_Axle_FR", "09_Drive_Axle_Hub_FR", [
                    ("Drive_Axle_FR_C45", "Drive_Axle_FR_fi25_C45", "C45_Steel", "Drive_Axle_FR_C45"),
                    ("Hub_SM12_Adapter_FR_S355", "Hub_SM12_Adapter_FR_fi150_S355", "S355J2H", "Hub_SM12_Adapter_FR_S355"),
                ]),
            ],
        },
        {
            "id": "10_Plunger_Drive_Assembly",
            "title": "Coaxial Soil-Ejector Plunger Drive Assembly",
            "description": "Al 6061-T6 plunger drive tower & crosshead + twin AISI 304 guide rods + simplified TR8x2 stainless shaft + 2x KFL08 cast housings + AISI 304 push rods + POM-C ejector plunger & wiper.",
            "lc_max": 10.0, "lc_min": 1.2, "curvature": 10, "comp_tol": 0.02,
            "groups": [
                ("Plunger_Drive", "10_Plunger_Drive_Assembly", [
                    ("Plunger_Drive_Tower_Al6061", "Plunger_Drive_Tower_Al6061", "Al6061_T6", "Plunger_Drive_Tower_Al6061"),
                    ("Plunger_Guide_Rod_Left_AISI304", "Plunger_Guide_Rod_Left_AISI304", "AISI304", "Plunger_Guide_Rod_Left_AISI304"),
                    ("Plunger_Guide_Rod_Right_AISI304", "Plunger_Guide_Rod_Right_AISI304", "AISI304", "Plunger_Guide_Rod_Right_AISI304"),
                    ("Plunger_KFL08_Lower_GJL200", "Plunger_KFL08_Lower_GJL200", "EN_GJL200", "Plunger_KFL08_Lower_GJL200"),
                    ("Plunger_KFL08_Upper_GJL200", "Plunger_KFL08_Upper_GJL200", "EN_GJL200", "Plunger_KFL08_Upper_GJL200"),
                    ("Leadscrew_TR8x2_Simplified_AISI304", "Leadscrew_TR8x2_Simplified_AISI304", "AISI304", "Leadscrew_TR8x2_Simplified_AISI304"),
                    ("Plunger_Crosshead_Al6061", "Plunger_Crosshead_Al6061", "Al6061_T6", "Plunger_Crosshead_Al6061"),
                    ("Plunger_Push_Rods_AISI304", "Plunger_Push_Rods_AISI304", "AISI304", "Plunger_Push_Rods_AISI304"),
                    ("Plunger_Head_and_Wiper_POM_C", "Plunger_Head_and_Wiper_POM_C", "POM_C", "Plunger_Head_and_Wiper_POM_C"),
                ]),
            ],
        },
        {
            "id": "11_Measuring_Cup_Shuttle_Assembly",
            "title": "Measuring Cup Chamber Subframe, MGN12H Shuttle, Load Cell & ASA Cup",
            "description": "6-material sampling chamber sub-assembly: S355 6mm subframe + 100Cr6 MGN12H rail & 2 blocks + Al 6061 sled + Al 7075 NA27 5kg load cell + ASA measuring cup & bottom dump flap.",
            "lc_max": 10.0, "lc_min": 2.5, "curvature": 6, "comp_tol": 0.05,
            "groups": [
                ("Cup_Shuttle", "11_Measuring_Cup_Shuttle", [
                    ("Cup_Chamber_Subframe_S355", "Cup_Chamber_Subframe_6mm_S355", "S355J2H", "Cup_Chamber_Subframe_S355"),
                    ("Linear_Rail_MGN12H_100Cr6", "Linear_Rail_MGN12H_100Cr6", "Bearing_100Cr6", "Linear_Rail_MGN12H_100Cr6"),
                    ("Linear_Block_MGN12H_Left_100Cr6", "Linear_Block_MGN12H_Left_100Cr6", "Bearing_100Cr6", "Linear_Block_MGN12H_Left_100Cr6"),
                    ("Linear_Block_MGN12H_Right_100Cr6", "Linear_Block_MGN12H_Right_100Cr6", "Bearing_100Cr6", "Linear_Block_MGN12H_Right_100Cr6"),
                    ("Cup_Sled_Al6061", "Cup_Sled_Al6061", "Al6061_T6", "Cup_Sled_Al6061"),
                    ("Load_Cell_NA27_5kg_Al7075", "Load_Cell_NA27_5kg_Al7075", "Al7075_T6", "Load_Cell_NA27_5kg_Al7075"),
                    ("Measuring_Cup_ASA", "Measuring_Cup_ASA", "ASA", "Measuring_Cup_ASA"),
                    ("Cup_Dump_Flap_ASA", "Cup_Dump_Flap_ASA", "ASA", "Cup_Dump_Flap_ASA"),
                ]),
            ],
        },

        # --- FULL ASSEMBLED FEM-READY STRUCTURAL ROBOT (00) ---
        {
            "id": "00_Full_Assembled_Structural",
            "title": "Kret Pomiarowy V4 — Full Assembled FEM-Ready Structural Robot",
            "description": "Complete load-bearing robot structure (all 12 engineering materials, 69 clean watertight bodies across 7 sub-assemblies, 100% connected conformal CompSolid ready for global force loads & BCs).",
            "lc_max": 35.0, "lc_min": 2.0, "curvature": 6, "comp_tol": 0.05,
            "fuse_same_mat_for_compsolid": True,
            "keep_open": True,
            "groups": [
                ("01_Primary_Frame_S355", "01_Primary_Frame_and_Mast_S355", [
                    ("Chassis_Ladder_Frame_S355", "Chassis_Ladder_Frame_S355", "S355J2H", "Chassis_Ladder_Frame_S355"),
                    ("Mast_Truss_40x40x2_S355", "Mast_Truss_40x40x2_S355", "S355J2H", "Mast_Truss_40x40x2_S355"),
                    ("Mast_Backplate_6mm_S355", "Mast_Backplate_6mm_S355", "S355J2H", "Mast_Backplate_6mm_S355"),
                    ("EStop_Arch_and_Stanchions_S355", "EStop_Arch_and_Stanchions_S355", "S355J2H", "EStop_Arch_and_Stanchions_S355"),
                    ("Cup_Chamber_Subframe_S355", "Cup_Chamber_Subframe_S355", "S355J2H", "Cup_Chamber_Subframe_S355"),
                ]),
                ("02_Portal_Pods_and_Skids_S355", "02_Portal_Pods_and_Skids_S355", [
                    ("Portal_Pod_FR_S355", "Portal_Pod_FR_S355", "S355J2H", "Portal_Pod_FR_S355"),
                    ("Portal_Pod_FL_S355", "Portal_Pod_FL_S355", "S355J2H", "Portal_Pod_FL_S355"),
                    ("Portal_Pod_RR_S355", "Portal_Pod_RR_S355", "S355J2H", "Portal_Pod_RR_S355"),
                    ("Portal_Pod_RL_S355", "Portal_Pod_RL_S355", "S355J2H", "Portal_Pod_RL_S355"),
                    ("Transverse_Arch_Front_S355", "Transverse_Arch_Front_S355", "S355J2H", "Transverse_Arch_Front_S355"),
                    ("Transverse_Arch_Rear_S355", "Transverse_Arch_Rear_S355", "S355J2H", "Transverse_Arch_Rear_S355"),
                    ("Skid_Plate_Front_S355", "Skid_Plate_Front_S355", "S355J2H", "Skid_Plate_Front_S355"),
                    ("Skid_Plate_Rear_S355", "Skid_Plate_Rear_S355", "S355J2H", "Skid_Plate_Rear_S355"),
                ]),
                ("03_Equipment_Trays_Al5754", "03_Equipment_Trays_Al5754", [
                    ("Battery_Cradle_Al5754", "Battery_Cradle_Al5754", "Al5754_H22", "Battery_Cradle_Al5754"),
                    ("Rear_IP65_Tray_Al5754", "Rear_IP65_Tray_Al5754", "Al5754_H22", "Rear_IP65_Tray_Al5754"),
                    ("Front_IoT_Deck_Al5754", "Front_IoT_Deck_Al5754", "Al5754_H22", "Front_IoT_Deck_Al5754"),
                ]),
                ("04_Drivetrain_4Corners", "04_Drivetrain_Axles_Bearings_Hubs", [
                    # FR
                    ("UCF205_Housing_FR_In_GJL200", "UCF205_Housing_FR_In_GJL200", "EN_GJL200", "UCF205_Housing_FR_In_GJL200"),
                    ("UCF205_Housing_FR_Out_GJL200", "UCF205_Housing_FR_Out_GJL200", "EN_GJL200", "UCF205_Housing_FR_Out_GJL200"),
                    ("UC205_Bearing_FR_In_100Cr6", "UC205_Bearing_FR_In_100Cr6", "Bearing_100Cr6", "UC205_Bearing_FR_In_100Cr6"),
                    ("UC205_Bearing_FR_Out_100Cr6", "UC205_Bearing_FR_Out_100Cr6", "Bearing_100Cr6", "UC205_Bearing_FR_Out_100Cr6"),
                    ("Drive_Axle_FR_C45", "Drive_Axle_FR_C45", "C45_Steel", "Drive_Axle_FR_C45"),
                    ("Hub_SM12_Adapter_FR_S355", "Hub_SM12_Adapter_FR_S355", "S355J2H", "Hub_SM12_Adapter_FR_S355"),
                    # FL
                    ("UCF205_Housing_FL_In_GJL200", "UCF205_Housing_FL_In_GJL200", "EN_GJL200", "UCF205_Housing_FL_In_GJL200"),
                    ("UCF205_Housing_FL_Out_GJL200", "UCF205_Housing_FL_Out_GJL200", "EN_GJL200", "UCF205_Housing_FL_Out_GJL200"),
                    ("UC205_Bearing_FL_In_100Cr6", "UC205_Bearing_FL_In_100Cr6", "Bearing_100Cr6", "UC205_Bearing_FL_In_100Cr6"),
                    ("UC205_Bearing_FL_Out_100Cr6", "UC205_Bearing_FL_Out_100Cr6", "Bearing_100Cr6", "UC205_Bearing_FL_Out_100Cr6"),
                    ("Drive_Axle_FL_C45", "Drive_Axle_FL_C45", "C45_Steel", "Drive_Axle_FL_C45"),
                    ("Hub_SM12_Adapter_FL_S355", "Hub_SM12_Adapter_FL_S355", "S355J2H", "Hub_SM12_Adapter_FL_S355"),
                    # RR
                    ("UCF205_Housing_RR_In_GJL200", "UCF205_Housing_RR_In_GJL200", "EN_GJL200", "UCF205_Housing_RR_In_GJL200"),
                    ("UCF205_Housing_RR_Out_GJL200", "UCF205_Housing_RR_Out_GJL200", "EN_GJL200", "UCF205_Housing_RR_Out_GJL200"),
                    ("UC205_Bearing_RR_In_100Cr6", "UC205_Bearing_RR_In_100Cr6", "Bearing_100Cr6", "UC205_Bearing_RR_In_100Cr6"),
                    ("UC205_Bearing_RR_Out_100Cr6", "UC205_Bearing_RR_Out_100Cr6", "Bearing_100Cr6", "UC205_Bearing_RR_Out_100Cr6"),
                    ("Drive_Axle_RR_C45", "Drive_Axle_RR_C45", "C45_Steel", "Drive_Axle_RR_C45"),
                    ("Hub_SM12_Adapter_RR_S355", "Hub_SM12_Adapter_RR_S355", "S355J2H", "Hub_SM12_Adapter_RR_S355"),
                    # RL
                    ("UCF205_Housing_RL_In_GJL200", "UCF205_Housing_RL_In_GJL200", "EN_GJL200", "UCF205_Housing_RL_In_GJL200"),
                    ("UCF205_Housing_RL_Out_GJL200", "UCF205_Housing_RL_Out_GJL200", "EN_GJL200", "UCF205_Housing_RL_Out_GJL200"),
                    ("UC205_Bearing_RL_In_100Cr6", "UC205_Bearing_RL_In_100Cr6", "Bearing_100Cr6", "UC205_Bearing_RL_In_100Cr6"),
                    ("UC205_Bearing_RL_Out_100Cr6", "UC205_Bearing_RL_Out_100Cr6", "Bearing_100Cr6", "UC205_Bearing_RL_Out_100Cr6"),
                    ("Drive_Axle_RL_C45", "Drive_Axle_RL_C45", "C45_Steel", "Drive_Axle_RL_C45"),
                    ("Hub_SM12_Adapter_RL_S355", "Hub_SM12_Adapter_RL_S355", "S355J2H", "Hub_SM12_Adapter_RL_S355"),
                ]),
                ("05_Z_Linear_and_Leadscrew", "05_Z_Linear_Rails_and_TR20x4", [
                    ("Linear_Rail_TGR15R_Left_100Cr6", "Linear_Rail_TGR15R_Left_100Cr6", "Bearing_100Cr6", "Linear_Rail_TGR15R_Left_100Cr6"),
                    ("Linear_Rail_TGR15R_Right_100Cr6", "Linear_Rail_TGR15R_Right_100Cr6", "Bearing_100Cr6", "Linear_Rail_TGR15R_Right_100Cr6"),
                    ("Bearing_Block_BK12_C45", "Bearing_Block_BK12_C45", "C45_Steel", "Bearing_Block_BK12_C45"),
                    ("Bearing_Block_BF12_C45", "Bearing_Block_BF12_C45", "C45_Steel", "Bearing_Block_BF12_C45"),
                    ("Leadscrew_TR20x4_Simplified_C45", "Leadscrew_TR20x4_Simplified_C45", "C45_Steel", "Leadscrew_TR20x4_Simplified_C45"),
                ]),
                ("06_Z_Carriage_Probe_Plunger", "06_Z_Carriage_Probe_and_Plunger", [
                    ("Linear_Block_TGH15CA_Upper_L_100Cr6", "Linear_Block_TGH15CA_Upper_L_100Cr6", "Bearing_100Cr6", "Linear_Block_TGH15CA_Upper_L_100Cr6"),
                    ("Linear_Block_TGH15CA_Upper_R_100Cr6", "Linear_Block_TGH15CA_Upper_R_100Cr6", "Bearing_100Cr6", "Linear_Block_TGH15CA_Upper_R_100Cr6"),
                    ("Linear_Block_TGH15CA_Lower_L_100Cr6", "Linear_Block_TGH15CA_Lower_L_100Cr6", "Bearing_100Cr6", "Linear_Block_TGH15CA_Lower_L_100Cr6"),
                    ("Linear_Block_TGH15CA_Lower_R_100Cr6", "Linear_Block_TGH15CA_Lower_R_100Cr6", "Bearing_100Cr6", "Linear_Block_TGH15CA_Lower_R_100Cr6"),
                    ("Z_Carriage_and_NutBlock_Al7075", "Z_Carriage_and_NutBlock_Al7075", "Al7075_T6", "Z_Carriage_and_NutBlock_Al7075"),
                    ("Leadscrew_Nut_TR20x4_Bronze", "Leadscrew_Nut_TR20x4_Bronze", "Bronze_RG7", "Leadscrew_Nut_TR20x4_Bronze"),
                    ("Soil_Probe_Tube_60x40x2_AISI304", "Soil_Probe_Tube_60x40x2_AISI304", "AISI304", "Soil_Probe_Tube_60x40x2_AISI304"),
                    ("Cutting_Tip_Beveled_Hardox450", "Cutting_Tip_Beveled_Hardox450", "Hardox450", "Cutting_Tip_Beveled_Hardox450"),
                    ("Plunger_Drive_Tower_Al6061", "Plunger_Drive_Tower_Al6061", "Al6061_T6", "Plunger_Drive_Tower_Al6061"),
                    ("Plunger_Guide_Rod_Left_AISI304", "Plunger_Guide_Rod_Left_AISI304", "AISI304", "Plunger_Guide_Rod_Left_AISI304"),
                    ("Plunger_Guide_Rod_Right_AISI304", "Plunger_Guide_Rod_Right_AISI304", "AISI304", "Plunger_Guide_Rod_Right_AISI304"),
                    ("Plunger_KFL08_Lower_GJL200", "Plunger_KFL08_Lower_GJL200", "EN_GJL200", "Plunger_KFL08_Lower_GJL200"),
                    ("Plunger_KFL08_Upper_GJL200", "Plunger_KFL08_Upper_GJL200", "EN_GJL200", "Plunger_KFL08_Upper_GJL200"),
                    ("Leadscrew_TR8x2_Simplified_AISI304", "Leadscrew_TR8x2_Simplified_AISI304", "AISI304", "Leadscrew_TR8x2_Simplified_AISI304"),
                    ("Plunger_Crosshead_Al6061", "Plunger_Crosshead_Al6061", "Al6061_T6", "Plunger_Crosshead_Al6061"),
                    ("Plunger_Push_Rods_AISI304", "Plunger_Push_Rods_AISI304", "AISI304", "Plunger_Push_Rods_AISI304"),
                    ("Plunger_Head_and_Wiper_POM_C", "Plunger_Head_and_Wiper_POM_C", "POM_C", "Plunger_Head_and_Wiper_POM_C"),
                ]),
                ("07_Measuring_Cup_Shuttle", "07_Measuring_Cup_Shuttle", [
                    ("Linear_Rail_MGN12H_100Cr6", "Linear_Rail_MGN12H_100Cr6", "Bearing_100Cr6", "Linear_Rail_MGN12H_100Cr6"),
                    ("Linear_Block_MGN12H_Left_100Cr6", "Linear_Block_MGN12H_Left_100Cr6", "Bearing_100Cr6", "Linear_Block_MGN12H_Left_100Cr6"),
                    ("Linear_Block_MGN12H_Right_100Cr6", "Linear_Block_MGN12H_Right_100Cr6", "Bearing_100Cr6", "Linear_Block_MGN12H_Right_100Cr6"),
                    ("Cup_Sled_Al6061", "Cup_Sled_Al6061", "Al6061_T6", "Cup_Sled_Al6061"),
                    ("Load_Cell_NA27_5kg_Al7075", "Load_Cell_NA27_5kg_Al7075", "Al7075_T6", "Load_Cell_NA27_5kg_Al7075"),
                    ("Measuring_Cup_ASA", "Measuring_Cup_ASA", "ASA", "Measuring_Cup_ASA"),
                    ("Cup_Dump_Flap_ASA", "Cup_Dump_Flap_ASA", "ASA", "Cup_Dump_Flap_ASA"),
                ]),
            ],
        },
    ]
    return specs


def build_all(only_ids=None):
    t_start = time.time()
    ncpus = _configure_fem_threads()
    print(f"=== Kret Pomiarowy V4 FEM-Ready Builder (CPUs={ncpus}) ===")

    # 1. Register certified materials
    mat_objs = register_user_materials(local_cards_dir=MAT_DIR)
    print(f"Registered {len(mat_objs)} certified materials in User/Kret_V4_FEM & {MAT_DIR}")

    # 2. Extract canonical FEM-clean parts from cad_v4/
    t_ext = time.time()
    parts = extract_canonical_parts()
    print(f"Extracted {len(parts)} watertight canonical structural parts in {time.time() - t_ext:.1f}s")

    # 3. Build all models (01..11 + 00 Full Assembled)
    specs = get_model_specs(parts)
    if only_ids is not None:
        specs = [s for s in specs if s["id"] in only_ids]

    summaries = []
    for sp in specs:
        res = build_single_fem_model(sp, parts, mat_objs)
        summaries.append(res)

    # Merge with existing manifest when running a subset batch
    merged = {}
    if only_ids is not None and os.path.exists(MANIFEST_PATH):
        try:
            with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
                old = json.load(f)
            for item in old.get("models", []):
                merged[item["id"]] = item
        except Exception:
            pass
    for item in summaries:
        merged[item["id"]] = item
    all_summaries = sorted(merged.values(), key=lambda x: x["id"])

    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {
                "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "freecad_version": ".".join(App.Version()[:3]),
                "materials_count": len(mat_objs),
                "models_count": len(all_summaries),
                "models": all_summaries,
            },
            f,
            indent=2,
        )

    # Frame the open 00_Full_Assembled_Structural document nicely in FreeCAD GUI
    full_doc_name = "KretV4_FEM_00_Full_Assembled_Structural"
    if App.GuiUp and full_doc_name in App.listDocuments():
        Gui.ActiveDocument = Gui.getDocument(full_doc_name)
        App.setActiveDocument(full_doc_name)
        view = Gui.ActiveDocument.ActiveView
        view.setCameraType("Orthographic")
        view.viewIsometric()
        view.fitAll()
        Gui.updateGui()

    print(f"\n=== ALL {len(summaries)} FEM-READY MODELS BUILT & GMSH-VERIFIED IN {time.time() - t_start:.1f}s ===")
    print(f"Manifest saved: {MANIFEST_PATH}")
    return summaries


if __name__ == "__main__":
    build_all()
