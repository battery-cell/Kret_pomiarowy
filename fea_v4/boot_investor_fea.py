"""
Cross-OS FreeCAD CLI Startup Bootstrap for Kret Pomiarowy V4 Investor FEA Showcase.
Passed as a .py argument to FreeCAD by Launch_Investor_FEA_Showcase.{bat,command,sh}
so FreeCAD automatically executes Kret_Pomiarowy_V4_FEA_Panel.FCMacro on GUI boot
across Windows, macOS, and Linux.
"""

import os

try:
    _THIS_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _THIS_DIR = os.getcwd()

_PROJ_DIR = os.path.dirname(_THIS_DIR)
_MACRO_PATH = os.path.join(_PROJ_DIR, "Kret_Pomiarowy_V4_FEA_Panel.FCMacro")

if os.path.exists(_MACRO_PATH):
    _ns = {"__file__": _MACRO_PATH, "__name__": "__main__"}
    with open(_MACRO_PATH, "r", encoding="utf-8") as _f:
        exec(compile(_f.read(), _MACRO_PATH, "exec"), _ns)
