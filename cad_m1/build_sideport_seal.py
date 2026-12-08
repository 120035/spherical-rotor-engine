#!/usr/bin/env python3
"""M1 CAD deepening: true side-port silhouettes + simplified seal grooves (CadQuery).

Design point (locked): e=11.6 mm, R=80.9 mm, b=61.7 mm, static CR 9 (recess ~20.06 cc).

Side ports
----------
A side port is opened/closed by the rotor SIDE FACE (flank) sweeping over the side
plate, not by the apex on the trochoid.  For chamber 0 (trailing apex k=0, leading
apex k=1) the ideal side port for a timing window [open, close] is the *maximal*
region of the side plate that
  (a) is exposed to chamber 0 at some shaft angle inside the window, and
  (b) is never exposed to chamber 0 outside the window.
Because the three chambers pass the same place 360 deg (shaft) apart, the same
region is the exhaust (intake) port for every chamber during its own exhaust
(intake) stroke -- checked explicitly below.

  exhaust window (chamber 0): shaft 320..627 deg  (rel. combustion TDC 230..537)
  intake  window (chamber 0): shaft 633..960 deg  (rel. 543..870)
  assumption: RENESIS 13B-MSP standard-output side-port timing (from M1), not optimised.

Computed by boolean polygon ops (shapely) on the chamber-0 polygons of the ideal
inner-envelope rotor (no tip chamfer, no parallel offset 'a').

Seal grooves (simplified, generic textbook layout; not copied from any patent)
  * apex-seal groove: 3 radial slots at rotor corners, 2.0 mm wide x 6.0 mm deep,
    through the full rotor width.
  * side-seal groove: on both rotor side faces, a 1.0 mm wide x 2.5 mm deep groove
    whose centreline is the ideal flank offset inward by 4.0 mm; interrupted
    4.0 mm (arc) before each apex for a corner-seal boss (corner seal not modelled).
All groove dimensions are assumptions.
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
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
import build_wankel_m1 as m1  # noqa: E402

E, R, B = m1.E, m1.R, m1.B

# ---- timing assumption (shaft degrees, absolute; chamber-0 combustion TDC = 90) ----
TDC_C = 90.0
EVENTS = {"exhaust_open": 320.0, "exhaust_close": 627.0,
          "intake_open": 633.0, "intake_close": 960.0}
WINDOWS = {"exhaust": (EVENTS["exhaust_open"], EVENTS["exhaust_close"]),
           "intake": (EVENTS["intake_open"], EVENTS["intake_close"])}
SWEEP_STEP_DEG = 1.0

# ---- seal groove assumptions ----
APEX_GROOVE_W = 2.0        # mm, along rotor tangential direction
APEX_GROOVE_DEPTH = 6.0    # mm, radially inward from ideal apex
SIDE_SEAL_INSET = 4.0      # mm, centreline inward offset from ideal flank
SIDE_SEAL_W = 1.0          # mm
SIDE_SEAL_DEPTH = 2.5      # mm
CORNER_GAP_ARC = 1.60      # mm intent v2: half corner tang 1.40 + gap-to-side 0.15 + 0.05 seat (was 4.0)
OIL_SEAL_R_ASSUMED = 30.0  # mm, rotor-frame radius of oil-seal ring (limit for inner port edge)

PHI, ENV = m1.rotor_envelope()


# ---------------------------------------------------------------- geometry helpers
def apex_world(theta, k):
    return m1.housing_xy(np.array([theta / 3 + 2 * math.pi * k / 3]))[0]


def ideal_rotor_world(theta, n=1440):
    """Ideal inner-envelope rotor outline in world coords (tips extended to housing apex)."""
    ph = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rr = np.interp(ph, PHI, ENV, period=2 * math.pi)
    pts = np.column_stack([rr * np.cos(ph), rr * np.sin(ph)])
    C = np.array([E * math.cos(theta), E * math.sin(theta)])
    pts = m1.rot(pts, theta / 3) + C
    return Polygon(pts)


def flank_world(theta, k, n=600):
    """Ideal rotor flank of chamber k in world coords, trailing apex k -> leading apex k+1."""
    f = np.linspace(2 * math.pi * k / 3, 2 * math.pi * (k + 1) / 3, n)
    rr = np.interp(f, PHI, ENV, period=2 * math.pi)
    pts = np.column_stack([rr * np.cos(f), rr * np.sin(f)])
    C = np.array([E * math.cos(theta), E * math.sin(theta)])
    pts = m1.rot(pts, theta / 3) + C
    pts[0] = apex_world(theta, k)
    pts[-1] = apex_world(theta, k + 1)
    return pts


HOUSING = Polygon(m1.housing_xy(np.linspace(0, 2 * math.pi, 2880, endpoint=False)))


def chamber(theta, k, n=600):
    a1 = theta / 3 + 2 * math.pi * k / 3
    a2 = theta / 3 + 2 * math.pi * (k + 1) / 3
    hous = m1.housing_xy(np.linspace(a1, a2, n))
    fl = flank_world(theta, k, n)[::-1]
    return Polygon(np.vstack([hous, fl])).buffer(0)


def rel(d):
    return (d - TDC_C) % 1080.0


def clean(P, mina=1.0):
    gs = [g for g in (P.geoms if hasattr(P, "geoms") else [P])
          if g.geom_type == "Polygon" and g.area > mina]
    return unary_union(gs)


def in_window(d, win):
    o, c = win
    r = rel(d)
    return rel(o) - 1e-9 <= r <= rel(c) + 1e-9


# ---------------------------------------------------------------- side ports
def side_ports():
    ds = np.arange(0.0, 1080.0, SWEEP_STEP_DEG)
    # make sure event angles are sampled exactly
    ds = np.unique(np.concatenate([ds, np.array(list(EVENTS.values()))]))
    ch0 = [chamber(math.radians(d), 0) for d in ds]
    ports = {}
    for name, win in WINDOWS.items():
        inside = np.array([in_window(d, win) for d in ds])
        U_in = unary_union([c for c, w in zip(ch0, inside) if w])
        U_out = unary_union([c for c, w in zip(ch0, inside) if not w])
        ports[name] = clean(U_in.difference(U_out))
    return ports, ds, ch0


def opening_curve(port, ds, step=3.0):
    """Open area (mm^2) of a port to each chamber vs shaft angle."""
    dd = np.arange(0.0, 1080.0, step)
    out = np.zeros((len(dd), 3))
    for i, d in enumerate(dd):
        for k in range(3):
            out[i, k] = port.intersection(chamber(math.radians(d), k, n=300)).area
    return dd, out


def contiguous_segments(dd, mask):
    idx = np.where(mask)[0]
    segs = []
    if len(idx) == 0:
        return segs
    s = idx[0]
    for a, bnext in zip(idx[:-1], idx[1:]):
        if bnext != a + 1:
            segs.append((float(dd[s]), float(dd[a])))
            s = bnext
    segs.append((float(dd[s]), float(dd[idx[-1]])))
    # merge wrap-around
    if len(segs) > 1 and segs[0][0] == dd[0] and segs[-1][1] == dd[-1]:
        segs[0] = (segs[-1][0] - 1080.0, segs[0][1])
        segs.pop()
    return segs


# ---------------------------------------------------------------- CAD helpers
def plate_outer_pts():
    a = np.linspace(0, 2 * math.pi, m1.N_TROCHOID, endpoint=False)
    mid = m1.housing_xy(a)
    d1 = np.column_stack([-3 * E * np.sin(3 * a) - R * np.sin(a),
                          3 * E * np.cos(3 * a) + R * np.cos(a)])
    tang = d1 / np.linalg.norm(d1, axis=1)[:, None]
    nrm = np.column_stack([-tang[:, 1], tang[:, 0]])
    flip = np.sign(np.sum(nrm * mid, axis=1)); flip[flip == 0] = 1
    nrm *= flip[:, None]
    return mid + (m1.WALL_RADIAL_MM + 2.0) * nrm


def shp_to_wires(poly: Polygon, simplify=0.03):
    poly = poly.simplify(simplify, preserve_topology=True)
    rings = [poly.exterior] + list(poly.interiors)
    wires = []
    for r in rings:
        xy = np.array(r.coords)[:-1]
        wires.append(m1.make_wire_from_xy(xy).val())
    return wires


def build_side_plate_true(z0: float, port: Polygon):
    plate = m1.make_wire_from_xy(plate_outer_pts()).extrude(m1.SIDE_PLATE_MM)
    plate = plate.faces(">Z").workplane(centerOption="CenterOfMass").hole(28.0)
    geoms = port.geoms if hasattr(port, "geoms") else [port]
    for g in geoms:
        wires = shp_to_wires(g)
        cutter = cq.Solid.extrudeLinear(wires[0], wires[1:], cq.Vector(0, 0, m1.SIDE_PLATE_MM + 2))
        cutter = cq.Workplane("XY").add(cutter).translate((0, 0, -1))
        plate = plate.cut(cutter)
    return plate.translate((0, 0, z0))


def rotor_cad_profile(phi, env):
    """Same outline as build_wankel_m1.build_rotor (clearance + tip softening)."""
    env_u = env - m1.CLEARANCE_RADIAL_MM
    tip_w = math.radians(2.5)
    for k in range(3):
        tip = 2 * math.pi * k / 3
        d = np.abs(((phi - tip + math.pi) % (2 * math.pi)) - math.pi)
        mask = d < tip_w
        env_u[mask] -= m1.APEX_CHAMFER_MM * (1 - d[mask] / tip_w)
    idx = np.arange(0, len(phi), 2)
    return phi[idx], env_u[idx]


def offset_curve_inward(pts_closed: np.ndarray, dist: float) -> np.ndarray:
    P = Polygon(pts_closed)
    Q = P.buffer(-dist, join_style=2)
    return np.array(Q.exterior.coords)


def build_rotor_with_seals(phi, env):
    rotor, recess_depth, face_len, face_w = m1.build_rotor(phi, env)
    ph, rr = rotor_cad_profile(phi, env)
    cad_pts = np.column_stack([rr * np.cos(ph), rr * np.sin(ph)])

    # --- apex grooves: radial slots at rotor corners phi = 0, 120, 240 ---
    apex_cut_vol = 0.0
    for k in range(3):
        tip = 2 * math.pi * k / 3
        # slot centred on apex, from (R - depth) to beyond the tip
        L = APEX_GROOVE_DEPTH + 4.0
        rc = R - APEX_GROOVE_DEPTH + L / 2
        cx, cy = rc * math.cos(tip), rc * math.sin(tip)
        box = (cq.Workplane("XY")
               .transformed(offset=(cx, cy, B / 2), rotate=(0, 0, math.degrees(tip)))
               .box(L, APEX_GROOVE_W, B + 2, centered=(True, True, True)))
        before = rotor.val().Volume()
        rotor = rotor.cut(box)
        apex_cut_vol += before - rotor.val().Volume()

    # --- side-seal grooves: inward offset of ideal flank, both side faces ---
    ideal_ph = np.linspace(0, 2 * math.pi, 1440, endpoint=False)
    ideal_rr = np.interp(ideal_ph, phi, env, period=2 * math.pi)
    ideal_pts = np.column_stack([ideal_rr * np.cos(ideal_ph), ideal_rr * np.sin(ideal_ph)])
    centre = offset_curve_inward(ideal_pts, SIDE_SEAL_INSET)
    from shapely.geometry import LineString
    ring = LineString(np.vstack([centre, centre[:1]]))
    total = ring.length
    # locate apex directions on the offset ring
    cutters = []
    apex_s = []
    for k in range(3):
        tip = 2 * math.pi * k / 3
        ray = LineString([(0, 0), (200 * math.cos(tip), 200 * math.sin(tip))])
        ip = ring.intersection(ray)
        p = ip if ip.geom_type == "Point" else list(ip.geoms)[0]
        apex_s.append(ring.project(p))
    apex_s = sorted(apex_s)
    segs = []
    for i in range(3):
        s0 = apex_s[i] + CORNER_GAP_ARC
        s1 = apex_s[(i + 1) % 3] - CORNER_GAP_ARC
        if s1 < s0:
            s1 += total
        ss = np.linspace(s0, s1, 240)
        seg = np.array([ring.interpolate(s % total).coords[0] for s in ss])
        segs.append(seg)
    side_cut_vol = 0.0
    for seg in segs:
        ls = LineString(seg)
        strip = ls.buffer(SIDE_SEAL_W / 2, cap_style=2, join_style=2)
        wires = shp_to_wires(strip, simplify=0.02)
        for z_base in (B - SIDE_SEAL_DEPTH, -1.0):
            cutter = cq.Solid.extrudeLinear(wires[0], wires[1:], cq.Vector(0, 0, SIDE_SEAL_DEPTH + 1.0))
            cutter = cq.Workplane("XY").add(cutter).translate((0, 0, z_base))
            before = rotor.val().Volume()
            rotor = rotor.cut(cutter)
            side_cut_vol += before - rotor.val().Volume()

    # --- corner seats (intent v2): sealing-band pocket + locating stem; radial float ≥0.20 ---
    CORNER_OUTER_R = 80.85
    CORNER_RADIAL_H = 5.70
    CORNER_TANG_W = 2.80
    CORNER_STEM_D = 2.80
    CORNER_SEAT_DEPTH = 3.50
    CORNER_FLOAT = 0.20
    CORNER_FIT = 0.03
    CORNER_PROTRUSION = 0.05
    D_GAP = 0.025
    END_BAND = 0.65
    corner_cut_vol = 0.0
    seal_ax = END_BAND - D_GAP + CORNER_PROTRUSION + CORNER_FIT
    for k in range(3):
        tip = 2 * math.pi * k / 3
        r_outer = CORNER_OUTER_R + CORNER_FIT
        r_inner = CORNER_OUTER_R - CORNER_RADIAL_H - CORNER_FLOAT - CORNER_FIT
        L_rad = r_outer - r_inner
        rc = 0.5 * (r_outer + r_inner)
        cx, cy = rc * math.cos(tip), rc * math.sin(tip)
        stem_r = CORNER_OUTER_R - 2.0
        scx, scy = stem_r * math.cos(tip), stem_r * math.sin(tip)
        # bottom face (z~0)
        box_b = (cq.Workplane("XY")
                 .transformed(offset=(cx, cy, (-CORNER_PROTRUSION + (END_BAND - D_GAP)) / 2),
                              rotate=(0, 0, math.degrees(tip)))
                 .box(L_rad, CORNER_TANG_W + 2 * CORNER_FIT,
                      (END_BAND - D_GAP + CORNER_PROTRUSION) + 2 * CORNER_FIT,
                      centered=(True, True, True)))
        before = rotor.val().Volume(); rotor = rotor.cut(box_b); corner_cut_vol += before - rotor.val().Volume()
        stem_b = (cq.Workplane("XY").workplane(offset=-0.1).center(scx, scy)
                  .circle(CORNER_STEM_D / 2 + CORNER_FIT).extrude(CORNER_SEAT_DEPTH + 0.2))
        before = rotor.val().Volume(); rotor = rotor.cut(stem_b); corner_cut_vol += before - rotor.val().Volume()
        # top face (z~B)
        z_top_c = B - (END_BAND - D_GAP + CORNER_PROTRUSION) / 2
        box_t = (cq.Workplane("XY")
                 .transformed(offset=(cx, cy, z_top_c), rotate=(0, 0, math.degrees(tip)))
                 .box(L_rad, CORNER_TANG_W + 2 * CORNER_FIT,
                      (END_BAND - D_GAP + CORNER_PROTRUSION) + 2 * CORNER_FIT,
                      centered=(True, True, True)))
        before = rotor.val().Volume(); rotor = rotor.cut(box_t); corner_cut_vol += before - rotor.val().Volume()
        stem_t = (cq.Workplane("XY").workplane(offset=B + 0.1).center(scx, scy)
                  .circle(CORNER_STEM_D / 2 + CORNER_FIT).extrude(-(CORNER_SEAT_DEPTH + 0.2)))
        before = rotor.val().Volume(); rotor = rotor.cut(stem_t); corner_cut_vol += before - rotor.val().Volume()

    info = {
        "apex_groove": {"count": 3, "width_mm": APEX_GROOVE_W, "depth_mm": APEX_GROOVE_DEPTH,
                        "axial": "through full rotor width b", "removed_volume_cc": apex_cut_vol / 1000},
        "side_seal_groove": {"faces": 2, "segments_per_face": 3, "width_mm": SIDE_SEAL_W,
                             "depth_mm": SIDE_SEAL_DEPTH, "centreline_inset_from_ideal_flank_mm": SIDE_SEAL_INSET,
                             "corner_gap_arc_mm_each_end": CORNER_GAP_ARC,
                             "removed_volume_cc": side_cut_vol / 1000},
        "corner_seat": {"count": 6, "outer_r_mm": 80.85, "radial_h_mm": 5.70, "tang_w_mm": 2.80,
                     "float_travel_mm": 0.20, "fit_mm": 0.03, "stem_d_mm": 2.80, "seat_depth_mm": 3.50,
                     "D_gap_to_apex_mm": 0.025, "removed_volume_cc": corner_cut_vol / 1000},
        "note": "intent v2: corner seats + narrowed CORNER_GAP_ARC; springs not solid; no patent-specific geometry",
    }
    return rotor, recess_depth, face_len, face_w, info


# ---------------------------------------------------------------- checks
def m1_number_checks(recess_depth, face_len, face_w):
    """Re-evaluate the M1 kinematic numbers (independent of grooves) and the recess volume."""
    thetas = np.linspace(0, 6 * math.pi, 721)
    areas = np.array([m1.chamber_area_at(t, 0, PHI, ENV) for t in thetas])
    vs_cc = (areas.max() - areas.min()) * B / 1000.0
    arc = m1.apex_arc_length()
    recess_cc = face_len * face_w * recess_depth / 1000.0
    return {
        "Vs_envelope_cc": vs_cc, "Vs_m1_cc": 300.86619806015534, "Vs_delta_cc": vs_cc - 300.86619806015534,
        "apex_arc_per_shaft_rev_mm": arc, "apex_arc_m1_mm": 161.91302969302765,
        "apex_arc_delta_mm": arc - 161.91302969302765,
        "recess_volume_cc": recess_cc, "recess_target_cc": m1.RECESS_CC,
        "recess_delta_cc": recess_cc - m1.RECESS_CC,
    }


def recess_groove_interference(rotor_base, rotor_grooved, recess_depth, face_len, face_w):
    """Does any groove-removed material lie inside the rectangular CR9 recess boxes?"""
    removed = rotor_base.cut(rotor_grooved)
    out = []
    for k in range(3):
        mid = math.radians(60 + 120 * k)
        r_mid = float(np.interp(mid, *rotor_cad_profile(PHI, ENV), period=2 * math.pi))
        cx = (r_mid - recess_depth / 2 - 1.0) * math.cos(mid)
        cy = (r_mid - recess_depth / 2 - 1.0) * math.sin(mid)
        box = (cq.Workplane("XY")
               .transformed(offset=(cx, cy, B / 2), rotate=(0, 0, math.degrees(mid)))
               .box(recess_depth + 2.0, face_len, face_w, centered=(True, True, True)))
        out.append(removed.intersect(box).val().Volume())
    land = (B - face_w) / 2.0
    return {
        "groove_removed_inside_recess_boxes_mm3": out,
        "recess_axial_land_each_side_mm": land,
        "side_seal_groove_depth_mm": SIDE_SEAL_DEPTH,
        "axial_gap_side_groove_to_recess_mm": land - SIDE_SEAL_DEPTH,
        "recess_cut_by_grooves": bool(sum(out) > 1e-6),
    }


def port_limit_checks(ports):
    res = {}
    inner = None
    side_swept = None
    side_always = None
    for d in np.arange(0, 1080, 3.0):
        rp = ideal_rotor_world(math.radians(d), n=720)
        inner = rp if inner is None else inner.intersection(rp)
        q = rp.buffer(-SIDE_SEAL_INSET)
        side_swept = q if side_swept is None else side_swept.union(q)
        side_always = q if side_always is None else side_always.intersection(q)
    oil = []
    for d in np.arange(0, 1080, 6.0):
        th = math.radians(d)
        C = Point(E * math.cos(th), E * math.sin(th))
        oil.append(C.buffer(OIL_SEAL_R_ASSUMED + 1.0))
    oil_swept = unary_union(oil)
    for nm, P in ports.items():
        res[nm] = {
            "area_mm2": P.area,
            "min_distance_to_housing_bore_mm": P.distance(HOUSING.boundary),
            "overlap_rotor_always_covered_mm2": P.intersection(inner).area,
            "overlap_side_seal_swept_mm2": P.intersection(side_swept).area,
            "overlap_side_seal_always_inside_mm2": P.intersection(side_always).area,
            f"overlap_oil_seal_swept_r{OIL_SEAL_R_ASSUMED:g}plus1_mm2": P.intersection(oil_swept).area,
        }
    res["exhaust_intake_overlap_mm2"] = ports["exhaust"].intersection(ports["intake"]).area
    return res


def timing_checks(ports):
    res = {}
    curves = {}
    for nm, P in ports.items():
        dd, oc = opening_curve(P, None, step=2.0)
        curves[nm] = (dd, oc)
        per = {}
        for k in range(3):
            segs = contiguous_segments(dd, oc[:, k] > 0.5)
            per[f"chamber{k}"] = {
                "open_segments_shaft_deg": [[round(a, 1), round(b_, 1)] for a, b_ in segs],
                "peak_open_area_mm2": float(oc[:, k].max()),
            }
        res[nm] = per
    return res, curves


# ---------------------------------------------------------------- screenshots
def stl_tris(path):
    try:
        from stl import mesh as stlmesh
        return stlmesh.Mesh.from_file(str(path)).vectors
    except Exception:
        return None


def shot_port_plan(ports, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    H = m1.housing_xy(np.linspace(0, 2 * math.pi, 1440, endpoint=False))
    fig, ax = plt.subplots(figsize=(10, 9), dpi=140)
    ax.plot(np.r_[H[:, 0], H[0, 0]], np.r_[H[:, 1], H[0, 1]], "k-", lw=1.5, label="housing trochoid")
    colors = {"exhaust": "#E45756", "intake": "#4C78A8"}
    for nm, P in ports.items():
        gs = P.geoms if hasattr(P, "geoms") else [P]
        for g in gs:
            x, y = g.exterior.xy
            ax.fill(x, y, color=colors[nm], alpha=0.55, label=f"{nm} side port ({P.area:.0f} mm2)")
    ev_style = {"exhaust_open": ("#B22222", "-"), "exhaust_close": ("#B22222", "--"),
                "intake_open": ("#1F4E8C", "-"), "intake_close": ("#1F4E8C", "--")}
    for ev, d in EVENTS.items():
        fl = flank_world(math.radians(d), 0)
        c, ls = ev_style[ev]
        ax.plot(fl[:, 0], fl[:, 1], color=c, ls=ls, lw=1.8, label=f"chamber-0 flank @ {ev} (shaft {d:.0f} deg)")
    inner = None
    for d in np.arange(0, 1080, 6.0):
        rp = ideal_rotor_world(math.radians(d), n=720)
        inner = rp if inner is None else inner.intersection(rp)
    x, y = inner.exterior.xy
    ax.plot(x, y, color="gray", lw=1.0, ls=":", label="rotor always-covered region")
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper center", fontsize=7, ncol=2, bbox_to_anchor=(0.5, -0.06))
    ax.set_title("M1 CAD - true side-port silhouettes on side plates\n(exhaust on bottom plate, intake on top plate)")
    ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def shot_opening(curves, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2, 1, figsize=(10, 7), dpi=140, sharex=True)
    for ax, nm in zip(axs, ["exhaust", "intake"]):
        dd, oc = curves[nm]
        for k, col in zip(range(3), ["#333333", "#E45756", "#4C78A8"]):
            ax.plot(dd, oc[:, k], color=col, lw=1.4, label=f"chamber {k}")
        ymax = oc.max()
        for ev, d in EVENTS.items():
            if ev.startswith(nm):
                ax.axvline(d, color="green", ls="--", lw=1)
                ax.text(d, ymax * 0.85, f" {ev}\n {d:.0f} deg", fontsize=7, color="green")
        ax.set_ylabel("open area [mm2]")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8, loc="upper right")
        ax.set_title(f"{nm} side port - open area to each chamber")
    axs[1].set_xlabel("eccentric-shaft angle [deg]  (chamber-0 combustion TDC = 90 deg)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def _wire_xy(w, step=0.4):
    pts = []
    for e in w.Edges():
        n = max(2, int(e.Length() / step))
        for i in range(n):
            p = e.positionAt(i / n)
            pts.append((p.x, p.y))
    pts.append(pts[0])
    return np.array(pts)


def solid_section_wires(solid, z):
    """xy polylines of the cross-section of a solid by the plane at height z."""
    sec = cq.Workplane("XY", origin=(0, 0, z)).add(solid.val() if hasattr(solid, "val") else solid).section(0)
    out = []
    for w in sec.wires().vals():
        try:
            out.append(_wire_xy(w))
        except Exception:
            pass
    return out


def rings_to_polygons(rings):
    """Turn closed section rings into shapely polygons with holes (nesting by containment)."""
    polys = []
    for r in rings:
        if len(r) < 4:
            continue
        q = Polygon(r).buffer(0)
        if not q.is_empty:
            polys.append(q)
    polys.sort(key=lambda q: -q.area)
    result = []
    for q in polys:
        placed = False
        for i, parent in enumerate(result):
            if parent.contains(q.representative_point()):
                result[i] = parent.difference(q)
                placed = True
                break
        if not placed:
            result.append(q)
    out = []
    for q in result:
        out.extend(list(q.geoms) if hasattr(q, "geoms") else [q])
    return out


def polygon_to_path(poly):
    from matplotlib.path import Path as MplPath
    verts, codes = [], []
    for ring in [poly.exterior] + list(poly.interiors):
        xy = np.array(ring.coords)
        verts.extend(xy.tolist())
        codes.extend([MplPath.MOVETO] + [MplPath.LINETO] * (len(xy) - 2) + [MplPath.CLOSEPOLY])
    return MplPath(verts, codes)


def solid_face_wires(solid, z, tol=1e-3):
    """xy polylines of all wires of the planar face(s) at height z (from the CAD solid)."""
    out = []
    for f in solid.faces().vals():
        if f.geomType() == "PLANE" and abs(f.normalAt().z) > 0.99 and abs(f.Center().z - z) < tol:
            for w in f.Wires():
                out.append(_wire_xy(w))
    return out


def shot_rotor_grooves(rotor, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MplPoly
    top = solid_face_wires(rotor, B)
    fig = plt.figure(figsize=(14, 7), dpi=140)
    ax = fig.add_subplot(1, 2, 1)
    # outer outline = longest wire; shaft hole ~75 mm; grooves ~261 mm
    top_sorted = sorted(top, key=lambda p: -len(p))
    for i, p in enumerate(top_sorted):
        L = float(np.sum(np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1]))))
        if i == 0:
            ax.plot(p[:, 0], p[:, 1], "k-", lw=1.4, label="rotor outline (apex slots open to flank)")
        elif abs(L - 75.4) < 5:
            ax.plot(p[:, 0], p[:, 1], "k-", lw=1.0, label="shaft hole dia 24")
        else:
            ax.add_patch(MplPoly(p, closed=True, facecolor="#4C78A8", edgecolor="#1F4E8C", lw=0.8,
                                 label="side-seal groove" if i == 2 else None))
    # CR9 recess pockets (axial z 4..b-4) projected
    depth = m1.RECESS_CC * 1000.0 / (70.0 * (B - 8.0))
    for k in range(3):
        mid = math.radians(60 + 120 * k)
        r_mid = float(np.interp(mid, *rotor_cad_profile(PHI, ENV), period=2 * math.pi))
        cx = (r_mid - depth / 2 - 1.0) * math.cos(mid)
        cy = (r_mid - depth / 2 - 1.0) * math.sin(mid)
        hw, hl = (depth + 2.0) / 2, 70.0 / 2
        rect = np.array([[-hw, -hl], [hw, -hl], [hw, hl], [-hw, hl]])
        rect = m1.rot(rect, mid) + np.array([cx, cy])
        ax.plot(np.r_[rect[:, 0], rect[0, 0]], np.r_[rect[:, 1], rect[0, 1]], "--", color="#E45756", lw=1.0,
                label="CR9 flank recess (cutter box, projected)" if k == 0 else None)
    ax.set_aspect("equal"); ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.07))
    ax.set_title("top side face (z = b): side-seal grooves + apex-seal slots", fontsize=10)
    ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")

    # axial section through apex 0 (y = 0, x > 0) and mid-flank of rotor: show depths
    ax2 = fig.add_subplot(1, 2, 2)
    # schematic section: x = radial distance along rotor angle 0 (apex) -> shows apex slot; use plane y=0
    sec = cq.Workplane("XZ").add(rotor.val()).section(0)  # plane y = 0
    for w in sec.wires().vals():
        for e in w.Edges():
            n = max(2, int(e.Length() / 0.2) + 1)
            pts = np.array([(e.positionAt(i / (n - 1)).x, e.positionAt(i / (n - 1)).z) for i in range(n)])
            ax2.plot(pts[:, 0], pts[:, 1], "k-", lw=1.0)
    ax2.set_aspect("equal"); ax2.grid(alpha=0.3)
    ax2.set_xlim(64, 82); ax2.set_ylim(B - 12, B + 2)
    ins = ax2.inset_axes([0.06, 0.06, 0.5, 0.42])
    for w in sec.wires().vals():
        for e in w.Edges():
            n = max(2, int(e.Length() / 0.2) + 1)
            pts = np.array([(e.positionAt(i / (n - 1)).x, e.positionAt(i / (n - 1)).z) for i in range(n)])
            ins.plot(pts[:, 0], pts[:, 1], "k-", lw=1.0)
    ins.set_xlim(64, 82); ins.set_ylim(-2, 12)
    ins.set_title("bottom side face", fontsize=7)
    ins.tick_params(labelsize=6)
    ax2.text(0.98, 0.02, "main: top side face", transform=ax2.transAxes, ha="right", fontsize=7)
    ax2.set_title("section y = 0 through apex 0 (apex slot depth 6 mm;\nside-seal grooves 2.5 mm deep from each side face)", fontsize=9)
    ax2.set_xlabel("rotor radial x [mm]"); ax2.set_ylabel("axial z [mm]")
    fig.suptitle("M1 CAD - rotor seal grooves (simplified, assumed dimensions)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def shot_assembly(housing, rotor_placed, plate_exh, plate_int, ports, path):
    """Three plan sections: exhaust side plate, mid rotor, intake side plate (from CAD solids)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MplPoly, PathPatch
    fig, axs = plt.subplots(1, 3, figsize=(18, 6.5), dpi=130)
    panels = [
        (axs[0], plate_exh, -m1.SIDE_PLATE_MM / 2, None, "exhaust side plate (bottom), section z = -5"),
        (axs[1], rotor_placed, B / 2, housing, "mid-plane z = b/2: housing + rotor (shaft 0 deg)"),
        (axs[2], plate_int, B + m1.SIDE_PLATE_MM / 2, None, "intake side plate (top), section z = b + 5"),
    ]
    for ax, obj, z, extra, title in panels:
        cols = {id(axs[0]): "#F2A541", id(axs[1]): "#E45756", id(axs[2]): "#59A14F"}
        if extra is not None:
            for g in rings_to_polygons(solid_section_wires(extra, z)):
                ax.add_patch(PathPatch(polygon_to_path(g), facecolor="#cfdcf0", edgecolor="#4C78A8", lw=1.0))
        for g in rings_to_polygons(solid_section_wires(obj, z)):
            ax.add_patch(PathPatch(polygon_to_path(g), facecolor=cols[id(ax)], edgecolor="k", lw=0.8, alpha=0.9))
        lim = 110
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim + 10, lim - 10)
        ax.set_aspect("equal"); ax.grid(alpha=0.3)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("x [mm]")
    # overlay port outlines on plates (the white hole inside grey)
    axs[0].set_ylabel("y [mm]")
    fig.suptitle("M1 CAD - assembly sections: side plates with true side ports + grooved rotor + housing")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- main
def main():
    t0 = time.time()
    print("Side-port silhouettes...")
    ports, ds, ch0 = side_ports()
    timing, curves = timing_checks(ports)
    limits = port_limit_checks(ports)

    print("Building solids...")
    housing = m1.build_housing()
    rotor_base, recess_depth, face_len, face_w = m1.build_rotor(PHI, ENV)
    rotor, _, _, _, seal_info = build_rotor_with_seals(PHI, ENV)
    plate_exh = build_side_plate_true(-m1.SIDE_PLATE_MM, ports["exhaust"])
    plate_int = build_side_plate_true(B, ports["intake"])
    rotor_placed = rotor.translate((E, 0, 0))  # shaft angle 0
    comp = cq.Compound.makeCompound([housing.val(), rotor_placed.val(), plate_exh.val(), plate_int.val()])
    assembly = cq.Workplane("XY").add(comp)

    print("Checks...")
    m1chk = m1_number_checks(recess_depth, face_len, face_w)
    inter = recess_groove_interference(rotor_base, rotor, recess_depth, face_len, face_w)

    print("Exporting...")
    exports = {}
    for name, obj in [("rotor_grooved", rotor), ("side_plate_exhaust_sideport", plate_exh),
                      ("side_plate_intake_sideport", plate_int), ("assembly_sideport_seal", assembly)]:
        for ext in ("step", "stl"):
            p = OUT / f"{name}.{ext}"
            exporters.export(obj, str(p))
            exports.setdefault(name, []).append(str(p))

    print("Screenshots...")
    shots = {
        "port_plan": OUT / "shot_sideport_plan.png",
        "opening": OUT / "shot_sideport_opening.png",
        "rotor_grooves": OUT / "shot_rotor_grooves.png",
        "assembly": OUT / "shot_sideport_assembly.png",
    }
    shot_port_plan(ports, shots["port_plan"])
    shot_opening(curves, shots["opening"])
    shot_rotor_grooves(rotor, shots["rotor_grooves"])
    shot_assembly(housing, rotor_placed, plate_exh, plate_int, ports, shots["assembly"])

    vols = {n: o.val().Volume() / 1000.0 for n, o in
            [("rotor_base", rotor_base), ("rotor_grooved", rotor),
             ("side_plate_exhaust", plate_exh), ("side_plate_intake", plate_int)]}

    outlines = {}
    for nm, P in ports.items():
        gs = P.geoms if hasattr(P, "geoms") else [P]
        outlines[nm] = [np.round(np.array(g.exterior.simplify(0.05).coords), 3).tolist() for g in gs]

    report = {
        "metadata": {
            "title": "M1 CAD deepening - true side-port silhouettes + simplified seal grooves",
            "generated": "2026-12-08", "timezone": "Asia/Hong_Kong", "authorized_by": "pt395u",
            "tool": "CadQuery 2.8.0 + OCP 7.9.3, shapely 2.2 (venv cad_m1/.venv)",
        },
        "design_point_locked": {"e_mm": E, "R_mm": R, "b_mm": B, "K_t": R / E,
                                "geometric_displacement_L": 0.30, "static_CR": 9,
                                "recess_cc": m1.RECESS_CC},
        "side_ports": {
            "method": "maximal side-plate region exposed to chamber 0 only within its timing window "
                      "(union of chamber-0 polygons inside window minus union outside window), shapely booleans",
            "timing_assumption": "RENESIS 13B-MSP standard-output side intake + side exhaust (from M1); not optimised",
            "events_shaft_deg": EVENTS,
            "chamber0_combustion_TDC_shaft_deg": TDC_C,
            "sweep_step_deg": SWEEP_STEP_DEG,
            "exhaust": {"plate": "bottom (z=-10..0)", **limits["exhaust"]},
            "intake": {"plate": "top (z=b..b+10)", **limits["intake"]},
            "exhaust_intake_overlap_mm2": limits["exhaust_intake_overlap_mm2"],
            "timing_check": timing,
            "simplifications": [
                "ideal inner-envelope rotor flank (no 0.15 mm clearance, no apex tip softening, no parallel offset a)",
                "port = maximal timing-consistent region; no rounding, no bridges for corner seals, no flow optimisation",
                "one exhaust port on one side plate and one intake port on the other (not double-sided)",
                "no intake/exhaust manifold or duct geometry",
            ],
        },
        "seal_grooves": seal_info,
        "checks_vs_m1": m1chk,
        "recess_groove_interference": inter,
        "cad_solid_volumes_cm3": vols,
        "exports": {**exports, "screenshots": {k: str(v) for k, v in shots.items()}},
        "port_outlines_xy_mm": outlines,
        "still_missing_for_true_m2_cad": [
            "real apex / side / corner seal parts (thickness, springs, corner-seal bosses) and tolerances",
            "rotor parallel offset a and flank recess shape (combustion-optimised) instead of rectangular proxy",
            "port edge rounding / corner-seal support bridges; side-seal crossing angle over port edges",
            "oil seals, coolant / oil passages, bolt pattern, bearings, eccentric shaft, gears",
            "thermal distortion and clearance stack-up (cold -> hot)",
            "port flow / discharge coefficient (CFD or flow bench)",
        ],
    }
    for p in (OUT / "cad_m1_sideport_seal.json", OUT.parent / "cad_m1_sideport_seal.json"):
        p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"checks_vs_m1": m1chk, "interference": inter,
                      "ports": {k: limits[k] for k in ("exhaust", "intake")}, "timing": timing}, indent=1))
    print("elapsed s", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
