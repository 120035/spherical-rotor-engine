import sys; sys.path.insert(0,'.')
from corner_leak import *
q_or=M_STAR_ISEN/rho_std*60000/1e6
print("orifice ideal L/min/mm2", round(q_or,2))
# A_slot: axial 0.65 (apex end gap) x tangential slot width
for w in [2.0, 1.9]:
    Q,Cd,Re,d=duct_Q_std_Lpm(0.65,w,L_slot_total)
    print(f"slot duct axial0.65 x tang{w}, L {L_slot_total:.2f}: Q {Q:.1f} Cd_eff {Cd:.3f} Re {Re:.0f} Dh {d['Dh_mm']:.3f} 4fLD {d['4fL_D_plus_K']:.2f}")
# apex slot side gaps 0.05 each side, axial window 0.65, radial length L_slot_total; flow tangential? it's along radial too: path parallel
for L in [L_slot_total, 3.0]:
    Q,Cd,Re,d=duct_Q_std_Lpm(0.05,0.65,L)
    print(f"slot side gap 0.05 x 0.65, L {L:.2f}: Q {Q:.2f} Cd {Cd:.3f} Re {Re:.0f}")
# S: side boss thin film: height 0.12 axial, width = corridor
for w in [1.0,2.0,3.0,4.0]:
    for L in [2.0,2.6,3.5]:
        Q,Cd,Re,d=duct_Q_std_Lpm(0.12,w,L)
        print(f"side-boss film h0.12 x w{w}, L {L}: Q {Q:.2f} Cd {Cd:.3f} Re {Re:.0f} Dh {d['Dh_mm']:.3f}")
# side seal end gap (groove) : side groove 1.0 wide x depth 2.5, length 0.4 (trim) ...
for h in [0.05]:
  pass
# previous model numbers
for A,lab in [(0.098,'series'),(0.135,'corner-side'),(0.143,'apex end')]:
    print(lab, "Cd0.6", round(q_or*0.6*A*4,1), "Cd0.8", round(q_or*0.8*A*4,1))
