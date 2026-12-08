#!/usr/bin/env python3
"""Curvature / seal-path geometry sketch (conceptual, not CAD).

Compares planar 2-lobe trochoid housings (classic Wankel and its X-engine inverse,
both extruded => Gaussian curvature K=0 on the trochoid wall) with a spherical
housing (K = 1/r^2 > 0).

Outputs riemann_seal_geometry.json and riemann_trochoid_curvature.csv.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path

OUT = Path(__file__).resolve().parent


def trochoid(alpha: float, R: float, e: float):
    """2-lobe epitrochoid (peritrochoid) housing profile, parameter alpha."""
    return (e * math.cos(3 * alpha) + R * math.cos(alpha),
            e * math.sin(3 * alpha) + R * math.sin(alpha))


def d1(alpha, R, e):
    return (-3 * e * math.sin(3 * alpha) - R * math.sin(alpha),
            3 * e * math.cos(3 * alpha) + R * math.cos(alpha))


def d2(alpha, R, e):
    return (-9 * e * math.cos(3 * alpha) - R * math.cos(alpha),
            -9 * e * math.sin(3 * alpha) - R * math.sin(alpha))


def curvature(alpha, R, e):
    """Signed planar curvature kappa = (x'y'' - y'x'') / (x'^2+y'^2)^{3/2}."""
    x1, y1 = d1(alpha, R, e)
    x2, y2 = d2(alpha, R, e)
    return (x1 * y2 - y1 * x2) / (x1 * x1 + y1 * y1) ** 1.5


def arc_length(R, e, a0=0.0, a1=2 * math.pi, n=20000):
    h = (a1 - a0) / n
    s = 0.0
    for i in range(n + 1):
        a = a0 + i * h
        x1, y1 = d1(a, R, e)
        w = 1 if i in (0, n) else (4 if i % 2 else 2)
        s += w * math.hypot(x1, y1)
    return s * h / 3


def profile_area(R, e, n=20000):
    """Green: A = 1/2 ∮ x dy - y dx."""
    h = 2 * math.pi / n
    s = 0.0
    for i in range(n + 1):
        a = i * h
        x, y = trochoid(a, R, e)
        x1, y1 = d1(a, R, e)
        w = 1 if i in (0, n) else (4 if i % 2 else 2)
        s += w * (x * y1 - y * x1)
    return 0.5 * s * h / 3


def apex_distance(shaft, R, e, k):
    """Apex k of rotor (2:3 internal gear): rotor angle = shaft/3, apex offset 2*pi*k/3."""
    phi = shaft / 3 + 2 * math.pi * k / 3
    return (e * math.cos(shaft) + R * math.cos(phi),
            e * math.sin(shaft) + R * math.sin(phi))


def apex_slide_per_shaft_rev(R, e, n=20000):
    h = 2 * math.pi / n
    pts = [apex_distance(i * h, R, e, 0) for i in range(n + 1)]
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(n))


def apex_motion_sign(R, e, n=72000):
    """Check whether the apex contact point ever reverses along the housing profile."""
    rev = 0
    transitions = []
    prev = None
    for i in range(n):
        sft = 2 * math.pi * i / n
        p0 = apex_distance(sft, R, e, 0)
        p1 = apex_distance(sft + 1e-5, R, e, 0)
        tx, ty = d1(sft / 3, R, e)
        r = (tx * (p1[0] - p0[0]) + ty * (p1[1] - p0[1])) < 0
        rev += r
        if prev is not None and r != prev:
            transitions.append(math.degrees(sft))
        prev = r
    return {"reverse_samples": rev, "samples": n, "transition_shaft_deg": transitions}


def concave_fraction(R, e, n=36000):
    tot = neg = 0.0
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        x1, y1 = d1(a, R, e)
        ds = math.hypot(x1, y1)
        tot += ds
        if curvature(a, R, e) < 0:
            neg += ds
    return neg / tot


def spherical_area_to_chord_midpoint_gap(R_sphere, seal_length):
    """Rigid flat/straight seal of arc-length `seal_length` lying on a great-circle path:
    sagitta = r (1 - cos(L/(2r))). Placeholder for 'seal cannot be straight on K>0'."""
    half_ang = seal_length / (2 * R_sphere)
    return R_sphere * (1 - math.cos(half_ang))


def main():
    # 13B-class reference dims from spherical_rotor_engine_data.json
    R, e, b = 105.0, 15.0, 80.0  # mm
    K_trochoid = R / e
    sphere_r = 120.0

    perim = arc_length(R, e)
    area = profile_area(R, e)
    slide = apex_slide_per_shaft_rev(R, e)

    N = 3600
    rows = []
    for i in range(N + 1):
        a = 2 * math.pi * i / N
        kap = curvature(a, R, e)
        rows.append((a, kap, (1 / kap) if abs(kap) > 1e-12 else float("inf")))
    kappas = [r[1] for r in rows]
    kmin, kmax = min(kappas), max(kappas)
    # waist (minor axis) near alpha = pi/2 ; lobe tip near alpha = 0
    k_waist = curvature(math.pi / 2, R, e)
    k_tip = curvature(0.0, R, e)
    # analytic checks: waist kappa = (R-9e)/(R-3e)^2 ; tip kappa = (R+9e)/(R+3e)^2
    k_waist_an = (R - 9 * e) / (R - 3 * e) ** 2
    k_tip_an = (R + 9 * e) / (R + 3 * e) ** 2

    with (OUT / "riemann_trochoid_curvature.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["alpha_rad", "kappa_per_mm", "radius_of_curvature_mm"])
        for a, kap, rc in rows:
            w.writerow([f"{a:.6f}", f"{kap:.6e}", f"{rc:.4f}"])

    # Discretisation example: polygon sampling of trochoid with chord tolerance
    def chord_error_polygon(nseg):
        pts = [trochoid(2 * math.pi * i / nseg, R, e) for i in range(nseg + 1)]
        max_err = 0.0
        for i in range(nseg):
            am = 2 * math.pi * (i + 0.5) / nseg
            m = trochoid(am, R, e)
            p, q = pts[i], pts[i + 1]
            vx, vy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(vx, vy)
            d = abs(vx * (p[1] - m[1]) - (p[0] - m[0]) * vy) / L
            max_err = max(max_err, d)
        return max_err

    seg_err = {str(n): chord_error_polygon(n) for n in (36, 72, 180, 360, 720)}

    result = {
        "metadata": {
            "title": "Curvature & seal-path geometry sketch (Riemann/surface theory -> engine)",
            "generated": "2026-12-08",
            "timezone": "Asia/Hong_Kong",
            "status": "conceptual_estimation",
            "note": "Planar trochoid math only; spherical case uses closed-form sphere facts. Not CAD, not CFD.",
        },
        "inputs_mm": {"R_generating": R, "e_eccentricity": e, "b_rotor_width": b,
                      "K_trochoid_R_over_e": K_trochoid, "sphere_radius": sphere_r},
        "planar_trochoid_K_surface": 0.0,
        "trochoid_profile": {
            "perimeter_mm": perim,
            "enclosed_area_mm2": area,
            "area_check_formula_pi_(R^2+3e^2)": math.pi * (R * R + 3 * e * e),
            "perimeter_over_circle_of_same_area": perim / (2 * math.sqrt(math.pi * area)),
        },
        "planar_curvature_of_profile": {
            "kappa_min_per_mm": kmin,
            "kappa_max_per_mm": kmax,
            "waist_alpha_pi_2": {"numeric": k_waist, "analytic_(R-9e)/(R-3e)^2": k_waist_an},
            "lobe_tip_alpha_0": {"numeric": k_tip, "analytic_(R+9e)/(R+3e)^2": k_tip_an},
            "sign_change_inflection": kmin < 0 < kmax,
            "concave_fraction_of_perimeter": concave_fraction(R, e),
            "waist_kappa_by_K_R_over_e": {str(Kt): (R - 9 * R / Kt) / (R - 3 * R / Kt) ** 2 for Kt in (6, 7, 8, 9, 10)},
            "waist_flat_when": "K = R/e = 9 (kappa_waist = 0); K < 9 -> concave waist",
            "comment": "Profile curvature variation -> apex-seal contact geometry changes around the housing; waist can be near-flat or concave for low K=R/e.",
        },
        "apex_seal_sliding": {
            "one_apex_path_length_per_eccentric_shaft_rev_mm": slide,
            "perimeter_over_3": perim / 3,
            "ratio": slide / (perim / 3),
            "apex_direction_check": apex_motion_sign(R, e),
        "x_engine_note": "In the X inversion the trochoid is on the rotor and apex seals sit fixed in the housing; the same profile arc is traversed by the contact point along the rotor flank, so total relative sliding arc per shaft rev is comparable in order. Not a measured value.",
        },
        "sphere_K_positive": {
            "gaussian_curvature_per_mm2": 1 / sphere_r ** 2,
            "gauss_bonnet_total_int_K_dA": 4 * math.pi,
            "great_circle_circumference_mm": 2 * math.pi * sphere_r,
            "straight_seal_mismatch_sagitta_mm": {
                "seal_len_40mm": spherical_area_to_chord_midpoint_gap(sphere_r, 40),
                "seal_len_80mm": spherical_area_to_chord_midpoint_gap(sphere_r, 80),
            },
            "comment": "Sphere has no straight lines: a seal straight in space cannot lie on it; seal must be curved in two planes or spherical-faced.",
        },
        "surface_to_volume_same_volume": {
            "basis": "equal enclosed volume; isoperimetric quotient A / (36*pi*V^2)^(1/3), 1.0 = sphere",
            "sphere": 1.0,
        },
        "trochoid_polygon_chord_error_mm": seg_err,
    }

    # S/V: cylinder (extruded trochoid) vs sphere of same volume for chamber proxy
    V_cyl = area * b
    r_eq = (3 * V_cyl / (4 * math.pi)) ** (1 / 3)
    A_sphere = 4 * math.pi * r_eq ** 2
    A_cyl = 2 * area + perim * b
    result["surface_to_volume_same_volume"].update({
        "trochoid_prism_volume_mm3": V_cyl,
        "trochoid_prism_area_mm2": A_cyl,
        "equiv_sphere_radius_mm": r_eq,
        "trochoid_prism_isoperimetric_quotient": A_cyl / A_sphere,
        "comment": "Whole-housing proxy only; real chamber at TDC is a thin crescent with much higher A/V. Do not use for heat-loss numbers.",
    })

    p = OUT / "riemann_seal_geometry.json"
    p.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
