from common import *
import math, json
RT=1.5e-3
def h_rounded(Qlpm,n=2,Rred=RT,w=APEX_LEN):
    lo,hi=1e-9,1e-3
    for _ in range(200):
        mid=(lo+hi)/2
        if slit_Q_std(mid,w,cyl_Leq(mid,Rred),n=n)*60000<Qlpm: lo=mid
        else: hi=mid
    return mid
qor=orifice_Q_std_per_m2()*60000  # L/min per m2
# corner junction area band (assumption): low = corner-side end gap 0.15 x side seal thickness 0.9; high = apex axial end gap 0.65 x 0.22 radial clearance
A_lo=0.15e-3*0.9e-3; A_hi=0.65e-3*0.22e-3
A_mid=1/math.sqrt(1/A_lo**2+1/A_hi**2)
res={}
for lab,A in [("low",A_lo),("mid_series",A_mid),("high",A_hi)]:
  for Cd in [0.6,0.7,0.8]:
    for nc in [4]:
        Q=qor*Cd*A*nc
        row={"corner_Lpm":Q}
        for gate in [54,18]:
            allow=gate-Q
            row[f"allow_{gate}"]=allow
            if allow>0:
                row[f"h_flat_{gate}_um"]=slit_h_for_Q(allow,APEX_LEN,1.5e-3,n=2)*1e6
                row[f"h_round_{gate}_um"]=h_rounded(allow)*1e6
        res[f"{lab}_Cd{Cd}_n{nc}"]=row
for k,v in res.items():
    print(k,{kk:round(vv,2) for kk,vv in v.items()})
print("A mm2 low %.3f mid %.3f high %.3f"%(A_lo*1e6,A_mid*1e6,A_hi*1e6))
json.dump(res,open("corner_budget.json","w"),indent=1)
