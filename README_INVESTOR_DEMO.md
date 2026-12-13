# Kret Pomiarowy V4 — Cross-OS Investor FEA & CAD Demo Quickstart

This repository is packaged to boot immediately on **Windows 10/11**, **macOS (Intel & Apple Silicon)**, and **Linux** — either with **zero software installed** (browser presentation) or as a **live interactive 3D stress & kinematics demo in FreeCAD**.

---

## Option A — Instant Zero-Install Investor Presentation (Any OS, Any Device)

Double-click **[Kret_Pomiarowy_V4_Investor_Presentation.html](Kret_Pomiarowy_V4_Investor_Presentation.html)** to open the complete offline interactive FEA deck in Chrome, Safari, Edge, or Firefox (works on Windows, macOS, Linux, iPad, and mobile — zero internet or plugins required):
- Interactive switcher across all **7 CalculiX C3D10 load cases** (`LC1`–`LC7`) with all **16 dark-studio 1920×1080 VTK renders** + fullscreen lightbox
- All **4 executive 300-DPI verification dashboards** (Safety Factors, Stress/Deflection, Modal Resonance, Mesh Convergence & Equilibrium Audit)
- Print/Export-to-PDF ready (`Ctrl+P` / `Cmd+P`)

---

## Option B — Live Interactive 3D Stress Simulation in FreeCAD (Windows / macOS / Linux)

**Prerequisite:** FreeCAD `1.0+` ([freecad.org](https://www.freecad.org)) — **no CalculiX, Gmsh, or Python packages required to view or animate the simulation** (all 9 VTK 3D stress/displacement/modal fields are pre-solved and embedded inside `Kret_Pomiarowy_V4_Full_FEA_Suite.FCStd`).

| Operating System | One-Click Launch |
|---|---|
| **Windows 10 / 11** | Double-click **`Launch_Investor_FEA_Showcase.bat`** |
| **macOS** | Double-click **`Launch_Investor_FEA_Showcase.command`** *(if Gatekeeper asks on first run: Right-click → Open)* |
| **Linux** | Double-click or run **`./Launch_Investor_FEA_Showcase.sh`** |

*(If FreeCAD is not installed yet on the machine, all three launchers automatically fall back to opening the offline browser presentation!)*

### Manual Launch inside FreeCAD (Any OS)
1. Open **`Kret_Pomiarowy_V4_Full_FEA_Suite.FCStd`** in FreeCAD.
2. Open **Macro → Macros…** and execute **`Kret_Pomiarowy_V4_FEA_Panel.FCMacro`** (100% self-contained, zero external imports, works on PySide / PySide2 / PySide6 & Qt5 / Qt6).
3. Use the floating dark-mode panel to click between **LC1–LC7**, switch **`MPa` / `mm` / Mode Shape** maps, toggle translucent robot hardware & 3D load arrows, drag the **Deformation Scale (`0×–500×`)**, or press **▶ Animate Deformation**.

---

## Option C — Live Interactive 5-DOF Robot Kinematics Demo in FreeCAD
1. Open **`Kret_Pomiarowy_V4_WorkingAssembly.FCStd`** in FreeCAD.
2. Execute **`Kret_Pomiarowy_V4_ShowoffPanel.FCMacro`** to drive the 4WD wheels, 600 mm Z-axis probe plunge (`-20 cm`), coaxial plunger ejection, measuring cup X-shuttle, and dump flap live.

---

## Key Pitch-Deck Files
- **Offline Interactive Presentation:** `Kret_Pomiarowy_V4_Investor_Presentation.html`
- **Full Technical Engineering Report:** `Kret_Pomiarowy_V4_FEA_Report.md`
- **Slide-Ready 1920×1080 Renders & 300-DPI Charts:** `renders_fea_v4/`
- **Live 3D FEA Model & Panel:** `Kret_Pomiarowy_V4_Full_FEA_Suite.FCStd` + `Kret_Pomiarowy_V4_FEA_Panel.FCMacro`
- **Full Reproducible Solver Code & Raw Audit JSONs:** `fea_v4/`
