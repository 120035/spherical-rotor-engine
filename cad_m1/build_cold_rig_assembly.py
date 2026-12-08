#!/usr/bin/env python3
"""M2 cold-rig total assembly + oil/coolant schematic + BOM (CadQuery).

Locked: 0.30 L core; deep-groove main bearings; keyed output stub;
Al rotor + CI seals; M2 gates unchanged. Generic textbook oil-cooled rotor
description — no patent-specific internals.

Strategy: compound existing STEP where possible; oil/coolant as schematic
solids (galleries) rather than heavy boolean cuts on trochoid housing.
If full STEP merge fails/times out → subset + list not_merged.
"""
from __future__ import annotations

import csv
import json
import math
import shutil
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import cadquery as cq
from cadquery import exporters

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
RIG = OUT / "shaft_rig"
SEALS = OUT / "seals"
ASM_DIR = OUT / "assembly_cold_rig"
sys.path.insert(0, str(OUT))
import build_wankel_m1 as m1  # noqa: E402
import build_cold_rig_shaft as shaft  # noqa: E402

E, R, B = m1.E, m1.R, m1.B
SIDE = m1.SIDE_PLATE_MM
WALL = m1.WALL_RADIAL_MM
TZ = ZoneInfo("Asia/Hong_Kong")

# ---- keyway on output stub (locked) ----
KEYWAY = {
    "width_mm": 5.0,
    "depth_mm": 2.5,
    "length_mm": 18.0,
    "note": "輸出端鍵槽假設；待聯軸器規格",
}

# ---- oil / coolant schematic assumptions ----
OIL = {
    "inlet_od_mm": 10.0,
    "gallery_id_mm": 6.0,
    "rotor_channel_od_mm": 55.0,
    "rotor_channel_id_mm": 46.0,
    "rotor_channel_h_mm": 8.0,
    "return_od_mm": 8.0,
    "pump": {
        "type": "electric_external_gerotor_or_vane_assumed",
        "displacement_cc_per_rev_assumed": 4.0,
        "target_flow_L_min_at_6000_note": "待校：冷拖軸承+轉子噴油；暫 4–8 L/min 級",
        "drive": "independent_electric_per_M2_plan",
    },
}
COOLANT = {
    "jacket_radial_inset_mm": 4.0,
    "jacket_h_fraction_of_B": 0.72,
    "port_od_mm": 12.0,
    "n_circumferential_drills": 8,
    "drill_d_mm": 8.0,
}


def now_local() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M HKT")


def cyl(d: float, h: float, z0: float, x: float = 0.0, y: float = 0.0) -> cq.Workplane:
    return (
        cq.Workplane("XY")
        .transformed(offset=(x, y, z0))
        .circle(d / 2.0)
        .extrude(h)
    )


def ring(od: float, id_: float, h: float, z0: float, x: float = 0.0, y: float = 0.0) -> cq.Workplane:
    return cyl(od, h, z0, x, y).cut(cyl(id_, h + 0.2, z0 - 0.1, x, y))


def tube(od: float, id_: float, h: float, z0: float, x: float = 0.0, y: float = 0.0) -> cq.Workplane:
    return ring(od, id_, h, z0, x, y)


def try_import_step(path: Path):
    if not path.exists():
        return None, f"missing:{path.name}"
    try:
        return cq.importers.importStep(str(path)), None
    except Exception as ex:  # noqa: BLE001
        return None, f"import_fail:{path.name}:{type(ex).__name__}"


def compound_list(parts: list) -> cq.Workplane:
    assert parts
    wp = parts[0]
    for p in parts[1:]:
        try:
            wp = wp.union(p)
        except Exception:
            # fallback: compound without boolean fuse
            wp = cq.Compound.makeCompound(
                [wp.val() if hasattr(wp, "val") else wp]
                + [p.val() if hasattr(p, "val") else p]
            )
            # wrap back
            wp = cq.Workplane("XY").newObject([wp])
            break
    return wp


def fuse_soft(parts: list):
    """Prefer compound (no boolean) for heavy STEP — faster, assembly intent only."""
    shapes = []
    for p in parts:
        if p is None:
            continue
        if isinstance(p, cq.Workplane):
            for s in p.solids().vals():
                shapes.append(s)
            if not p.solids().vals():
                # maybe already a compound
                v = p.val()
                shapes.append(v)
        else:
            shapes.append(p)
    if not shapes:
        raise RuntimeError("no shapes to compound")
    return cq.Workplane("XY").newObject([cq.Compound.makeCompound(shapes)])


def build_keyway_cutter(stations: dict) -> cq.Workplane:
    """Rectangular keyway pocket on output stub (top of shaft, +Y)."""
    z0 = stations["output_stub_z0_mm"] + 3.0
    L = KEYWAY["length_mm"]
    W = KEYWAY["width_mm"]
    D = KEYWAY["depth_mm"]
    r = stations["main_journal_d_mm"] / 2.0
    # pocket centred on +Y periphery
    return (
        cq.Workplane("XY")
        .transformed(offset=(0, r - D / 2.0, z0))
        .box(W, D + 0.2, L, centered=(True, True, False))
    )


def build_shaft_with_keyway() -> tuple[cq.Workplane, dict, str]:
    shaft_wp, stations = shaft.build_eccentric_shaft()
    cutter = build_keyway_cutter(stations)
    try:
        shaft_wp = shaft_wp.cut(cutter)
        note = "keyed_output_stub_cut"
    except Exception as ex:  # noqa: BLE001
        note = f"keyway_cut_failed:{type(ex).__name__}; BOM still lists keyway"
    return shaft_wp, stations, note


def build_oil_galleries(stations: dict) -> tuple[cq.Workplane, dict]:
    """Schematic oil path: end-cover inlet → axial gallery → ecc spray → rotor annulus → return."""
    parts = []
    meta = {"style": "schematic_tubes_not_patent_copy", "assumption": True}

    # Schematic pipes as solid cylinders/rings (visual only; not patent internals)
    parts.append(cyl(OIL["inlet_od_mm"], 30.0, stations["seal_exh_z0_mm"] - 2.0, x=28.0, y=0.0))
    # Axial gallery proxy along main axis (hollow thin tube around shaft clearance)
    z_ax0 = stations["seal_exh_z0_mm"]
    z_ax1 = stations["ecc_journal_z1_mm"]
    h_ax = z_ax1 - z_ax0
    parts.append(tube(14.0, 10.0, h_ax, z_ax0))
    # Spray jets from ecc journal toward rotor oil channels (3 radial stubs)
    ez = stations["ecc_journal_z0_mm"] + 10.0
    for ang in (0.0, 120.0, 240.0):
        rad = math.radians(ang)
        x = E + 18.0 * math.cos(rad)
        y = 18.0 * math.sin(rad)
        parts.append(cyl(4.0, 8.0, ez, x=x, y=y))
    # Rotor internal oil-cooling annulus (generic textbook "oil-cooled rotor" — schematic)
    ch_h = OIL["rotor_channel_h_mm"]
    z_ch = (B - ch_h) / 2.0
    parts.append(
        ring(
            OIL["rotor_channel_od_mm"],
            OIL["rotor_channel_id_mm"],
            ch_h,
            z_ch,
            x=E,
            y=0.0,
        )
    )
    # Return line proxy (intake side)
    parts.append(cyl(OIL["return_od_mm"], 25.0, stations["seal_int_z0_mm"], x=-28.0, y=0.0))

    gal = parts[0]
    for p in parts[1:]:
        gal = gal.union(p)
    meta.update(
        {
            "elements": [
                "inlet_pipe_proxy",
                "axial_gallery_tube",
                "ecc_spray_stubs_x3",
                "rotor_oil_annulus_schematic",
                "return_pipe_proxy",
            ],
            "pump": OIL["pump"],
            "note_zh": "Mazda 式油冷轉子＝轉子內部走油帶走熱（通用描述）；本模型只示意環道＋噴油 stub，唔抄任何專利內部結構。",
        }
    )
    return gal, meta


def build_coolant_jacket() -> tuple[cq.Workplane, dict]:
    """Schematic circumferential coolant band outside trochoid wall (not a boolean cut)."""
    a = np.linspace(0, 2 * math.pi, 360, endpoint=False)
    inner = m1.housing_xy(a)  # trochoid
    # mid-wall radius band: offset outward by WALL - jacket_inset for outer, WALL-jacket for inner of jacket
    d1 = np.column_stack(
        [-3 * E * np.sin(3 * a) - R * np.sin(a), 3 * E * np.cos(3 * a) + R * np.cos(a)]
    )
    tang = d1 / np.linalg.norm(d1, axis=1)[:, None]
    nrm = np.column_stack([-tang[:, 1], tang[:, 0]])
    # ensure outward
    mid = inner.mean(axis=0)
    dots = ((inner + nrm) - mid)
    if np.mean(np.sum(dots * nrm, axis=1)) < 0:
        nrm = -nrm
    inset = COOLANT["jacket_radial_inset_mm"]
    jacket_inner = inner + nrm * (WALL - inset - 3.0)
    jacket_outer = inner + nrm * (WALL - inset)
    h = B * COOLANT["jacket_h_fraction_of_B"]
    z0 = (B - h) / 2.0
    # downsample for CAD
    step = 4
    ji = jacket_inner[::step]
    jo = jacket_outer[::step]
    outer_wp = m1.make_wire_from_xy(jo).extrude(h)
    inner_wp = m1.make_wire_from_xy(ji).extrude(h)
    jacket = outer_wp.cut(inner_wp).translate((0, 0, z0))
    # coolant ports (two stubs)
    ports = []
    for ang_deg, label in ((20.0, "coolant_in"), (200.0, "coolant_out")):
        ang = math.radians(ang_deg)
        # pick a point on jacket outer
        idx = int(ang_deg / 360.0 * len(jo)) % len(jo)
        x, y = float(jo[idx, 0]), float(jo[idx, 1])
        ports.append(cyl(COOLANT["port_od_mm"], 18.0, z0 + h / 2 - 6.0, x=x * 1.02, y=y * 1.02))
    for p in ports:
        jacket = jacket.union(p)
    # circumferential drill-band proxies (small cylinders)
    n = COOLANT["n_circumferential_drills"]
    for i in range(n):
        ang = 2 * math.pi * i / n
        idx = int(i / n * len(jo)) % len(jo)
        x, y = float(jo[idx, 0]), float(jo[idx, 1])
        jacket = jacket.union(cyl(COOLANT["drill_d_mm"], h * 0.5, z0 + h * 0.25, x=x, y=y))
    meta = {
        "style": "circumferential_jacket_band_plus_ports_schematic",
        "height_mm": h,
        "z0_mm": z0,
        "ports": ["coolant_in", "coolant_out"],
        "n_drill_proxies": n,
        "assumption": True,
        "note_zh": "殼周向簡化冷卻腔／鑽孔帶示意；非 CFD 優化水道。",
    }
    return jacket, meta


def export_wp(wp, path_stem: Path) -> dict:
    path_stem.parent.mkdir(parents=True, exist_ok=True)
    step = path_stem.with_suffix(".step")
    stl = path_stem.with_suffix(".stl")
    exporters.export(wp, str(step))
    exporters.export(wp, str(stl))
    return {"step": str(step), "stl": str(stl)}


def shots_schematic(stations: dict, oil_meta: dict, cool_meta: dict, paths: dict) -> dict:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

    out = {}
    # XZ stack
    fig, ax = plt.subplots(figsize=(11, 5.5))
    # housing band
    ax.add_patch(Rectangle((-R - WALL, 0), 2 * (R + WALL), B, fill=True, fc="#cbd5e1", alpha=0.5, label="housing"))
    ax.add_patch(Rectangle((-R, 0), 2 * R, B, fill=False, ec="#334155", lw=1.2))
    # rotor
    ax.add_patch(Rectangle((-R * 0.55 + E, 0), R * 1.1, B, fill=True, fc="#94a3b8", alpha=0.55, label="rotor"))
    # side plates
    ax.add_patch(Rectangle((-R - WALL, -SIDE), 2 * (R + WALL), SIDE, fill=True, fc="#64748b", alpha=0.7))
    ax.add_patch(Rectangle((-R - WALL, B), 2 * (R + WALL), SIDE, fill=True, fc="#64748b", alpha=0.7))
    # shaft main
    ax.add_patch(
        Rectangle(
            (-10, stations["drive_stub_z0_mm"]),
            20,
            stations["output_stub_z1_mm"] - stations["drive_stub_z0_mm"],
            fill=True,
            fc="#1e293b",
            alpha=0.85,
            label="shaft",
        )
    )
    # ecc
    ax.add_patch(
        Rectangle(
            (E - 15, stations["ecc_journal_z0_mm"]),
            30,
            stations["ecc_journal_z1_mm"] - stations["ecc_journal_z0_mm"],
            fill=True,
            fc="#e11d48",
            alpha=0.8,
            label="ecc journal",
        )
    )
    # oil annulus
    ch_h = OIL["rotor_channel_h_mm"]
    z_ch = (B - ch_h) / 2.0
    ax.add_patch(
        Rectangle(
            (E - OIL["rotor_channel_od_mm"] / 2, z_ch),
            OIL["rotor_channel_od_mm"],
            ch_h,
            fill=True,
            fc="#f59e0b",
            alpha=0.7,
            label="rotor oil channel",
        )
    )
    # coolant jacket band height
    h = cool_meta["height_mm"]
    z0 = cool_meta["z0_mm"]
    ax.add_patch(
        Rectangle(
            (R + WALL - 8, z0),
            6,
            h,
            fill=True,
            fc="#0ea5e9",
            alpha=0.75,
            label="coolant jacket",
        )
    )
    ax.set_aspect("equal")
    ax.set_xlabel("X mm")
    ax.set_ylabel("Z mm")
    ax.set_title("M2 cold rig — XZ schematic (oil amber / coolant blue)")
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(True, alpha=0.3)
    p1 = OUT / "shot_cold_rig_xz.png"
    fig.tight_layout()
    fig.savefig(p1, dpi=140)
    plt.close(fig)
    out["xz"] = str(p1)

    # exploded Z list
    fig, ax = plt.subplots(figsize=(9, 6))
    items = [
        ("drive motor (ext)", -90, "#94a3b8"),
        ("end cover exh + oil seal + main brg", stations["seal_exh_z0_mm"] - 8, "#64748b"),
        ("side plate exhaust + sideport", -SIDE / 2, "#475569"),
        ("housing + coolant jacket", B / 2, "#0ea5e9"),
        ("rotor + seals + oil annulus", B / 2 + 8, "#f59e0b"),
        ("side plate intake + sideport", B + SIDE / 2, "#475569"),
        ("end cover int + oil seal + main brg", stations["seal_int_z0_mm"] + 4, "#64748b"),
        ("output stub keyway → torque sensor", stations["output_stub_z0_mm"] + 10, "#1e293b"),
        ("oil pump (independent electric)", -70, "#f59e0b"),
    ]
    for i, (lab, z, c) in enumerate(items):
        y = 8 - i
        ax.barh([y], [40], left=z - 20, color=c, alpha=0.85, height=0.7)
        ax.text(z + 22, y, lab, va="center", fontsize=9)
    ax.set_yticks([])
    ax.set_xlabel("Z mm (approx)")
    ax.set_title("Cold-rig stack (schematic exploded)")
    ax.grid(True, axis="x", alpha=0.3)
    p2 = OUT / "shot_cold_rig_exploded.png"
    fig.tight_layout()
    fig.savefig(p2, dpi=140)
    plt.close(fig)
    out["exploded"] = str(p2)

    # oil/coolant plan
    fig, ax = plt.subplots(figsize=(7, 7))
    a = np.linspace(0, 2 * math.pi, 400)
    hy = m1.housing_xy(a)
    ax.plot(hy[:, 0], hy[:, 1], "k-", lw=1.0, label="trochoid")
    circ = plt.Circle((E, 0), OIL["rotor_channel_od_mm"] / 2, fill=False, ec="#f59e0b", lw=2, label="rotor oil")
    circ2 = plt.Circle((E, 0), OIL["rotor_channel_id_mm"] / 2, fill=False, ec="#f59e0b", lw=1.2, ls="--")
    ax.add_patch(circ)
    ax.add_patch(circ2)
    ax.plot([28], [0], "o", color="#f59e0b", label="oil inlet proxy")
    ax.plot([-28], [0], "s", color="#f59e0b", label="oil return proxy")
    ax.plot([R + WALL - 4], [0], "o", color="#0ea5e9", markersize=10, label="coolant port")
    ax.set_aspect("equal")
    ax.set_title("Oil / coolant plan (schematic)")
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)
    p3 = OUT / "shot_cold_rig_oil_coolant_plan.png"
    fig.tight_layout()
    fig.savefig(p3, dpi=140)
    plt.close(fig)
    out["oil_coolant_plan"] = str(p3)
    return out


def bom_rows() -> list[dict]:
    """Full cold-rig BOM — materials/process assumptions; cost 待詢價."""
    rows = [
        dict(pn="CR-HSG-001", name="轉子殼（trochoid housing）", qty=1, material="鋁合金殼＋鐵襯（假設）或鑄鐵", process="CNC／鑄造後精加工", source="housing.step", status="已有 STEP", cost_class="原型機加工", cost_hkd="待詢價", note="含周向冷卻腔示意；真水道待鑽／鑄"),
        dict(pn="CR-SP-EXH-001", name="側板（排氣側＋真側口）", qty=1, material="鋁合金或鋼板（假設）", process="CNC", source="side_plate_exhaust_sideport.step", status="已有 STEP", cost_class="原型機加工", cost_hkd="待詢價", note="側口剪影已對齊 M1"),
        dict(pn="CR-SP-INT-001", name="側板（進氣側＋真側口）", qty=1, material="鋁合金或鋼板（假設）", process="CNC", source="side_plate_intake_sideport.step", status="已有 STEP", cost_class="原型機加工", cost_hkd="待詢價", note=""),
        dict(pn="CR-ROT-001", name="轉子（含密封槽＋升級內孔⌀42.1）", qty=1, material="鋁合金（鎖定）", process="CNC", source="rotor_grooved.step + bore upgrade note", status="已有 STEP（孔仍待打回實體）", cost_class="原型機加工", cost_hkd="待詢價", note="Vs／CR9 不變；內孔由 proxy→⌀42.1 待合體"),
        dict(pn="CR-APX-001", name="Apex 密封", qty=3, material="鑄鐵（鎖定）", process="磨／線割", source="seals/apex_seals.step", status="已有 STEP", cost_class="原型機加工", cost_hkd="待詢價", note="1.9×5.4×60.4 mm 假設"),
        dict(pn="CR-SSD-001", name="側密封", qty=6, material="鑄鐵（鎖定）", process="磨／線割", source="seals/side_seals.step", status="已有 STEP", cost_class="原型機加工", cost_hkd="待詢價", note=""),
        dict(pn="CR-CNR-001", name="Corner 密封（簡化銷）", qty=6, material="鑄鐵／鋼銷（假設）", process="車／磨", source="seals/corner_seals.step", status="已有 STEP", cost_class="原型機加工", cost_hkd="待詢價", note="簡化幾何"),
        dict(pn="CR-SPR-001", name="密封彈簧／波形簧（估計）", qty=15, material="彈簧鋼", process="外購", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="力曲線未定；apex×3＋側×6＋corner 估計"),
        dict(pn="CR-SHA-001", name="偏心軸（含輸出鍵槽）", qty=1, material="鋼（假設）", process="車／銑／磨", source="shaft_rig/eccentric_shaft.step＋鍵槽", status="已有 STEP（鍵槽本輪補）", cost_class="原型機加工", cost_hkd="待詢價", note="e=11.6；輸出鍵槽 5×2.5×18 假設"),
        dict(pn="CR-BRG-M-001", name="主軸承（深溝球 like 6004）", qty=2, material="軸承鋼", process="外購", source="shaft_rig/main_bearing_*.step", status="已有 STEP（外形）", cost_class="外購", cost_hkd="待詢價", note="20×42×12；真型號待選"),
        dict(pn="CR-BRG-E-001", name="偏心軸承", qty=1, material="軸承鋼", process="外購", source="shaft_rig/ecc_bearing.step", status="已有 STEP（外形）", cost_class="外購", cost_hkd="待詢價", note="30×42×20 假設"),
        dict(pn="CR-OSL-001", name="軸向油封（徑向唇）", qty=2, material="NBR／FKM（假設）", process="外購", source="shaft_rig/oil_seal_*.step", status="已有 STEP（外形）", cost_class="外購", cost_hkd="待詢價", note="⌀20/⌀35/7"),
        dict(pn="CR-ECV-EXH-001", name="端蓋（排氣側）", qty=1, material="鋁合金（假設）", process="CNC", source="shaft_rig/end_cover_exh.step", status="已有 STEP", cost_class="原型機加工", cost_hkd="待詢價", note="含軸承座／油封座／進油口示意"),
        dict(pn="CR-ECV-INT-001", name="端蓋（進氣側）", qty=1, material="鋁合金（假設）", process="CNC", source="shaft_rig/end_cover_int.step", status="已有 STEP", cost_class="原型機加工", cost_hkd="待詢價", note=""),
        dict(pn="CR-GEAR-001", name="正時齒輪／固定齒輪", qty=1, material="鋼", process="外購／滾齒", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="冷拖可暫用代理固定比；點火前要實體"),
        dict(pn="CR-OIL-PMP-001", name="獨立電動機油泵", qty=1, material="總成", process="外購", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="對齊 M2：唔靠軸驅；排量假設 ~4 cc/rev，流量 4–8 L/min 待校"),
        dict(pn="CR-OIL-SEP-001", name="油氣分離器／回油收集", qty=1, material="鋁／鋼", process="外購／改裝", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="竄油計量用"),
        dict(pn="CR-OIL-TNK-001", name="油箱＋稱重台接口", qty=1, material="鋼／鋁", process="外購／焊接", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note=""),
        dict(pn="CR-OIL-GAL-001", name="油道示意件（進／軸向／噴／轉子環／回）", qty=1, material="示意／後鑽入實件", process="示意 CAD＋實件鑽孔", source="assembly_cold_rig/oil_galleries.*", status="已有 STEP（示意）", cost_class="原型機加工", cost_hkd="待詢價", note="非專利內部結構"),
        dict(pn="CR-CLT-JK-001", name="殼冷卻套／周向鑽孔帶示意", qty=1, material="與殼一體或外夾套", process="鑄造／CNC 鑽", source="assembly_cold_rig/coolant_jacket.*", status="已有 STEP（示意）", cost_class="原型機加工", cost_hkd="待詢價", note=""),
        dict(pn="CR-CLT-FIT-001", name="冷卻液進出接口（軟管接頭）", qty=2, material="黃銅／鋁", process="外購", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="⌀12 級假設"),
        dict(pn="CR-CLT-PMP-001", name="冷卻液循環泵＋恆溫", qty=1, material="總成", process="外購／rig", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="M2：液 30±5°C"),
        dict(pn="CR-FST-001", name="端蓋螺栓 M6（估計）", qty=12, material="8.8 級鋼", process="外購", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="每蓋 6；PCD 70"),
        dict(pn="CR-FST-002", name="定位銷 ⌀5（估計）", qty=4, material="鋼", process="外購", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="每蓋 2"),
        dict(pn="CR-FST-003", name="殼／側板緊固件包（估計）", qty=1, material="鋼", process="外購", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="數量待裝配圖"),
        dict(pn="CR-KEY-001", name="輸出鍵", qty=1, material="鋼", process="外購／銑", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="配 5×2.5 鍵槽"),
        dict(pn="CR-SNS-TQ-001", name="扭矩／轉速傳感器安裝座", qty=1, material="鋁", process="CNC／外購適配", source="—", status="僅規格（可選）", cost_class="外購", cost_hkd="待詢價", note="M2 必須量扭矩"),
        dict(pn="CR-SNS-T-001", name="溫度傳感器座（殼／側板／軸承）", qty=6, material="不鏽鋼套筒", process="外購／鑽孔攻牙", source="—", status="僅規格（可選）", cost_class="外購", cost_hkd="待詢價", note=""),
        dict(pn="CR-SNS-P-001", name="室內測壓孔／火花塞孔適配", qty=1, material="鋼適配", process="改裝", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="冷拖可裝壓電傳感器"),
        dict(pn="CR-MNT-001", name="機腳／防護罩／聯軸器", qty=1, material="鋼／鋁", process="焊接／外購", source="—", status="僅規格", cost_class="外購", cost_hkd="待詢價", note="rig 安全件"),
    ]
    return rows


def write_bom(rows: list[dict], extra: dict) -> dict:
    generated = now_local()
    md_lines = [
        "# M2 冷態 rig 總裝配與落料（BOM）",
        "",
        f"**生成**：{generated}（Asia/Hong_Kong）",
        "**依據**：Ching「go」→ 總裝配＋油／水道簡化＋落料",
        "**鎖定**：0.30 L；主軸承深溝球；輸出鍵槽；鋁轉子＋鑄鐵密封；**唔改** M2 試驗門檻",
        "**成本**：無可靠報價 → 一律「待詢價」；只分原型機加工 vs 外購",
        "",
        "## 一句結論",
        "",
        extra.get("one_liner", ""),
        "",
        "## 裝配狀態",
        "",
        f"- 總裝 STEP：`{extra.get('assembly_step', '無')}`",
        f"- 總裝 STL：`{extra.get('assembly_stl', '無')}`",
        f"- 合併模式：{extra.get('merge_mode', '')}",
        f"- 未併入：{', '.join(extra.get('not_merged', [])) or '（無）'}",
        "",
        "## 油／水道假設",
        "",
        extra.get("fluid_md", ""),
        "",
        "## BOM 表",
        "",
        "| 件號 | 名稱 | 數量 | 材料假設 | 製程 | 來源／狀態 | 成本類 | 港幣 | 備註 |",
        "|---|---|---:|---|---|---|---|---|---|",
    ]
    for r in rows:
        md_lines.append(
            f"| {r['pn']} | {r['name']} | {r['qty']} | {r['material']} | {r['process']} | "
            f"{r['source']}／{r['status']} | {r['cost_class']} | {r['cost_hkd']} | {r['note']} |"
        )
    md_lines += [
        "",
        f"**BOM 行數**：{len(rows)}",
        "",
        "## 仲欠",
        "",
        "- 真實軸承型號（ISO／廠商 PN）同壽命",
        "- 密封彈簧力／預壓曲線",
        "- 加工公差圖（GD&T）",
        "- 轉子內孔 ⌀42.1 打回 `rotor_grooved` 實體",
        "- 正時齒輪實體",
        "- 油泵排量／揚程最終選型",
        "",
        "## 待 Ching（≤2）",
        "",
        "1. 先詢價邊幾件？（建議：殼＋兩側板＋轉子＋偏心軸 五件原型 CNC；軸承／油封／油泵外購）",
        "2. 油泵排量暫用 **~4 cc/rev、冷拖目標 4–8 L/min** 假設——要改就講個數",
        "",
    ]
    md = "\n".join(md_lines)
    paths = {}
    for base in (ROOT, OUT):
        p_md = base / "m2_cold_rig_bom.md"
        p_json = base / "m2_cold_rig_bom.json"
        p_csv = base / "m2_cold_rig_bom.csv"
        p_md.write_text(md, encoding="utf-8")
        payload = {
            "title": "M2 冷態 rig 總裝配與落料",
            "generated_local": generated,
            "design_point": {"e_mm": E, "R_mm": R, "b_mm": B, "Vs_cc": 300.9, "CR": 9},
            "locks": {
                "main_bearing": "deep_groove_ball",
                "output": "keyway",
                "rotor": "aluminum",
                "seals": "cast_iron",
                "m2_gates_unchanged": True,
            },
            "assembly": extra,
            "oil": OIL,
            "coolant": COOLANT,
            "keyway": KEYWAY,
            "bom": rows,
            "bom_row_count": len(rows),
            "awaiting_ching": [
                "先詢價邊幾件（建議五件原型 CNC＋軸承／油封／油泵外購）",
                "油泵排量假設 ~4 cc/rev、4–8 L/min 要唔要改",
            ],
        }
        p_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        with p_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(
                f,
                fieldnames=[
                    "pn",
                    "name",
                    "qty",
                    "material",
                    "process",
                    "source",
                    "status",
                    "cost_class",
                    "cost_hkd",
                    "note",
                ],
            )
            w.writeheader()
            w.writerows(rows)
        paths[str(base)] = {"md": str(p_md), "json": str(p_json), "csv": str(p_csv)}
    return paths


def update_readme():
    readme = OUT / "README.md"
    text = readme.read_text(encoding="utf-8")
    section = """
## M2：冷態 rig 總裝配＋落料／BOM（油／水道簡化）

```bash
.venv/bin/python build_cold_rig_assembly.py
```

- 合併現有殼／側板／轉子／密封／軸系；油道＋水道以**示意實體**輸出（唔抄專利）
- 輸出：`assembly_cold_rig/`（`assembly_cold_rig.step/.stl`、油／水道示意）、`shot_cold_rig_*.png`
- 落料：`m2_cold_rig_bom.md`／`.json`／`.csv`（本目錄＋上層）
- 輸出鍵槽已按鎖定補上（尺寸假設）；**唔改** M2 試驗門檻
"""
    marker = "## M2：冷態 rig 總裝配＋落料／BOM"
    if marker in text:
        # replace from marker to EOF or next ## after — append if hard
        idx = text.index(marker)
        text = text[:idx].rstrip() + "\n" + section
    else:
        text = text.rstrip() + "\n" + section
    readme.write_text(text + "\n", encoding="utf-8")


def main():
    t0 = time.time()
    ASM_DIR.mkdir(parents=True, exist_ok=True)
    print("[1] shaft + keyway")
    shaft_wp, stations, key_note = build_shaft_with_keyway()
    shaft_paths = export_wp(shaft_wp, ASM_DIR / "eccentric_shaft_keyed")
    # also refresh shaft_rig copy
    shutil.copy2(shaft_paths["step"], RIG / "eccentric_shaft_keyed.step")
    shutil.copy2(shaft_paths["stl"], RIG / "eccentric_shaft_keyed.stl")

    print("[2] oil galleries + coolant jacket")
    oil_wp, oil_meta = build_oil_galleries(stations)
    cool_wp, cool_meta = build_coolant_jacket()
    oil_paths = export_wp(oil_wp, ASM_DIR / "oil_galleries")
    cool_paths = export_wp(cool_wp, ASM_DIR / "coolant_jacket")

    print("[3] import existing solids")
    catalog = {
        "housing": OUT / "housing.step",
        "rotor_grooved": OUT / "rotor_grooved.step",
        "side_plate_exhaust": OUT / "side_plate_exhaust_sideport.step",
        "side_plate_intake": OUT / "side_plate_intake_sideport.step",
        "seal_pack": SEALS / "seal_pack.step",
        "main_bearing_exh": RIG / "main_bearing_exh.step",
        "main_bearing_int": RIG / "main_bearing_int.step",
        "ecc_bearing": RIG / "ecc_bearing.step",
        "oil_seal_exh": RIG / "oil_seal_exh.step",
        "oil_seal_int": RIG / "oil_seal_int.step",
        "end_cover_exh": RIG / "end_cover_exh.step",
        "end_cover_int": RIG / "end_cover_int.step",
    }
    loaded = {}
    failed = []
    for name, path in catalog.items():
        wp, err = try_import_step(path)
        if wp is None:
            failed.append(f"{name}({err})")
            print(f"  skip {name}: {err}")
        else:
            loaded[name] = wp
            print(f"  loaded {name}")

    # Preferred full set
    order_full = [
        "housing",
        "side_plate_exhaust",
        "side_plate_intake",
        "rotor_grooved",
        "seal_pack",
        "main_bearing_exh",
        "main_bearing_int",
        "ecc_bearing",
        "oil_seal_exh",
        "oil_seal_int",
        "end_cover_exh",
        "end_cover_int",
    ]
    # Subset if needed: shaft + housing + rotor + seals
    order_subset = ["housing", "rotor_grooved", "seal_pack"]

    parts = [shaft_wp, oil_wp, cool_wp]
    not_merged = list(failed)
    merge_mode = "full_compound"
    for name in order_full:
        if name in loaded:
            parts.append(loaded[name])
        else:
            if name not in not_merged:
                not_merged.append(name)

    assembly_step = None
    assembly_stl = None
    print("[4] compound assembly")
    try:
        assy = fuse_soft(parts)
        print("  exporting STEP/STL (may take a while)...")
        paths = export_wp(assy, ASM_DIR / "assembly_cold_rig")
        # also root copies
        shutil.copy2(paths["step"], OUT / "assembly_cold_rig.step")
        shutil.copy2(paths["stl"], OUT / "assembly_cold_rig.stl")
        assembly_step = str(OUT / "assembly_cold_rig.step")
        assembly_stl = str(OUT / "assembly_cold_rig.stl")
    except Exception as ex:  # noqa: BLE001
        print("  FULL merge failed:", ex)
        traceback.print_exc()
        merge_mode = "subset_shaft_housing_rotor_seals_fluids"
        parts2 = [shaft_wp, oil_wp, cool_wp]
        for name in order_subset:
            if name in loaded:
                parts2.append(loaded[name])
            else:
                not_merged.append(name)
        # mark heavy plates/covers as not merged if we fell back
        for name in order_full:
            if name not in order_subset and name not in not_merged:
                not_merged.append(f"{name}(omitted_after_full_fail)")
        try:
            assy = fuse_soft(parts2)
            paths = export_wp(assy, ASM_DIR / "assembly_cold_rig")
            shutil.copy2(paths["step"], OUT / "assembly_cold_rig.step")
            shutil.copy2(paths["stl"], OUT / "assembly_cold_rig.stl")
            assembly_step = str(OUT / "assembly_cold_rig.step")
            assembly_stl = str(OUT / "assembly_cold_rig.stl")
        except Exception as ex2:  # noqa: BLE001
            print("  SUBSET also failed:", ex2)
            merge_mode = "no_assembly_step_fluids_and_shaft_only"
            try:
                assy = fuse_soft([shaft_wp, oil_wp, cool_wp])
                paths = export_wp(assy, ASM_DIR / "assembly_cold_rig_shaft_fluids")
                assembly_step = paths["step"]
                assembly_stl = paths["stl"]
                not_merged.append("housing+rotor+seals+plates(compound_failed)")
            except Exception as ex3:  # noqa: BLE001
                assembly_step = None
                assembly_stl = None
                not_merged.append(f"all_compound_failed:{type(ex3).__name__}")

    print("[5] screenshots")
    shot_paths = shots_schematic(stations, oil_meta, cool_meta, {})

    one = (
        f"冷態 rig 總裝{'有' if assembly_step else '無'} STEP；"
        f"油／水道示意已輸出；BOM {len(bom_rows())} 行；鍵槽={key_note}；模式={merge_mode}。"
    )
    fluid_md = (
        f"- **油**：獨立電動泵（M2）；示意進油→軸向孔→偏心噴油 stub→轉子內環道→回油。"
        f"泵排量假設 ~{OIL['pump']['displacement_cc_per_rev_assumed']} cc/rev；{OIL['pump']['target_flow_L_min_at_6000_note']}。"
        f"{oil_meta['note_zh']}\n"
        f"- **水／液冷**：殼周向 jacket 帶＋進出水接口＋{COOLANT['n_circumferential_drills']} 個鑽孔代理。"
        f"{cool_meta['note_zh']}\n"
        f"- 檔：`{oil_paths['step']}`、`{cool_paths['step']}`"
    )
    extra = {
        "one_liner": one,
        "assembly_step": assembly_step or "無",
        "assembly_stl": assembly_stl or "無",
        "merge_mode": merge_mode,
        "not_merged": not_merged,
        "keyway_note": key_note,
        "oil_paths": oil_paths,
        "coolant_paths": cool_paths,
        "shaft_keyed": shaft_paths,
        "screenshots": shot_paths,
        "fluid_md": fluid_md,
        "elapsed_s": round(time.time() - t0, 1),
    }
    print("[6] BOM + README")
    bom_paths = write_bom(bom_rows(), extra)
    update_readme()

    report = {
        "title": "M2 冷態 rig 總裝配與落料",
        "generated_local": now_local(),
        "one_liner": one,
        "assembly": extra,
        "bom_paths": bom_paths,
        "bom_row_count": len(bom_rows()),
        "awaiting_ching": [
            "先詢價邊幾件（建議五件原型 CNC＋軸承／油封／油泵外購）",
            "油泵排量假設 ~4 cc/rev、4–8 L/min 要唔要改",
        ],
    }
    (OUT / "cad_m1_cold_rig_assembly.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (ROOT / "cad_m1_cold_rig_assembly.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({"ok": True, "one_liner": one, "assembly_step": assembly_step, "bom_rows": len(bom_rows()), "elapsed_s": extra["elapsed_s"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
