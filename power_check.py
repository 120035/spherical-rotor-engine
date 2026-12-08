#!/usr/bin/env python3
"""Spherical rotor engine (3D Wankel evolution): unit & power-formula consistency check
plus comparison with production engines. Source concept data:
spherical_rotor_engine_data.json (status = conceptual_estimation)."""
import json, math

BHP = 0.745699872   # kW per mechanical horsepower
PS = 0.73549875     # kW per metric PS

def power_kW(bmep_MPa, V_L, rpm, nc):
    """P = BMEP * Vd * N / nc ; nc = output-shaft revolutions per thermodynamic cycle.
    nc=2: 4-stroke piston, or rotary with SAE 'equivalent' displacement (2 chambers/rotor)
    nc=1: rotary with 'geometric' displacement (1 chamber/rotor)  -> Yamamoto/Froede"""
    return bmep_MPa * 1e6 * V_L * 1e-3 * (rpm / 60.0) / nc / 1e3

def bmep_MPa(p_kW, V_L, rpm, nc):
    return p_kW / power_kW(1.0, V_L, rpm, nc)

src = json.load(open("spherical_rotor_engine_data.json"))
perf = src["performance"]
geo = src["geometry"]

# ---------- geometry cross-check ----------
r_m = geo["sphere_radius_mm"] / 1000
sphere_L = 4/3 * math.pi * r_m**3 * 1000
wf = geo["effective_working_volume_fraction"]
sr = geo["stroke_volume_ratio_range"]
Vs_lo = sr[0] * wf[0] * sphere_L
Vs_hi = sr[1] * wf[1] * sphere_L
ref = src["reference_2d_wankel"]
Vk_13B = 3 * math.sqrt(3) * ref["eccentricity_mm"] * ref["generating_radius_mm"] * ref["rotor_width_mm"] / 1000

geometry = {
    "sphere_volume_r120_L": round(sphere_L, 3),
    "working_volume_L": [round(wf[0]*sphere_L, 3), round(wf[1]*sphere_L, 3)],
    "Vs_single_rotor_from_ratios_L": [round(Vs_lo, 3), round(Vs_hi, 3)],
    "stated_single_rotor_Vs_L": perf["single_rotor_Vs_L"],
    "dual_total_from_stated_single_L": [round(2*x, 3) for x in perf["single_rotor_Vs_L"]],
    "stated_total_displacement_L": perf["total_displacement_L"],
    "ref_13B_single_chamber_Vk_cm3_calc": round(Vk_13B, 1),
    "ref_13B_stated_cm3": ref["displacement_cm3"],
    "note": "Stated single-rotor Vs (0.86-0.90 L) matches low end of ratio range (0.20 x 0.60); total 1.7-1.8 L = 2 x single rotor, i.e. one chamber volume per rotor = Wankel 'geometric' convention (Mazda 654cc x 2)."
}

# ---------- concept power check ----------
Vd = perf["total_displacement_L"]
rpm = perf["max_speed_rpm"]
bm = perf["BMEP_MPa"]
claimed = perf["power_kW"]
mass = perf["mass_kg"]

combos = {
    "low":  (bm[0], Vd[0], rpm[0]),
    "high": (bm[1], Vd[1], rpm[1]),
}
formula = {}
for k, (b, v, n) in combos.items():
    formula[k] = {
        "inputs": {"BMEP_MPa": b, "Vd_total_L": v, "rpm": n},
        "P_nc2_4stroke_or_equivalent_kW": round(power_kW(b, v, n, 2), 1),
        "P_nc1_geometric_rotary_kW": round(power_kW(b, v, n, 1), 1),
    }
f_nc2 = [formula["low"]["P_nc2_4stroke_or_equivalent_kW"], formula["high"]["P_nc2_4stroke_or_equivalent_kW"]]
f_nc1 = [formula["low"]["P_nc1_geometric_rotary_kW"], formula["high"]["P_nc1_geometric_rotary_kW"]]

consistency = {
    "claimed_power_kW": claimed,
    "formula_power_if_Vd_is_4stroke_or_equivalent_nc2_kW": f_nc2,
    "formula_power_if_Vd_is_geometric_rotary_nc1_kW": f_nc1,
    "claimed_over_formula_nc2": [round(claimed[0]/f_nc2[0], 2), round(claimed[1]/f_nc2[1], 2)],
    "claimed_over_formula_nc1": [round(claimed[0]/f_nc1[0], 2), round(claimed[1]/f_nc1[1], 2)],
    "implied_BMEP_if_nc2_MPa": [round(bmep_MPa(claimed[0], Vd[0], rpm[0], 2), 2), round(bmep_MPa(claimed[1], Vd[1], rpm[1], 2), 2)],
    "implied_BMEP_if_nc1_MPa": [round(bmep_MPa(claimed[0], Vd[0], rpm[0], 1), 2), round(bmep_MPa(claimed[1], Vd[1], rpm[1], 1), 2)],
    "stated_BMEP_MPa": bm,
    "claimed_power_density_kW_per_L": perf["power_density_kW_per_L"],
    "kW_per_L_from_claimed_power_over_Vd": [round(claimed[0]/Vd[1], 1), round(claimed[1]/Vd[0], 1)],
    "kW_per_L_geometric_from_formula_nc1": [round(f_nc1[0]/Vd[1], 1), round(f_nc1[1]/Vd[0], 1)],
    "kW_per_L_equivalent_basis_from_formula_nc1": [round(f_nc1[0]/(2*Vd[1]), 1), round(f_nc1[1]/(2*Vd[0]), 1)],
    "claimed_power_density_kW_per_kg": perf["power_density_kW_per_kg"],
    "kW_per_kg_from_claimed_power": [round(claimed[0]/mass[1], 2), round(claimed[1]/mass[0], 2)],
    "kW_per_kg_from_formula_nc1": [round(f_nc1[0]/mass[1], 2), round(f_nc1[1]/mass[0], 2)],
    "kW_per_kg_from_formula_nc2": [round(f_nc2[0]/mass[1], 2), round(f_nc2[1]/mass[0], 2)],
}

# ---------- benchmarks (sourced) ----------
def piston(name, cat, disp, p_kW, p_rpm, redline, mass=None, label="出廠標稱"):
    d = dict(name=name, category=cat, label=label, disp_L=disp, disp_basis="piston swept volume",
             power_kW=round(p_kW, 1), power_rpm=p_rpm, redline_rpm=redline,
             kW_per_L=round(p_kW/disp, 1))
    if isinstance(p_rpm, (int, float)):
        d["BMEP_MPa_4stroke"] = round(bmep_MPa(p_kW, disp, p_rpm, 2), 2)
    if mass:
        d["mass_kg"] = mass; d["kW_per_kg"] = round(p_kW/mass, 2)
    return d

ren = dict(name="Mazda RX-8 RENESIS 13B-MSP (high power)", category="轉子 (2D Wankel)", label="量產標稱",
           disp_L_geometric=1.308, disp_L_equivalent=2.616,
           power_kW=184, power_rpm=8500, redline_rpm=9000,
           kW_per_L_geometric=round(184/1.308, 1), kW_per_L_equivalent=round(184/2.616, 1),
           BMEP_MPa=round(bmep_MPa(184, 1.308, 8500, 1), 2),
           mass_kg=112, kW_per_kg=round(184/112, 2),
           mass_note="二次來源：約 112 kg，含標準附件、不含液體")
lpi = dict(name="LiquidPiston XTS-210 (2-stroke supercharged rotary)", category="航空/UAV 轉子（開發中）", label="廠方 alpha 規格",
           disp_L=0.210, power_kW=19.3, power_rpm=6500,
           kW_per_L=round(19.3/0.210, 1), mass_kg=21.2, kW_per_kg=round(19.3/21.2, 2))

benchmarks = [
    ren,
    piston("Czinger 21C 2.88 V8 twin-turbo", "高性能（超跑）", 2.88, 950*BHP, None, 11000, label="出廠標稱 (ICE only)"),
    piston("Mercedes-AMG ONE 1.6 V6 turbo", "高性能（F1 衍生）", 1.599, 422, 9000, 11000, label="出廠標稱 (ICE only)"),
    piston("BMW M3 Competition S58 3.0 I6 twin-turbo", "高性能", 2.993, 375, 6250, 7200),
    piston("VW Golf GTI EA888 evo4 2.0 TSI", "主流 2 L 渦輪", 1.984, 180, "5000-6500", None),
    lpi,
]
# GTI BMEP range
benchmarks[4]["BMEP_MPa_4stroke_at_5000_6500"] = [round(bmep_MPa(180, 1.984, 6500, 2), 2), round(bmep_MPa(180, 1.984, 5000, 2), 2)]

sources = {
    "Mazda RENESIS 184 kW/8500 rpm, 654cc x2": "https://newsroom.mazda.com/en/publicity/release/2003/200311/1119e.html",
    "Mazda RENESIS rev limit 9000 (tech review)": "https://www.mazda.com/content/dam/mazda/corporate/mazda-com/en/pdf/innovation/monozukuri/technology/tech-review/2003/2003_no007.pdf",
    "RENESIS ~112 kg (secondary)": "https://www.motorreviewer.com/engine.php?engine_id=102",
    "Wankel displacement conventions (geometric/equivalent/thermodynamic), P = pme*Vh*N/nc": "https://en.wikipedia.org/wiki/Wankel_engine",
    "SAE J1220 three definitions (Ludvigsen)": "https://www.hemmings.com/stories/how-big-are-wankel-engines/",
    "Czinger 21C 2.88 L, 950 hp ICE": "https://www.czinger.com/news/5",
    "Czinger specs 245 kW/l": "https://www.czinger.com/specs",
    "AMG ONE 422 kW (574 PS) @9000, 1.6 L, 11000 redline": "https://media.mercedes-benz.com/en/article/f2612158-3abe-409c-8b75-6581489ee0f2",
    "BMW M3 Competition 375 kW, 125.3 kW/l": "https://newsroom.bmwgroup.com/emea/the-new-bmw-m3-competition-saloon-and-bmw-m4-competition-coupe",
    "VW Golf GTI 180 kW (245 PS), 1984 cc": "https://www.volkswagen-newsroom.com/en/the-new-golf-gti-international-media-drive-6282/engine-of-the-new-golf-gti-6285",
    "LiquidPiston XTS-210 brochure 19.3 kW @6500, 210 cc, 21.2 kg": "https://uploads-ssl.webflow.com/5f6086e9bbbabd41a20f2984/642709b419bb7aa6e960c736_LPI%20%20Brocher%2020230303.pdf",
    "Prior art spherical mechanism US4877379A": "https://patents.google.com/patent/US4877379",
}

out = {
    "metadata": {
        "generated": "2026-12-08",
        "concept_status": src["metadata"]["status"],
        "formulas": {
            "general": "P = BMEP * Vd * N / nc",
            "nc2": "4-stroke piston; rotary using equivalent displacement (2 chambers/rotor): P[kW] = BMEP[MPa]*Vd[L]*rpm/120",
            "nc1": "rotary using geometric displacement (1 chamber/rotor): P[kW] = BMEP[MPa]*Vd[L]*rpm/60"
        }
    },
    "geometry_check": geometry,
    "concept_formula_power": formula,
    "consistency": consistency,
    "benchmarks": benchmarks,
    "sources": sources,
}
json.dump(out, open("power_check.json", "w"), indent=2, ensure_ascii=False)
print(json.dumps({k: out[k] for k in ["geometry_check", "concept_formula_power", "consistency", "benchmarks"]}, indent=1, ensure_ascii=False))
