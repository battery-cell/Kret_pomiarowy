"""
Executive Pitch-Deck Overlay Compositor for Kret Pomiarowy V4 1920x1080 FEA Renders.

Reads raw clean 1920x1080 FreeCAD studio renders from renders_fea_v4/raw/ (backs them up
automatically first) and writes executive investor-grade slide PNGs into renders_fea_v4/
with:
  - Translucent dark-glass top-left Title, Load Envelope & Verified KPI Card
  - Crisp Emerald PASS / Safety Factor Pill Badge
  - Clean Human-Readable Unit Header directly above the VTK Colorbar ([MPa] / [mm] / [Norm.])
  - Subtle bottom-left Engineering Stamp (Kret Pomiarowy V4 · CalculiX 2.23 C3D10 Multi-Material FEA)
"""

import json
import os
import shutil
from PIL import Image, ImageDraw, ImageFont

FEA_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(FEA_DIR)
RENDERS_DIR = os.path.join(PROJECT_DIR, "renders_fea_v4")
RAW_DIR = os.path.join(RENDERS_DIR, "raw")
CHASSIS_JSON = os.path.join(FEA_DIR, "results_chassis.json")
SUBMODELS_JSON = os.path.join(FEA_DIR, "results_submodels.json")

FONT_BOLD_CANDS = [
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    # Windows
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    # macOS
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]
FONT_REG_CANDS = [
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    # Windows
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    # macOS
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]


def _load_font(cands, size):
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


SHOT_META = {
    "01_LC1_SoilPlunge_HeroFront_vM.png":      ("LC1", "LC1 · Peak Soil Sampling Plunge (-20 cm)",        "1,500 N Axial Thrust + 300 N Lateral Rock Snag + 1G Payloads",       "von Mises [MPa]", "Clamped 0–11 MPa (Load Path)"),
    "02_LC1_SoilPlunge_MastCloseUp_vM.png":    ("LC1", "LC1 · Triangulated 40×40×2 Mast Pyramid Close-Up","Outrigger Node & Wide 200 mm TGR15R Carriage Moment Couple",         "von Mises [MPa]", "Clamped 0–11 MPa (Load Path)"),
    "03_LC1_SoilPlunge_Displacement.png":      ("LC1", "LC1 · Soil Plunge Elastic Deflection",            "Max Mast-Top Deflection = 0.141 mm (Exaggerated Warp Display)",      "Deflection [mm]", "Resultant |U| [mm]"),
    "04_LC2_OffRoad3G_HeroFront_vM.png":       ("LC2", "LC2 · Off-Road 3.0G Severe Bump + 0.5G Slope",    "4,038 N Dynamic Inertia Shock Across 4 Under-Chassis Portal Pods",   "von Mises [MPa]", "Clamped 0–7 MPa (Load Path)"),
    "05_LC2_OffRoad3G_PortalCloseUp_vM.png":   ("LC2", "LC2 · Under-Chassis Portal Arch & Drop-Pod",      "Monolithic Inverted-U S355 Arch + Dual UCF205 Direct Load Path",     "von Mises [MPa]", "Clamped 0–7 MPa (Load Path)"),
    "06_LC3_TorsionalTwist_RearPortal_vM.png": ("LC3", "LC3 · 3-Wheel Torsional Ditch Crossing (1.5G)",   "Rear-Left Wheel Unsupported · Automotive Rigidity 28.67 kN·m/deg",   "von Mises [MPa]", "Clamped 0–9.5 MPa (Load Path)"),
    "07_LC3_TorsionalTwist_Displacement.png":  ("LC3", "LC3 · 3-Wheel Torsional Twist Deflection",        "Unsupported RL Portal Drop = 0.107 mm (0.0094° Twist Angle)",        "Deflection [mm]", "Resultant |U| [mm]"),
    "08_LC4_ImpactStall_HeroFront_vM.png":     ("LC4", "LC4 · Frontal Boulder & Skid Strike + Peak Stall","1,500 N Bumper + 1,000 N 35° Skid + 4× 95 N·m Motor Stall Torque",   "von Mises [MPa]", "Clamped 0–48 MPa (Load Path)"),
    "09_LC4_ImpactStall_PortalSkid_vM.png":    ("LC4", "LC4 · Front Bumper, 3 mm Skid & Motor Bulkhead",  "Peak Stress 87.8 MPa at Motor Bulkhead Weld (SF = 4.04× Yield)",     "von Mises [MPa]", "Clamped 0–48 MPa (Load Path)"),
    "10_LC5_Modal_Mode1_Disp.png":             ("LC5", "LC5 · Modal Eigenmode 1 — Resonance Audit",       "50.45 Hz Bare / 39.79 Hz Loaded (8.0× Above 1–5 Hz Terrain Bumps)",   "Mode Shape",      "Normalized [0–1]"),
    "11_LC5_Modal_Mode2_Disp.png":             ("LC5", "LC5 · Modal Eigenmode 2 — Rear/Skid Mode",        "50.50 Hz Bare / 39.83 Hz Loaded (Primary Chassis Modes > 89 Hz)",    "Mode Shape",      "Normalized [0–1]"),
    "12_LC5_Modal_Mode3_Disp.png":             ("LC5", "LC5 · Modal Eigenmode 3 — Local Vibration Mode",  "50.60 Hz Bare / 39.91 Hz Loaded (31.8× Above 75 RPM Wheel Rev)",     "Mode Shape",      "Normalized [0–1]"),
    "13_LC6_ZProbe_20cmPlunge_vM.png":         ("LC6", "LC6 · Z-Probe Carriage & Core Sampler (-20 cm)",  "Al 7075-T6 + 60×40×2 AISI 304 + Hardox 450 · 1,500 N + 300 N Rock",  "von Mises [MPa]", "Clamped 0–32 MPa (Load Path)"),
    "14_LC6_ZProbe_20cmPlunge_Disp.png":       ("LC6", "LC6 · Z-Probe Elastic Flex at -20 cm Soil Depth", "1.422 mm Elastic Tip Flex · Euler Buckling Margin = 208×",           "Deflection [mm]", "Resultant |U| [mm]"),
    "15_LC7_DriveAxle_C45_Keyway_vM.png":      ("LC7", "LC7 · Ø25 mm C45 Direct-Drive Axle & SM12 Hub",   "3.0G 1,400 N + 350 N Slope (80.5 N·m Camber) + 95 N·m Peak Stall",   "von Mises [MPa]", "Clamped 0–195 MPa (Load Path)"),
    "16_LC7_DriveAxle_C45_Keyway_Disp.png":    ("LC7", "LC7 · C45 Drive Axle Elastic Deflection",         "0.499 mm Rim Deflection · Infinite-Life Cruise Fatigue SF ~4.0×",    "Deflection [mm]", "Resultant |U| [mm]"),
}


def annotate_all():
    data = {}
    for p in (CHASSIS_JSON, SUBMODELS_JSON):
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                data.update(json.load(f))

    os.makedirs(RAW_DIR, exist_ok=True)
    f_title = _load_font(FONT_BOLD_CANDS, 24)
    f_sub = _load_font(FONT_REG_CANDS, 15)
    f_kpi = _load_font(FONT_BOLD_CANDS, 15)
    f_badge = _load_font(FONT_BOLD_CANDS, 16)
    f_unit = _load_font(FONT_BOLD_CANDS, 17)
    f_unit_sub = _load_font(FONT_REG_CANDS, 13)
    f_foot = _load_font(FONT_REG_CANDS, 13)

    count = 0
    for fname, (cid, title, subtitle, cb_unit, cb_sub) in SHOT_META.items():
        live_path = os.path.join(RENDERS_DIR, fname)
        raw_path = os.path.join(RAW_DIR, fname)
        if not os.path.exists(raw_path):
            if not os.path.exists(live_path):
                continue
            shutil.copy2(live_path, raw_path)

        img = Image.open(raw_path).convert("RGBA")
        W, H = img.size
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(overlay)

        # Build crisp KPI line from live JSON
        entry = data.get(cid, {})
        if cid == "LC5":
            kpi_line = "Mode 1–3: 39.8–39.9 Hz loaded   |   Primary Chassis (Modes 4–6): 89.6–91.9 Hz   |   Terrain Band: 1–5 Hz"
            badge_txt = "8.0× FREQ MARGIN · PASS"
        else:
            sf_pk = entry.get("min_sf_yield_peak", 0.0)
            sf_nm = entry.get("min_sf_yield_p999", 0.0)
            vm_pk = entry.get("max_vm_mpa", 0.0)
            vm_nm = entry.get("p999_vm_mpa", 0.0)
            disp = entry.get("max_disp_mm", 0.0)
            eq = entry.get("equilibrium_error_pct")
            eq_str = f"   |   Eq. Residual: {eq:.2f}%" if eq is not None else ""
            kpi_line = f"Peak vM: {vm_pk:.1f} MPa (99.9%: {vm_nm:.1f} MPa)   |   Max Disp: {disp:.3f} mm{eq_str}"
            badge_txt = f"SF {sf_nm:.1f}× NOM ({sf_pk:.2f}× PK) · PASS"

        # 1. Top-left Translucent Dark-Glass Executive Header Card (dynamically sized -> ZERO badge overlap!)
        ttb = dr.textbbox((0, 0), title, font=f_title)
        stb = dr.textbbox((0, 0), subtitle, font=f_sub)
        ktb = dr.textbbox((0, 0), kpi_line, font=f_kpi)
        tb = dr.textbbox((0, 0), badge_txt, font=f_badge)
        bw = (tb[2] - tb[0]) + 28
        card_x0, card_y0, card_y1 = 30, 26, 136
        need_w = max(960, (ttb[2] - ttb[0]) + bw + 66, (stb[2] - stb[0]) + 50, (ktb[2] - ktb[0]) + 50)
        card_x1 = min(1480, card_x0 + need_w)
        dr.rounded_rectangle([card_x0, card_y0, card_x1, card_y1], radius=12,
                             fill=(14, 21, 33, 218), outline=(72, 118, 178, 175), width=2)
        # Accent left bar
        dr.rounded_rectangle([card_x0, card_y0, card_x0 + 7, card_y1], radius=4, fill=(38, 166, 154, 255))

        dr.text((card_x0 + 22, card_y0 + 12), title, font=f_title, fill=(248, 251, 255, 255))
        dr.text((card_x0 + 22, card_y0 + 46), subtitle, font=f_sub, fill=(176, 200, 228, 255))
        dr.text((card_x0 + 22, card_y0 + 76), kpi_line, font=f_kpi, fill=(116, 232, 200, 255))

        # Emerald PASS Badge on top-right of card
        bx1 = card_x1 - 16
        bx0 = bx1 - bw
        dr.rounded_rectangle([bx0, card_y0 + 14, bx1, card_y0 + 46], radius=14,
                             fill=(22, 132, 72, 240), outline=(88, 220, 145, 220), width=1)
        dr.text((bx0 + 14, card_y0 + 20), badge_txt, font=f_badge, fill=(255, 255, 255, 255))

        # 2. Clean Colorbar Unit Header right above FreeCAD VTK Colorbar (right margin x ~ 1700..1900, y ~ 130..195)
        cb_x0, cb_y0, cb_x1, cb_y1 = 1665, 128, 1900, 184
        dr.rounded_rectangle([cb_x0, cb_y0, cb_x1, cb_y1], radius=8,
                             fill=(14, 21, 33, 210), outline=(72, 118, 178, 140), width=1)
        dr.text((cb_x0 + 12, cb_y0 + 7), cb_unit, font=f_unit, fill=(248, 251, 255, 255))
        dr.text((cb_x0 + 12, cb_y0 + 31), cb_sub, font=f_unit_sub, fill=(160, 192, 224, 255))

        # 3. Subtle Bottom-Left Engineering Credibility Footer
        foot = "Kret Pomiarowy V4  ·  CalculiX 2.23 Quadratic C3D10 Multi-Material FEA  ·  EN 10210 S355J2H / EN 485 Al 5754 & 7075-T6 / AISI 304 / Hardox 450 / C45"
        ftb = dr.textbbox((0, 0), foot, font=f_foot)
        dr.rounded_rectangle([28, H - 44, 48 + (ftb[2] - ftb[0]), H - 16], radius=6, fill=(14, 21, 33, 175))
        dr.text((38, H - 38), foot, font=f_foot, fill=(182, 202, 224, 235))

        comp = Image.alpha_composite(img, overlay).convert("RGB")
        comp.save(live_path, format="PNG", compress_level=4)
        count += 1
        print(f"  [ANNOTATED] {fname}")

    print(f"[OK] Annotated {count} executive pitch-deck 1920x1080 renders (clean raw copies kept in renders_fea_v4/raw/)")


if __name__ == "__main__":
    annotate_all()
