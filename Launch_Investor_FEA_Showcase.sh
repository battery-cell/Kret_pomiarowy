#!/usr/bin/env bash
# ==============================================================================
# Kret Pomiarowy V4 — One-Click Linux Investor FEA Showcase Launcher
# Auto-discovers FreeCAD AppImage, Flatpak, Snap, or system binary, opens the
# Full FEA Suite, and boots the floating dark-mode Investor Control Panel.
# Falls back to the Zero-Install HTML5 Investor Presentation if FreeCAD is absent.
# ==============================================================================

set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SUITE="$ROOT/Kret_Pomiarowy_V4_Full_FEA_Suite.FCStd"
BOOT="$ROOT/fea_v4/boot_investor_fea.py"
HTML="$ROOT/Kret_Pomiarowy_V4_Investor_Presentation.html"

echo "========================================================================"
echo "  Kret Pomiarowy V4 — Full Multi-Material FEA Showcase (Linux)"
echo "========================================================================"

LAUNCH_CMD=()

# 1. Explicit FREECAD_BIN override
if [[ -n "${FREECAD_BIN:-}" && -x "${FREECAD_BIN}" ]]; then
    LAUNCH_CMD=("${FREECAD_BIN}")
fi

# 2. Search for FreeCAD AppImage (preferred on Linux for bundled VTK/CalculiX/Gmsh)
if [[ ${#LAUNCH_CMD[@]} -eq 0 ]]; then
    for search_dir in "$ROOT" "$HOME/Applications" "$HOME/Downloads" "$HOME" "/opt"; do
        [[ -d "$search_dir" ]] || continue
        while IFS= read -r ai; do
            if [[ -x "$ai" ]]; then
                LAUNCH_CMD=("$ai")
                break 2
            fi
        done < <(find "$search_dir" -maxdepth 2 -type f -iname "*FreeCAD*.AppImage" 2>/dev/null | sort -r)
    done
fi

# 3. Check Flatpak
if [[ ${#LAUNCH_CMD[@]} -eq 0 ]] && command -v flatpak >/dev/null 2>&1; then
    if flatpak info org.freecad.FreeCAD >/dev/null 2>&1; then
        LAUNCH_CMD=(flatpak run org.freecad.FreeCAD)
    elif flatpak info org.freecadweb.FreeCAD >/dev/null 2>&1; then
        LAUNCH_CMD=(flatpak run org.freecadweb.FreeCAD)
    fi
fi

# 4. Check Snap or system PATH
if [[ ${#LAUNCH_CMD[@]} -eq 0 ]]; then
    for bin_name in FreeCAD freecad /snap/bin/freecad; do
        if command -v "$bin_name" >/dev/null 2>&1; then
            LAUNCH_CMD=("$(command -v "$bin_name")")
            break
        fi
    done
fi

if [[ ${#LAUNCH_CMD[@]} -gt 0 ]]; then
    echo "[OK] Found FreeCAD: ${LAUNCH_CMD[*]}"
    echo "[..] Launching live 3D FEA Showcase + Investor Control Panel..."
    nohup "${LAUNCH_CMD[@]}" "$SUITE" "$BOOT" >/dev/null 2>&1 &
    exit 0
fi

echo "[INFO] FreeCAD not found on this Linux machine."
echo "       Opening the Zero-Install Interactive Investor Presentation in your browser..."
if [[ -f "$HTML" ]] && command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$HTML" >/dev/null 2>&1 &
fi
echo "Install FreeCAD 1.0+ AppImage from https://www.freecad.org to run the live rotatable 3D showcase."
