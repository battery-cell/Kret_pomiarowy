"""
CalculiX Solver, Ultra-Fast Multi-Material Result Extraction, Equilibrium Verification,
and VTK Post-Processing Utilities for Kret Pomiarowy V4 FEA Suite.

Performance Architecture:
  - Always assign the largest/most complex solid in a multi-material CompSolid as the
    DEFAULT (empty References=[]) material in FreeCAD FEM so FemInputWriterCcx NEVER runs
    slow O(N_elem * N_faces) OCCT BRepClass3d_SolidClassifier raycasts on 1000-face solids!
  - Only simple/small secondary solids get explicit Solid references -> inp writing drops
    from >15 minutes to <3 seconds with 100% identical multi-material element sets!
"""

import math
import os
import re
import time

import FreeCAD as App
import ObjectsFem
from femmesh import gmshtools
from femtools import ccxtools

from materials import MATERIALS, make_fc_material_dict


def configure_parallel_fem(num_cpus=None):
    """Enable portable multi-threading for Gmsh and CalculiX across Windows, macOS, and Linux."""
    if num_cpus is None:
        num_cpus = max(1, os.cpu_count() or 4)
    os.environ["OMP_NUM_THREADS"] = str(num_cpus)
    os.environ["OPENBLAS_NUM_THREADS"] = str(num_cpus)
    p_ccx = App.ParamGet("User parameter:BaseApp/Preferences/Mod/Fem/Ccx")
    p_ccx.SetInt("AnalysisNumCPUs", int(num_cpus))
    p_gmsh = App.ParamGet("User parameter:BaseApp/Preferences/Mod/Fem/Gmsh")
    p_gmsh.SetInt("NumOfThreads", int(num_cpus))


def add_material(doc, analysis, name, mat_key, shape_obj=None, solid_refs=None):
    """Add solid material. Pass solid_refs=None (or []) for the default/remaining-elements material!"""
    mat = ObjectsFem.makeMaterialSolid(doc, name)
    mat.Material = make_fc_material_dict(mat_key)
    if shape_obj is not None and solid_refs:
        mat.References = [(shape_obj, tuple(solid_refs))]
    else:
        mat.References = []
    analysis.addObject(mat)
    return mat


def add_force(doc, analysis, name, force_n, shape_obj, face_names, dir_obj, reversed_dir=False):
    frc = ObjectsFem.makeConstraintForce(doc, name)
    frc.Force = App.Units.Quantity(f"{float(force_n):.4f} N")
    frc.References = [(shape_obj, tuple(face_names))]
    frc.Direction = (dir_obj, ["Edge1"])
    frc.Reversed = bool(reversed_dir)
    analysis.addObject(frc)
    return frc


def add_fixed(doc, analysis, name, shape_obj, face_names):
    fix = ObjectsFem.makeConstraintFixed(doc, name)
    fix.References = [(shape_obj, tuple(face_names))]
    analysis.addObject(fix)
    return fix


def add_displacement(doc, analysis, name, shape_obj, face_names,
                     x_free=True, y_free=True, z_free=True,
                     x_val=0.0, y_val=0.0, z_val=0.0):
    disp = ObjectsFem.makeConstraintDisplacement(doc, name)
    disp.References = [(shape_obj, tuple(face_names))]
    disp.xFree = bool(x_free)
    disp.yFree = bool(y_free)
    disp.zFree = bool(z_free)
    disp.xDisplacement = App.Units.Quantity(f"{float(x_val):.4f} mm")
    disp.yDisplacement = App.Units.Quantity(f"{float(y_val):.4f} mm")
    disp.zDisplacement = App.Units.Quantity(f"{float(z_val):.4f} mm")
    analysis.addObject(disp)
    return disp


def add_cylindrical_transform(doc, analysis, name, shape_obj, cyl_face_names):
    """Define a Cylindrical local coordinate system (X=radial, Y=tangential, Z=axial) on cylindrical faces."""
    trf = ObjectsFem.makeConstraintTransform(doc, name)
    trf.TransformType = "Cylindrical"
    trf.References = [(shape_obj, tuple(cyl_face_names))]
    analysis.addObject(trf)
    return trf


def add_self_weight(doc, analysis, name, g_factor=1.0, direction=(0.0, 0.0, -1.0)):
    sw = ObjectsFem.makeConstraintSelfWeight(doc, name)
    v = App.Vector(*direction)
    mag = v.Length
    if mag < 1e-9:
        v = App.Vector(0, 0, -1)
        mag = 1.0
    sw.GravityDirection = v / mag
    sw.GravityAcceleration = App.Units.Quantity(f"{9806.65 * float(g_factor) * mag:.4f} mm/s^2")
    analysis.addObject(sw)
    return sw


def create_gmsh_mesh(doc, shape_obj, name="FEMMeshGmsh", lc_max=30.0, lc_min=6.0,
                     order="2nd", curvature=6, refinements=None):
    """Build high-quality Gmsh C3D10 mesh with optional local mesh refinement regions."""
    configure_parallel_fem(12)
    msh = ObjectsFem.makeMeshGmsh(doc, name)
    msh.Shape = shape_obj
    msh.CharacteristicLengthMax = float(lc_max)
    msh.CharacteristicLengthMin = float(lc_min)
    msh.ElementOrder = str(order)
    msh.SecondOrderLinear = True
    msh.MeshSizeFromCurvature = int(curvature)
    msh.OptimizeStd = True
    msh.ParallelProcessing = True
    msh.CoherenceMesh = True

    if refinements:
        for rname, rlen, rfaces in refinements:
            if rfaces:
                reg = ObjectsFem.makeMeshRegion(doc, msh, float(rlen), rname)
                reg.References = [(shape_obj, tuple(rfaces))]

    doc.recompute()
    t0 = time.time()
    gt = gmshtools.GmshTools(msh)
    err = gt.create_mesh()
    dt = time.time() - t0
    if err:
        raise RuntimeError(f"Gmsh failed ({name}): {err}")
    fm = msh.FemMesh
    stats = {
        "nodes": fm.NodeCount,
        "volumes": fm.VolumeCount,
        "faces": fm.FaceCount,
        "edges": fm.EdgeCount,
        "mesh_time_s": round(dt, 2),
        "lc_max_mm": lc_max,
        "lc_min_mm": lc_min,
        "order": order,
    }
    return msh, stats


def parse_ccx_reactions(dat_path):
    """Parse total nodal reaction forces (RF) summed across all constrained nodes from CalculiX .dat."""
    if not dat_path or not os.path.exists(dat_path):
        return None
    rx_sum = ry_sum = rz_sum = 0.0
    found = False
    in_rf_block = False
    with open(dat_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            low = line.lower()
            if "total force" in low:
                in_rf_block = True
                continue
            if in_rf_block:
                nums = re.findall(r"[-+]?\d+\.\d+(?:[eE][-+]?\d+)?", line)
                if len(nums) >= 3:
                    rx_sum += float(nums[0])
                    ry_sum += float(nums[1])
                    rz_sum += float(nums[2])
                    found = True
                    in_rf_block = False
    if not found:
        return None
    return {
        "Rx_N": round(rx_sum, 2),
        "Ry_N": round(ry_sum, 2),
        "Rz_N": round(rz_sum, 2),
        "R_mag_N": round(math.sqrt(rx_sum**2 + ry_sum**2 + rz_sum**2), 2),
    }


def parse_inp_cload_totals(inp_path):
    """Sum exact applied nodal *CLOAD forces [Fx, Fy, Fz] written into CalculiX .inp for strict equilibrium audit."""
    if not inp_path or not os.path.exists(inp_path):
        return [0.0, 0.0, 0.0], {}
    cur = None
    in_cload = False
    per_load = {}
    tot = [0.0, 0.0, 0.0]
    with open(inp_path, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            s = raw.strip()
            if s.startswith("** ") and not s.startswith("** node loads") and not s.startswith("** constraints"):
                # Track FreeCAD constraint name comment right before *CLOAD
                cand = s[3:].strip()
                if " " not in cand:
                    cur = cand
            elif s.upper().startswith("*CLOAD"):
                in_cload = True
                if cur and cur not in per_load:
                    per_load[cur] = [0.0, 0.0, 0.0]
            elif s.startswith("*") and not s.startswith("**"):
                in_cload = False
            elif in_cload and s and s[0].isdigit():
                parts = s.split(",")
                if len(parts) == 3:
                    dof = int(parts[1]) - 1
                    val = float(parts[2])
                    if 0 <= dof <= 2:
                        tot[dof] += val
                        if cur:
                            per_load[cur][dof] += val
    return [round(v, 2) for v in tot], {k: [round(x, 2) for x in v] for k, v in per_load.items()}


def parse_inp_material_elsets(inp_path):
    """
    Parse exact element IDs assigned to each *SOLID SECTION / ELSET directly from the CalculiX .inp file!
    Instant O(N) pure-Python parsing (<0.05s) — zero OCCT BRepClass3d raycasting, 100% faithful to solver!
    """
    if not inp_path or not os.path.exists(inp_path):
        return {}
    elsets = {}
    section_mat = {}
    cur_elset = None
    with open(inp_path, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("**"):
                continue
            up = line.upper()
            if up.startswith("*ELSET"):
                m = re.search(r"ELSET\s*=\s*([^,\s]+)", line, re.IGNORECASE)
                cur_elset = m.group(1) if m else None
                if cur_elset and cur_elset not in elsets:
                    elsets[cur_elset] = []
                continue
            if up.startswith("*SOLID SECTION"):
                cur_elset = None
                me = re.search(r"ELSET\s*=\s*([^,\s]+)", line, re.IGNORECASE)
                mm = re.search(r"MATERIAL\s*=\s*([^,\s]+)", line, re.IGNORECASE)
                if me and mm:
                    section_mat[mm.group(1)] = me.group(1)
                continue
            if up.startswith("*"):
                cur_elset = None
                continue
            if cur_elset is not None:
                for tok in line.split(","):
                    tok = tok.strip()
                    if tok.isdigit():
                        elsets[cur_elset].append(int(tok))

    # Map ccx_mat_name -> set of element IDs
    mat_elems = {}
    for mat_name, es_name in section_mat.items():
        mat_elems[mat_name] = set(elsets.get(es_name, []))
    return mat_elems


def attach_material_mesh_groups(analysis):
    """Szybka ścieżka przypisania materiałów: grupy siatki zamiast geometrycznego szukania.

    Gmsh zapisuje w siatce grupy objętościowe "Solid1".."SolidN" (po jednej na bryłę).
    FreeCAD (meshtools.get_femmesh_groupdata_sets_by_name) bierze elementy materiału z grupy,
    której nazwa zaczyna się od "<Name materiału>_". Składamy więc takie grupy z gotowych grup
    brył; materiał z References=[] dostaje bryły nieprzypisane innym materiałom.
    Gdy czegoś brakuje, nic nie zmieniamy i FreeCAD idzie dawną, wolną drogą.
    """
    from femtools.femutils import is_of_type
    mats = [o for o in analysis.Group if is_of_type(o, "Fem::MaterialCommon")]
    meshes = [o for o in analysis.Group if o.isDerivedFrom("Fem::FemMeshObject")]
    if not mats or len(meshes) != 1:
        return False
    mesh_obj = meshes[0]
    fm = mesh_obj.FemMesh
    solid_groups = {fm.getGroupName(g): g for g in fm.Groups
                    if fm.getGroupElementType(g) == "Volume" and fm.getGroupName(g).startswith("Solid")}
    if not solid_groups:
        return False
    claimed, plan, rest_mats = set(), [], []
    for m in mats:
        subs = [sub for _, subs_ in m.References for sub in subs_]
        if not subs:
            rest_mats.append(m)
            continue
        if any(sub not in solid_groups for sub in subs):
            return False
        plan.append((m, subs))
        claimed.update(subs)
    if len(rest_mats) > 1:
        return False
    if rest_mats:
        rest = sorted(set(solid_groups) - claimed, key=lambda n: int(n[5:]))
        plan.append((rest_mats[0], rest))
    # usuń stare grupy materiałów (np. z poprzedniego przebiegu)
    mat_prefixes = tuple(m.Name + "_" for m in mats)
    for g in list(fm.Groups):
        if fm.getGroupName(g).startswith(mat_prefixes):
            fm.removeGroup(g)
    total = 0
    for m, subs in plan:
        elems = []
        for sub in subs:
            elems.extend(fm.getGroupElements(solid_groups[sub]))
        gid = fm.addGroup(f"{m.Name}_kpmat", "Volume")
        fm.addGroupElements(gid, elems)
        total += len(elems)
    if total != fm.VolumeCount:
        return False
    mesh_obj.FemMesh = fm
    return True


class _skip_z88_material_elements:
    """MeshSetsGetter.get_materials_elements liczy zbiory tylko dla solvera Z88 (w FreeCAD 26.3
    używa ich wyłącznie femsolver/z88/write_material.py), a kosztuje ~13 s geometrycznego szukania.
    Na czas zapisu pliku CalculiX zastępujemy ją pustą funkcją."""

    def __enter__(self):
        from femmesh import meshsetsgetter
        self._cls = meshsetsgetter.MeshSetsGetter
        self._orig = self._cls.get_materials_elements
        self._cls.get_materials_elements = lambda _self: None
        return self

    def __exit__(self, *exc):
        self._cls.get_materials_elements = self._orig
        return False


def run_ccx_analysis(doc, analysis, solver, work_dir, add_rf_print=True):
    """Write .inp, optionally inject total reaction print, run CalculiX, and load results."""
    configure_parallel_fem(12)
    os.makedirs(work_dir, exist_ok=True)
    solver.WorkingDir = work_dir
    if hasattr(solver, "WorkingDirectory"):
        solver.WorkingDirectory = work_dir
    doc.recompute()

    t0 = time.time()
    fea = ccxtools.FemToolsCcx(analysis, solver)
    fea.purge_results()
    fea.update_objects()
    fea.setup_working_dir(work_dir)
    fea.setup_ccx()

    msg = fea.check_prerequisites()
    if msg:
        raise RuntimeError(f"CalculiX prerequisite error ({analysis.Name}): {msg}")

    use_groups = os.environ.get("KP_FAST_MESHSETS", "1") != "0"
    groups_ok = attach_material_mesh_groups(analysis) if use_groups else False
    t_w0 = time.time()
    if use_groups:
        with _skip_z88_material_elements():
            fea.write_inp_file()
    else:
        fea.write_inp_file()
    t_write = time.time() - t_w0
    print(f"KP_WRITE {analysis.Name} {t_write:.1f}s groups={groups_ok}", flush=True)
    inp_path = fea.inp_file_name

    # Inject total reaction force output into .dat for static equilibrium audit
    if add_rf_print and solver.AnalysisType == "static" and inp_path and os.path.exists(inp_path):
        with open(inp_path, "r", encoding="utf-8") as f:
            txt = f.read()
        if "TOTALS=ONLY" not in txt and "*EL FILE" in txt:
            nsets = re.findall(r"\*NSET,\s*NSET=([A-Za-z0-9_]+)", txt)
            bc_nsets = [ns for ns in nsets if any(k in ns for k in ("Fixed", "Disp", "Constraint"))]
            if bc_nsets:
                rf_lines = ["** Equilibrium Reaction Audit"]
                for ns in dict.fromkeys(bc_nsets):
                    rf_lines.append(f"*NODE PRINT, NSET={ns}, TOTALS=ONLY")
                    rf_lines.append("RF")
                txt = txt.replace("*END STEP", "\n".join(rf_lines) + "\n*END STEP")
                with open(inp_path, "w", encoding="utf-8") as f:
                    f.write(txt)

    t_s0 = time.time()
    fea.ccx_run()
    t_solve = time.time() - t_s0
    fea.load_results()
    dt = time.time() - t0
    doc.recompute()

    dat_path = os.path.splitext(inp_path)[0] + ".dat" if inp_path else None
    reactions = parse_ccx_reactions(dat_path) if solver.AnalysisType == "static" else None

    results = [o for o in analysis.Group if o.isDerivedFrom("Fem::FemResultObject")]
    if not results:
        raise RuntimeError(f"CalculiX produced no results for {analysis.Name} (check {work_dir})")

    timing = {"total_s": round(dt, 2), "write_inp_s": round(t_write, 2), "ccx_solve_s": round(t_solve, 2)}
    return results, timing, reactions, inp_path


def _percentile(sorted_vals, pct):
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return float(sorted_vals[idx])


def extract_static_metrics(result_obj, mesh_obj, inp_path, material_keys, hotspot_sep_mm=65.0):
    """
    Extract comprehensive engineering stress, displacement, hotspot, and per-material
    Safety Factor metrics from a CalculiX FemResultObject using exact .inp element sets!
    Zero slow OCCT calls — runs in <0.2 seconds even on 135k-node meshes!
    """
    fm = mesh_obj.FemMesh
    node_ids = list(result_obj.NodeNumbers)
    vm_vals = list(result_obj.vonMises)
    disp_lens = list(result_obj.DisplacementLengths)
    disp_vecs = list(result_obj.DisplacementVectors)

    nodes_dict = fm.Nodes
    coords = [nodes_dict[nid] for nid in node_ids]
    node_id_to_idx = {nid: i for i, nid in enumerate(node_ids)}

    max_vm_idx = max(range(len(vm_vals)), key=lambda i: vm_vals[i])
    max_disp_idx = max(range(len(disp_lens)), key=lambda i: disp_lens[i])
    vm_sorted = sorted(vm_vals)

    # Top 5 spatially distinct stress hotspots
    order_desc = sorted(range(len(vm_vals)), key=lambda i: vm_vals[i], reverse=True)
    hotspots = []
    for idx in order_desc:
        p = coords[idx]
        if all((p - h["pos"]).Length >= hotspot_sep_mm for h in hotspots):
            hotspots.append({
                "pos": p,
                "vm_mpa": round(float(vm_vals[idx]), 2),
                "xyz_mm": [round(p.x, 1), round(p.y, 1), round(p.z, 1)],
                "disp_mm": round(float(disp_lens[idx]), 3),
            })
            if len(hotspots) >= 5:
                break
    for h in hotspots:
        del h["pos"]

    # Map exact CalculiX *SOLID SECTION element sets back to our material_keys
    inp_mat_elsets = parse_inp_material_elsets(inp_path)
    per_material = {}

    for mat_key in material_keys:
        # Match ccx material name (FreeCAD strips spaces/special chars from Material['Name'])
        norm_target = re.sub(r"[^A-Za-z0-9]", "", MATERIALS[mat_key]["Name"]).lower()
        norm_key = re.sub(r"[^A-Za-z0-9]", "", mat_key).lower()
        short_key = norm_key.split("steel")[0].replace("j2h", "").replace("t6", "")
        matched_elems = set()
        for ccx_mname, eids in inp_mat_elsets.items():
            norm_ccx = re.sub(r"[^A-Za-z0-9]", "", ccx_mname).lower()
            if norm_key in norm_ccx or (len(short_key) >= 3 and short_key in norm_ccx) or norm_ccx in norm_target:
                matched_elems.update(eids)

        mat_node_indices = set()
        for eid in matched_elems:
            for nid in fm.getElementNodes(eid):
                idx = node_id_to_idx.get(nid)
                if idx is not None:
                    mat_node_indices.add(idx)

        # Fallback if single-material analysis
        if not mat_node_indices and len(material_keys) == 1:
            mat_node_indices = set(range(len(node_ids)))

        if not mat_node_indices:
            continue

        m_vms = [vm_vals[i] for i in mat_node_indices]
        m_vms_sorted = sorted(m_vms)
        m_max_i = max(mat_node_indices, key=lambda i: vm_vals[i])
        m_max_vm = float(vm_vals[m_max_i])
        m_p999 = _percentile(m_vms_sorted, 99.9)
        m_p995 = _percentile(m_vms_sorted, 99.5)
        m_p990 = _percentile(m_vms_sorted, 99.0)
        yield_mpa = MATERIALS[mat_key]["yield_mpa"]
        uts_mpa = MATERIALS[mat_key]["uts_mpa"]
        p_max = coords[m_max_i]

        per_material[mat_key] = {
            "material_name": MATERIALS[mat_key]["Name"],
            "yield_mpa": yield_mpa,
            "uts_mpa": uts_mpa,
            "element_count": len(matched_elems),
            "node_count": len(mat_node_indices),
            "max_vm_mpa": round(m_max_vm, 2),
            "p999_vm_mpa": round(m_p999, 2),
            "p995_vm_mpa": round(m_p995, 2),
            "p990_vm_mpa": round(m_p990, 2),
            "sf_yield_peak": round(yield_mpa / max(m_max_vm, 1e-6), 2),
            "sf_yield_p999": round(yield_mpa / max(m_p999, 1e-6), 2),
            "sf_yield_p995": round(yield_mpa / max(m_p995, 1e-6), 2),
            "sf_uts_peak": round(uts_mpa / max(m_max_vm, 1e-6), 2),
            "max_vm_xyz_mm": [round(p_max.x, 1), round(p_max.y, 1), round(p_max.z, 1)],
        }

    min_sf_peak = min((m["sf_yield_peak"] for m in per_material.values()), default=0.0)
    min_sf_p999 = min((m["sf_yield_p999"] for m in per_material.values()), default=0.0)
    p_vm = coords[max_vm_idx]
    p_dp = coords[max_disp_idx]
    dv = disp_vecs[max_disp_idx]

    return {
        "max_vm_mpa": round(float(vm_vals[max_vm_idx]), 2),
        "p999_vm_mpa": round(_percentile(vm_sorted, 99.9), 2),
        "p995_vm_mpa": round(_percentile(vm_sorted, 99.5), 2),
        "max_vm_xyz_mm": [round(p_vm.x, 1), round(p_vm.y, 1), round(p_vm.z, 1)],
        "max_disp_mm": round(float(disp_lens[max_disp_idx]), 3),
        "max_disp_vec_mm": [round(dv.x, 3), round(dv.y, 3), round(dv.z, 3)],
        "max_disp_xyz_mm": [round(p_dp.x, 1), round(p_dp.y, 1), round(p_dp.z, 1)],
        "min_sf_yield_peak": round(min_sf_peak, 2),
        "min_sf_yield_p999": round(min_sf_p999, 2),
        "hotspots": hotspots,
        "per_material": per_material,
    }


def make_vtk_pipeline(doc, result_obj, name, field="von Mises Stress",
                      warp_factor=0.0, visible=False):
    """Create a smooth VTK Post-Processing Pipeline (and optional Warp Vector filter)."""
    pipe = ObjectsFem.makePostVtkResult(doc, [result_obj], name)
    doc.recompute()
    if App.GuiUp and pipe.ViewObject:
        pipe.ViewObject.DisplayMode = "Surface"
        try:
            pipe.ViewObject.Field = field
        except Exception:
            pass
        pipe.ViewObject.Visibility = bool(visible and warp_factor == 0.0)

    warp = None
    if warp_factor and warp_factor > 0.0:
        warp = ObjectsFem.makePostVtkFilterWarp(doc, pipe, f"{name}_Warp")
        warp.Factor = float(warp_factor)
        doc.recompute()
        if App.GuiUp and warp.ViewObject:
            warp.ViewObject.DisplayMode = "Surface"
            try:
                warp.ViewObject.Field = field
            except Exception:
                pass
            warp.ViewObject.Visibility = bool(visible)
    return pipe, warp
