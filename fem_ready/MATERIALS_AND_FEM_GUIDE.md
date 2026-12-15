# Kret Pomiarowy V4 — FEM-Ready Models & Engineering Materials Guide

All models in `fem_ready/` are generated directly from the verified parametric CAD (`cad_v4/`) without modifying `Kret_Pomiarowy_V4_WorkingAssembly.FCStd`. Every body is a **valid, watertight single solid** with its certified engineering material assigned, all cosmetic mesh-blocking details defeatured (1,188 cosmetic leadscrew thread rings simplified to pitch-diameter shafts; 164 accordion bellows folds, electronics PCBs, and rubber tire lugs excluded), and all mechanical slip clearances closed cleanly for conformal FEM meshing.

---

## 1. Directory Layout

```text
fem_ready/
├── fcstd/                          # 12 ready-to-load FreeCAD FEM documents (.FCStd)
│   ├── 00_Full_Assembled_Structural.FCStd
│   ├── 01_Chassis_Ladder_Frame_S355.FCStd
│   └── ... (02 through 11)
├── step/                           # 12 clean multi-body AP214 STEP files (.step)
│   ├── 00_Full_Assembled_Structural.step
│   ├── 01_Chassis_Ladder_Frame_S355.step
│   └── ... (02 through 11)
├── materials/                      # 12 certified FreeCAD .FCMat cards (also installed in User/Kret_V4_FEM/)
├── build_fem_ready_models.py       # Reproducible generator script
├── materials_catalog.py            # Material definitions & User library registrar
├── fem_models_manifest.json        # Machine-readable audit of all bodies, masses & Gmsh stats
└── MATERIALS_AND_FEM_GUIDE.md      # This guide
```

---

## 2. Certified Engineering Materials Table

All 12 materials are installed in FreeCAD's **User Material Library** (`User/Kret_V4_FEM/*.FCMat`), assigned persistently to every `Part::Feature.ShapeMaterial`, and embedded inside each document's `FEM_Analysis` (`Fem::MaterialSolid`). When importing `.step` files into external FEM software (PrePoMax, Ansys, SimScale, Abaqus, SolidWorks Simulation), assign materials by body name suffix using the table below:

| Material Key / Suffix | Standard | Young's Modulus $E$ [MPa] | Poisson's Ratio $\nu$ | Density $\rho$ [kg/m³] | Yield $S_y$ [MPa] | UTS $S_u$ [MPa] | Assigned Components |
|---|---|---:|---:|---:|---:|---:|---|
| **`S355J2H`** (`_S355`) | EN 10210-1 / EN 10025-2 | 210,000 | 0.30 | 7,850 | 355 | 510 | 50×50×3 chassis ladder frame, 40×40×2 mast truss, 6 mm mast backplate & gussets, 8 mm/6 mm portal pods & transverse arches, 4 mm skid plates, 6 mm cup subframe, E-STOP arch, Ø150×8 mm SM12 wheel adapters |
| **`Al5754_H22`** (`_Al5754`) | EN 485-2 (H22) | 70,000 | 0.33 | 2,670 | 130 | 220 | Recessed 5 mm battery cradle, cantilevered rear IP65 tray, front IoT/sensor deck |
| **`Al7075_T6`** (`_Al7075`) | AMS 4045 / EN 485-2 | 71,700 | 0.33 | 2,810 | 503 | 572 | Z-axis probe carriage plate, probe clamp collar, TR20×4 nut housing block, NA27 5 kg load cell body |
| **`Al6061_T6`** (`_Al6061`) | EN AW-6061-T6 | 68,900 | 0.33 | 2,700 | 276 | 310 | Coaxial plunger drive tower, plunger crosshead, measuring cup linear sled |
| **`AISI304`** (`_AISI304`) | EN 10088-2 (1.4301) | 193,000 | 0.29 | 7,900 | 215 | 505 | 60×40×2 soil core probe tube, plunger guide rods, plunger push rods, TR8×2 leadscrew shaft |
| **`Hardox450`** (`_Hardox450`) | SSAB Hardox 450 | 210,000 | 0.30 | 7,850 | 1,200 | 1,400 | Replaceable beveled soil-cutting probe tip |
| **`C45_Steel`** (`_C45`) | EN ISO 683-1 (1.0503) | 210,000 | 0.30 | 7,850 | 430 | 650 | Ø25 mm wheel drive axles (with DIN 6885 keyways), TR20×4 leadscrew shaft, BK12 & BF12 bearing blocks |
| **`Bearing_100Cr6`** (`_100Cr6`) | ISO 683-17 (1.3505) | 210,000 | 0.30 | 7,810 | 550 | 900 | TGR15R linear rails, TGH15CA linear blocks, MGN12H rail & blocks, UC205 bearing bushings |
| **`EN_GJL200`** (`_GJL200`) | EN 1561 | 110,000 | 0.26 | 7,150 | 200 | 200 | 8× UCF205 flanged pillow-block housings, 2× KFL08 flange bearings |
| **`Bronze_RG7`** (`_Bronze`) | EN 1982 (CuSn7Zn4Pb7) | 100,000 | 0.34 | 8,800 | 140 | 270 | TR20×4 flanged trapezoidal bronze leadscrew nut |
| **`POM_C`** (`_POM_C`) | ISO 29988 | 2,800 | 0.35 | 1,410 | 65 | 65 | Soil ejector plunger head & brush-wiper spacer |
| **`ASA`** (`_ASA`) | ISO 19065 | 2,100 | 0.38 | 1,070 | 42 | 47 | Measuring cup chamber & bottom dump flap |

---

## 3. FEM-Ready Model Catalog (Full Assembly + 11 Modular Sub-Models)

Every model below has been verified for:
- **100% valid BRep geometry** (zero invalid faces/solids, verified on both `.FCStd` and re-imported `.step`)
- **Single connected structural graph** (zero floating/unconstrained parts)
- **Conformal multi-material `CompSolid`** (shared mesh nodes across material interfaces)
- **Verified 2nd-order C3D10 Gmsh tetrahedral mesh** pre-loaded in `FEM_Analysis`

| ID & Model Name | Bodies | CompSolid Solids | Mass [kg] | Gmsh C3D10 Mesh (Nodes / Tets) | STEP Size | FCStd Size | Materials Included |
|---|---:|---:|---:|---:|---:|---:|---|
| **`00_Full_Assembled_Structural`** *(Full Robot)* | 69 | 58 | 118.12 | 243,747 / 124,806 | 3,667 KB | 11.52 MB | All 12 materials |
| **`01_Chassis_Ladder_Frame_S355`** | 1 | 1 | 20.34 | 50,874 / 25,507 | 141 KB | 2.07 MB | S355J2H |
| **`02_Mast_Gantry_Truss_S355`** | 6 | 6 | 24.82 | 61,094 / 31,692 | 446 KB | 2.64 MB | S355J2H, 100Cr6, C45 |
| **`03_Portal_Axle_Unit_Front_S355`** | 8 | 8 | 20.47 | 54,266 / 26,858 | 677 KB | 2.52 MB | S355J2H, EN-GJL-200 |
| **`04_Battery_Cradle_Al5754`** | 1 | 1 | 1.21 | 17,000 / 8,241 | 69 KB | 0.69 MB | Al 5754-H22 |
| **`05_Rear_IP65_Tray_and_EStop_Arch`** | 4 | 4 | 2.98 | 16,592 / 8,027 | 75 KB | 0.68 MB | Al 5754-H22, S355J2H |
| **`06_Front_IoT_Deck_Al5754`** | 1 | 1 | 1.27 | 17,951 / 8,704 | 17 KB | 0.80 MB | Al 5754-H22 |
| **`07_Chassis_Full_Welded_Structure`** | 16 | 5 | 84.35 | 134,478 / 65,451 | 1,614 KB | 6.21 MB | S355J2H, Al 5754-H22 |
| **`08_Z_Carriage_and_Soil_Probe`** | 8 | 8 | 5.66 | 70,558 / 38,672 | 595 KB | 3.27 MB | Al 7075-T6, 100Cr6, Bronze, AISI 304, Hardox 450 |
| **`09_Drive_Axle_Hub_Adapter_FR`** | 2 | 2 | 3.16 | 10,944 / 5,808 | 40 KB | 0.53 MB | C45, S355J2H |
| **`10_Plunger_Drive_Assembly`** | 9 | 9 | 1.20 | 98,406 / 49,405 | 186 KB | 4.86 MB | Al 6061-T6, AISI 304, EN-GJL-200, POM-C |
| **`11_Measuring_Cup_Shuttle_Assembly`** | 8 | 8 | 3.44 | 50,874 / 27,442 | 445 KB | 2.25 MB | S355J2H, 100Cr6, Al 6061-T6, Al 7075-T6, ASA |

---

## 4. Recommended Boundary Conditions & Force Loads per Model

Each `.FCStd` already has `SolverCcxTools`, all `Fem::MaterialSolid` objects, `Gravity_1g_NegZ` (1g self-weight), and a verified `FEMMeshGmsh` inside `FEM_Analysis`. You only need to add your **Fixed/Displacement Constraints** and **Force/Pressure Loads** onto the visible `CompSolid` (or `FEM_Solid`) faces:

1. **`00_Full_Assembled_Structural`** — Global full-robot load tests:
   - *Fix*: The 4 outer wheel adapter mounting faces (`|X| = 444 mm`, Ø150 mm discs) — or 3 of 4 for ditch torsional twist.
   - *Loads*: Upward `+Z` soil plunge resistance (1,500 N) + lateral rock hit (300 N) on Hardox cutting tip; payload vertical forces on battery cradle (~110 N), rear IP65 tray (~85 N), front IoT deck (~15 N); front bumper impact (1,500 N `-Y`).
2. **`01_Chassis_Ladder_Frame_S355`** — Frame stiffness & front impact:
   - *Fix*: The 4 bottom portal-pad weld footprints on the underside of the 50×50×3 side rails (`Z = 400 mm`).
   - *Loads*: Front bumper rock impact (1,500 N `-Y`), mast base reaction moment/force at `Y = -115 mm`.
3. **`02_Mast_Gantry_Truss_S355`** — Z-mast bending & axial plunge:
   - *Fix*: Bottom miter ends of the 2 mast uprights and 4 diagonal outriggers (`Z = 450 mm`) + bottom edge of 6 mm backplate.
   - *Loads*: Carriage moment couple on TGR15R rails (`±Y` opposing forces at upper/lower block positions) + upward `+Z` thrust (1,500 N) on BK12 block / top pedestal.
4. **`03_Portal_Axle_Unit_Front_S355`** — Portal drop-pod bending & skid-plate rock impact:
   - *Fix*: Top flanges of FR & FL portal pods (`Z = 400 mm`) + top edge of transverse arch.
   - *Loads*: Vertical wheel load (750–1,500 N `+Z`) + lateral cornering load inside UCF205 bores; oblique rock strike (1,000 N `-Y/+Z`) on the 35° front skid ramp; motor stall reaction couple on inner motor bulkheads (`|X| = 176 mm`).
5. **`04_Battery_Cradle_Al5754`** — Battery shock & fatigue:
   - *Fix*: Top mounting flanges resting on chassis crossmembers (`Z = 432–437 mm`).
   - *Loads*: 110 N (1G) to 330 N (3G bump) downward `-Z` on the inner battery floor (`Z = 395 mm`).
6. **`05_Rear_IP65_Tray_and_EStop_Arch`** — Cantilever tray & grab-bar impact:
   - *Fix*: Front weld/bolt faces of the 2 S355 under-gussets & forward tray overlap on rear chassis crossmember.
   - *Loads*: 85 N (1G) to 255 N (3G) `-Z` on IP65 tray top (`Z = 455 mm`); 500 N tip-over/grab force on top E-STOP bar.
7. **`06_Front_IoT_Deck_Al5754`** — Front deck payload & sensor mount:
   - *Fix*: Outer perimeter bolt zones overlapping chassis side/front rails (`Z = 450 mm`).
   - *Loads*: 15–50 N `-Z` on Kradex IP67 enclosure footprint.
8. **`07_Chassis_Full_Welded_Structure`** — Complete global chassis FEA *(fastest full-chassis solver — only 2 materials, writes CalculiX `.inp` in ~2 seconds!)*:
   - *Fix*: UCF205 bolt hole bores in the 4 portal pods (all 4 corners, or 3 corners for torsional twist).
   - *Loads*: Any combination of plunge reactions on mast backplate/BK12, bumper/skid impacts, motor stall couples, and battery/IP65/IoT payloads.
9. **`08_Z_Carriage_and_Soil_Probe`** — Soil penetration, buckling & rock snag:
   - *Fix*: Rear rail-groove faces of the 4 TGH15CA blocks (fixed X/Y, free Z or fixed all) + top flange of TR20×4 bronze nut (fixed Z).
   - *Loads*: 1,500 N `+Z` axial plunge resistance + 300 N lateral `-Y` rock deflection on the beveled Hardox 450 cutting edge.
10. **`09_Drive_Axle_Hub_Adapter_FR`** — Combined wheel bending + stall torque *(verified live CalculiX solve!)*:
    - *Fix*: Cylindrical radial support (`Transform Cylindrical` -> fix radial X) on the two partitioned UCF205 bearing journal bands (`X = 297.7..311.8` and `338.2..352.3 mm`), plus torsional restraint on the GH28 coupling end (`X = 241..276 mm`).
    - *Loads*: Vertical wheel load (`+Z`) + overturning camber moment on the Ø150 mm wheel adapter outer face (`X = 444 mm`) + tangential drive torque (95 Nm) on the 3× M10 stud bores.
11. **`10_Plunger_Drive_Assembly`** — Soil-core ejection thrust:
    - *Fix*: Bottom mounting flange of `Plunger_Drive_Tower_Al6061` (`Z = 845 mm`).
    - *Loads*: 200–500 N `+Z` opposing soil-friction ejection load on the bottom face of `Plunger_Head_and_Wiper_POM_C` (`Z = 770 mm`).
12. **`11_Measuring_Cup_Shuttle_Assembly`** — Sample weighing & cup drop:
    - *Fix*: Top mounting ears of `Cup_Chamber_Subframe_S355` (`Z = 400 mm`).
    - *Loads*: 10–50 N `-Z` soil sample weight inside `Measuring_Cup_ASA` and on `Cup_Dump_Flap_ASA`.

---

## 5. How to Apply Force Loads & Solve in FreeCAD FEM

1. Open any `.FCStd` file from `fem_ready/fcstd/` in FreeCAD and switch to the **FEM Workbench**.
2. Double-click **`FEM_Analysis_*`** in the Model tree to activate it.
3. Add **Fixed / Displacement Boundary Conditions** (`FEM -> Mechanical boundary conditions -> Fixed`) by clicking directly on faces of the visible `*_CompSolid` (or `*_FEM_Solid`) object.
4. Add **Force / Pressure Loads** (`FEM -> Mechanical loads -> Force`) on the target faces.
5. *(Optional)* Toggle `*_Bodies` visibility (Spacebar) at any time to inspect individual color-coded parts and their `ShapeMaterial` properties.
6. Double-click **`SolverCcxTools`** -> click **Write .inp file** -> click **Run CalculiX**.

> **Performance tip for `00_Full_Assembled_Structural.FCStd`**: Because the full robot combines 69 bodies across 12 materials, start with the targeted sub-models (`07_Chassis_Full_Welded_Structure`, `08_Z_Carriage_and_Soil_Probe`, `09_Drive_Axle_Hub_Adapter_FR`, etc.) for rapid iteration (`.inp` writes in 1–3 s, solves in 5–20 s), or import `step/00_Full_Assembled_Structural.step` into PrePoMax/Ansys for multi-body contact studies.
