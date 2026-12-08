from common import *
import math, numpy as np, json

# ---------- geometry / assumptions ----------
e=11.6e-3; R=80.9e-3
RHO_CI=7200
m_apex=RHO_CI*1.9e-3*5.4e-3*60.4e-3
t_apex=1.9e-3; h_apex=5.4e-3
A_back_apex=t_apex*APEX_LEN
A_side_apex=h_apex*APEX_LEN
seg=128.926e-3; t_side=0.9e-3
A_back_side=seg*t_side
m_side=RHO_CI*0.9e-3*2.2e-3*seg
RT=1.5e-3   # apex tip radius assumption (M1: 1-2 mm)

d=np.load('kin.npz'); th=d['th']; ar,an,tilt,v=d['0']
def inertia_out(rpm):
    Om=rpm*2*np.pi/60
    return -m_apex*ar[ONE_REV]*Om**2
ONE_REV = th<=2*np.pi+1e-9
def speed(rpm):
    Om=rpm*2*np.pi/60
    return v[ONE_REV]*Om

# oil viscosity (generic engine oil assumption: 60 cSt@40C, 10 cSt@100C, rho 860)
def mu_oil(Tc):
    def W(nu): return math.log10(math.log10(nu+0.7))
    W40=W(60); W100=W(10)
    x=(math.log10(Tc+273.15)-math.log10(313.15))/(math.log10(373.15)-math.log10(313.15))
    nu=10**(10**(W40+(W100-W40)*x))-0.7
    return nu*1e-6*860

def martin(mu,u,Rred,wl):
    return 4.9*mu*u*Rred/wl

def bisect(f,lo,hi,n=200):
    flo=f(lo)
    for _ in range(n):
        mid=0.5*(lo+hi)
        if (f(mid)>0)==(flo>0): lo=mid
        else: hi=mid
    return 0.5*(lo+hi)

out={"assumptions":{}}

# ---------- 1. force components ----------
force={}
for rpm in [0,1000,3000,6000,6500]:
    Fi=inertia_out(rpm)
    force[rpm]={"inertia_out_max_N":float(Fi.max()),"inertia_in_max_N":float(Fi.min()),
                "inertia_mean_N":float(Fi.mean()),
                "frac_angle_inertia_inward":float(np.mean(Fi<0))}
gas={}
for dpm in [0.3,0.5]:
    dp=dpm*1e6
    gas[dpm]={"apex_back_full_N":dp*A_back_apex,"apex_side_push_N":dp*A_side_apex,
              "side_back_full_N":dp*A_back_side,
              "apex_slot_friction_mu0.15_N":0.15*dp*A_side_apex}
out["masses_g"]={"apex":m_apex*1e3,"side_segment":m_side*1e3}
out["areas_mm2"]={"apex_back":A_back_apex*1e6,"apex_side":A_side_apex*1e6,"side_back":A_back_side*1e6}
out["inertia_vs_rpm"]=force
out["gas_forces"]=gas

# ---------- 2. leakage thresholds -> h ----------
def h_rounded(Qlpm,n,Rred=RT,w=APEX_LEN):
    return bisect(lambda h: slit_Q_std(h,w,cyl_Leq(h,Rred),n=n)*60000-Qlpm,1e-9,1e-3)
def h_flat(Qlpm,n,L=1.5e-3,w=APEX_LEN,comp=True):
    return slit_h_for_Q(Qlpm,w,L,n=n,comp=comp)
leak_h={}
for n,lab in [(2,"2_apex_per_chamber"),(3,"3_apex_previous_basis")]:
    leak_h[lab]={
      "flat_L1.5_incompressible_h54_um":h_flat(54,n,comp=False)*1e6,
      "flat_L1.5_incompressible_h18_um":h_flat(18,n,comp=False)*1e6,
      "flat_L1.5_compressible_h54_um":h_flat(54,n)*1e6,
      "flat_L1.5_compressible_h18_um":h_flat(18,n)*1e6,
      "rounded_tip_R1.5_compressible_h54_um":h_rounded(54,n)*1e6,
      "rounded_tip_R1.5_compressible_h18_um":h_rounded(18,n)*1e6,
    }
out["apex_heff_for_thresholds_um"]=leak_h

# curve data: Q vs h for apex contact (2 per chamber), flat and rounded
hs_um=[0.5,1,2,3,4,5,7,10,15,20,30,50]
curve=[]
for hu in hs_um:
    h=hu*1e-6
    curve.append({"h_um":hu,
      "Q_apex2_flat_Lpm":slit_Q_std(h,APEX_LEN,1.5e-3,n=2)*60000,
      "Q_apex2_rounded_Lpm":slit_Q_std(h,APEX_LEN,cyl_Leq(h,RT),n=2)*60000,
      "Q_side2_Lpm":slit_Q_std(h,seg,0.9e-3,n=2)*60000})
out["leak_curve"]=curve

# ---------- 3. corner junction ----------
qor=orifice_Q_std_per_m2()  # per m2
A_apex_end=0.65e-3*0.22e-3   # apex axial end gap 0.65 x rotor-housing radial gap 0.22 (assumption)
A_corner_side=0.15e-3*0.9e-3 # corner->side seal end gap 0.15 x side seal thickness 0.9
A_series=1/math.sqrt(1/A_apex_end**2+1/A_corner_side**2)
corner={}
for Cd in [0.6,0.8]:
    for nc in [2,4]:
        corner[f"Cd{Cd}_corners{nc}_Lpm"]=qor*Cd*A_series*nc*60000
out["corner"]={"orifice_ideal_Lpm_per_mm2":qor*60000/1e6,
  "A_apex_end_mm2":A_apex_end*1e6,"A_corner_side_mm2":A_corner_side*1e6,"A_series_mm2":A_series*1e6,
  **corner}

# ---------- 4. budget: apex contact allowance after corners ----------
budget={}
for nc in [2,4]:
    Qc=qor*0.7*A_series*nc*60000
    for gate in [54,18]:
        allow=gate-Qc
        if allow>0:
            budget[f"corners{nc}_gate{gate}"]={"corner_Lpm":Qc,"allow_apex_side_Lpm":allow,
               "h_apex2_flat_um":h_flat(allow,2)*1e6,
               "h_apex2_rounded_um":h_rounded(allow,2)*1e6}
        else:
            budget[f"corners{nc}_gate{gate}"]={"corner_Lpm":Qc,"allow_apex_side_Lpm":allow}
out["budget"]=budget

# ---------- 5. seating force -> hydrodynamic film / roughness ----------
film=[]
for Tc in [40,100]:
    mu=mu_oil(Tc)
    for rpm,u_lab in [(6000,"avg")]:
        sp=speed(rpm)
        uavg=float(sp.mean()); umax=float(sp.max())
        for N in [5,10,20,30,50,80,120]:
            wl=N/APEX_LEN
            film.append({"T_C":Tc,"mu_oil_Pa_s":mu,"N_per_apex_N":N,
              "h_martin_uavg_um":martin(mu,uavg,RT,wl)*1e6,
              "h_martin_umax_um":martin(mu,umax,RT,wl)*1e6})
out["oil_film_martin"]=film
out["speeds_mps"]={"avg":float(speed(6000).mean()),"max":float(speed(6000).max()),"min":float(speed(6000).min())}

# required N for film <= h_target (Martin, avg speed) 
req=[]
for Tc in [40,100]:
    mu=mu_oil(Tc)
    uavg=float(speed(6000).mean())
    for htar in [2,3,5,10,15]:
        wl=4.9*mu*uavg*RT/(htar*1e-6)
        req.append({"T_C":Tc,"h_target_um":htar,"N_required_N":wl*APEX_LEN})
out["N_required_for_film"]=req

# ---------- 6. roughness floor ----------
# housing Ra 0.4-0.8 -> Rq~1.25Ra ; seal assumed Ra 0.2-0.4
rough={}
for ra_h,ra_s in [(0.4,0.2),(0.8,0.4)]:
    sq=math.sqrt((1.25*ra_h)**2+(1.25*ra_s)**2)
    rough[f"Ra_h{ra_h}_Ra_s{ra_s}"]={"sigma_um":sq,"h_eff_GW_order_um":[1*sq,3*sq]}
out["roughness_floor"]=rough

# ---------- 7. spring stroke / pocket ----------
pocket={}
# apex: rotor tip to housing 0.22 ; protrusion 0.1 -> remaining 0.12
pocket["apex_remaining_to_close_mm"]=0.22-0.1
pocket["apex_pocket_mm"]=0.5
# side: rotor face to side plate 0.12 ; protrusion 0.05 -> 0.07
pocket["side_remaining_to_close_mm"]=0.12-0.05
pocket["side_pocket_mm"]=0.25
# form tolerance housing profile ±0.02 -> radial follow ±0.02
out["spring_pocket_geometry"]=pocket

# ---------- 8. slot friction hang-up criterion ----------
hang=[]
for dpm in [0.0,0.3,0.5]:
    dp=dpm*1e6
    for mus in [0.1,0.15,0.2]:
        Ffr=mus*dp*A_side_apex
        for beta in [0.0,0.5,1.0]:
            Fgas=beta*dp*A_back_apex
            # static: need Fs + Fgas > Ffr for seating
            Fs_needed=max(Ffr-Fgas,0)
            hang.append({"dp_MPa":dpm,"mu_slot":mus,"beta_gas":beta,"F_fric_N":Ffr,"F_gas_N":Fgas,"Fs_needed_static_N":Fs_needed})
# dynamic worst: waist, inertia inward 4.6 N at 6k, plus friction
out["hangup"]=hang

# ---------- 9. dynamic lift-off: required spring at waist ----------
dyn=[]
for rpm in [3000,6000,6500]:
    Fi=inertia_out(rpm)
    Fin_max=-Fi.min()
    for dpm in [0.0,0.1,0.3]:
        dp=dpm*1e6
        for mus in [0.15]:
            for beta in [0.0,0.5]:
                Fgas=beta*dp*A_back_apex
                Ffr=mus*dp*A_side_apex
                # N = Fs + Fin + Fgas - Ffr_resist (if moving outward) ; demand Fs >= Fin_inward + Ffr - Fgas
                Fs_req=Fin_max+Ffr-Fgas
                dyn.append({"rpm":rpm,"dp_MPa":dpm,"mu_slot":mus,"beta_gas":beta,
                            "inertia_inward_N":Fin_max,"Fs_required_N":max(Fs_req,0)})
out["dynamic_seating"]=dyn

# ---------- 10. FMEP ----------
fm=[]
Vd=300.866e-6
Om=6000*2*np.pi/60
Fi=inertia_out(6000); sp=speed(6000)
for mu in [0.1]:
  for Fs in [10,20,30,50,80]:
    N=np.maximum(Fs+Fi,0)
    P=3*mu*np.mean(N*sp)
    T=P/Om
    fm.append({"mu":mu,"Fs_N":Fs,"mean_contact_N":float(N.mean()),"FMEP_apex_MPa":2*np.pi*T/Vd/1e6})
out["fmep_apex"]=fm

json.dump(out,open("model_out.json","w"),indent=1,ensure_ascii=False)
print(json.dumps({k:out[k] for k in ["masses_g","inertia_vs_rpm","gas_forces","apex_heff_for_thresholds_um","corner","budget","N_required_for_film","roughness_floor","spring_pocket_geometry","fmep_apex"]},indent=1,ensure_ascii=False))
