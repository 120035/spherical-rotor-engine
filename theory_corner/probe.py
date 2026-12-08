import numpy as np
from stlsec2 import T, slice_tris
from shapely.geometry import Polygon, MultiPoint
def polys(nm,axis,pos):
    segs=slice_tris(T[nm],axis,pos)
    # chain? just use convex hull of points per connected? Use polygonize
    from shapely.geometry import LineString
    from shapely.ops import polygonize, unary_union
    ls=[LineString(s) for s in segs if s[0]!=s[1]]
    return list(polygonize(unary_union(ls)))
for axis,pos in [('z',1.0),('z',0.3)]:
    print("=== XY z=",pos)
    for nm in ["rotor","housing","corner","apex","side"]:
        ps=polys(nm,axis,pos)
        for p in ps:
            c=p.centroid
            if c.x>65:
                print(f"  {nm}: area {p.area:.3f} bounds {np.round(p.bounds,3).tolist()} holes {len(p.interiors)}")
