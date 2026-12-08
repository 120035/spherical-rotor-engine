import numpy as np
from stlsec2 import T, slice_tris
def near(nm,axis,pos,xmin=66,xmax=84,ymin=-10,ymax=10):
    out=[]
    for s in slice_tris(T[nm],axis,pos):
        if all(xmin<=p[0]<=xmax and ymin<=p[1]<=ymax for p in s):
            out.append(np.round(s,3).tolist())
    return out
for pos in [1.0,0.3,3.0]:
    print("=== XY z=",pos)
    for nm in ["rotor","housing","corner","side"]:
        ss=near(nm,'z',pos)
        print(" ",nm,len(ss))
        for s in sorted(ss): print("    ",s)
