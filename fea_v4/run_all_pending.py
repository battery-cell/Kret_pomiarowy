"""
Idempotent Master Runner for Kret Pomiarowy V4 Full Stress Simulation Suite.
Can run individual phases cleanly inside FreeCAD MCP without timeouts.
"""

import os
import sys
import json
import importlib

FEA_DIR = os.path.dirname(os.path.abspath(__file__))
if FEA_DIR not in sys.path:
    sys.path.insert(0, FEA_DIR)

import geometry_builders
import fea_utils
import run_chassis_fea
import run_submodels_fea


def reload_all():
    for m in (geometry_builders, fea_utils, run_chassis_fea, run_submodels_fea):
        importlib.reload(m)


def run_chassis_case(case_id, use_fine_mesh=False):
    reload_all()
    return run_chassis_fea.solve_single_case(case_id, use_fine_mesh=use_fine_mesh)


def run_zprobe():
    reload_all()
    return run_submodels_fea.run_zprobe_fea(lc_max=10.0, lc_min=2.5, save_doc=True, run_convergence=True)


def run_axle():
    reload_all()
    return run_submodels_fea.run_axle_fea(lc_max=5.5, lc_min=1.5, save_doc=True, run_convergence=True)


def print_summary():
    for label, path in [
        ("CHASSIS", run_chassis_fea.RESULTS_JSON_PATH),
        ("SUBMODELS", run_submodels_fea.SUBMODELS_JSON_PATH),
    ]:
        print(f"\n=== {label} RESULTS ({path}) ===")
        if not os.path.exists(path):
            print("  (not yet generated)")
            continue
        with open(path) as f:
            data = json.load(f)
        for k, v in data.items():
            if k == "model_info":
                print(f"  Mesh: {v['nodes']} nodes, {v['volumes_c3d10']} C3D10 vols | Sprung={v['total_sprung_mass_kg']} kg")
            elif k == "LC5":
                freqs = [f"M{m['mode']}={m['freq_structural_hz']}Hz (~{m['freq_loaded_est_hz']}Hz loaded)" for m in v["modes"]]
                print(f"  LC5 Modal: " + ", ".join(freqs))
            else:
                print(f"  {k:8s}: max_vM={v['max_vm_mpa']:6.2f} MPa (p99.9={v['p999_vm_mpa']:6.2f}) | "
                      f"disp={v['max_disp_mm']:5.3f} mm | minSF={v['min_sf_yield_peak']:5.2f} "
                      f"(p99.9 SF={v['min_sf_yield_p999']:5.2f})")
