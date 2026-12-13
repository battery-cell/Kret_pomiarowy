# Kret Pomiarowy V4 — Under-Chassis Rigid & Weight-Effective Redesign Report

**Engineering Basis:**
- Exact datasheet verification of every mechanical & electrical component from the *Wschodzący Innowatorzy 2026/2027* spreadsheet (85 BOM items — Magma, EBMiA, OnVOLT, Botland, Poltech24, TIM/NEKU, Mean Well, Kamami, Allegro).
- **Under-Chassis Portal Architecture**: all 4 chunky `ATV 145/70-6` wheels placed **below** the elevated `50×50×3` S355 main chassis deck (`Z = 400..450 mm`) for maximum off-road ground clearance.
- **Weight-Effective Rigid Construction**: strictly within the single-bar steel budget (**`3.98 m / 6.0 m`** of `50×50×3` BOM #53; **`5.77 m / 6.0 m`** of `40×40×2` BOM #54), pure 3D triangulated mast pyramid, CNC truss-lightened S355 portal drop-pods & monolithic inverted-U axle arches, and Al 5754 non-structural trays/splash guards.

---

## Output Files
- **Master FreeCAD Assembly:** `Kret_Pomiarowy_V4_UnderChassis.FCStd` (6 `App::Part` subassemblies, 86 `Part::Feature` objects, 0 invalid solids, full colors & translucent IP65/IP67 enclosures, currently open in FreeCAD GUI).
- **STEP Export:** `Kret_Pomiarowy_V4_UnderChassis.step`.
- **Parametric Builder & Macro:** `Kret_Pomiarowy_V4_Build.FCMacro` + `cad_v4/` (`params.py`, `sub01_underchassis_frame.py`, `sub02_underchassis_drivetrain.py`, `sub03_probe_mast_v4.py`, `sub04_cup_and_electronics_v4.py`, `build_kret_v4.py`).
- **OpenGL Visual Verification Renders:** `renders_v4/` (`v4_hero_front_iso.png`, `v4_right_side.png`, `v4_front.png`, `v4_top.png`, `v4_closeup_underchassis_portal.png`, `v4_closeup_zmast_tr20.png`, `v4_closeup_cup_and_ip65.png`).

---

## Critical Real-Parts Discoveries & Engineering Fixes Built into V4

| BOM Item | Verified Real-World Spec | How V4 Solves It Cleanly |
|---|---|---|
| **#1 Magma 1016WZ / 1016LZ** | **Parallel-axis 2-stage spur gearmotor** (`MY1016ZL`, `Ø102 × 170 mm` body + `Ø17 × 45 mm` shaft with 3 mm flat, **front-face 4×M6 flange**, ~42 mm radial offset, `3.25 kg`) — *NOT a 90° worm motor* | Inline direct drive with **12 mm center air gap** (`X = ±6 mm`); gearboxes **clocked upward (`+42 mm Z`)** so motor bellies sit **`171 mm` off the ground** and `127 mm` below the `Z = 400 mm` deck. *(Note: Ø17 shaft has a 3 mm flat, not DIN keyway — machine GH 28/38 motor hub with matching D-bore/key-insert; verify exact 4×M6 bolt pitch on delivered ZL/ZR pair before CNC drilling.)* |
| **#17–#18, #57–#58 SM 12 + ATV 145/70-6** | **SM 12 (`P0701-002-0011`)** is **`B = 25.0 mm`** long (6×Ø7.5 on PCD 100); **ATV 145/70-6** is `Ø360 × 145 mm` on `6"×4.5"` rim where "76 mm" 3-bolt spacing is **chord distance → true `PCD = 87.76 mm`** | SM 12 (`25 mm`) + adapter (`10 mm`) tuck **100% inside the 6" rim cavity**; 3× M10 wheel studs on **true PCD `87.76 mm`** are **clocked 30° (`0/120/240°`)** between the 6× M6 SM 12 bolts (`30/90/…°`). |
| **#31–#33 TR20×4 Nut vs BK12/BF12** | **Bronze nut `NTRBZK20X4P`** has `Ø55 mm` flange (`R = 27.5 mm`, **6× M6** on PCD 45), which exceeds BK12/BF12 shaft height `h = 25.0 mm` by `2.5 mm`; **BK12** has 4 top-down base holes (`46×13`), **BF12** has 2 (`P = 46`) | BK12 & BF12 sit on **`6 mm` S355 shims** (`h_eff = 31.0 mm`) → **unmodified round Ø55 mm bronze nut** clears the backplate by `3.5 mm` (zero nut milling!). |
| **#40, #52 HGR15 Bellows (`IW-OH-HGR15-1000`)** | Real outer section **`56 mm` wide × `35 mm` tall** (7 mm taller than `28 mm` TGR15R+TGH15CA stack!), compressed dead length **`97 mm`** | Rails spaced at `X = ±72 mm` (`88 mm` clear center channel between bellows); **`8 mm` steel riser pads** on the 4 TGH15CA carriages clear the 35 mm bellows cleanly; `118 mm > 97 mm` top bellows margin across the full **`600 mm` stroke**. |
| **#4–#5 REPT 54 Ah 8S + JK BMS** | Real cells `148.7 × 29.7 × 114.6 mm` → **1×8 inline pack = `273 × 165 × 142 mm`** (`10.9 kg`), JK BMS **`162 × 102 × 20.4 mm`** | Recessed low (`Z = 395..537 mm`) in an Al 5754 cradle between the rear axle & mast crossbeams (`395 mm` belly clearance underneath!). |
| **#3, #7–#8, #10, #13–#14, #27, #83–#84 Power/Drive Box** | **NEKU 20.0071 IP65** is full **`300 × 250 × 200 mm`** (`175 mm` inner depth); **SD-150B-12** is **`199 × 110 × 50 mm`**; **Cytron MD30C** is **`94 × 79 × 35 mm`**; **Telmal E-STOP** is **`72 × 78 × 91 mm`** | Un-chopped full `300×250×200` NEKU cabinet with **2-tier internal deck** (Tier 1: `SD-150B-12`, `SD-50B-5`, `XL4015`, 5× `52×29.5×25` MIDI holders; Tier 2 facing rear door: 4× `Cytron MD30C`, `DM542`, 2× `TMC2209`); external **Victron 275 A** (`69.5×69.5×76.3`) on right deck ear; **Telmal E-STOP** atop rear grab-bar (`Z = 755..846 mm`). |
| **#63, #71, #76 IoT & 7-in-1 Sensor** | **7-in-1 RS485** is a **5-pin sensor** (`5× Ø3×65 mm` needles); **Kradex IP67** is `240×190×105 mm`; **PMS5003** is `50×38×21 mm` | ASA measuring cup has **`84 mm` internal X-depth** with 5-slit silicone membrane; `240×190×105` Kradex IP67 on front deck; `PMS5003 + BME280 + BH1750` inside 7-plate white Stevenson radiation shield. |

---

## Verified Geometry, Clearances, Kinematics, Steel Budget & Mass

- **Overall Footprint:** `1058.0 mm` (W) × `1044.0 mm` (L) × `1452.0 mm` (H); wheelbase `680 mm` / track `913 mm`.
- **Ground Clearances (Under-Chassis Advantage):**
  - Central chassis belly (`50×50×3` main deck): **`400.0 mm`** (`40.0 mm` clear over `Ø360 mm` ATV tires).
  - Closed measuring cup dump flap: **`250.0 mm`**.
  - Clocked-up Magma `1016WZ` motors: **`171.0 mm`** (`143.5 mm` lowest gearbox edge).
- **Steel Bar Cut-Lists (Strictly Within 1× 6 m Bar Each):**
  - `50×50×3` S355 (BOM #53): **`3.980 m`** (`<= 6.0 m`, `17.62 kg`).
  - `40×40×2` S355 (BOM #54): **`5.774 m`** incl. miter kerf (`<= 6.0 m`, `13.35 kg`).
- **Kinematics & Interference Audit:**
  - **OCCT Solid Validity:** `86 / 86` valid (`0` invalid).
  - **All 15 Cross-Subsystem Pairs:** **`0.00 mm³` hard collisions**.
  - **Z-Axis Full `600 mm` Stroke:** Tip moves from `Z = +400.0 mm` (`35 mm` above cup rim `Z = 365.0`) down to **`Z = -200.0 mm`** (exact 0–20 cm sampling depth), `0.00 mm³` frame intersection.
  - **X-Axis Cup Shuttle:** `42.0 mm` clear from 5-pin 7-in-1 needle tips at `X = 0`, clean `~102 mm` stab stroke.
- **Exact Calculated Mass & Center of Gravity (Real Catalog + OCCT Volumes):**
  - `Sub01` Frame + Truss + Al Trays: `37.53 kg`
  - `Sub02` Portal Pods (`29.96 kg`) + Catalog Drivetrain/Wheels (`43.12 kg`) + Axles/Adapters/Bolts (`10.14 kg`): `83.22 kg`
  - `Sub03` Z-Mast TR20×4 + 60×40 Probe + TR8×2 Plunger: `25.80 kg`
  - `Sub04` Measuring Cup X-Axis TR8×4 + 7-in-1: `4.26 kg`
  - `Sub05` REPT 54 Ah 8S (`10.94 kg`) + NEKU IP65 2-Tier (`8.12 kg`): `19.06 kg`
  - `Sub06` Kradex IP67 IoT + Air Shield: `1.31 kg`
  - **Total Ready-to-Run Mass:** **`171.19 kg`** *(Note: bought catalog hardware + axles/adapters alone total `~86 kg`, well within 8× UCF205 `C0 = 7.85 kN` each and 1000 W / 127 Nm direct drive; switching portal drop-pods from 8 mm to 6 mm S355 and mast backplate/carriage to Al 7075 can trim another ~18–20 kg if needed).*
  - **Center of Gravity:** `X = +0.4 mm`, `Y = -37.8 mm`, `Z = 445.6 mm` → **Static Tip-Over Stability: `Roll = 45.7°`, `PitchFwd = 40.3°`, `PitchRear = 34.1°`**.
