import numpy as np, struct, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
D='/workspace/spherical-rotor-engine/cad_m1/'
def read_stl(f):
    with open(f,'rb') as fh:
        data=fh.read()
    n=struct.unpack('<I',data[80:84])[0]
    if 84+50*n==len(data):
        arr=np.frombuffer(data[84:],dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]))
        return arr['v'].astype(float)
    # ascii
    verts=[]
    for line in data.decode(errors='ignore').splitlines():
        if line.strip().startswith('vertex'):
            verts.append([float(x) for x in line.split()[1:4]])
    return np.array(verts).reshape(-1,3,3)
def slice_tris(tris, axis, pos):
    ax={'x':0,'y':1,'z':2}[axis]
    d=tris[:,:,ax]-pos
    segs=[]
    for t,dd in zip(tris,d):
        pts=[]
        for i in range(3):
            j=(i+1)%3
            if (dd[i]>0)!=(dd[j]>0):
                f=dd[i]/(dd[i]-dd[j])
                pts.append(t[i]+f*(t[j]-t[i]))
        if len(pts)==2:
            o=[k for k in range(3) if k!=ax]
            segs.append([(pts[0][o[0]],pts[0][o[1]]),(pts[1][o[0]],pts[1][o[1]])])
    return segs
parts={"rotor":"rotor_grooved.stl","housing":"housing.stl","corner":"seals/corner_seals.stl","apex":"seals/apex_seals.stl","side":"seals/side_seals.stl","sp_exh":"side_plate_exhaust_sideport.stl"}
T={k:read_stl(D+v) for k,v in parts.items()}
for k in ["housing","sp_exh"]:
    T[k]=T[k].copy(); T[k][:,:,0]-=11.6
for k,v in T.items():
    bb=np.vstack([v.reshape(-1,3).min(0),v.reshape(-1,3).max(0)])
    print(k,len(v),"bbox",np.round(bb,2).tolist())
cols={"rotor":"0.5","housing":"k","corner":"orange","apex":"red","side":"blue","sp_exh":"green"}
views=[('z',1.0,(68,84),(-9,9),'XY section z=1.0 mm (bottom corner pin)'),
       ('y',0.0,(70,84),(-1.5,7),'XZ section y=0 (apex bisector plane)'),
       ('z',-0.1,(68,84),(-9,9),'XY section z=-0.1 mm (inside side plate, corner protrusion)'),
       ('x',79.3,(-6,6),(-1.5,7),'YZ section x=79.3 (just outboard of corner pin)')]
fig,axs=plt.subplots(2,2,figsize=(18,16))
for ax,(axis,pos,xl,yl,ttl) in zip(axs.ravel(),views):
    for nm in parts:
        for s in slice_tris(T[nm],axis,pos):
            ax.plot([s[0][0],s[1][0]],[s[0][1],s[1][1]],color=cols[nm],lw=1.3,label=nm)
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_aspect('equal'); ax.grid(alpha=.3); ax.set_title(ttl)
    h,l=ax.get_legend_handles_labels(); u=dict(zip(l,h)); ax.legend(u.values(),u.keys(),fontsize=8)
plt.tight_layout(); plt.savefig('corner_sections_shifted.png',dpi=100)
