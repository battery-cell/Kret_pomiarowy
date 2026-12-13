"""
Full Multi-Material Chassis Stress & Modal Simulation Runner for Kret Pomiarowy V4.

Ultra-fast multi-material setup:
  - Mat_Al5754 explicitly references ONLY the 3 small aluminum trays (Solid3, Solid4, Solid5) -> <1s
  - Mat_S355 uses References=[] (default remaining elements = Solid1 + Solid2) -> 0.0s, ZERO BRep hang!

Solves 5 engineering load cases on the conformal 2nd-order C3D10 mesh (S355J2H + EN AW-5754-H22):
  - LC1_SoilPlunge_1500N_RockHit : Max 1500 N soil plunge + 171 Nm ecc + 240 Nm rock snag + 1G payloads
  - LC2_OffRoad_3G_Bump_Slope    : 3.0G severe off-road vertical bump + 0.5G lateral side-slope
  - LC3_3Wheel_TorsionalTwist    : 3-wheel ditch crossing (RL unsupported) under 1.5G + torsional stiffness
  - LC4_BumperSkid_Impact_Stall  : 1500 N bumper + 1000 N skid rock strike + 4x 95 Nm peak stall torque
  - LC5_Modal_NaturalFrequencies : Modes 1-6 eigenfrequency & structural resonance audit
  + LC1_FineMesh_Convergence     : 134,925-node 2x-density mesh convergence audit!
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

MESH_BASE_FINE_PATH = os.path.join(FEA_DIR, "Kret_V4_Chassis_MeshBase.FCStd")
MESH_BASE_STD_PATH = os.path.join(FEA_DIR, "Kret_V4_Chassis_MeshStd.FCStd")
CHASSIS_FEA_PATH = os.path.join(FEA_DIR, "Kret_V4_Chassis_FEA.FCStd")
RESULTS_JSON_PATH = os.path.join(FEA_DIR, "results_chassis.json")
WORK_ROOT = os.path.join(FEA_DIR, "ccx_work_chassis")

G0 = 9.80665
PAYLOADS_KG = {
    "Battery_REPT54Ah_BMS": ("battery_floor", 10.94),
    "PowerBox_NEKU_IP65_Victron": ("rear_ip65_tray_top", 8.48),
    "IoT_Kradex_AirShield": ("front_iot_deck_top", 1.31),
    "Motors_4x_Magma1016WZ": ("motor_bolts_all", 13.00),
    "NEMA23_TopMotor": ("nema23_pedestal_top", 1.42),
    "ZMast_Rails_Screw_Probe": ("mast_backplate_front", 14.83),
    "Cup_XShuttle_7in1": ("cup_subframe_mount", 1.60),
}


def build_std_mesh_base():
    """Build crisp ~75k-node C3D10 base mesh (solves each LC in ~10-20s on 12 cores)."""
    fea_utils.configure_parallel_fem(12)
    for dn in list(App.listDocuments().keys()):
        if "Chassis_Std" in dn:
            App.closeDocument(dn)
    doc = App.newDocument("Kret_V4_Chassis_Std", hidden=True)
    model = geometry_builders.build_chassis_compsolid(doc)
    mesh_obj, stats = fea_utils.create_gmsh_mesh(
        doc, model["shape_obj"], name="Chassis_MasterMesh",
        lc_max=34.0, lc_min=7.5, order="2nd", curvature=6
    )
    print("Chassis Std C3D10 Mesh:", stats)
    doc.saveAs(MESH_BASE_STD_PATH)
    App.closeDocument(doc.Name)
    return stats


def _identify_solids_and_faces(doc):
    bf = doc.getObject("Chassis_CompSolid")
    s355_sols, al_sols = [], []
    for idx, sol in enumerate(bf.Shape.Solids, 1):
        bb = sol.BoundBox
        is_al = (
            bb.ZLength < 55.0 and bb.ZMin > 388.0 and bb.ZMax < 457.0
            and bb.XMax < 260.0 and bb.XMin > -280.0
            and not (bb.YMin < -480.0 and bb.ZMax > 460.0)
        )
        if is_al:
            al_sols.append(f"Solid{idx}")
        else:
            s355_sols.append(f"Solid{idx}")

    fmap = geometry_builders.classify_chassis_faces(bf.Shape)
    axes = {n: doc.getObject(n) for n in ("Dir_X", "Dir_Y", "Dir_Z", "Dir_SkidImpact", "Dir_PlungeRockY")}
    return bf, s355_sols, al_sols, fmap, axes


def _create_base_analysis(doc, name, bf, master_mesh, al_sols, analysis_type="static"):
    old = doc.getObject(name)
    if old is not None:
        for child in list(old.Group):
            doc.removeObject(child.Name)
        doc.removeObject(old.Name)

    ana = ObjectsFem.makeAnalysis(doc, name)
    ccx = ObjectsFem.makeSolverCalculiXCcxTools(doc, f"CCX_{name}")
    ccx.AnalysisType = analysis_type
    if analysis_type == "frequency":
        ccx.EigenmodesCount = 6
        ccx.EigenmodeLowLimit = 1.0
        ccx.EigenmodeHighLimit = 10000.0
    ana.addObject(ccx)

    # CRITICAL FAST PATTERN:
    #   Al 5754 explicitly references ONLY the 3 small trays -> <0.5s!
    #   S355J2H has References=[] (claims ALL remaining chassis elements -> 0.00s!)
    fea_utils.add_material(doc, ana, f"Mat_Al5754_{name}", "Al5754", bf, al_sols)
    fea_utils.add_material(doc, ana, f"Mat_S355J2H_{name}", "S355J2H", None, None)

    mcopy = doc.addObject("Fem::FemMeshObject", f"Mesh_{name}")
    mcopy.FemMesh = master_mesh.FemMesh
    if App.GuiUp and mcopy.ViewObject:
        mcopy.ViewObject.Visibility = False
    ana.addObject(mcopy)

    return ana, ccx, mcopy


def _add_lumped_payloads(doc, ana, prefix, bf, fmap, axes, g_vert=1.0, g_lat_x=0.0):
    for tag, (fkey, mass_kg) in PAYLOADS_KG.items():
        faces = fmap[fkey]
        if g_vert != 0.0:
            fz = mass_kg * G0 * abs(g_vert)
            fea_utils.add_force(doc, ana, f"{prefix}_Fz_{tag}", fz, bf, faces, axes["Dir_Z"], reversed_dir=(g_vert > 0))
        if g_lat_x != 0.0:
            fx = mass_kg * G0 * abs(g_lat_x)
            fea_utils.add_force(doc, ana, f"{prefix}_Fx_{tag}", fx, bf, faces, axes["Dir_X"], reversed_dir=(g_lat_x < 0))


def _compute_structural_mass_kg(bf, s355_sols, al_sols):
    sols = bf.Shape.Solids
    m_s355 = sum(sols[int(r.replace("Solid", "")) - 1].Volume for r in s355_sols) * 1e-9 * 7850.0
    m_al = sum(sols[int(r.replace("Solid", "")) - 1].Volume for r in al_sols) * 1e-9 * 2670.0
    return round(m_s355, 2), round(m_al, 2), round(m_s355 + m_al, 2)


def solve_single_case(case_id, use_fine_mesh=False):
    """Solve one load case (LC1..LC5 or LC1_Fine) cleanly, save FCStd & update results_chassis.json."""
    fea_utils.configure_parallel_fem(12)

    if use_fine_mesh:
        src_path = MESH_BASE_FINE_PATH
        save_path = None
    else:
        if not os.path.exists(MESH_BASE_STD_PATH):
            build_std_mesh_base()
        # Always open the fast 10 MB base mesh and save each load case to its own crisp file!
        src_path = MESH_BASE_STD_PATH
        save_path = os.path.join(FEA_DIR, f"Kret_V4_Chassis_{case_id}.FCStd")

    for dn in list(App.listDocuments().keys()):
        if "Chassis" in dn:
            App.closeDocument(dn)

    doc = App.openDocument(src_path)
    App.setActiveDocument(doc.Name)

    bf, s355_sols, al_sols, fmap, axes = _identify_solids_and_faces(doc)
    master_mesh = doc.getObject("Chassis_MasterMesh")
    m_s355, m_al, m_struct = _compute_structural_mass_kg(bf, s355_sols, al_sols)
    m_payloads = sum(v[1] for v in PAYLOADS_KG.values())
    m_sprung = m_struct + m_payloads

    all_res = {}
    if os.path.exists(RESULTS_JSON_PATH):
        with open(RESULTS_JSON_PATH, "r", encoding="utf-8") as f:
            all_res = json.load(f)

    if not use_fine_mesh:
        all_res["model_info"] = {
            "nodes": master_mesh.FemMesh.NodeCount,
            "volumes_c3d10": master_mesh.FemMesh.VolumeCount,
            "s355_mass_kg": m_s355,
            "al5754_mass_kg": m_al,
            "modeled_structural_mass_kg": m_struct,
            "lumped_payloads_kg": round(m_payloads, 2),
            "total_sprung_mass_kg": round(m_sprung, 2),
            "total_rover_mass_kg": 171.19,
        }

    applied_F = [0.0, 0.0, 0.0]

    if case_id in ("LC1", "LC1_Fine"):
        name = "LC1_SoilPlunge_1500N_RockHit" if not use_fine_mesh else "LC1_FineMesh_Convergence"
        ana, ccx, mcopy = _create_base_analysis(doc, name, bf, master_mesh, al_sols, "static")
        fea_utils.add_fixed(doc, ana, "LC1_Fixed_4Wheels_UCF205", bf, fmap["ucf_bolts_all"])
        fea_utils.add_self_weight(doc, ana, "LC1_Gravity_1G", g_factor=1.0, direction=(0, 0, -1))
        _add_lumped_payloads(doc, ana, "LC1", bf, fmap, axes, g_vert=1.0, g_lat_x=0.0)

        fea_utils.add_force(doc, ana, "LC1_BK12_PlungeThrust_1500N", 1500.0, bf, fmap["bk12_shim_front"], axes["Dir_Z"], reversed_dir=False)
        fea_utils.add_force(doc, ana, "LC1_UpperCarriage_PullY_2055N", 2055.0, bf, fmap["rail_pad_upper_front"], axes["Dir_Y"], reversed_dir=False)
        fea_utils.add_force(doc, ana, "LC1_LowerCarriage_PushY_2355N", 2355.0, bf, fmap["rail_pad_lower_front"], axes["Dir_Y"], reversed_dir=True)

        applied_F = [0.0, 2055.0 - 2355.0, 1500.0 - m_sprung * G0]
        title = "LC1: Peak Soil Sampling Plunge (1500 N Thrust + 300 N Rock Snag + 1G)"

    elif case_id == "LC2":
        name = "LC2_OffRoad_3G_Bump_Slope"
        ana, ccx, mcopy = _create_base_analysis(doc, name, bf, master_mesh, al_sols, "static")
        fea_utils.add_fixed(doc, ana, "LC2_Fixed_4Wheels_UCF205", bf, fmap["ucf_bolts_all"])
        fea_utils.add_self_weight(doc, ana, "LC2_Inertia_3G_Vert_05G_Lat", g_factor=1.0, direction=(0.5, 0.0, -3.0))
        _add_lumped_payloads(doc, ana, "LC2", bf, fmap, axes, g_vert=3.0, g_lat_x=0.5)

        applied_F = [0.5 * m_sprung * G0, 0.0, -3.0 * m_sprung * G0]
        title = "LC2: Severe Off-Road Bump (3.0G Vertical Shock + 0.5G Side-Slope)"

    elif case_id == "LC3":
        name = "LC3_3Wheel_TorsionalTwist"
        ana, ccx, mcopy = _create_base_analysis(doc, name, bf, master_mesh, al_sols, "static")
        fixed_3w = fmap["ucf_bolts_FR"] + fmap["ucf_bolts_FL"] + fmap["ucf_bolts_RR"]
        fea_utils.add_fixed(doc, ana, "LC3_Fixed_3Wheels_FR_FL_RR", bf, fixed_3w)
        fea_utils.add_self_weight(doc, ana, "LC3_Gravity_15G", g_factor=1.5, direction=(0, 0, -1))
        _add_lumped_payloads(doc, ana, "LC3", bf, fmap, axes, g_vert=1.5, g_lat_x=0.0)
        fea_utils.add_force(doc, ana, "LC3_RL_HangingWheel_135N", 134.6, bf, fmap["ucf_bolts_RL"], axes["Dir_Z"], reversed_dir=True)

        applied_F = [0.0, 0.0, -1.5 * m_sprung * G0 - 134.6]
        title = "LC3: 3-Wheel Torsional Ditch Crossing (RL Free, 1.5G Dynamic Twist)"

    elif case_id == "LC4":
        name = "LC4_BumperSkid_Impact_Stall"
        ana, ccx, mcopy = _create_base_analysis(doc, name, bf, master_mesh, al_sols, "static")
        fea_utils.add_fixed(doc, ana, "LC4_Fixed_4Wheels_UCF205", bf, fmap["ucf_bolts_all"])
        fea_utils.add_self_weight(doc, ana, "LC4_Gravity_1G", g_factor=1.0, direction=(0, 0, -1))
        _add_lumped_payloads(doc, ana, "LC4", bf, fmap, axes, g_vert=1.0, g_lat_x=0.0)

        fea_utils.add_force(doc, ana, "LC4_FrontBumper_Impact_1500N", 1500.0, bf, fmap["front_bumper_impact"], axes["Dir_Y"], reversed_dir=True)
        fea_utils.add_force(doc, ana, "LC4_FrontSkid_RockHit_1000N", 1000.0, bf, fmap["front_skid_ramp"], axes["Dir_SkidImpact"], reversed_dir=False)

        f_stall = 95.0 / 0.083
        for tag in ("FR", "FL", "RR", "RL"):
            fea_utils.add_force(doc, ana, f"LC4_Stall_{tag}_Hi", f_stall, bf, fmap[f"motor_bolts_{tag}_hi"], axes["Dir_Y"], reversed_dir=False)
            fea_utils.add_force(doc, ana, f"LC4_Stall_{tag}_Lo", f_stall, bf, fmap[f"motor_bolts_{tag}_lo"], axes["Dir_Y"], reversed_dir=True)

        applied_F = [0.0, -1500.0 - 819.15, 573.58 - m_sprung * G0]
        title = "LC4: Frontal Rock Strike (1500 N Bumper + 1000 N Skid) + 4x 95 Nm Peak Stall"

    elif case_id == "LC5":
        name = "LC5_Modal_NaturalFrequencies"
        ana, ccx, mcopy = _create_base_analysis(doc, name, bf, master_mesh, al_sols, "frequency")
        fea_utils.add_fixed(doc, ana, "LC5_Fixed_4Wheels_UCF205", bf, fmap["ucf_bolts_all"])
        title = "LC5: Structural Modal Analysis (Natural Frequencies, Modes 1-6)"
    else:
        raise ValueError(f"Unknown case_id: {case_id}")

    work_dir = os.path.join(WORK_ROOT, name)
    results, timing, reactions, inp_path = fea_utils.run_ccx_analysis(
        doc, ana, ccx, work_dir, add_rf_print=(case_id != "LC5")
    )

    if case_id != "LC5":
        res_obj = results[0]
        metrics = fea_utils.extract_static_metrics(res_obj, mcopy, inp_path, ["S355J2H", "Al5754"])
        metrics["title"] = title
        metrics["analysis_name"] = name
        metrics["timing"] = timing
        metrics["mesh_nodes"] = mcopy.FemMesh.NodeCount
        metrics["mesh_volumes"] = mcopy.FemMesh.VolumeCount
        cload_tot, per_cload = fea_utils.parse_inp_cload_totals(inp_path)
        metrics["actual_cload_N"] = cload_tot
        metrics["per_load_cload_N"] = per_cload
        # Compute exact self-weight force vector for this load case
        if case_id == "LC2":
            sw_F = [0.5 * m_struct * G0, 0.0, -3.0 * m_struct * G0]
        elif case_id == "LC3":
            sw_F = [0.0, 0.0, -1.5 * m_struct * G0]
        else:
            sw_F = [0.0, 0.0, -1.0 * m_struct * G0]
        net_actual_F = [cload_tot[i] + sw_F[i] for i in range(3)]
        metrics["applied_net_force_N"] = [round(v, 2) for v in net_actual_F]
        metrics["reactions"] = reactions

        if reactions:
            eq_err = math.sqrt(
                (net_actual_F[0] + reactions["Rx_N"])**2 +
                (net_actual_F[1] + reactions["Ry_N"])**2 +
                (net_actual_F[2] + reactions["Rz_N"])**2
            )
            f_mag = max(100.0, math.sqrt(sum(v**2 for v in net_actual_F)))
            metrics["equilibrium_error_pct"] = round(100.0 * eq_err / f_mag, 3)

        if case_id == "LC3":
            fm = mcopy.FemMesh
            nodes_dict = fm.Nodes
            rl_zs = []
            for nid, dv in zip(res_obj.NodeNumbers, res_obj.DisplacementVectors):
                p = nodes_dict[nid]
                if p.x < -275.0 and p.y < -300.0 and 140.0 < p.z < 220.0:
                    rl_zs.append(dv.z)
            dz_rl_mm = abs(sum(rl_zs) / len(rl_zs)) if rl_zs else metrics["max_disp_mm"]
            twist_deg = math.degrees(math.atan(dz_rl_mm / 650.0))
            twist_torque_nm = 699.0 * 0.325 + 134.6 * 0.325
            k_torsion_knm_deg = (twist_torque_nm / 1000.0) / max(twist_deg, 1e-6)
            metrics["torsional_audit"] = {
                "rl_pod_drop_mm": round(dz_rl_mm, 3),
                "chassis_twist_deg": round(twist_deg, 4),
                "applied_twist_torque_nm": round(twist_torque_nm, 1),
                "torsional_stiffness_knm_per_deg": round(k_torsion_knm_deg, 2),
            }

        all_res[case_id] = metrics
        print(f"\n[{case_id}] {title} — Timing: {timing}")
        print(f"  Max vM = {metrics['max_vm_mpa']} MPa (99.9% = {metrics['p999_vm_mpa']} MPa) @ {metrics['max_vm_xyz_mm']}")
        print(f"  Max Disp = {metrics['max_disp_mm']} mm @ {metrics['max_disp_xyz_mm']}")
        print(f"  Min Yield SF (peak / p99.9) = {metrics['min_sf_yield_peak']} / {metrics['min_sf_yield_p999']}")
        for mk, md in metrics["per_material"].items():
            print(f"    {mk:10s}: elems={md['element_count']:5d} | max={md['max_vm_mpa']:6.2f} MPa, "
                  f"p99.9={md['p999_vm_mpa']:6.2f} MPa, Yield={md['yield_mpa']:.0f} MPa -> "
                  f"SF(peak)={md['sf_yield_peak']:.2f}, SF(p99.9)={md['sf_yield_p999']:.2f}")
        if reactions:
            print(f"  Equilibrium: Applied={metrics['applied_net_force_N']} N | Reactions={reactions} | Err={metrics.get('equilibrium_error_pct')}%")
    else:
        modes = []
        mass_scale = math.sqrt(m_struct / m_sprung)
        for r in sorted(results, key=lambda o: getattr(o, "Eigenmode", 0)):
            f_hz = float(getattr(r, "EigenmodeFrequency", 0.0))
            modes.append({
                "mode": int(getattr(r, "Eigenmode", 0)),
                "freq_structural_hz": round(f_hz, 2),
                "freq_loaded_est_hz": round(f_hz * mass_scale, 2),
                "result_obj": r.Name,
            })
        all_res["LC5"] = {
            "title": title,
            "analysis_name": name,
            "timing": timing,
            "mass_loading_scale_factor": round(mass_scale, 3),
            "modes": modes,
        }
        print(f"\n[LC5] {title} — Timing: {timing}")
        for md in modes:
            print(f"  Mode {md['mode']}: {md['freq_structural_hz']:6.2f} Hz (bare) -> ~{md['freq_loaded_est_hz']:6.2f} Hz (loaded)")

    if save_path:
        doc.saveAs(save_path)
    with open(RESULTS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(all_res, f, indent=2)
    App.closeDocument(doc.Name)
    return all_res[case_id]
