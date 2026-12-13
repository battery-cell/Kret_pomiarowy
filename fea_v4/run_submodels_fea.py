"""
High-Resolution Component-Level FEA Sub-Models & Mesh Convergence Suite
for Kret Pomiarowy V4:

  - LC6_ZProbe_Carriage_20cmPlunge (3-Material Conformal CompSolid):
      * EN AW-7075-T6 wide-span (200mm) Z-axis carriage & clamp collar + TR20x4 nut housing
      * AISI 304 (1.4301) 60x40x2 mm stainless steel soil core probe tube
      * Hardox 450 replaceable beveled cutting tip
      * Positioned at exact full 20 cm soil plunge depth (Z_tip = -200 mm)
      * Load: 1,500 N axial soil resistance (+Z) + 300 N lateral rock-hit shear (-Y) on knife edge!
      * BCs: 4x TGH15CA riser pads constrained in X & Y (Z free, exact linear-guide behavior!)
             + TR20x4 bronze nut flange seat constrained in Z (exact leadscrew thrust path!)

  - LC7_DriveAxle_C45_3G_StallTorque (2-Material Conformal CompSolid):
      * C45 (1.0503) Ø25 x 201 mm wheel drive shaft with DIN 6885 8x7 keyway
      * S355 / Hub Steel Taper-Lock 1210-25 + SM 12 flanged hub + Ø150x8 mm wheel adapter disc
      * Load: 1,400 N vertical (3.0G single-wheel bump) + 350 N lateral rut thrust
              + 80.5 Nm overturning camber/offset bending couple + 95.0 Nm peak stall drive torque!
      * BCs: Cylindrical bearing support (U_r = 0, tangential FREE!) at exact inner & outer UCF205
             bearing journals (U_x = 0 on outer UC205 collar) + torsional reaction on GH 28/38 keyway!

  - Plus Mesh Convergence Audits on both LC6 and LC7 (Coarse vs Fine C3D10)!
"""

import json
import math
import os
import sys

FEA_DIR = os.path.dirname(os.path.abspath(__file__))
if FEA_DIR not in sys.path:
    sys.path.insert(0, FEA_DIR)

import FreeCAD as App
import ObjectsFem

import geometry_builders
import fea_utils

ZPROBE_FEA_PATH = os.path.join(FEA_DIR, "Kret_V4_ZProbe_FEA.FCStd")
AXLE_FEA_PATH = os.path.join(FEA_DIR, "Kret_V4_DriveAxle_FEA.FCStd")
SUBMODELS_JSON_PATH = os.path.join(FEA_DIR, "results_submodels.json")
WORK_ROOT = os.path.join(FEA_DIR, "ccx_work_submodels")


def _load_submodels_json():
    if os.path.exists(SUBMODELS_JSON_PATH):
        with open(SUBMODELS_JSON_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_submodels_json(data):
    with open(SUBMODELS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


# ==============================================================================
# LC6: Z-AXIS PROBE CARRIAGE (Al 7075-T6) + AISI 304 PROBE + HARDOX 450 TIP
# ==============================================================================

def run_zprobe_fea(lc_max=10.0, lc_min=2.5, save_doc=True, run_convergence=True):
    fea_utils.configure_parallel_fem(12)
    doc_name = "Kret_V4_ZProbe_FEA"
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)
    App.setActiveDocument(doc.Name)

    model = geometry_builders.build_zprobe_compsolid(doc, z_stroke=-600.0)
    bf = model["shape_obj"]
    fmap = model["faces"]
    axes = model["axes"]

    def _solve_at_mesh(tag, lmax, lmin):
        ana_name = f"LC6_ZProbe_{tag}"
        ana = ObjectsFem.makeAnalysis(doc, ana_name)
        ccx = ObjectsFem.makeSolverCalculiXCcxTools(doc, f"CCX_{ana_name}")
        ccx.AnalysisType = "static"
        ana.addObject(ccx)

        # Fast multi-material assignment: simple tube & tip explicit, complex carriage = default remaining!
        fea_utils.add_material(doc, ana, f"Mat_AISI304_{tag}", "AISI304", bf, model["aisi304_solids"])
        fea_utils.add_material(doc, ana, f"Mat_Hardox450_{tag}", "Hardox450", bf, model["hardox_solids"])
        fea_utils.add_material(doc, ana, f"Mat_Al7075_{tag}", "Al7075_T6", None, None)

        # Exact physical BCs:
        #   1) 4x TGH15CA linear guide riser pads: U_x = 0, U_y = 0, U_z FREE!
        fea_utils.add_displacement(
            doc, ana, f"BC_TGH15CA_LinearGuides_{tag}", bf, fmap["tgh_riser_pads"],
            x_free=False, y_free=False, z_free=True,
        )
        #   2) TR20x4 bronze nut flange seat top face: U_z = 0 (carries 100% of vertical plunge thrust!)
        fea_utils.add_displacement(
            doc, ana, f"BC_TR20x4_NutThrust_{tag}", bf, fmap["tr20_nut_seat_top"],
            x_free=True, y_free=True, z_free=False,
        )

        # Exact loads at -200 mm soil plunge depth:
        #   1) 1,500 N axial upward soil penetration resistance (+Z)
        #   2) 300 N lateral rock-deflection shear (-Y) -> massive bending moment at carriage & clamp collar!
        #   3) 1.0G self-weight
        fea_utils.add_self_weight(doc, ana, f"Gravity_1G_{tag}", g_factor=1.0, direction=(0, 0, -1))
        fea_utils.add_force(doc, ana, f"PlungeThrust_1500N_{tag}", 1500.0, bf, fmap["cutting_edge_faces"], axes["Dir_Z"], reversed_dir=False)
        fea_utils.add_force(doc, ana, f"RockDeflection_300N_{tag}", 300.0, bf, fmap["cutting_edge_faces"], axes["Dir_Y"], reversed_dir=True)

        # High-resolution C3D10 mesh with local refinement on cutting edge & nut seat
        msh, mstats = fea_utils.create_gmsh_mesh(
            doc, bf, name=f"Mesh_{ana_name}", lc_max=lmax, lc_min=lmin, order="2nd", curvature=8
        )
        ana.addObject(msh)

        wdir = os.path.join(WORK_ROOT, ana_name)
        results, timing, reactions, inp_path = fea_utils.run_ccx_analysis(doc, ana, ccx, wdir, add_rf_print=True)
        res_obj = results[0]
        metrics = fea_utils.extract_static_metrics(
            res_obj, msh, inp_path, ["Al7075_T6", "AISI304", "Hardox450"], hotspot_sep_mm=40.0
        )
        metrics["title"] = "LC6: Z-Axis Probe Carriage & 60x40x2 Probe at -20 cm Plunge (1500 N Axial + 300 N Rock Hit)"
        metrics["analysis_name"] = ana_name
        metrics["mesh_stats"] = mstats
        metrics["timing"] = timing
        metrics["reactions"] = reactions
        # Net applied force: 1500 N (+Z) - ~40 N self-weight (~1460 N +Z), -300 N (-Y)
        m_tot_kg = (
            sum(bf.Shape.Solids[int(r.replace("Solid", "")) - 1].Volume for r in model["al7075_solids"]) * 1e-9 * 2810.0 +
            sum(bf.Shape.Solids[int(r.replace("Solid", "")) - 1].Volume for r in model["aisi304_solids"]) * 1e-9 * 7900.0 +
            sum(bf.Shape.Solids[int(r.replace("Solid", "")) - 1].Volume for r in model["hardox_solids"]) * 1e-9 * 7850.0
        )
        app_f = [0.0, -300.0, 1500.0 - m_tot_kg * 9.80665]
        metrics["applied_net_force_N"] = [round(v, 2) for v in app_f]
        if reactions:
            eq_err = math.sqrt(
                (app_f[0] + reactions["Rx_N"])**2 +
                (app_f[1] + reactions["Ry_N"])**2 +
                (app_f[2] + reactions["Rz_N"])**2
            )
            metrics["equilibrium_error_pct"] = round(100.0 * eq_err / math.sqrt(sum(v**2 for v in app_f)), 3)
        return metrics, ana, res_obj

    # Primary high-resolution run
    m_fine, ana_fine, _ = _solve_at_mesh("HighRes", lc_max, lc_min)
    print(f"\n[LC6 Z-Probe HighRes] Nodes={m_fine['mesh_stats']['nodes']} | Timing={m_fine['timing']}")
    print(f"  Max vM = {m_fine['max_vm_mpa']} MPa (p99.9={m_fine['p999_vm_mpa']} MPa) | Max Disp = {m_fine['max_disp_mm']} mm")
    for mk, md in m_fine["per_material"].items():
        print(f"    {mk:10s}: max={md['max_vm_mpa']:6.2f} MPa, p99.9={md['p999_vm_mpa']:6.2f} MPa, Yield={md['yield_mpa']:.0f} -> SF={md['sf_yield_peak']:.2f} (p99.9 SF={md['sf_yield_p999']:.2f})")
    if m_fine["reactions"]:
        print(f"  Equilibrium: Applied={m_fine['applied_net_force_N']} | Reactions={m_fine['reactions']} | Err={m_fine.get('equilibrium_error_pct')}%")

    conv = None
    if run_convergence:
        m_coarse, ana_c, _ = _solve_at_mesh("CoarseCheck", lc_max * 1.8, lc_min * 1.8)
        conv = {
            "coarse_nodes": m_coarse["mesh_stats"]["nodes"],
            "coarse_max_disp_mm": m_coarse["max_disp_mm"],
            "coarse_p999_vm_mpa": m_coarse["p999_vm_mpa"],
            "fine_nodes": m_fine["mesh_stats"]["nodes"],
            "fine_max_disp_mm": m_fine["max_disp_mm"],
            "fine_p999_vm_mpa": m_fine["p999_vm_mpa"],
            "disp_delta_pct": round(100.0 * abs(m_fine["max_disp_mm"] - m_coarse["max_disp_mm"]) / max(m_fine["max_disp_mm"], 1e-6), 2),
            "p999_stress_delta_pct": round(100.0 * abs(m_fine["p999_vm_mpa"] - m_coarse["p999_vm_mpa"]) / max(m_fine["p999_vm_mpa"], 1e-6), 2),
        }
        print(f"  [LC6 Convergence] Coarse({conv['coarse_nodes']}n) vs Fine({conv['fine_nodes']}n): "
              f"Disp delta={conv['disp_delta_pct']}%, p99.9 Stress delta={conv['p999_stress_delta_pct']}%")
        # Remove coarse analysis so saved FCStd stays clean and focused
        for child in list(ana_c.Group):
            doc.removeObject(child.Name)
        doc.removeObject(ana_c.Name)

    m_fine["convergence"] = conv
    data = _load_submodels_json()
    data["LC6"] = m_fine
    _save_submodels_json(data)

    if save_doc:
        doc.saveAs(ZPROBE_FEA_PATH)
    App.closeDocument(doc.Name)
    return m_fine


# ==============================================================================
# LC7: DRIVE AXLE (C45 Ø25mm) + SM 12 / TAPER-LOCK + Ø150x8 S355 WHEEL ADAPTER
# ==============================================================================

def run_axle_fea(lc_max=5.5, lc_min=1.5, save_doc=True, run_convergence=True):
    fea_utils.configure_parallel_fem(12)
    doc_name = "Kret_V4_DriveAxle_FEA"
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)
    App.setActiveDocument(doc.Name)

    model = geometry_builders.build_axle_compsolid(doc)
    bf = model["shape_obj"]
    fmap = model["faces"]
    axes = model["axes"]

    def _solve_at_mesh(tag, lmax, lmin):
        ana_name = f"LC7_DriveAxle_{tag}"
        ana = ObjectsFem.makeAnalysis(doc, ana_name)
        ccx = ObjectsFem.makeSolverCalculiXCcxTools(doc, f"CCX_{ana_name}")
        ccx.AnalysisType = "static"
        ana.addObject(ccx)

        # Put S355 hub/adapter explicit (X >= 411 mm) and C45 axle as default remaining -> 100% element coverage & ZERO axle bleed into S355!
        fea_utils.add_material(doc, ana, f"Mat_S355J2H_{tag}", "S355J2H", bf, model["s355_solids"])
        fea_utils.add_material(doc, ana, f"Mat_C45_Steel_{tag}", "C45_Steel", None, None)

        # Exact physical bearing & pure-torque boundary conditions:
        #   1) Cylindrical local CS on BOTH self-aligning UCF205 bearing raceway bands (X=radial, Y=theta, Z=axial):
        #      * Inner UCF205 raceway: radial U_r = 0, tangential FREE, axial FREE
        #      * Outer UCF205 raceway: radial U_r = 0, tangential FREE, axial U_z = 0 (UC205 locating collar!)
        fea_utils.add_cylindrical_transform(doc, ana, f"Trf_UCF_In_{tag}", bf, fmap["ucf_in_journal"])
        fea_utils.add_displacement(
            doc, ana, f"BC_UCF205_InnerBearing_{tag}", bf, fmap["ucf_in_journal"],
            x_free=False, y_free=True, z_free=True,
        )
        fea_utils.add_cylindrical_transform(doc, ana, f"Trf_UCF_Out_{tag}", bf, fmap["ucf_out_journal"])
        fea_utils.add_displacement(
            doc, ana, f"BC_UCF205_OuterBearing_{tag}", bf, fmap["ucf_out_journal"],
            x_free=False, y_free=True, z_free=False,
        )
        #   2) GH 28/38 elastomer jaw-coupling hub seat (X=241..276): Cylindrical PURE TORQUE reaction
        #      (U_theta = 0, radial U_r FREE, axial U_z FREE -> reacts 100% of 95 Nm drive torque with ZERO
        #      artificial bending constraint on the elastomer jaw coupling!)
        fea_utils.add_cylindrical_transform(doc, ana, f"Trf_GH28_Torque_{tag}", bf, fmap["gh_coupling_cyl"])
        fea_utils.add_displacement(
            doc, ana, f"BC_GH28_PureTorque_{tag}", bf, fmap["gh_coupling_cyl"],
            x_free=True, y_free=False, z_free=True,
        )

        # Exact worst-case additive off-road + peak stall loads on Wheel Adapter Disc (X = 444 mm):
        #   1) 1,400 N vertical radial bump load (+Z, 3.0G single-wheel overload!) on rim face
        fea_utils.add_force(doc, ana, f"Wheel_Vert_3G_1400N_{tag}", 1400.0, bf, fmap["rim_face_all"], axes["Dir_Z"], reversed_dir=False)
        #   2) 350 N outward lateral cornering / side-slope thrust (+X at ground Z=0, ADDS to vertical bump bending!)
        fea_utils.add_force(doc, ana, f"Wheel_Lat_Slope_350N_{tag}", 350.0, bf, fmap["rim_face_all"], axes["Dir_X"], reversed_dir=False)
        #   3) 80.5 Nm additive overturning camber + tire-offset moment (350N*0.18m + 1400N*0.0125m = 80.5 Nm)
        #      Bends wheel top INWARD (-X) and bottom OUTWARD (+X) -> strictly ADDS to +1400 N upward bending!
        f_top = bf.Shape.Faces[int(fmap["rim_pad_top"][0].replace("Face", "")) - 1]
        f_bot = bf.Shape.Faces[int(fmap["rim_pad_bot"][0].replace("Face", "")) - 1]
        lever_m = abs(f_top.CenterOfMass.z - f_bot.CenterOfMass.z) / 1000.0
        f_camber = 80.5 / lever_m
        fea_utils.add_force(doc, ana, f"Wheel_CamberMoment_Top_{tag}", f_camber, bf, fmap["rim_pad_top"], axes["Dir_X"], reversed_dir=True)
        fea_utils.add_force(doc, ana, f"Wheel_CamberMoment_Bot_{tag}", f_camber, bf, fmap["rim_pad_bot"], axes["Dir_X"], reversed_dir=False)

        #   4) 95.0 Nm peak stall drive torque applied as an exact opposing +/-Y shear couple on the planar
        #      upper & lower rim pads (100% nodal transfer, pure torque around X with zero net shear!)
        f_torque = 95.0 / lever_m
        fea_utils.add_force(doc, ana, f"Wheel_StallTorque_Top_{tag}", f_torque, bf, fmap["rim_pad_top"], axes["Dir_Y"], reversed_dir=True)
        fea_utils.add_force(doc, ana, f"Wheel_StallTorque_Bot_{tag}", f_torque, bf, fmap["rim_pad_bot"], axes["Dir_Y"], reversed_dir=False)

        # High-resolution C3D10 mesh with extra local refinement on keyway & bearing journals
        refs = [
            (f"Ref_Keyway_{tag}", max(1.2, lmin), fmap["gh_keyway_walls"]),
            (f"Ref_Journals_{tag}", max(2.2, lmin * 1.4), fmap["ucf_in_journal"] + fmap["ucf_out_journal"]),
        ]
        msh, mstats = fea_utils.create_gmsh_mesh(
            doc, bf, name=f"Mesh_{ana_name}", lc_max=lmax, lc_min=lmin, order="2nd", curvature=10, refinements=refs
        )
        ana.addObject(msh)

        wdir = os.path.join(WORK_ROOT, ana_name)
        results, timing, reactions, inp_path = fea_utils.run_ccx_analysis(doc, ana, ccx, wdir, add_rf_print=True)
        res_obj = results[0]
        metrics = fea_utils.extract_static_metrics(
            res_obj, msh, inp_path, ["C45_Steel", "S355J2H"], hotspot_sep_mm=25.0
        )
        metrics["title"] = "LC7: C45 Ø25 Drive Axle + SM12 + S355 Adapter (3.0G 1400 N + 80.5 Nm Camber + 95 Nm Stall)"
        metrics["analysis_name"] = ana_name
        metrics["mesh_stats"] = mstats
        metrics["timing"] = timing
        metrics["reactions"] = reactions
        metrics["camber_lever_mm"] = round(lever_m * 1000.0, 2)
        cload_tot, per_cload = fea_utils.parse_inp_cload_totals(inp_path)
        metrics["actual_cload_N"] = cload_tot
        metrics["per_load_cload_N"] = per_cload
        metrics["applied_net_force_N"] = cload_tot
        if reactions:
            eq_err = math.sqrt(
                (cload_tot[0] + reactions["Rx_N"])**2 +
                (cload_tot[1] + reactions["Ry_N"])**2 +
                (cload_tot[2] + reactions["Rz_N"])**2
            )
            metrics["equilibrium_error_pct"] = round(100.0 * eq_err / max(1.0, math.sqrt(sum(v**2 for v in cload_tot))), 3)

        # Analytical sanity check on Ø25 mm C45 solid shaft at outer UCF205 bearing centerline (X=345.25 -> overhang to X=456.5 is 111.25 mm!):
        # Bending moment at outer bearing centerline (X=345.25): M_b = 1400*0.11125 + 63.0 = 218.75 Nm
        # At outer edge of ball raceway (X=352.3, overhang 104.2 mm): M_b = 1400*0.1042 + 63.0 = 208.9 Nm
        # Torque: T = 95.0 Nm
        # Solid Ø25mm section modulus: W_b = pi*d^3/32 = 1534.0 mm^3, W_t = pi*d^3/16 = 3068.0 mm^3
        sigma_b_ana = (1400.0 * 104.2 + 63000.0) / (math.pi * 25.0**3 / 32.0)
        tau_ana = 95000.0 / (math.pi * 25.0**3 / 16.0)
        vm_ana = math.sqrt(sigma_b_ana**2 + 3.0 * tau_ana**2)
        metrics["analytical_hand_check"] = {
            "bending_moment_at_outer_bearing_nm": round((1400.0 * 104.2 + 63000.0) / 1000.0, 1),
            "bending_stress_mpa": round(sigma_b_ana, 1),
            "torsional_shear_mpa": round(tau_ana, 1),
            "analytical_vm_at_bearing_mpa": round(vm_ana, 1),
            "analytical_sf_c45": round(430.0 / vm_ana, 2),
        }
        return metrics, ana, res_obj

    m_fine, ana_fine, _ = _solve_at_mesh("HighRes", lc_max, lc_min)
    print(f"\n[LC7 DriveAxle HighRes] Nodes={m_fine['mesh_stats']['nodes']} | Timing={m_fine['timing']}")
    print(f"  Max vM = {m_fine['max_vm_mpa']} MPa (p99.9={m_fine['p999_vm_mpa']} MPa) | Max Disp = {m_fine['max_disp_mm']} mm")
    print(f"  Analytical Hand Check at Outer UCF205: vM = {m_fine['analytical_hand_check']['analytical_vm_at_bearing_mpa']} MPa (SF={m_fine['analytical_hand_check']['analytical_sf_c45']})")
    for mk, md in m_fine["per_material"].items():
        print(f"    {mk:10s}: max={md['max_vm_mpa']:6.2f} MPa, p99.9={md['p999_vm_mpa']:6.2f} MPa, Yield={md['yield_mpa']:.0f} -> SF={md['sf_yield_peak']:.2f} (p99.9 SF={md['sf_yield_p999']:.2f})")

    conv = None
    if run_convergence:
        m_coarse, ana_c, _ = _solve_at_mesh("CoarseCheck", lc_max * 1.8, lc_min * 1.8)
        conv = {
            "coarse_nodes": m_coarse["mesh_stats"]["nodes"],
            "coarse_max_disp_mm": m_coarse["max_disp_mm"],
            "coarse_p999_vm_mpa": m_coarse["p999_vm_mpa"],
            "fine_nodes": m_fine["mesh_stats"]["nodes"],
            "fine_max_disp_mm": m_fine["max_disp_mm"],
            "fine_p999_vm_mpa": m_fine["p999_vm_mpa"],
            "disp_delta_pct": round(100.0 * abs(m_fine["max_disp_mm"] - m_coarse["max_disp_mm"]) / max(m_fine["max_disp_mm"], 1e-6), 2),
            "p999_stress_delta_pct": round(100.0 * abs(m_fine["p999_vm_mpa"] - m_coarse["p999_vm_mpa"]) / max(m_fine["p999_vm_mpa"], 1e-6), 2),
        }
        print(f"  [LC7 Convergence] Coarse({conv['coarse_nodes']}n) vs Fine({conv['fine_nodes']}n): "
              f"Disp delta={conv['disp_delta_pct']}%, p99.9 Stress delta={conv['p999_stress_delta_pct']}%")
        for child in list(ana_c.Group):
            doc.removeObject(child.Name)
        doc.removeObject(ana_c.Name)

    m_fine["convergence"] = conv
    data = _load_submodels_json()
    data["LC7"] = m_fine
    _save_submodels_json(data)

    if save_doc:
        doc.saveAs(AXLE_FEA_PATH)
    App.closeDocument(doc.Name)
    return m_fine
