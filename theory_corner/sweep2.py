import sys; sys.path.insert(0,'.')
from corner_leak import *
q_or=M_STAR_ISEN/rho_std*60000/1e6
def show(lab,a,b,L):
    Q,Cd,Re,d=duct_Q_std_Lpm(a,b,L)
    print(f"{lab}: sect {a}x{b} mm, L {L:.2f} -> Q {Q:.2f} L/min/junction, Cd_eff {Cd:.3f}, Re {Re:.0f}, Dh {d['Dh_mm']:.3f}")
print("== slot-side slivers beside corner (tangential 0.05 x axial 0.65), length = corner radial extent")
show("sliver",0.05,0.65,78.656-75.156)
print("== A_slot open: axial 0.65 x tangential 2.0, radial length corner->housing")
show("slot",0.65,2.0,2.244)
print("== A_slot if corner extended radially to slot mouth 79.37: only mouth gap")
show("slot mouth",0.65,2.0,1.53)
print("== previous design-intent areas as orifice Cd 0.6-0.8, per junction")
for A,lab in [(0.098,'series'),(0.135,'corner-side 0.15x0.9'),(0.143,'apex end 0.65x0.22')]:
    print(f"  {lab}: {q_or*0.6*A:.2f}-{q_or*0.8*A:.2f}")
# side boss corridor width: distance from side-seal centreline to rotor outer flank near side seal end
