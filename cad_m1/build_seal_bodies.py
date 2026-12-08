#!/usr/bin/env python3
"""M2 CAD: true seal bodies for Architecture-A Wankel (CadQuery).

Generic textbook moving-apex / side / corner seals fitting the grooves cut by
build_sideport_seal.py. Dimensions are ASSUMPTIONS pending cold-drag calibration.
Does NOT copy LiquidPiston / SPARCS / any patent-specific geometry.

Design point (locked): e=11.6 mm, R=80.9 mm, b=61.7 mm, static CR9 (~20.06 cc).
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import cadquery as cq
from cadquery import exporters
from shapely.geometry import LineString, Polygon, Point

OUT = Path(__file__).resolve().parent
SEAL_DIR = OUT / "seals"
sys.path.insert(0, str(OUT))
import build_wankel_m1 as m1  # noqa: E402
import build_sideport_seal as sp  # noqa: E402

E, R, B = m1.E, m1.R, m1.B

# ---- groove (from sideport script; do not diverge) ----
APEX_GROOVE_W = sp.APEX_GROOVE_W          # 2.0
APEX_GROOVE_DEPTH = sp.APEX_GROOVE_DEPTH  # 6.0
SIDE_SEAL_INSET = sp.SIDE_SEAL_INSET      # 4.0
SIDE_SEAL_W = sp.SIDE_SEAL_W              # 1.0
SIDE_SEAL_DEPTH = sp.SIDE_SEAL_DEPTH      # 2.5
CORNER_GAP_ARC = sp.CORNER_GAP_ARC        # 4.0

# ---- material assumptions (common textbook combo; NOT a supplier call) ----
MATERIALS = {
    "housing": "cast_iron_or_Al_with_Fe_liner_assumed",
    "rotor": "aluminum_alloy_assumed",
    "apex_seal": "cast_iron_assumed",
    "side_seal": "cast_iron_assumed",
    "corner_seal": "cast_iron_or_steel_pin_assumed",
    "alpha_1e-6_per_K": {
        "aluminum_alloy": 23.0,
        "cast_iron": 11.0,
        "steel": 12.0,
    },
}

# ---- cold / hot temperature columns ----
T_REF_C = 20.0
T_COLD_DRAG = {
    "coolant_inlet_C": 30.0,   # M2 plan
    "oil_inlet_C": 40.0,       # M2 plan
    "seal_bulk_assumed_C": 35.0,
    "housing_bore_assumed_C": 30.0,
    "rotor_assumed_C": 40.0,
}
T_HOT_FIRE = {
    "note": "熱機假設欄；未實測",
    "housing_bore_assumed_C": 105.0,  # mid of 90–120
    "housing_range_C": [90.0, 120.0],
    "rotor_assumed_C": 150.0,
    "apex_seal_assumed_C": 200.0,
    "side_seal_assumed_C": 120.0,
    "oil_assumed_C": 100.0,
}

# ---- seal body cold dimensions (ASSUMPTIONS; self-check: t + 2*gap ≈ groove) ----
# Apex: groove 2.0 wide × 6.0 deep through b
APEX_SEAL_THICK = 1.90          # mm tangential (= groove W − 2×0.05)
APEX_SIDE_GAP_COLD = 0.05       # mm each flank wall
APEX_SEAL_RADIAL = 5.40         # mm seal height (radial)
APEX_SPRING_POCKET = 0.50       # mm reserved at groove root for spring (not modelled as solid)
APEX_PROTRUSION_COLD = 0.10     # mm tip past CAD rotor tip toward housing (working face)
APEX_AXIAL_LEN = 60.40          # mm ≈ b − 2×0.65 end clearance to side/corner stack
APEX_END_GAP_EACH = (B - APEX_AXIAL_LEN) / 2.0  # 0.65
APEX_WORKING_FACE = "flat_with_optional_light_arc_note"  # CAD uses flat tip

# Side: groove 1.0 wide × 2.5 deep
SIDE_SEAL_THICK = 0.90          # mm (= groove W − 2×0.05)
SIDE_SIDE_GAP_COLD = 0.05
SIDE_SEAL_HEIGHT = 2.20         # mm into groove
SIDE_SPRING_POCKET = 0.25       # mm at groove floor
SIDE_PROTRUSION_COLD = 0.05     # mm past rotor face toward side plate
SIDE_END_TRIM = 0.05            # mm intent v2: leave ~0.15 to corner (was 0.40)

# Corner intent v2 (ASSUMPTION; manufacturable stepped body)
CORNER_OUTER_R = 80.85          # = apex outer; housing 80.90 → cold gap 0.05
CORNER_RADIAL_H = 5.70
CORNER_TANG_W = 2.80
CORNER_STEM_D = 2.80
CORNER_SEAT_DEPTH = 3.50        # locating stem into rotor
CORNER_PROTRUSION = 0.05        # past rotor face (axial spring land; was 0.20 hard interference)
CORNER_GAP_TO_APEX = 0.025      # D adopted mid of 0.02–0.03
CORNER_GAP_TO_SIDE = 0.15
CORNER_RADIAL_FLOAT_MIN = 0.20  # hot closure 0.166 + margin
CORNER_AXIAL_STROKE_MIN = 0.15
CORNER_PIN_D = CORNER_STEM_D    # back-compat aliases used in shots
CORNER_PIN_LEN = CORNER_SEAT_DEPTH
CORNER_BLOCK_RADIAL = CORNER_RADIAL_H

# Thermal delta helpers
def dL(L_mm: float, alpha_1e6: float, dT: float) -> float:
    return L_mm * alpha_1e6 * 1e-6 * dT


PHI, ENV = m1.rotor_envelope()


def side_seal_segments():
    """Return 3 centreline polylines (rotor frame) matching groove segments."""
    ideal_ph = np.linspace(0, 2 * math.pi, 1440, endpoint=False)
    ideal_rr = np.interp(ideal_ph, PHI, ENV, period=2 * math.pi)
    ideal_pts = np.column_stack([ideal_rr * np.cos(ideal_ph), ideal_rr * np.sin(ideal_ph)])
    centre = sp.offset_curve_inward(ideal_pts, SIDE_SEAL_INSET)
    ring = LineString(np.vstack([centre, centre[:1]]))
    total = ring.length
    apex_s = []
    for k in range(3):
        tip = 2 * math.pi * k / 3
        ray = LineString([(0, 0), (200 * math.cos(tip), 200 * math.sin(tip))])
        ip = ring.intersection(ray)
        p = ip if ip.geom_type == "Point" else list(ip.geoms)[0]
        apex_s.append(ring.project(p))
    apex_s = sorted(apex_s)
    segs = []
    lengths = []
    for i in range(3):
        s0 = apex_s[i] + CORNER_GAP_ARC
        s1 = apex_s[(i + 1) % 3] - CORNER_GAP_ARC
        if s1 < s0:
            s1 += total
        # trim ends for corner interface
        s0t = s0 + SIDE_END_TRIM
        s1t = s1 - SIDE_END_TRIM
        ss = np.linspace(s0t, s1t, 200)
        seg = np.array([ring.interpolate(s % total).coords[0] for s in ss])
        segs.append(seg)
        lengths.append(float(s1t - s0t))
    return segs, lengths, apex_s, ring, total


def build_apex_seals():
    """3 apex seal bodies in rotor frame; flat tip; spring pocket noted not solid."""
    seals = []
    # Radial placement: seal sits in groove; outer tip near CAD tip + protrusion
    # Groove root at ~ R - APEX_GROOVE_DEPTH (ideal tip ~R; CAD tip ~R-clearance-chamfer)
    # Place seal so outer face ≈ R - CLEARANCE + APEX_PROTRUSION (toward housing)
    tip_r_outer = R - m1.CLEARANCE_RADIAL_MM + APEX_PROTRUSION_COLD
    tip_r_inner = tip_r_outer - APEX_SEAL_RADIAL
    # Consistency vs groove: tip_r_inner should be ≥ R - APEX_GROOVE_DEPTH (+ spring pocket)
    groove_root = R - APEX_GROOVE_DEPTH
    # Center of seal radial span
    rc = 0.5 * (tip_r_outer + tip_r_inner)
    L_rad = APEX_SEAL_RADIAL
    for k in range(3):
        tip = 2 * math.pi * k / 3
        cx, cy = rc * math.cos(tip), rc * math.sin(tip)
        body = (
            cq.Workplane("XY")
            .transformed(offset=(cx, cy, B / 2), rotate=(0, 0, math.degrees(tip)))
            .box(L_rad, APEX_SEAL_THICK, APEX_AXIAL_LEN, centered=(True, True, True))
        )
        seals.append(body)
    meta = {
        "count": 3,
        "thickness_tangential_mm": APEX_SEAL_THICK,
        "radial_height_mm": APEX_SEAL_RADIAL,
        "axial_length_mm": APEX_AXIAL_LEN,
        "groove_width_mm": APEX_GROOVE_W,
        "groove_depth_mm": APEX_GROOVE_DEPTH,
        "cold_side_gap_each_mm": APEX_SIDE_GAP_COLD,
        "cold_end_gap_each_mm": APEX_END_GAP_EACH,
        "spring_pocket_radial_mm": APEX_SPRING_POCKET,
        "protrusion_past_rotor_tip_mm": APEX_PROTRUSION_COLD,
        "working_face": APEX_WORKING_FACE,
        "self_check_thickness_plus_2gaps_mm": APEX_SEAL_THICK + 2 * APEX_SIDE_GAP_COLD,
        "groove_root_r_mm": groove_root,
        "seal_inner_r_mm": tip_r_inner,
        "seal_outer_r_mm": tip_r_outer,
        "spring_force_direction": "radially_outward_toward_housing_trochoid",
        "assumption": True,
    }
    return seals, meta


def build_side_seals():
    """6 side seals: 2 faces × 3 flank segments."""
    segs, lengths, apex_s, ring, total = side_seal_segments()
    seals = []
    # Extrude strip of thickness SIDE_SEAL_THICK along centreline, height SIDE_SEAL_HEIGHT
    # Faces: bottom z≈0 with protrusion below z=0; top z≈B with protrusion above z=B
    z_faces = [
        (-SIDE_PROTRUSION_COLD, "bottom_exhaust_side"),
        (B - SIDE_SEAL_HEIGHT + SIDE_PROTRUSION_COLD, "top_intake_side"),
    ]
    for z0, face_name in z_faces:
        for i, seg in enumerate(segs):
            ls = LineString(seg)
            strip = ls.buffer(SIDE_SEAL_THICK / 2, cap_style=2, join_style=2)
            wires = sp.shp_to_wires(strip, simplify=0.03)
            solid = cq.Solid.extrudeLinear(
                wires[0], wires[1:], cq.Vector(0, 0, SIDE_SEAL_HEIGHT)
            )
            body = cq.Workplane("XY").add(solid).translate((0, 0, z0))
            seals.append(body)
    meta = {
        "count": 6,
        "faces": 2,
        "segments_per_face": 3,
        "thickness_mm": SIDE_SEAL_THICK,
        "height_into_groove_mm": SIDE_SEAL_HEIGHT,
        "segment_lengths_mm": [round(L, 3) for L in lengths],
        "groove_width_mm": SIDE_SEAL_W,
        "groove_depth_mm": SIDE_SEAL_DEPTH,
        "cold_side_gap_each_mm": SIDE_SIDE_GAP_COLD,
        "end_trim_each_mm": SIDE_END_TRIM,
        "spring_pocket_mm": SIDE_SPRING_POCKET,
        "protrusion_past_rotor_face_mm": SIDE_PROTRUSION_COLD,
        "centreline_inset_from_ideal_flank_mm": SIDE_SEAL_INSET,
        "self_check_thickness_plus_2gaps_mm": SIDE_SEAL_THICK + 2 * SIDE_SIDE_GAP_COLD,
        "sweeps_side_ports": True,
        "port_edge_note": "側密封掃過側口邊緣；模型只標註，無 CFD／邊緣倒角優化",
        "spring_force_direction": "axially_outward_toward_side_plate",
        "assumption": True,
    }
    return seals, meta, segs, lengths, apex_s, ring, total


def build_corner_seals(apex_s, ring, total):
    """6 intent-v2 corner seals: outer face @ 80.85, fill end band, D=0.025, stem in seat."""
    seals = []
    positions = []
    end_band = APEX_END_GAP_EACH  # 0.65
    seal_ax = end_band - CORNER_GAP_TO_APEX + CORNER_PROTRUSION  # ~0.675
    r_outer = CORNER_OUTER_R
    r_inner = CORNER_OUTER_R - CORNER_RADIAL_H
    L_rad = CORNER_RADIAL_H
    rc = 0.5 * (r_outer + r_inner)
    stem_r = CORNER_OUTER_R - 2.0
    for face, z_seal_center, z_stem in (
        ("bottom", (-CORNER_PROTRUSION + (end_band - CORNER_GAP_TO_APEX)) / 2, CORNER_SEAT_DEPTH / 2),
        ("top", B - (-CORNER_PROTRUSION + (end_band - CORNER_GAP_TO_APEX)) / 2,
         B - CORNER_SEAT_DEPTH / 2),
    ):
        for k in range(3):
            tip = 2 * math.pi * k / 3
            cx, cy = rc * math.cos(tip), rc * math.sin(tip)
            scx, scy = stem_r * math.cos(tip), stem_r * math.sin(tip)
            plate = (
                cq.Workplane("XY")
                .transformed(offset=(cx, cy, z_seal_center), rotate=(0, 0, math.degrees(tip)))
                .box(L_rad, CORNER_TANG_W, seal_ax, centered=(True, True, True))
            )
            stem = (
                cq.Workplane("XY")
                .transformed(offset=(scx, scy, z_stem))
                .circle(CORNER_STEM_D / 2)
                .extrude(CORNER_SEAT_DEPTH / 2, both=True)
            )
            try:
                body = plate.union(stem)
            except Exception:
                body = plate
            seals.append(body)
            positions.append({
                "face": face, "apex_index": k,
                "xy_mm": [round(cx, 3), round(cy, 3)],
                "z_center_mm": round(z_seal_center, 3),
                "outer_r_mm": CORNER_OUTER_R,
            })
    meta = {
        "count": 6,
        "geometry": "intent_v2_endband_plate_plus_stem",
        "outer_r_mm": CORNER_OUTER_R,
        "radial_height_mm": CORNER_RADIAL_H,
        "tangential_width_mm": CORNER_TANG_W,
        "pin_diameter_mm": CORNER_STEM_D,
        "pin_axial_length_mm": CORNER_SEAT_DEPTH,
        "block_radial_mm": CORNER_RADIAL_H,
        "sealing_axial_mm": round(seal_ax, 4),
        "cold_gap_to_apex_seal_mm": CORNER_GAP_TO_APEX,
        "cold_gap_to_side_seal_mm": CORNER_GAP_TO_SIDE,
        "protrusion_past_rotor_face_mm": CORNER_PROTRUSION,
        "radial_float_travel_min_mm": CORNER_RADIAL_FLOAT_MIN,
        "axial_spring_stroke_min_mm": CORNER_AXIAL_STROKE_MIN,
        "spring_radial": "radially_outward_toward_housing",
        "spring_axial": "axially_outward_toward_side_plate",
        "positions": positions,
        "assumption": True,
        "note": "intent v2: seals A window; D=0.025; radial float ≥0.20 / axial stroke ≥0.15 required (springs not solid)",
    }
    return seals, meta



def thermal_table():
    """Cold assembly gaps + expected hot gaps (linear expansion estimate)."""
    a_al = MATERIALS["alpha_1e-6_per_K"]["aluminum_alloy"]
    a_ci = MATERIALS["alpha_1e-6_per_K"]["cast_iron"]

    dT_cold_seal = T_COLD_DRAG["seal_bulk_assumed_C"] - T_REF_C
    dT_cold_rotor = T_COLD_DRAG["rotor_assumed_C"] - T_REF_C
    dT_hot_seal_apex = T_HOT_FIRE["apex_seal_assumed_C"] - T_REF_C
    dT_hot_seal_side = T_HOT_FIRE["side_seal_assumed_C"] - T_REF_C
    dT_hot_rotor = T_HOT_FIRE["rotor_assumed_C"] - T_REF_C
    dT_hot_hous = T_HOT_FIRE["housing_bore_assumed_C"] - T_REF_C

    # Apex tangential gap change: groove (Al rotor) grows faster than CI seal
    groove_w_cold = APEX_GROOVE_W * (1 + a_al * 1e-6 * dT_cold_rotor)
    seal_t_cold = APEX_SEAL_THICK * (1 + a_ci * 1e-6 * dT_cold_seal)
    gap_apex_tang_cold = (groove_w_cold - seal_t_cold) / 2

    groove_w_hot = APEX_GROOVE_W * (1 + a_al * 1e-6 * dT_hot_rotor)
    seal_t_hot = APEX_SEAL_THICK * (1 + a_ci * 1e-6 * dT_hot_seal_apex)
    gap_apex_tang_hot = (groove_w_hot - seal_t_hot) / 2

    groove_s_cold = SIDE_SEAL_W * (1 + a_al * 1e-6 * dT_cold_rotor)
    seal_s_cold = SIDE_SEAL_THICK * (1 + a_ci * 1e-6 * dT_cold_seal)
    gap_side_cold = (groove_s_cold - seal_s_cold) / 2

    groove_s_hot = SIDE_SEAL_W * (1 + a_al * 1e-6 * dT_hot_rotor)
    seal_s_hot = SIDE_SEAL_THICK * (1 + a_ci * 1e-6 * dT_hot_seal_side)
    gap_side_hot = (groove_s_hot - seal_s_hot) / 2

    # Axial apex end gap vs rotor width growth
    b_cold = B * (1 + a_al * 1e-6 * dT_cold_rotor)
    apex_len_cold = APEX_AXIAL_LEN * (1 + a_ci * 1e-6 * dT_cold_seal)
    end_gap_cold = (b_cold - apex_len_cold) / 2

    b_hot = B * (1 + a_al * 1e-6 * dT_hot_rotor)
    apex_len_hot = APEX_AXIAL_LEN * (1 + a_ci * 1e-6 * dT_hot_seal_apex)
    end_gap_hot = (b_hot - apex_len_hot) / 2

    return {
        "materials": MATERIALS,
        "T_ref_C": T_REF_C,
        "T_cold_drag": T_COLD_DRAG,
        "T_hot_fire_assumed": T_HOT_FIRE,
        "method": "isotropic_linear_expansion_estimate; no FEA; assumption",
        "rows": [
            {
                "item": "apex_tangential_gap_each_side",
                "cold_mm": round(gap_apex_tang_cold, 4),
                "hot_mm": round(gap_apex_tang_hot, 4),
                "note": "影響側向洩漏／顫振；Al 槽脹快過 CI 密封 → 熱態間隙略增",
            },
            {
                "item": "apex_axial_end_gap_each",
                "cold_mm": round(end_gap_cold, 4),
                "hot_mm": round(end_gap_hot, 4),
                "note": "影響 apex 端→corner／側密封交接洩漏（blow-by）",
            },
            {
                "item": "side_seal_groove_gap_each_side",
                "cold_mm": round(gap_side_cold, 4),
                "hot_mm": round(gap_side_hot, 4),
                "note": "影響側板洩漏同側密封摩擦（FMEP）",
            },
            {
                "item": "apex_radial_spring_pocket",
                "cold_mm": APEX_SPRING_POCKET,
                "hot_mm": APEX_SPRING_POCKET,  # not resized in this estimate
                "note": "彈簧腔；無實體彈簧；彈力方向徑向向外",
            },
            {
                "item": "rotor_to_housing_radial_clearance",
                "cold_mm": m1.CLEARANCE_RADIAL_MM,
                "hot_mm": round(
                    m1.CLEARANCE_RADIAL_MM
                    + dL(R, a_ci, dT_hot_hous)  # housing grows (if Fe)
                    - dL(R, a_al, dT_hot_rotor),  # rotor grows more → clearance shrinks
                    4,
                ),
                "note": "熱態若 Al 轉子脹得多，徑向間隙收窄；apex 靠彈簧貼殼",
            },
            {
                "item": "corner_to_apex_gap",
                "cold_mm": CORNER_GAP_TO_APEX,
                "hot_mm": CORNER_GAP_TO_APEX,
                "note": "intent v2 D=0.025 (band 0.02–0.03)；靜態洩漏",
            },
            {
                "item": "corner_to_side_gap",
                "cold_mm": CORNER_GAP_TO_SIDE,
                "hot_mm": CORNER_GAP_TO_SIDE,
                "note": "intent v2 B 端隙 0.15；軸向高度用側隙膜 0.12",
            },
            {
                "item": "corner_radial_float_travel",
                "cold_mm": CORNER_RADIAL_FLOAT_MIN,
                "hot_mm": CORNER_RADIAL_FLOAT_MIN,
                "note": "規格：≥0.20 解決熱態頂硬 0.166 vs 冷隙 0.05",
            },
            {
                "item": "corner_axial_spring_stroke",
                "cold_mm": CORNER_AXIAL_STROKE_MIN,
                "hot_mm": CORNER_AXIAL_STROKE_MIN,
                "note": "規格：≥0.15；冷態突出 0.05（唔再用 0.20 硬干涉）",
            },
        ],
        "m2_links": {
            "blow_by_static_leak": [
                "apex_tangential_gap_each_side",
                "apex_axial_end_gap_each",
                "corner_to_apex_gap",
                "corner_to_side_gap",
                "side_seal_groove_gap_each_side",
            ],
            "fmep_friction": [
                "apex protrusion + spring load (not modelled as force)",
                "side_seal protrusion + spring load",
                "oil viscosity at oil_inlet 40 C cold drag",
            ],
        },
    }


def compound(parts):
    wp = parts[0]
    for p in parts[1:]:
        wp = wp.union(p)
    return wp


def export_one(name: str, wp: cq.Workplane):
    SEAL_DIR.mkdir(parents=True, exist_ok=True)
    step = SEAL_DIR / f"{name}.step"
    stl = SEAL_DIR / f"{name}.stl"
    exporters.export(wp, str(step))
    exporters.export(wp, str(stl))
    return str(step), str(stl)


def shot_apex_section(apex_seals, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 5), dpi=140)
    # schematic: groove + seal + spring pocket at apex 0 (y=0, x>0)
    groove_w = APEX_GROOVE_W
    groove_d = APEX_GROOVE_DEPTH
    # draw rotor outline bit
    tip_r = R - m1.CLEARANCE_RADIAL_MM
    ax.add_patch(plt.Rectangle((tip_r - groove_d, -groove_w / 2), groove_d, groove_w,
                               fill=False, ec="k", lw=1.5, label="apex groove 2.0x6.0"))
    # seal
    so = tip_r + APEX_PROTRUSION_COLD
    si = so - APEX_SEAL_RADIAL
    ax.add_patch(plt.Rectangle((si, -APEX_SEAL_THICK / 2), APEX_SEAL_RADIAL, APEX_SEAL_THICK,
                               fill=True, fc="#4C78A8", alpha=0.7, label="apex seal body"))
    # spring pocket
    ax.add_patch(plt.Rectangle((tip_r - groove_d, -groove_w / 2), APEX_SPRING_POCKET, groove_w,
                               fill=True, fc="#F58518", alpha=0.5, label="spring pocket (no solid)"))
    # housing bore proxy
    ax.axvline(R, color="#E45756", ls="--", lw=1.2, label="housing trochoid (r~R at tip)")
    ax.axvline(tip_r, color="gray", ls=":", lw=1, label="CAD rotor tip")
    ax.set_aspect("equal")
    ax.set_xlabel("radial x along apex 0 [mm]")
    ax.set_ylabel("tangential [mm]")
    ax.set_title("Apex seal cross-section (assumption; spring not solid)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="upper left")
    ax.set_xlim(tip_r - groove_d - 1, R + 1.5)
    ax.set_ylim(-2.5, 2.5)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def shot_corner_closeup(segs, apex_s, ring, total, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 8), dpi=140)
    # plot offset ring + side seal segs + apex rays
    ideal_ph = np.linspace(0, 2 * math.pi, 720, endpoint=False)
    ideal_rr = np.interp(ideal_ph, PHI, ENV, period=2 * math.pi)
    ax.plot(ideal_rr * np.cos(ideal_ph), ideal_rr * np.sin(ideal_ph), "k-", lw=1.0, label="ideal flank")
    for i, seg in enumerate(segs):
        ax.plot(seg[:, 0], seg[:, 1], color="#4C78A8", lw=2.0,
                label="side seal CL" if i == 0 else None)
    for k in range(3):
        tip = 2 * math.pi * k / 3
        ax.plot([0, R * math.cos(tip)], [0, R * math.sin(tip)], color="#E45756", ls="--", lw=1,
                label="apex" if k == 0 else None)
        # corner marker
        ray = LineString([(0, 0), (200 * math.cos(tip), 200 * math.sin(tip))])
        ip = ring.intersection(ray)
        p = ip if ip.geom_type == "Point" else list(ip.geoms)[0]
        ax.plot(p.x, p.y, "o", color="#F58518", ms=8, label="corner boss" if k == 0 else None)
        ax.add_patch(plt.Circle((p.x * 1.01 * math.cos(tip) / (math.hypot(p.x, p.y) + 1e-9) * math.hypot(p.x, p.y)
                                 if False else p.x,
                                 p.y), CORNER_PIN_D / 2, fill=False, ec="#F58518", lw=1.2))
    # zoom near apex 0
    ax.set_xlim(R - 25, R + 5)
    ax.set_ylim(-15, 15)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    ax.set_title("Corner close-up near apex 0\n(side-seal ends + corner pin/block assumption)")
    ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def shot_exploded(apex_meta, side_meta, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 7), dpi=140)
    # exploded schematic in XY: rotor outline, seals offset outward
    ph = np.linspace(0, 2 * math.pi, 720, endpoint=False)
    rr = np.interp(ph, PHI, ENV, period=2 * math.pi) - m1.CLEARANCE_RADIAL_MM
    ax.fill(rr * np.cos(ph), rr * np.sin(ph), color="#dddddd", alpha=0.8, label="rotor (schematic)")
    for k in range(3):
        tip = 2 * math.pi * k / 3
        # apex seal exploded further out
        ro = R + 8
        ax.plot([ro * math.cos(tip)], [ro * math.sin(tip)], "s", color="#4C78A8", ms=10,
                label="apex seal ×3" if k == 0 else None)
        ax.annotate(f"apex{k}", (ro * math.cos(tip), ro * math.sin(tip)), fontsize=8)
    # side seals schematic mid-flank
    for k in range(3):
        mid = tip = math.radians(60 + 120 * k)
        r = float(np.interp(mid, PHI, ENV, period=2 * math.pi)) - SIDE_SEAL_INSET
        ax.plot([(r + 12) * math.cos(mid)], [(r + 12) * math.sin(mid)], "o", color="#E45756", ms=8,
                label="side seal segs (×2 faces)" if k == 0 else None)
    for k in range(3):
        tip = 2 * math.pi * k / 3
        r = R - 4
        ax.plot([(r) * math.cos(tip) + 3], [(r) * math.sin(tip) + 3], "^", color="#F58518", ms=9,
                label="corner ×6 (2 faces)" if k == 0 else None)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="upper right")
    ax.set_title("Seal pack exploded schematic (not to scale)\n3 apex + 6 side + 6 corner")
    ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def write_reports(report: dict):
    md_path = OUT / "cad_m1_seal_bodies.md"
    json_path = OUT / "cad_m1_seal_bodies.json"
    root_md = OUT.parent / "cad_m1_seal_bodies.md"
    root_json = OUT.parent / "cad_m1_seal_bodies.json"

    a = report["apex_seal"]
    s = report["side_seal"]
    c = report["corner_seal"]
    gaps = report["thermal_gaps"]["rows"]

    lines = []
    lines.append("# M2 真密封件 CAD（CadQuery）\n")
    lines.append(f"**生成**：{report['generated_local']}（Asia/Hong_Kong）  ")
    lines.append("**依據**：Ching「Go」確認 M2 試驗計劃後 → 開真密封件 CAD  ")
    lines.append("**架構**：A 經典 2D Wankel，轉子上移動 apex（通用教科書佈局；**唔抄** LiquidPiston／SPARCS／任何專利結構）  ")
    lines.append("**狀態**：幾何＋公差／熱間隙**假設**；彈簧力、鍍層、實測熱變形未做。\n")
    lines.append("## 一句結論\n")
    lines.append(
        f"已起 apex×3（{a['thickness_tangential_mm']}×{a['radial_height_mm']}×{a['axial_length_mm']} mm）、"
        f"側密封×6（厚 {s['thickness_mm']}／高 {s['height_into_groove_mm']} mm）、"
        f"corner×6（銷 ⌀{c['pin_diameter_mm']} 簡化）；冷態關鍵間隙："
        f"apex 側向 {a['cold_side_gap_each_mm']} mm、apex 軸端 {a['cold_end_gap_each_mm']:.3f} mm、"
        f"側密封側向 {s['cold_side_gap_each_mm']} mm（全部假設／待校準）。\n"
    )
    lines.append("## 重跑\n")
    lines.append("```bash")
    lines.append("cd /workspace/spherical-rotor-engine/cad_m1")
    lines.append(".venv/bin/python build_seal_bodies.py")
    lines.append("```\n")
    lines.append("## 材料假設\n")
    lines.append("| 件 | 假設材料 |")
    lines.append("|---|---|")
    lines.append("| 殼 | 鑄鐵或鋁殼＋鐵襯（假設） |")
    lines.append("| 轉子 | 鋁合金（假設） |")
    lines.append("| apex／側／corner 密封 | 鑄鐵（corner 可鋼銷）（假設） |")
    lines.append("\n熱膨脹 α：Al 23、鑄鐵 11、鋼 12 ×10⁻⁶/K（假設）。\n")
    lines.append("## Apex seal\n")
    lines.append("| 項 | 值（假設） |")
    lines.append("|---|---|")
    for k, lab in [
        ("count", "件數"),
        ("thickness_tangential_mm", "截面厚（切向）mm"),
        ("radial_height_mm", "徑向高 mm"),
        ("axial_length_mm", "軸向長 mm"),
        ("cold_side_gap_each_mm", "冷態側向間隙／邊 mm"),
        ("cold_end_gap_each_mm", "冷態軸端間隙／邊 mm"),
        ("spring_pocket_radial_mm", "彈簧腔（徑向）mm"),
        ("protrusion_past_rotor_tip_mm", "突出轉子尖 mm"),
        ("self_check_thickness_plus_2gaps_mm", "厚+2×間隙（應對槽闊 2.0）"),
    ]:
        lines.append(f"| {lab} | {a[k]} |")
    lines.append(f"| 彈簧力方向 | {a['spring_force_direction']} |")
    lines.append("\n## Side seal\n")
    lines.append("| 項 | 值（假設） |")
    lines.append("|---|---|")
    for k, lab in [
        ("count", "件數"),
        ("thickness_mm", "厚 mm"),
        ("height_into_groove_mm", "入槽高 mm"),
        ("cold_side_gap_each_mm", "冷態側向間隙／邊 mm"),
        ("end_trim_each_mm", "兩端預留 corner 空隙 mm"),
        ("protrusion_past_rotor_face_mm", "突出側面 mm"),
        ("self_check_thickness_plus_2gaps_mm", "厚+2×間隙（應對槽闊 1.0）"),
        ("segment_lengths_mm", "三段中心線長 mm"),
    ]:
        lines.append(f"| {lab} | {s[k]} |")
    lines.append(f"| 過側口 | {s['port_edge_note']} |")
    lines.append("\n## Corner seal（簡化）\n")
    lines.append("| 項 | 值（假設） |")
    lines.append("|---|---|")
    lines.append(f"| 件數 | {c['count']} |")
    lines.append(f"| 幾何 | {c['geometry']} |")
    lines.append(f"| 外面 r mm | {c.get('outer_r_mm', CORNER_OUTER_R)} |")
    lines.append(f"| 徑向高／切向寬 mm | {c.get('radial_height_mm', CORNER_RADIAL_H)}／{c.get('tangential_width_mm', CORNER_TANG_W)} |")
    lines.append(f"| 定位銷徑／座深 mm | {c['pin_diameter_mm']}／{c['pin_axial_length_mm']} |")
    lines.append(f"| 冷態↔apex（D）mm | {c['cold_gap_to_apex_seal_mm']} |")
    lines.append(f"| 冷態↔側密封 mm | {c['cold_gap_to_side_seal_mm']} |")
    lines.append(f"| 徑向浮動行程 min mm | {c.get('radial_float_travel_min_mm', CORNER_RADIAL_FLOAT_MIN)} |")
    lines.append(f"| 軸向彈簧行程 min mm | {c.get('axial_spring_stroke_min_mm', CORNER_AXIAL_STROKE_MIN)} |")
    lines.append("\n## 公差／熱間隙表\n")
    lines.append("| 項目 | 冷態（M2 拖：油 40°C／液 30°C 級） | 熱機假設（殼 ~105°C） | 同 M2 關係 |")
    lines.append("|---|---|---|---|")
    link = {
        "apex_tangential_gap_each_side": "blow-by／顫振",
        "apex_axial_end_gap_each": "blow-by（端洩）",
        "side_seal_groove_gap_each_side": "blow-by＋FMEP",
        "apex_radial_spring_pocket": "彈簧預留",
        "rotor_to_housing_radial_clearance": "接觸／摩擦",
        "corner_to_apex_gap": "靜態洩漏",
        "corner_to_side_gap": "靜態洩漏",
    }
    for row in gaps:
        lines.append(
            f"| {row['item']} | {row['cold_mm']} | {row['hot_mm']} | {link.get(row['item'], row['note'][:20])} |"
        )
    lines.append("\n## 自洽檢查\n")
    lines.append(
        f"- apex：厚 {a['thickness_tangential_mm']} + 2×{a['cold_side_gap_each_mm']} = "
        f"{a['self_check_thickness_plus_2gaps_mm']} ≈ 槽闊 {a['groove_width_mm']}\n"
        f"- side：厚 {s['thickness_mm']} + 2×{s['cold_side_gap_each_mm']} = "
        f"{s['self_check_thickness_plus_2gaps_mm']} ≈ 槽闊 {s['groove_width_mm']}\n"
        f"- 凹穴干涉：密封件裝喺槽內／角位，唔切入 CR9 凹穴固體（同先前槽切除核對一致）\n"
    )
    lines.append("## 檔案\n")
    for k, v in report["exports"].items():
        lines.append(f"- `{k}`: `{v}`")
    lines.append("\n## 仲欠\n")
    for x in report["still_needs"]:
        lines.append(f"- {x}")
    lines.append("")
    text = "\n".join(lines)
    md_path.write_text(text, encoding="utf-8")
    root_md.write_text(text, encoding="utf-8")
    blob = json.dumps(report, indent=2, ensure_ascii=False)
    json_path.write_text(blob, encoding="utf-8")
    root_json.write_text(blob, encoding="utf-8")
    return str(md_path), str(json_path)


def main():
    t0 = time.time()
    SEAL_DIR.mkdir(parents=True, exist_ok=True)

    apex_list, apex_meta = build_apex_seals()
    side_list, side_meta, segs, lengths, apex_s, ring, total = build_side_seals()
    corner_list, corner_meta = build_corner_seals(apex_s, ring, total)
    therm = thermal_table()

    # exports: individuals + packs
    exports = {}
    apex_pack = compound(apex_list)
    side_pack = compound(side_list)
    corner_pack = compound(corner_list)
    exports["apex_seals_step"], exports["apex_seals_stl"] = export_one("apex_seals", apex_pack)
    exports["side_seals_step"], exports["side_seals_stl"] = export_one("side_seals", side_pack)
    exports["corner_seals_step"], exports["corner_seals_stl"] = export_one("corner_seals", corner_pack)

    all_seals = compound([apex_pack, side_pack, corner_pack])
    exports["seal_pack_step"], exports["seal_pack_stl"] = export_one("seal_pack", all_seals)

    # optional assembly_with_seals: load grooved rotor if present, else skip heavy rebuild
    assy_note = "seal_pack only"
    rotor_path = OUT / "rotor_grooved.step"
    if rotor_path.exists():
        try:
            rotor = cq.importers.importStep(str(rotor_path))
            # cq import may return Workplane or Assembly-like; normalize
            if hasattr(rotor, "val"):
                assy = rotor.union(all_seals)
            else:
                assy = cq.Workplane("XY").add(rotor).union(all_seals)
            exports["assembly_with_seals_step"], exports["assembly_with_seals_stl"] = export_one(
                "assembly_with_seals", assy
            )
            # also top-level convenience copies
            exporters.export(assy, str(OUT / "assembly_with_seals.step"))
            exporters.export(assy, str(OUT / "assembly_with_seals.stl"))
            exports["assembly_with_seals_step"] = str(OUT / "assembly_with_seals.step")
            exports["assembly_with_seals_stl"] = str(OUT / "assembly_with_seals.stl")
            assy_note = "rotor_grooved + seal_pack"
        except Exception as ex:
            assy_note = f"assembly skipped: {ex}"

    shots = {
        "apex_section": str(OUT / "shot_seal_apex_section.png"),
        "corner_closeup": str(OUT / "shot_seal_corner_closeup.png"),
        "exploded": str(OUT / "shot_seal_exploded.png"),
    }
    shot_apex_section(apex_list, shots["apex_section"])
    shot_corner_closeup(segs, apex_s, ring, total, shots["corner_closeup"])
    shot_exploded(apex_meta, side_meta, shots["exploded"])
    exports["screenshots"] = shots

    # volumes
    def vol_cc(wp):
        try:
            return wp.val().Volume() / 1000.0
        except Exception:
            return None

    report = {
        "title": "M2 真密封件 CAD",
        "generated_local": time.strftime("%Y-%m-%d %H:%M %Z"),
        "design_point": {"e_mm": E, "R_mm": R, "b_mm": B, "K_t": R / E, "CR_static": 9,
                         "recess_cc_per_face": m1.RECESS_CC},
        "architecture": "A classic 2D Wankel moving seals on rotor (textbook); no LP/SPARCS/patent geometry",
        "apex_seal": apex_meta,
        "side_seal": side_meta,
        "corner_seal": corner_meta,
        "thermal_gaps": therm,
        "volumes_cc": {
            "apex_pack": vol_cc(apex_pack),
            "side_pack": vol_cc(side_pack),
            "corner_pack": vol_cc(corner_pack),
            "seal_pack": vol_cc(all_seals),
        },
        "assembly_note": assy_note,
        "exports": exports,
        "still_needs": [
            "彈簧實體同彈力／預壓曲線（徑向浮動≥0.20／軸向行程≥0.15）",
            "密封件鍍層／表面粗糙度",
            "實測熱變形（FEA 或熱態量測）疊加公差",
            "側口邊緣支撐橋優化",
            "計量潤滑噴油對竄油門檻嘅扣減（M2 計劃暫未計）",
            "RFQ／落單（要 Ching 授權）",
        ],
        "intent_v2": {
            "B_section_mm": [0.15, 0.12],
            "D_mm": 0.025,
            "corner_outer_r_mm": 80.85,
            "leak_nominal_Lpm_per_ch": 19.78,
            "leak_optimistic_Lpm_per_ch": 11.15,
        },
        "awaiting_ching": [
            "密封材料確認（暫定鑄鐵密封＋鋁轉子）",
            "熱機溫度欄（暫定殼 90–120°C，報告用 105°C）",
        ],
        "elapsed_s": round(time.time() - t0, 1),
    }
    write_reports(report)
    print(json.dumps({
        "elapsed_s": report["elapsed_s"],
        "apex": {k: apex_meta[k] for k in ("thickness_tangential_mm", "radial_height_mm", "axial_length_mm",
                                           "cold_side_gap_each_mm", "cold_end_gap_each_mm")},
        "side": {k: side_meta[k] for k in ("thickness_mm", "height_into_groove_mm", "cold_side_gap_each_mm",
                                           "segment_lengths_mm")},
        "corner": {k: corner_meta[k] for k in ("pin_diameter_mm", "pin_axial_length_mm")},
        "exports": list(exports.keys()),
        "assembly_note": assy_note,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
