"""Corner junction 3D leak-path network (paper theory, assumptions marked).
Standard-state volumetric flow, p1=0.601325 MPa abs, p2=0.101325 MPa abs, air 20 C.
Isentropic nozzle + Fanno friction (adiabatic) -> Cd_eff; compared with previous pure-orifice model."""
import math, json
g=1.4; R=287.05; T0=293.15
P1=0.601325e6; P2=0.101325e6
rho_std=101325/(R*T0)
MU=1.81e-5
def m_isen(pr):
    prc=((2/(g+1))**(g/(g-1)))
    if pr<=prc:
        return P1/math.sqrt(R*T0)*math.sqrt(g)*(2/(g+1))**((g+1)/(2*(g-1)))
    return P1/math.sqrt(R*T0)*math.sqrt(2*g/(g-1)*(pr**(2/g)-pr**((g+1)/g)))
M_STAR_ISEN=m_isen(0.0)  # max
def fanno_4fL(M):
    return (1-M*M)/(g*M*M)+(g+1)/(2*g)*math.log(((g+1)*M*M)/(2+(g-1)*M*M))
def fanno_p_ratio_star(M):
    return 1/M*math.sqrt((g+1)/(2+(g-1)*M*M))
def choked_mass_flux_fanno(fLD):
    """duct with friction 4fL/Dh; exit sonic. Solve M1 s.t. 4fL/D from M1 to M=1 equals fLD."""
    lo,hi=1e-4,0.9999
    for _ in range(200):
        mid=(lo+hi)/2
        if fanno_4fL(mid)>fLD: lo=mid
        else: hi=mid
    M1=mid
    # mass flux = p01*sqrt(g/RT0) * M1 * (1+(g-1)/2 M1^2)^-(g+1)/(2(g-1)); p01 ~ P1 (entry losses ignored)
    mf=P1*math.sqrt(g/(R*T0))*M1*(1+(g-1)/2*M1*M1)**(-(g+1)/(2*(g-1)))
    return mf, M1
def f_lam(Re, aspect):
    # rectangular duct laminar: f*Re = 24*(1-1.3553a+1.9467a^2-1.7012a^3+0.9564a^4-0.2537a^5) (Shah & London)
    a=min(aspect,1.0)
    return 24*(1-1.3553*a+1.9467*a**2-1.7012*a**3+0.9564*a**4-0.2537*a**5)/max(Re,1e-9)
def duct_Q_std_Lpm(a_mm,b_mm,L_mm,K_entry=0.5):
    """a,b: cross-section sides (mm); L: duct length along flow (mm). Returns (Q_Lpm, Cd_eff, Re, details)"""
    A=a_mm*b_mm*1e-6
    Dh=2*a_mm*b_mm/(a_mm+b_mm)*1e-3
    asp=min(a_mm,b_mm)/max(a_mm,b_mm)
    # iterate: assume choked exit, find f from Re
    Re=1000.0
    for _ in range(100):
        f=f_lam(Re,asp)
        # turbulent floor (smooth) if Re>2300
        if Re>2300:
            f=max(f,0.079*Re**-0.25)
        fLD=f*L_mm*1e-3/Dh + K_entry  # add entry loss as equivalent
        mf,M1=choked_mass_flux_fanno(fLD)
        Re_new=mf*Dh/MU
        if abs(Re_new-Re)/max(Re,1)<1e-6: break
        Re=0.5*Re+0.5*Re_new
    Q=mf*A/rho_std*60000
    Cd=mf/M_STAR_ISEN
    return Q,Cd,Re,{"Dh_mm":Dh*1e3,"4fL_D_plus_K":fLD,"M1":M1}
if __name__=="__main__":
    print("ideal isentropic choked per mm2 L/min:", M_STAR_ISEN/rho_std*60000/1e6)

# ---------------- geometry from CAD sections (rotor frame, apex 0, bottom face) ----------------
GEO = {
 "housing_bore_x_at_apex_mm": 80.90,
 "rotor_slot_mouth_x_mm": 79.37,       # rotor tip land (ideal tip 80.83 - 0.22 clearance - 1.2 apex chamfer)
 "apex_slot_width_mm": 2.0,            # tangential
 "apex_seal_thickness_mm": 1.9,
 "apex_seal_z_start_mm": 0.65,         # apex axial end gap each end
 "corner_x_range_mm": [75.156, 78.656],
 "corner_half_width_tangential_mm": 1.4,
 "corner_z_range_mm": [-0.2, 4.3],
 "side_seal_end_xy_mm": [74.286, 3.855],
 "side_groove_end_xy_mm": [74.489, 3.51],
 "side_seal_thickness_mm": 0.9,
 "rotor_to_plate_side_clearance_mm": 0.12,
 "corner_overlap_with_rotor_mm3": 12.04,
 "corner_overlap_with_apex_mm3": 22.23,
}
import numpy as np
c_in = np.array([75.156, -1.4]); s_end = np.array([74.286, -3.855])
d_side_corner = float(np.linalg.norm(c_in - s_end))
# flank angle near side seal end: flank tangent direction from ideal curve
GEO["dist_side_seal_end_to_corner_inner_corner_mm"] = d_side_corner

# path lengths
L_slot = 79.37-78.656          # radial, corner outer face -> slot mouth
L_mouth = 80.90-79.37          # radial, slot mouth -> housing
L_slot_total = 80.90-78.656
L_side_boss = d_side_corner    # along rotor face, side-seal end -> corner
# boss corridor width: from side-seal line to flank edge, perpendicular to path
# estimate: side seal centreline inset 4 mm from ideal flank; flank edge at rotor (chamfered) ...
# use boss area: distance from side-seal groove centreline to rotor outer flank
