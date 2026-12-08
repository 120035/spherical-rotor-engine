import cadquery as cq, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
D='/workspace/spherical-rotor-engine/cad_m1/'
parts={}
for nm,f in [("rotor","rotor_grooved.step"),("corner","seals/corner_seals.step"),("apex","seals/apex_seals.step"),("side","seals/side_seals.step"),("housing","housing.step")]:
    parts[nm]=cq.importers.importStep(D+f).val()
def slab_section(shape, axis, pos, t=0.004):
    # thin box perpendicular to axis
    big=200
    if axis=='z': box=cq.Solid.makeBox(2*big,2*big,t,cq.Vector(-big,-big,pos-t/2))
    elif axis=='y': box=cq.Solid.makeBox(2*big,t,2*big,cq.Vector(-big,pos-t/2,-big))
    else: box=cq.Solid.makeBox(t,2*big,2*big,cq.Vector(pos-t/2,-big,-big))
    c=BRepAlgoAPI_Common(shape.wrapped,box.wrapped); c.Build()
    s=cq.Shape.cast(c.Shape())
    polys=[]
    for f in s.Faces():
        try:
            n=f.normalAt()
        except Exception: continue
        comp={'z':n.z,'y':n.y,'x':n.x}[axis]
        if abs(comp)<0.99: continue
        pts=[]
        w=f.outerWire()
        for e in w.Edges():
            for tt in np.linspace(0,1,60):
                p=e.positionAt(tt)
                if axis=='z': pts.append((p.x,p.y))
                elif axis=='y': pts.append((p.x,p.z))
                else: pts.append((p.y,p.z))
        if pts: polys.append(np.array(pts))
    return polys
cols={"rotor":"0.6","corner":"orange","apex":"red","side":"blue","housing":"k"}
fig,axs=plt.subplots(1,3,figsize=(21,7))
# axial section z=1 (through corner pin, bottom face)
for ax,(axis,pos,xl,yl,ttl) in zip(axs,[('z',1.0,(68,84),(-9,9),'XY section z=1.0 (through bottom corner)'),
                                       ('y',0.0,(70,84),(-1.5,7),'XZ section y=0 (radial-axial plane at apex 0)'),
                                       ('z',0.3,(68,84),(-9,9),'XY section z=0.3 (near bottom rotor face)')]):
    for nm in ["rotor","housing","corner","apex","side"]:
        for poly in slab_section(parts[nm],axis,pos):
            ax.plot(poly[:,0],poly[:,1],color=cols[nm],lw=1.2,label=nm)
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_aspect('equal'); ax.grid(alpha=.3); ax.set_title(ttl)
    h,l=ax.get_legend_handles_labels(); u=dict(zip(l,h)); ax.legend(u.values(),u.keys(),fontsize=8)
plt.tight_layout(); plt.savefig('corner_sections.png',dpi=110)
print("ok")
