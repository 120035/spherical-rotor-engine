"""Corner intent-geometry leak recompute (paper). Uses previous models:
- theory_corner/corner_leak.py : isentropic nozzle + Fanno friction (adiabatic), Cd_eff  (for openings >= ~0.02 mm)
- theory_seal/common.py       : isothermal compressible laminar slit + rounded-tip Leq (for contact-level um gaps)
Rule: use min(duct, laminar slit) because laminar slit ignores choking/inertia at larger gaps; both reported."""
import sys, json, math
sys.path.insert(0,'../theory_corner'); sys.path.insert(0,'../theory_seal')
from corner_leak import duct_Q_std_Lpm
from common import slit_Q_std, cyl_Leq, orifice_Q_std_per_m2
qor = orifice_Q_std_per_m2()*60000/1e6
N_J = 4  # junctions per chamber

def duct(a,b,L): return duct_Q_std_Lpm(a,b,L)[0]
def lam(h,w,L): return slit_Q_std(h*1e-3,w*1e-3,L*1e-3)*60000
def lam_round(h,w,R=1.5): return slit_Q_std(h*1e-3,w*1e-3,cyl_Leq(h*1e-3,R*1e-3))*60000
def use(a,b,L):
    d=duct(a,b,L); s=lam(min(a,b),max(a,b),L); return min(d,s), d, s

out={"ideal_choked_orifice_Lpm_per_mm2":qor}
rows=[]
def row(pid,desc,a,b,L,mult_j=1,note=""):
    q,d,s=use(a,b,L)
    r=dict(id=pid,desc=desc,section_mm=[a,b],area_mm2=a*b,length_mm=L,
           duct_Lpm_per_junction=d,laminar_slit_Lpm_per_junction=s,used_Lpm_per_junction=q*mult_j,
           used_Lpm_per_chamber=q*mult_j*N_J,mult_per_junction=mult_j,note=note)
    rows.append(r); return r

# ---------- reference: CAD as-built A ----------
row("A_cad","CAD 實況 A 槽窗口：軸向 0.65 × 切向 2.0，徑向長 2.24",0.65,2.0,2.244)
# ---------- intent A' : corner outer face <-> housing (radial gap h), tangential blow-by ----------
# slit width = axial end band filled by corner = 0.65 ; flow length = corner tangential width 2.8
for h,lab in [(0.005,"接觸級 5 μm（徑向可貼殼）"),(0.010,"接觸級 10 μm"),
              (0.050,"剛性 corner 冷態幾何隙 0.05（corner 外面＝apex 外面 x 80.85）"),
              (0.095,"剛性 corner 熱態（0.05 − 相對收窄，若為負＝頂硬；此處列 0 用）"),
              (0.220,"剛性 corner 冷態留 0.22（熱態不頂硬）")]:
    row(f"A_intent_h{int(h*1000)}um",f"意圖 A'：corner 外面↔殼 徑向隙 {h} mm；{lab}",h,0.65,2.8)
# ---------- D : corner <-> apex axial end interface ----------
for g in [0.02,0.05,0.10,0.20]:
    row(f"D_gax{int(g*1000)}um",f"D：corner↔apex 軸端接口 軸向隙 {g} mm × 外露徑向 1.53（槽口 79.37→殼 80.90），切向流長 1.9",g,1.53,1.9)
# ---------- B : side-seal end <-> corner 0.15 ----------
row("B_prev","B（前序口徑）：側密封端↔corner 0.15 × 側密封厚 0.9，流長 0.9",0.15,0.9,0.9,note="前序 orifice Cd0.6-0.8：5.7-7.6/交接")
row("B_prev_x2","B 前序口徑 ×2（每個 corner 兩條側密封端）",0.15,0.9,0.9,mult_j=2)
row("B_film","B（側隙膜）：0.15 × 側隙 0.12（轉子面↔側板），流長＝側密封厚 0.9",0.15,0.12,0.9)
row("B_groove","B（端頭槽內）：0.15 × 側密封入槽高 2.2（若側密封未軸向貼側板）",0.15,2.2,0.9)
# ---------- C : corner flanks <-> apex slot walls / seat ----------
row("C_slot_sides","C：corner 兩側↔apex 槽壁 0.05 × 軸向（意圖端帶）0.65，徑向流長＝corner 徑向長 5.7",0.05,0.65,80.85-75.156,mult_j=2)
row("C_seat_radial","C'：corner 座（孔）徑向隙 0.03，繞 corner 外露弧（假設弧長 4 mm） × 軸向？以座配合面軸向長 0.77",0.03,4.0,0.77)
for r in rows:
    print(f"{r['id']:22s} {r['desc'][:70]:70s} duct {r['duct_Lpm_per_junction']:8.3f} slit {r['laminar_slit_Lpm_per_junction']:10.3f} used/j {r['used_Lpm_per_junction']:7.3f} /ch {r['used_Lpm_per_chamber']:8.2f}")
out["paths"]=rows
json.dump(out,open("intent_paths.json","w"),indent=1,ensure_ascii=False)
