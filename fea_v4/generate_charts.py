#!/usr/bin/env python3
"""
Publication-Grade Executive FEA Chart Suite for Kret Pomiarowy V4.

Reads:
  - fea_v4/results_chassis.json
  - fea_v4/results_submodels.json
  - fea_v4/materials.py

Generates 4 high-resolution (300 DPI) engineering charts into renders_fea_v4/:
  1. chart_01_safety_factor_dashboard.png
  2. chart_02_stress_and_deflection.png
  3. chart_03_modal_resonance_margin.png
  4. chart_04_verification_audit.png

Handles partial or complete JSON inputs gracefully so charts can be audited
mid-run and cleanly regenerated once all 7 load cases finish.
"""

import argparse
import json
import math
import os
import sys

# Configure Matplotlib cache & non-interactive backend BEFORE importing matplotlib
import tempfile
os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "matplotlib_kret"))
os.makedirs(os.environ["MPLCONFIGDIR"], exist_ok=True)

import matplotlib
matplotlib.use("Agg")

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.gridspec import GridSpec
import numpy as np

FEA_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(FEA_DIR)
if FEA_DIR not in sys.path:
    sys.path.insert(0, FEA_DIR)

from materials import MATERIALS  # noqa: E402

DEFAULT_CHASSIS_JSON = os.path.join(FEA_DIR, "results_chassis.json")
DEFAULT_SUBMODELS_JSON = os.path.join(FEA_DIR, "results_submodels.json")
DEFAULT_OUT_DIR = os.path.join(PROJECT_ROOT, "renders_fea_v4")

# ==============================================================================
# VISUAL DESIGN SYSTEM (Modern Light Engineering Aesthetic)
# ==============================================================================

PALETTE = {
    "fig_bg": "#FAFBFD",
    "ax_bg": "#FFFFFF",
    "card_bg": "#F4F7FA",
    "ink_primary": "#0F1F38",
    "ink_secondary": "#334155",
    "ink_muted": "#64748B",
    "grid": "#E2E8F0",
    "spine": "#CBD5E1",
    "navy": "#1E3A5F",
    "navy_light": "#6B8FB8",
    "cobalt": "#2563EB",
    "teal": "#0D9488",
    "teal_soft": "#CCFBF1",
    "emerald": "#059669",
    "emerald_bg": "#ECFDF5",
    "emerald_border": "#6EE7B7",
    "amber": "#D97706",
    "amber_bg": "#FFFBEB",
    "amber_border": "#FCD34D",
    "crimson": "#DC2626",
    "crimson_bg": "#FEF2F2",
    "crimson_border": "#FCA5A5",
    "indigo": "#4F46E5",
    "placeholder_bg": "#F1F5F9",
    "placeholder_border": "#CBD5E1",
}

MATERIAL_META = {
    "S355J2H": {"short": "S355J2H", "color": "#1E3A5F"},
    "Al5754": {"short": "Al 5754", "color": "#0284C7"},
    "Al7075_T6": {"short": "Al 7075-T6", "color": "#4F46E5"},
    "AISI304": {"short": "AISI 304", "color": "#0F766E"},
    "Hardox450": {"short": "Hardox 450", "color": "#475569"},
    "C45_Steel": {"short": "C45", "color": "#B45309"},
}

STRUCTURAL_CASES = [
    {
        "id": "LC1",
        "source": "chassis",
        "short": "LC1",
        "label": "LC1 · Soil Plunge & Rock Snag",
        "sublabel": "1500 N thrust + 300 N snag + 1G",
        "axis_label": "LC1\nSoil Plunge",
        "group": "chassis",
    },
    {
        "id": "LC2",
        "source": "chassis",
        "short": "LC2",
        "label": "LC2 · Off-Road Bump & Slope",
        "sublabel": "3.0G vertical shock + 0.5G lateral",
        "axis_label": "LC2\n3G Bump",
        "group": "chassis",
    },
    {
        "id": "LC3",
        "source": "chassis",
        "short": "LC3",
        "label": "LC3 · 3-Wheel Ditch Twist",
        "sublabel": "RL unsupported, 1.5G dynamic torsion",
        "axis_label": "LC3\n3-Wh Twist",
        "group": "chassis",
    },
    {
        "id": "LC4",
        "source": "chassis",
        "short": "LC4",
        "label": "LC4 · Bumper/Skid Hit & Stall",
        "sublabel": "1500 N bumper + 1000 N skid + 4×95 N·m",
        "axis_label": "LC4\nImpact/Stall",
        "group": "chassis",
    },
    {
        "id": "LC6",
        "source": "submodels",
        "short": "LC6",
        "label": "LC6 · Z-Probe Carriage (−20 cm)",
        "sublabel": "Al 7075-T6 / AISI 304 / Hardox 450",
        "axis_label": "LC6\nZ-Probe",
        "group": "submodel",
    },
    {
        "id": "LC7",
        "source": "submodels",
        "short": "LC7",
        "label": "LC7 · Drive Axle & Hub Assembly",
        "sublabel": "Ø25 C45 + SM12 · 3G + 95 N·m stall",
        "axis_label": "LC7\nDrive Axle",
        "group": "submodel",
    },
]


def configure_rcparams():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Inter", "DejaVu Sans", "Liberation Sans"],
        "axes.facecolor": PALETTE["ax_bg"],
        "figure.facecolor": PALETTE["fig_bg"],
        "axes.edgecolor": PALETTE["spine"],
        "axes.linewidth": 0.9,
        "axes.labelcolor": PALETTE["ink_secondary"],
        "xtick.color": PALETTE["ink_secondary"],
        "ytick.color": PALETTE["ink_secondary"],
        "text.color": PALETTE["ink_primary"],
        "grid.color": PALETTE["grid"],
        "grid.linewidth": 0.75,
        "savefig.facecolor": PALETTE["fig_bg"],
        "savefig.dpi": 300,
    })


def load_json_safe(path):
    if not path or not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception as exc:
        print(f"[WARN] Could not parse {path}: {exc}")
        return {}


def mat_short(mat_key):
    if mat_key in MATERIAL_META:
        return MATERIAL_META[mat_key]["short"]
    return mat_key


def mat_yield(mat_key, mat_dict=None):
    if mat_dict and "yield_mpa" in mat_dict:
        return float(mat_dict["yield_mpa"])
    if mat_key in MATERIALS:
        return float(MATERIALS[mat_key]["yield_mpa"])
    return 0.0


def get_case(chassis, submodels, spec):
    src = chassis if spec["source"] == "chassis" else submodels
    val = src.get(spec["id"])
    return val if isinstance(val, dict) else None


def governing_material(case_data, metric="sf_yield_peak"):
    """Return (mat_key, mat_entry) for the alloy with minimum safety factor."""
    per_mat = case_data.get("per_material") or {}
    valid = [
        (k, v) for k, v in per_mat.items()
        if isinstance(v, dict) and v.get(metric) is not None and v.get(metric, 0) > 0
    ]
    if not valid:
        return None, None
    return min(valid, key=lambda kv: float(kv[1][metric]))


def style_axes(ax, grid_axis="y"):
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(PALETTE["spine"])
    ax.spines["bottom"].set_color(PALETTE["spine"])
    ax.tick_params(axis="both", which="major", labelsize=9.2, length=3.5, color=PALETTE["spine"])
    ax.tick_params(axis="both", which="minor", length=0)
    if grid_axis in ("x", "y", "both"):
        ax.grid(True, axis=grid_axis, linestyle="--", linewidth=0.7, color=PALETTE["grid"], alpha=0.9)


def add_header_and_footer(fig, title, subtitle, status_text=None):
    """Add uniform executive top accent bar, title/subtitle, and bottom metadata footer."""
    # Thin dual-tone accent line at very top of figure
    top_ax = fig.add_axes([0.04, 0.968, 0.92, 0.0055])
    top_ax.set_axis_off()
    top_ax.add_patch(mpatches.Rectangle((0.0, 0.0), 0.16, 1.0, color=PALETTE["teal"], transform=top_ax.transAxes))
    top_ax.add_patch(mpatches.Rectangle((0.16, 0.0), 0.84, 1.0, color=PALETTE["navy"], transform=top_ax.transAxes))

    fig.text(
        0.04, 0.935, title,
        fontsize=15.0, fontweight="bold", color=PALETTE["ink_primary"],
        va="top", ha="left",
    )
    fig.text(
        0.04, 0.896, subtitle,
        fontsize=9.6, fontweight="normal", color=PALETTE["ink_muted"],
        va="top", ha="left",
    )

    if status_text:
        is_complete = "All" in status_text or "Complete" in status_text
        bg = PALETTE["emerald_bg"] if is_complete else PALETTE["amber_bg"]
        fg = PALETTE["emerald"] if is_complete else PALETTE["amber"]
        bd = PALETTE["emerald_border"] if is_complete else PALETTE["amber_border"]
        fig.text(
            0.96, 0.932, status_text,
            fontsize=8.3, fontweight="semibold", color=fg,
            va="top", ha="right",
            bbox=dict(boxstyle="round,pad=0.35,rounding_size=0.25", facecolor=bg, edgecolor=bd, linewidth=0.9),
        )

    # Bottom footer divider & caption
    foot_ax = fig.add_axes([0.04, 0.042, 0.92, 0.0015])
    foot_ax.set_axis_off()
    foot_ax.add_patch(mpatches.Rectangle((0.0, 0.0), 1.0, 1.0, color=PALETTE["grid"], transform=foot_ax.transAxes))

    fig.text(
        0.04, 0.020,
        "Kret Pomiarowy V4  ·  CalculiX C3D10 Multi-Material FEA  ·  EN 10210 (S355J2H) · EN 485-2 (Al 5754 / 7075-T6) · EN 10088-2 (AISI 304) · EN ISO 683-1 (C45)",
        fontsize=7.6, color=PALETTE["ink_muted"], va="center", ha="left",
    )
    fig.text(
        0.96, 0.020,
        "300 DPI Verification Graphic",
        fontsize=7.6, color=PALETTE["ink_muted"], va="center", ha="right",
    )


def fmt_stress(val):
    if val >= 100.0:
        return f"{val:.0f}"
    if val >= 10.0:
        return f"{val:.1f}"
    return f"{val:.2f}"


def fmt_disp(val):
    if val >= 10.0:
        return f"{val:.1f}"
    if val >= 1.0:
        return f"{val:.2f}"
    return f"{val:.3f}"


# ==============================================================================
# CHART 1: SAFETY FACTOR DASHBOARD
# ==============================================================================

def make_chart_01_safety_factor_dashboard(chassis, submodels, out_path):
    fig = plt.figure(figsize=(13.6, 8.4))
    ax = fig.add_axes([0.255, 0.115, 0.705, 0.655])

    solved_count = sum(1 for spec in STRUCTURAL_CASES if get_case(chassis, submodels, spec) is not None)
    status = f"All {len(STRUCTURAL_CASES)}/6 Structural Cases Solved" if solved_count == len(STRUCTURAL_CASES) else f"Preliminary · {solved_count}/6 Structural Cases Solved"

    add_header_and_footer(
        fig,
        "Structural Yield Safety Factor Dashboard — All Load Cases",
        "Minimum Yield Safety Factors (Raw Peak vs. 99.9th-Percentile Nominal) annotated with governing alloy, exact von Mises stress, and yield limit",
        status_text=status,
    )

    n_cases = len(STRUCTURAL_CASES)
    y_positions = np.arange(n_cases)[::-1]  # LC1 at top, LC7 at bottom
    bar_h = 0.34
    x_min = 0.5

    # Gather maximum SF across present cases to size log axis cleanly
    all_sfs = []
    rows = []
    for spec in STRUCTURAL_CASES:
        cdata = get_case(chassis, submodels, spec)
        if cdata is not None:
            mk_pk, md_pk = governing_material(cdata, "sf_yield_peak")
            mk_99, md_99 = governing_material(cdata, "sf_yield_p999")
            sf_pk = float(md_pk["sf_yield_peak"]) if md_pk else float(cdata.get("min_sf_yield_peak", 0.0))
            sf_99 = float(md_99["sf_yield_p999"]) if md_99 else float(cdata.get("min_sf_yield_p999", 0.0))
            all_sfs.extend([sf_pk, sf_99])
            rows.append({
                "spec": spec,
                "present": True,
                "sf_peak": sf_pk,
                "sf_p999": sf_99,
                "mk_peak": mk_pk,
                "md_peak": md_pk,
                "mk_p999": mk_99,
                "md_p999": md_99,
                "cdata": cdata,
            })
        else:
            rows.append({"spec": spec, "present": False})

    max_sf = max(all_sfs) if all_sfs else 20.0
    # Generous right headroom in log space so annotations never clip the right edge
    x_max = max(65.0, max_sf * 8.5)

    ax.set_xscale("log")
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(-0.65, n_cases - 0.05)

    # Shaded risk / target bands behind grid
    ax.axvspan(x_min, 1.0, color=PALETTE["crimson_bg"], alpha=0.85, zorder=0)
    ax.axvspan(1.0, 2.0, color=PALETTE["amber_bg"], alpha=0.80, zorder=0)

    # Subtle alternating horizontal row bands for executive readability
    for idx in range(n_cases):
        if idx % 2 == 1:
            ax.axhspan(y_positions[idx] - 0.46, y_positions[idx] + 0.46, color="#F8FAFC", alpha=0.75, zorder=0)

    style_axes(ax, grid_axis="x")
    ax.spines["left"].set_linewidth(1.0)

    # Reference vertical lines at SF = 1.0 and SF = 2.0
    ax.axvline(1.0, color=PALETTE["crimson"], linestyle="--", linewidth=1.6, zorder=3)
    ax.axvline(2.0, color=PALETTE["amber"], linestyle="-.", linewidth=1.6, zorder=3)

    # Top labels for reference lines placed cleanly on their own tier just above plot top
    ax.annotate(
        "SF = 1.0\nYield Limit",
        xy=(1.0, 1.0), xycoords=("data", "axes fraction"),
        xytext=(-4, 5), textcoords="offset points",
        ha="right", va="bottom", fontsize=8.0, fontweight="bold", color=PALETTE["crimson"],
        annotation_clip=False,
    )
    ax.annotate(
        "SF = 2.0\nIndustrial Off-Road Target",
        xy=(2.0, 1.0), xycoords=("data", "axes fraction"),
        xytext=(5, 5), textcoords="offset points",
        ha="left", va="bottom", fontsize=8.0, fontweight="bold", color=PALETTE["amber"],
        annotation_clip=False,
    )

    # Draw bars and rich annotations
    for y, row in zip(y_positions, rows):
        if not row["present"]:
            ax.text(
                2.45, y, "   Pending CalculiX run — auto-populates on re-run   ",
                va="center", ha="left", fontsize=8.3, style="italic",
                color=PALETTE["ink_muted"], zorder=4,
                bbox=dict(
                    boxstyle="round,pad=0.45,rounding_size=0.25",
                    facecolor=PALETTE["placeholder_bg"],
                    edgecolor=PALETTE["placeholder_border"],
                    linestyle="--", linewidth=0.9,
                ),
            )
            continue

        sf_pk = max(row["sf_peak"], x_min + 0.01)
        sf_99 = max(row["sf_p999"], x_min + 0.01)

        # Color peak bar semantically if below targets, else deep engineering navy
        if sf_pk < 1.0:
            pk_color = PALETTE["crimson"]
        elif sf_pk < 2.0:
            pk_color = PALETTE["amber"]
        else:
            pk_color = PALETTE["navy"]

        nom_color = PALETTE["teal"] if sf_99 >= 2.0 else PALETTE["amber"]

        # Upper bar: 99.9th Percentile Nominal SF; Lower bar: Raw Peak SF
        ax.barh(
            y + bar_h * 0.52, sf_99 - x_min, left=x_min, height=bar_h,
            color=nom_color, edgecolor="none", alpha=0.94, zorder=3,
        )
        ax.barh(
            y - bar_h * 0.52, sf_pk - x_min, left=x_min, height=bar_h,
            color=pk_color, edgecolor="none", alpha=0.95, zorder=3,
        )

        # Build crisp right-side data callouts
        mk99, md99 = row["mk_p999"], row["md_p999"]
        if mk99 and md99:
            lbl_99 = (
                f"{sf_99:.2f}×   {mat_short(mk99)}  "
                f"({fmt_stress(md99['p999_vm_mpa'])} / {mat_yield(mk99, md99):.0f} MPa)"
            )
        else:
            lbl_99 = f"{sf_99:.2f}×   ({fmt_stress(row['cdata'].get('p999_vm_mpa', 0.0))} MPa)"

        mkpk, mdpk = row["mk_peak"], row["md_peak"]
        if mkpk and mdpk:
            lbl_pk = (
                f"{sf_pk:.2f}×   {mat_short(mkpk)}  "
                f"({fmt_stress(mdpk['max_vm_mpa'])} / {mat_yield(mkpk, mdpk):.0f} MPa)"
            )
        else:
            lbl_pk = f"{sf_pk:.2f}×   ({fmt_stress(row['cdata'].get('max_vm_mpa', 0.0))} MPa)"

        ax.annotate(
            lbl_99,
            xy=(sf_99, y + bar_h * 0.52),
            xytext=(7, 0), textcoords="offset points",
            va="center", ha="left", fontsize=8.3, fontweight="semibold",
            color=PALETTE["ink_primary"], zorder=5,
        )
        ax.annotate(
            lbl_pk,
            xy=(sf_pk, y - bar_h * 0.52),
            xytext=(7, 0), textcoords="offset points",
            va="center", ha="left", fontsize=8.3, fontweight="bold",
            color=pk_color, zorder=5,
        )

    # Custom two-line Y-axis labels rendered cleanly in left margin
    ax.set_yticks(y_positions)
    ax.set_yticklabels([""] * n_cases)
    ax.tick_params(axis="y", length=0)

    for y, spec in zip(y_positions, STRUCTURAL_CASES):
        ax.annotate(
            spec["label"],
            xy=(0.0, y), xycoords=("axes fraction", "data"),
            xytext=(-12, 7.5), textcoords="offset points",
            ha="right", va="center", fontsize=9.2, fontweight="bold",
            color=PALETTE["ink_primary"], annotation_clip=False,
        )
        ax.annotate(
            spec["sublabel"],
            xy=(0.0, y), xycoords=("axes fraction", "data"),
            xytext=(-12, -7.5), textcoords="offset points",
            ha="right", va="center", fontsize=7.8,
            color=PALETTE["ink_muted"], annotation_clip=False,
        )

    # Separator line between Chassis (LC1-LC4) and Component Sub-Models (LC6-LC7)
    sep_y = (y_positions[3] + y_positions[4]) / 2.0
    ax.axhline(sep_y, color=PALETTE["spine"], linestyle=":", linewidth=1.1, zorder=2)
    ax.annotate(
        "Component Sub-Models",
        xy=(0.0, sep_y), xycoords=("axes fraction", "data"),
        xytext=(-12, 0), textcoords="offset points",
        ha="right", va="center", fontsize=7.2, fontweight="semibold",
        color=PALETTE["teal"],
        bbox=dict(boxstyle="round,pad=0.18", facecolor=PALETTE["fig_bg"], edgecolor="none"),
        annotation_clip=False,
    )

    # Clean engineering log ticks
    candidate_ticks = [0.5, 1, 2, 5, 10, 20, 50, 100, 200]
    ticks = [t for t in candidate_ticks if x_min <= t <= x_max]
    ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:g}×"))
    ax.xaxis.set_minor_formatter(mticker.NullFormatter())
    ax.set_xlabel(
        "Minimum Yield Safety Factor  (σy / σvM,  Logarithmic Scale)",
        fontsize=9.8, fontweight="semibold", labelpad=8, color=PALETTE["ink_secondary"],
    )

    # Legend cleanly on its own horizontal row right below subtitle (zero overlap with SF=2.0 or KPI pill)
    legend_handles = [
        mpatches.Patch(color=PALETTE["teal"], label="99.9th %ile Nominal SF (Mesh-Insensitive)"),
        mpatches.Patch(color=PALETTE["navy"], label="Raw Peak Nodal SF (Incl. Local SCF)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper left", bbox_to_anchor=(0.038, 0.862),
        ncol=2, frameon=False, fontsize=8.3, handlelength=1.4, columnspacing=1.5,
    )

    # Min SF executive summary KPI pill cleanly aligned top-right above plot (never overlaps legend or LC7!)
    if all_sfs:
        solved_rows = [r for r in rows if r["present"]]
        worst_pk = min(solved_rows, key=lambda r: r["sf_peak"])
        worst_99 = min(solved_rows, key=lambda r: r["sf_p999"])
        verdict = "PASS ≥ 2.0×" if worst_pk["sf_peak"] >= 2.0 else (
            "NOMINAL PASS" if worst_99["sf_p999"] >= 2.0 else "REVIEW"
        )
        v_col = PALETTE["emerald"] if worst_pk["sf_peak"] >= 2.0 else PALETTE["amber"]
        v_bg = PALETTE["emerald_bg"] if worst_pk["sf_peak"] >= 2.0 else PALETTE["amber_bg"]
        v_bd = PALETTE["emerald_border"] if worst_pk["sf_peak"] >= 2.0 else PALETTE["amber_border"]

        summary_txt = (
            f"{verdict}  |  "
            f"Min Peak: {worst_pk['sf_peak']:.2f}× ({worst_pk['spec']['short']} {mat_short(worst_pk['mk_peak'] or '')})  |  "
            f"Min 99.9%: {worst_99['sf_p999']:.2f}× ({worst_99['spec']['short']} {mat_short(worst_99['mk_p999'] or '')})"
        )
        fig.text(
            0.96, 0.850, summary_txt,
            ha="right", va="center",
            fontsize=7.8, fontweight="bold", color=v_col,
            bbox=dict(boxstyle="round,pad=0.36,rounding_size=0.25", facecolor=v_bg, edgecolor=v_bd, linewidth=0.95),
        )

    fig.savefig(out_path, dpi=300)
    plt.close(fig)


# ==============================================================================
# CHART 2: STRESS VS YIELD & MAX DEFLECTION (TWO-PANEL)
# ==============================================================================

def make_chart_02_stress_and_deflection(chassis, submodels, out_path):
    fig = plt.figure(figsize=(14.4, 7.8))
    gs = GridSpec(1, 2, left=0.065, right=0.965, top=0.785, bottom=0.165, wspace=0.20)
    ax_s = fig.add_subplot(gs[0, 0])
    ax_d = fig.add_subplot(gs[0, 1])

    solved_count = sum(1 for spec in STRUCTURAL_CASES if get_case(chassis, submodels, spec) is not None)
    status = f"All {len(STRUCTURAL_CASES)}/6 Structural Cases Solved" if solved_count == len(STRUCTURAL_CASES) else f"Preliminary · {solved_count}/6 Structural Cases Solved"

    add_header_and_footer(
        fig,
        "Structural Stress Utilization & Resultant Deflection Audit",
        "Peak vs. 99.9th-percentile von Mises stress against governing alloy yield limits (left) and maximum static displacement with stiffness metrics (right)",
        status_text=status,
    )

    n_cases = len(STRUCTURAL_CASES)
    xs = np.arange(n_cases)
    bar_w = 0.34

    # ------------------------------------------------------------------
    # LEFT PANEL: Stress vs Governing Alloy Yield Strength
    # ------------------------------------------------------------------
    style_axes(ax_s, grid_axis="y")
    ax_s.set_title(
        "A.  Governing Alloy von Mises Stress vs. Yield Strength [MPa]",
        loc="left", fontsize=11.0, fontweight="bold", color=PALETTE["ink_primary"], pad=24,
    )

    stress_rows = []
    y_candidates = [160.0]
    for spec in STRUCTURAL_CASES:
        cdata = get_case(chassis, submodels, spec)
        if cdata is not None:
            mk, md = governing_material(cdata, "sf_yield_peak")
            if mk and md:
                pk_vm = float(md["max_vm_mpa"])
                p99_vm = float(md["p999_vm_mpa"])
                y_mpa = mat_yield(mk, md)
                m_lbl = mat_short(mk)
            else:
                pk_vm = float(cdata.get("max_vm_mpa", 0.0))
                p99_vm = float(cdata.get("p999_vm_mpa", 0.0))
                y_mpa = 355.0
                m_lbl = "S355J2H"
            per_mat = cdata.get("per_material") or {}
            max_mat_items = [
                (k, float(v.get("max_vm_mpa", 0.0)))
                for k, v in per_mat.items() if isinstance(v, dict)
            ]
            if max_mat_items:
                global_mk, global_pk = max(max_mat_items, key=lambda kv: kv[1])
                global_mat_lbl = mat_short(global_mk)
            else:
                global_pk = float(cdata.get("max_vm_mpa", pk_vm))
                global_mat_lbl = m_lbl
            util_pct = 100.0 * pk_vm / max(y_mpa, 1e-6)
            y_candidates.extend([pk_vm * 1.25, y_mpa * 1.22])
            stress_rows.append({
                "present": True, "spec": spec, "pk": pk_vm, "p99": p99_vm,
                "yield": y_mpa, "mat": m_lbl, "util": util_pct,
                "global_pk": global_pk, "global_mat": global_mat_lbl,
            })
        else:
            stress_rows.append({"present": False, "spec": spec})

    ymax_s = max(y_candidates)
    ax_s.set_ylim(0, ymax_s)
    ax_s.set_xlim(-0.62, n_cases - 0.38)

    for i, r in enumerate(stress_rows):
        if not r["present"]:
            ax_s.bar(i, ymax_s * 0.08, width=0.58, color=PALETTE["placeholder_bg"],
                     edgecolor=PALETTE["placeholder_border"], linestyle="--", linewidth=0.9, zorder=2)
            ax_s.text(i, ymax_s * 0.11, "Pending", ha="center", va="bottom",
                      fontsize=7.8, style="italic", color=PALETTE["ink_muted"])
            continue

        # Bars: Peak (left) and 99.9th (right)
        ax_s.bar(i - bar_w * 0.52, r["pk"], width=bar_w, color=PALETTE["navy"], zorder=3)
        ax_s.bar(i + bar_w * 0.52, r["p99"], width=bar_w, color=PALETTE["teal"], zorder=3)

        # Dotted vertical headroom indicator up to yield cap
        ax_s.plot([i, i], [max(r["pk"], r["p99"]), r["yield"]],
                  color=PALETTE["spine"], linestyle=":", linewidth=1.0, zorder=2)

        # Horizontal Yield Strength Marker Cap with end-ticks
        cap_half = 0.36
        ax_s.plot([i - cap_half, i + cap_half], [r["yield"], r["yield"]],
                  color=PALETTE["crimson"], linewidth=2.2, solid_capstyle="butt", zorder=4)
        tick_h = ymax_s * 0.014
        ax_s.plot([i - cap_half, i - cap_half], [r["yield"] - tick_h, r["yield"] + tick_h],
                  color=PALETTE["crimson"], linewidth=1.6, zorder=4)
        ax_s.plot([i + cap_half, i + cap_half], [r["yield"] - tick_h, r["yield"] + tick_h],
                  color=PALETTE["crimson"], linewidth=1.6, zorder=4)

        # Yield cap label & utilization pill cleanly above cap
        util_color = PALETTE["emerald"] if r["util"] <= 50.0 else (PALETTE["amber"] if r["util"] <= 80.0 else PALETTE["crimson"])
        ax_s.text(
            i, r["yield"] + ymax_s * 0.022,
            f"σy = {r['yield']:.0f} MPa\n{r['mat']}",
            ha="center", va="bottom", fontsize=7.6, fontweight="semibold",
            color=PALETTE["crimson"], linespacing=1.18, zorder=5,
        )

        # Stress values cleanly above the bar pair (ensure no collision with yield cap)
        bar_top = max(r["pk"], r["p99"])
        clearance = r["yield"] - bar_top
        if clearance > ymax_s * 0.14:
            # Place stress + utilization pill right above bars
            ax_s.text(
                i, bar_top + ymax_s * 0.018,
                f"{fmt_stress(r['pk'])} / {fmt_stress(r['p99'])}\n({r['util']:.1f}% σy)",
                ha="center", va="bottom", fontsize=7.6, fontweight="bold",
                color=PALETTE["ink_primary"], linespacing=1.22,
                bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="none", alpha=0.82),
                zorder=5,
            )
        else:
            # Compact label inside upper bar if close to yield cap
            ax_s.text(
                i, bar_top * 0.55,
                f"{fmt_stress(r['pk'])} / {fmt_stress(r['p99'])}\n({r['util']:.1f}%)",
                ha="center", va="center", fontsize=7.4, fontweight="bold",
                color="#FFFFFF", linespacing=1.18, zorder=6,
            )

    ax_s.set_xticks(xs)
    ax_s.set_xticklabels([s["axis_label"] for s in STRUCTURAL_CASES], fontsize=8.5, fontweight="semibold")
    ax_s.set_ylabel("von Mises Stress [MPa]", fontsize=9.8, fontweight="semibold", labelpad=6)

    # Panel A legend
    leg_s = [
        mpatches.Patch(color=PALETTE["navy"], label="Peak Nodal Stress"),
        mpatches.Patch(color=PALETTE["teal"], label="99.9th %ile Nominal"),
        plt.Line2D([0], [0], color=PALETTE["crimson"], lw=2.2, marker="|", markersize=7, label="Governing Alloy Yield (σy)"),
    ]
    ax_s.legend(
        handles=leg_s, loc="lower left", bbox_to_anchor=(0.0, 1.005),
        ncol=3, frameon=False, fontsize=7.9, handlelength=1.4, columnspacing=1.0,
    )

    # Subtle note for multi-material cases where another alloy has higher absolute MPa than governing alloy
    multi_notes = [
        f"{r['spec']['short']} {r['global_mat']} peak={r['global_pk']:.1f} MPa"
        for r in stress_rows if r["present"] and r["global_pk"] > r["pk"] + 0.5
    ]
    if multi_notes:
        ax_s.text(
            0.0, -0.145,
            "Note: Governing alloy = highest % of yield per case (" + "; ".join(multi_notes) + ").",
            transform=ax_s.transAxes, fontsize=7.4, color=PALETTE["ink_muted"], va="top", ha="left",
        )

    # ------------------------------------------------------------------
    # RIGHT PANEL: Maximum Resultant Deflection [mm] + Stiffness Callouts
    # ------------------------------------------------------------------
    style_axes(ax_d, grid_axis="y")
    ax_d.set_title(
        "B.  Maximum Resultant Deflection [mm] & Structural Stiffness",
        loc="left", fontsize=11.0, fontweight="bold", color=PALETTE["ink_primary"], pad=24,
    )

    disp_rows = []
    disp_vals = []
    for spec in STRUCTURAL_CASES:
        cdata = get_case(chassis, submodels, spec)
        if cdata is not None and cdata.get("max_disp_mm") is not None:
            dval = float(cdata["max_disp_mm"])
            disp_vals.append(dval)
            disp_rows.append({"present": True, "spec": spec, "disp": dval, "cdata": cdata})
        else:
            disp_rows.append({"present": False, "spec": spec})

    max_d = max(disp_vals) if disp_vals else 1.0
    # Leave generous top headroom for the stiffness KPI callout strip
    ymax_d = max(0.30, max_d * 1.48)
    ax_d.set_ylim(0, ymax_d)
    ax_d.set_xlim(-0.62, n_cases - 0.38)

    for i, r in enumerate(disp_rows):
        if not r["present"]:
            ax_d.bar(i, ymax_d * 0.08, width=0.54, color=PALETTE["placeholder_bg"],
                     edgecolor=PALETTE["placeholder_border"], linestyle="--", linewidth=0.9, zorder=2)
            ax_d.text(i, ymax_d * 0.105, "Pending", ha="center", va="bottom",
                      fontsize=7.8, style="italic", color=PALETTE["ink_muted"])
            continue

        bcol = PALETTE["navy"] if r["spec"]["group"] == "chassis" else PALETTE["teal"]
        ax_d.bar(i, r["disp"], width=0.54, color=bcol, alpha=0.93, zorder=3)
        ax_d.text(
            i, r["disp"] + ymax_d * 0.022,
            f"{fmt_disp(r['disp'])} mm",
            ha="center", va="bottom", fontsize=8.4, fontweight="bold",
            color=bcol, zorder=5,
        )

    # Vertical divider between chassis (LC1-LC4) and sub-models (LC6-LC7)
    ax_d.axvline(3.5, color=PALETTE["spine"], linestyle=":", linewidth=1.1, zorder=2)

    ax_d.set_xticks(xs)
    ax_d.set_xticklabels([s["axis_label"] for s in STRUCTURAL_CASES], fontsize=8.5, fontweight="semibold")
    ax_d.set_ylabel("Max Resultant Displacement [mm]", fontsize=9.8, fontweight="semibold", labelpad=6)

    leg_d = [
        mpatches.Patch(color=PALETTE["navy"], label="Full Chassis (S355J2H + Al 5754)"),
        mpatches.Patch(color=PALETTE["teal"], label="Component Sub-Models (LC6 / LC7)"),
    ]
    ax_d.legend(
        handles=leg_d, loc="lower left", bbox_to_anchor=(0.0, 1.005),
        ncol=2, frameon=False, fontsize=8.0, handlelength=1.4, columnspacing=1.2,
    )

    # Stiffness KPI callout card safely tucked into dedicated top headroom
    callout_lines = []
    chassis_disps = [r["disp"] for r in disp_rows if r["present"] and r["spec"]["group"] == "chassis"]
    if chassis_disps:
        callout_lines.append(f"Chassis Peak Deflection (solved LCs):  {fmt_disp(max(chassis_disps))} mm  (Sub-mm rigid spaceframe)")

    lc3_data = chassis.get("LC3") if isinstance(chassis.get("LC3"), dict) else None
    torsion = lc3_data.get("torsional_audit") if lc3_data else None
    if isinstance(torsion, dict) and torsion.get("torsional_stiffness_knm_per_deg") is not None:
        k_tor = float(torsion["torsional_stiffness_knm_per_deg"])
        twist_deg = float(torsion.get("chassis_twist_deg", 0.0))
        rl_drop = float(torsion.get("rl_pod_drop_mm", 0.0))
        callout_lines.append(
            f"LC3 Chassis Torsional Stiffness:  {k_tor:.2f} kN·m/deg  (Twist {twist_deg:.3f}°, RL drop {rl_drop:.3f} mm)"
        )
    else:
        callout_lines.append("LC3 Chassis Torsional Stiffness [kN·m/deg]:  Pending LC3 solve")

    lc1_data = chassis.get("LC1") if isinstance(chassis.get("LC1"), dict) else None
    if lc1_data and lc1_data.get("max_disp_mm") is not None:
        callout_lines.append(
            f"LC1 Soil-Plunge Mast Compliance:  {fmt_disp(float(lc1_data['max_disp_mm']))} mm @ 1,500 N thrust + 300 N snag"
        )

    ax_d.text(
        0.025, 0.965, "\n".join(callout_lines),
        transform=ax_d.transAxes, ha="left", va="top",
        fontsize=8.0, fontweight="semibold", color=PALETTE["ink_primary"], linespacing=1.48,
        bbox=dict(
            boxstyle="round,pad=0.52,rounding_size=0.28",
            facecolor=PALETTE["card_bg"], edgecolor=PALETTE["spine"], linewidth=0.95,
        ),
        zorder=6,
    )

    fig.savefig(out_path, dpi=300)
    plt.close(fig)


# ==============================================================================
# CHART 3: MODAL RESONANCE MARGIN (LC5)
# ==============================================================================

def make_chart_03_modal_resonance_margin(chassis, submodels, out_path):
    fig = plt.figure(figsize=(13.4, 7.6))
    ax = fig.add_axes([0.075, 0.13, 0.725, 0.70])

    model_info = chassis.get("model_info") if isinstance(chassis.get("model_info"), dict) else {}
    m_struct = float(model_info.get("modeled_structural_mass_kg", 84.86))
    m_sprung = float(model_info.get("total_sprung_mass_kg", 136.44))

    lc5 = chassis.get("LC5") if isinstance(chassis.get("LC5"), dict) else None
    modes = lc5.get("modes") if (lc5 and isinstance(lc5.get("modes"), list) and len(lc5.get("modes")) > 0) else []

    status = f"LC5 Complete · {len(modes)} Eigenmodes Solved" if modes else "Preliminary · Awaiting LC5 Modal Solve"

    add_header_and_footer(
        fig,
        "Structural Modal Analysis & Operating Resonance Separation Margin",
        f"Natural frequencies (Modes 1–6): Bare FEA structure ({m_struct:.1f} kg) vs. conservatively mass-loaded operational estimate ({m_sprung:.1f} kg)",
        status_text=status,
    )

    style_axes(ax, grid_axis="y")

    # Excitation bands (Hz)
    ex_wheel = 1.25
    ex_bump_hi = 5.0
    ex_plunge_hi = 8.0

    # Draw shaded excitation bands cleanly at bottom
    ax.axhspan(1.0, ex_plunge_hi, color="#FEF3C7", alpha=0.65, zorder=1)
    ax.axhspan(1.0, ex_bump_hi, color="#FED7AA", alpha=0.72, zorder=2)
    ax.axhline(ex_plunge_hi, color="#D97706", linestyle="--", linewidth=1.1, zorder=3)
    ax.axhline(ex_bump_hi, color="#EA580C", linestyle="-.", linewidth=1.2, zorder=3)
    ax.axhline(ex_wheel, color=PALETTE["crimson"], linestyle="-", linewidth=1.6, zorder=4)

    if not modes:
        ax.set_xlim(-0.6, 5.6)
        ax.set_ylim(0, 60.0)
        ax.set_xticks(range(6))
        ax.set_xticklabels([f"Mode {i}" for i in range(1, 7)], fontsize=9.2, fontweight="semibold")
        ax.set_ylabel("Natural Frequency [Hz]", fontsize=9.8, fontweight="semibold")
        ax.text(
            0.5, 0.56,
            "Awaiting LC5 CalculiX Frequency Extraction\n"
            "(results_chassis.json -> 'LC5.modes')\n\n"
            "Modes 1–6 bare vs. 136.4 kg mass-loaded bars and\n"
            "f₁,loaded / 5 Hz resonance separation margin will populate automatically.",
            transform=ax.transAxes, ha="center", va="center",
            fontsize=10.2, fontweight="semibold", color=PALETTE["ink_secondary"], linespacing=1.55,
            bbox=dict(
                boxstyle="round,pad=0.9,rounding_size=0.3",
                facecolor=PALETTE["placeholder_bg"], edgecolor=PALETTE["placeholder_border"],
                linestyle="--", linewidth=1.1,
            ),
            zorder=5,
        )
    else:
        modes_sorted = sorted(modes, key=lambda m: int(m.get("mode", 0)))[:6]
        n_m = len(modes_sorted)
        xs = np.arange(n_m)
        w = 0.35

        mass_scale = float(lc5.get("mass_loading_scale_factor", math.sqrt(m_struct / max(m_sprung, 1e-6))))
        f_bare = [float(m.get("freq_structural_hz", 0.0)) for m in modes_sorted]
        f_load = [
            float(m.get("freq_loaded_est_hz", fb * mass_scale))
            for m, fb in zip(modes_sorted, f_bare)
        ]

        ymax = max(max(f_bare), 30.0) * 1.24
        ax.set_xlim(-0.65, n_m - 0.35)
        ax.set_ylim(0, ymax)

        # Bars: Bare structural (lighter steel blue) vs Mass-loaded conservative estimate (deep navy)
        ax.bar(xs - w * 0.52, f_bare, width=w, color=PALETTE["navy_light"], edgecolor="none",
               label=f"Bare Structural FEA ({m_struct:.1f} kg)", zorder=3)
        ax.bar(xs + w * 0.52, f_load, width=w, color=PALETTE["navy"], edgecolor="none",
               label=f"Mass-Loaded Operational Est. ({m_sprung:.1f} kg, ×{mass_scale:.3f})", zorder=3)

        # Bar value labels
        for i, (fb, fl) in enumerate(zip(f_bare, f_load)):
            ax.text(i - w * 0.52, fb + ymax * 0.014, f"{fb:.1f}",
                    ha="center", va="bottom", fontsize=8.3, fontweight="semibold",
                    color=PALETTE["ink_secondary"], zorder=5)
            ax.text(i + w * 0.52, fl + ymax * 0.014, f"{fl:.1f}",
                    ha="center", va="bottom", fontsize=8.6, fontweight="bold",
                    color=PALETTE["ink_primary"], zorder=5)

        ax.set_xticks(xs)
        ax.set_xticklabels([f"Mode {int(m.get('mode', i + 1))}" for i, m in enumerate(modes_sorted)],
                           fontsize=9.3, fontweight="semibold")
        ax.set_ylabel("Natural Frequency [Hz]", fontsize=9.8, fontweight="semibold", labelpad=8)

        # Explicit double-headed vertical Separation Margin arrow on Mode 1 (from 5 Hz up to f1_loaded)
        f1_load = f_load[0]
        sep_ratio = f1_load / ex_bump_hi
        sep_plunge = f1_load / ex_plunge_hi
        arrow_x = 0.0 - w * 1.38  # Just left of Mode 1 bars

        if f1_load > ex_bump_hi + 3.0:
            ax.annotate(
                "", xy=(arrow_x, f1_load), xytext=(arrow_x, ex_bump_hi),
                arrowprops=dict(arrowstyle="<->", color=PALETTE["emerald"], lw=1.9, shrinkA=0, shrinkB=0),
                zorder=6,
            )
            ax.plot([arrow_x - 0.06, 0.0 + w * 0.52], [f1_load, f1_load],
                    color=PALETTE["emerald"], linestyle=":", linewidth=1.0, zorder=5)

        # Executive Separation Margin KPI Card in guaranteed open upper-left space
        margin_pass = sep_ratio >= 3.0
        m_col = PALETTE["emerald"] if margin_pass else PALETTE["amber"]
        m_bg = PALETTE["emerald_bg"] if margin_pass else PALETTE["amber_bg"]
        m_bd = PALETTE["emerald_border"] if margin_pass else PALETTE["amber_border"]

        kpi_txt = (
            f"RESONANCE SEPARATION MARGIN\n"
            f"f₁,loaded / 5 Hz  =  {sep_ratio:.1f}×   (Mode 1 = {f1_load:.1f} Hz)\n"
            f"f₁,loaded / 8 Hz Plunge  =  {sep_plunge:.1f}×\n"
            f"{'PASS · Well above off-road excitation band' if margin_pass else 'WARNING · Close to excitation band'}"
        )
        ax.text(
            0.025, 0.96, kpi_txt,
            transform=ax.transAxes, ha="left", va="top",
            fontsize=8.5, fontweight="bold", color=m_col, linespacing=1.48,
            bbox=dict(boxstyle="round,pad=0.60,rounding_size=0.28", facecolor=m_bg, edgecolor=m_bd, linewidth=1.1),
            zorder=7,
        )

        ax.legend(
            loc="lower right", bbox_to_anchor=(1.0, 1.01),
            ncol=2, frameon=False, fontsize=8.5, handlelength=1.4, columnspacing=1.4,
        )

    # Dedicated clean right-hand side panel for Operating Excitation Bands & NVH Notes
    # (Eliminates any possibility of vertical crowding inside the 0–8 Hz band!)
    side_ax = fig.add_axes([0.818, 0.13, 0.148, 0.70])
    side_ax.set_axis_off()

    side_ax.add_patch(
        mpatches.FancyBboxPatch(
            (0.0, 0.0), 1.0, 1.0,
            boxstyle="round,pad=0.02,rounding_size=0.04",
            facecolor=PALETTE["card_bg"], edgecolor=PALETTE["spine"], linewidth=0.9,
            transform=side_ax.transAxes,
        )
    )
    side_ax.text(
        0.08, 0.94, "OPERATING\nEXCITATION BANDS",
        transform=side_ax.transAxes, ha="left", va="top",
        fontsize=8.4, fontweight="bold", color=PALETTE["ink_primary"], linespacing=1.25,
    )

    band_items = [
        ("#FEF3C7", "#D97706", "Soil Plunge Drive", "1.0 – 8.0 Hz", "Leadscrew & probe stroke"),
        ("#FED7AA", "#EA580C", "Off-Road Furrow / Bump", "1.0 – 5.0 Hz", "Field terrain harmonic"),
        ("#FEE2E2", "#DC2626", "Wheel Rev @ 75 RPM", "1.25 Hz", "1st-order tire rotation"),
    ]
    y_cur = 0.805
    for bg, border, name, freq_str, note in band_items:
        side_ax.add_patch(
            mpatches.FancyBboxPatch(
                (0.07, y_cur - 0.155), 0.86, 0.155,
                boxstyle="round,pad=0.015,rounding_size=0.03",
                facecolor=bg, edgecolor=border, linewidth=1.0,
                transform=side_ax.transAxes,
            )
        )
        side_ax.text(0.12, y_cur - 0.028, name, transform=side_ax.transAxes,
                     ha="left", va="top", fontsize=7.7, fontweight="bold", color=PALETTE["ink_primary"])
        side_ax.text(0.12, y_cur - 0.080, freq_str, transform=side_ax.transAxes,
                     ha="left", va="top", fontsize=8.3, fontweight="bold", color=border)
        side_ax.text(0.12, y_cur - 0.125, note, transform=side_ax.transAxes,
                     ha="left", va="top", fontsize=6.9, color=PALETTE["ink_secondary"])
        y_cur -= 0.205

    # Mass-scaling engineering note at bottom of side panel
    scale_val = math.sqrt(m_struct / max(m_sprung, 1e-6))
    side_ax.text(
        0.08, 0.155,
        f"Conservative Scaling\n"
        f"f_load = f_bare · √(m₀/m)\n"
        f"m₀ = {m_struct:.1f} kg (FEA)\n"
        f"m  = {m_sprung:.1f} kg (Sprung)\n"
        f"Factor = {scale_val:.3f}",
        transform=side_ax.transAxes, ha="left", va="top",
        fontsize=7.1, color=PALETTE["ink_muted"], linespacing=1.42,
    )

    # Mark 8 Hz excitation ceiling cleanly with a crisp opaque pill so dark Mode 6 bar never obscures it
    ax.annotate(
        "Excitation ceiling (8 Hz)",
        xy=(0.992, ex_plunge_hi), xycoords=("axes fraction", "data"),
        xytext=(0, 5), textcoords="offset points",
        ha="right", va="bottom", fontsize=7.4, fontweight="bold", color="#B45309",
        bbox=dict(boxstyle="round,pad=0.22,rounding_size=0.2", facecolor="#FFFFFF", edgecolor="#FCD34D", alpha=0.94, linewidth=0.8),
        zorder=7,
    )

    fig.savefig(out_path, dpi=300)
    plt.close(fig)


# ==============================================================================
# CHART 4: VERIFICATION & CREDIBILITY AUDIT (EQUILIBRIUM + CONVERGENCE + AXLE)
# ==============================================================================

def _collect_convergence_entries(chassis, submodels):
    """Collect Coarse vs Fine C3D10 convergence metrics for LC1, LC6, LC7."""
    entries = []

    # LC1 Chassis convergence (either embedded dict or LC1 vs LC1_Fine)
    lc1 = chassis.get("LC1") if isinstance(chassis.get("LC1"), dict) else None
    lc1_fine = chassis.get("LC1_Fine") if isinstance(chassis.get("LC1_Fine"), dict) else None
    if lc1 and isinstance(lc1.get("convergence"), dict):
        c = lc1["convergence"]
        entries.append({
            "label": "LC1 Chassis",
            "coarse_nodes": int(c.get("coarse_nodes", 0)),
            "fine_nodes": int(c.get("fine_nodes", 0)),
            "disp_pct": float(c.get("disp_delta_pct", 0.0)),
            "stress_pct": float(c.get("p999_stress_delta_pct", 0.0)),
        })
    elif lc1 and lc1_fine:
        n1 = int(lc1.get("mesh_nodes", 0))
        n2 = int(lc1_fine.get("mesh_nodes", 0))
        coarse, fine = (lc1, lc1_fine) if n1 <= n2 else (lc1_fine, lc1)
        cn, fn = int(coarse.get("mesh_nodes", 0)), int(fine.get("mesh_nodes", 0))
        cd, fd = float(coarse.get("max_disp_mm", 0.0)), float(fine.get("max_disp_mm", 0.0))
        cs, fs = float(coarse.get("p999_vm_mpa", 0.0)), float(fine.get("p999_vm_mpa", 0.0))
        entries.append({
            "label": "LC1 Chassis",
            "coarse_nodes": cn,
            "fine_nodes": fn,
            "disp_pct": round(100.0 * abs(fd - cd) / max(fd, 1e-6), 2),
            "stress_pct": round(100.0 * abs(fs - cs) / max(fs, 1e-6), 2),
        })

    # LC6 & LC7 submodels convergence
    for cid, nice in (("LC6", "LC6 Z-Probe"), ("LC7", "LC7 Drive Axle")):
        cd = submodels.get(cid) if isinstance(submodels.get(cid), dict) else None
        conv = cd.get("convergence") if cd else None
        if isinstance(conv, dict) and conv.get("disp_delta_pct") is not None:
            entries.append({
                "label": nice,
                "coarse_nodes": int(conv.get("coarse_nodes", 0)),
                "fine_nodes": int(conv.get("fine_nodes", 0)),
                "disp_pct": float(conv.get("disp_delta_pct", 0.0)),
                "stress_pct": float(conv.get("p999_stress_delta_pct", 0.0)),
            })

    return entries


def make_chart_04_verification_audit(chassis, submodels, out_path):
    fig = plt.figure(figsize=(14.8, 8.2))
    gs = GridSpec(2, 2, width_ratios=[1.05, 1.0], height_ratios=[1.05, 1.0],
                  left=0.065, right=0.965, top=0.79, bottom=0.155, wspace=0.32, hspace=0.48)

    ax_eq = fig.add_subplot(gs[:, 0])
    ax_conv = fig.add_subplot(gs[0, 1])
    ax_ana = fig.add_subplot(gs[1, 1])

    # Collect Equilibrium Audit cases
    eq_rows = []
    skipped_no_rf = []
    for spec in STRUCTURAL_CASES:
        cdata = get_case(chassis, submodels, spec)
        if cdata is None:
            continue
        app_vec = cdata.get("applied_net_force_N")
        reac = cdata.get("reactions")
        if isinstance(app_vec, list) and len(app_vec) == 3 and isinstance(reac, dict) and reac.get("R_mag_N") is not None:
            f_mag = math.sqrt(sum(float(v) ** 2 for v in app_vec))
            r_mag = float(reac["R_mag_N"])
            if cdata.get("equilibrium_error_pct") is not None:
                err_pct = float(cdata["equilibrium_error_pct"])
            else:
                rx = float(reac.get("Rx_N", 0.0))
                ry = float(reac.get("Ry_N", 0.0))
                rz = float(reac.get("Rz_N", 0.0))
                res = math.sqrt((app_vec[0] + rx) ** 2 + (app_vec[1] + ry) ** 2 + (app_vec[2] + rz) ** 2)
                err_pct = round(100.0 * res / max(f_mag, 100.0), 3)
            eq_rows.append({
                "spec": spec,
                "f_mag": f_mag,
                "r_mag": r_mag,
                "err_pct": err_pct,
            })
        else:
            skipped_no_rf.append(spec["short"])

    conv_entries = _collect_convergence_entries(chassis, submodels)
    lc7 = submodels.get("LC7") if isinstance(submodels.get("LC7"), dict) else None
    ana_check = lc7.get("analytical_hand_check") if lc7 else None
    has_ana = isinstance(ana_check, dict) and ana_check.get("analytical_vm_at_bearing_mpa") is not None

    n_checks = (1 if eq_rows else 0) + (1 if conv_entries else 0) + (1 if has_ana else 0)
    status = "Complete Verification Suite" if (len(eq_rows) >= 4 and len(conv_entries) >= 2 and has_ana) else f"Preliminary · {len(eq_rows)} Equilibrium · {len(conv_entries)} Convergence"

    add_header_and_footer(
        fig,
        "Solver Verification, Mesh Convergence & Analytical Credibility Audit",
        "Independent numerical sanity checks: global force equilibrium (ΣF vs. CalculiX ΣR), C3D10 mesh independence, and closed-form shaft mechanics",
        status_text=status,
    )

    # ------------------------------------------------------------------
    # LEFT PANEL: Static Equilibrium Audit
    # ------------------------------------------------------------------
    style_axes(ax_eq, grid_axis="y")
    ax_eq.set_title(
        "A.  Static Equilibrium Audit: Applied Load |ΣF| vs. CalculiX Reaction |ΣR|",
        loc="left", fontsize=10.8, fontweight="bold", color=PALETTE["ink_primary"], pad=24,
    )

    if not eq_rows:
        ax_eq.text(
            0.5, 0.5, "Awaiting static solver equilibrium data",
            transform=ax_eq.transAxes, ha="center", va="center",
            fontsize=10.0, style="italic", color=PALETTE["ink_muted"],
        )
        ax_eq.set_xticks([])
    else:
        xs = np.arange(len(eq_rows))
        w = 0.34
        f_vals = [r["f_mag"] for r in eq_rows]
        r_vals = [r["r_mag"] for r in eq_rows]
        ymax_eq = max(max(f_vals), max(r_vals), 500.0) * 1.28

        ax_eq.bar(xs - w * 0.52, f_vals, width=w, color=PALETTE["navy"], label="Applied Net Force |ΣF| [N]", zorder=3)
        ax_eq.bar(xs + w * 0.52, r_vals, width=w, color=PALETTE["teal"], label="CalculiX Reaction |ΣR| [N]", zorder=3)

        ax_eq.set_ylim(0, ymax_eq)
        ax_eq.set_xlim(-0.62, len(eq_rows) - 0.38)
        ax_eq.set_xticks(xs)
        ax_eq.set_xticklabels([r["spec"]["axis_label"] for r in eq_rows], fontsize=8.8, fontweight="semibold")
        ax_eq.set_ylabel("Resultant Force Magnitude [N]", fontsize=9.8, fontweight="semibold", labelpad=6)
        ax_eq.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))

        for i, r in enumerate(eq_rows):
            top = max(r["f_mag"], r["r_mag"])
            ax_eq.text(
                i - w * 0.56, r["f_mag"] + ymax_eq * 0.012,
                f"{r['f_mag']:,.0f}", ha="center", va="bottom",
                fontsize=7.0, fontweight="semibold", color=PALETTE["navy"],
            )
            ax_eq.text(
                i + w * 0.56, r["r_mag"] + ymax_eq * 0.012,
                f"{r['r_mag']:,.0f}", ha="center", va="bottom",
                fontsize=7.0, fontweight="semibold", color=PALETTE["teal"],
            )

            # Equilibrium error pill above bar pair
            err = r["err_pct"]
            if err <= 2.0:
                ebg, efg, ebd = PALETTE["emerald_bg"], PALETTE["emerald"], PALETTE["emerald_border"]
                tag = f"Δ {err:.2f}% ✓"
            elif err <= 5.0:
                ebg, efg, ebd = PALETTE["teal_soft"], "#0F766E", "#5EEAD4"
                tag = f"Δ {err:.2f}% ✓"
            else:
                ebg, efg, ebd = PALETTE["amber_bg"], PALETTE["amber"], PALETTE["amber_border"]
                tag = f"Δ {err:.2f}%"

            ax_eq.text(
                i, top + ymax_eq * 0.068, tag,
                ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=efg,
                bbox=dict(boxstyle="round,pad=0.25,rounding_size=0.25", facecolor=ebg, edgecolor=ebd, linewidth=0.9),
                zorder=5,
            )

        ax_eq.legend(
            loc="lower left", bbox_to_anchor=(0.0, 1.005),
            ncol=2, frameon=False, fontsize=8.3, handlelength=1.4, columnspacing=1.2,
        )

        note_parts = ["Global 3D vector equilibrium residual: ‖ΣF + ΣR‖ / ‖ΣF‖ (target < 5%)"]
        if skipped_no_rf:
            note_parts.append(f"No RF TOTALS: {', '.join(skipped_no_rf)}")
        ax_eq.text(
            0.0, -0.125, "  ·  ".join(note_parts),
            transform=ax_eq.transAxes, fontsize=7.3, color=PALETTE["ink_muted"], va="top", ha="left",
        )

    # ------------------------------------------------------------------
    # TOP-RIGHT PANEL: Coarse vs Fine C3D10 Mesh Convergence
    # ------------------------------------------------------------------
    style_axes(ax_conv, grid_axis="y")
    ax_conv.set_title(
        "B.  Mesh Convergence Audit (Coarse vs. Fine C3D10 Δ%)",
        loc="left", fontsize=10.5, fontweight="bold", color=PALETTE["ink_primary"], pad=20,
    )

    if not conv_entries:
        ax_conv.set_xticks([])
        ax_conv.set_yticks([])
        ax_conv.text(
            0.5, 0.5,
            "Awaiting Coarse vs. Fine Mesh Convergence Audits\n"
            "(LC1 Fine Mesh · LC6 Z-Probe · LC7 Drive Axle)",
            transform=ax_conv.transAxes, ha="center", va="center",
            fontsize=8.8, style="italic", color=PALETTE["ink_muted"], linespacing=1.45,
            bbox=dict(boxstyle="round,pad=0.6", facecolor=PALETTE["placeholder_bg"],
                      edgecolor=PALETTE["placeholder_border"], linestyle="--", linewidth=0.9),
        )
    else:
        xc = np.arange(len(conv_entries))
        wc = 0.32
        d_pcts = [e["disp_pct"] for e in conv_entries]
        s_pcts = [e["stress_pct"] for e in conv_entries]
        ymax_c = max(max(d_pcts), max(s_pcts), 6.0) * 1.38

        # Shaded convergence acceptance zone (< 5%)
        ax_conv.axhspan(0, 5.0, color=PALETTE["emerald_bg"], alpha=0.65, zorder=0)
        ax_conv.axhline(5.0, color=PALETTE["emerald"], linestyle="--", linewidth=1.2, zorder=2)
        ax_conv.annotate(
            "5% Engineering Convergence Target",
            xy=(1.0, 5.0), xycoords=("axes fraction", "data"),
            xytext=(-4, 3.5), textcoords="offset points",
            ha="right", va="bottom", fontsize=7.4, fontweight="semibold", color=PALETTE["emerald"],
        )

        ax_conv.bar(xc - wc * 0.52, d_pcts, width=wc, color=PALETTE["navy"], label="Max Disp. Δ%", zorder=3)
        ax_conv.bar(xc + wc * 0.52, s_pcts, width=wc, color=PALETTE["teal"], label="99.9th Stress Δ%", zorder=3)

        for i, e in enumerate(conv_entries):
            ax_conv.text(i - wc * 0.52, e["disp_pct"] + ymax_c * 0.025, f"{e['disp_pct']:.2f}%",
                         ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=PALETTE["navy"])
            ax_conv.text(i + wc * 0.52, e["stress_pct"] + ymax_c * 0.025, f"{e['stress_pct']:.2f}%",
                         ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=PALETTE["teal"])

        def _fmt_k(n):
            return f"{n/1000.0:.0f}k" if n >= 1000 else str(n)

        ax_conv.set_ylim(0, ymax_c)
        ax_conv.set_xlim(-0.58, len(conv_entries) - 0.42)
        ax_conv.set_xticks(xc)
        ax_conv.set_xticklabels(
            [f"{e['label']}\n({_fmt_k(e['coarse_nodes'])} → {_fmt_k(e['fine_nodes'])} nodes)" for e in conv_entries],
            fontsize=8.0, fontweight="semibold",
        )
        ax_conv.set_ylabel("Mesh Sensitivity Δ [%]", fontsize=9.2, fontweight="semibold")
        ax_conv.legend(
            loc="lower left", bbox_to_anchor=(0.0, 1.005),
            ncol=2, frameon=False, fontsize=7.9, handlelength=1.4,
        )

    # ------------------------------------------------------------------
    # BOTTOM-RIGHT PANEL: LC7 Ø25 mm C45 Axle Analytical Hand-Check vs 3D FEA
    # ------------------------------------------------------------------
    style_axes(ax_ana, grid_axis="x")
    ax_ana.set_title(
        "C.  LC7 Ø25 mm C45 Axle: Closed-Form Hand-Check vs. 3D FEA",
        loc="left", fontsize=10.5, fontweight="bold", color=PALETTE["ink_primary"], pad=14,
    )

    if not has_ana:
        ax_ana.set_xticks([])
        ax_ana.set_yticks([])
        ax_ana.text(
            0.5, 0.5,
            "Awaiting LC7 Ø25 mm C45 Drive Axle Sub-Model\n"
            "(results_submodels.json -> 'LC7.analytical_hand_check')",
            transform=ax_ana.transAxes, ha="center", va="center",
            fontsize=8.8, style="italic", color=PALETTE["ink_muted"], linespacing=1.45,
            bbox=dict(boxstyle="round,pad=0.6", facecolor=PALETTE["placeholder_bg"],
                      edgecolor=PALETTE["placeholder_border"], linestyle="--", linewidth=0.9),
        )
    else:
        vm_ana = float(ana_check["analytical_vm_at_bearing_mpa"])
        sf_ana = float(ana_check.get("analytical_sf_c45", 430.0 / max(vm_ana, 1e-6)))
        mb_nm = float(ana_check.get("bending_moment_at_outer_bearing_nm", 0.0))
        sig_b = float(ana_check.get("bending_stress_mpa", 0.0))
        tau_t = float(ana_check.get("torsional_shear_mpa", 0.0))

        c45_mat = (lc7.get("per_material") or {}).get("C45_Steel", {})
        c45_yield = mat_yield("C45_Steel", c45_mat)
        vm_fea_p999 = float(c45_mat.get("p999_vm_mpa", lc7.get("p999_vm_mpa", 0.0)))
        vm_fea_peak = float(c45_mat.get("max_vm_mpa", lc7.get("max_vm_mpa", 0.0)))
        sf_fea_p999 = c45_yield / max(vm_fea_p999, 1e-6)
        sf_fea_peak = c45_yield / max(vm_fea_peak, 1e-6)

        labels_a = [
            "Analytical Hand-Check\n(Solid Ø25 Shaft Theory)",
            "3D C3D10 FEA Nominal\n(C45 99.9th Percentile)",
            "3D C3D10 FEA Peak\n(Incl. Keyway / Fillet SCF)",
        ]
        vals_a = [vm_ana, vm_fea_p999, vm_fea_peak]
        sfs_a = [sf_ana, sf_fea_p999, sf_fea_peak]
        cols_a = [PALETTE["indigo"], PALETTE["teal"], PALETTE["navy"]]

        ya = np.arange(len(labels_a))[::-1]
        xmax_a = max(max(vals_a) * 1.48, c45_yield * 1.15)
        ax_ana.set_xlim(0, xmax_a)
        ax_ana.set_ylim(-0.55, len(labels_a) - 0.35)

        ax_ana.barh(ya, vals_a, height=0.52, color=cols_a, alpha=0.94, zorder=3)

        # C45 Yield Limit vertical line
        ax_ana.axvline(c45_yield, color=PALETTE["crimson"], linestyle="--", linewidth=1.5, zorder=4)
        ax_ana.annotate(
            f"C45 Yield\n{c45_yield:.0f} MPa",
            xy=(c45_yield, 1.0), xycoords=("data", "axes fraction"),
            xytext=(-5, -4), textcoords="offset points",
            ha="right", va="top", fontsize=7.6, fontweight="bold", color=PALETTE["crimson"],
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="none", alpha=0.85),
        )

        for y_i, val, sf, col in zip(ya, vals_a, sfs_a, cols_a):
            ax_ana.text(
                val + xmax_a * 0.015, y_i,
                f"{val:.1f} MPa  (SF {sf:.2f}×)",
                va="center", ha="left", fontsize=8.2, fontweight="bold", color=col,
            )

        ax_ana.set_yticks(ya)
        ax_ana.set_yticklabels(labels_a, fontsize=8.0, fontweight="semibold")
        ax_ana.set_xlabel("von Mises Equivalent Stress [MPa]", fontsize=9.2, fontweight="semibold")

        # Correlation footnote below Panel C
        ratio_nom = 100.0 * (vm_fea_p999 - vm_ana) / max(vm_ana, 1e-6)
        ax_ana.text(
            0.0, -0.32,
            f"Beam-torsion check @ outer UCF205: M_b={mb_nm:.1f} N·m (σ_b={sig_b:.1f} MPa), "
            f"T=95.0 N·m (τ={tau_t:.1f} MPa)\n3D FEA Nominal vs. Analytical Theory: {ratio_nom:+.1f}%",
            transform=ax_ana.transAxes, fontsize=7.2, color=PALETTE["ink_muted"], va="top", ha="left",
            linespacing=1.35,
        )

    fig.savefig(out_path, dpi=300)
    plt.close(fig)


# ==============================================================================
# MAIN ENTRYPOINT
# ==============================================================================

def generate_all_charts(chassis_json=DEFAULT_CHASSIS_JSON, submodels_json=DEFAULT_SUBMODELS_JSON, out_dir=DEFAULT_OUT_DIR):
    configure_rcparams()
    os.makedirs(out_dir, exist_ok=True)

    chassis = load_json_safe(chassis_json)
    submodels = load_json_safe(submodels_json)

    outputs = [
        ("chart_01_safety_factor_dashboard.png", make_chart_01_safety_factor_dashboard),
        ("chart_02_stress_and_deflection.png", make_chart_02_stress_and_deflection),
        ("chart_03_modal_resonance_margin.png", make_chart_03_modal_resonance_margin),
        ("chart_04_verification_audit.png", make_chart_04_verification_audit),
    ]

    generated = []
    for fname, builder in outputs:
        out_path = os.path.join(out_dir, fname)
        builder(chassis, submodels, out_path)
        size_kb = os.path.getsize(out_path) / 1024.0
        print(f"[OK] Saved {out_path} ({size_kb:.1f} KB)")
        generated.append(out_path)

    return generated


def main():
    parser = argparse.ArgumentParser(description="Generate publication-grade FEA V4 executive charts.")
    parser.add_argument("--chassis-json", default=DEFAULT_CHASSIS_JSON, help="Path to results_chassis.json")
    parser.add_argument("--submodels-json", default=DEFAULT_SUBMODELS_JSON, help="Path to results_submodels.json")
    parser.add_argument("--out-dir", default=DEFAULT_OUT_DIR, help="Output directory for 300-DPI PNG charts")
    args = parser.parse_args()
    generate_all_charts(args.chassis_json, args.submodels_json, args.out_dir)


if __name__ == "__main__":
    main()
