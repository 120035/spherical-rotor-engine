"""Corner intent geometry v2: adopt B side-film, D=0.02–0.03, float/spring specs, budgets."""
from __future__ import annotations
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "theory_corner"))
sys.path.insert(0, str(ROOT / "theory_seal"))
from corner_leak import duct_Q_std_Lpm
from common import slit_Q_std

N_J = 4
MUST, TARGET = 54.0, 18.0

def duct(a, b, L):
    return duct_Q_std_Lpm(a, b, L)[0]

def lam(h, w, L):
    return slit_Q_std(h * 1e-3, w * 1e-3, L * 1e-3) * 60000

def use(a, b, L):
    d = duct(a, b, L)
    s = lam(min(a, b), max(a, b), L)
    return min(d, s), d, s

def per_ch(q_j, mult=1):
    return q_j * mult * N_J

# --- adopted geometry ---
R_HOUSING = 80.90
CORNER_OUTER = 80.85
COLD_RADIAL_GAP = R_HOUSING - CORNER_OUTER  # 0.05
HOT_CLOSURE = 0.166  # relative radial closure (prior thermal)
RADIAL_FLOAT_MIN = 0.20  # >= hot closure + margin
AXIAL_SPRING_STROKE_MIN = 0.15
CORNER_PROTRUSION_COLD = 0.05  # match side-seal land
SIDE_FILM = 0.12  # rotor face ↔ side plate (cold rig)
SIDE_SEAL_THICK = 0.90
B_GAP_TO_CORNER = 0.15
D_ADOPTED = 0.025  # mid of 0.02–0.03
D_RANGE = [0.02, 0.03]
END_BAND = 0.65
EXPOSED_RADIAL_D = 1.53  # slot mouth 79.37 → housing 80.90
D_FLOW_LEN = 1.9
A_FLOW_LEN = 2.8  # corner tangential face length for A'
A_BAND_AXIAL = END_BAND  # 0.65 filled

# B adoption rationale (geometry, not orifice guess):
# - Side seal thickness 0.9 mm is the *groove-tangential* thickness, NOT the axial passage height.
# - Cold-rig design side clearance rotor face↔plate = 0.12 mm (cad_m1_cold_rig_shaft).
# - Side seal is spring-loaded axially against the plate (protrusion 0.05); open axial height
#   at the side-seal-end ↔ corner interface is therefore the side-film land 0.12 mm.
# - Prior 0.15×0.9 misread thickness as axial height → ~7× overstatement.
B_ADOPTED_SECTION = [B_GAP_TO_CORNER, SIDE_FILM]  # 0.15 × 0.12
B_FLOW_LEN = SIDE_SEAL_THICK

paths = {}
# A'
for h, key in [(0.005, "A_contact_5um"), (0.010, "A_contact_10um"),
               (0.050, "A_rigid_cold_0.05"), (0.220, "A_rigid_cold_0.22")]:
    q, d, s = use(h, A_BAND_AXIAL, A_FLOW_LEN)
    paths[key] = dict(section_mm=[h, A_BAND_AXIAL], L_mm=A_FLOW_LEN,
                      Lpm_per_j=q, Lpm_per_ch=per_ch(q))
# D
for g, key in [(0.02, "D_0.02"), (0.025, "D_0.025"), (0.03, "D_0.03"), (0.05, "D_0.05")]:
    q, d, s = use(g, EXPOSED_RADIAL_D, D_FLOW_LEN)
    paths[key] = dict(section_mm=[g, EXPOSED_RADIAL_D], L_mm=D_FLOW_LEN,
                      Lpm_per_j=q, Lpm_per_ch=per_ch(q))
# B
qB, _, _ = use(B_GAP_TO_CORNER, SIDE_FILM, B_FLOW_LEN)
paths["B_adopted_side_film"] = dict(
    section_mm=B_ADOPTED_SECTION, L_mm=B_FLOW_LEN, Lpm_per_j=qB, Lpm_per_ch=per_ch(qB),
    note="adopted: side-film axial height 0.12")
qBp, _, _ = use(0.15, 0.9, 0.9)
paths["B_rejected_prev_0.15x0.9"] = dict(
    section_mm=[0.15, 0.9], L_mm=0.9, Lpm_per_j=qBp, Lpm_per_ch=per_ch(qBp),
    note="rejected misread of seal thickness as axial height")

# Combinations (A'+D+B); C seat assumed closed by true corner seat → not in primary budget
def combo(a_key, d_key, b_key="B_adopted_side_film"):
    return round(paths[a_key]["Lpm_per_ch"] + paths[d_key]["Lpm_per_ch"] + paths[b_key]["Lpm_per_ch"], 2)

combos = {
    "optimistic": {
        "parts": {"A": "A_contact_10um", "D": "D_0.02", "B": "B_adopted_side_film"},
        "Lpm_per_ch": combo("A_contact_10um", "D_0.02"),
        "note": "radial float → contact film 5–10 μm; D at 0.02",
    },
    "nominal": {
        "parts": {"A": "A_rigid_cold_0.05", "D": "D_0.025", "B": "B_adopted_side_film"},
        "Lpm_per_ch": combo("A_rigid_cold_0.05", "D_0.025"),
        "note": "cold geometric A' 0.05 with float spring to shell; D mid 0.025",
    },
    "conservative": {
        "parts": {"A": "A_rigid_cold_0.05", "D": "D_0.03", "B": "B_adopted_side_film"},
        "Lpm_per_ch": combo("A_rigid_cold_0.05", "D_0.03"),
        "note": "D at upper 0.03; still side-film B",
    },
    "no_float_rigid_0.22": {
        "parts": {"A": "A_rigid_cold_0.22", "D": "D_0.025", "B": "B_adopted_side_film"},
        "Lpm_per_ch": combo("A_rigid_cold_0.22", "D_0.025"),
        "note": "if no radial float (leave 0.22 cold) — fails target; shows why float is required",
    },
}

for name, c in combos.items():
    c["pass_must_54"] = c["Lpm_per_ch"] <= MUST
    c["pass_target_18"] = c["Lpm_per_ch"] <= TARGET

float_spec = {
    "problem": "hot radial closure 0.166 mm > cold gap 0.05 → rigid corner hard-locks",
    "radial_float": {
        "travel_min_mm": RADIAL_FLOAT_MIN,
        "spring_direction": "radially_outward_toward_housing",
        "extended_outer_r_mm": CORNER_OUTER,
        "housing_r_mm": R_HOUSING,
        "cold_geometric_gap_mm": COLD_RADIAL_GAP,
        "hot_relative_closure_mm": HOT_CLOSURE,
        "seat_radial_fit_loose_mm": [0.02, 0.04],
        "note": "seat allows ≥0.20 mm retract under thermal growth while cold spring holds outer face at 80.85",
    },
    "axial_spring": {
        "stroke_min_mm": AXIAL_SPRING_STROKE_MIN,
        "cold_protrusion_past_rotor_face_mm": CORNER_PROTRUSION_COLD,
        "side_film_rotor_to_plate_mm": SIDE_FILM,
        "spring_direction": "axially_outward_toward_side_plate",
        "interference_if_rigid_protrusion_0.2": round(0.20 - SIDE_FILM, 3),
        "note": "match side-seal land (0.05 protrusion); stroke ≥0.15 avoids hard lock vs 0.12 side film",
    },
}

intent = {
    "corner_radial_outer_x_mm": CORNER_OUTER,
    "housing_x_mm": R_HOUSING,
    "cold_radial_gap_mm": COLD_RADIAL_GAP,
    "axial_end_band_fill_mm": END_BAND,
    "D_corner_apex_axial_mm": D_ADOPTED,
    "D_range_mm": D_RANGE,
    "B_side_seal_end_to_corner_mm": B_GAP_TO_CORNER,
    "B_axial_height_adopted_mm": SIDE_FILM,
    "B_section_adopted_mm": B_ADOPTED_SECTION,
    "B_rejected_prev_mm": [0.15, 0.9],
    "B_adoption_reason": (
        "側密封厚 0.9 係槽切向厚度，唔係軸向通道高；"
        "冷拖軸系設計轉子面↔側板側隙 0.12；側密封軸向彈簧貼板後，"
        "端頭↔corner 剩餘開口高度＝側隙膜 0.12。"
    ),
    "side_seal_extension_approx_mm": 2.45,
    "apex_cold_radial_clearance_mm": 0.22,
    "rotor_corner_seat": "cut seat = corner envelope + radial float travel ≥0.20 + fit 0.02–0.04; removes overlaps",
}

out = {
    "title": "Corner 意圖幾何 v2（可造機／可詢價封口）",
    "generated_local": "2026-12-08 HKT",
    "authorized_by": "pt415u",
    "gates_unchanged": {"must_Lpm": MUST, "target_1pct_Lpm": TARGET, "fmep_MPa_at_6k": 0.25},
    "intent_geometry": intent,
    "float_and_spring_spec": float_spec,
    "paths": {k: {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items()}
              for k, v in paths.items()},
    "combinations_per_chamber_Lpm": combos,
    "verdict": (
        f"名義 ≈{combos['nominal']['Lpm_per_ch']} L/min／腔 → 過 ≤54；"
        f"樂觀 ≈{combos['optimistic']['Lpm_per_ch']} → 過 ≤18；"
        "條件：徑向浮動＋D=0.02–0.03＋B 側隙膜。"
    ),
    "not_done": ["RFQ", "order", "cold_drag_test"],
}

# write JSON next to root + intent folder
for p in [HERE / "intent_paths_v2.json", ROOT / "theory_corner_intent_v2.json"]:
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")

# pretty print
print("B adopted", paths["B_adopted_side_film"]["Lpm_per_ch"])
print("D 0.02/0.025/0.03", paths["D_0.02"]["Lpm_per_ch"], paths["D_0.025"]["Lpm_per_ch"], paths["D_0.03"]["Lpm_per_ch"])
print("A 0.05/contact10/0.22", paths["A_rigid_cold_0.05"]["Lpm_per_ch"], paths["A_contact_10um"]["Lpm_per_ch"], paths["A_rigid_cold_0.22"]["Lpm_per_ch"])
for k, v in combos.items():
    print(f"combo {k}: {v['Lpm_per_ch']} must={v['pass_must_54']} tgt={v['pass_target_18']}")
