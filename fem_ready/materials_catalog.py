"""
Certified Engineering Material Catalog for Kret Pomiarowy V4 FEM-Ready Models.

Registers native FreeCAD 1.x/27.x Materials (.FCMat) in the User library
(User/Kret_V4_FEM/) AND mirrors them into fem_ready/materials/ so both:
  - Part::Feature.ShapeMaterial persists across save/reload in FreeCAD GUI
  - Fem::MaterialSolid embeds exact physical constants directly inside .FCStd XML
"""

import os
import shutil

LINEAR_ELASTIC_MODEL_UUID = "7b561d1d-fb9b-44f6-9da9-56a4f74d7536"

MATERIALS_CATALOG = {
    "S355J2H": {
        "file": "S355J2H_Structural_Steel.FCMat",
        "Name": "S355J2H Structural Steel (EN 10210)",
        "Description": "EN 10210-1 / EN 10025-2 structural steel (frame, mast, portals, gussets, skids, cup subframe, wheel adapters)",
        "StandardCode": "EN 10210-1 / EN 10025-2",
        "KindOfMaterial": "Structural steel",
        "YoungsModulus_MPa": 210000.0,
        "PoissonRatio": 0.30,
        "Density_kg_m3": 7850.0,
        "YieldStrength_MPa": 355.0,
        "UTS_MPa": 510.0,
        "Color": (0.24, 0.38, 0.52),
    },
    "Al5754_H22": {
        "file": "Al5754_H22_Aluminum.FCMat",
        "Name": "EN AW-5754-H22 Aluminum Alloy",
        "Description": "EN 485-2 H22 marine-grade aluminum sheet (battery cradle, rear IP65 tray, front IoT deck)",
        "StandardCode": "EN 485-2 (EN AW-5754-H22)",
        "KindOfMaterial": "Aluminum alloy",
        "YoungsModulus_MPa": 70000.0,
        "PoissonRatio": 0.33,
        "Density_kg_m3": 2670.0,
        "YieldStrength_MPa": 130.0,
        "UTS_MPa": 220.0,
        "Color": (0.74, 0.78, 0.82),
    },
    "Al7075_T6": {
        "file": "Al7075_T6_Aluminum.FCMat",
        "Name": "EN AW-7075-T6 Aerospace Aluminum",
        "Description": "AMS 4045 / EN 485-2 high-strength aluminum (Z-probe carriage, clamp collar, TR20x4 nut block, NA27 load cell)",
        "StandardCode": "AMS 4045 / EN AW-7075-T6",
        "KindOfMaterial": "Aluminum alloy",
        "YoungsModulus_MPa": 71700.0,
        "PoissonRatio": 0.33,
        "Density_kg_m3": 2810.0,
        "YieldStrength_MPa": 503.0,
        "UTS_MPa": 572.0,
        "Color": (0.62, 0.72, 0.84),
    },
    "Al6061_T6": {
        "file": "Al6061_T6_Aluminum.FCMat",
        "Name": "EN AW-6061-T6 Aluminum Alloy",
        "Description": "EN 573-3 structural aluminum (plunger drive tower, crosshead, measuring cup sled)",
        "StandardCode": "EN AW-6061-T6",
        "KindOfMaterial": "Aluminum alloy",
        "YoungsModulus_MPa": 68900.0,
        "PoissonRatio": 0.33,
        "Density_kg_m3": 2700.0,
        "YieldStrength_MPa": 276.0,
        "UTS_MPa": 310.0,
        "Color": (0.68, 0.74, 0.79),
    },
    "AISI304": {
        "file": "AISI304_Stainless_Steel.FCMat",
        "Name": "AISI 304 (1.4301) Stainless Steel",
        "Description": "EN 10088-2 austenitic stainless steel (60x40x2 soil probe tube, plunger rods, TR8x2/TR8x4 shafts)",
        "StandardCode": "EN 10088-2 (1.4301)",
        "KindOfMaterial": "Stainless steel",
        "YoungsModulus_MPa": 193000.0,
        "PoissonRatio": 0.29,
        "Density_kg_m3": 7900.0,
        "YieldStrength_MPa": 215.0,
        "UTS_MPa": 505.0,
        "Color": (0.82, 0.84, 0.87),
    },
    "Hardox450": {
        "file": "Hardox450_Wear_Steel.FCMat",
        "Name": "Hardox 450 Wear-Resistant Steel",
        "Description": "SSAB Hardox 450 (450 HBW) abrasion-resistant steel (replaceable beveled soil-cutting probe tip)",
        "StandardCode": "SSAB Hardox 450",
        "KindOfMaterial": "Wear-resistant steel",
        "YoungsModulus_MPa": 210000.0,
        "PoissonRatio": 0.30,
        "Density_kg_m3": 7850.0,
        "YieldStrength_MPa": 1200.0,
        "UTS_MPa": 1400.0,
        "Color": (0.76, 0.34, 0.16),
    },
    "C45_Steel": {
        "file": "C45_Shaft_Steel.FCMat",
        "Name": "C45 (1.0503) Medium-Carbon Steel",
        "Description": "EN ISO 683-1 normalized/Q&T shaft steel (Ø25mm drive axles, TR20x4 leadscrew, BK12/BF12 blocks, SM12 hubs)",
        "StandardCode": "EN ISO 683-1 (1.0503)",
        "KindOfMaterial": "Carbon steel",
        "YoungsModulus_MPa": 210000.0,
        "PoissonRatio": 0.30,
        "Density_kg_m3": 7850.0,
        "YieldStrength_MPa": 430.0,
        "UTS_MPa": 650.0,
        "Color": (0.56, 0.60, 0.65),
    },
    "Bearing_100Cr6": {
        "file": "100Cr6_Bearing_Steel.FCMat",
        "Name": "100Cr6 (1.3505) Hardened Bearing Steel",
        "Description": "ISO 683-17 bearing & linear guideway steel (TGR15R rails, TGH15CA blocks, MGN12H rail/blocks, UC205 inserts)",
        "StandardCode": "ISO 683-17 (1.3505)",
        "KindOfMaterial": "Bearing steel",
        "YoungsModulus_MPa": 210000.0,
        "PoissonRatio": 0.30,
        "Density_kg_m3": 7810.0,
        "YieldStrength_MPa": 550.0,
        "UTS_MPa": 900.0,
        "Color": (0.40, 0.44, 0.48),
    },
    "EN_GJL200": {
        "file": "EN_GJL200_Cast_Iron.FCMat",
        "Name": "EN-GJL-200 Grey Cast Iron",
        "Description": "EN 1561 grey cast iron (UCF205 flanged pillow-block bearing housings, KFL08 flange bearings)",
        "StandardCode": "EN 1561 (EN-GJL-200)",
        "KindOfMaterial": "Cast iron",
        "YoungsModulus_MPa": 110000.0,
        "PoissonRatio": 0.26,
        "Density_kg_m3": 7150.0,
        "YieldStrength_MPa": 200.0,
        "UTS_MPa": 200.0,
        "Color": (0.18, 0.44, 0.36),
    },
    "Bronze_RG7": {
        "file": "CuSn7Zn4Pb7_Bronze.FCMat",
        "Name": "CuSn7Zn4Pb7 (RG7) Bearing Bronze",
        "Description": "EN 1982 leaded tin bronze (TR20x4 & TR8x4 trapezoidal leadscrew nuts)",
        "StandardCode": "EN 1982 (CC493K / RG7)",
        "KindOfMaterial": "Bronze",
        "YoungsModulus_MPa": 100000.0,
        "PoissonRatio": 0.34,
        "Density_kg_m3": 8800.0,
        "YieldStrength_MPa": 140.0,
        "UTS_MPa": 270.0,
        "Color": (0.78, 0.54, 0.20),
    },
    "POM_C": {
        "file": "POM_C_Acetal.FCMat",
        "Name": "POM-C Acetal Copolymer",
        "Description": "ISO 29988 low-friction engineering polymer (soil ejector plunger head & wiper spacer)",
        "StandardCode": "ISO 29988 (POM-C)",
        "KindOfMaterial": "Thermoplastic",
        "YoungsModulus_MPa": 2800.0,
        "PoissonRatio": 0.35,
        "Density_kg_m3": 1410.0,
        "YieldStrength_MPa": 65.0,
        "UTS_MPa": 65.0,
        "Color": (0.90, 0.90, 0.86),
    },
    "ASA": {
        "file": "ASA_Thermoplastic.FCMat",
        "Name": "ASA Engineering Thermoplastic",
        "Description": "UV-resistant acrylonitrile styrene acrylate (measuring cup chamber & bottom dump flap)",
        "StandardCode": "ISO 19065 (ASA)",
        "KindOfMaterial": "Thermoplastic",
        "YoungsModulus_MPa": 2100.0,
        "PoissonRatio": 0.38,
        "Density_kg_m3": 1070.0,
        "YieldStrength_MPa": 42.0,
        "UTS_MPa": 47.0,
        "Color": (0.86, 0.38, 0.12),
    },
}


def make_fem_material_dict(mat_key):
    """Return FreeCAD FEM MaterialSolid dictionary (embedded directly inside .FCStd)."""
    m = MATERIALS_CATALOG[mat_key]
    return {
        "Name": m["Name"],
        "Description": m["Description"],
        "StandardCode": m["StandardCode"],
        "YoungsModulus": f"{m['YoungsModulus_MPa']:.1f} MPa",
        "PoissonRatio": f"{m['PoissonRatio']:.3f}",
        "Density": f"{m['Density_kg_m3']:.1f} kg/m^3",
        "YieldStrength": f"{m['YieldStrength_MPa']:.1f} MPa",
        "UltimateTensileStrength": f"{m['UTS_MPa']:.1f} MPa",
    }


def register_user_materials(local_cards_dir=None):
    """
    Create/update all certified Kret V4 material cards in FreeCAD's User Material Library
    and optionally mirror the generated .FCMat files into local_cards_dir.
    Returns dict: mat_key -> Materials.Material instance (with persistent UUID).
    """
    import Materials

    mm = Materials.MaterialManager()
    user_lib_dir = None
    for lib_name, lib_path, _icon in mm.MaterialLibraries:
        if lib_name == "User":
            user_lib_dir = lib_path
            break

    existing_by_stem = {}
    for uuid, mat in mm.Materials.items():
        if mat.LibraryName == "User" and "Kret_V4_FEM" in mat.Directory:
            existing_by_stem[mat.Name] = mat

    for key, spec in MATERIALS_CATALOG.items():
        stem = os.path.splitext(spec["file"])[0]
        m = existing_by_stem.get(stem)
        if m is None:
            m = Materials.Material()
        m.Name = stem
        m.Description = f"{spec['Name']} — {spec['Description']}"
        if not m.hasPhysicalModel(LINEAR_ELASTIC_MODEL_UUID):
            m.addPhysicalModel(LINEAR_ELASTIC_MODEL_UUID)
        e_mpa = spec["YoungsModulus_MPa"]
        nu = spec["PoissonRatio"]
        g_mpa = e_mpa / (2.0 * (1.0 + nu))
        m.setPhysicalValue("YoungsModulus", f"{e_mpa:.1f} MPa")
        m.setPhysicalValue("PoissonRatio", f"{nu:.3f}")
        m.setPhysicalValue("ShearModulus", f"{g_mpa:.1f} MPa")
        m.setPhysicalValue("Density", f"{spec['Density_kg_m3']:.1f} kg/m^3")
        m.setPhysicalValue("YieldStrength", f"{spec['YieldStrength_MPa']:.1f} MPa")
        m.setPhysicalValue("UltimateTensileStrength", f"{spec['UTS_MPa']:.1f} MPa")

        rel_path = f"Kret_V4_FEM/{spec['file']}"
        mm.save("User", m, rel_path, overwrite=True)

    mm.refresh()

    # Resolve saved Material objects with persistent UUIDs
    mat_objs = {}
    by_stem = {mat.Name: mat for mat in mm.Materials.values() if mat.LibraryName == "User"}
    for key, spec in MATERIALS_CATALOG.items():
        stem = os.path.splitext(spec["file"])[0]
        if stem not in by_stem:
            raise RuntimeError(f"Failed to register User material: {stem}")
        mat_objs[key] = by_stem[stem]

    # Mirror .FCMat cards into project directory for portability/version control
    if local_cards_dir and user_lib_dir:
        os.makedirs(local_cards_dir, exist_ok=True)
        src_dir = os.path.join(user_lib_dir, "Kret_V4_FEM")
        valid_files = {spec["file"] for spec in MATERIALS_CATALOG.values()}
        if os.path.isdir(src_dir):
            for fn in sorted(os.listdir(src_dir)):
                if fn in valid_files:
                    shutil.copy2(os.path.join(src_dir, fn), os.path.join(local_cards_dir, fn))

    return mat_objs
