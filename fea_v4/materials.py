"""
Verified EN / ISO / ASTM Engineering Material Properties for Kret Pomiarowy V4 FEA.
All values correspond to certified structural datasheets and BOM specifications.
"""

MATERIALS = {
    "S355J2H": {
        "Name": "S355J2H Structural Steel (EN 10210)",
        "YoungsModulus": "210000 MPa",
        "PoissonRatio": "0.30",
        "Density": "7850 kg/m^3",
        "yield_mpa": 355.0,
        "uts_mpa": 510.0,
        "endurance_mpa": 180.0,
        "standard": "EN 10210-1 / EN 10025-2",
        "role": "Main 50x50x3 chassis, 40x40x2 mast pyramid, 8mm/6mm portal drop-pods, arches, gussets, 3mm skid plates, wheel adapters",
    },
    "Al5754": {
        "Name": "EN AW-5754-H22 Aluminum Alloy",
        "YoungsModulus": "70000 MPa",
        "PoissonRatio": "0.33",
        "Density": "2670 kg/m^3",
        "yield_mpa": 130.0,
        "uts_mpa": 220.0,
        "endurance_mpa": 85.0,
        "standard": "EN 485-2 (H22 temper)",
        "role": "Recessed battery cradle, cantilevered rear IP65 tray, front IoT/sensor deck",
    },
    "Al7075_T6": {
        "Name": "EN AW-7075-T6 Aerospace Aluminum",
        "YoungsModulus": "71700 MPa",
        "PoissonRatio": "0.33",
        "Density": "2810 kg/m^3",
        "yield_mpa": 503.0,
        "uts_mpa": 572.0,
        "endurance_mpa": 159.0,
        "standard": "AMS 4045 / EN 485-2",
        "role": "Z-axis probe carriage plate, 8mm risers, forward gusset arms, probe clamp collar, TR20x4 nut housing block",
    },
    "AISI304": {
        "Name": "AISI 304 (1.4301) Stainless Steel",
        "YoungsModulus": "193000 MPa",
        "PoissonRatio": "0.29",
        "Density": "7900 kg/m^3",
        "yield_mpa": 215.0,
        "uts_mpa": 505.0,
        "endurance_mpa": 175.0,
        "standard": "EN 10088-2 (1.4301)",
        "role": "60x40x2 mm rectangular soil core sampling probe tube (corrosion-resistant, zero soil contamination)",
    },
    "Hardox450": {
        "Name": "Hardox 450 Wear-Resistant Steel",
        "YoungsModulus": "210000 MPa",
        "PoissonRatio": "0.30",
        "Density": "7850 kg/m^3",
        "yield_mpa": 1200.0,
        "uts_mpa": 1400.0,
        "endurance_mpa": 450.0,
        "standard": "SSAB Hardox 450 (450 HBW)",
        "role": "Replaceable beveled soil-cutting probe tip with external relief step",
    },
    "C45_Steel": {
        "Name": "C45 (1.0503) Medium-Carbon Shaft Steel (Normalized/Q&T)",
        "YoungsModulus": "210000 MPa",
        "PoissonRatio": "0.30",
        "Density": "7850 kg/m^3",
        "yield_mpa": 430.0,   # Conservative normalized/cold-drawn C45 (+QT reaches 490 MPa)
        "uts_mpa": 650.0,
        "endurance_mpa": 260.0,
        "standard": "EN ISO 683-1 (1.0503)",
        "role": "Ø25 mm direct-drive wheel axles with DIN 6885 8x7 keyways",
    },
}


def make_fc_material_dict(key):
    m = MATERIALS[key]
    return {
        "Name": m["Name"],
        "YoungsModulus": m["YoungsModulus"],
        "PoissonRatio": m["PoissonRatio"],
        "Density": m["Density"],
    }
