#!/usr/bin/env python3
"""
High-resolution multi-angle 3D renderer for Kret Pomiarowy V3 Redesign.
Generates:
  1. Overview 4-panel (Isometric, Side, Front, Top) with dimension annotations
  2. Detail 3-panel close-ups (Z-Mast TR20x4 & Bronze Nut, Direct-Drive 1016WZ + Thick ATV Wheel, Cup X-Axis TR8x4 & 7-in-1)
"""

import os
import sys

os.environ["MPLCONFIGDIR"] = "/tmp/mpl"
if "/usr/lib/freecad-python3/lib" not in sys.path:
    sys.path.append("/usr/lib/freecad-python3/lib")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import FreeCAD as App
import Part
import build_kret_v3


def tessellate_doc(doc, deflection=2.5, max_tris_per_obj=1800):
    items = []
    for obj in doc.Objects:
        if not obj.isDerivedFrom("Part::Feature") or obj.Shape.isNull():
            continue
        rgb = getattr(obj, "VisualColor", [0.6, 0.6, 0.65])
        trans = int(getattr(obj, "VisualTransparency", 0))
        alpha = max(0.18, 1.0 - trans / 100.0)
        verts, faces = obj.Shape.tessellate(deflection)
        if not faces:
            continue
        v = np.array([(p.x, p.y, p.z) for p in verts], dtype=np.float32)
        f = np.array(faces, dtype=np.int32)
        if len(f) > max_tris_per_obj:
            idx = np.linspace(0, len(f) - 1, max_tris_per_obj, dtype=np.int32)
            f = f[idx]
        polys = v[f]
        # Simple directional shading for crisp 3D depth perception
        v0, v1, v2 = polys[:, 0], polys[:, 1], polys[:, 2]
        normals = np.cross(v1 - v0, v2 - v0)
        norms = np.linalg.norm(normals, axis=1, keepdims=True)
        norms[norms < 1e-6] = 1.0
        normals = normals / norms
        light = np.array([0.45, -0.55, 0.70])
        light = light / np.linalg.norm(light)
        shade = 0.45 + 0.55 * np.abs(np.dot(normals, light))
        base = np.array(rgb[:3], dtype=np.float32)
        face_colors = np.zeros((len(f), 4), dtype=np.float32)
        face_colors[:, :3] = np.clip(base[None, :] * shade[:, None], 0.0, 1.0)
        face_colors[:, 3] = alpha
        items.append((obj.Name, polys, face_colors))
    return items


def render_all(doc, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    items = tessellate_doc(doc)

    # 1. 4-panel overview
    fig = plt.figure(figsize=(18, 14), facecolor="#f7f8fa")
    views = [
        ("ISOMETRIC — Kret Pomiarowy V3 Redesign", 22, -52),
        ("SIDE VIEW (Y-Front/Rear, Z-Up) — Elevated Chassis & Z-Mast", 0, 0),
        ("FRONT VIEW (X-Width, Z-Up) — Thick ATV 145/70-6 & Tall Cage", 0, -90),
        ("TOP VIEW (X-Width, Y-Length) — Direct Drive & X-Cup Bay", 88, -90),
    ]
    for idx, (title, elev, azim) in enumerate(views, 1):
        ax = fig.add_subplot(2, 2, idx, projection="3d", facecolor="#f7f8fa")
        for _, polys, fcols in items:
            pc = Poly3DCollection(polys, facecolors=fcols, edgecolor="none", linewidth=0.05)
            ax.add_collection3d(pc)
        ax.set_xlim(-520, 520)
        ax.set_ylim(-560, 560)
        ax.set_zlim(0, 1340)
        ax.set_box_aspect([1040, 1120, 1340])
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title, fontsize=11, fontweight="bold", pad=8)
        ax.set_xlabel("X [mm]")
        ax.set_ylabel("Y [mm]")
        ax.set_zlabel("Z [mm]")
    plt.tight_layout()
    p1 = os.path.join(out_dir, "kret_v3_overview.png")
    plt.savefig(p1, dpi=130)
    plt.close(fig)
    print(f"Rendered: {p1}")

    # 2. 3-panel engineering close-ups
    fig2 = plt.figure(figsize=(18, 7), facecolor="#f7f8fa")
    details = [
        ("DETAIL 1: Z-Mast TR20x4, Bronze Nut, BK12/BF12 & TR8x2 Plunger", (-150, 150), (-150, 110), (260, 1310), 14, -35),
        ("DETAIL 2: Direct-Drive 1016WZ + GH 28/38 + UCF205 + ATV 145/70-6", (0, 500), (140, 540), (0, 380), 18, -55),
        ("DETAIL 3: Measuring Cup X-Axis TR8x4, MGN12H, NA27 & 7-in-1", (-230, 260), (-60, 140), (140, 360), 16, -65),
    ]
    for idx, (title, xl, yl, zl, elev, azim) in enumerate(details, 1):
        ax = fig2.add_subplot(1, 3, idx, projection="3d", facecolor="#f7f8fa")
        for _, polys, fcols in items:
            # Filter quickly by bounding box
            mn = polys.min(axis=(0, 1))
            mx = polys.max(axis=(0, 1))
            if mx[0] < xl[0] or mn[0] > xl[1] or mx[1] < yl[0] or mn[1] > yl[1] or mx[2] < zl[0] or mn[2] > zl[1]:
                continue
            pc = Poly3DCollection(polys, facecolors=fcols, edgecolor="none", linewidth=0.05)
            ax.add_collection3d(pc)
        ax.set_xlim(*xl)
        ax.set_ylim(*yl)
        ax.set_zlim(*zl)
        ax.set_box_aspect([xl[1]-xl[0], yl[1]-yl[0], zl[1]-zl[0]])
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_xlabel("X [mm]")
        ax.set_ylabel("Y [mm]")
        ax.set_zlabel("Z [mm]")
    plt.tight_layout()
    p2 = os.path.join(out_dir, "kret_v3_details.png")
    plt.savefig(p2, dpi=130)
    plt.close(fig2)
    print(f"Rendered: {p2}")
    return p1, p2


if __name__ == "__main__":
    doc, _, _ = build_kret_v3.build_all(save_files=False)
    out_dir = os.path.join(PROJECT_DIR, "renders_v3")
    render_all(doc, out_dir)
