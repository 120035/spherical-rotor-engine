import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from stlsec2 import T, slice_tris
cols={"rotor":"0.45","housing":"k","corner":"darkorange","apex":"red","side":"blue","sp_exh":"green"}
views=[('z',0.5,(70,82),(-7,7),'XY z=0.5 (below apex end z=0.65; corner pin present)'),
       ('z',2.5,(70,82),(-7,7),'XY z=2.5 (apex seal + corner overlap)'),
       ('x',77.0,(-7,7),(-1.5,6),'YZ x=77 (across corner; horiz=tangential y, vert=axial z)'),
       ('y',0.0,(70,82),(-1.5,6),'XZ y=0 (apex bisector; horiz=radial x, vert=axial z)')]
fig,axs=plt.subplots(2,2,figsize=(18,16))
for ax,(axis,pos,xl,yl,ttl) in zip(axs.ravel(),views):
    for nm in cols:
        for s in slice_tris(T[nm],axis,pos):
            if all(xl[0]-3<=p[0]<=xl[1]+3 and yl[0]-3<=p[1]<=yl[1]+3 for p in s):
                ax.plot([s[0][0],s[1][0]],[s[0][1],s[1][1]],color=cols[nm],lw=1.6,label=nm)
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_aspect('equal'); ax.grid(alpha=.3); ax.set_title(ttl)
    h,l=ax.get_legend_handles_labels(); u=dict(zip(l,h)); ax.legend(u.values(),u.keys(),fontsize=9)
plt.tight_layout(); plt.savefig('corner_sections_v2.png',dpi=110)
