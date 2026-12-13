#!/usr/bin/env bash
# ==============================================================================
# Kret Pomiarowy V4 — One-Click macOS Investor FEA Showcase Launcher
# Double-click this file in Finder to boot FreeCAD + Live FEA Control Panel.
# Falls back to the Zero-Install HTML5 Investor Presentation if FreeCAD is absent.
# ==============================================================================

set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SUITE="$ROOT/Kret_Pomiarowy_V4_Full_FEA_Suite.FCStd"
BOOT="$ROOT/fea_v4/boot_investor_fea.py"
HTML="$ROOT/Kret_Pomiarowy_V4_Investor_Presentation.html"

echo "========================================================================"
echo "  Kret Pomiarowy V4 — Full Multi-Material FEA Showcase (macOS)"
echo "========================================================================"

FC_BIN="${FREECAD_BIN:-}"

if [[ -z "$FC_BIN" ]]; then
    for app in /Applications/FreeCAD*.app "$HOME"/Applications/FreeCAD*.app; do
        if [[ -x "$app/Contents/Resources/bin/freecad" ]]; then
            FC_BIN="$app/Contents/Resources/bin/freecad"
            break
        elif [[ -x "$app/Contents/MacOS/FreeCAD" ]]; then
            FC_BIN="$app/Contents/MacOS/FreeCAD"
            break
        fi
    done
fi

if [[ -z "$FC_BIN" ]]; then
    for cand in /opt/homebrew/bin/freecad /usr/local/bin/freecad "$(command -v freecad 2>/dev/null || true)" "$(command -v FreeCAD 2>/dev/null || true)"; do
        if [[ -n "$cand" && -x "$cand" ]]; then
            FC_BIN="$cand"
            break
        fi
    done
fi

if [[ -n "$FC_BIN" && -x "$FC_BIN" ]]; then
    echo "[OK] Found FreeCAD: $FC_BIN"
    echo "[..] Launching live 3D FEA Showcase + Investor Control Panel..."
    nohup "$FC_BIN" "$SUITE" "$BOOT" >/dev/null 2>&1 &
    exit 0
fi

echo "[INFO] FreeCAD not found in /Applications or PATH."
echo "       Opening the Zero-Install Interactive Investor Presentation in your browser..."
if [[ -f "$HTML" ]]; then
    open "$HTML"
fi
echo ""
echo "Install FreeCAD 1.0+ from https://www.freecad.org to run the live rotatable 3D CAD showcase."
