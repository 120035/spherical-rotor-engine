#!/usr/bin/env python3
"""Build Architecture-A Wankel CAD for M1 design point (CadQuery / OCP).

Design point (locked): e=11.6 mm, R=80.9 mm, b=61.7 mm, static CR 9 (recess ~20.06 cc).
Headless: exports STEP/STL + PNG screenshots (matplotlib).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cadquery as cq
import numpy as np
from cadquery import exporters

OUT = Path(__file__).resolve().parent
E, R, B = 11.6, 80.9, 61.7  # mm
WALL_RADIAL_MM = 12.0        # assumed housing wall radial thickness beyond trochoid
SIDE_PLATE_MM = 10.0         # assumed side-plate thickness
N_TROCHOID = 720             # points around housing profile
N_ENVELOPE_BINS = 3600
N_ENVELOPE_SHAFT = 1080
RECESS_CC = 20.055303933600364  # M1 CR9
APEX_CHAMFER_MM = 1.2        # flat near tip for seal groove proxy
CLEARANCE_RADIAL_MM = 0.22   # revised 2026-12-08: Al rotor/CI housing hot apex >= ~0.05 mm (was 0.15 -> hot -0.016)


def housing_xy(alpha: np.ndarray, e=E, r=R) -> np.ndarray:
    return np.column_stack(
        [e * np.cos(3 * alpha) + r * np.cos(alpha),
         e * np.sin(3 * alpha) + r * np.sin(alpha)]
    )


def rot(p: np.ndarray, ang: float) -> np.ndarray:
    c, s = math.cos(ang), math.sin(ang)
    return np.column_stack([p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c])


def rotor_envelope(e=E, r=R, nbins=N_ENVELOPE_BINS, n_shaft=N_ENVELOPE_SHAFT, n_alpha=20000):
    env = np.full(nbins, np.inf)
    alpha = np.linspace(0, 2 * math.pi, n_alpha, endpoint=False)
    P = housing_xy(alpha, e, r)
    for th in np.linspace(0, 6 * math.pi, n_shaft, endpoint=False):
        rel = P - np.array([e * math.cos(th), e * math.sin(th)])
        pr = rot(rel, -th / 3)
        rr = np.hypot(pr[:, 0], pr[:, 1])
        ang = np.mod(np.arctan2(pr[:, 1], pr[:, 0]), 2 * math.pi)
        bins = (np.floor(ang / (2 * math.pi) * nbins).astype(int)) % nbins
        np.minimum.at(env, bins, rr)
    phi = (np.arange(nbins) + 0.5) / nbins * 2 * math.pi
    return phi, env


def polygon_area(xy: np.ndarray) -> float:
    x, y = xy[:, 0], xy[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def make_wire_from_xy(pts: np.ndarray, close=True) -> cq.Workplane:
    """Closed polyline → CadQuery wire via spline-ish segments (line segments)."""
    # Downsample for CAD stability while keeping geometry fidelity
    wp = cq.Workplane("XY").polyline([tuple(p) for p in pts])
    if close:
        wp = wp.close()
    return wp


def build_housing() -> cq.Workplane:
    a = np.linspace(0, 2 * math.pi, N_TROCHOID, endpoint=False)
    inner = housing_xy(a)
    # Outer: radial offset along outward normal of trochoid
    d1 = np.column_stack(
        [-3 * E * np.sin(3 * a) - R * np.sin(a),
         3 * E * np.cos(3 * a) + R * np.cos(a)]
    )
    tang = d1 / np.linalg.norm(d1, axis=1)[:, None]
    # Outward normal: rotate tangent +90° then flip if pointing inward
    nrm = np.column_stack([-tang[:, 1], tang[:, 0]])
    mid = housing_xy(a)  # already inner
    # Ensure normal points away from origin region (dot with position)
    flip = np.sign(np.sum(nrm * mid, axis=1))
    flip[flip == 0] = 1
    nrm *= flip[:, None]
    outer = mid + WALL_RADIAL_MM * nrm
    # CadQuery: outer solid minus inner bore
    outer_wp = make_wire_from_xy(outer).extrude(B)
    inner_wp = make_wire_from_xy(inner).extrude(B)
    housing = outer_wp.cut(inner_wp)
    return housing


def build_rotor(phi: np.ndarray, env: np.ndarray) -> cq.Workplane:
    # Ideal envelope, then radial undersize for clearance
    env_u = env - CLEARANCE_RADIAL_MM
    # Soften tip: clamp near each apex (0, 120, 240°) with a small flat by reducing radius slightly more
    tip_w = math.radians(2.5)
    for k in range(3):
        tip = 2 * math.pi * k / 3
        d = np.abs(((phi - tip + math.pi) % (2 * math.pi)) - math.pi)
        mask = d < tip_w
        # linear taper of extra chamfer toward tip
        extra = APEX_CHAMFER_MM * (1 - d[mask] / tip_w)
        env_u[mask] -= extra

    # Decimate for CAD (every 2nd point)
    idx = np.arange(0, len(phi), 2)
    pts = np.column_stack([env_u[idx] * np.cos(phi[idx]), env_u[idx] * np.sin(phi[idx])])
    rotor = make_wire_from_xy(pts).extrude(B)

    # Eccentric shaft hole (bearing clearance proxy)
    shaft_r = 12.0  # mm assumed
    rotor = rotor.faces(">Z").workplane(centerOption="CenterOfMass").hole(2 * shaft_r)

    # Flank recesses: three shallow pads totaling ~RECESS_CC each face
    # Approximate each recess as a rectangular pocket cut from flank outward face inward.
    # Volume target per face = RECESS_CC → depth = V / (face_area_proxy)
    face_len = 70.0   # mm along flank
    face_w = B - 8.0  # leave 4 mm land each side
    depth = (RECESS_CC * 1000.0) / (face_len * face_w)
    depth = float(np.clip(depth, 1.5, 6.0))

    # Place pocket centres at mid-flank: phi = 60°, 180°, 300°
    for k in range(3):
        mid_phi = math.radians(60 + 120 * k)
        # Local coordinate: cut along radial inward from envelope
        r_mid = float(np.interp(mid_phi, phi, env_u, period=2 * math.pi))
        cx = (r_mid - depth / 2 - 1.0) * math.cos(mid_phi)
        cy = (r_mid - depth / 2 - 1.0) * math.sin(mid_phi)
        # Build a box aligned to flank tangent
        tx, ty = -math.sin(mid_phi), math.cos(mid_phi)  # tangential
        # Use a workplane at pocket centre, oriented with Z out of flank (radial)
        # Simpler: create box then rotate/translate
        box = (
            cq.Workplane("XY")
            .transformed(offset=(cx, cy, B / 2), rotate=(0, 0, math.degrees(mid_phi)))
            .box(depth + 2.0, face_len, face_w, centered=(True, True, True))
        )
        rotor = rotor.cut(box)

    return rotor, depth, face_len, face_w


def build_side_plate(z0: float, ports: bool, which: str) -> cq.Workplane:
    """Circular-ish side plate covering housing outer; optional proxy port openings."""
    a = np.linspace(0, 2 * math.pi, N_TROCHOID, endpoint=False)
    mid = housing_xy(a)
    d1 = np.column_stack(
        [-3 * E * np.sin(3 * a) - R * np.sin(a),
         3 * E * np.cos(3 * a) + R * np.cos(a)]
    )
    tang = d1 / np.linalg.norm(d1, axis=1)[:, None]
    nrm = np.column_stack([-tang[:, 1], tang[:, 0]])
    flip = np.sign(np.sum(nrm * mid, axis=1)); flip[flip == 0] = 1
    nrm *= flip[:, None]
    outer = mid + (WALL_RADIAL_MM + 2.0) * nrm
    plate = make_wire_from_xy(outer).extrude(SIDE_PLATE_MM)
    # Centre hole for eccentric shaft
    plate = plate.faces(">Z").workplane(centerOption="CenterOfMass").hole(28.0)

    if ports:
        # Proxy kidney openings as radial slots between polar angles (assumption from M1)
        # Exhaust side (hot): polar ~ 220°–320° ; Intake: ~ 330°–80° wrapping
        if which == "exhaust":
            sectors = [(220.0, 320.0)]
        else:
            sectors = [(330.0, 360.0), (0.0, 80.0)]
        r_inner, r_outer = 48.0, 78.0  # assumed radial band on side plate
        for ang0, ang1 in sectors:
            # Approximate with several circular holes along midline radius
            r_mid = 0.5 * (r_inner + r_outer)
            n = max(3, int((ang1 - ang0) / 12))
            for i in range(n):
                ang = math.radians(ang0 + (ang1 - ang0) * (i + 0.5) / n)
                x, y = r_mid * math.cos(ang), r_mid * math.sin(ang)
                plate = (
                    plate.faces(">Z")
                    .workplane(centerOption="ProjectedOrigin")
                    .center(x, y)
                    .hole(10.0)
                )
    # Move to z
    return plate.translate((0, 0, z0))


def apex_arc_length(e=E, r=R) -> float:
    th = np.linspace(0, 2 * math.pi, 200001)
    a = th / 3
    dx = -e * np.sin(th) - (r / 3) * np.sin(a)
    dy = e * np.cos(th) + (r / 3) * np.cos(a)
    return float(np.trapezoid(np.hypot(dx, dy), th))


def chamber_area_at(theta, k, phi, env, e=E, r=R, n=1500):
    def H(aa):
        return housing_xy(aa, e, r)

    a1 = theta / 3 + 2 * math.pi * k / 3
    a2 = theta / 3 + 2 * math.pi * (k + 1) / 3
    hous = H(np.linspace(a1, a2, n))
    ff = np.linspace(2 * math.pi * (k + 1) / 3, 2 * math.pi * k / 3, n)
    rr = np.interp(np.mod(ff, 2 * math.pi), phi, env, period=2 * math.pi)
    flank = rot(np.column_stack([rr * np.cos(ff), rr * np.sin(ff)]), theta / 3)
    flank = flank + np.array([e * math.cos(theta), e * math.sin(theta)])
    poly = np.vstack([hous, flank])
    return abs(polygon_area(poly))


def screenshots(phi, env, housing_solid, rotor_solid):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    a = np.linspace(0, 2 * math.pi, N_TROCHOID, endpoint=False)
    h = housing_xy(a)
    idx = np.arange(0, len(phi), 4)
    rp = np.column_stack([env[idx] * np.cos(phi[idx]), env[idx] * np.sin(phi[idx])])

    # 2D plan view
    fig, ax = plt.subplots(figsize=(8, 8), dpi=140)
    ax.plot(h[:, 0], h[:, 1], "b-", lw=1.2, label="housing trochoid")
    ax.plot(np.r_[rp[:, 0], rp[0, 0]], np.r_[rp[:, 1], rp[0, 1]], "r-", lw=1.0, label="rotor envelope")
    # port proxy arcs
    for ang0, ang1, color, lab in [
        (220, 320, "orange", "exhaust proxy band"),
        (330, 360, "green", "intake proxy"),
        (0, 80, "green", None),
    ]:
        aa = np.linspace(math.radians(ang0), math.radians(ang1), 40)
        ax.plot(63 * np.cos(aa), 63 * np.sin(aa), color=color, lw=3, alpha=0.5, label=lab)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("M1 CAD · plan view (e=11.6, R=80.9)")
    ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
    fig.tight_layout()
    p1 = OUT / "shot_plan.png"
    fig.savefig(p1)
    plt.close(fig)

    # 3D-ish from STL mesh of assembly pieces
    def stl_tris(path):
        # minimal STL binary/ascii reader via numpy-stl if present, else skip
        try:
            from stl import mesh as stlmesh
            m = stlmesh.Mesh.from_file(str(path))
            return m.vectors
        except Exception:
            return None

    # Export temp STLs for viz
    exporters.export(housing_solid, str(OUT / "_viz_housing.stl"))
    exporters.export(rotor_solid, str(OUT / "_viz_rotor.stl"))

    fig = plt.figure(figsize=(9, 7), dpi=140)
    ax = fig.add_subplot(111, projection="3d")
    for path, color, alpha in [
        (OUT / "_viz_housing.stl", "#4C78A8", 0.25),
        (OUT / "_viz_rotor.stl", "#E45756", 0.55),
    ]:
        tris = stl_tris(path)
        if tris is None:
            # fallback: plot 2.5D extruded profiles
            continue
        # decimate
        step = max(1, len(tris) // 2500)
        coll = Poly3DCollection(tris[::step], alpha=alpha, facecolor=color, edgecolor="none")
        ax.add_collection3d(coll)
    # Always add wire profiles extruded as lines
    z0, z1 = 0, B
    for pts, color in [(h, "navy"), (rp, "crimson")]:
        ax.plot(pts[:, 0], pts[:, 1], zs=z0, color=color, lw=0.8)
        ax.plot(pts[:, 0], pts[:, 1], zs=z1, color=color, lw=0.8)
    ax.set_xlabel("x"); ax.set_ylabel("y"); ax.set_zlabel("z")
    ax.set_title("M1 CAD · housing + rotor (assembly view)")
    # set equal-ish limits
    lim = 110
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-10, B + 20)
    fig.tight_layout()
    p2 = OUT / "shot_assembly.png"
    fig.savefig(p2)
    plt.close(fig)

    # Rotor alone isometric-ish
    fig = plt.figure(figsize=(8, 7), dpi=140)
    ax = fig.add_subplot(111, projection="3d")
    tris = stl_tris(OUT / "_viz_rotor.stl")
    if tris is not None:
        step = max(1, len(tris) // 3000)
        coll = Poly3DCollection(tris[::step], alpha=0.7, facecolor="#E45756", edgecolor="none")
        ax.add_collection3d(coll)
    ax.plot(rp[:, 0], rp[:, 1], zs=0, color="k", lw=0.6)
    ax.plot(rp[:, 0], rp[:, 1], zs=B, color="k", lw=0.6)
    ax.set_title("M1 CAD · rotor with CR9 recess pockets")
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-10, B + 20)
    fig.tight_layout()
    p3 = OUT / "shot_rotor.png"
    fig.savefig(p3)
    plt.close(fig)
    return [p1, p2, p3]


def main():
    print("Computing rotor envelope…")
    phi, env = rotor_envelope()
    vs_formula = 3 * math.sqrt(3) * E * R * B / 1000.0

    # Swept volume from envelope areas
    thetas = np.linspace(0, 6 * math.pi, 721)
    areas = np.array([chamber_area_at(t, 0, phi, env) for t in thetas])
    vs_cc = (areas.max() - areas.min()) * B / 1000.0
    vmin_cc = areas.min() * B / 1000.0
    theo_cr = (vs_cc + vmin_cc) / vmin_cc

    arc = apex_arc_length()

    print("Building housing…")
    housing = build_housing()
    print("Building rotor…")
    rotor, recess_depth, face_len, face_w = build_rotor(phi, env)
    recess_vol_each = face_len * face_w * recess_depth / 1000.0

    print("Building side plates…")
    plate_exh = build_side_plate(-SIDE_PLATE_MM, ports=True, which="exhaust")
    plate_int = build_side_plate(B, ports=True, which="intake")

    # Assembly (housing + rotor at θ=0 eccentric + plates)
    # Position rotor at shaft θ=0: rotor centre at (e,0)
    rotor_placed = rotor.translate((E, 0, 0))
    assembly = housing.union(rotor_placed).union(plate_exh).union(plate_int)

    # Exports
    step_housing = OUT / "housing.step"
    step_rotor = OUT / "rotor.step"
    step_assy = OUT / "assembly.step"
    stl_housing = OUT / "housing.stl"
    stl_rotor = OUT / "rotor.stl"
    stl_assy = OUT / "assembly.stl"

    print("Exporting STEP/STL…")
    exporters.export(housing, str(step_housing))
    exporters.export(rotor, str(step_rotor))
    exporters.export(assembly, str(step_assy))
    exporters.export(housing, str(stl_housing))
    exporters.export(rotor, str(stl_rotor))
    exporters.export(assembly, str(stl_assy))

    # Volumes from CAD solids
    try:
        h_vol = housing.val().Volume() / 1000.0  # cm3
        r_vol = rotor.val().Volume() / 1000.0
    except Exception as ex:
        h_vol = r_vol = None
        print("Volume query failed:", ex)

    shots = screenshots(phi, env, housing, rotor_placed)

    # Port proxy table (from M1)
    ports = {
        "assumption": "RENESIS side-port timing angles → housing polar bands as side-plate hole proxies",
        "exhaust_band_polar_deg": [220, 320],
        "intake_band_polar_deg": [[330, 360], [0, 80]],
        "radial_band_mm": [48, 78],
        "hole_diameter_mm": 10.0,
        "note": "NOT true side-port silhouette; CAD placeholders for M2 layout",
    }

    report = {
        "metadata": {
            "title": "M1 CAD check — CadQuery build",
            "generated": "2026-12-08",
            "timezone": "Asia/Hong_Kong",
            "authorized_by": "pt393u",
            "tool": "CadQuery 2.8.0 + cadquery-ocp 7.9.3 (venv)",
            "freecad": "not installed (apt empty; AppImage optional unused — CadQuery sufficient)",
        },
        "install": {
            "venv": str(OUT / ".venv"),
            "python": str(OUT / ".venv/bin/python"),
            "packages": "cadquery==2.8.0, cadquery-ocp==7.9.3.1.1, matplotlib, numpy, scipy",
            "command": "python3 -m venv cad_m1/.venv && .venv/bin/pip install cadquery",
        },
        "inputs": {
            "e_mm": E, "R_mm": R, "b_mm": B, "K_t": R / E,
            "wall_radial_mm": WALL_RADIAL_MM,
            "side_plate_mm": SIDE_PLATE_MM,
            "rotor_clearance_radial_mm": CLEARANCE_RADIAL_MM,
            "apex_chamfer_extra_mm": APEX_CHAMFER_MM,
            "static_CR_target": 9,
            "recess_target_cc_per_face": RECESS_CC,
        },
        "checks_vs_m1": {
            "Vs_formula_cc": vs_formula,
            "Vs_from_envelope_cc": vs_cc,
            "Vs_m1_cc": 300.86619806015534,
            "Vs_delta_cc": vs_cc - 300.86619806015534,
            "Vmin_envelope_cc": vmin_cc,
            "theoretical_CR_envelope": theo_cr,
            "apex_arc_per_shaft_rev_mm": arc,
            "apex_arc_m1_mm": 161.91302969302765,
            "apex_arc_delta_mm": arc - 161.91302969302765,
        },
        "recess": {
            "pocket_length_mm": face_len,
            "pocket_width_along_axis_mm": face_w,
            "pocket_depth_mm": recess_depth,
            "volume_each_face_cc": recess_vol_each,
            "target_cc": RECESS_CC,
            "volume_delta_cc": recess_vol_each - RECESS_CC,
            "shape": "rectangular flank pocket ×3 (proxy; not combustion-optimized contour)",
        },
        "cad_solid_volumes_cm3": {"housing": h_vol, "rotor": r_vol},
        "ports_proxy": ports,
        "exports": {
            "step": [str(step_housing), str(step_rotor), str(step_assy)],
            "stl": [str(stl_housing), str(stl_rotor), str(stl_assy)],
            "screenshots": [str(p) for p in shots],
        },
        "still_needs_true_motion_study": [
            "apex seal groove / spring dynamics",
            "true side-port opening by rotor flank silhouette vs plate",
            "thermal distortion / clearances stack-up",
            "rotor flank parallel transfer 'a' vs ideal envelope",
        ],
    }
    (OUT / "cad_m1_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    # also copy-friendly path at project root
    (OUT.parent / "cad_m1_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["checks_vs_m1"], indent=2))
    print("recess", report["recess"])
    print("shots", report["exports"]["screenshots"])


if __name__ == "__main__":
    main()
