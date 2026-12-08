#!/usr/bin/env python3
"""M1 運動學／密封弧長 — parametric kinematics model for spec v0.1 design point.

Architecture A: classic 2D trochoid Wankel, moving apex seals.
Design point: 25 kW @ 6,000 rpm, e = 11.6 mm, R = 80.9 mm, b = 61.7 mm.

This is a planar kinematic / geometric model (replaces a CAD motion study).
It has no clearances, no seal-spring dynamics, no gas dynamics, no thermal distortion.

Outputs (same folder):
  m1_kinematics_seal.json      summary numbers
  m1_apex_trajectory.csv       apex 0/1/2 path (= housing trochoid) + housing curvature
  m1_chamber_volume.csv        three chamber volumes vs eccentric-shaft angle
  m1_apex_sliding.csv          apex sliding speed vs eccentric-shaft angle
  m1_port_timing.csv           assumed port events + apex-proxy housing angles
Re-run: python3 m1_kinematics_seal.py
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent

# ---------------- inputs (spec v0.1) ----------------
E = 11.6          # eccentricity mm
R = 80.9          # generating radius mm
B = 61.7          # rotor width mm
RPM_RATED = 6000
RPM_PEAK = 6500
SPEC_ARC_MM = 162.0            # spec v0.1 paper value (scaled from 13B 210.1 mm)
KT_COMPARE = 9.0               # waist-flat trochoid constant for comparison
TIP_RADII_MM = [1.0, 1.5, 2.0]  # typical apex-seal crown radii (lit.: 1–2 mm for ~2 mm seal)
CR_TARGETS = [9.0, 10.0]       # spec v0.1 CR range

# Assumed port timing: Mazda RENESIS 13B-MSP standard-output, side intake + side exhaust.
# Source: Mazda Technical Review 2003 No.2 table; angles are eccentric-shaft degrees.
PORT_TIMING_REF = {
    "name": "Mazda RENESIS 13B-MSP standard output (side intake + side exhaust)",
    "url": "https://www.mazda.com/content/dam/mazda/corporate/mazda-com/en/pdf/innovation/monozukuri/technology/tech-review/2003/2003_no002.pdf",
    "intake_primary_open": "3° ATDC (overlap TDC)",
    "intake_primary_close": "60° ABDC",
    "exhaust_open": "40° BBDC",
    "exhaust_close": "3° BTDC (overlap TDC)",
}
PERIPHERAL_REF = {
    "name": "Mazda 13B-REW peripheral exhaust (comparison only)",
    "intake_primary_open": "45° ATDC",
    "intake_primary_close": "50° ABDC",
    "exhaust_open": "75° BBDC",
    "exhaust_close": "48° ATDC",
}


# ---------------- trochoid geometry ----------------
def housing(alpha, e=E, r=R):
    return np.stack([e * np.cos(3 * alpha) + r * np.cos(alpha),
                     e * np.sin(3 * alpha) + r * np.sin(alpha)], axis=-1)


def housing_d1(alpha, e=E, r=R):
    return np.stack([-3 * e * np.sin(3 * alpha) - r * np.sin(alpha),
                     3 * e * np.cos(3 * alpha) + r * np.cos(alpha)], axis=-1)


def housing_d2(alpha, e=E, r=R):
    return np.stack([-9 * e * np.cos(3 * alpha) - r * np.cos(alpha),
                     -9 * e * np.sin(3 * alpha) - r * np.sin(alpha)], axis=-1)


def curvature(alpha, e=E, r=R):
    """Signed planar curvature; >0 convex (curvature centre toward housing inside)."""
    x1, y1 = housing_d1(alpha, e, r).T
    x2, y2 = housing_d2(alpha, e, r).T
    return (x1 * y2 - y1 * x2) / (x1 * x1 + y1 * y1) ** 1.5


def apex(theta, k, e=E, r=R):
    """Apex k position. Rotor angle = theta/3 (3:1 eccentric:rotor)."""
    a = theta / 3 + 2 * math.pi * k / 3
    return e * np.cos(theta) + r * np.cos(a), e * np.sin(theta) + r * np.sin(a)


def rot(p, ang):
    c, s = np.cos(ang), np.sin(ang)
    return np.stack([p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c], axis=-1)


def polar_deg(p):
    return math.degrees(math.atan2(p[1], p[0])) % 360


# ---------------- rotor = inner envelope of housing ----------------
def rotor_envelope(e=E, r=R, nbins=7200, n_shaft=2160, n_alpha=40000):
    env = np.full(nbins, np.inf)
    alpha = np.linspace(0, 2 * np.pi, n_alpha, endpoint=False)
    P = housing(alpha, e, r)
    for th in np.linspace(0, 6 * np.pi, n_shaft, endpoint=False):
        rel = P - np.array([e * np.cos(th), e * np.sin(th)])
        pr = rot(rel, -th / 3)
        rr = np.hypot(pr[:, 0], pr[:, 1])
        ang = np.mod(np.arctan2(pr[:, 1], pr[:, 0]), 2 * np.pi)
        bins = np.floor(ang / (2 * np.pi) * nbins).astype(int) % nbins
        np.minimum.at(env, bins, rr)
    phi_c = (np.arange(nbins) + 0.5) / nbins * 2 * np.pi
    return phi_c, env


def _shoelace(poly):
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def chamber_area(theta, k, phi_c, env, e=E, r=R, n=2000):
    """Area between housing arc and rotor flank for the chamber between apex k and apex k+1."""
    a1 = theta / 3 + 2 * math.pi * k / 3
    a2 = theta / 3 + 2 * math.pi * (k + 1) / 3
    hous = housing(np.linspace(a1, a2, n), e, r)
    ff = np.linspace(2 * math.pi * (k + 1) / 3, 2 * math.pi * k / 3, n)  # back along short flank
    rr = np.interp(np.mod(ff, 2 * np.pi), phi_c, env, period=2 * np.pi)
    flank = rot(np.stack([rr * np.cos(ff), rr * np.sin(ff)], -1), theta / 3) \
        + np.array([e * np.cos(theta), e * np.sin(theta)])
    return abs(_shoelace(np.vstack([hous, flank])))


# ---------------- analyses ----------------
def apex_sliding(e=E, r=R):
    th = np.linspace(0, 2 * np.pi, 200001)
    a = th / 3
    dx = -e * np.sin(th) - (r / 3) * np.sin(a)
    dy = e * np.cos(th) + (r / 3) * np.cos(a)
    ds = np.hypot(dx, dy)                     # mm per rad of eccentric shaft
    L = float(np.trapezoid(ds, th))
    # closed form: ds/dθ = sqrt(e² + (R/3)² + (2eR/3) cos(2θ/3))
    ds_cf = np.sqrt(e**2 + (r / 3)**2 + (2 * e * r / 3) * np.cos(2 * th / 3))
    return th, ds, L, float(np.max(np.abs(ds - ds_cf)))


def sliding_speed(ds_dtheta, rpm):
    w = rpm * 2 * math.pi / 60
    return ds_dtheta * w / 1000  # m/s


def curvature_stats(e=E, r=R):
    a = np.linspace(0, 2 * np.pi, 720001)
    k = curvature(a, e, r)
    d = housing_d1(a, e, r)
    ds = np.hypot(d[:, 0], d[:, 1])
    concave = float(np.trapezoid(np.where(k < 0, ds, 0), a) / np.trapezoid(ds, a))
    sgn = np.sign(k)
    infl = [round(float(math.degrees(a[i])), 2) for i in np.where(np.diff(sgn) != 0)[0]]
    waist = float((r - 9 * e) / (r - 3 * e) ** 2)
    return {
        "K_t": r / e,
        "kappa_waist_alpha_90_per_mm": waist,
        "kappa_min_per_mm": float(k.min()),
        "kappa_max_per_mm": float(k.max()),
        "alpha_of_kappa_max_deg": float(math.degrees(a[int(np.argmax(k))])),
        "concave_fraction_of_perimeter": concave,
        "inflection_alpha_deg": infl,
        "waist_concave_radius_mm": (float(-1 / k.min()) if k.min() < 0 else None),
        "perimeter_mm": float(np.trapezoid(ds, a)),
    }


def main():
    # --- envelope rotor ---
    phi_c, env = rotor_envelope()
    rotor_area = 0.5 * float(np.sum(env**2)) * (2 * math.pi / len(env))
    housing_area = math.pi * (R**2 + 3 * E**2)

    # --- volumes ---
    thetas = np.linspace(0, 6 * math.pi, 2161)  # 0..1080°
    vols_area = np.array([[chamber_area(t, k, phi_c, env) for k in range(3)] for t in thetas])
    swept_area = float(vols_area[:, 0].max() - vols_area[:, 0].min())
    vs_formula_area = 3 * math.sqrt(3) * E * R
    amin_area = float(vols_area[:, 0].min())
    Vs_cc = swept_area * B / 1000
    Vmin_theo_cc = amin_area * B / 1000
    theo_cr = (swept_area + amin_area) / amin_area

    # analytic check A(θ) = Amin + Vs/2 (1 − cos(2/3 (θ − 90°))) for chamber 0
    model = amin_area + swept_area / 2 * (1 - np.cos(2 / 3 * (thetas - math.pi / 2)))
    analytic_dev = float(np.max(np.abs(vols_area[:, 0] - model)))

    # TDC positions (chamber 0)
    c0 = vols_area[:, 0]
    mins = [float(math.degrees(thetas[i])) for i in range(1, len(thetas) - 1)
            if c0[i] < c0[i - 1] and c0[i] <= c0[i + 1]]
    maxs = [float(math.degrees(thetas[i])) for i in range(1, len(thetas) - 1)
            if c0[i] > c0[i - 1] and c0[i] >= c0[i + 1]]

    # recess needed for target CR
    recess = {}
    for cr in CR_TARGETS:
        vc = Vs_cc / (cr - 1)
        recess[str(cr)] = {
            "clearance_plus_recess_cc": vc,
            "recess_volume_cc": vc - Vmin_theo_cc,
            "recess_area_mm2": (vc - Vmin_theo_cc) * 1000 / B,
        }

    # --- apex sliding ---
    th, ds, L, cf_dev = apex_sliding()
    speeds = {}
    for rpm in [RPM_RATED, RPM_PEAK]:
        v = sliding_speed(ds, rpm)
        speeds[str(rpm)] = {"avg_m_s": float(v.mean() * 0 + L * rpm / 60 / 1000),
                            "peak_m_s": float(v.max()), "min_m_s": float(v.min())}

    # --- curvature ---
    cs = curvature_stats()
    kt9 = curvature_stats(E, KT_COMPARE * E)
    contact = {}
    rho_w = cs["waist_concave_radius_mm"]
    for rt in TIP_RADII_MM:
        contact[str(rt)] = {
            "waist_single_point_contact": bool(rho_w is None or rt < rho_w),
            "tip_over_waist_radius": (rt / rho_w if rho_w else None),
            "relative_curvature_convex_lobe_per_mm": 1 / rt + cs["kappa_max_per_mm"],
            "relative_curvature_concave_waist_per_mm": (1 / rt + cs["kappa_waist_alpha_90_per_mm"]),
        }
    swing_max = math.degrees(math.asin(3 * E / R))

    # --- port timing (assumption) ---
    # Chamber 0 combustion TDC at shaft = 90°; cycle 1080°.
    # Strokes in φ = shaft − 90°: power 0–270, exhaust 270–540, intake 540–810, compression 810–1080.
    tdc_c = 90.0
    events = {
        "exhaust_open": tdc_c + (270 - 40),     # 40° BBDC
        "exhaust_close": tdc_c + (540 - 3),     # 3° BTDC overlap
        "intake_open": tdc_c + (540 + 3),       # 3° ATDC overlap
        "intake_close": tdc_c + (810 + 60),     # 60° ABDC
    }
    port = {}
    for name, d in events.items():
        t = math.radians(d)
        lead = apex(t, 1)   # leading apex of chamber 0 (ahead in rotation)
        trail = apex(t, 0)  # trailing apex
        port[name] = {
            "shaft_angle_abs_deg": d,
            "shaft_angle_rel_combustion_TDC_deg": d - tdc_c,
            "leading_apex_housing_polar_deg": polar_deg(lead),
            "trailing_apex_housing_polar_deg": polar_deg(trail),
        }
    # effective compression / expansion ratios
    eff = {}
    for cr in CR_TARGETS:
        vc = Vs_cc / (cr - 1)
        rec = vc - Vmin_theo_cc
        def V(d):
            return chamber_area(math.radians(d), 0, phi_c, env) * B / 1000 + rec
        v_tdc = V(tdc_c)
        eff[str(cr)] = {
            "effective_CR_at_IC_60_ABDC": V(events["intake_close"]) / v_tdc,
            "expansion_ratio_at_EO_40_BBDC": V(events["exhaust_open"]) / v_tdc,
        }

    # --- CSV outputs ---
    a = np.linspace(0, 2 * math.pi, 721)
    hp = housing(a)
    kk = curvature(a)
    with (OUT / "m1_apex_trajectory.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["alpha_deg", "x_mm", "y_mm", "housing_polar_deg", "kappa_per_mm"])
        for ai, p, ki in zip(a, hp, kk):
            w.writerow([f"{math.degrees(ai):.2f}", f"{p[0]:.4f}", f"{p[1]:.4f}",
                        f"{polar_deg(p):.3f}", f"{ki:.6e}"])
    # verify apex lies on housing
    chk = []
    for t in np.linspace(0, 6 * math.pi, 73):
        for k in range(3):
            px, py = apex(t, k)
            hp_all = housing(np.linspace(0, 2 * math.pi, 200000))
            dmin = np.min(np.hypot(hp_all[:, 0] - px, hp_all[:, 1] - py))
            chk.append(dmin)
    apex_on_housing_max_dev = float(max(chk))

    with (OUT / "m1_chamber_volume.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["shaft_deg", "shaft_rel_combustion_TDC_deg",
                    "V_ch0_theo_cc", "V_ch1_theo_cc", "V_ch2_theo_cc",
                    "V_ch0_CR10_cc", "V_ch0_CR9_cc", "analytic_ch0_theo_cc"])
        rec10 = recess["10.0"]["recess_volume_cc"]
        rec9 = recess["9.0"]["recess_volume_cc"]
        for i, t in enumerate(thetas):
            if i % 5:
                continue
            v = vols_area[i] * B / 1000
            sd = math.degrees(t)
            w.writerow([f"{sd:.1f}", f"{sd - tdc_c:.1f}",
                        f"{v[0]:.3f}", f"{v[1]:.3f}", f"{v[2]:.3f}",
                        f"{v[0] + rec10:.3f}", f"{v[0] + rec9:.3f}",
                        f"{model[i] * B / 1000:.3f}"])

    with (OUT / "m1_apex_sliding.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["shaft_deg", "ds_dtheta_mm_per_rad", "speed_6000rpm_m_s", "speed_6500rpm_m_s"])
        for i in range(0, len(th), 500):
            w.writerow([f"{math.degrees(th[i]):.1f}", f"{ds[i]:.4f}",
                        f"{sliding_speed(ds[i], 6000):.4f}", f"{sliding_speed(ds[i], 6500):.4f}"])

    with (OUT / "m1_port_timing.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["event", "shaft_abs_deg", "shaft_rel_combustion_TDC_deg",
                    "leading_apex_housing_polar_deg", "trailing_apex_housing_polar_deg"])
        for name, p in port.items():
            w.writerow([name, f"{p['shaft_angle_abs_deg']:.1f}", f"{p['shaft_angle_rel_combustion_TDC_deg']:.1f}",
                        f"{p['leading_apex_housing_polar_deg']:.2f}", f"{p['trailing_apex_housing_polar_deg']:.2f}"])

    result = {
        "metadata": {
            "title": "M1 kinematics / seal arc length — parametric model",
            "generated": "2026-12-08",
            "timezone": "Asia/Hong_Kong",
            "authorized_by": "pt387u (Ching: Keep go)",
            "status": "kinematic_geometric_model_not_CAD",
            "replaces": "CAD motion study (no CAD software on box: no FreeCAD/OpenSCAD/CadQuery)",
            "gaps_vs_CAD": [
                "no clearances / tolerances / thermal distortion",
                "no apex-seal spring, tilt in groove, or chatter dynamics",
                "rotor flank = ideal inner envelope (no parallel offset a, no recess shape)",
                "side-port opening by rotor flank not modelled in detail; port edges are apex-passage proxies",
                "no gas dynamics for port timing",
            ],
        },
        "inputs": {"e_mm": E, "R_mm": R, "b_mm": B, "K_t": R / E,
                   "rated_rpm": RPM_RATED, "peak_rpm": RPM_PEAK,
                   "note": "K_t = 80.9/11.6 = 6.974 ≈ 7 (spec rounding)"},
        "apex_trajectory": {
            "result": "All three apexes lie on the housing trochoid (max deviation below)",
            "apex_on_housing_max_deviation_mm": apex_on_housing_max_dev,
            "csv": "m1_apex_trajectory.csv",
        },
        "apex_sliding": {
            "arc_per_eccentric_shaft_rev_mm": L,
            "arc_per_chamber_cycle_1080deg_mm": 3 * L,
            "spec_v01_paper_mm_per_shaft_rev": SPEC_ARC_MM,
            "delta_vs_spec_mm": L - SPEC_ARC_MM,
            "housing_perimeter_mm": cs["perimeter_mm"],
            "perimeter_over_3_mm": cs["perimeter_mm"] / 3,
            "ds_dtheta_closed_form_max_dev": cf_dev,
            "speed_by_rpm": speeds,
            "csv": "m1_apex_sliding.csv",
        },
        "waist_curvature_contact": {
            "design_point": cs,
            "compare_Kt9_same_e": kt9,
            "apex_tip_contact": contact,
            "apex_swing_angle_max_deg": swing_max,
            "swing_formula": "asin(3e/R)",
        },
        "chamber_volume": {
            "swept_volume_cc_geometric": Vs_cc,
            "swept_check_3sqrt3eRb_cc": vs_formula_area * B / 1000,
            "Vmin_theoretical_envelope_rotor_cc": Vmin_theo_cc,
            "theoretical_CR_envelope_rotor": theo_cr,
            "analytic_formula": "V(θ) = Vmin + Vs/2 · [1 − cos(2/3·(θ − 90°))] for chamber 0 (θ = eccentric shaft)",
            "analytic_max_deviation_mm2": analytic_dev,
            "volume_oscillation_period_shaft_deg": 540,
            "chamber_cycle_shaft_deg": 1080,
            "chamber0_minima_shaft_deg": mins,
            "chamber0_maxima_shaft_deg": maxs,
            "combustion_TDC_assumption": "chamber 0 combustion TDC = shaft 90° (waist polar 90°); overlap TDC = 630° (opposite waist)",
            "recess_for_target_CR": recess,
            "effective_ratios_with_assumed_ports": eff,
            "csv": "m1_chamber_volume.csv",
        },
        "port_timing": {
            "assumption": PORT_TIMING_REF,
            "comparison_peripheral": PERIPHERAL_REF,
            "events_chamber0": port,
            "csv": "m1_port_timing.csv",
        },
    }
    # keep hand-added keys (pages / files / m2_recommendation) across reruns
    prev_path = OUT / "m1_kinematics_seal.json"
    if prev_path.exists():
        try:
            prev = json.loads(prev_path.read_text(encoding="utf-8"))
            for k in ("pages", "files", "m2_recommendation"):
                if k in prev:
                    result[k] = prev[k]
        except json.JSONDecodeError:
            pass
    prev_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ["apex_sliding", "chamber_volume", "port_timing"]}, indent=1, ensure_ascii=False)[:6000])


if __name__ == "__main__":
    main()
