#!/usr/bin/env python3
"""M2 CAD: cold-drag rig shaft train — eccentric shaft, main bearings, oil seals, end covers.

Architecture A classic 2D Wankel. Dimensions are ASSUMPTIONS pending calibration.
Does NOT change M2 test gate numbers. Does NOT copy patent-specific geometry.
Does NOT silently alter Vs / CR9 (rotor bore is internal; chamber volume unchanged).

Design point (locked): e=11.6 mm, R=80.9 mm, b=61.7 mm, static CR9.
"""
from __future__ import annotations

import json
import math
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import cadquery as cq
from cadquery import exporters

OUT = Path(__file__).resolve().parent
RIG_DIR = OUT / "shaft_rig"
sys.path.insert(0, str(OUT))
import build_wankel_m1 as m1  # noqa: E402

E, R, B = m1.E, m1.R, m1.B
SIDE_PLATE = m1.SIDE_PLATE_MM  # 10.0
CLEARANCE_RADIAL = m1.CLEARANCE_RADIAL_MM  # 0.22 (revised 2026-12-08; was 0.15)

# ---- existing CAD holes (from build_wankel_m1) ----
ROTOR_BORE_PROXY_D = 24.0      # current rotor hole (proxy; too small for real ecc+bearing)
SIDE_PLATE_THRU_D = 28.0       # current side-plate centre hole

# ---- shaft / bearing / seal assumptions (ALL pending calibration) ----
# Main journals: deep-groove ball style (catalog-like 6004 family)
MAIN_JOURNAL_D = 20.0
MAIN_BEARING = {
    "style": "deep_groove_ball_assumed_like_6004",
    "id_mm": 20.0,
    "od_mm": 42.0,
    "width_mm": 12.0,
    "note": "待 Ching 選：深溝球 vs 滾針；此為假設外形",
}
# Eccentric journal + rotor bearing (needle or ball OD sets rotor bore)
ECC_JOURNAL_D = 30.0
ECC_BEARING = {
    "style": "needle_or_ball_assumed",
    "id_mm": 30.0,
    "od_mm": 42.0,
    "width_mm": 20.0,
    "note": "轉子承載偏心頸；外形簡化為套筒",
}
ROTOR_BORE_D = 42.10           # = ecc bearing OD + 0.10 diametral clearance (cold)
ROTOR_BORE_TO_BEARING_GAP = 0.05  # radial (= 0.10/2)

# Oil seal (radial lip, simplified torus/ring)
OIL_SEAL = {
    "shaft_land_d_mm": 20.0,
    "housing_bore_d_mm": 35.0,
    "width_mm": 7.0,
    "style": "radial_lip_simplified_ring",
}

# End cover / bearing cap (outside each side plate)
END_COVER = {
    "outer_d_mm": 90.0,
    "thickness_mm": 14.0,
    "bearing_seat_od_mm": MAIN_BEARING["od_mm"],
    "bearing_seat_depth_mm": MAIN_BEARING["width_mm"],
    "oil_seal_bore_d_mm": OIL_SEAL["housing_bore_d_mm"],
    "oil_seal_depth_mm": OIL_SEAL["width_mm"],
    "bolt_pcd_mm": 70.0,
    "bolt_count": 6,
    "bolt_hole_d_mm": 6.5,
    "dowel_pcd_mm": 55.0,
    "dowel_d_mm": 5.0,
    "dowel_count": 2,
}

# Axial layout (z); rotor chamber [0, B]
# Exhaust (drive/motor) end is −Z; intake / output end is +Z (arbitrary cold-rig convention)
ECC_JOURNAL_WIDTH = ECC_BEARING["width_mm"] + 2.0  # journal slightly wider than bearing
MAIN_JOURNAL_WIDTH = MAIN_BEARING["width_mm"] + 1.0
WEB_THICK = 8.0
SEAL_LAND_LEN = OIL_SEAL["width_mm"] + 3.0
OUTPUT_STUB_LEN = 25.0
DRIVE_STUB_LEN = 30.0

# Clearance / float assumptions
AXIAL_END_FLOAT_COLD = 0.20       # mm total rotor axial float vs shaft cheeks (assumption)
SHAFT_ROTOR_RADIAL_COLD = ROTOR_BORE_TO_BEARING_GAP  # bearing OD to rotor bore
MAIN_JOURNAL_FIT_COLD = 0.010     # mm radial (bearing ID on journal; light press/transition noted)

# Materials / thermal (aligned with seal script)
ALPHA = {
    "aluminum_alloy": 23.0e-6,
    "cast_iron": 11.0e-6,
    "steel": 12.0e-6,
}
T_REF = 20.0
T_COLD = {
    "coolant_C": 30.0,
    "oil_C": 40.0,
    "housing_C": 30.0,
    "rotor_C": 40.0,
    "shaft_C": 40.0,
    "bearing_C": 40.0,
}
T_HOT = {
    "housing_C": 105.0,   # locked column
    "rotor_C": 150.0,
    "shaft_C": 110.0,
    "bearing_outer_C": 100.0,
    "note": "熱機假設；未 FEA／未實測",
}

HK = ZoneInfo("Asia/Hong_Kong")


def dL(L_mm: float, alpha: float, dT: float) -> float:
    return L_mm * alpha * dT


def cyl(d: float, h: float, z0: float, x: float = 0.0, y: float = 0.0) -> cq.Workplane:
    """Solid cylinder diameter d, height h, bottom at z0, axis // Z, centre (x,y)."""
    return (
        cq.Workplane("XY")
        .transformed(offset=(x, y, z0))
        .circle(d / 2)
        .extrude(h)
    )


def ring(od: float, id_: float, h: float, z0: float, x: float = 0.0, y: float = 0.0) -> cq.Workplane:
    return cyl(od, h, z0, x, y).cut(cyl(id_, h + 0.2, z0 - 0.1, x, y))


def build_eccentric_shaft() -> tuple[cq.Workplane, dict]:
    """Steel eccentric shaft; eccentric journal offset +e in +X at θ_shaft=0."""
    # z stations (exhaust → intake)
    # drive stub | seal land | main journal | web | ecc journal | web | main journal | seal land | output stub
    z = {}
    z["drive_stub0"] = -SIDE_PLATE - END_COVER["thickness_mm"] - DRIVE_STUB_LEN
    z["seal_exh0"] = -SIDE_PLATE - END_COVER["thickness_mm"]
    z["main_exh0"] = -SIDE_PLATE - MAIN_BEARING["width_mm"]  # bearing sits in cover spanning into plate zone
    # Align main bearing roughly centred in end-cover seat just outside plate
    z["main_exh0"] = -SIDE_PLATE - END_COVER["thickness_mm"] + 1.0
    z["web_exh0"] = z["main_exh0"] + MAIN_JOURNAL_WIDTH
    z["ecc0"] = (B - ECC_JOURNAL_WIDTH) / 2.0
    z["web_int0"] = z["ecc0"] + ECC_JOURNAL_WIDTH
    z["main_int0"] = B + SIDE_PLATE - 1.0 - MAIN_JOURNAL_WIDTH
    # Prefer: intake main bearing in intake end cover
    z["main_int0"] = B + SIDE_PLATE + 1.0 - MAIN_JOURNAL_WIDTH
    # Recompute clean layout from centre outward for clarity
    ecc0 = (B - ECC_JOURNAL_WIDTH) / 2.0
    web_exh0 = ecc0 - WEB_THICK
    main_exh0 = web_exh0 - MAIN_JOURNAL_WIDTH
    seal_exh0 = main_exh0 - SEAL_LAND_LEN
    drive0 = seal_exh0 - DRIVE_STUB_LEN

    web_int0 = ecc0 + ECC_JOURNAL_WIDTH
    main_int0 = web_int0 + WEB_THICK
    seal_int0 = main_int0 + MAIN_JOURNAL_WIDTH
    out0 = seal_int0 + SEAL_LAND_LEN
    # If mains fall inside chamber, push them into end-cover zones
    # Exhaust main should be around z ≈ -SIDE_PLATE - cover/2
    # Intake main around z ≈ B + SIDE_PLATE + cover/2 - width
    main_exh0 = -SIDE_PLATE - END_COVER["thickness_mm"] + 2.0
    seal_exh0 = main_exh0 - SEAL_LAND_LEN
    drive0 = seal_exh0 - DRIVE_STUB_LEN
    web_exh0 = max(main_exh0 + MAIN_JOURNAL_WIDTH, ecc0 - WEB_THICK)
    # cheek / spacer from main to ecc: use a larger diameter cylinder on main axis
    cheek_exh0 = main_exh0 + MAIN_JOURNAL_WIDTH
    cheek_exh_h = ecc0 - cheek_exh0
    if cheek_exh_h < 2.0:
        cheek_exh_h = 2.0
        ecc0 = cheek_exh0 + cheek_exh_h
    ecc1 = ecc0 + ECC_JOURNAL_WIDTH
    cheek_int0 = ecc1
    main_int0 = B + SIDE_PLATE + 2.0
    cheek_int_h = main_int0 - cheek_int0
    if cheek_int_h < 2.0:
        # shift main further out
        main_int0 = cheek_int0 + 2.0
        cheek_int_h = 2.0
    seal_int0 = main_int0 + MAIN_JOURNAL_WIDTH
    out0 = seal_int0 + SEAL_LAND_LEN

    parts = []
    # Drive stub (motor coupling) — main axis
    parts.append(cyl(MAIN_JOURNAL_D, DRIVE_STUB_LEN, drive0))
    # Seal land exhaust
    parts.append(cyl(OIL_SEAL["shaft_land_d_mm"], SEAL_LAND_LEN, seal_exh0))
    # Main journal exhaust
    parts.append(cyl(MAIN_JOURNAL_D, MAIN_JOURNAL_WIDTH, main_exh0))
    # Cheek exhaust (main axis, larger OD)
    cheek_d = max(ECC_JOURNAL_D + 8.0, MAIN_JOURNAL_D + 12.0)
    parts.append(cyl(cheek_d, cheek_exh_h, cheek_exh0))
    # Eccentric journal (+e in X)
    parts.append(cyl(ECC_JOURNAL_D, ECC_JOURNAL_WIDTH, ecc0, x=E, y=0.0))
    # Eccentric cheek faces: small disks on ecc axis to retain bearing (simplified)
    retain_h = 1.5
    retain_d = ECC_JOURNAL_D + 4.0
    parts.append(cyl(retain_d, retain_h, ecc0 - retain_h, x=E))
    parts.append(cyl(retain_d, retain_h, ecc0 + ECC_JOURNAL_WIDTH, x=E))
    # Cheek intake
    parts.append(cyl(cheek_d, cheek_int_h, cheek_int0))
    # Main journal intake
    parts.append(cyl(MAIN_JOURNAL_D, MAIN_JOURNAL_WIDTH, main_int0))
    # Seal land intake
    parts.append(cyl(OIL_SEAL["shaft_land_d_mm"], SEAL_LAND_LEN, seal_int0))
    # Output stub (key/flange TBD)
    parts.append(cyl(MAIN_JOURNAL_D, OUTPUT_STUB_LEN, out0))

    shaft = parts[0]
    for p in parts[1:]:
        shaft = shaft.union(p)

    stations = {
        "drive_stub_z0_mm": drive0,
        "seal_exh_z0_mm": seal_exh0,
        "main_exh_z0_mm": main_exh0,
        "cheek_exh_z0_mm": cheek_exh0,
        "ecc_journal_z0_mm": ecc0,
        "ecc_journal_z1_mm": ecc0 + ECC_JOURNAL_WIDTH,
        "cheek_int_z0_mm": cheek_int0,
        "main_int_z0_mm": main_int0,
        "seal_int_z0_mm": seal_int0,
        "output_stub_z0_mm": out0,
        "output_stub_z1_mm": out0 + OUTPUT_STUB_LEN,
        "eccentricity_mm": E,
        "ecc_offset_xy_mm": [E, 0.0],
        "main_journal_d_mm": MAIN_JOURNAL_D,
        "ecc_journal_d_mm": ECC_JOURNAL_D,
        "cheek_d_mm": cheek_d,
        "material": "steel_assumed",
        "output_end_note": "鍵槽／法蘭待 Ching 選（暫圓柱 stub）",
        "assumption": True,
    }
    return shaft, stations


def build_main_bearings(stations: dict) -> tuple[list[cq.Workplane], dict]:
    """Two simplified rolling bearings on main journals (outer race ring + inner)."""
    od, id_, w = MAIN_BEARING["od_mm"], MAIN_BEARING["id_mm"], MAIN_BEARING["width_mm"]
    # Place bearing OD flush with journal start (centred on journal length)
    bearings = []
    for key in ("main_exh_z0_mm", "main_int_z0_mm"):
        z0 = stations[key] + (MAIN_JOURNAL_WIDTH - w) / 2.0
        outer = ring(od, id_ + 2.0, w, z0)  # race proxy
        inner = ring(id_ + 2.0, id_, w, z0)
        bearings.append(outer.union(inner))
    meta = {
        "count": 2,
        **MAIN_BEARING,
        "fit_on_journal_radial_mm": MAIN_JOURNAL_FIT_COLD,
        "seat": "end_cover_bearing_bore",
        "assumption": True,
    }
    return bearings, meta


def build_ecc_bearing(stations: dict) -> tuple[cq.Workplane, dict]:
    od, id_, w = ECC_BEARING["od_mm"], ECC_BEARING["id_mm"], ECC_BEARING["width_mm"]
    z0 = stations["ecc_journal_z0_mm"] + (ECC_JOURNAL_WIDTH - w) / 2.0
    brg = ring(od, id_, w, z0, x=E, y=0.0)
    meta = {
        **ECC_BEARING,
        "z0_mm": z0,
        "offset_xy_mm": [E, 0.0],
        "rotor_bore_d_mm": ROTOR_BORE_D,
        "cold_radial_gap_bearing_od_to_rotor_mm": ROTOR_BORE_TO_BEARING_GAP,
        "assumption": True,
    }
    return brg, meta


def build_oil_seals(stations: dict) -> tuple[list[cq.Workplane], dict]:
    od = OIL_SEAL["housing_bore_d_mm"]
    id_ = OIL_SEAL["shaft_land_d_mm"] + 0.4  # lip ID slightly > shaft (schematic)
    w = OIL_SEAL["width_mm"]
    seals = []
    # Exhaust: in end cover outboard of main bearing
    z_exh = stations["seal_exh_z0_mm"] + (SEAL_LAND_LEN - w) / 2.0
    seals.append(ring(od, id_, w, z_exh))
    z_int = stations["seal_int_z0_mm"] + (SEAL_LAND_LEN - w) / 2.0
    seals.append(ring(od, id_, w, z_int))
    meta = {
        "count": 2,
        **OIL_SEAL,
        "z_exh_mm": z_exh,
        "z_int_mm": z_int,
        "assumption": True,
    }
    return seals, meta


def build_end_cover(z_face: float, outward_negative: bool) -> cq.Workplane:
    """Bearing + oil-seal seat cover outside side plate.

    z_face: side-plate outer face (exhaust: 0 → plate at -SIDE_PLATE..0 so outer face = -SIDE_PLATE;
            intake: plate at B..B+SIDE_PLATE so outer face = B+SIDE_PLATE).
    If outward_negative, cover extends toward −Z from z_face; else toward +Z.
    """
    t = END_COVER["thickness_mm"]
    od = END_COVER["outer_d_mm"]
    if outward_negative:
        z0 = z_face - t
    else:
        z0 = z_face
    cover = cyl(od, t, z0)
    # Bearing seat bore through most of cover
    seat_d = END_COVER["bearing_seat_od_mm"]
    seat_depth = END_COVER["bearing_seat_depth_mm"]
    if outward_negative:
        # seat opens toward plate (+Z side of cover)
        seat_z0 = z_face - seat_depth
    else:
        seat_z0 = z0
    cover = cover.cut(cyl(seat_d, seat_depth + 0.2, seat_z0 - 0.1))
    # Oil seal bore at outboard end
    seal_d = END_COVER["oil_seal_bore_d_mm"]
    seal_depth = END_COVER["oil_seal_depth_mm"]
    if outward_negative:
        seal_z0 = z0
    else:
        seal_z0 = z0 + t - seal_depth
    cover = cover.cut(cyl(seal_d, seal_depth + 0.2, seal_z0 - 0.1))
    # Shaft clearance through remaining wall
    cover = cover.cut(cyl(MAIN_JOURNAL_D + 2.0, t + 1.0, z0 - 0.5))
    # Bolt circle
    pcd = END_COVER["bolt_pcd_mm"]
    n = END_COVER["bolt_count"]
    bd = END_COVER["bolt_hole_d_mm"]
    for i in range(n):
        ang = 2 * math.pi * i / n
        x, y = (pcd / 2) * math.cos(ang), (pcd / 2) * math.sin(ang)
        cover = cover.cut(cyl(bd, t + 1.0, z0 - 0.5, x, y))
    # Dowels
    dpcd = END_COVER["dowel_pcd_mm"]
    dd = END_COVER["dowel_d_mm"]
    for i in range(END_COVER["dowel_count"]):
        ang = math.pi / 2 + math.pi * i  # 90° and 270°
        x, y = (dpcd / 2) * math.cos(ang), (dpcd / 2) * math.sin(ang)
        cover = cover.cut(cyl(dd, t + 1.0, z0 - 0.5, x, y))
    return cover


def build_rotor_bore_proxy() -> cq.Workplane:
    """Annulus showing upgraded rotor bore (does not rebuild full rotor / Vs / CR9)."""
    # Thin ring at mid-chamber representing bore wall band
    od = ROTOR_BORE_D + 8.0
    id_ = ROTOR_BORE_D
    h = min(B - 4.0, ECC_BEARING["width_mm"] + 10.0)
    z0 = (B - h) / 2.0
    return ring(od, id_, h, z0, x=E, y=0.0)


def thermal_stack(stations: dict) -> dict:
    """Cold + hot clearance stack; all deltas are linear CTE estimates (no FEA)."""
    # Diameters / gaps of interest
    # 1) Shaft–rotor: rotor bore vs ecc bearing OD (radial)
    gap_sr_cold = ROTOR_BORE_TO_BEARING_GAP
    # Hot: Al rotor bore grows more than steel/CI bearing OD
    dT_rotor = T_HOT["rotor_C"] - T_REF
    dT_brg = T_HOT["bearing_outer_C"] - T_REF
    d_bore_hot = ROTOR_BORE_D + dL(ROTOR_BORE_D, ALPHA["aluminum_alloy"], dT_rotor)
    d_brg_hot = ECC_BEARING["od_mm"] + dL(ECC_BEARING["od_mm"], ALPHA["steel"], dT_brg)
    gap_sr_hot = 0.5 * (d_bore_hot - d_brg_hot)

    # 2) Apex radial (rotor tip to housing) — reuse M1 revised 0.22 cold
    # housing bore ~ trochoid; use R as characteristic length
    gap_apex_cold = CLEARANCE_RADIAL
    dT_h = T_HOT["housing_C"] - T_REF
    # housing grows (CI), rotor tip grows (Al) — net clearance change ≈ dR_h - dR_rotor
    dR_h = dL(R, ALPHA["cast_iron"], dT_h)
    dR_rot = dL(R - CLEARANCE_RADIAL, ALPHA["aluminum_alloy"], dT_rotor)
    gap_apex_hot = gap_apex_cold + dR_h - dR_rot

    # 3) Side / axial end float of rotor vs cheeks / side plates
    # cold axial float assumption
    float_cold = AXIAL_END_FLOAT_COLD
    # hot: Al rotor axial growth vs steel shaft cheek span
    cheek_span = stations["cheek_int_z0_mm"] - (stations["cheek_exh_z0_mm"] + (
        stations["ecc_journal_z0_mm"] - stations["cheek_exh_z0_mm"]
    ))  # messy — use B as rotor thickness vs shaft span between retainers
    shaft_span = (stations["ecc_journal_z1_mm"] + 1.5) - (stations["ecc_journal_z0_mm"] - 1.5)
    d_rotor_ax = dL(B, ALPHA["aluminum_alloy"], dT_rotor)
    d_shaft_ax = dL(shaft_span, ALPHA["steel"], T_HOT["shaft_C"] - T_REF)
    # side plate Al/CI — use CI housing stack
    float_hot = float_cold - (d_rotor_ax - d_shaft_ax)  # if rotor grows more, float shrinks

    # Side clearance rotor face to plate (cold land): typically ~0.10–0.15; use 0.12 assumed
    side_gap_cold = 0.12
    d_plate = dL(SIDE_PLATE, ALPHA["cast_iron"], dT_h)  # not the gap driver
    # gap change mainly rotor thickness vs housing width B (CI)
    d_housing_width = dL(B, ALPHA["cast_iron"], dT_h)
    side_gap_hot = side_gap_cold + 0.5 * (d_housing_width - d_rotor_ax)

    rows = [
        {
            "item": "shaft_rotor_radial_gap_bearingOD_to_bore",
            "cold_mm": round(gap_sr_cold, 4),
            "hot_mm": round(gap_sr_hot, 4),
            "note": "偏心軸承外徑↔轉子孔；過緊→摩擦／過鬆→偏心跳動",
        },
        {
            "item": "apex_radial_rotor_to_housing",
            "cold_mm": round(gap_apex_cold, 4),
            "hot_mm": round(gap_apex_hot, 4),
            "note": "同密封報告；熱態可變負＝接觸風險",
        },
        {
            "item": "side_clearance_rotor_face_to_plate_each",
            "cold_mm": round(side_gap_cold, 4),
            "hot_mm": round(side_gap_hot, 4),
            "note": "側隙；影響側密封突出同竄油",
        },
        {
            "item": "axial_end_float_rotor_vs_shaft_retainers",
            "cold_mm": round(float_cold, 4),
            "hot_mm": round(float_hot, 4),
            "note": "軸向端隙總和假設",
        },
        {
            "item": "main_journal_to_bearing_ID_radial",
            "cold_mm": round(MAIN_JOURNAL_FIT_COLD, 4),
            "hot_mm": round(
                MAIN_JOURNAL_FIT_COLD
                + 0.5
                * (
                    dL(MAIN_JOURNAL_D, ALPHA["steel"], T_HOT["shaft_C"] - T_REF)
                    - dL(MAIN_BEARING["id_mm"], ALPHA["steel"], T_HOT["bearing_outer_C"] - T_REF)
                ),
                4,
            ),
            "note": "主軸頸配合（過渡／輕壓入待定）",
        },
    ]

    # Worst-case comment for M2 (do NOT change gate numbers)
    apex_hot = gap_apex_hot
    if apex_hot < 0:
        risk = (
            f"最惡熱態 apex 徑向間隙 ≈ {apex_hot:.3f} mm（變負）→ 轉子／殼接觸風險↑，"
            f"冷拖 FMEP 門檻本身唔改，但熱機前必須加大冷態間隙或改材料配對；"
            f"軸–轉子熱態仍鬆 ≈ {gap_sr_hot:.3f} mm（Al 孔脹得快），偏心跳動／密封偏磨風險。"
        )
    else:
        risk = (
            f"最惡熱態 apex 仍正間隙 ≈ {apex_hot:.3f} mm；軸–轉子熱態 ≈ {gap_sr_hot:.3f} mm。"
            f"疊加公差若再加加工 ±0.05，冷態洩漏／摩擦主要仍由密封槽間隙主導——"
            f"M2 靜態洩漏／FMEP／竄油門檻數字不變，呢版只係幾何風險評論。"
        )

    return {
        "temperatures": {"ref_C": T_REF, "cold_drag": T_COLD, "hot_fire_assumed": T_HOT},
        "alpha_1e-6_per_K": {k: v * 1e6 for k, v in ALPHA.items()},
        "rows": rows,
        "worst_case_vs_m2_comment": risk,
        "m2_gates_unchanged": True,
    }


def export_wp(wp: cq.Workplane, name: str) -> dict:
    RIG_DIR.mkdir(parents=True, exist_ok=True)
    step = RIG_DIR / f"{name}.step"
    stl = RIG_DIR / f"{name}.stl"
    exporters.export(wp, str(step))
    exporters.export(wp, str(stl))
    return {"step": str(step), "stl": str(stl)}


def shots(stations: dict, paths: dict) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Rectangle, FancyBboxPatch

    out = {}

    # ---- axial section (XZ) schematic ----
    fig, ax = plt.subplots(figsize=(12, 5), dpi=140)
    # housing chamber band
    ax.add_patch(Rectangle((-R - 5, 0), 2 * R + 10, B, fill=True, fc="#c5d4e8", alpha=0.35, label="chamber b"))
    # side plates
    ax.add_patch(Rectangle((-50, -SIDE_PLATE), 100, SIDE_PLATE, fill=True, fc="#9e9e9e", alpha=0.5, label="side plate"))
    ax.add_patch(Rectangle((-50, B), 100, SIDE_PLATE, fill=True, fc="#9e9e9e", alpha=0.5))
    # end covers
    t = END_COVER["thickness_mm"]
    ax.add_patch(Rectangle((-END_COVER["outer_d_mm"] / 2, -SIDE_PLATE - t), END_COVER["outer_d_mm"], t,
                           fill=True, fc="#6b6b6b", alpha=0.55, label="end cover"))
    ax.add_patch(Rectangle((-END_COVER["outer_d_mm"] / 2, B + SIDE_PLATE), END_COVER["outer_d_mm"], t,
                           fill=True, fc="#6b6b6b", alpha=0.55))

    def draw_cyl_xz(d, z0, h, x_off=0.0, color="#4C78A8", label=None):
        ax.add_patch(Rectangle((x_off - d / 2, z0), d, h, fill=True, fc=color, alpha=0.75, label=label))

    draw_cyl_xz(MAIN_JOURNAL_D, stations["drive_stub_z0_mm"], DRIVE_STUB_LEN, 0, "#4C78A8", "shaft (main axis)")
    draw_cyl_xz(OIL_SEAL["shaft_land_d_mm"], stations["seal_exh_z0_mm"], SEAL_LAND_LEN, 0, "#4C78A8")
    draw_cyl_xz(MAIN_JOURNAL_D, stations["main_exh_z0_mm"], MAIN_JOURNAL_WIDTH, 0, "#4C78A8")
    cheek_d = stations["cheek_d_mm"]
    draw_cyl_xz(cheek_d, stations["cheek_exh_z0_mm"],
                stations["ecc_journal_z0_mm"] - stations["cheek_exh_z0_mm"], 0, "#5b8bbd")
    draw_cyl_xz(ECC_JOURNAL_D, stations["ecc_journal_z0_mm"], ECC_JOURNAL_WIDTH, E, "#E45756", "ecc journal (+e)")
    draw_cyl_xz(cheek_d, stations["cheek_int_z0_mm"],
                stations["main_int_z0_mm"] - stations["cheek_int_z0_mm"], 0, "#5b8bbd")
    draw_cyl_xz(MAIN_JOURNAL_D, stations["main_int_z0_mm"], MAIN_JOURNAL_WIDTH, 0, "#4C78A8")
    draw_cyl_xz(OIL_SEAL["shaft_land_d_mm"], stations["seal_int_z0_mm"], SEAL_LAND_LEN, 0, "#4C78A8")
    draw_cyl_xz(MAIN_JOURNAL_D, stations["output_stub_z0_mm"], OUTPUT_STUB_LEN, 0, "#4C78A8")

    # bearings
    w = MAIN_BEARING["width_mm"]
    for zkey, lab in (("main_exh_z0_mm", "main brg"), ("main_int_z0_mm", None)):
        z0 = stations[zkey] + (MAIN_JOURNAL_WIDTH - w) / 2
        ax.add_patch(Rectangle((-MAIN_BEARING["od_mm"] / 2, z0), MAIN_BEARING["od_mm"], w,
                               fill=False, ec="#F58518", lw=1.5, label=lab))
    ew = ECC_BEARING["width_mm"]
    ez0 = stations["ecc_journal_z0_mm"] + (ECC_JOURNAL_WIDTH - ew) / 2
    ax.add_patch(Rectangle((E - ECC_BEARING["od_mm"] / 2, ez0), ECC_BEARING["od_mm"], ew,
                           fill=False, ec="#54A24B", lw=1.5, label="ecc brg"))
    # rotor bore proxy
    ax.add_patch(Rectangle((E - ROTOR_BORE_D / 2, (B - 30) / 2), ROTOR_BORE_D, 30,
                           fill=False, ec="#B279A2", lw=1.2, ls="--", label="rotor bore (upgraded)"))

    ax.axvline(0, color="gray", ls=":", lw=0.8)
    ax.axvline(E, color="#E45756", ls=":", lw=0.8)
    ax.set_xlabel("x [mm]  (ecc offset +e)")
    ax.set_ylabel("z [mm]")
    ax.set_title("M2 cold-rig shaft · XZ section (schematic; assumptions)")
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    p = OUT / "shot_shaft_section_xz.png"
    fig.savefig(p)
    plt.close(fig)
    out["section_xz"] = str(p)

    # ---- plan XY at mid-chamber ----
    fig, ax = plt.subplots(figsize=(8, 8), dpi=140)
    th = np.linspace(0, 2 * math.pi, 720)
    hx = E * np.cos(3 * th) + R * np.cos(th)
    hy = E * np.sin(3 * th) + R * np.sin(th)
    ax.plot(hx, hy, "k-", lw=1.0, label="housing trochoid")
    ax.add_patch(Circle((0, 0), MAIN_JOURNAL_D / 2, fill=False, ec="#4C78A8", lw=1.2, label="main axis"))
    ax.add_patch(Circle((E, 0), ECC_JOURNAL_D / 2, fill=True, fc="#E45756", alpha=0.5, label="ecc journal"))
    ax.add_patch(Circle((E, 0), ECC_BEARING["od_mm"] / 2, fill=False, ec="#54A24B", lw=1.5, label="ecc brg OD"))
    ax.add_patch(Circle((E, 0), ROTOR_BORE_D / 2, fill=False, ec="#B279A2", lw=1.2, ls="--", label="rotor bore"))
    ax.plot([0, E], [0, 0], color="#E45756", lw=1.5)
    ax.text(E / 2, 3, f"e={E} mm", color="#E45756", ha="center", fontsize=9)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="upper right")
    ax.set_title("M2 cold-rig · XY mid-plane (θ_shaft=0)")
    ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
    lim = 110
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
    fig.tight_layout()
    p = OUT / "shot_shaft_plan_xy.png"
    fig.savefig(p)
    plt.close(fig)
    out["plan_xy"] = str(p)

    # ---- exploded schematic along Z ----
    fig, ax = plt.subplots(figsize=(11, 4), dpi=140)
    items = [
        ("drive stub", stations["drive_stub_z0_mm"], DRIVE_STUB_LEN, "#4C78A8"),
        ("oil seal", stations["seal_exh_z0_mm"], OIL_SEAL["width_mm"], "#F58518"),
        ("main brg", stations["main_exh_z0_mm"], MAIN_BEARING["width_mm"], "#F58518"),
        ("cheek", stations["cheek_exh_z0_mm"], 8, "#5b8bbd"),
        ("ecc+brg", stations["ecc_journal_z0_mm"], ECC_JOURNAL_WIDTH, "#E45756"),
        ("cheek", stations["cheek_int_z0_mm"], 8, "#5b8bbd"),
        ("main brg", stations["main_int_z0_mm"], MAIN_BEARING["width_mm"], "#F58518"),
        ("oil seal", stations["seal_int_z0_mm"], OIL_SEAL["width_mm"], "#F58518"),
        ("output stub", stations["output_stub_z0_mm"], OUTPUT_STUB_LEN, "#4C78A8"),
    ]
    y = 0
    for name, z0, h, c in items:
        ax.add_patch(FancyBboxPatch((z0, y), h, 1.0, boxstyle="round,pad=0.05",
                                    fc=c, alpha=0.7, ec="k", lw=0.5))
        ax.text(z0 + h / 2, y + 1.25, name, ha="center", va="bottom", fontsize=7, rotation=30)
        y += 0.15
    ax.axvspan(0, B, color="#c5d4e8", alpha=0.35, label="rotor chamber")
    ax.set_ylim(-0.5, 3.5)
    ax.set_xlabel("z [mm]")
    ax.set_yticks([])
    ax.set_title("Shaft train exploded along Z (schematic)")
    ax.grid(True, axis="x", alpha=0.3)
    fig.tight_layout()
    p = OUT / "shot_shaft_exploded_z.png"
    fig.savefig(p)
    plt.close(fig)
    out["exploded_z"] = str(p)

    return out


def write_reports(report: dict):
    md = OUT / "cad_m1_cold_rig_shaft.md"
    js = OUT / "cad_m1_cold_rig_shaft.json"
    root_md = OUT.parent / "cad_m1_cold_rig_shaft.md"
    root_js = OUT.parent / "cad_m1_cold_rig_shaft.json"

    s = report["shaft"]
    therm = report["thermal_stack"]
    lines = []
    lines.append("# M2 冷態 rig 軸系 CAD（CadQuery）\n")
    lines.append(f"**生成**：{report['generated_local']}（Asia/Hong_Kong）  ")
    lines.append("**依據**：Ching「go」→ 偏心軸／主軸承／油封／端蓋＋公差熱間隙疊加  ")
    lines.append("**架構**：A 經典 2D Wankel（通用教科書軸系；**唔抄**專利）  ")
    lines.append("**狀態**：全部尺寸**假設／待校準**；**唔改** M2 試驗門檻數字。\n")
    lines.append("## 一句結論\n")
    lines.append(
        f"已起偏心軸（e={E} mm，主軸頸 ⌀{MAIN_JOURNAL_D}，偏心頸 ⌀{ECC_JOURNAL_D}）、"
        f"主軸承×2（{MAIN_BEARING['id_mm']}/{MAIN_BEARING['od_mm']}/{MAIN_BEARING['width_mm']}）、"
        f"偏心軸承（{ECC_BEARING['id_mm']}/{ECC_BEARING['od_mm']}/{ECC_BEARING['width_mm']}）、"
        f"油封×2、端蓋×2；轉子孔由代理 ⌀{ROTOR_BORE_PROXY_D} **參數化升級** ⌀{ROTOR_BORE_D}"
        f"（只改內孔，**唔動** Vs／CR9）。"
        f"冷態三關鍵間隙：軸–轉子徑向 {therm['rows'][0]['cold_mm']} mm、"
        f"apex 徑向 {therm['rows'][1]['cold_mm']} mm、"
        f"側隙／邊 {therm['rows'][2]['cold_mm']} mm。"
        f"熱態疊加：{therm['worst_case_vs_m2_comment']}\n"
    )
    lines.append("## 重跑\n")
    lines.append("```bash")
    lines.append("cd /workspace/spherical-rotor-engine/cad_m1")
    lines.append(".venv/bin/python build_cold_rig_shaft.py")
    lines.append("```\n")
    lines.append("## 設計點（鎖定）\n")
    lines.append("| 參數 | 值 |")
    lines.append("|---|---|")
    lines.append(f"| e / R / b | {E} / {R} / {B} mm |")
    lines.append("| CR | 9（凹穴唔改） |")
    lines.append("| 材料軸 | 鋼（假設） |")
    lines.append("| 材料轉子 | 鋁（假設） |")
    lines.append("| 熱機殼溫欄 | 105°C |")
    lines.append("| 冷拖油／液 | 40±5 / 30±5 °C |")
    lines.append("\n## 偏心軸\n")
    lines.append("| 項 | 值（假設） |")
    lines.append("|---|---|")
    for k, lab in [
        ("eccentricity_mm", "偏心距 e mm"),
        ("main_journal_d_mm", "主軸頸 ⌀ mm"),
        ("ecc_journal_d_mm", "偏心頸 ⌀ mm"),
        ("cheek_d_mm", "曲頰 ⌀ mm"),
        ("drive_stub_z0_mm", "驅動 stub z0 mm"),
        ("ecc_journal_z0_mm", "偏心頸 z0 mm"),
        ("ecc_journal_z1_mm", "偏心頸 z1 mm"),
        ("output_stub_z0_mm", "輸出 stub z0 mm"),
        ("output_stub_z1_mm", "輸出 stub z1 mm"),
        ("output_end_note", "輸出端"),
        ("material", "材料"),
    ]:
        lines.append(f"| {lab} | {s[k]} |")
    lines.append("\n## 主軸承\n")
    mb = report["main_bearing"]
    lines.append("| 項 | 值（假設） |")
    lines.append("|---|---|")
    lines.append(f"| 件數 | {mb['count']} |")
    lines.append(f"| 形式 | {mb['style']} |")
    lines.append(f"| ID / OD / 寬 mm | {mb['id_mm']} / {mb['od_mm']} / {mb['width_mm']} |")
    lines.append(f"| 座 | {mb['seat']} |")
    lines.append(f"| 註 | {mb['note']} |")
    lines.append("\n## 偏心軸承＋轉子孔\n")
    eb = report["ecc_bearing"]
    lines.append("| 項 | 值（假設） |")
    lines.append("|---|---|")
    lines.append(f"| 形式 | {eb['style']} |")
    lines.append(f"| ID / OD / 寬 mm | {eb['id_mm']} / {eb['od_mm']} / {eb['width_mm']} |")
    lines.append(f"| 舊轉子代理孔 ⌀ mm | {ROTOR_BORE_PROXY_D} |")
    lines.append(f"| 升級轉子孔 ⌀ mm | {eb['rotor_bore_d_mm']} |")
    lines.append(f"| 冷態徑向間隙（孔–軸承外徑）mm | {eb['cold_radial_gap_bearing_od_to_rotor_mm']} |")
    lines.append("| Vs／CR9 | **唔變**（只改內孔） |")
    lines.append("\n## 油封\n")
    os_ = report["oil_seal"]
    lines.append("| 項 | 值（假設） |")
    lines.append("|---|---|")
    lines.append(f"| 件數 | {os_['count']} |")
    lines.append(f"| 軸徑／座孔／寬 mm | {os_['shaft_land_d_mm']} / {os_['housing_bore_d_mm']} / {os_['width_mm']} |")
    lines.append(f"| 形式 | {os_['style']} |")
    lines.append("\n## 端蓋\n")
    lines.append("| 項 | 值（假設） |")
    lines.append("|---|---|")
    for k, lab in [
        ("outer_d_mm", "外徑 mm"),
        ("thickness_mm", "厚 mm"),
        ("bearing_seat_od_mm", "軸承座 ⌀ mm"),
        ("oil_seal_bore_d_mm", "油封座 ⌀ mm"),
        ("bolt_pcd_mm", "螺栓 PCD mm"),
        ("bolt_count", "螺栓數"),
        ("dowel_d_mm", "定位銷 ⌀ mm"),
        ("dowel_count", "定位銷數"),
    ]:
        lines.append(f"| {lab} | {END_COVER[k]} |")
    lines.append("\n## 公差＋熱間隙疊加\n")
    lines.append("| 項目 | 冷態 mm | 熱機假設（殼 105°C）mm | 註 |")
    lines.append("|---|---|---|---|")
    for row in therm["rows"]:
        lines.append(f"| {row['item']} | {row['cold_mm']} | {row['hot_mm']} | {row['note']} |")
    lines.append(f"\n**最惡疊加 vs M2**：{therm['worst_case_vs_m2_comment']}\n")
    lines.append("\n## 檔案\n")
    for k, v in report["exports"].items():
        lines.append(f"- `{k}`: `{v}`")
    lines.append("\n## 仲欠\n")
    for x in report["still_needs"]:
        lines.append(f"- {x}")
    lines.append("\n## 待 Ching（最多 2）\n")
    for x in report["awaiting_ching"]:
        lines.append(f"- {x}")

    text = "\n".join(lines) + "\n"
    for path in (md, root_md):
        path.write_text(text, encoding="utf-8")
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    for path in (js, root_js):
        path.write_text(payload, encoding="utf-8")


def update_readme():
    readme = OUT / "README.md"
    text = readme.read_text(encoding="utf-8")
    block = """
## M2：冷態 rig 軸系（偏心軸／軸承／油封／端蓋）

```bash
.venv/bin/python build_cold_rig_shaft.py
```

- 偏心軸 e=設計點；主軸承×2、偏心軸承、油封×2、端蓋×2（尺寸全假設）
- 轉子孔參數化升級以配合偏心軸承（**唔改** Vs／CR9）
- 輸出目錄：`cad_m1/shaft_rig/`；截圖 `shot_shaft_*.png`
- 報告：`cad_m1_cold_rig_shaft.md`／`.json`（同目錄＋上層）
- **唔改** M2 試驗門檻數字
"""
    if "build_cold_rig_shaft.py" not in text:
        readme.write_text(text.rstrip() + "\n" + block, encoding="utf-8")


def main():
    t0 = time.time()
    RIG_DIR.mkdir(parents=True, exist_ok=True)
    print("Building eccentric shaft…")
    shaft, stations = build_eccentric_shaft()
    print("Building main bearings…")
    mains, main_meta = build_main_bearings(stations)
    print("Building ecc bearing…")
    ecc_brg, ecc_meta = build_ecc_bearing(stations)
    print("Building oil seals…")
    seals, seal_meta = build_oil_seals(stations)
    print("Building end covers…")
    cover_exh = build_end_cover(-SIDE_PLATE, outward_negative=True)
    cover_int = build_end_cover(B + SIDE_PLATE, outward_negative=False)
    rotor_bore = build_rotor_bore_proxy()

    print("Exporting parts…")
    exports = {}
    exports["eccentric_shaft"] = export_wp(shaft, "eccentric_shaft")
    exports["main_bearing_exh"] = export_wp(mains[0], "main_bearing_exh")
    exports["main_bearing_int"] = export_wp(mains[1], "main_bearing_int")
    exports["ecc_bearing"] = export_wp(ecc_brg, "ecc_bearing")
    exports["oil_seal_exh"] = export_wp(seals[0], "oil_seal_exh")
    exports["oil_seal_int"] = export_wp(seals[1], "oil_seal_int")
    exports["end_cover_exh"] = export_wp(cover_exh, "end_cover_exh")
    exports["end_cover_int"] = export_wp(cover_int, "end_cover_int")
    exports["rotor_bore_proxy"] = export_wp(rotor_bore, "rotor_bore_proxy")

    print("Building assembly…")
    assy = shaft
    for p in mains:
        assy = assy.union(p)
    assy = assy.union(ecc_brg)
    for p in seals:
        assy = assy.union(p)
    assy = assy.union(cover_exh).union(cover_int).union(rotor_bore)
    exports["assembly_shaft_train"] = export_wp(assy, "assembly_shaft_train")
    # also copy assembly to cad_m1 root alias
    exporters.export(assy, str(OUT / "assembly_shaft_train.step"))
    exporters.export(assy, str(OUT / "assembly_shaft_train.stl"))
    exports["assembly_shaft_train_root"] = {
        "step": str(OUT / "assembly_shaft_train.step"),
        "stl": str(OUT / "assembly_shaft_train.stl"),
    }

    print("Screenshots…")
    shot_paths = shots(stations, exports)

    therm = thermal_stack(stations)
    now = datetime.now(HK).strftime("%Y-%m-%d %H:%M HKT")

    report = {
        "title": "M2 冷態 rig 軸系 CAD",
        "generated_local": now,
        "design_point": {"e_mm": E, "R_mm": R, "b_mm": B, "CR": 9},
        "architecture": "A_classic_2D_Wankel",
        "m2_gates_unchanged": True,
        "shaft": stations,
        "main_bearing": main_meta,
        "ecc_bearing": ecc_meta,
        "oil_seal": seal_meta,
        "end_cover": END_COVER,
        "rotor_bore": {
            "proxy_legacy_d_mm": ROTOR_BORE_PROXY_D,
            "upgraded_d_mm": ROTOR_BORE_D,
            "vs_cr9_impact": "none_internal_bore_only",
            "side_plate_thru_d_mm": SIDE_PLATE_THRU_D,
            "note": "側板 ⌀28 仍過軸；主軸承座喺端蓋（⌀42）",
        },
        "thermal_stack": therm,
        "key_cold_gaps_mm": {
            "shaft_rotor_radial": therm["rows"][0]["cold_mm"],
            "apex_radial": therm["rows"][1]["cold_mm"],
            "side_clearance_each": therm["rows"][2]["cold_mm"],
        },
        "hot_stack_one_liner": therm["worst_case_vs_m2_comment"],
        "exports": {**{k: v for k, v in exports.items()}, "screenshots": shot_paths},
        "still_needs": [
            "正時齒輪／固定齒輪（stationary gear）實體",
            "機油泵同軸驅／獨立泵接口",
            "真實軸承型號（ISO／廠商 PN）同壽命計算",
            "輸出端鍵槽或法蘭具體規格",
            "扭矩傳感器／聯軸器適配段",
            "感測器凸台（軸承溫、殼溫）",
            "把升級轉子孔打回 rotor_grooved 實體（而家係 proxy 環）",
        ],
        "awaiting_ching": [
            "主軸承：深溝球 vs 滾針（暫定深溝球 like 6004：20×42×12）",
            "輸出端：鍵槽 vs 法蘭（暫圓柱 stub）",
        ],
        "elapsed_s": round(time.time() - t0, 1),
    }
    write_reports(report)
    update_readme()
    print(json.dumps({
        "elapsed_s": report["elapsed_s"],
        "key_cold_gaps_mm": report["key_cold_gaps_mm"],
        "hot_one_liner": report["hot_stack_one_liner"][:120] + "…",
        "awaiting_ching": report["awaiting_ching"],
        "exports": list(exports.keys()),
        "shots": list(shot_paths.keys()),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
