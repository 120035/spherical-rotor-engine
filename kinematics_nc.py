#!/usr/bin/env python3
"""Okabe US4877379 vs classic Wankel — analytical + discrete motion study for nc / firings.

Read-only research helper. Not CAD. Not legal advice.
Outputs kinematics_nc.json beside this script when run.
"""
from __future__ import annotations
import json, math
from pathlib import Path

OUT = Path(__file__).resolve().parent


def chamber_volume_proxy(omega_t: float, k: int, n: int = 3) -> float:
    """Dimensionless volume proxy. Spin ω' = (1-1/n)*ω (Okabe claim 1)."""
    spin = (1.0 - 1.0 / n) * omega_t + 2 * math.pi * k / n
    return 1.0 - math.cos(spin)


def count_minima_over_principal_rev(n: int = 3, n_samples: int = 7200) -> dict:
    dtheta = 2 * math.pi / n_samples
    per = []
    for k in range(n):
        vols = [chamber_volume_proxy(i * dtheta, k, n) for i in range(n_samples + 1)]
        m = 0
        for i in range(1, n_samples):
            if vols[i] <= vols[i - 1] and vols[i] < vols[i + 1]:
                m += 1
        if vols[0] <= vols[n_samples - 1] and vols[0] < vols[1]:
            m += 1
        per.append(m)
    return {
        "samples": n_samples,
        "minima_per_chamber": per,
        "sum_minima": sum(per),
    }


def wankel_minima_over_eccentric_revs(n_ecc_revs: int = 3, n_samples: int = 7200) -> dict:
    """Sanity: over 3 eccentric revs (=1 rotor rev), expect ~3 minima total (1 per chamber)."""
    total_angle = 2 * math.pi * n_ecc_revs
    d = total_angle / n_samples
    per = []
    for k in range(3):
        vols = []
        for i in range(n_samples + 1):
            alpha = i * d
            rotor = alpha / 3.0 + 2 * math.pi * k / 3.0
            vols.append(1.0 - math.cos(rotor))
        m = 0
        for i in range(1, n_samples):
            if vols[i] <= vols[i - 1] and vols[i] < vols[i + 1]:
                m += 1
        per.append(m)
    return {
        "eccentric_revs": n_ecc_revs,
        "minima_per_chamber": per,
        "sum_minima": sum(per),
        "firings_per_eccentric_rev_implied": sum(per) / n_ecc_revs,
    }


def main() -> None:
    n = 3
    ratio = 1.0 / (1.0 - 1.0 / n)  # planetary/spin = 3/2
    firings = n / ratio  # 2.0
    okabe_motion = count_minima_over_principal_rev(n)
    wankel_motion = wankel_minima_over_eccentric_revs(3)

    result = {
        "metadata": {
            "title": "Kinematics / nc — Okabe vs Wankel",
            "generated": "2026-12-08",
            "timezone": "Asia/Hong_Kong",
            "status": "analytical_motion_study",
        },
        "conclusion": {
            "okabe_n3_firings_per_principal_shaft_rev_per_rotor": firings,
            "confidence": "medium",
            "recommended_interim_power_convention": "Keep Wankel-geometric /60 (1 fire/rev/rotor) as conservative lower bound until port CAD confirms 2.",
            "if_2fire_confirmed_formula": "P[kW]=BMEP[MPa]*Vd_geom[L]*rpm/30",
        },
        "okabe": {
            "patent": "https://patents.google.com/patent/US4877379",
            "omega_omega_prime": "1:(1-1/n) → n=3 → 1:(2/3)",
            "principal_over_spin": ratio,
            "motion_study": okabe_motion,
        },
        "wankel": {
            "eccentric_over_rotor": 3.0,
            "firings_per_eccentric_rev_per_rotor": 1.0,
            "motion_study_3_ecc_revs": wankel_motion,
        },
        "github_read_only": [
            "https://github.com/DDeGonge/AirWankelEngine",
            "https://github.com/ClaytonMain/spherical-trochoids",
            "https://github.com/PouyanJay/mechanica",
        ],
    }
    path = OUT / "kinematics_nc.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result["conclusion"], indent=2))
    print("wrote", path)


if __name__ == "__main__":
    main()
